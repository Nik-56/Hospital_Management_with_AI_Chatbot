# create_admin_hash.py
from passlib.context import CryptContext

# This must be the SAME as in your utils.py
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash(password: str):
    return pwd_context.hash(password)

# --- Choose a strong password for your admin ---
admin_password = "admin123"

# --- Run this script to get the hash ---
hashed_password = hash(admin_password)

print("Your Admin Hashed Password is:")
print(hashed_password)