import shlex
from dataclasses import dataclass, field
from pathlib import Path

from core.loader import CommandLoader


@dataclass
class ParsedCommand:
    """Represents a parsed terminal command."""

    command: str = ""
    subcommand: str | None = None
    flags: list[str] = field(default_factory=list)
    unknown_flags: list[str] = field(default_factory=list)
    supported: bool = False


class CommandParser:
    """Parses terminal input using command definitions."""

    def __init__(self, loader: CommandLoader):
        self.loader = loader

    def tokenize(self, text: str) -> list[str]:
        """Split terminal input into tokens."""

        try:
            return shlex.split(text)
        except ValueError:
            # Allow partially typed input.
            return text.split()

    def parse(self, text: str) -> ParsedCommand:
        """Extract command, subcommand and flags."""

        result = ParsedCommand()
        tokens = self.tokenize(text.strip())

        if not tokens:
            return result

        # Support commands prefixed with sudo.
        if tokens[0] == "sudo":
            tokens = tokens[1:]

        if not tokens:
            return result

        result.command = Path(tokens[0]).name

        command = self.loader.get_command(result.command)

        if command is None:
            return result

        result.supported = True
        remaining = tokens[1:]

        # Detect subcommand.
        if remaining:
            subcommand = self.loader.get_subcommand(
                result.command,
                remaining[0]
            )

            if subcommand:
                result.subcommand = remaining.pop(0)

        # Build flag definitions.
        definitions = list(command.get("flags", []))

        if result.subcommand:
            subcommand = self.loader.get_subcommand(
                result.command,
                result.subcommand
            )

            definitions.extend(
                subcommand.get("flags", [])
            )

        flag_map = {}

        for definition in definitions:
            flag_map[definition["flag"]] = definition

            for alias in definition.get("aliases", []):
                flag_map[alias] = definition

        # Extract flags without storing their values.
        index = 0

        while index < len(remaining):
            token = remaining[index]

            if token == "--":
                break

            if not token.startswith("-") or token == "-":
                index += 1
                continue

            flag, separator, _ = token.partition("=")
            definition = flag_map.get(flag)

            if definition:
                canonical_flag = definition["flag"]

                if canonical_flag not in result.flags:
                    result.flags.append(canonical_flag)

                if definition.get("takes_value") and not separator:
                    if (
                        index + 1 < len(remaining)
                        and not remaining[index + 1].startswith("-")
                    ):
                        index += 1

            else:
                if flag not in result.unknown_flags:
                    result.unknown_flags.append(flag)

            index += 1

        return result
