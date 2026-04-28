"""Machine-specific key generation for token encryption."""

import getpass
import socket


def get_key() -> str:
    """Return a machine-specific key string derived from hostname and OS username."""
    try:
        hostname = socket.gethostname()
    except Exception:
        hostname = "default-machine-key"
    username = getpass.getuser()
    return f"{hostname}:{username}"

