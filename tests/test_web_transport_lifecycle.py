"""Local transport contracts; no socket, subprocess, or real diagnostic."""
import io
import json
import socket
import unittest
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import Mock, patch

from netscope import web


def message(body=None, declared=None):
    if body is None:
        return b"GET /api/health HTTP/1.0\r\nHost: localhost:8765\r\n\r\n"
    return (b"POST /api/run HTTP/1.0\r\nHost: localhost:8765\r\nContent-Length: "
            + str(len(body) if declared is None else declared).encode() + b"\r\n\r\n" + body)


BODY = json.dumps({"action": "summary", "host": "fixture.invalid"}).encode()


class Input(io.RawIOBase):
    def __init__(self, wire, raw):
        self.wire = wire
        self.source = io.BytesIO(raw)

    def readable(self):
        return True

    def readinto(self, target):
        if self.wire.on_read:
            self.wire.on_read()
        self.wire.now += self.wire.tick
        if self.wire.read_error and self.source.tell() >= self.wire.fail_at:
            raise self.wire.read_error
        if self.wire.step:
            target = memoryview(target)[:self.wire.step]
        return self.source.readinto(target)

    def close(self):
        self.source.close()
        super().close()


class Wire:
    def __init__(self, raw, *, step=None, tick=0):
        self.now = 0.0
        self.step, self.tick = step, tick
        self.input = Input(self, raw)
        self.output = []
        self.timeout = None
        self.timeouts = []
        self.write_timeouts = []
        self.on_read = None
        self.read_error = self.write_error = None
        self.fail_at = 0

    def settimeout(self, value):
        self.timeout = value
        self.timeouts.append(value)

    def makefile(self, mode, buffering):
        assert mode == "rb"
        return self.input if buffering == 0 else io.BufferedReader(self.input)

    def sendall(self, data):
        self.write_timeouts.append(self.timeout)
        if self.write_error:
            raise self.write_error
        self.output.append(bytes(data))


class Handler(web.Handler):
    def log_message(self, *_):
        pass


class WebTransportTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch("socket.socket", side_effect=AssertionError("network forbidden")))
        self.stack.enter_context(patch("subprocess.Popen", side_effect=AssertionError("child forbidden")))
        self.stack.enter_context(patch.object(web, "_request_times", {}))
        self.probe = self.stack.enter_context(patch.object(web.cli, "build_report",
                                                          return_value={"fixture": True}))

    def exercise(self, wire, server=None):
        if server is None:
            server = SimpleNamespace(server_port=8765, admission_stopped=False)
        with patch.object(web.time, "monotonic", side_effect=lambda: wire.now):
            handler = Handler(wire, ("127.0.0.1", 9000), server)
        self.assertTrue(wire.input.closed)
        return handler

    def test_valid_fragmented_input_still_dispatches_once_and_writes_with_independent_timeout(self):
        wire = Wire(message(BODY), step=19, tick=.4)
        self.exercise(wire)
        self.probe.assert_called_once_with("fixture.invalid")
        self.assertIn(b"200 OK", wire.output[0])
        self.assertEqual(wire.write_timeouts, [5.0, 5.0])
        self.assertTrue(all(0 < x <= 5.0 for x in wire.timeouts))

    def test_total_read_deadline_is_not_restarted_after_each_piece(self):
        wire = Wire(message(BODY), step=9, tick=1.0)
        self.exercise(wire)
        self.probe.assert_not_called()
        self.assertFalse(wire.output)
        self.assertLessEqual(wire.now, 11.0)

    def test_complete_body_buffered_after_server_stop_does_not_dispatch(self):
        wire = Wire(message(BODY))
        server = SimpleNamespace(server_port=8765, admission_stopped=False)
        def stop():
            server.admission_stopped = True
        wire.on_read = stop
        self.exercise(wire, server)
        self.probe.assert_not_called()
        self.assertFalse(wire.output)

    def test_shutdown_or_deadline_during_validation_blocks_pending_dispatch(self):
        # The bytes were read before shutdown/deadline, but validate_host can
        # finish after it. Do not start a diagnostic merely because a prior
        # prevalidation gate was passed.
        original_validate = web.validate_host
        for condition in ("shutdown", "deadline"):
            with self.subTest(condition=condition):
                wire = Wire(message(BODY))
                server = SimpleNamespace(server_port=8765, admission_stopped=False)
                def validate(value):
                    result = original_validate(value)
                    if condition == "shutdown":
                        server.admission_stopped = True
                    else:
                        wire.now = 10.0
                    return result
                with patch.object(web, "validate_host", side_effect=validate):
                    self.exercise(wire, server)
                self.probe.assert_not_called()
                self.assertFalse(wire.output)

    def test_reply_timeout_setting_failure_is_one_transport_outcome(self):
        # settimeout itself can fail after a diagnostic completed; this is
        # not a second diagnostic error or another attempted response.
        wire = Wire(message(BODY))
        original_settimeout = wire.settimeout
        failures = []
        def settimeout(value):
            if self.probe.called:
                failures.append(value)
                raise OSError("synthetic reply socket already closed")
            original_settimeout(value)
        wire.settimeout = settimeout
        handler = self.exercise(wire)
        self.probe.assert_called_once_with("fixture.invalid")
        self.assertEqual(failures, [5.0])
        self.assertFalse(wire.output)
        self.assertFalse(wire.write_timeouts)
        self.assertTrue(handler.close_connection)

    def test_body_read_timeout_or_disconnect_not_reported_as_diagnostic_failure(self):
        cut = len(message(BODY)) - len(BODY)
        for exc in (TimeoutError(), ConnectionResetError()):
            with self.subTest(type=type(exc)):
                wire = Wire(message(BODY), step=cut)
                wire.read_error, wire.fail_at = exc, cut
                self.exercise(wire)
                self.probe.assert_not_called()
                self.assertFalse(wire.output)

    def test_short_body_never_dispatches(self):
        wire = Wire(message(BODY, declared=len(BODY)+1))
        self.exercise(wire)
        self.probe.assert_not_called()
        self.assertIn(b"400 Bad Request", wire.output[0])

    def test_lost_reply_never_retries_response_or_diagnostic(self):
        for exc in (BrokenPipeError(), TimeoutError()):
            with self.subTest(type=type(exc)):
                wire = Wire(message(BODY))
                wire.write_error = exc
                self.exercise(wire)
                self.assertEqual(len(wire.write_timeouts), 1)
                self.probe.assert_called_once()
                self.probe.reset_mock()

    def test_main_stops_admission_and_wakes_clients_before_closing_listener(self):
        order = []
        first, second = Mock(), Mock()
        def first_shutdown(how):
            self.assertEqual(how, socket.SHUT_RDWR)
            order.append("already-gone")
            raise OSError("fixture: peer went away")
        first.shutdown.side_effect = first_shutdown
        def second_shutdown(how):
            self.assertEqual(how, socket.SHUT_RDWR)
            order.append("wake-client")
        second.shutdown.side_effect = second_shutdown
        server = Mock()
        server.serve_forever.side_effect = KeyboardInterrupt
        def stop():
            order.append("stop-admission")
            return first, second
        server.stop_admission.side_effect = stop
        server.server_close.side_effect = lambda: order.append("close-listener")
        with patch.object(web, "NetScopeServer", return_value=server), patch("builtins.print"):
            web.main()
        self.assertEqual(order, ["stop-admission", "already-gone", "wake-client", "close-listener"])
        first.close.assert_not_called()
        second.close.assert_not_called()

    def test_listener_closed_even_on_unexpected_stop_error(self):
        server = Mock()
        server.stop_admission.side_effect = RuntimeError("fixture internal error")
        with patch.object(web, "NetScopeServer", return_value=server), patch("builtins.print"):
            with self.assertRaisesRegex(RuntimeError, "fixture internal error"):
                web.main()
        server.server_close.assert_called_once_with()
