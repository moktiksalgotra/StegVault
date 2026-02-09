import os
import uuid
from flask import Flask, request, jsonify, send_file
from werkzeug.utils import secure_filename
from stego_core import (
    encode_image, decode_image,
    encode_text, decode_text
)
import logging

logging.basicConfig(level=logging.DEBUG)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")
FRONTEND_DIR = os.path.join(BASE_DIR, "..", "frontend")

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path="/")

ALLOWED_IMAGE = {'.png', '.bmp', '.tiff', '.tif', '.jpg', '.jpeg'}

def save_upload(file_storage):
    filename = secure_filename(file_storage.filename)
    unique = f"{uuid.uuid4().hex}_{filename}"
    path = os.path.join(UPLOAD_DIR, unique)
    file_storage.save(path)
    return path, filename

@app.route('/')
def index():
    return app.send_static_file('index.html')

@app.route('/api/encode', methods=['POST'])
def api_encode():
    media_type = request.form.get('media_type')
    message = request.form.get('message', '')

    if media_type not in ('image', 'text'):
        return jsonify({'success': False, 'error': 'Invalid media_type'}), 400
    if not message:
        return jsonify({'success': False, 'error': 'Message is required for encode'}), 400

    try:
        if media_type == 'text':
            # Text encryption - return encrypted hex string
            result = encode_text(message)
            if not result[0]:
                return jsonify({'success': False, 'error': result[1]}), 400
            return jsonify({
                'success': True,
                'encrypted': result[1],
                'message_id': result[2] if len(result) > 2 else None
            }), 200
        elif media_type == 'image':
            # Image steganography - requires file upload
            if 'file' not in request.files:
                return jsonify({'success': False, 'error': 'No file uploaded'}), 400
            file = request.files['file']
            upload_path, original_name = save_upload(file)
            # Always use PNG for stego images to avoid compression corruption
            out_name = f"stego_{uuid.uuid4().hex}.png"
            out_path = os.path.join(OUTPUT_DIR, out_name)
            
            success, msg, final_path = encode_image(upload_path, message, out_path)
            if not success:
                return jsonify({'success': False, 'error': msg}), 400
            
            # Use final_path in case it was modified (should be PNG)
            file_path = final_path if final_path else out_path
            return send_file(file_path, as_attachment=True, download_name=os.path.basename(file_path))
    except Exception as e:
        logging.exception("Encoding failed")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/decode', methods=['POST'])
def api_decode():
    media_type = request.form.get('media_type')

    if media_type not in ('image', 'text'):
        return jsonify({'success': False, 'error': 'Invalid media_type'}), 400

    try:
        if media_type == 'text':
            # Text decryption - requires encrypted hex string
            encrypted_hex = request.form.get('encrypted', '')
            if not encrypted_hex:
                return jsonify({'success': False, 'error': 'Encrypted text required'}), 400
            
            success, msg = decode_text(encrypted_hex)
            if success:
                return jsonify({'success': True, 'message': msg}), 200
            else:
                return jsonify({'success': False, 'error': msg}), 400
        elif media_type == 'image':
            # Image steganography - requires file upload
            if 'file' not in request.files:
                return jsonify({'success': False, 'error': 'No file uploaded'}), 400
            file = request.files['file']
            upload_path, original_name = save_upload(file)
            
            success, msg = decode_image(upload_path)
            if success:
                return jsonify({'success': True, 'message': msg}), 200
            else:
                return jsonify({'success': False, 'error': msg}), 400
    except Exception as e:
        logging.exception("Decoding failed")
        return jsonify({'success': False, 'error': str(e)}), 500

if __name__ == "__main__":
    # Set use_reloader=False to prevent restarts when files are written to uploads/outputs
    app.run(host="0.0.0.0", port=5001, debug=True, use_reloader=False)
