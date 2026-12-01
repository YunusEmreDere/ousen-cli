import os
import shutil
import subprocess
from pathlib import Path

import secrets

DEFAULT_PANEL_WIDTH = 45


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


def launch_panel(
    session_id: str,
    python_path: Path,
    project_root: Path
) -> str:
    """Launch the OuSen guide in a Kitty split."""

    kitten = shutil.which("kitten")

    if not kitten:
        raise RuntimeError("Kitten executable not found.")

    if not is_available():
        raise RuntimeError("Kitty environment is unavailable.")

    command = [
        kitten,
        "@",
        f"--password={secrets.token_urlsafe(32)}",
        "launch",
        "--location=vsplit",
        f"--bias={DEFAULT_PANEL_WIDTH}",
        "--keep-focus",
        f"--cwd={project_root}",
        "--title=OuSen CLI",
        f"--env=OUSEN_SESSION_ID={session_id}",
        str(python_path),
        str(project_root / "main.py"),
        "--live"
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=60
    )

    if result.returncode != 0:
        raise RuntimeError(
            result.stderr.strip() or "Unable to launch OuSen panel."
        )

    return result.stdout.strip()