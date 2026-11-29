import sys
import time

from integrations.terminals.manager import resolve_session_id
from ipc.session import get_socket_path
from ipc.client import IPCClient
from ipc.readiness import is_server_ready


def main() -> int:
    """Stop the guide panel for the current session."""

    try:
        session_id = resolve_session_id()
        socket_path = get_socket_path(session_id)

        if not is_server_ready(socket_path):
            print("OuSen CLI panel is not running.")
            return 0

        client = IPCClient(socket_path)

        if not client.shutdown():
            raise RuntimeError(
                "Unable to send shutdown request."
            )

        deadline = time.monotonic() + 5.0

        while time.monotonic() < deadline:

            if not socket_path.exists():
                print("OuSen CLI panel stopped.")
                return 0

            time.sleep(0.1)

        raise RuntimeError(
            "OuSen panel did not complete shutdown."
        )

    except (RuntimeError, ValueError, OSError) as error:

        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())