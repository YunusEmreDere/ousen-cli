import os
import re
from pathlib import Path


SESSION_PATTERN = re.compile(r"[a-zA-Z0-9_-]{1,64}")


def get_runtime_dir() -> Path:
    """Return the private OuSen runtime directory."""

    runtime = os.environ.get("XDG_RUNTIME_DIR")

    if not runtime:
        raise RuntimeError("XDG_RUNTIME_DIR is not available.")

    directory = Path(runtime) / "ousen"

    directory.mkdir(mode=0o700, exist_ok=True)

    if directory.is_symlink() or not directory.is_dir():
        raise RuntimeError("Invalid runtime directory.")

    info = directory.stat()

    if info.st_uid != os.getuid():
        raise RuntimeError("Invalid runtime directory owner.")

    if info.st_mode & 0o077:
        raise RuntimeError("Insecure runtime directory permissions.")

    return directory


def validate_session_id(session_id: str) -> str:
    """Validate a session identifier."""

    if not SESSION_PATTERN.fullmatch(session_id):
        raise ValueError("Invalid session identifier.")

    return session_id


def get_session_id() -> str:
    """Return the explicitly configured session identifier."""

    session_id = os.environ.get("OUSEN_SESSION_ID")

    if not session_id:
        raise RuntimeError("OuSen session identifier is unavailable.")

    return validate_session_id(session_id)


def get_socket_path(session_id: str | None = None) -> Path:
    """Return the socket path for a session."""

    if session_id is None:
        session_id = get_session_id()

    session_id = validate_session_id(session_id)

    socket_path = get_runtime_dir() / f"{session_id}.sock"

    if len(os.fsencode(socket_path)) > 107:
        raise ValueError("Unix socket path is too long.")

    return socket_path