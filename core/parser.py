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
    arguments: list[str] = field(default_factory=list)
    missing_flag_values: list[str] = field(default_factory=list)
    has_unknown_flags: bool = False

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

    def build_flag_map(self, definitions: list[dict]) -> dict:
        """Map canonical flags and aliases to their definitions."""

        flag_map = {}

        for definition in definitions:
            flag_map[definition["flag"]] = definition

            for alias in definition.get("aliases", []):
                flag_map[alias] = definition

        return flag_map

    def detect_arguments(
        self,
        definitions: list[dict],
        positional_count: int
    ) -> list[str]:
        """Detect argument presence without storing actual values."""

        detected = []

        ordered = sorted(
            definitions,
            key=lambda item: item["position"]
        )

        remaining = positional_count

        for definition in ordered:
            if remaining <= 0:
                break

            detected.append(definition["name"])

            if definition.get("multiple", False):
                break

            remaining -= 1

        return detected

    def parse(self, text: str) -> ParsedCommand:
        """Extract command metadata without storing argument values."""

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
        subcommand = None

        if remaining:
            subcommand = self.loader.get_subcommand(
                result.command,
                remaining[0]
            )

            if subcommand:
                result.subcommand = remaining.pop(0)

        # Collect flag and argument definitions.
        definitions = list(command.get("flags", []))

        argument_definitions = list(
            command.get("arguments", [])
        )

        if subcommand:
            definitions.extend(
                subcommand.get("flags", [])
            )

            argument_definitions = list(
                subcommand.get("arguments", [])
            )

        flag_map = self.build_flag_map(definitions)

        positional_count = 0
        options_enabled = True
        positional_detection_reliable = True
        index = 0

        while index < len(remaining):
            token = remaining[index]

            # Treat subsequent tokens as positional arguments.
            if options_enabled and token == "--":
                options_enabled = False
                index += 1
                continue

            # Detect positional arguments.
            if (
                not options_enabled
                or not token.startswith("-")
                or token == "-"
            ):
                if positional_detection_reliable:
                    positional_count += 1

                index += 1
                continue

            # Support equal-separated flag values.
            flag, separator, value = token.partition("=")

            definition = flag_map.get(flag)

            if definition is None:
                result.has_unknown_flags = True

                if flag not in result.unknown_flags:
                    result.unknown_flags.append(flag)

                # Unknown flags may consume subsequent tokens.
                positional_detection_reliable = False

                index += 1
                continue

            canonical_flag = definition["flag"]

            if canonical_flag not in result.flags:
                result.flags.append(canonical_flag)

            if definition.get("takes_value", False):
                has_value = False

                if separator:
                    has_value = bool(value)

                elif index + 1 < len(remaining):
                    next_token = remaining[index + 1]

                    if (
                        not next_token.startswith("-")
                        or next_token == "-"
                    ):
                        has_value = bool(next_token)
                        index += 1

                if not has_value:
                    if canonical_flag not in result.missing_flag_values:
                        result.missing_flag_values.append(
                            canonical_flag
                        )

            index += 1

        result.arguments = self.detect_arguments(
            argument_definitions,
            positional_count
        )

        return result