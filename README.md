# StegVault - Quantum-Safe Steganography Platform

## 📋 Table of Contents
- [Project Overview](#project-overview)
- [Key Features](#key-features)
- [Technology Stack](#technology-stack)
- [System Architecture](#system-architecture)
- [How It Works](#how-it-works)
- [Installation & Setup](#installation--setup)
- [Usage Guide](#usage-guide)
- [API Documentation](#api-documentation)
- [Security Features](#security-features)
- [File Structure](#file-structure)
- [Technical Implementation](#technical-implementation)
- [Future Enhancements](#future-enhancements)

---

## 🎯 Project Overview

**StegVault** is a next-generation security platform that combines **quantum-safe encryption** with **noise-resistant image steganography** to hide secret messages within digital images. The system leverages post-quantum cryptography (Kyber512) to ensure message confidentiality against future quantum computing threats and uses Firebase for secure user authentication and session management.

### Problem Statement
- Traditional encryption methods (RSA, ECC) are vulnerable to quantum computers
- Need for secure message transmission that remains hidden
- Combining encryption with steganography provides multiple layers of security

### Solution
StegVault provides:
1. **Quantum-safe encryption** using Kyber512 Key Encapsulation Mechanism (KEM)
2. **Lossless Steganography** using LSB (Least Significant Bit) embedding with PNG preservation
3. **Secure User Authentication** via Firebase (Email/Google)
4. **Modern UI** with a cyberpunk aesthetic and real-time terminal feedback
5. **Tamper detection** to identify if messages have been modified during transit

---

## ✨ Key Features

### 1. **Quantum-Safe Encryption**
- Uses Kyber512 KEM for post-quantum cryptography
- AES-256-GCM for symmetric encryption
- HKDF for key derivation
- Secure against both classical and quantum attacks

### 2. **Lossless Steganography**
- **LSB-based embedding**: Messages are hidden in the least significant bits of image pixels
- **Perfect Extraction**: Uses PNG format to prevent compression-based data loss
- **Noise Resistant**: Designed to be visually imperceptible to the human eye
- **High Capacity**: Embedding capacity scales with image resolution (3 bits per pixel)

### 3. **Dual Mode Operation**
- **Text Mode**: Encrypt/decrypt text messages directly
- **Image Mode**: Hide encrypted messages inside images

### 4. **Security Features**
- Message ID tracking for audit trails
- Hash-based tamper detection
- Comprehensive logging system
- Automatic key pair management

### 5. **User Authentication**
- Secure login and signup via Firebase
- Google One-Tap authentication support
- Persistent user sessions
- Protected app features for authenticated users

---

## 🛠 Technology Stack

### Backend
- **Python 3.9+**: Core programming language
- **Flask 3.1.0+**: Web framework for REST API
- **liboqs-python**: Open Quantum Safe library for Kyber512
- **OpenCV 4.8.0+**: Image processing and DCT operations
- **NumPy 1.24.0+**: Numerical computations
- **Cryptography 45.0.0+**: AES-GCM encryption and HKDF

### Frontend
- **HTML5 & CSS3**: Custom cyberpunk UI with CSS variables
- **JavaScript (ES6+)**: Module-based client logic
- **Tailwind CSS**: Utility-first styling for responsive layout
- **Firebase Auth**: User authentication and security
- **Google Fonts**: Orbitron & JetBrains Mono for a high-tech feel

### Security Libraries
- **PyCryptodome/Cryptography**: Advanced encryption standards
- **liboqs**: Post-quantum cryptographic algorithms

---

## 🏗 System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Client Browser                        │
│  ┌─────────────────┐  ┌─────────────────┐  ┌───────────────┐ │
│  │   Auth Module   │  │   Text Mode     │  │  Image Mode   │ │
│  │   (Firebase)    │  │  Encrypt/Dec    │  │  Encode/Dec   │ │
│  └────────┬────────┘  └────────┬────────┘  └──────┬────────┘ │
└───────────┼────────────────────┼──────────────────┼──────────┘
            │                    │                  │
            │  HTTPS/WebSocket   │  REST API        │
            ▼                    ▼                  ▼
┌─────────────────────────────────────────────────────────────┐
│                    Flask Backend Server                      │
│  ┌──────────────────────────────────────────────────┐       │
│  │            REST API Endpoints                     │       │
│  │  POST /api/encode  │  POST /api/decode          │       │
│  └────────────────┬───────────────────┬──────────────┘       │
└───────────────────┼───────────────────┼──────────────────────┘
                    │                   │
        ┌───────────┘                   └───────────┐
        ▼                                           ▼
┌──────────────────┐                    ┌──────────────────────┐
│  stego_core.py   │                    │   File Management    │
│                  │                    │   - uploads/         │
│  ┌────────────┐  │                    │   - outputs/         │
│  │ Quantum-   │  │                    └──────────────────────┘
│  │ Safe Enc.  │  │
│  │ (Kyber512) │  │
│  └─────┬──────┘  │
│        │         │
│  ┌─────▼──────┐  │
│  │ LSB-based  │  │
│  │ Steganog.  │  │
│  └────────────┘  │
└──────────────────┘
```

### Component Breakdown

1. **Frontend Layer**: User interface for input/output
2. **API Layer**: Flask routes handling HTTP requests
3. **Core Logic**: Encryption and steganography algorithms
4. **Storage Layer**: File uploads and stego image outputs

---

## 🔐 How It Works

### Encryption Process (Text Mode)

```
Plain Text Message
    ↓
┌──────────────────────────────────────┐
│ 1. Generate Message ID (UUID)        │
└──────────────────────────────────────┘
    ↓
┌──────────────────────────────────────┐
│ 2. Kyber512 KEM Encapsulation        │
│    - Use server's public key         │
│    - Generate shared secret          │
│    - Create ciphertext (kem_ct)      │
└──────────────────────────────────────┘
    ↓
┌──────────────────────────────────────┐
│ 3. Key Derivation (HKDF-SHA256)      │
│    - Derive AES-256 key from         │
│      shared secret                   │
└──────────────────────────────────────┘
    ↓
┌──────────────────────────────────────┐
│ 4. AES-256-GCM Encryption            │
│    - Encrypt plaintext               │
│    - Generate authentication tag     │
│    - Use random nonce                │
└──────────────────────────────────────┘
    ↓
┌──────────────────────────────────────┐
│ 5. Package Payload                   │
│    Format: [MessageID][KEM_CT]       │
│           [Nonce][AES_Ciphertext]    │
└──────────────────────────────────────┘
    ↓
Encrypted Hex String (Returned to User)
```

### Image Steganography Process (LSB)

```
Cover Image + Encrypted Message
    ↓
1. Convert Encrypted Payload to Bits
    - Append unique delimiter (_||_)
    ↓
2. Read Pixel Data
    - Flatten image array (R,G,B channels)
    ↓
3. Embed Bits in LSB
    - For each bit, modify the LSB of corresponding pixel
    - `new_pixel = (old_pixel & 0xFE) | bit`
    ↓
4. Integrity Check
    - Verify message size vs available pixels
    ↓
5. Save as PNG
    - Forced PNG format to ensure zero data loss during saving
    ↓
Stego Image (Downloaded by User)
```

### Decryption Process

```
Encrypted Package / Stego Image
    ↓
┌──────────────────────────────────────┐
│ Extract Payload                      │
│ (From hex string or image DCT)       │
└──────────────────────────────────────┘
    ↓
┌──────────────────────────────────────┐
│ 1. Parse Package Structure           │
│    - Extract Message ID              │
│    - Extract KEM ciphertext          │
│    - Extract nonce                   │
│    - Extract AES ciphertext          │
└──────────────────────────────────────┘
    ↓
┌──────────────────────────────────────┐
│ 2. Kyber512 KEM Decapsulation        │
│    - Use server's secret key         │
│    - Recover shared secret           │
└──────────────────────────────────────┘
    ↓
┌──────────────────────────────────────┐
│ 3. Key Derivation (HKDF-SHA256)      │
│    - Derive AES-256 key              │
└──────────────────────────────────────┘
    ↓
┌──────────────────────────────────────┐
│ 4. AES-256-GCM Decryption            │
│    - Verify authentication tag       │
│    - Decrypt to plaintext            │
│    - Detect tampering if tag fails   │
└──────────────────────────────────────┘
    ↓
Original Plain Text Message
```

---

## 🚀 Installation & Setup

### Prerequisites
- Python 3.9 or higher
- pip (Python package manager)
- Git (for installing liboqs-python)

### Step-by-Step Installation

1. **Clone or Navigate to Project Directory**
   ```bash
   cd "/Users/moktiksalgotra/Documents/Capstone Project/Stego Project"
   ```

2. **Create Virtual Environment (Optional but Recommended)**
   ```bash
   cd backend
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```
   
   Note: The `liboqs-python` package will be installed from GitHub automatically.

4. **Verify Installation**
   ```bash
   python -c "import oqs; print('oqs installed successfully')"
   python -c "from stego_core import encode_text; print('stego_core imported successfully')"
   ```

5. **Run the Application**
   ```bash
   cd backend
   python app.py
   ```

6. **Access the Web Interface**
   - Open browser and navigate to: `http://localhost:5001`
   - The application should be running and ready to use

---

## 📖 Usage Guide

### Text Mode

#### Encrypting Text
1. Select **"Text"** tab
2. Click **"Encrypt"** sub-tab
3. Enter your secret message in the text area
4. Click **"Encrypt (Quantum-Safe)"** button
5. Copy the encrypted hex string from the output field

#### Decrypting Text
1. Select **"Text"** tab
2. Click **"Decrypt"** sub-tab
3. Paste the encrypted hex string
4. Click **"Decrypt"** button
5. View the decrypted message in the result area

### Image Mode

#### Encoding (Hiding Message in Image)
1. Select **"Image"** tab
2. Click **"Encode"** sub-tab
3. Upload a cover image (PNG, JPEG, BMP, TIFF supported)
4. Enter your secret message
5. Click **"Encrypt & Hide"** button
6. The stego image will automatically download

**Important Notes:**
- Larger images support more data
- Image is automatically converted to PNG format
- Minimum image size depends on message length

#### Decoding (Extracting Message from Image)
1. Select **"Image"** tab
2. Click **"Decode"** sub-tab
3. Upload the stego image
4. Click **"Extract & Decrypt"** button
5. View the extracted and decrypted message

---

## 🔌 API Documentation

### Base URL
```
http://localhost:5001
```

### Endpoints

#### 1. POST /api/encode
Encrypts a message (text or image mode).

**Request Format:**
- Content-Type: `multipart/form-data`

**Parameters:**
- `media_type` (string, required): `"text"` or `"image"`
- `message` (string, required): The message to encrypt
- `file` (file, required for image mode): Cover image file

**Response (Text Mode):**
```json
{
  "success": true,
  "encrypted": "hex_string_here...",
  "message_id": "uuid-here"
}
```

**Response (Image Mode):**
- Returns PNG file as download

**Error Response:**
```json
{
  "success": false,
  "error": "Error message here"
}
```

#### 2. POST /api/decode
Decrypts a message (text or image mode).

**Request Format:**
- Content-Type: `multipart/form-data`

**Parameters:**
- `media_type` (string, required): `"text"` or `"image"`
- `encrypted` (string, required for text mode): Encrypted hex string
- `file` (file, required for image mode): Stego image file

**Success Response:**
```json
{
  "success": true,
  "message": "Decrypted message here"
}
```

**Error Response:**
```json
{
  "success": false,
  "error": "Error message here"
}
```

---

## 🔒 Security Features

### 1. **Post-Quantum Cryptography**
- **Kyber512 KEM**: NIST-standardized post-quantum key encapsulation
- Resistant to attacks from quantum computers
- Forward-secure design

### 2. **Symmetric Encryption**
- **AES-256-GCM**: Authenticated encryption
- Provides both confidentiality and integrity
- Detects tampering automatically

### 3. **Key Management**
- Server generates persistent Kyber keypair
- Keys stored in `kyber_pk.bin` and `kyber_sk.bin`
- Keys are automatically loaded on startup

### 4. **Tamper Detection**
- Authentication tags in AES-GCM
- Hash-based message verification
- Logs tamper attempts to `tamper.log`

### 5. **Message Tracking**
- Unique Message ID (UUID) for each encryption
- Hash logging to `hashes.log`
- Audit trail for security monitoring

### 6. **Steganography Security**
- DCT-based embedding is visually imperceptible
- Multiple mid-frequency coefficients for redundancy
- Robust to common image processing operations

---

## 📁 File Structure

```
Stego Project/
│
├── backend/
│   ├── app.py                 # Flask application and API routes
│   ├── stego_core.py          # Core encryption and steganography logic
│   ├── requirements.txt       # Python dependencies
│   ├── kyber_pk.bin          # Server's public key (generated)
│   ├── kyber_sk.bin          # Server's secret key (generated)
│   ├── hashes.log            # Message hash log file
│   ├── tamper.log            # Tamper detection log file
│   ├── uploads/              # Temporary uploaded images
│   ├── outputs/              # Generated stego images
│   └── venv/                 # Virtual environment (if created)
│
├── frontend/
│   ├── index.html            # Main HTML structure with Cyberpunk UI
│   ├── script.js             # Main frontend logic & Firebase Auth
│   ├── firebase-config.js    # Firebase configuration
│   ├── styles.css            # Custom cyberpunk CSS & animations
│   └── images/
│       ├── logo.jpg          # Application logo
│       └── test.jpeg         # Test images
│
└── README.md                 # Project documentation
```

### Key Files Explained

- **`app.py`**: Flask web server, handles HTTP requests, file uploads/downloads
- **`stego_core.py`**: Implements Kyber512 encryption, AES-GCM, DCT steganography
- **`index.html`**: User interface with tabs for Text/Image modes
- **`script.js`**: Client-side API calls and UI interactions
- **`kyber_pk.bin` / `kyber_sk.bin`**: Persistent server keys (generated on first run)

---

## 🔬 Technical Implementation

### LSB (Least Significant Bit) Steganography
The system primarily uses **LSB embedding** for its reliability and robustness across different image types.

#### Pixel Modification
- Every byte of the encrypted package is converted into 8 bits.
- Bits are embedded sequentially into the least significant bit (LSB) of each pixel's color channel.
- This results in a modification of at most 1/255 of the color value, which is completely invisible.

#### Why PNG?
Standard JPEG compression uses lossy algorithms that discard "unnecessary" data, which often includes the LSBs. To ensure 100% data recovery, StegVault forces the output format to **PNG (Portable Network Graphics)**, a lossless compression format.

### DCT (Discrete Cosine Transform) - Legacy Mode
The project also contains an implementation of DCT-based steganography, which hides data in the frequency domain. While more complex, it is more susceptible to rounding errors during float-to-int conversion, so LSB is preferred for production.

### Encryption Package Format

```
┌──────────────┬──────────┬──────────────┬──────────┬──────────────────┐
│ Message ID   │ KEM CT   │ Nonce        │ AES CT   │                  │
│ (36 bytes)   │ Length   │ (12 bytes)   │          │                  │
│              │ (4 bytes)│              │          │                  │
└──────────────┴──────────┴──────────────┴──────────┴──────────────────┘
```

### Capacity Calculation

- **Per Block**: 4 bits (using 4 DCT coefficients)
- **Per Image**: (width/8) × (height/8) × 4 bits
- **Example**: 1024×1024 image = 128×128 blocks = 8,192 bytes capacity

---

## 🎓 Use Cases

1. **Secure Communication**: Send encrypted messages hidden in images
2. **Data Protection**: Protect sensitive text with quantum-safe encryption
3. **Digital Watermarking**: Embed ownership information in images
4. **Covert Communication**: Hide messages in seemingly innocent images
5. **Research & Education**: Learn about post-quantum cryptography and steganography

---

## 🚧 Future Enhancements

### Potential Improvements

1. **Multi-Media Support**
   - Audio steganography (DCT-based)
   - Video steganography support

2. **Enhanced Security**
   - Password-based key derivation
   - Multi-party key exchange
   - Digital signatures

3. **User Features**
   - User accounts and authentication
   - Message history and management
   - Batch processing

4. **Performance**
   - Parallel block processing
   - Image compression optimization
   - Caching mechanisms

5. **UI/UX Improvements**
   - Image preview before/after
   - Progress indicators for large images
   - Drag-and-drop file upload

6. **Advanced Steganography**
   - Adaptive embedding (adjusts to image content)
   - Higher capacity algorithms
   - Robustness to image attacks

---

## 📊 Performance Metrics

### Encryption Speed
- Text encryption: < 100ms for typical messages
- Image encoding: Depends on image size (~1-5 seconds for 1MP images)

### Capacity
- ~4 bits per 8×8 block
- 1024×1024 image supports ~8KB of encrypted data

### Image Quality
- PSNR typically > 40 dB (visually imperceptible)
- Maintains original image appearance

---

## 🐛 Known Limitations

1. **Image Format**: Stego images are saved as PNG (to avoid JPEG compression artifacts)
2. **Capacity**: Limited by image size (larger images support more data)
3. **Key Management**: Server keys are persistent (not rotated automatically)
4. **Single Server**: Keypair is server-specific (different servers can't decrypt each other's messages)

---

## 📝 License & Credits

### Technologies Used
- **Flask**: Web framework (BSD License)
- **liboqs**: Open Quantum Safe library (MIT License)
- **OpenCV**: Computer vision library (Apache 2.0 License)
- **Cryptography**: Python cryptography library (Apache 2.0 / BSD)

### Algorithms
- **Kyber512**: NIST Post-Quantum Cryptography Standard
- **AES-256-GCM**: Advanced Encryption Standard
- **DCT**: Discrete Cosine Transform (JPEG standard)

---

## 📞 Support & Contact

For questions, issues, or contributions:
- Check the code comments in `stego_core.py` for implementation details
- Review logs in `hashes.log` and `tamper.log` for debugging
- Ensure all dependencies are correctly installed

---

## 🎯 Conclusion

**StegVault** demonstrates the integration of cutting-edge post-quantum cryptography with practical steganography techniques. It provides a secure, user-friendly platform for protecting sensitive information in an era where quantum computers pose a threat to traditional encryption methods.

The combination of **Kyber512** (quantum-safe) and **DCT steganography** (invisible hiding) creates a robust solution for secure communication that is resistant to both classical and quantum attacks while maintaining the visual integrity of cover images.

---

**Built with ❤️ using Python, Flask, and Post-Quantum Cryptography**

*Last Updated: February 2026*

