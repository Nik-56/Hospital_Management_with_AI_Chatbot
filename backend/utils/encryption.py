import base64
import json
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import padding

# --- HARDCODED FOR DEMONSTRATION ---
# In production, load these from environment variables!
# AES-256 requires a 32-byte key. AES-CBC requires a 16-byte IV.
AES_SECRET_KEY = b"01234567891234567890123456789012" 
AES_IV = b"1234567890123456" 

def encrypt_payload(data: dict) -> str:
    """Encrypts a dictionary to a Base64 AES-256-CBC string."""
    # 1. Convert dict to JSON string
    json_data = json.dumps(data).encode('utf-8')
    
    # 2. Pad the data to match AES block size (128 bits)
    padder = padding.PKCS7(algorithms.AES.block_size).padder()
    padded_data = padder.update(json_data) + padder.finalize()
    
    # 3. Encrypt
    cipher = Cipher(algorithms.AES(AES_SECRET_KEY), modes.CBC(AES_IV), backend=default_backend())
    encryptor = cipher.encryptor()
    ciphertext = encryptor.update(padded_data) + encryptor.finalize()
    
    # 4. Encode to Base64 to safely transmit
    return base64.b64encode(ciphertext).decode('utf-8')

def decrypt_payload(encrypted_b64_str: str) -> dict:
    """Decrypts a Base64 AES-256-CBC string back to a dictionary."""
    # 1. Decode Base64 back to raw bytes
    ciphertext = base64.b64decode(encrypted_b64_str)
    
    # 2. Decrypt
    cipher = Cipher(algorithms.AES(AES_SECRET_KEY), modes.CBC(AES_IV), backend=default_backend())
    decryptor = cipher.decryptor()
    padded_data = decryptor.update(ciphertext) + decryptor.finalize()
    
    # 3. Unpad
    unpadder = padding.PKCS7(algorithms.AES.block_size).unpadder()
    unpadded_data = unpadder.update(padded_data) + unpadder.finalize()
    
    # 4. Load JSON
    return json.loads(unpadded_data.decode('utf-8'))
