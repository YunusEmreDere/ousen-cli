import sys

from integrations.terminals.manager import (
    detect_terminal,
    resolve_session_id
)

from ipc.session import get_socket_path


def main():
    """Resolve terminal and session information."""

    if len(sys.argv) != 2:
        print(
            "Usage: resolve [terminal|session|socket]",
            file=sys.stderr
        )
        return 1

    action = sys.argv[1]

    try:
        if action == "terminal":
            print(detect_terminal())

        elif action == "session":
            print(resolve_session_id())

        elif action == "socket":
            session_id = resolve_session_id()
            print(get_socket_path(session_id))

        else:
            print("Unknown action.", file=sys.stderr)
            return 1

    except (RuntimeError, ValueError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())