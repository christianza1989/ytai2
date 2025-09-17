import os
import base64
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from typing import Dict, Any


def get_encryption_key() -> bytes:
    """
    Generate encryption key from SECRET_KEY environment variable.

    Uses PBKDF2 key derivation for additional security.
    """
    secret = os.getenv('SECRET_KEY')
    if not secret:
        raise ValueError("SECRET_KEY environment variable is required for encryption")

    # Use PBKDF2 to derive a secure key from the secret
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=b'ai_music_empire_salt_v1',  # Fixed salt for key consistency
        iterations=100000,  # High iteration count for security
    )
    key = base64.urlsafe_b64encode(kdf.derive(secret.encode()))
    return key


def encrypt_credentials(credentials: Dict[str, Any]) -> str:
    """
    Encrypt OAuth credentials dictionary.

    Args:
        credentials: Dictionary containing OAuth tokens and metadata

    Returns:
        str: Base64-encoded encrypted data
    """
    key = get_encryption_key()
    f = Fernet(key)

    import json
    data = json.dumps(credentials).encode('utf-8')
    encrypted = f.encrypt(data)
    return encrypted.decode('utf-8')


def decrypt_credentials(encrypted_data: str) -> Dict[str, Any]:
    """
    Decrypt OAuth credentials.

    Args:
        encrypted_data: Base64-encoded encrypted credentials

    Returns:
        Dict: Decrypted credentials dictionary
    """
    key = get_encryption_key()
    f = Fernet(key)

    decrypted = f.decrypt(encrypted_data.encode('utf-8'))
    import json
    return json.loads(decrypted.decode('utf-8'))
