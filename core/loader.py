import json
from pathlib import Path

from core.schema import validate_schema_version


class CommandLoader:
    """Loads command definitions from JSON files."""

    def __init__(self, commands_dir=None):
        project_root = Path(__file__).resolve().parent.parent

        self.commands_dir = (
            Path(commands_dir)
            if commands_dir
            else project_root / "commands"
        )

        self.commands = {}

    def load_all(self):
        """Load all command definitions."""

        if not self.commands_dir.is_dir():
            raise FileNotFoundError(
                f"Command directory not found: {self.commands_dir}"
            )

        loaded_commands = {}

        for file_path in sorted(self.commands_dir.glob("*.json")):
            try:
                with file_path.open("r", encoding="utf-8") as file:
                    data = json.load(file)

                validate_schema_version(data)

                name = data["name"]

                if name in loaded_commands:
                    raise ValueError(
                        f"Duplicate command: {name}"
                    )

                loaded_commands[name] = data

            except (
                OSError,
                json.JSONDecodeError,
                KeyError,
                ValueError
            ) as error:
                raise ValueError(
                    f"Failed to load {file_path.name}: {error}"
                ) from error

        self.commands = loaded_commands

        return self.commands

    def get_command(self, name):
        """Return a command definition by name."""

        return self.commands.get(name)

    def get_subcommand(self, command_name, subcommand_name):
        """Return a subcommand definition."""

        command = self.get_command(command_name)

        if command is None:
            return None

        for subcommand in command.get("subcommands", []):
            if subcommand["name"] == subcommand_name:
                return subcommand

        return None

    def list_commands(self):
        """Return all supported command names."""

        return sorted(self.commands.keys())

    def is_supported(self, name):
        """Check whether a command is supported."""

        return name in self.commands