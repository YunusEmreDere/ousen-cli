import os
from pathlib import Path


def get_runtime_dir() -> Path:
    """Return the private OuSen runtime directory."""

    runtime = os.environ.get("XDG_RUNTIME_DIR")

    if not runtime:
        raise RuntimeError("XDG_RUNTIME_DIR is not available.")

    directory = Path(runtime) / "ousen"

    directory.mkdir(mode=0o700, exist_ok=True)

    if directory.is_symlink():
        raise RuntimeError("Invalid runtime directory.")

    info = directory.stat()

    if info.st_uid != os.getuid():
        raise RuntimeError("Invalid runtime directory owner.")

    if info.st_mode & 0o077:
        raise RuntimeError("Insecure runtime directory permissions.")

    return directory


def get_session_id() -> str:
    """Return the source terminal session identifier."""

    session_id = os.environ.get("OUSEN_SESSION_ID")

    if not session_id:
        kitty_pid = os.environ.get("KITTY_PID")
        window_id = os.environ.get("KITTY_WINDOW_ID")

        if not kitty_pid or not window_id:
            raise RuntimeError("Kitty session information unavailable.")

        session_id = f"{kitty_pid}-{window_id}"

    parts = session_id.split("-")

    if len(parts) != 2 or not all(
        part.isascii() and part.isdigit() for part in parts
    ):
        raise RuntimeError("Invalid session identifier.")

    return session_id


def get_socket_path() -> Path:
    """Return the socket path for the current session."""

    runtime_dir = get_runtime_dir()
    session_id = get_session_id()

    return runtime_dir / f"{session_id}.sock"
