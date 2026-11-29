import socket
import time
from pathlib import Path


def is_server_ready(socket_path: Path) -> bool:
    """Check whether the IPC server accepts connections."""

    try:
        with socket.socket(
            socket.AF_UNIX,
            socket.SOCK_STREAM
        ) as connection:

            connection.settimeout(0.2)
            connection.connect(str(socket_path))

        return True

    except OSError:
        return False


def wait_for_server(
    socket_path: Path,
    timeout: float = 5.0
) -> bool:
    """Wait until the IPC server becomes available."""

    deadline = time.monotonic() + timeout

    while time.monotonic() < deadline:

        if is_server_ready(socket_path):
            return True

        time.sleep(0.1)

    return False