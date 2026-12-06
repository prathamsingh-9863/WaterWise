import hashlib
import hmac
import os

PBKDF2_ITERATIONS = 600_000


def verify_login(username, password):
    """Check credentials configured outside the public source tree."""
    configured_username = os.getenv("WATERWISE_USERNAME")
    salt_hex = os.getenv("WATERWISE_PASSWORD_SALT")
    password_hash_hex = os.getenv("WATERWISE_PASSWORD_HASH")

    if not configured_username or not salt_hex or not password_hash_hex:
        return False
    if username != configured_username:
        return False

    try:
        salt = bytes.fromhex(salt_hex)
        expected_hash = bytes.fromhex(password_hash_hex)
    except ValueError:
        return False

    if len(salt) < 16 or len(expected_hash) != 32:
        return False

    actual_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS
    )
    return hmac.compare_digest(actual_hash, expected_hash)
