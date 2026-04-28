"""Startup token manager for auto-discovering or prompting for a Jira PAT."""

import hashlib
import logging
import threading
from pathlib import Path

_prompt_lock = threading.Lock()

from mcp_atlassian.utils import aes_encryption
from mcp_atlassian.utils.encrypted_file_token_provider import EncryptedFileTokenProvider
from mcp_atlassian.utils.machine_key import get_key

logger = logging.getLogger("mcp-atlassian.utils.startup_token_manager")


def _prompt_pat_gui(jira_url: str) -> str:
    """Show a tkinter dialog to collect the Jira PAT securely.

    Runs tkinter in a dedicated thread so it does not block the stdio
    transport used by Amazon Q / MCP clients.

    Args:
        jira_url: The Jira base URL shown in the dialog title.

    Returns:
        The PAT string entered by the user.

    Raises:
        ValueError: If the user cancels or enters an empty token.
    """
    import threading
    import tkinter as tk
    from tkinter import messagebox

    result_holder: list[str] = []
    error_holder: list[Exception] = []
    done = threading.Event()

    def _run_gui() -> None:
        try:
            _show_dialog(jira_url, result_holder)
        except Exception as exc:
            error_holder.append(exc)
        finally:
            done.set()

    t = threading.Thread(target=_run_gui, daemon=True)
    t.start()
    done.wait()  # block until user closes the dialog

    if error_holder:
        raise error_holder[0]
    if not result_holder:
        raise ValueError("PAT entry was cancelled by the user.")
    return result_holder[0]


def _show_dialog(jira_url: str, result: list[str]) -> None:
    """Build and run the tkinter dialog, appending the token to *result*."""
    import tkinter as tk
    from tkinter import messagebox

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)

    dialog = tk.Toplevel(root)
    dialog.title("Jira Authentication")
    dialog.resizable(False, False)
    dialog.attributes("-topmost", True)
    dialog.grab_set()

    # Center the window
    w, h = 440, 210
    dialog.update_idletasks()
    x = (dialog.winfo_screenwidth() - w) // 2
    y = (dialog.winfo_screenheight() - h) // 2
    dialog.geometry(f"{w}x{h}+{x}+{y}")

    tk.Label(
        dialog,
        text="🔐  Jira Personal Access Token",
        font=("Segoe UI", 12, "bold"),
        pady=12,
    ).pack()

    tk.Label(
        dialog,
        text=f"Server: {jira_url}",
        font=("Segoe UI", 9),
        fg="gray",
    ).pack()

    tk.Label(
        dialog,
        text="הטוקן יוצפן ויישמר מקומית. לא תישאלי שוב.",
        font=("Segoe UI", 9),
        pady=4,
    ).pack()

    entry = tk.Entry(dialog, show="•", width=42, font=("Segoe UI", 10))
    entry.pack(pady=8)
    entry.focus_set()

    # Explicitly enable paste via Ctrl+V and right-click
    def paste(event: object = None) -> str:
        try:
            text = dialog.clipboard_get()
            entry.delete(0, tk.END)
            entry.insert(0, text)
        except tk.TclError:
            pass
        return "break"

    entry.bind("<Control-v>", paste)
    entry.bind("<Control-V>", paste)

    # Right-click context menu with Paste
    menu = tk.Menu(dialog, tearoff=0)
    menu.add_command(label="הדבק (Paste)", command=paste)
    entry.bind("<Button-3>", lambda e: menu.tk_popup(e.x_root, e.y_root))

    def on_ok(event: object = None) -> None:
        val = entry.get().strip()
        if not val:
            messagebox.showwarning("שגיאה", "יש להזין טוקן.", parent=dialog)
            return
        result.append(val)
        dialog.destroy()

    def on_cancel() -> None:
        dialog.destroy()

    btn_frame = tk.Frame(dialog)
    btn_frame.pack(pady=4)
    tk.Button(btn_frame, text="שמור והתחבר", command=on_ok, width=16).pack(
        side="left", padx=6
    )
    tk.Button(btn_frame, text="ביטול", command=on_cancel, width=10).pack(
        side="left", padx=6
    )

    dialog.bind("<Return>", on_ok)
    dialog.bind("<Escape>", lambda _: on_cancel())
    dialog.protocol("WM_DELETE_WINDOW", on_cancel)

    root.wait_window(dialog)
    root.destroy()


class StartupTokenManager:
    """Manages PAT retrieval at startup by discovering or creating encrypted token files.

    Args:
        jira_url: The Jira base URL (used to derive a unique file name).
        credentials_dir: Directory where encrypted token files are stored.
    """

    def __init__(self, jira_url: str, credentials_dir: str) -> None:
        self._jira_url = jira_url
        self._credentials_dir = credentials_dir

    def initialize(self) -> EncryptedFileTokenProvider:
        """Return an EncryptedFileTokenProvider, prompting via GUI if needed.

        Opens a GUI dialog the first time; on subsequent runs the encrypted
        file is reused automatically.

        Returns:
            An EncryptedFileTokenProvider pointing at the token file.
        """
        file_path = self._resolve_file_path()
        machine_key = get_key()

        path = Path(file_path)
        if not path.exists():
            with _prompt_lock:
                # Double-check: another thread may have already saved the token
                if not path.exists():
                    logger.info(
                        "No stored token found for %s – opening GUI prompt.",
                        self._jira_url,
                    )
                    pat = _prompt_pat_gui(self._jira_url)
                    self._save_token(path, pat, machine_key)
                    logger.info("Token encrypted and saved to %s", path)

        return EncryptedFileTokenProvider(file_path, machine_key)

    def _save_token(self, path: Path, pat: str, machine_key: str) -> None:
        """Encrypt and save the PAT to the given path.

        Args:
            path: Destination file path.
            pat: The plain-text PAT to encrypt.
            machine_key: Key to use for encryption.
        """
        path.parent.mkdir(parents=True, exist_ok=True)
        encrypted = aes_encryption.encrypt(pat, machine_key)
        path.write_text(encrypted)

    def _resolve_file_path(self) -> str:
        """Derive a deterministic file path from the Jira URL.

        Returns:
            The file path string for the token file.
        """
        digest = hashlib.md5(self._jira_url.encode("utf-8")).digest()
        prefix = digest[:3].hex()
        return str(Path(self._credentials_dir) / f"token_{prefix}.enc")

