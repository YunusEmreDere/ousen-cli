from core.loader import CommandLoader


def main():
    """Display all supported command-line tools."""

    loader = CommandLoader()
    loader.load_all()

    commands = sorted(loader.list_commands())

    print("OuSen CLI - Supported Tools")
    print()

    for name in commands:

        command = loader.get_command(name)

        title = command.get("title", name)
        version = command.get("version", "Unknown")
        category = command.get("category", "General")

        print(f"  {name}")
        print(f"    Name     : {title}")
        print(f"    Version  : {version}")
        print(f"    Category : {category}")
        print()

    print(f"Total supported tools: {len(commands)}")


if __name__ == "__main__":
    main()