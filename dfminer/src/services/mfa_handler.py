"""
DFMiner — TOTP MFA Handler
Server-side TOTP verification using pyotp (RFC 6238).
Uses existing Fernet encryption for secret storage.
"""
import logging

import pyotp

from src.core.encryption import encrypt_value, decrypt_value

logger = logging.getLogger(__name__)

# Default TOTP parameters (Google Authenticator compatible)
TOTP_ISSUER = "DFMiner"
TOTP_DIGITS = 6
TOTP_INTERVAL = 30  # seconds


def generate_mfa_secret() -> str:
    """
    Generate a new random TOTP shared secret (base32 encoded).
    Returns the plaintext base32 secret (caller must encrypt before storage).
    """
    return pyotp.random_base32()


def encrypt_mfa_secret(secret: str) -> str:
    """Encrypt a TOTP secret for database storage."""
    return encrypt_value(secret)


def get_provisioning_uri(
    secret: str,
    username: str,
    connection_name: str,
) -> str:
    """
    Generate a TOTP provisioning URI for QR code display.

    The URI follows the otpauth:// scheme (Google Authenticator compatible):
    otpauth://totp/DFMiner:username@connection?secret=BASE32&issuer=DFMiner

    Args:
        secret:          Plaintext base32 TOTP secret
        username:        Connection username (display in authenticator)
        connection_name: Connection name (display in authenticator)

    Returns:
        otpauth:// URI string
    """
    totp = pyotp.TOTP(secret, digits=TOTP_DIGITS, interval=TOTP_INTERVAL)
    return totp.provisioning_uri(
        name=f"{username}@{connection_name}",
        issuer_name=TOTP_ISSUER,
    )


def verify_totp_code(
    mfa_secret_encrypted: str,
    code: str,
    valid_window: int = 1,
) -> bool:
    """
    Verify a TOTP code against the stored encrypted secret.

    Args:
        mfa_secret_encrypted: Fernet-encrypted base32 TOTP secret
        code:                 6-digit TOTP code from authenticator app
        valid_window:         Number of time steps to check before/after current
                              (1 = allows 1 step drift ≈ ±30s)

    Returns:
        True if the code is valid
    """
    if not mfa_secret_encrypted:
        logger.warning("MFA verification called with no secret configured")
        return False

    if not code or len(code) != TOTP_DIGITS:
        return False

    secret = decrypt_value(mfa_secret_encrypted)
    if not secret:
        return False

    totp = pyotp.TOTP(secret, digits=TOTP_DIGITS, interval=TOTP_INTERVAL)
    is_valid = totp.verify(code, valid_window=valid_window)

    logger.info("TOTP verification: %s", "success" if is_valid else "failed")
    return is_valid
