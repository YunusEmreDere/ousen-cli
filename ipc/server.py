import os
import stat
import fcntl
import socket
from pathlib import Path
from typing import Callable

from ipc.protocol import decode_message, MAX_MESSAGE_SIZE
from ipc.session import get_socket_path

from threading import Event


class IPCServer:

    def __init__(
        self,
        on_message: Callable,
        session_id: str | None = None
    ):
        self.on_message = on_message
        self.session_id = session_id

        self.socket_path: Path | None = None
        self.lock_path: Path | None = None

        self.lock_fd: int | None = None
        self.lock_acquired = False
        self.socket_bound = False

        self.server: socket.socket | None = None
        self.running = False
        self.stop_event = Event()

    def acquire_lock(self):
        """Prevent multiple servers from using the same session."""

        self.lock_fd = os.open(
            self.lock_path,
            os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW,
            0o600
        )

        info = os.fstat(self.lock_fd)

        if not stat.S_ISREG(info.st_mode):
            raise RuntimeError("Invalid session lock file.")

        if info.st_uid != os.getuid():
            raise RuntimeError("Invalid session lock owner.")

        if info.st_mode & 0o077:
            raise RuntimeError("Insecure session lock permissions.")

        try:
            fcntl.flock(
                self.lock_fd,
                fcntl.LOCK_EX | fcntl.LOCK_NB
            )

            self.lock_acquired = True

        except BlockingIOError as error:
            raise RuntimeError(
                "An IPC server is already running for this session."
            ) from error

    def remove_stale_socket(self):
        """Remove an abandoned socket after acquiring the lock."""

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
        """Start the session-specific IPC server."""

        self.socket_path = get_socket_path(self.session_id)
        self.lock_path = self.socket_path.with_suffix(".lock")

        try:
            self.acquire_lock()
            self.remove_stale_socket()

            self.server = socket.socket(
                socket.AF_UNIX,
                socket.SOCK_STREAM
            )

            self.server.bind(str(self.socket_path))
            self.socket_bound = True

            os.chmod(self.socket_path, 0o600)

            self.server.listen(5)
            self.server.settimeout(0.5)

            self.running = True

            while self.running and not self.stop_event.is_set():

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

    def request_stop(self):
        """Request shutdown without interrupting server cleanup."""

        self.stop_event.set()

    def stop(self):
        """Release server resources and the session lock."""

        self.stop_event.set()
        self.running = False

        try:
            if self.server is not None:
                self.server.close()
                self.server = None

            if self.socket_bound:
                self.socket_path.unlink(missing_ok=True)
                self.socket_bound = False

        finally:
            if self.lock_fd is not None:

                try:
                    if self.lock_acquired:
                        fcntl.flock(
                            self.lock_fd,
                            fcntl.LOCK_UN
                        )

                finally:
                    os.close(self.lock_fd)

                    self.lock_fd = None
                    self.lock_acquired = False