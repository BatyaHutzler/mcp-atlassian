"""CLI tool to manually encrypt a Jira PAT into a .enc file."""
import getpass
from pathlib import Path
from mcp_atlassian.utils import aes_encryption
from mcp_atlassian.utils.machine_key import get_key
def main() -> None:
    """Encrypt a Jira PAT and save it to a .enc file."""
    pat = getpass.getpass("Enter Jira Personal Access Token: ")
    if not pat:
        print("Error: PAT cannot be empty")
        return
    output = input("Output file path (default: ~/.mcp-jira/.token.enc): ").strip()
    if not output:
        output = str(Path.home() / ".mcp-jira" / ".token.enc")
    machine_key = get_key()
    encrypted = aes_encryption.encrypt(pat, machine_key)
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(encrypted)
    print("\nToken encrypted successfully!")
    print(f"File: {path.resolve()}")
    print("\nTo use, set the environment variable:")
    print(f"  export JIRA_CREDENTIALS_FILE={output}")
if __name__ == "__main__":
    main()
