"""Tests for EncryptedFileTokenProvider."""

import time
from pathlib import Path

import pytest

from mcp_atlassian.utils import aes_encryption
from mcp_atlassian.utils.encrypted_file_token_provider import (
    CACHE_TTL,
    EncryptedFileTokenProvider,
)

KEY = "test-host:test-user"
TOKEN = "my-secret-pat"


def test_get_token_reads_file(tmp_path: Path) -> None:
    enc_file = tmp_path / "token.enc"
    enc_file.write_text(aes_encryption.encrypt(TOKEN, KEY))

    provider = EncryptedFileTokenProvider(str(enc_file), KEY)
    assert provider.get_token() == TOKEN


def test_get_token_uses_cache(tmp_path: Path) -> None:
    enc_file = tmp_path / "token.enc"
    enc_file.write_text(aes_encryption.encrypt(TOKEN, KEY))

    provider = EncryptedFileTokenProvider(str(enc_file), KEY)
    token1 = provider.get_token()
    # Overwrite file with different token — cache should still return original
    enc_file.write_text(aes_encryption.encrypt("other-token", KEY))
    token2 = provider.get_token()
    assert token1 == token2 == TOKEN


def test_get_token_refreshes_after_ttl(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    enc_file = tmp_path / "token.enc"
    enc_file.write_text(aes_encryption.encrypt(TOKEN, KEY))

    provider = EncryptedFileTokenProvider(str(enc_file), KEY)
    provider.get_token()

    # Simulate TTL expiry
    provider._last_load = time.time() - CACHE_TTL - 1
    new_token = "refreshed-token"
    enc_file.write_text(aes_encryption.encrypt(new_token, KEY))
    assert provider.get_token() == new_token


def test_get_token_missing_file(tmp_path: Path) -> None:
    provider = EncryptedFileTokenProvider(str(tmp_path / "missing.enc"), KEY)
    with pytest.raises(FileNotFoundError):
        provider.get_token()

