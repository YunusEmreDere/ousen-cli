from threading import Thread

from rich.text import Text

from textual.app import App, ComposeResult
from textual.containers import VerticalScroll
from textual.widgets import Input, Static, Footer

from core.loader import CommandLoader
from core.parser import CommandParser, ParsedCommand
from core.validator import CommandValidator

from ipc.server import IPCServer


class OuSenApp(App):
    """Interactive command learning interface."""

    CSS_PATH = "theme.tcss"

    TITLE = "OuSen CLI"

    BINDINGS = [
        ("ctrl+q", "quit", "Quit"),
    ]

    GOLD = "#B39B65"
    GREEN = "#91AB76"
    BLUE = "#789B9B"
    RED = "#B85C50"
    TEXT = "#D4D9CE"

    def __init__(self):
        super().__init__()

        self.loader = CommandLoader()
        self.loader.load_all()

        self.parser = CommandParser(self.loader)
        self.validator = CommandValidator(self.loader)

        self.ipc_server = IPCServer(self.on_ipc_message)
        self.ipc_thread = None

    def compose(self) -> ComposeResult:
        """Build the application interface."""

        yield Static(
            "OUSEN CLI\nLearn commands as you type.",
            id="brand"
        )

        yield Input(
            placeholder="Type a command...",
            id="command-input"
        )

        with VerticalScroll(id="guide"):
            yield Static(id="guide-content")

        yield Footer()

    def on_mount(self) -> None:
        """Initialize the interface and start IPC."""

        self.update_guide("")
        self.query_one("#command-input", Input).focus()

        self.ipc_thread = Thread(
            target=self.ipc_server.start,
            daemon=False,
            name="ousen-ipc-server"
        )

        self.ipc_thread.start()

    def on_input_changed(self, event: Input.Changed) -> None:
        """Update the guide when local input changes."""

        self.update_guide(event.value)

    def update_guide(self, command_text: str) -> None:
        """Parse local input and update the guide."""

        parsed = self.parser.parse(command_text)
        self.render_guide(parsed)

    def on_ipc_message(self, message: dict) -> None:
        """Handle incoming command metadata."""

        command = message.get("command", "")
        subcommand = message.get("subcommand")

        if message.get("type") == "shutdown":
            try:
                self.call_from_thread(self.exit)
            except RuntimeError:
                pass

            return

        if not isinstance(command, str):
            return

        if subcommand is not None and not isinstance(subcommand, str):
            return

        definition = self.loader.get_command(command)

        if definition is None:
            parsed = ParsedCommand()

        else:
            flags = message.get("flags", [])

            if not isinstance(flags, list):
                return

            definitions = list(
                definition.get("flags", [])
            )

            if subcommand:
                sub_definition = self.loader.get_subcommand(
                    command,
                    subcommand
                )

                if sub_definition is None:
                    return

                definitions.extend(
                    sub_definition.get("flags", [])
                )

            allowed_flags = {
                item["flag"] for item in definitions
            }

            parsed = ParsedCommand(
                command=command,
                subcommand=subcommand,
                flags=[
                    flag for flag in flags
                    if isinstance(flag, str)
                    and flag in allowed_flags
                ],
                supported=True
            )

        try:
            self.call_from_thread(
                self.render_guide,
                parsed
            )
        except RuntimeError:
            # The application may already be shutting down.
            return

    def on_unmount(self) -> None:
        """Request IPC shutdown when the application closes."""

        self.ipc_server.running = False

    def render_guide(self, parsed: ParsedCommand) -> None:
        """Render command information and validation results."""

        validation = self.validator.validate(parsed)

        content = Text()

        # Welcome screen
        if not parsed.command:
            content.append(
                "WELCOME TO OUSEN CLI\n\n",
                style=f"bold {self.GOLD}"
            )

            content.append(
                "Type a command to explore its syntax, "
                "flags and usage.\n\n"
            )

            content.append(
                "SUPPORTED COMMANDS\n\n",
                style=f"bold {self.GOLD}"
            )

            for name in self.loader.list_commands():
                command = self.loader.get_command(name)

                content.append(
                    f"  {name:<14}",
                    style=f"bold {self.GREEN}"
                )

                content.append(
                    f"{command['description']}\n"
                )

            self.query_one(
                "#guide-content", Static
            ).update(content)

            return

        # Unsupported command
        if not parsed.supported:
            content.append(
                "COMMAND NOT SUPPORTED\n\n",
                style=f"bold {self.GOLD}"
            )

            content.append(
                f"'{parsed.command}' is not in the database yet.",
                style=self.BLUE
            )

            self.query_one(
                "#guide-content", Static
            ).update(content)

            return

        command = self.loader.get_command(parsed.command)

        subcommand = None

        if parsed.subcommand:
            subcommand = self.loader.get_subcommand(
                parsed.command,
                parsed.subcommand
            )

        # Command information
        content.append(
            command["title"].upper(),
            style=f"bold {self.GOLD}"
        )

        content.append(
            f"  v{command['version']}\n",
            style=self.BLUE
        )

        content.append(
            f"{command['category']}\n\n",
            style=self.BLUE
        )

        content.append(
            f"{command['description']}\n\n"
        )

        # Syntax
        content.append(
            "SYNTAX\n",
            style=f"bold {self.GOLD}"
        )

        syntax = (
            subcommand["syntax"]
            if subcommand
            else command["syntax"]
        )

        content.append(
            f"  {syntax}\n\n",
            style=self.GREEN
        )

        # Available subcommands
        if command.get("subcommands") and not subcommand:
            content.append(
                "AVAILABLE SUBCOMMANDS\n\n",
                style=f"bold {self.GOLD}"
            )

            for item in command["subcommands"]:
                content.append(
                    f"  {item['name']:<14}",
                    style=self.GREEN
                )

                content.append(
                    f"{item['description']}\n"
                )

            content.append("\n")

        # Flag definitions
        definitions = list(command.get("flags", []))

        if subcommand:
            definitions.extend(
                subcommand.get("flags", [])
            )

        definitions.sort(
            key=lambda item: item.get("priority", 0),
            reverse=True
        )

        # Common flags
        content.append(
            "COMMON FLAGS\n\n",
            style=f"bold {self.GOLD}"
        )

        for definition in definitions:
            flag = definition["flag"]
            selected = flag in parsed.flags

            marker = "✓" if selected else " "

            style = (
                f"bold {self.GREEN}"
                if selected
                else self.TEXT
            )

            content.append(
                f"  {marker} {flag:<16}",
                style=style
            )

            content.append(
                definition["description"],
                style=style
            )

            if definition.get("required"):
                content.append(
                    " [required]",
                    style=self.GOLD
                )

            content.append("\n")

            aliases = definition.get("aliases", [])

            if aliases:
                content.append(
                    f"      Aliases: {', '.join(aliases)}\n",
                    style=self.BLUE
                )

        # Validation
        content.append(
            "\nVALIDATION\n\n",
            style=f"bold {self.GOLD}"
        )

        for message in validation.messages:
            content.append(
                f"  • {message}\n",
                style=self.BLUE
            )

        for flag in validation.missing_required:
            content.append(
                f"  ! Missing required flag: {flag}\n",
                style=self.RED
            )

        for warning in validation.warnings:
            content.append(
                f"  ! {warning}\n",
                style=self.GOLD
            )

        # Examples
        content.append(
            "\nEXAMPLES\n\n",
            style=f"bold {self.GOLD}"
        )

        for example in command.get("examples", []):
            content.append(
                f"  {example['title']}\n"
            )

            content.append(
                f"  $ {example['command']}\n\n",
                style=self.GREEN
            )

        # Update the guide
        self.query_one(
            "#guide-content", Static
        ).update(content)