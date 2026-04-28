"""Tests for StartupTokenManager."""

from pathlib import Path
from unittest.mock import patch

import pytest

from mcp_atlassian.utils import aes_encryption
from mcp_atlassian.utils.machine_key import get_key
from mcp_atlassian.utils.startup_token_manager import StartupTokenManager

JIRA_URL = "https://jira.example.com"
TOKEN = "my-secret-pat"


def test_initialize_uses_existing_file(tmp_path: Path) -> None:
    manager = StartupTokenManager(JIRA_URL, str(tmp_path))
    file_path = manager._resolve_file_path()
    machine_key = get_key()
    Path(file_path).write_text(aes_encryption.encrypt(TOKEN, machine_key))

    provider = manager.initialize()
    assert provider.get_token() == TOKEN


def test_initialize_prompts_when_no_file(tmp_path: Path) -> None:
    manager = StartupTokenManager(JIRA_URL, str(tmp_path))
    with patch("getpass.getpass", return_value=TOKEN):
        provider = manager.initialize()
    assert provider.get_token() == TOKEN


def test_initialize_raises_on_empty_pat(tmp_path: Path) -> None:
    manager = StartupTokenManager(JIRA_URL, str(tmp_path))
    with patch("getpass.getpass", return_value=""):
        with pytest.raises(ValueError, match="PAT cannot be empty"):
            manager.initialize()


def test_resolve_file_path_is_deterministic(tmp_path: Path) -> None:
    manager = StartupTokenManager(JIRA_URL, str(tmp_path))
    assert manager._resolve_file_path() == manager._resolve_file_path()


def test_resolve_file_path_differs_by_url(tmp_path: Path) -> None:
    m1 = StartupTokenManager("https://jira1.example.com", str(tmp_path))
    m2 = StartupTokenManager("https://jira2.example.com", str(tmp_path))
    assert m1._resolve_file_path() != m2._resolve_file_path()

