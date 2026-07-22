"""
crypto.py — Simple pure-Python encryption utility for MSafe Password Vault.
Allows zero-dependency password/notes encryption.
"""

import base64
import hashlib


class SimpleCrypto:
    """Provides key-based encryption and decryption of strings using PBKDF2/SHA256 and XOR."""

    @staticmethod
    def _derive_key(master_password: str, salt: str = "msafe_vault_salt") -> bytes:
        """Derive a 32-byte key from master password."""
        key = master_password.encode('utf-8')
        salt_bytes = salt.encode('utf-8')
        # Simple PBKDF2 iteration simulation using SHA256
        for _ in range(5000):
            key = hashlib.sha256(key + salt_bytes).digest()
        return key

    @staticmethod
    def encrypt(plain_text: str, master_password: str) -> str:
        """Encrypts string into base64 encoded ciphertext."""
        if not plain_text:
            return ""
        key = SimpleCrypto._derive_key(master_password)
        plain_bytes = plain_text.encode('utf-8')
        cipher_bytes = bytearray()
        for i, b in enumerate(plain_bytes):
            key_byte = key[i % len(key)]
            cipher_bytes.append(b ^ key_byte)
        return base64.b64encode(cipher_bytes).decode('utf-8')

    @staticmethod
    def decrypt(cipher_text: str, master_password: str) -> str:
        """Decrypts base64 encoded ciphertext back to plain text."""
        if not cipher_text:
            return ""
        try:
            key = SimpleCrypto._derive_key(master_password)
            cipher_bytes = base64.b64decode(cipher_text.encode('utf-8'))
            plain_bytes = bytearray()
            for i, b in enumerate(cipher_bytes):
                key_byte = key[i % len(key)]
                plain_bytes.append(b ^ key_byte)
            return plain_bytes.decode('utf-8')
        except Exception:
            return "DECRYPTION_ERROR"
