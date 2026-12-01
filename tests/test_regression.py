import os
import json
import unittest
import tempfile

from threading import Thread
from unittest.mock import patch

from core.loader import CommandLoader
from core.parser import CommandParser
from core.validator import CommandValidator, ValidationStatus

from ipc.protocol import (
    encode_message,
    decode_message,
    encode_shutdown_message,
    MAX_MESSAGE_SIZE,
)
from ipc.server import IPCServer
from ipc.client import IPCClient
from ipc.session import get_socket_path
from ipc.readiness import wait_for_server


class CoreRegressionTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.loader = CommandLoader()
        cls.loader.load_all()

        cls.parser = CommandParser(cls.loader)
        cls.validator = CommandValidator(cls.loader)

    def test_supported_command(self):
        parsed = self.parser.parse("nmap")

        self.assertTrue(parsed.supported)
        self.assertEqual(parsed.command, "nmap")

    def test_unsupported_command(self):
        parsed = self.parser.parse("unknown-command")

        self.assertFalse(parsed.supported)

    def test_positional_argument(self):
        parsed = self.parser.parse("nmap 127.0.0.1")

        self.assertIn("target", parsed.arguments)

    def test_flag_value_is_not_positional_argument(self):
        parsed = self.parser.parse("nmap -p 8080")

        self.assertNotIn("target", parsed.arguments)

    def test_missing_flag_value(self):
        parsed = self.parser.parse("nmap -p")

        self.assertIn("-p", parsed.missing_flag_values)

    def test_flag_alias(self):
        parsed = self.parser.parse("gobuster dir --url")

        self.assertIn("-u", parsed.flags)

    def test_subcommand_detection(self):
        parsed = self.parser.parse("gobuster dir")

        self.assertEqual(parsed.subcommand, "dir")

    def test_sudo_prefix(self):
        parsed = self.parser.parse("sudo nmap 127.0.0.1")

        self.assertEqual(parsed.command, "nmap")

    def test_complete_command(self):
        parsed = self.parser.parse("nmap -sV 127.0.0.1")
        result = self.validator.validate(parsed)

        self.assertEqual(
            result.status,
            ValidationStatus.RECOGNIZED
        )

    def test_incomplete_command(self):
        parsed = self.parser.parse("nmap -p")
        result = self.validator.validate(parsed)

        self.assertEqual(
            result.status,
            ValidationStatus.INCOMPLETE
        )

        self.assertIn("target", result.missing_arguments)
        self.assertIn("-p", result.missing_flag_values)

    def test_unknown_flag_warning(self):
        parsed = self.parser.parse("nmap --unknown")
        result = self.validator.validate(parsed)

        self.assertEqual(
            result.status,
            ValidationStatus.WARNING
        )

    def test_informational_command(self):
        parsed = self.parser.parse("nmap --help")
        result = self.validator.validate(parsed)

        self.assertEqual(
            result.status,
            ValidationStatus.RECOGNIZED
        )

    def test_protocol_round_trip(self):
        parsed = self.parser.parse("nmap -sV 127.0.0.1")
        message = decode_message(encode_message(parsed))

        self.assertEqual(message["command"], "nmap")
        self.assertIn("-sV", message["flags"])
        self.assertIn("target", message["arguments"])

    def test_sensitive_values_are_not_transmitted(self):
        parsed = self.parser.parse(
            "gobuster dir "
            "-u https://private.example "
            "-w /private/wordlist.txt"
        )

        payload = encode_message(parsed)

        self.assertNotIn(b"private.example", payload)
        self.assertNotIn(b"/private/wordlist.txt", payload)

    def test_unknown_flag_is_not_transmitted(self):
        parsed = self.parser.parse(
            "nmap --private-secret"
        )

        payload = encode_message(parsed)

        self.assertNotIn(b"private-secret", payload)

    def test_unsupported_command_privacy(self):
        parsed = self.parser.parse(
            "private-command private-value"
        )

        payload = encode_message(parsed)

        self.assertNotIn(b"private-command", payload)
        self.assertNotIn(b"private-value", payload)

    def test_invalid_protocol_version(self):
        payload = json.dumps({
            "protocol_version": 999,
            "type": "shutdown"
        }).encode()

        with self.assertRaises(ValueError):
            decode_message(payload)

    def test_oversized_message(self):
        payload = b"x" * (MAX_MESSAGE_SIZE + 1)

        with self.assertRaises(ValueError):
            decode_message(payload)

    def test_shutdown_message(self):
        message = decode_message(
            encode_shutdown_message()
        )

        self.assertEqual(message["type"], "shutdown")


class IPCLifecycleTests(unittest.TestCase):

    def setUp(self):
        self.runtime = tempfile.TemporaryDirectory()
        self.addCleanup(self.runtime.cleanup)

        self.environment = patch.dict(
            os.environ,
            {"XDG_RUNTIME_DIR": self.runtime.name}
        )

        self.environment.start()
        self.addCleanup(self.environment.stop)

    def test_stop_requested_before_start(self):
        server = IPCServer(
            lambda message: None,
            session_id="early-stop"
        )

        server.request_stop()

        thread = Thread(target=server.start, daemon=True)
        thread.start()
        thread.join(timeout=3)

        self.assertFalse(thread.is_alive())
        self.assertFalse(server.running)
        self.assertFalse(
            get_socket_path("early-stop").exists()
        )

    def test_server_lifecycle(self):
        server = IPCServer(
            lambda message: None,
            session_id="lifecycle-test"
        )

        socket_path = get_socket_path("lifecycle-test")

        thread = Thread(target=server.start, daemon=True)
        thread.start()

        try:
            wait_for_server(socket_path)

            self.assertTrue(socket_path.exists())

            self.assertEqual(
                socket_path.stat().st_mode & 0o777,
                0o600
            )

            client = IPCClient(socket_path)

            self.assertTrue(client.shutdown())

        finally:
            server.request_stop()
            thread.join(timeout=3)

        self.assertFalse(thread.is_alive())
        self.assertFalse(socket_path.exists())


if __name__ == "__main__":
    unittest.main()