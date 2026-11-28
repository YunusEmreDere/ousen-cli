import os


def is_available() -> bool:
    """Check whether the current terminal is Kitty."""

    return bool(
        os.environ.get("KITTY_PID")
        and os.environ.get("KITTY_WINDOW_ID")
    )


def get_session_id() -> str:
    """Generate a session identifier for a Kitty window."""

    if not is_available():
        raise RuntimeError("Kitty environment is unavailable.")

    kitty_pid = os.environ["KITTY_PID"]
    window_id = os.environ["KITTY_WINDOW_ID"]

    return f"kitty-{kitty_pid}-{window_id}"