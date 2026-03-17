import json
import urllib.request
import urllib.error
import sys
import os

# Ensure we can import from the backend folder
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from backend.utils.encryption import encrypt_payload, decrypt_payload

def main():
    # 1. The data we want to send security
    login_data = {
        "email": "test@example.com", 
        "password": "MyStrongPassword1!", 
        "role": "patient"
    }

    print("=== 1. ENCRYPTING PAYLOAD ===")
    print(f"Original JSON: {login_data}")
    encrypted_str = encrypt_payload(login_data)
    print(f"Encrypted Base64 String:\n{encrypted_str}\n")

    print("=== 2. YOUR CURL COMMAND ===")
    # Using single quotes for the outer JSON string to work better in PowerShell
    curl_cmd = f"curl.exe -X POST http://localhost:8000/auth/secure-login -H \"Content-Type: application/json\" -d '{{\"data\": \"{encrypted_str}\"}}'"
    print(f"Run this in PowerShell:\n{curl_cmd}\n")

    print("=== 3. SENDING REQUEST TO SERVER VIA PYTHON ===")
    req = urllib.request.Request(
        "http://localhost:8000/auth/secure-login", 
        data=json.dumps({"data": encrypted_str}).encode('utf-8'),
        headers={"Content-Type": "application/json"}
    )

    try:
        with urllib.request.urlopen(req) as response:
            server_response = json.loads(response.read().decode('utf-8'))
            print("Server Response (Encrypted JWT):")
            print(server_response)
            print("\n")
            
            # 4. Decrypt the response
            print("=== 4. DECRYPTED RESPONSE ===")
            decrypted_data = decrypt_payload(server_response["encrypted_data"])
            print(json.dumps(decrypted_data, indent=2))
            
    except urllib.error.HTTPError as e:
        print(f"HTTP Error: {e.code} - {e.read().decode('utf-8')}")
        print("Note: If you get a 403 Invalid Credentials, it means the decryption worked, but this test user doesn't exist in your DB yet!")
    except Exception as e:
        print(f"Connection Error (Is FastAPI running?): {e}")

if __name__ == "__main__":
    main()
