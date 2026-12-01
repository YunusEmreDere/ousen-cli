from dataclasses import dataclass, field
from enum import Enum

from core.loader import CommandLoader
from core.parser import ParsedCommand


class ValidationStatus(str, Enum):
    """Represents the current command validation state."""

    READY = "READY"
    UNSUPPORTED = "UNSUPPORTED"
    INCOMPLETE = "INCOMPLETE"
    WARNING = "WARNING"
    RECOGNIZED = "RECOGNIZED"
    CONFLICT = "CONFLICT"


@dataclass
class ValidationResult:
    """Represents command validation results."""

    supported: bool = False

    missing_required: list[str] = field(default_factory=list)
    missing_arguments: list[str] = field(default_factory=list)
    missing_flag_values: list[str] = field(default_factory=list)

    warnings: list[str] = field(default_factory=list)
    messages: list[str] = field(default_factory=list)

    status: ValidationStatus = ValidationStatus.READY

    @property
    def is_valid(self) -> bool:
        """Check whether all known required elements are present."""

        return self.status == ValidationStatus.RECOGNIZED


class CommandValidator:
    """Validates parsed commands against command definitions."""

    def __init__(self, loader: CommandLoader):
        self.loader = loader

    def validate(self, parsed: ParsedCommand) -> ValidationResult:
        result = ValidationResult(
            supported=parsed.supported
        )

        # Handle empty input.
        if not parsed.command:
            return result

        # Handle unsupported commands.
        if not parsed.supported:
            result.status = ValidationStatus.UNSUPPORTED

            result.warnings.append(
                "Command is not supported yet."
            )

            return result

        command = self.loader.get_command(parsed.command)

        result.messages.append("Command recognized.")

        # Collect command-level definitions.
        definitions = list(command.get("flags", []))

        argument_definitions = list(
            command.get("arguments", [])
        )

        subcommand = None

        # Collect subcommand-level definitions.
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

                argument_definitions = list(
                    subcommand.get("arguments", [])
                )

        # Detect informational requests.
        informational_flags = {
            "--help",
            "-h",
            "--version",
            "-V"
        }

        informational = bool(
            informational_flags.intersection(parsed.flags)
        )

        # Report unknown flags without exposing their raw values.
        if parsed.unknown_flags or parsed.has_unknown_flags:
            result.warnings.append(
                "One or more parameters are not in the database."
            )

        # Check missing flag values.
        result.missing_flag_values = list(
            parsed.missing_flag_values
        )

        if informational:
            result.messages.append(
                "Informational command."
            )

        else:
            # Check required flags.
            for definition in definitions:
                flag = definition["flag"]

                if definition.get("required", False):
                    if flag not in parsed.flags:
                        result.missing_required.append(flag)

            # Check required positional arguments.
            if not (parsed.unknown_flags or parsed.has_unknown_flags):
                for definition in argument_definitions:
                    name = definition["name"]

                    if definition.get("required", False):
                        if name not in parsed.arguments:
                            result.missing_arguments.append(name)

            else:
                if argument_definitions:
                    result.warnings.append(
                        "Argument presence could not be fully verified."
                    )

            # Check subcommand selection.
            if command.get("subcommands") and not subcommand:
                result.warnings.append(
                    "No supported subcommand selected."
                )

        # Generate validation messages.
        if result.missing_required:
            result.messages.append(
                "Required parameters are missing."
            )

        if result.missing_arguments:
            result.messages.append(
                "Required arguments are missing."
            )

        if result.missing_flag_values:
            result.messages.append(
                "Some parameters require values."
            )

        # Determine the overall validation status.
        if (
            result.missing_required
            or result.missing_arguments
            or result.missing_flag_values
        ):
            result.status = ValidationStatus.INCOMPLETE

        elif result.warnings:
            result.status = ValidationStatus.WARNING

        else:
            result.status = ValidationStatus.RECOGNIZED

            if not informational:
                result.messages.append(
                    "All known required elements present."
                )

        return result