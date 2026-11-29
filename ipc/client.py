import socket
from pathlib import Path

from ipc.protocol import (
    encode_message,
    encode_shutdown_message
)


class IPCClient:

    def __init__(self, socket_path):
        self.socket_path = Path(socket_path)

    def _send_bytes(self, payload: bytes) -> bool:
        """Send an encoded message to the IPC server."""

        try:
            with socket.socket(
                socket.AF_UNIX,
                socket.SOCK_STREAM
            ) as connection:

                connection.settimeout(0.5)
                connection.connect(str(self.socket_path))
                connection.sendall(payload)

            return True

        except OSError:
            return False

    def send(self, parsed) -> bool:
        """Send command metadata."""

        return self._send_bytes(
            encode_message(parsed)
        )

    def shutdown(self) -> bool:
        """Request a graceful application shutdown."""

        return self._send_bytes(
            encode_shutdown_message()
        )