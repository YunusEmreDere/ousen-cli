import json
from dataclasses import asdict


PROTOCOL_VERSION = 1
MAX_MESSAGE_SIZE = 16384


def encode_message(parsed) -> bytes:
    """Encode parsed command metadata for IPC transmission."""

    data = asdict(parsed)

    message = {
        "protocol_version": PROTOCOL_VERSION,
        "type": "command_update",
        "command": data["command"] if data["supported"] else "",
        "subcommand": data["subcommand"],
        "flags": data["flags"],
        "supported": data["supported"]
    }

    return (json.dumps(message) + "\n").encode("utf-8")


def encode_shutdown_message() -> bytes:
    """Encode a graceful shutdown request."""

    message = {
        "protocol_version": PROTOCOL_VERSION,
        "type": "shutdown"
    }

    return (json.dumps(message) + "\n").encode("utf-8")


def decode_message(payload: bytes) -> dict:
    """Decode and validate an incoming IPC message."""

    if len(payload) > MAX_MESSAGE_SIZE:
        raise ValueError("Message too large.")

    message = json.loads(payload.decode("utf-8"))

    if not isinstance(message, dict):
        raise ValueError("Invalid message format.")

    if message.get("protocol_version") != PROTOCOL_VERSION:
        raise ValueError("Unsupported protocol version.")

    if message.get("type") not in {
        "command_update",
        "shutdown"
    }:
        raise ValueError("Unsupported message type.")

    return message