"""Cross-component acceptance, without network, native executable, or real scheduler."""
import io
import json
import socket
import sys
import unittest
from contextlib import ExitStack, redirect_stdout
from subprocess import CompletedProcess
from unittest.mock import MagicMock, Mock, patch

from netscope import cli, smart, web


TARGET = "fixture.invalid"
PORT = 8765
PEER = ("127.0.0.1", 54321)


def query(action="diagnose", short=False):
    payload = json.dumps({"action": action, "host": TARGET, "lang": "en"}).encode()
    return (b"POST /api/run HTTP/1.0\r\nHost: localhost:8765\r\nContent-Length: "
            + str(len(payload)).encode() + b"\r\n\r\n" + (payload[:-1] if short else payload))


class MemoryClient:
    """Just the connected-stream interface used by the real HTTP handler."""
    def __init__(self, wire):
        self.stream = io.BytesIO(wire)
        self.response = bytearray()
        self.readers = 0
        self.closes = 0
        self.shutdowns = []
        self.timeouts = []

    def makefile(self, mode, buffering=-1):
        if mode != "rb":
            raise AssertionError(mode)
        self.readers += 1
        return self.stream

    def settimeout(self, value):
        self.timeouts.append(value)

    def sendall(self, data):
        self.response.extend(data)

    def shutdown(self, how):
        self.shutdowns.append(how)
        # Model the read side of a full shutdown: no more bytes will arrive.
        if how == socket.SHUT_RDWR and not self.stream.closed:
            self.stream.seek(0, io.SEEK_END)

    def close(self):
        self.closes += 1

    def json(self, expected):
        head, body = bytes(self.response).split(b"\r\n\r\n", 1)
        status = int(head.split(b"\r\n", 1)[0].split()[1])
        if status != expected:
            raise AssertionError((status, expected, body))
        return json.loads(body)


class ScheduledServer(web.NetScopeServer):
    """Deterministic scheduling only. Actual admission, handler and cleanup run."""
    max_active_requests = 1

    def __init__(self):
        self.pending = []
        self.arrivals = []
        self.errors = []
        super().__init__(("127.0.0.1", PORT), web.Handler, bind_and_activate=False)
        self.server_port = PORT

    def get_request(self):
        return self.arrivals.pop(0), PEER

    def process_request(self, request, address):
        self.pending.append((request, address))

    def handle_error(self, request, client_address):
        self.errors.append(type(sys.exc_info()[1]).__name__)

    def accept_fixture(self, wire):
        client = MemoryClient(wire)
        self.arrivals.append(client)
        self._handle_request_noblock()
        return client

    def run_one(self):
        self.process_request_thread(*self.pending.pop(0))


class CrossAdapterLifecycle(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.object(web, "_request_times", {}))
        self.stack.enter_context(patch.object(web.Handler, "log_message"))
        self.stack.enter_context(patch("socket.socket", return_value=Mock()))
        self.stack.enter_context(patch("subprocess.Popen", side_effect=AssertionError("native process not allowed")))
        self.srv = ScheduledServer()
        self.addCleanup(self.srv.server_close)

    def mixed_adapters(self):
        ctx = self.stack
        stages = []

        def dns(*args, **kw):
            stages.append("dns")
            return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("192.0.2.15", 0))]

        def tcp(*args, **kw):
            stages.append("tcp")
            return MagicMock()

        def https(*args, **kw):
            stages.append("https")
            raise ValueError("private-proxy-configuration-marker")

        def ping(cmd, **options):
            stages.append("ping")
            self.assertEqual(cmd[0], "ping")
            if options.get("text") or options.get("universal_newlines"):
                # Windows text pipe reader can fail in its worker without
                # returning a decoded stream to the subprocess caller.
                return CompletedProcess(cmd, 1, None, "")
            return CompletedProcess(cmd, 1, b"\xff", b"")

        ctx.enter_context(patch("socket.getaddrinfo", side_effect=dns))
        ctx.enter_context(patch("socket.create_connection", side_effect=tcp))
        ctx.enter_context(patch.object(smart, "urlopen", side_effect=https))
        ctx.enter_context(patch.object(cli.platform, "system", return_value="Windows"))
        ctx.enter_context(patch.object(cli.subprocess, "run", side_effect=ping))
        ctx.enter_context(patch("locale.getpreferredencoding", return_value="utf-8"))
        ctx.enter_context(patch("time.perf_counter", return_value=100.0))
        return stages

    def test_web_and_cli_preserve_same_partial_diagnosis(self):
        stages = self.mixed_adapters()
        client = self.srv.accept_fixture(query())
        self.srv.run_one()
        envelope = client.json(200)
        self.assertEqual((envelope["ok"], envelope["action"]), (True, "diagnose"))
        out = io.StringIO()
        with patch.object(sys, "argv", ["netscope", "diagnose", TARGET, "--json", "--lang", "en"]), redirect_stdout(out):
            cli.main()
        result = envelope["result"]
        self.assertEqual(result, json.loads(out.getvalue()))
        checks = result["checks"]
        self.assertEqual(checks["dns"]["addresses"], ["192.0.2.15"])
        self.assertIs(checks["tcp_443"]["open"], True)
        self.assertEqual(checks["https"], {"checked": True, "ok": False,
                          "error": "HTTPS request could not be processed by the local adapter"})
        self.assertEqual(checks["ping"], {"host": TARGET, "ok": False,
                         "error": "ping command output could not be decoded"})
        self.assertNotIn("private-proxy-configuration-marker", out.getvalue())
        self.assertEqual(stages, ["dns", "tcp", "https", "ping"] * 2)
        self.assertFalse(self.srv.errors)

    def test_refused_and_truncated_requests_do_not_poison_next_diagnosis(self):
        stages = self.mixed_adapters()
        incomplete = self.srv.accept_fixture(query(short=True))
        busy = self.srv.accept_fixture(query())
        self.assertEqual((busy.readers, busy.closes, bytes(busy.response)), (0, 1, b""))
        self.assertEqual(len(self.srv.pending), 1)
        self.srv.run_one()
        self.assertIs(incomplete.json(400)["ok"], False)
        self.assertFalse(stages)
        next_client = self.srv.accept_fixture(query())
        self.srv.run_one()
        result = next_client.json(200)["result"]
        self.assertTrue(result["checks"]["dns"]["ok"])
        self.assertFalse(result["checks"]["ping"]["ok"])
        self.assertEqual(stages, ["dns", "tcp", "https", "ping"])
        self.assertEqual((incomplete.closes, next_client.closes), (1, 1))
        self.assertFalse(self.srv.errors)

    def test_main_shutdown_does_not_dispatch_an_accepted_unread_command(self):
        # Exercise actual main finally, listener gating and accepted-stream
        # lifecycle together. The scheduled worker has not begun reading.
        stages = self.mixed_adapters()
        client = self.srv.accept_fixture(query())
        self.assertEqual(len(self.srv.pending), 1)
        with (patch.object(web, "NetScopeServer", return_value=self.srv),
              patch.object(self.srv, "serve_forever", side_effect=KeyboardInterrupt),
              redirect_stdout(io.StringIO())):
            web.main()
        self.assertIn(socket.SHUT_RDWR, client.shutdowns)
        after_stop = self.srv.accept_fixture(query())
        self.assertEqual((after_stop.readers, after_stop.closes), (0, 1))
        self.srv.run_one()
        self.assertFalse(stages)
        self.assertFalse(self.srv.pending)
        self.assertFalse(self.srv.errors)
        self.assertNotIn(b"200 OK", client.response)
        self.assertEqual(client.closes, 1)

    def test_shutdown_after_bytes_received_does_not_issue_buffered_command(self):
        # A transport shutdown cannot retract bytes already buffered in user
        # space. Stop the listener after the first successful raw read; the
        # request is complete but its diagnostic has not been dispatched.
        stages = self.mixed_adapters()
        client = self.srv.accept_fixture(query())
        shutdown_called = []
        server = self.srv

        class StopAfterTransfer(io.BytesIO):
            def stop_once(self, result):
                if result and not shutdown_called:
                    shutdown_called.append(True)
                    with (patch.object(web, "NetScopeServer", return_value=server),
                          patch.object(server, "serve_forever", side_effect=KeyboardInterrupt),
                          redirect_stdout(io.StringIO())):
                        web.main()
                return result

            def readinto(self, b):
                return self.stop_once(super().readinto(b))

            def read(self, size=-1):
                return self.stop_once(super().read(size))

            def readline(self, size=-1):
                return self.stop_once(super().readline(size))

        # Received data is already available in the reader, and can remain
        # buffered after a shutdown. Preserve it to exercise the admission
        # state check immediately before dispatch rather than relying on EOF.
        client.stream = StopAfterTransfer(query())
        client.shutdown = client.shutdowns.append
        self.srv.run_one()
        self.assertEqual(shutdown_called, [True])
        self.assertIn(socket.SHUT_RDWR, client.shutdowns)
        self.assertFalse(stages)
        self.assertFalse(self.srv.errors)
        self.assertNotIn(b"200 OK", client.response)
        self.assertEqual(client.closes, 1)
