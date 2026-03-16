"""
Tests for DFMiner encryption utilities.
"""
import pytest
from src.core.encryption import encrypt_value, decrypt_value


class TestEncryption:
    def test_encrypt_decrypt_roundtrip(self):
        password = "SuperSecretPassword123!"
        encrypted = encrypt_value(password)
        assert encrypted != password
        assert decrypt_value(encrypted) == password

    def test_different_encryptions(self):
        """Fernet produces different ciphertext each time (includes timestamp)."""
        password = "same-password"
        enc1 = encrypt_value(password)
        enc2 = encrypt_value(password)
        assert enc1 != enc2
        assert decrypt_value(enc1) == password
        assert decrypt_value(enc2) == password

    def test_empty_string(self):
        assert encrypt_value("") == ""
        assert decrypt_value("") == ""

    def test_special_characters(self):
        password = "p@$$w0rd!#%^&*()_+-=[]{}|;':\",./<>?"
        encrypted = encrypt_value(password)
        assert decrypt_value(encrypted) == password

    def test_unicode(self):
        password = "密码パスワード"
        encrypted = encrypt_value(password)
        assert decrypt_value(encrypted) == password

    def test_long_password(self):
        password = "a" * 1000
        encrypted = encrypt_value(password)
        assert decrypt_value(encrypted) == password
