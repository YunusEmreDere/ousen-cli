import sys

from core.loader import CommandLoader
from core.parser import CommandParser
from ipc.client import IPCClient


def main():
    """Forward sanitized command metadata to OuSen CLI."""

    if len(sys.argv) != 2:
        return

    loader = CommandLoader()
    loader.load_all()

    parser = CommandParser(loader)
    client = IPCClient(sys.argv[1])

    last_state = None

    try:
        for line in sys.stdin:
            command_text = line.rstrip("\n")

            parsed = parser.parse(command_text)

            state = (
                parsed.command if parsed.supported else "",
                parsed.subcommand,
                tuple(parsed.flags),
                parsed.supported
            )

            # Avoid sending unchanged metadata.
            if state == last_state:
                continue

            if client.send(parsed):
                last_state = state

    except (KeyboardInterrupt, BrokenPipeError):
        pass


if __name__ == "__main__":
    main()
