"""Tests for AES-256-GCM encryption utilities."""

import pytest

from mcp_atlassian.utils import aes_encryption


def test_encrypt_decrypt_roundtrip() -> None:
    key = "test-host:test-user"
    plaintext = "my-secret-pat-token"
    encrypted = aes_encryption.encrypt(plaintext, key)
    assert encrypted != plaintext
    decrypted = aes_encryption.decrypt(encrypted, key)
    assert decrypted == plaintext


def test_encrypt_produces_different_ciphertext_each_time() -> None:
    key = "test-host:test-user"
    plaintext = "my-secret-pat-token"
    enc1 = aes_encryption.encrypt(plaintext, key)
    enc2 = aes_encryption.encrypt(plaintext, key)
    assert enc1 != enc2  # Random IV each time


def test_decrypt_fails_with_wrong_key() -> None:
    key = "test-host:test-user"
    plaintext = "my-secret-pat-token"
    encrypted = aes_encryption.encrypt(plaintext, key)
    with pytest.raises(Exception):
        aes_encryption.decrypt(encrypted, "wrong-key")


def test_encrypt_empty_string() -> None:
    key = "test-host:test-user"
    encrypted = aes_encryption.encrypt("", key)
    decrypted = aes_encryption.decrypt(encrypted, key)
    assert decrypted == ""

