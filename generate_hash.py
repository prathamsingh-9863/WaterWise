import getpass
import hashlib
import secrets

ITERATIONS = 600_000
salt = secrets.token_bytes(16)
password = getpass.getpass("Choose a new WaterWise password: ")
password_hash = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)

print("Set these environment variables locally; do not commit them:")
print(f"WATERWISE_PASSWORD_SALT={salt.hex()}")
print(f"WATERWISE_PASSWORD_HASH={password_hash.hex()}")
