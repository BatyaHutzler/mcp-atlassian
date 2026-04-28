"""AES-256-GCM encryption and decryption utilities."""

import base64
import hashlib
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def _derive_key(key: str) -> bytes:
    return hashlib.sha256(key.encode("utf-8")).digest()


def encrypt(plaintext: str, key: str) -> str:
    """Encrypt plaintext using AES-256-GCM.

    Args:
        plaintext: The string to encrypt.
        key: The encryption key string.

    Returns:
        Base64-encoded string containing IV + ciphertext.
    """
    derived = _derive_key(key)
    iv = os.urandom(12)
    ciphertext = AESGCM(derived).encrypt(iv, plaintext.encode("utf-8"), None)
    return base64.b64encode(iv + ciphertext).decode("utf-8")


def decrypt(encoded: str, key: str) -> str:
    """Decrypt a Base64-encoded AES-256-GCM ciphertext.

    Args:
        encoded: Base64-encoded string containing IV + ciphertext.
        key: The encryption key string.

    Returns:
        The decrypted plaintext string.
    """
    derived = _derive_key(key)
    raw = base64.b64decode(encoded)
    iv, ciphertext = raw[:12], raw[12:]
    plaintext = AESGCM(derived).decrypt(iv, ciphertext, None)
    return plaintext.decode("utf-8")

