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
    ENABLE_COMMAND_PALETTE = False

    BINDINGS = [
        ("ctrl+q", "quit", "Quit"),
    ]

    GOLD = "#B39B65"
    GREEN = "#91AB76"
    BLUE = "#789B9B"
    RED = "#B85C50"
    TEXT = "#D4D9CE"
    MUTED = "#829087"
    BORDER = "#455B39"

    def __init__(self, live_mode: bool = False):
        super().__init__()

        self.live_mode = live_mode

        self.loader = CommandLoader()
        self.loader.load_all()

        self.parser = CommandParser(self.loader)
        self.validator = CommandValidator(self.loader)

        self.ipc_server = IPCServer(self.on_ipc_message)
        self.ipc_thread = None

        self.current_parsed = ParsedCommand()

    def compose(self) -> ComposeResult:
        """Build the application interface."""

        mode = "LIVE" if self.live_mode else "STANDALONE"

        brand = Text()

        brand.append(
            "OUSEN CLI",
            style=f"bold {self.GOLD}"
        )

        brand.append(
            f"  [{mode}]",
            style=f"bold {self.BLUE}"
        )

        brand.append(
            "\nLearn commands as you type.",
            style="#829087"
        )

        yield Static(
            brand,
            id="brand"
        )

        if not self.live_mode:
            yield Input(
                placeholder="Type a command...",
                id="command-input"
            )

        with VerticalScroll(id="guide"):
            yield Static(
                "",
                id="guide-content"
            )

        yield Footer()

    def on_mount(self):

        self.update_guide("")

        if self.live_mode:

            self.ipc_thread = Thread(
                target=self.ipc_server.start,
                name="ousen-ipc-server",
                daemon=False
            )

            self.ipc_thread.start()

        else:

            self.query_one("#command-input", Input).focus()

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

    def on_unmount(self):
        """Request IPC shutdown when the application closes."""

        if self.live_mode:
            self.ipc_server.running = False


    def render_guide(self, parsed: ParsedCommand) -> None:
        """Refresh the guide when the terminal size changes."""

        if self.is_mounted:
            self.render_guide(self.current_parsed)

    def render_section(self, content: Text, title: str) -> None:
        """Render a section heading with a responsive separator."""

        widget = self.query_one("#guide-content", Static)

        width = max(1, widget.size.width)

        content.append(
            f"{title}\n",
            style=f"bold {self.GOLD}"
        )

        content.append(
            "─" * width + "\n\n",
            style=self.BORDER
        )

    def render_welcome(self, content: Text) -> None:
        """Render the welcome screen."""

        self.render_section(
            content,
            "WELCOME TO OUSEN CLI"
        )

        if self.live_mode:
            description = (
                "Type a command in your terminal to explore "
                "its syntax, flags and usage."
            )
        else:
            description = (
                "Type a command above to explore "
                "its syntax, flags and usage."
            )

        content.append(
            f"{description}\n\n",
            style=self.TEXT
        )

        self.render_section(
            content,
            "SUPPORTED COMMANDS"
        )

        for name in sorted(self.loader.list_commands()):

            command = self.loader.get_command(name)

            content.append(
                f"{name}\n",
                style=f"bold {self.GREEN}"
            )

            content.append(
                f"  {command['description']}\n\n",
                style=self.TEXT
            )

    def render_flags(
        self,
        content: Text,
        definitions: list,
        selected_flags: list
    ) -> None:
        """Render available flags and highlight selected ones."""

        self.render_section(
            content,
            "COMMON FLAGS"
        )

        definitions = sorted(
            definitions,
            key=lambda item: item.get("priority", 0),
            reverse=True
        )

        for definition in definitions:

            flag = definition["flag"]
            selected = flag in selected_flags

            marker = "✓" if selected else " "

            style = (
                f"bold {self.GREEN}"
                if selected
                else f"bold {self.TEXT}"
            )

            content.append(
                f"{marker} {flag}",
                style=style
            )

            value_hint = definition.get("value_hint")

            if definition.get("takes_value") and value_hint:
                content.append(
                    f" {value_hint}",
                    style=self.BLUE
                )

            if definition.get("required"):
                content.append(
                    " [required]",
                    style=self.GOLD
                )

            content.append("\n")

            content.append(
                f"  {definition['description']}\n",
                style=self.TEXT
            )

            aliases = definition.get("aliases", [])

            if aliases:
                content.append(
                    f"  Aliases: {', '.join(aliases)}\n",
                    style=self.BLUE
                )

            content.append("\n")

    def render_validation(
        self,
        content: Text,
        validation
    ) -> None:
        """Render validation messages and warnings."""

        self.render_section(
            content,
            "VALIDATION"
        )

        for message in validation.messages:

            content.append(
                f"• {message}\n",
                style=self.BLUE
            )

        for flag in validation.missing_required:

            content.append(
                f"! Missing required flag: {flag}\n",
                style=self.RED
            )

        for warning in validation.warnings:

            content.append(
                f"! {warning}\n",
                style=self.GOLD
            )

        content.append(
            "\nChecks are limited to known flag metadata.\n\n",
            style=self.MUTED
        )

    def render_examples(
        self,
        content: Text,
        examples: list
    ) -> None:
        """Render example commands and descriptions."""

        if not examples:
            return

        self.render_section(
            content,
            "EXAMPLES"
        )

        for example in examples:

            content.append(
                f"{example['title']}\n",
                style=f"bold {self.TEXT}"
            )

            content.append(
                f"$ {example['command']}\n",
                style=self.GREEN
            )

            description = example.get("description")

            if description:
                content.append(
                    f"  {description}\n",
                    style=self.MUTED
                )

            content.append("\n")

    def render_guide(self, parsed: ParsedCommand) -> None:
        """Render command information and validation results."""

        self.current_parsed = parsed

        content = Text()

        widget = self.query_one(
            "#guide-content",
            Static
        )

        # Welcome screen

        if not parsed.command:

            self.render_welcome(content)

            widget.update(content)

            return

        # Unsupported command

        if not parsed.supported:

            self.render_section(
                content,
                "COMMAND NOT SUPPORTED"
            )

            content.append(
                f"'{parsed.command}' is not in the database yet.\n",
                style=self.BLUE
            )

            widget.update(content)

            return

        # Command information

        command = self.loader.get_command(parsed.command)

        subcommand = None

        if parsed.subcommand:

            subcommand = self.loader.get_subcommand(
                parsed.command,
                parsed.subcommand
            )

        content.append(
            command["title"].upper(),
            style=f"bold {self.GOLD}"
        )

        content.append(
            f" · v{command['version']}\n",
            style=self.MUTED
        )

        content.append(
            f"{command['category']}\n\n",
            style=self.BLUE
        )

        content.append(
            f"{command['description']}\n\n",
            style=self.TEXT
        )

        # Syntax

        self.render_section(
            content,
            "SYNTAX"
        )

        syntax = (
            subcommand["syntax"]
            if subcommand
            else command["syntax"]
        )

        content.append(
            f"{syntax}\n\n",
            style=self.GREEN
        )

        # Available subcommands

        if command.get("subcommands") and not subcommand:

            self.render_section(
                content,
                "AVAILABLE SUBCOMMANDS"
            )

            for item in command["subcommands"]:

                content.append(
                    f"{item['name']}\n",
                    style=f"bold {self.GREEN}"
                )

                content.append(
                    f"  {item['description']}\n\n",
                    style=self.TEXT
                )

        # Flag definitions

        definitions = list(
            command.get("flags", [])
        )

        if subcommand:

            definitions.extend(
                subcommand.get("flags", [])
            )

        self.render_flags(
            content,
            definitions,
            parsed.flags
        )

        # Validation

        validation = self.validator.validate(parsed)

        self.render_validation(
            content,
            validation
        )

        # Examples

        self.render_examples(
            content,
            command.get("examples", [])
        )

        # Update the guide

        widget.update(content)