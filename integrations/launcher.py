import sys
from pathlib import Path

from integrations.terminals import kitty
from integrations.terminals.manager import (
    detect_terminal,
    resolve_session_id
)

from ipc.session import get_socket_path
from ipc.readiness import (
    is_server_ready,
    wait_for_server
)


def main() -> int:
    """Launch the guide panel for the current session."""

    project_root = Path(__file__).resolve().parent.parent
    python_path = Path(sys.executable)

    try:
        terminal = detect_terminal()
        session_id = resolve_session_id()
        socket_path = get_socket_path(session_id)

        if is_server_ready(socket_path):
            print("OuSen CLI panel is already running.")
            return 0

        if terminal == "kitty":

            panel_id = kitty.launch_panel(
                session_id=session_id,
                python_path=python_path,
                project_root=project_root
            )

        else:
            raise RuntimeError(
                "Automatic panel launch is not supported "
                "for this terminal."
            )

        if not wait_for_server(socket_path):
            raise RuntimeError(
                "OuSen IPC server did not become ready."
            )

        print("OuSen CLI panel launched.")
        print(f"Session ID: {session_id}")
        print(f"Panel ID: {panel_id}")
        print("IPC server: Ready")

        return 0

    except (
        RuntimeError,
        ValueError,
        OSError,
        TimeoutError
    ) as error:

        print(f"Error: {error}", file=sys.stderr)
        return 1

    except Exception as error:

        print(f"Launch failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())