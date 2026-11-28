import json
from dataclasses import asdict

from core.parser import ParsedCommand


PROTOCOL_VERSION = 1
MAX_MESSAGE_SIZE = 16384


def encode_message(parsed: ParsedCommand) -> bytes:
    """Encode sanitized command metadata."""

    data = asdict(parsed)

    message = {
        "protocol_version": PROTOCOL_VERSION,
        "type": "command_update",
        "command": data["command"] if data["supported"] else "",
        "subcommand": data["subcommand"],
        "flags": data["flags"],
        "supported": data["supported"]
    }

    return (
        json.dumps(message) + "\n"
    ).encode("utf-8")


def decode_message(data: bytes) -> dict:
    """Decode and validate an IPC message."""

    if len(data) > MAX_MESSAGE_SIZE:
        raise ValueError("Message exceeds maximum size.")

    message = json.loads(data.decode("utf-8"))

    if not isinstance(message, dict):
        raise ValueError("Invalid message format.")

    if message.get("protocol_version") != PROTOCOL_VERSION:
        raise ValueError("Unsupported protocol version.")

    if message.get("type") != "command_update":
        raise ValueError("Unknown message type.")

    return message
