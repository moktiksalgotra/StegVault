import os
import uuid
import time
import hashlib
import logging
from datetime import datetime

import cv2
import numpy as np

import oqs
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from cryptography.exceptions import InvalidTag

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# --- Config
DELIMITER = "_||_"
DELIMITER_BIN = ''.join(format(ord(ch), '08b') for ch in DELIMITER)

NONCE_SIZE = 12
AES_KEY_SIZE = 32

# KEM config
KEM_ALG = "Kyber512"
KYBER_PK_FILE = "kyber_pk.bin"
KYBER_SK_FILE = "kyber_sk.bin"

# Logging files
HASHES_LOG = "hashes.log"
TAMPER_LOG = "tamper.log"

# --- Helper: server Kyber keypair (persistent file)
def _ensure_server_kem_keys():
    if os.path.exists(KYBER_PK_FILE) and os.path.exists(KYBER_SK_FILE):
        with open(KYBER_PK_FILE, "rb") as f:
            pk = f.read()
        with open(KYBER_SK_FILE, "rb") as f:
            sk = f.read()
        logging.info("Loaded existing Kyber keypair from disk.")
        return pk, sk

    # generate keypair and save
    with oqs.KeyEncapsulation(KEM_ALG) as kem:
        try:
            pk = kem.generate_keypair()
            sk = kem.export_secret_key()
        except AttributeError:
            # fallback if API differs
            pk = kem.generate_keypair()
            sk = kem.export_secret_key() if hasattr(kem, "export_secret_key") else b''
    with open(KYBER_PK_FILE, "wb") as f:
        f.write(pk)
    with open(KYBER_SK_FILE, "wb") as f:
        f.write(sk)
    logging.info("Generated new Kyber keypair and saved to disk.")
    return pk, sk

SERVER_PUBLIC_KEY, SERVER_SECRET_KEY = _ensure_server_kem_keys()

# --- packaging helpers
# Pack format: [36-byte UUID text][4-byte kem_len][kem_ct][12-byte nonce][aes_ciphertext]
def gen_message_id():
    return str(uuid.uuid4())

def compute_hash(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()

def pack_payload(message_id: str, kem_ct: bytes, nonce: bytes, aes_cipher: bytes) -> bytes:
    mid = message_id.encode('utf-8')
    if len(mid) != 36:
        mid = mid.ljust(36, b'\x00')
    kem_len = len(kem_ct).to_bytes(4, 'big')
    return mid + kem_len + kem_ct + nonce + aes_cipher

def unpack_payload(package: bytes):
    mid = package[:36].decode('utf-8').strip('\x00')
    kem_len = int.from_bytes(package[36:40], 'big')
    kem_ct = package[40:40+kem_len]
    nonce = package[40+kem_len:40+kem_len+NONCE_SIZE]
    aes_cipher = package[40+kem_len+NONCE_SIZE:]
    return mid, kem_ct, nonce, aes_cipher

# --- KEM helpers (encap to server public key, decap using server secret key)
def kem_encapsulate_to_server():
    # encapsulate to server public key (returns kem_ct, shared)
    with oqs.KeyEncapsulation(KEM_ALG) as kem:
        try:
            kem_ct, shared = kem.encap_secret(SERVER_PUBLIC_KEY)
        except AttributeError:
            kem_ct, shared = kem.encapsulate(SERVER_PUBLIC_KEY)
    return kem_ct, shared

def kem_decapsulate_with_server(kem_ct: bytes):
    # Create KEM object with secret key (required for decapsulation)
    with oqs.KeyEncapsulation(KEM_ALG, secret_key=SERVER_SECRET_KEY) as kem:
        try:
            shared = kem.decap_secret(kem_ct)
        except AttributeError:
            # Fallback to alternative API name
            shared = kem.decapsulate(kem_ct)
    return shared

# --- Derive AES key from KEM shared secret using HKDF
def derive_aes_key(shared_secret: bytes, info: bytes = b"stego-aes") -> bytes:
    hk = HKDF(algorithm=hashes.SHA256(), length=AES_KEY_SIZE, salt=None, info=info)
    return hk.derive(shared_secret)

# --- Quantum-safe encrypt/decrypt (Kyber512 only)
def quantum_safe_encrypt(plaintext: bytes):
    if not isinstance(plaintext, (bytes, bytearray)):
        plaintext = str(plaintext).encode('utf-8')

    message_id = gen_message_id()
    
    # Encapsulate to server public key (quantum-safe KEM)
    kem_ct, shared = kem_encapsulate_to_server()
    
    # Derive AES key from shared secret
    aes_key = derive_aes_key(shared)
    
    # Encrypt with AES-GCM
    aesgcm = AESGCM(aes_key)
    nonce = os.urandom(NONCE_SIZE)
    aes_cipher = aesgcm.encrypt(nonce, plaintext, None)

    package = pack_payload(message_id, kem_ct, nonce, aes_cipher)
    phash = compute_hash(package)

    # log stored hash for posterity
    with open(HASHES_LOG, "a") as f:
        f.write(f"{datetime.utcnow().isoformat()} | STORE | id={message_id} hash={phash}\n")

    logging.info("Encrypted message id=%s package_size=%d hash=%s", message_id, len(package), phash)
    return package, message_id, phash

def quantum_safe_decrypt(package: bytes):
    try:
        message_id, kem_ct, nonce, aes_cipher = unpack_payload(package)
    except Exception as e:
        logging.exception("Failed to parse package")
        return False, f"Package parse error: {e}"

    try:
        # Decapsulate using server secret key (quantum-safe)
        shared = kem_decapsulate_with_server(kem_ct)
    except Exception as e:
        logging.exception("KEM decapsulation failed")
        return False, f"KEM decapsulation failed: {e}"

    # Derive AES key from shared secret
    aes_key = derive_aes_key(shared)
    aesgcm = AESGCM(aes_key)
    try:
        plaintext = aesgcm.decrypt(nonce, aes_cipher, None)
        return True, plaintext.decode('utf-8')
    except InvalidTag:
        # log tamper
        with open(TAMPER_LOG, "a") as f:
            f.write(f"{datetime.utcnow().isoformat()} | TAMPER | id={message_id} error=InvalidTag\n")
        logging.warning("InvalidTag (tamper) for message_id=%s", message_id)
        return False, "Tamper detected or decryption failed."
    except Exception as e:
        logging.exception("AES decrypt error")
        return False, f"Decrypt error: {e}"

# --- Binary helpers
def bytes_to_bits(data: bytes) -> str:
    return ''.join(format(b, '08b') for b in data)

def bits_to_bytes(bits: str) -> bytes:
    if len(bits) % 8 != 0:
        raise ValueError("bits length not multiple of 8")
    return bytes(int(bits[i:i+8], 2) for i in range(0, len(bits), 8))

# ---------------- LSB-based Image Stego (lossless with PNG) ----------------
def encode_image_lsb(cover_path: str, package: bytes, out_path: str):
    """Embed payload in LSB of pixels. Lossless with PNG."""
    bits = bytes_to_bits(package) + DELIMITER_BIN
    logging.info(f"Encoding {len(package)} bytes ({len(bits)} bits including delimiter)")
    img = cv2.imread(cover_path, cv2.IMREAD_UNCHANGED)
    if img is None:
        return False, "Unable to read cover image.", None
    flat = img.ravel()
    required = len(bits)
    if required > len(flat):
        return False, (
            f"Cover image too small. Need {required} pixels (bits), have {len(flat)}. "
            f"Use image with at least {required} pixels (e.g. {int(np.ceil(np.sqrt(required)))}x{int(np.ceil(np.sqrt(required)))}+)."
        ), None
    for i in range(required):
        bit = int(bits[i])
        old = flat[i]
        new = (old & 0xFE) | bit
        flat[i] = new
    if not out_path.lower().endswith('.png'):
        out_path = os.path.splitext(out_path)[0] + '.png'
    ok = cv2.imwrite(out_path, img)
    if not ok:
        return False, "Failed to write stego image.", None
    logging.info(f"Saved stego image to {out_path} (LSB, {required} bits)")
    return True, "Success — payload embedded in image (LSB).", out_path


def decode_image_lsb(stego_path: str):
    """Extract payload from LSB of pixels. Bit-exact with PNG."""
    img = cv2.imread(stego_path, cv2.IMREAD_UNCHANGED)
    if img is None:
        return False, "Unable to read stego image."
    
    # Extract LSB from all bytes at once using numpy (very fast)
    flat = img.ravel()
    lsbs = (flat & 1).astype(np.uint8)
    
    # Convert to a single bit string
    # join() is efficient when called once at the end
    bitstr = "".join(lsbs.astype(str))
    
    # Search for delimiter once
    pos = bitstr.find(DELIMITER_BIN)
    if pos == -1:
        return False, "No hidden message found in image. Delimiter not detected."
    
    payload_bits = bitstr[:pos]
    
    # Ensure payload_bits represents complete bytes
    if len(payload_bits) % 8 != 0:
        logging.warning(f"Payload bits count ({len(payload_bits)}) is not a multiple of 8. Trimming.")
        payload_bits = payload_bits[:(len(payload_bits) // 8) * 8]
    
    try:
        payload = bits_to_bytes(payload_bits)
        logging.info(f"Successfully extracted {len(payload)} bytes from LSB")
        return True, payload
    except ValueError as e:
        logging.error(f"Bit->byte conversion failed: {e}")
        return False, f"Data extraction error: {e}"


# ---------------- DCT-based Image Stego (legacy; use LSB for reliable decrypt) ----------------
ZIGZAG_IDX = [
 0,  1,  5,  6, 14, 15, 27, 28,
 2,  4,  7, 13, 16, 26, 29, 42,
 3,  8, 12, 17, 25, 30, 41, 43,
 9, 11, 18, 24, 31, 40, 44, 53,
10, 19, 23, 32, 39, 45, 52, 54,
20, 22, 33, 38, 46, 51, 55, 60,
21, 34, 37, 47, 50, 56, 59, 61,
35, 36, 48, 49, 57, 58, 62, 63
]
# Use multiple mid-frequency positions for higher capacity (4 bits per block)
MID_FREQ_POSITIONS = [18, 19, 20, 21]  # Multiple positions for 4x capacity
BITS_PER_BLOCK = len(MID_FREQ_POSITIONS)

def _block_split(img: np.ndarray):
    h, w = img.shape
    h_pad = (8 - (h % 8)) % 8
    w_pad = (8 - (w % 8)) % 8
    padded = np.pad(img, ((0,h_pad),(0,w_pad)), mode='constant', constant_values=0)
    bh = padded.shape[0] // 8
    bw = padded.shape[1] // 8
    blocks = padded.reshape(bh,8,bw,8).swapaxes(1,2).reshape(-1,8,8)
    return blocks, padded.shape, (h, w)

def _block_merge(blocks: np.ndarray, padded_shape):
    bh = padded_shape[0] // 8
    bw = padded_shape[1] // 8
    merged = blocks.reshape(bh, bw, 8, 8).swapaxes(1,2).reshape(padded_shape)
    return merged

def encode_image_dct(cover_path: str, package: bytes, out_path: str):
    bits = bytes_to_bits(package) + DELIMITER_BIN
    logging.info(f"Encoding {len(package)} bytes ({len(bits)} bits including delimiter)")
    # Log first few bits for debugging
    logging.debug(f"First 32 bits to embed: {bits[:32]}")
    
    img_color = cv2.imread(cover_path, cv2.IMREAD_COLOR)
    if img_color is None:
        return False, "Unable to read cover image.", None
    img_ycrcb = cv2.cvtColor(img_color, cv2.COLOR_BGR2YCrCb)
    img = img_ycrcb[:, :, 0]
    blocks, padded_shape, orig_shape = _block_split(img)
    logging.info(f"Image split into {len(blocks)} blocks (color preserved via YCrCb)")
    
    # Check capacity upfront (now with multiple bits per block)
    required_bits = len(bits)
    available_capacity = len(blocks) * BITS_PER_BLOCK
    if required_bits > available_capacity:
        img_size = f"{orig_shape[1]}x{orig_shape[0]}"
        # Calculate minimum image size: blocks are 8x8, arranged in a grid
        required_blocks = int(np.ceil(required_bits / BITS_PER_BLOCK))
        min_blocks_per_side = int(np.ceil(np.sqrt(required_blocks)))
        min_pixels_per_side = min_blocks_per_side * 8
        return False, f"Cover image capacity insufficient. Image size: {img_size} pixels ({available_capacity} bits available = {len(blocks)} blocks × {BITS_PER_BLOCK} bits/block). Required: {required_bits} bits ({required_blocks} blocks). Please use a larger image (at least {min_pixels_per_side}x{min_pixels_per_side} pixels).", None
    
    idx = 0
    embedded_bits = []  # Track what we're embedding
    quant_factor = 20.0  # Increased quantization factor for better robustness (was 10.0)
    
    for i in range(len(blocks)):
        blk = blocks[i].astype(np.float32) - 128.0
        d = cv2.dct(blk)
        
        # Embed multiple bits per block using multiple DCT coefficients
        for pos_idx, zigzag_pos in enumerate(MID_FREQ_POSITIONS):
            if idx >= len(bits):
                break
            pos = ZIGZAG_IDX[zigzag_pos]
            r = pos // 8; c = pos % 8
            bit = int(bits[idx])
            coeff = d[r, c]
            
            # Quantize the coefficient to ensure it survives the IDCT->DCT round trip
            # Use floor division for more stable quantization
            coeff_quant = np.round(coeff / quant_factor)
            
            # Ensure coefficient is large enough to survive round-trip
            if abs(coeff_quant) < 1.0:
                # If coefficient is too small, set it to minimum value
                coeff_quant = 1.0 if bit == 1 else -1.0
            
            # Embed bit in the LSB of the quantized coefficient
            if int(coeff_quant) & 1 != bit:
                if coeff_quant >= 0:
                    coeff_quant = coeff_quant + (1 if bit == 1 else -1)
                else:
                    coeff_quant = coeff_quant + (-1 if bit == 1 else 1)
            
            # Scale back
            d[r, c] = coeff_quant * quant_factor
            
            # Log for debugging
            if idx < 10:  # Log first 10 bits
                logging.debug(f"Block {i}, pos {zigzag_pos}: Embedding bit {bit}, coeff before: {coeff:.2f}, after: {d[r,c]:.2f} (quant: {coeff_quant})")
            embedded_bits.append(str(bit))
            idx += 1
        
        blocks[i] = np.round(cv2.idct(d) + 128.0).clip(0,255)
        if idx >= len(bits):
            break
    if idx < len(bits):
        # This shouldn't happen if upfront check works, but keep as fallback
        return False, f"Cover image capacity insufficient. Embedded {idx}/{len(bits)} bits.", None
    logging.info(f"Embedded {idx} bits in {i+1} blocks")
    logging.debug(f"Delimiter binary: {DELIMITER_BIN}")
    logging.debug(f"Last 32 bits embedded: {''.join(embedded_bits[-32:])}")
    
    # Verify embedding by checking a few coefficients before saving
    verify_bits = []
    quant_factor = 20.0
    for i in range(min(3, len(blocks))):  # Check first 3 blocks (12 bits with 4 bits/block)
        blk = blocks[i].astype(np.float32) - 128.0
        d = cv2.dct(blk)
        for zigzag_pos in MID_FREQ_POSITIONS:
            pos = ZIGZAG_IDX[zigzag_pos]
            r = pos // 8; c = pos % 8
            coeff = d[r, c]
            coeff_quant = int(np.round(coeff / quant_factor))
            bit = str(coeff_quant & 1)
            verify_bits.append(bit)
    logging.debug(f"Verification - first {len(verify_bits)} bits after embedding: {''.join(verify_bits)}")
    
    merged = _block_merge(blocks, padded_shape)
    out_y = merged[:orig_shape[0], :orig_shape[1]].astype(np.uint8)
    img_ycrcb[:, :, 0] = out_y
    out_img = cv2.cvtColor(img_ycrcb, cv2.COLOR_YCrCb2BGR)
    
    # Force PNG format to avoid JPEG compression corrupting DCT coefficients
    if not out_path.lower().endswith('.png'):
        out_path = os.path.splitext(out_path)[0] + '.png'
    ok = cv2.imwrite(out_path, out_img)
    if not ok:
        return False, "Failed to write stego image.", None
    logging.info(f"Saved stego image to {out_path}")
    return True, "Success — payload embedded in image (DCT).", out_path

def decode_image_dct(stego_path: str):
    img_color = cv2.imread(stego_path, cv2.IMREAD_COLOR)
    if img_color is None:
        return False, "Unable to read stego image."
    img_ycrcb = cv2.cvtColor(img_color, cv2.COLOR_BGR2YCrCb)
    img = img_ycrcb[:, :, 0]
    blocks, padded_shape, orig_shape = _block_split(img)
    logging.info(f"Decoding: Image split into {len(blocks)} blocks (Y channel extracted)")
    logging.debug(f"Looking for delimiter: {DELIMITER_BIN} (length: {len(DELIMITER_BIN)})")
    bits = []
    delimiter_len = len(DELIMITER_BIN)
    
    # Extract bits and check for delimiter as we go
    # We embedded data in the first N blocks, so we should find delimiter early
    quant_factor = 20.0  # Must match encoding quantization factor
    
    # Calculate maximum blocks to check (based on capacity, but we'll stop at delimiter)
    # We know we embedded at most len(bits) bits, so we need at most ceil(len(bits)/BITS_PER_BLOCK) blocks
    # But we don't know len(bits) ahead of time, so we'll search until we find delimiter
    # Limit search to reasonable number of blocks to avoid reading padding zeros
    max_blocks_to_check = len(blocks)  # Check all blocks, but stop at delimiter
    
    for i in range(len(blocks)):
        blk = blocks[i].astype(np.float32) - 128.0
        d = cv2.dct(blk)
        
        # Extract multiple bits per block using multiple DCT coefficients
        for zigzag_pos in MID_FREQ_POSITIONS:
            pos = ZIGZAG_IDX[zigzag_pos]
            r = pos // 8; c = pos % 8
            coeff = d[r, c]
            # Use the same quantization approach as encoding
            coeff_quant = np.round(coeff / quant_factor)
            # Extract LSB
            bit = str(int(coeff_quant) & 1)
            bits.append(bit)
        
        # Instead of searching every block (O(N^2) join), search every 512 blocks
        # This keeps the logic fast while still allowing early exit
        if i > 0 and i % 512 == 0:
            bitstr_temp = "".join(bits)
            delimiter_pos = bitstr_temp.find(DELIMITER_BIN)
            if delimiter_pos != -1:
                payload_bits = bitstr_temp[:delimiter_pos]
                try:
                    payload = bits_to_bytes(payload_bits)
                    logging.info(f"Found delimiter in DCT (block {i}), extracted {len(payload)} bytes")
                    return True, payload
                except Exception:
                    pass # Keep searching

    # Final search after all blocks
    logging.info(f"Extracted all {len(bits)} bits from DCT, performing final search...")
    bitstr = "".join(bits)
    delimiter_pos = bitstr.find(DELIMITER_BIN)
    
    if delimiter_pos != -1:
        payload_bits = bitstr[:delimiter_pos]
        try:
            payload = bits_to_bytes(payload_bits)
            return True, payload
        except Exception as e:
            return False, f"Bit->byte conversion failed: {e}"
    
    return False, "No hidden message found in image. Delimiter not detected."


# ---------------- Public API ----------------

def encode_text(message: str):
    """Encrypt text using quantum-safe Kyber512 KEM."""
    try:
        package, message_id, phash = quantum_safe_encrypt(message.encode('utf-8'))
        logging.info("Encrypted text message_id=%s hash=%s", message_id, phash)
        return True, package.hex(), message_id  # Return hex string for easy handling
    except Exception as e:
        logging.exception("encode_text failed")
        return False, f"Text encryption error: {e}"

def decode_text(encrypted_hex: str):
    """Decrypt text using quantum-safe Kyber512 KEM."""
    try:
        package = bytes.fromhex(encrypted_hex)
        return quantum_safe_decrypt(package)
    except Exception as e:
        logging.exception("decode_text failed")
        return False, f"Text decryption error: {e}"

def encode_image(image_path: str, message: str, output_path: str):
    """Encrypt message and embed in image using LSB steganography (lossless with PNG)."""
    try:
        package, message_id, phash = quantum_safe_encrypt(message.encode('utf-8'))
        ok, msg, final_path = encode_image_lsb(image_path, package, output_path)
        if ok:
            logging.info("Encoded image message_id=%s hash=%s out=%s", message_id, phash, final_path)
            return True, f"{msg} | message_id={message_id}", final_path
        else:
            return False, msg, None
    except Exception as e:
        logging.exception("encode_image failed")
        return False, f"Encoding error: {e}", None

def decode_image(stego_path: str):
    """Extract and decrypt message from stego image."""
    try:
        ok, payload_or_err = decode_image_lsb(stego_path)
        if not ok:
            return False, payload_or_err
        return quantum_safe_decrypt(payload_or_err)
    except Exception as e:
        logging.exception("decode_image failed")
        return False, f"Decoding error: {e}"

if __name__ == "__main__":
    print("stego_core loaded. API functions: encode_text/decode_text, encode_image/decode_image")
