import os
import socket
import tempfile

from pathlib import Path
from typing import Callable

from ipc.protocol import decode_message, MAX_MESSAGE_SIZE


class IPCServer:
    """Receives command metadata through a Unix domain socket."""

    def __init__(self, on_message: Callable[[dict], None]):
        self.on_message = on_message
        self.runtime_dir = None
        self.socket_path = None
        self.server = None
        self.running = False

    def start(self):
        """Start listening for incoming connections."""

        self.runtime_dir = tempfile.TemporaryDirectory(
            prefix="ousen-"
        )

        self.socket_path = (
            Path(self.runtime_dir.name) / "ousen.sock"
        )

        self.server = socket.socket(
            socket.AF_UNIX,
            socket.SOCK_STREAM
        )

        try:
            self.server.bind(str(self.socket_path))
            os.chmod(self.socket_path, 0o600)

            self.server.listen(5)
            self.server.settimeout(0.5)

            self.running = True

            while self.running:
                try:
                    connection, _ = self.server.accept()

                except socket.timeout:
                    continue

                with connection:
                    connection.settimeout(1.0)

                    try:
                        self.handle_connection(connection)

                    except (ValueError, OSError) as error:
                        continue

        finally:
            self.stop()

    def handle_connection(self, connection):
        """Receive and decode one message."""

        buffer = bytearray()

        while True:
            chunk = connection.recv(4096)

            if not chunk:
                break

            buffer.extend(chunk)

            if len(buffer) > MAX_MESSAGE_SIZE:
                raise ValueError("Message too large.")

            if b"\n" in buffer:
                break

        if buffer:
            message = decode_message(bytes(buffer))
            self.on_message(message)

    def stop(self):
        """Close the server and clean up resources."""

        self.running = False

        if self.server is not None:
            self.server.close()
            self.server = None

        if self.runtime_dir is not None:
            self.runtime_dir.cleanup()
            self.runtime_dir = None
