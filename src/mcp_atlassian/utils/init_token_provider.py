"""Resolve the appropriate TokenProvider based on environment configuration."""

import os
from pathlib import Path

from mcp_atlassian.utils.encrypted_file_token_provider import EncryptedFileTokenProvider
from mcp_atlassian.utils.machine_key import get_key
from mcp_atlassian.utils.startup_token_manager import StartupTokenManager
from mcp_atlassian.utils.token_provider import TokenProvider


def init_token_provider(jira_url: str) -> TokenProvider:
    """Resolve the appropriate TokenProvider for a given Jira URL.

    Priority:
    1. JIRA_CREDENTIALS_FILE env var → EncryptedFileTokenProvider directly.
    2. Otherwise → StartupTokenManager (auto-discover or CLI prompt).

    Args:
        jira_url: The Jira base URL.

    Returns:
        A TokenProvider instance.
    """
    creds_file = os.environ.get("JIRA_CREDENTIALS_FILE")
    if creds_file:
        return EncryptedFileTokenProvider(creds_file, get_key())

    creds_dir = os.environ.get(
        "JIRA_CREDENTIALS_DIR",
        str(Path.home() / ".mcp-jira"),
    )
    return StartupTokenManager(jira_url, creds_dir).initialize()

