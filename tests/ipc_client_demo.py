import sys

from core.loader import CommandLoader
from core.parser import CommandParser
from ipc.client import IPCClient


def main():
    if len(sys.argv) != 2:
        print("Usage: python -m tests.ipc_client_demo <socket_path>")
        return

    loader = CommandLoader()
    loader.load_all()

    parser = CommandParser(loader)
    client = IPCClient(sys.argv[1])

    print("OuSen IPC Client")
    print("Type 'exit' to quit.\n")

    while True:
        try:
            text = input("ousen > ")

            if text.strip() == "exit":
                break

            parsed = parser.parse(text)

            if client.send(parsed):
                print("[OK] Metadata sent.")
            else:
                print("[ERROR] Server unavailable.")

        except (KeyboardInterrupt, EOFError):
            break


if __name__ == "__main__":
    main()
