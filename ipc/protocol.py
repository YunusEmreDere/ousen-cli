import json


PROTOCOL_VERSION = 2
MAX_MESSAGE_SIZE = 16384


def encode_message(parsed) -> bytes:
    """Encode sanitized command metadata for IPC transmission."""

    supported = parsed.supported

    message = {
        "protocol_version": PROTOCOL_VERSION,
        "type": "command_update",
        "command": parsed.command if supported else "",
        "subcommand": parsed.subcommand if supported else None,
        "flags": parsed.flags if supported else [],
        "arguments": parsed.arguments if supported else [],
        "missing_flag_values": (
            parsed.missing_flag_values if supported else []
        ),
        "has_unknown_flags": (
            bool(parsed.has_unknown_flags or parsed.unknown_flags)
            if supported
            else False
        ),
        "has_command": bool(parsed.command),
        "supported": supported
    }

    return (json.dumps(message) + "\n").encode("utf-8")


def encode_shutdown_message() -> bytes:
    """Encode a graceful shutdown request."""

    message = {
        "protocol_version": PROTOCOL_VERSION,
        "type": "shutdown"
    }

    return (json.dumps(message) + "\n").encode("utf-8")


def validate_command_update(message: dict) -> None:
    """Validate the structure of a command update."""

    if not isinstance(message.get("command"), str):
        raise ValueError("Invalid command field.")

    subcommand = message.get("subcommand")

    if subcommand is not None and not isinstance(subcommand, str):
        raise ValueError("Invalid subcommand field.")

    list_fields = (
        "flags",
        "arguments",
        "missing_flag_values"
    )

    for field in list_fields:
        value = message.get(field)

        if not isinstance(value, list):
            raise ValueError(f"Invalid {field} field.")

        if not all(isinstance(item, str) for item in value):
            raise ValueError(f"Invalid items in {field}.")

    boolean_fields = (
        "supported",
        "has_unknown_flags",
        "has_command"
    )

    for field in boolean_fields:
        if type(message.get(field)) is not bool:
            raise ValueError(f"Invalid {field} field.")

    if message["supported"]:
        if not message["command"] or not message["has_command"]:
            raise ValueError("Missing supported command.")

    else:
        if (
            message["command"]
            or message["subcommand"] is not None
            or message["flags"]
            or message["arguments"]
            or message["missing_flag_values"]
            or message["has_unknown_flags"]
        ):
            raise ValueError("Invalid unsupported command metadata.")


def decode_message(payload: bytes) -> dict:
    """Decode and validate an incoming IPC message."""

    if len(payload) > MAX_MESSAGE_SIZE:
        raise ValueError("Message too large.")

    message = json.loads(payload.decode("utf-8"))

    if not isinstance(message, dict):
        raise ValueError("Invalid message format.")

    version = message.get("protocol_version")

    if type(version) is not int or version != PROTOCOL_VERSION:
        raise ValueError("Unsupported protocol version.")

    message_type = message.get("type")

    if message_type == "command_update":
        validate_command_update(message)

    elif message_type != "shutdown":
        raise ValueError("Unsupported message type.")

    return message