from dataclasses import dataclass, field

from core.loader import CommandLoader
from core.parser import ParsedCommand


@dataclass
class ValidationResult:
    """Represents command validation results."""

    supported: bool = False
    missing_required: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    messages: list[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return self.supported and not self.missing_required


class CommandValidator:
    """Validates parsed commands against command definitions."""

    def __init__(self, loader: CommandLoader):
        self.loader = loader

    def validate(self, parsed: ParsedCommand) -> ValidationResult:
        result = ValidationResult(
            supported=parsed.supported
        )

        if not parsed.command:
            return result

        if not parsed.supported:
            result.warnings.append(
                "Command is not supported yet."
            )
            return result

        command = self.loader.get_command(parsed.command)

        result.messages.append("Command recognized.")

        definitions = list(command.get("flags", []))

        if parsed.subcommand:
            subcommand = self.loader.get_subcommand(
                parsed.command,
                parsed.subcommand
            )

            if subcommand:
                result.messages.append(
                    "Subcommand recognized."
                )

                definitions.extend(
                    subcommand.get("flags", [])
                )

        # Help and version requests do not require other flags.
        informational_flags = {"--help", "-h", "--version", "-V"}

        if informational_flags.intersection(parsed.flags):
            result.messages.append(
                "Informational command."
            )
            return result

        # Check whether required flags are present.
        for definition in definitions:
            flag = definition["flag"]

            if definition.get("required", False):
                if flag not in parsed.flags:
                    result.missing_required.append(flag)

        # Unknown flags may simply be missing from the database.
        for flag in parsed.unknown_flags:
            result.warnings.append(
                f"Parameter not in database: {flag}"
            )

        if command.get("subcommands") and not parsed.subcommand:
            result.warnings.append(
                "No supported subcommand selected."
            )

        if result.missing_required:
            result.messages.append(
                "Required parameters are missing."
            )
        else:
            result.messages.append(
                "No missing required flags detected."
            )

        return result
