"""
Oracle Encryption Utils
Utilities for encrypting and decrypting sensitive credentials
"""
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend
import base64
import os
import logging

logger = logging.getLogger(__name__)


class OracleEncryptionUtils:
    """Utility class for encrypting/decrypting Oracle credentials"""
    
    # This should be stored in environment variable or secrets manager
    # For production, use AWS Secrets Manager, Azure Key Vault, or similar
    _encryption_key = None
    
    @classmethod
    def _get_encryption_key(cls) -> bytes:
        """
        Get or generate encryption key
        
        Returns:
            Encryption key bytes
        """
        if cls._encryption_key:
            return cls._encryption_key
        
        # Try to get key from environment
        key_str = os.getenv('DATAFORGE_ENCRYPTION_KEY')
        
        if key_str:
            cls._encryption_key = key_str.encode()
        else:
            # Generate a key from a password (ONLY FOR DEVELOPMENT)
            # In production, use a proper key management service
            password = os.getenv('DATAFORGE_ENCRYPTION_PASSWORD', 'default-password-change-me')
            salt = os.getenv('DATAFORGE_ENCRYPTION_SALT', 'default-salt-change-me').encode()
            
            logger.warning(
                "Using password-based encryption key. "
                "For production, use proper key management (AWS KMS, Azure Key Vault, etc.)"
            )
            
            # Derive key from password
            kdf = PBKDF2HMAC(
                algorithm=hashes.SHA256(),
                length=32,
                salt=salt,
                iterations=100000,
                backend=default_backend()
            )
            cls._encryption_key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        
        return cls._encryption_key
    
    @classmethod
    def _get_cipher(cls) -> Fernet:
        """
        Get Fernet cipher instance
        
        Returns:
            Fernet cipher
        """
        key = cls._get_encryption_key()
        return Fernet(key)
    
    @classmethod
    def encrypt_value(cls, plaintext: str) -> str:
        """
        Encrypt a string value
        
        Args:
            plaintext: Plain text to encrypt
            
        Returns:
            Encrypted value (base64 encoded)
        """
        if not plaintext:
            return ""
        
        try:
            cipher = cls._get_cipher()
            encrypted_bytes = cipher.encrypt(plaintext.encode())
            encrypted_str = encrypted_bytes.decode()
            
            logger.debug("Value encrypted successfully")
            
            return encrypted_str
            
        except Exception as e:
            logger.error(f"Encryption failed: {str(e)}")
            raise Exception(f"Failed to encrypt value: {str(e)}")
    
    @classmethod
    def decrypt_value(cls, encrypted: str) -> str:
        """
        Decrypt an encrypted value
        
        Args:
            encrypted: Encrypted value (base64 encoded)
            
        Returns:
            Decrypted plain text
        """
        if not encrypted:
            return ""
        
        try:
            cipher = cls._get_cipher()
            decrypted_bytes = cipher.decrypt(encrypted.encode())
            decrypted_str = decrypted_bytes.decode()
            
            logger.debug("Value decrypted successfully")
            
            return decrypted_str
            
        except Exception as e:
            logger.error(f"Decryption failed: {str(e)}")
            raise Exception(f"Failed to decrypt value: {str(e)}")
    
    @classmethod
    def encrypt_dict(cls, data: dict) -> dict:
        """
        Encrypt specific fields in a dictionary
        
        Args:
            data: Dictionary with sensitive fields
            
        Returns:
            Dictionary with encrypted fields
        """
        sensitive_fields = [
            'password', 'client_secret', 'api_key', 'token',
            'secret', 'private_key', 'credentials'
        ]
        
        encrypted_data = data.copy()
        
        for field in sensitive_fields:
            if field in encrypted_data and encrypted_data[field]:
                encrypted_data[f"{field}_encrypted"] = cls.encrypt_value(encrypted_data[field])
                del encrypted_data[field]  # Remove plaintext
        
        return encrypted_data
    
    @classmethod
    def decrypt_dict(cls, data: dict) -> dict:
        """
        Decrypt specific fields in a dictionary
        
        Args:
            data: Dictionary with encrypted fields
            
        Returns:
            Dictionary with decrypted fields
        """
        encrypted_fields = [
            'password_encrypted', 'client_secret_encrypted',
            'api_key_encrypted', 'token_encrypted'
        ]
        
        decrypted_data = data.copy()
        
        for field in encrypted_fields:
            if field in decrypted_data and decrypted_data[field]:
                # Remove _encrypted suffix
                original_field = field.replace('_encrypted', '')
                decrypted_data[original_field] = cls.decrypt_value(decrypted_data[field])
                del decrypted_data[field]  # Remove encrypted version
        
        return decrypted_data


# Convenience functions
def encrypt_value(plaintext: str) -> str:
    """Encrypt a string value (convenience function)"""
    return OracleEncryptionUtils.encrypt_value(plaintext)


def decrypt_value(encrypted: str) -> str:
    """Decrypt an encrypted value (convenience function)"""
    return OracleEncryptionUtils.decrypt_value(encrypted)


def encrypt_dict(data: dict) -> dict:
    """Encrypt sensitive fields in dictionary (convenience function)"""
    return OracleEncryptionUtils.encrypt_dict(data)


def decrypt_dict(data: dict) -> dict:
    """Decrypt encrypted fields in dictionary (convenience function)"""
    return OracleEncryptionUtils.decrypt_dict(data)


# ============================================================================
# Production Encryption Notes
# ============================================================================
"""
IMPORTANT: For production deployment, replace this implementation with:

1. AWS: Use AWS KMS (Key Management Service)
   - Store master key in KMS
   - Use envelope encryption for data
   - Rotate keys regularly

2. Azure: Use Azure Key Vault
   - Store secrets in Key Vault
   - Use Managed Identities for authentication
   - Enable soft delete and purge protection

3. GCP: Use Google Cloud KMS
   - Store keys in Cloud KMS
   - Use Cloud Secret Manager for credentials
   - Enable automatic key rotation

4. HashiCorp Vault:
   - Store credentials in Vault
   - Use dynamic secrets where possible
   - Enable audit logging

Example AWS KMS Integration:

import boto3
from botocore.exceptions import ClientError

class AWSKMSEncryption:
    def __init__(self, kms_key_id):
        self.kms_client = boto3.client('kms')
        self.kms_key_id = kms_key_id
    
    def encrypt_value(self, plaintext: str) -> str:
        try:
            response = self.kms_client.encrypt(
                KeyId=self.kms_key_id,
                Plaintext=plaintext.encode()
            )
            encrypted_bytes = response['CiphertextBlob']
            return base64.b64encode(encrypted_bytes).decode()
        except ClientError as e:
            logger.error(f"KMS encryption failed: {e}")
            raise
    
    def decrypt_value(self, encrypted: str) -> str:
        try:
            encrypted_bytes = base64.b64decode(encrypted)
            response = self.kms_client.decrypt(
                CiphertextBlob=encrypted_bytes
            )
            return response['Plaintext'].decode()
        except ClientError as e:
            logger.error(f"KMS decryption failed: {e}")
            raise

SECURITY BEST PRACTICES:
1. Never commit encryption keys to version control
2. Use environment variables or secrets managers
3. Rotate encryption keys regularly
4. Use different keys for different environments (dev/staging/prod)
5. Enable audit logging for all key operations
6. Use principle of least privilege for key access
7. Consider using HSM (Hardware Security Module) for high-security needs
"""
