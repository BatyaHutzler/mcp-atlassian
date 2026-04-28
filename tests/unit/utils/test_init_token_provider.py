"""Tests for init_token_provider."""

from pathlib import Path
from unittest.mock import patch

from mcp_atlassian.utils.encrypted_file_token_provider import EncryptedFileTokenProvider
from mcp_atlassian.utils.init_token_provider import init_token_provider

JIRA_URL = "https://jira.example.com"


def test_uses_credentials_file_env_var(tmp_path: Path, monkeypatch) -> None:
    enc_file = tmp_path / "token.enc"
    enc_file.write_text("placeholder")
    monkeypatch.setenv("JIRA_CREDENTIALS_FILE", str(enc_file))
    monkeypatch.delenv("JIRA_CREDENTIALS_DIR", raising=False)

    provider = init_token_provider(JIRA_URL)
    assert isinstance(provider, EncryptedFileTokenProvider)
    assert provider._file_path == str(enc_file)


def test_uses_startup_manager_when_no_file_env(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("JIRA_CREDENTIALS_FILE", raising=False)
    monkeypatch.setenv("JIRA_CREDENTIALS_DIR", str(tmp_path))

    from mcp_atlassian.utils import aes_encryption
    from mcp_atlassian.utils.machine_key import get_key
    from mcp_atlassian.utils.startup_token_manager import StartupTokenManager

    manager = StartupTokenManager(JIRA_URL, str(tmp_path))
    file_path = manager._resolve_file_path()
    machine_key = get_key()
    from pathlib import Path as P
    P(file_path).write_text(aes_encryption.encrypt("my-pat", machine_key))

    provider = init_token_provider(JIRA_URL)
    assert isinstance(provider, EncryptedFileTokenProvider)
    assert provider.get_token() == "my-pat"

