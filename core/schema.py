"""Command database schema definitions."""

CURRENT_SCHEMA_VERSION = 1

SUPPORTED_SCHEMA_VERSIONS = frozenset({
    CURRENT_SCHEMA_VERSION
})


class SchemaValidationError(ValueError):
    """Raised when a command definition has an invalid schema."""


def validate_schema_version(data: dict) -> None:
    """Validate the schema version of a command definition."""

    if not isinstance(data, dict):
        raise SchemaValidationError(
            "Command definition must be a JSON object."
        )

    if "schema_version" not in data:
        raise SchemaValidationError(
            "Missing required field: schema_version"
        )

    version = data["schema_version"]

    if type(version) is not int:
        raise SchemaValidationError(
            "Schema version must be an integer."
        )

    if version not in SUPPORTED_SCHEMA_VERSIONS:
        raise SchemaValidationError(
            f"Unsupported schema version: {version}. "
            f"Supported versions: "
            f"{sorted(SUPPORTED_SCHEMA_VERSIONS)}"
        )