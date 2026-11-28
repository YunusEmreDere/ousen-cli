import os
import socket
import stat
import fcntl

from pathlib import Path
from typing import Callable

from ipc.protocol import decode_message, MAX_MESSAGE_SIZE
from ipc.session import get_socket_path


class IPCServer:
    def __init__(
        self,
        on_message: Callable,
        session_id: str | None = None
    ):
        self.on_message = on_message
        self.session_id = session_id

        self.socket_path: Path | None = None
        self.server: socket.socket | None = None

        self.lock_file = None
        self.owns_socket = False
        self.running = False

    def acquire_lock(self):
        """Prevent multiple servers from using the same session."""

        lock_path = self.socket_path.with_suffix(".lock")

        fd = os.open(
            lock_path,
            os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW,
            0o600
        )

        self.lock_file = os.fdopen(fd, "r+")

        try:
            fcntl.flock(
                self.lock_file,
                fcntl.LOCK_EX | fcntl.LOCK_NB
            )
        except BlockingIOError:
            self.lock_file.close()
            self.lock_file = None

            raise RuntimeError(
                "An IPC server is already running for this session."
            )

    def prepare_socket(self):
        """Remove a stale socket after acquiring the session lock."""

        try:
            info = self.socket_path.lstat()
        except FileNotFoundError:
            return

        if not stat.S_ISSOCK(info.st_mode):
            raise RuntimeError("Invalid socket file.")

        if info.st_uid != os.getuid():
            raise RuntimeError("Invalid socket owner.")

        self.socket_path.unlink()

    def start(self):
        """Start the Unix domain socket server."""

        try:
            self.socket_path = get_socket_path(self.session_id)

            self.acquire_lock()
            self.prepare_socket()

            self.server = socket.socket(
                socket.AF_UNIX,
                socket.SOCK_STREAM
            )

            self.server.bind(str(self.socket_path))
            self.owns_socket = True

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

                    except (ValueError, OSError):
                        continue

        finally:
            self.stop()

    def handle_connection(self, connection):
        """Receive and decode an IPC message."""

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
        """Release server resources."""

        self.running = False

        if self.server is not None:
            self.server.close()
            self.server = None

        if self.owns_socket and self.socket_path is not None:
            self.socket_path.unlink(missing_ok=True)
            self.owns_socket = False

        if self.lock_file is not None:
            self.lock_file.close()
            self.lock_file = None