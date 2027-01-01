"""Local Web protocol and one-response lifecycle fixtures; no real diagnostics."""
from __future__ import annotations

import http.client
import io
import json
import socket
import threading
import unittest
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import patch

from netscope import web


TARGET = "fixture.invalid"
PAYLOAD = json.dumps({"action": "summary", "host": TARGET}).encode()
RESULT = {"host": TARGET, "text": "Натиҷа"}
FAILURE = {"ok": False, "error": "Diagnostic failed unexpectedly."}
PROBES = (
    "netscope.web.diagnose", "netscope.web.cli.build_report",
    "netscope.web.cli.dns_lookup", "netscope.web.cli.check_port",
    "netscope.web.cli.ping_host", "netscope.web.cli.ipv6_check",
    "netscope.web.cli.traceroute_host",
)


def raw_request(body=PAYLOAD, *, method="POST", target="/api/run", port=8765,
                origins=(), declared_length=None):
    fields = [("Host", f"localhost:{port}")]
    fields.extend(("Origin", origin) for origin in origins)
    if method == "POST":
        fields.extend((("Content-Type", "application/json"),
                       ("Content-Length", str(len(body) if declared_length is None else declared_length))))
    return (f"{method} {target} HTTP/1.0\r\n" +
            "".join(f"{key}: {value}\r\n" for key, value in fields) +
            "\r\n").encode("ascii") + (body if method == "POST" else b"")


class FaultReader(io.BytesIO):
    def __init__(self, input_bytes, read_error=None):
        super().__init__(input_bytes)
        self.read_error = read_error
        self.body_start = input_bytes.index(b"\r\n\r\n") + 4

    def readinto(self, target):
        # The deadline-aware buffer now reads through readinto, not read.
        # Deliver the headers first, then fail exactly the body transport.
        if self.read_error is not None:
            remaining = self.body_start - self.tell()
            if remaining <= 0:
                raise self.read_error
            target = memoryview(target)[:remaining]
        return super().readinto(target)

    def read(self, length=-1):
        if self.read_error is not None:
            raise self.read_error
        return super().read(length)


class AcceptedSocket:
    """Deterministic substitute for one accepted local connection.

    Uses the real StreamRequestHandler setup/finish and _SocketWriter.
    """

    def __init__(self, input_bytes, *, read_error=None, fail_write_at=None):
        self.reader = FaultReader(input_bytes, read_error)
        self.timeouts = []
        self.write_attempts = []
        self.output = bytearray()
        self.fail_write_at = fail_write_at

    def settimeout(self, value):
        self.timeouts.append(value)

    def makefile(self, mode, buffering):
        assert mode == "rb"
        return self.reader

    def sendall(self, data):
        self.write_attempts.append(bytes(data))
        if (self.fail_write_at is not None
                and len(self.write_attempts) >= self.fail_write_at):
            raise BrokenPipeError("synthetic disconnected client")
        self.output.extend(data)


class QuietHandler(web.Handler):
    def log_message(self, *_):
        pass


def handle(connection):
    return QuietHandler(connection, ("127.0.0.1", 32456), SimpleNamespace(server_port=8765))


def decode_wire(wire):
    header, payload = bytes(wire).split(b"\r\n\r\n", 1)
    status, *lines = header.decode("iso-8859-1").split("\r\n")
    fields = dict(line.split(": ", 1) for line in lines)
    assert fields["Content-Type"] == "application/json; charset=utf-8"
    assert int(fields["Content-Length"]) == len(payload)
    def reject_constant(_):
        raise AssertionError("nonstandard JSON value on the wire")
    return int(status.split()[1]), json.loads(payload.decode("utf-8"), parse_constant=reject_constant)


class ProtocolReliabilityTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        for name in ("socket.socket", "socket.getaddrinfo", "socket.create_connection", "subprocess.Popen"):
            stack.enter_context(patch(name, side_effect=AssertionError("nonlocal I/O forbidden")))
        stack.enter_context(patch.object(web, "_request_times", {}))
        self.probes = [stack.enter_context(patch(name, return_value=RESULT)) for name in PROBES]
        self.summary = self.probes[1]

    def reset_probes(self):
        for probe in self.probes:
            probe.reset_mock()

    def no_probes(self):
        for probe in self.probes:
            probe.assert_not_called()

    def send(self, *args, **kwargs):
        connection = AcceptedSocket(raw_request(*args, **kwargs))
        handle(connection)
        self.assertTrue(connection.reader.closed)
        return decode_wire(connection.output)

    def test_accepted_socket_has_positive_inactivity_timeout(self):
        connection = AcceptedSocket(raw_request(method="GET", target="/api/health"))
        handle(connection)
        # Setup, actual buffered read and independent response each use a
        # positive timeout. Additional raw reads are permitted, but none may
        # exceed the handler's configured inactivity bound.
        self.assertGreaterEqual(len(connection.timeouts), 3)
        self.assertEqual(connection.timeouts[0], web.Handler.timeout)
        self.assertEqual(connection.timeouts[-1], web.Handler.timeout)
        self.assertTrue(all(0 < timeout <= web.Handler.timeout for timeout in connection.timeouts))
        self.assertTrue(connection.reader.closed)
        self.assertEqual(decode_wire(connection.output)[0], 200)
        self.no_probes()

    def test_optional_terminal_logging_failure_does_not_prevent_response(self):
        errors=(OSError("fixture closed log"),
                UnicodeEncodeError("ascii", "é", 0, 1, "fixture"))
        for error in errors:
            with self.subTest(error=type(error)):
                connection=AcceptedSocket(raw_request(method="GET", target="/api/health"))
                with patch("builtins.print", side_effect=error):
                    web.Handler(connection, ("127.0.0.1", 32456), SimpleNamespace(server_port=8765))
                self.assertTrue(connection.reader.closed)
                self.assertEqual(decode_wire(connection.output)[0], 200)
                self.no_probes()

    def test_incomplete_read_transport_error_is_not_a_diagnostic_failure(self):
        for error in (TimeoutError("fixture timeout"), ConnectionResetError("fixture reset")):
            with self.subTest(error=type(error)):
                connection = AcceptedSocket(raw_request(), read_error=error)
                handler = handle(connection)
                self.assertTrue(handler.close_connection)
                self.assertEqual(connection.write_attempts, [])
                self.assertTrue(connection.reader.closed)
                self.no_probes()

    def test_disconnected_response_never_attempts_a_second_response(self):
        for fail_at in (1, 2):
            with self.subTest(fail_at=fail_at):
                self.reset_probes()
                connection = AcceptedSocket(raw_request(), fail_write_at=fail_at)
                handler = handle(connection)
                self.assertTrue(handler.close_connection)
                self.assertTrue(connection.reader.closed)
                self.assertEqual(len(connection.write_attempts), fail_at)
                self.summary.assert_called_once_with(TARGET)
                self.assertNotIn(b"HTTP/1.0 500", b"".join(connection.write_attempts))

    def test_internal_value_and_type_errors_are_service_failures(self):
        for error in (ValueError("internal fixture"), TypeError("internal fixture"),
                      RuntimeError("internal fixture")):
            with self.subTest(error=type(error)):
                self.reset_probes()
                self.summary.side_effect = error
                self.assertEqual(self.send(), (500, FAILURE))
                self.summary.assert_called_once_with(TARGET)
        self.summary.side_effect = None

    def test_invalid_result_cannot_be_a_client_error_or_nonstandard_json(self):
        for value in ({"number": float("nan")}, {"number": float("inf")},
                      {"object": object()}):
            with self.subTest(kind=type(next(iter(value.values())))):
                self.reset_probes()
                self.summary.return_value = value
                self.assertEqual(self.send(), (500, FAILURE))
                self.summary.assert_called_once_with(TARGET)

    def test_ambiguous_or_nonstandard_request_json_does_not_dispatch(self):
        cases = (
            b'{"action":"summary","host":"fixture.invalid","host":"fixture.invalid"}',
            b'{"action":"summary","host":"fixture.invalid","extra":{"a":1,"a":2}}',
            b'{"action":"summary","host":"fixture.invalid","extra":NaN}',
        )
        for body in cases:
            with self.subTest(body=body):
                self.reset_probes()
                status, data = self.send(body)
                self.assertEqual(status, 400)
                self.assertEqual(set(data), {"ok", "error"})
                self.assertIs(data["ok"], False)
                self.no_probes()

    def test_origin_must_be_one_local_origin_when_supplied(self):
        base = "http://localhost:8765"
        for origins in ((base, base), (base + "?",), (base + "#",)):
            with self.subTest(origins=origins):
                self.reset_probes()
                status, data = self.send(origins=origins)
                self.assertEqual(status, 403)
                self.assertIs(data["ok"], False)
                self.no_probes()
        for origins in ((), (base,), ("HTTP://LOCALHOST:8765",),
                        ("http://127.0.0.1:8765 ",)):
            with self.subTest(origins=origins):
                self.reset_probes()
                self.assertEqual(self.send(origins=origins),
                                 (200, {"ok":True,"action":"summary","result":RESULT}))
                self.summary.assert_called_once_with(TARGET)

    def test_bad_request_target_returns_one_json_client_error(self):
        for method,target in (("GET","http://[invalid"),("POST","http://[invalid"),
                              ("GET","/api/health#help"),("POST","/api/run#help")):
            with self.subTest(method=method,target=target):
                self.reset_probes()
                status,data=self.send(method=method,target=target)
                self.assertEqual(status,400)
                self.assertIs(data["ok"],False)
                self.no_probes()


class LoopbackLifecycleTests(unittest.TestCase):
    def test_recovery_after_incomplete_request_and_internal_failure(self):
        # Ephemeral loopback port only, deliberately short *test* timeout.
        # Production timeout value is checked separately by fake socket.
        class ShortTimeoutHandler(QuietHandler):
            timeout = 0.2

        with ExitStack() as stack:
            for name in ("socket.getaddrinfo", "socket.create_connection", "subprocess.Popen"):
                stack.enter_context(patch(name, side_effect=AssertionError("no real diagnostic I/O")))
            stack.enter_context(patch.object(web, "_request_times", {}))
            probes = [stack.enter_context(patch(name, return_value=RESULT)) for name in PROBES]
            summary = probes[1]
            server = web.NetScopeServer(("127.0.0.1",0), ShortTimeoutHandler)
            port = server.server_address[1]
            thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval":0.02}, daemon=True)
            thread.start()

            def client():
                sock = socket.socket(socket.AF_INET,socket.SOCK_STREAM)
                sock.settimeout(3.0)
                sock.connect(("127.0.0.1",port))
                return sock

            def send(body=PAYLOAD, **kwargs):
                with client() as sock:
                    sock.sendall(raw_request(body,port=port,**kwargs))
                    response = http.client.HTTPResponse(sock)
                    try:
                        response.begin()
                        payload=response.read()
                        return response.status, json.loads(payload)
                    finally:
                        response.close()

            try:
                # Valid local client and internal-error recovery.
                self.assertEqual(send(), (200, {"ok":True,"action":"summary","result":RESULT}))
                summary.side_effect=ValueError("fixture failure")
                self.assertEqual(send(), (500, FAILURE))
                summary.side_effect=None
                summary.reset_mock()
                # No full body is supplied, just ordinary incomplete local input.
                with client() as sock:
                    sock.sendall(raw_request(b"{",port=port,declared_length=len(PAYLOAD)))
                    self.assertEqual(sock.recv(1), b"")
                summary.assert_not_called()
                status, health = send(method="GET",target="/api/health")
                self.assertEqual(status,200)
                self.assertIs(health["ok"],True)
                self.assertEqual(send(), (200, {"ok":True,"action":"summary","result":RESULT}))
                summary.assert_called_once_with(TARGET)
                for probe in probes:
                    if probe is not summary:
                        probe.assert_not_called()
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=3)
            self.assertFalse(thread.is_alive())


if __name__ == "__main__":
    unittest.main(verbosity=2)
