"""
DFMiner — Encryption Utilities
Fernet-based encrypt/decrypt for connection credentials.
Adapted from services/oracle_encryption_utils.py.
"""
import base64
import logging

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend

from src.core.config import settings

logger = logging.getLogger(__name__)

_encryption_key: bytes | None = None


def _get_encryption_key() -> bytes:
    global _encryption_key
    if _encryption_key:
        return _encryption_key

    if settings.ENCRYPTION_KEY:
        _encryption_key = settings.ENCRYPTION_KEY.encode()
    else:
        logger.warning(
            "Using password-based encryption key. "
            "Set DATAFORGE_ENCRYPTION_KEY for production."
        )
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=settings.ENCRYPTION_SALT.encode(),
            iterations=100_000,
            backend=default_backend(),
        )
        _encryption_key = base64.urlsafe_b64encode(
            kdf.derive(settings.ENCRYPTION_PASSWORD.encode())
        )

    return _encryption_key


def _get_cipher() -> Fernet:
    return Fernet(_get_encryption_key())


def encrypt_value(plaintext: str) -> str:
    """Encrypt a string value and return base64 Fernet token."""
    if not plaintext:
        return ""
    cipher = _get_cipher()
    return cipher.encrypt(plaintext.encode()).decode()


def decrypt_value(encrypted: str) -> str:
    """Decrypt a Fernet token back to plaintext."""
    if not encrypted:
        return ""
    cipher = _get_cipher()
    return cipher.decrypt(encrypted.encode()).decode()
