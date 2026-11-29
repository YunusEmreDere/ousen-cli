import sys

from integrations.terminals.manager import (
    detect_terminal,
    resolve_session_id
)

from ipc.session import get_socket_path
from ipc.readiness import is_server_ready
from version import __version__


def main() -> int:
    """Display the current OuSen session status."""

    print(f"OuSen CLI {__version__}")
    print()

    terminal = detect_terminal()

    print(f"Terminal    : {terminal}")

    try:
        session_id = resolve_session_id()
        socket_path = get_socket_path(session_id)

        ready = is_server_ready(socket_path)

        print(f"Session ID  : {session_id}")
        print(f"Socket      : {socket_path}")
        print(
            f"IPC Server  : "
            f"{'Running' if ready else 'Stopped'}"
        )

        return 0

    except (RuntimeError, ValueError, OSError) as error:

        print(f"Session     : Unavailable")
        print(f"Reason      : {error}")

        return 1


if __name__ == "__main__":
    sys.exit(main())