import socket

from pathlib import Path

from core.parser import ParsedCommand
from ipc.protocol import encode_message


class IPCClient:
    """Sends command metadata to the OuSen IPC server."""

    def __init__(self, socket_path: str | Path):
        self.socket_path = Path(socket_path)

    def send(self, parsed: ParsedCommand) -> bool:
        """Send sanitized command metadata."""

        message = encode_message(parsed)

        try:
            with socket.socket(
                socket.AF_UNIX,
                socket.SOCK_STREAM
            ) as client:

                client.settimeout(0.5)

                client.connect(str(self.socket_path))
                client.sendall(message)

            return True

        except OSError:
            return False
