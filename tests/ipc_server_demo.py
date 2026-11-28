from ipc.server import IPCServer


def on_message(message: dict):
    print("\n--- MESSAGE RECEIVED ---")

    print(f"Command:    {message['command']}")
    print(f"Subcommand: {message['subcommand']}")
    print(f"Flags:      {message['flags']}")
    print(f"Supported:  {message['supported']}")


def main():
    server = IPCServer(on_message)

    try:
        server.start()

    except KeyboardInterrupt:
        print("\nStopping OuSen IPC Server.")

    finally:
        server.stop()


if __name__ == "__main__":
    main()
