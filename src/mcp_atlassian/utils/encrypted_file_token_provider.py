"""Token provider that reads and decrypts a PAT from an encrypted file."""

import time
from pathlib import Path

from mcp_atlassian.utils import aes_encryption
from mcp_atlassian.utils.token_provider import TokenProvider

CACHE_TTL = 300  # 5 minutes


class EncryptedFileTokenProvider(TokenProvider):
    """Reads a PAT from an encrypted .enc file with in-memory caching.

    Args:
        file_path: Path to the encrypted token file.
        encryption_key: Key used to decrypt the token.
    """

    def __init__(self, file_path: str, encryption_key: str) -> None:
        self._file_path = file_path
        self._encryption_key = encryption_key
        self._cached_token: str | None = None
        self._last_load: float = 0

    def get_token(self) -> str:
        """Return the decrypted token, using cache if still valid.

        Returns:
            The decrypted PAT string.

        Raises:
            FileNotFoundError: If the token file does not exist.
        """
        now = time.time()
        if self._cached_token and (now - self._last_load) < CACHE_TTL:
            return self._cached_token

        path = Path(self._file_path)
        if not path.exists():
            raise FileNotFoundError(f"Token file not found: {self._file_path}")

        encrypted = path.read_text().strip()
        self._cached_token = aes_encryption.decrypt(encrypted, self._encryption_key)
        self._last_load = now
        return self._cached_token

