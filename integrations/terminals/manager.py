import os

from integrations.terminals import kitty
from ipc.session import validate_session_id


def detect_terminal() -> str:
    """Detect the supported terminal integration."""

    if kitty.is_available():
        return "kitty"

    return "standalone"


def resolve_session_id() -> str:
    """Resolve the session identifier for the current terminal."""

    session_id = os.environ.get("OUSEN_SESSION_ID")

    if session_id:
        return validate_session_id(session_id)

    terminal = detect_terminal()

    if terminal == "kitty":
        return validate_session_id(kitty.get_session_id())

    raise RuntimeError(
        "No active session. Set OUSEN_SESSION_ID first."
    )
