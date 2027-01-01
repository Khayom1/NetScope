"""In-memory HTTP handler contract tests. No socket, subprocess or real probe."""
from __future__ import annotations

import io
import json
from contextlib import ExitStack
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from netscope import web


PORT = 8765
LOCAL = f"localhost:{PORT}"
ORIGIN = f"http://{LOCAL}"
TARGET = "fixture.invalid"
RESULT = {"host": TARGET, "text": "Натиҷа"}

ACTIONS = {
    "diagnose": "netscope.web.diagnose",
    "summary": "netscope.web.cli.build_report",
    "dns": "netscope.web.cli.dns_lookup",
    "port": "netscope.web.cli.check_port",
    "ping": "netscope.web.cli.ping_host",
    "ipv6": "netscope.web.cli.ipv6_check",
    "trace": "netscope.web.cli.traceroute_host",
}


class FixtureHandler(web.Handler):
    def setup(self):
        self.rfile = io.BytesIO(self.request)
        self.wfile = io.BytesIO()

    def finish(self):
        self.response_bytes = self.wfile.getvalue()

    def log_message(self, *args):
        pass


def request(method, path, body=None, headers=None):
    if body is None:
        body = b""
    elif isinstance(body, dict):
        body = json.dumps(body).encode("utf-8")
    default = {"Host": LOCAL}
    if body or method == "POST":
        default.update({"Content-Type": "application/json", "Content-Length": str(len(body))})
    default.update(headers or {})
    raw = (f"{method} {path} HTTP/1.0\r\n" +
           "".join(f"{key}: {value}\r\n" for key, value in default.items()) +
           "\r\n").encode() + body
    handler = FixtureHandler(raw, ("127.0.0.1", 12345),
                             SimpleNamespace(server_port=PORT))
    prefix, data = handler.response_bytes.split(b"\r\n\r\n", 1)
    lines = prefix.decode("iso-8859-1").split("\r\n")
    status = int(lines[0].split()[1])
    response_headers = dict(line.split(": ", 1) for line in lines[1:])
    return status, response_headers, data


class WebHandlerContract(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch("socket.socket", side_effect=AssertionError("network forbidden")))
        stack.enter_context(patch("subprocess.Popen", side_effect=AssertionError("subprocess forbidden")))
        stack.enter_context(patch.object(web, "_request_times", {}))
        self.probes = {key: stack.enter_context(patch(path, return_value=RESULT))
                       for key, path in ACTIONS.items()}

    def no_calls(self):
        for probe in self.probes.values():
            probe.assert_not_called()

    def reset_calls(self):
        for probe in self.probes.values():
            probe.reset_mock()

    def assert_json_reply(self, reply, code, ok=True):
        status, headers, body = reply
        self.assertEqual(status, code)
        self.assertEqual(headers["Content-Type"], "application/json; charset=utf-8")
        self.assertEqual(int(headers["Content-Length"]), len(body))
        self.assertEqual(headers["Cache-Control"], "no-store")
        data = json.loads(body.decode("utf-8"))
        self.assertIs(data["ok"], ok)
        return data

    def test_page_routes_and_bytes(self):
        for path in ("/", "/index.html", "/?lang=tg"):
            with self.subTest(path=path):
                status, headers, body = request("GET", path)
                self.assertEqual(status, 200)
                self.assertEqual(headers["Content-Type"], "text/html; charset=utf-8")
                self.assertEqual(int(headers["Content-Length"]), len(body))
                self.assertEqual(body, (web.STATIC_DIR / "index.html").read_bytes())
        self.no_calls()

    def test_health_and_missing(self):
        info = self.assert_json_reply(request("GET", "/api/health"), 200)
        self.assertEqual(info["version"], web.cli.VERSION)
        self.assert_json_reply(request("GET", "/does-not-exist"), 404, False)
        with patch.object(web, "STATIC_DIR", Path("/nonexistent-netscope-static-fixture")):
            self.assert_json_reply(request("GET", "/"), 500, False)
        self.no_calls()

    def test_method_routing(self):
        for path in ("/", "/api/health", "/index.html"):
            with self.subTest(path=path):
                self.assert_json_reply(request("POST", path, {"action": "summary", "host": TARGET}), 404, False)
        for method in ("HEAD", "PUT", "DELETE"):
            with self.subTest(method=method):
                status, _, _ = request(method, "/api/run")
                self.assertEqual(status, 501)
        self.no_calls()

    def test_local_request_entrypoints(self):
        for headers in ({}, {"Origin": ORIGIN}, {"Host": "127.0.0.1:8765"}):
            with self.subTest(headers=headers):
                data = self.assert_json_reply(request("POST", "/api/run",
                    {"action": "diagnose", "host": f"  {TARGET}  ", "lang": "tg"}, headers), 200)
                self.assertEqual(data, {"ok": True, "action": "diagnose", "result": RESULT})
                self.probes["diagnose"].assert_called_once_with(TARGET, 3.0, "tg")
                self.reset_calls()

    def test_normal_body_rejections(self):
        cases = (
            (b"", {}),
            (b"{}", {}),
            (b"{", {}),
            (b"[]", {}),
            (b"{}", {"Content-Length": "3"}),
            (b"{}", {"Content-Length": "oops"}),
            (b"{}", {"Content-Length": "16385"}),
            (b"{}", {"Content-Length": "-1"}),
        )
        for body, headers in cases:
            with self.subTest(body=body, headers=headers):
                self.assert_json_reply(request("POST", "/api/run", body, headers), 400, False)
        self.no_calls()

    def test_mocked_diagnostic_exception_is_a_service_failure(self):
        self.probes["summary"].side_effect = RuntimeError("fixture")
        data = self.assert_json_reply(request("POST", "/api/run",
            {"action": "summary", "host": TARGET}), 500, False)
        self.assertEqual(data["error"], "Diagnostic failed unexpectedly.")
        self.probes["summary"].assert_called_once_with(TARGET)

    def test_exact_maximum_body_length(self):
        data = json.dumps({"action": "summary", "host": TARGET}).encode()
        maximum = data.ljust(16384, b" ")
        self.assert_json_reply(request("POST", "/api/run", maximum), 200)
        self.probes["summary"].assert_called_once_with(TARGET)
        self.reset_calls()
        self.assert_json_reply(request("POST", "/api/run", maximum + b" "), 400, False)
        self.no_calls()

    def test_rate_limit_window_and_concurrent_admissions(self):
        lock = Lock()
        passed = []
        def attempt():
            handler = object.__new__(web.Handler)
            handler.client_address = ("127.0.0.1", 12345)
            outcome = handler._allow_request()
            with lock:
                passed.append(outcome)

        with patch.object(web.time, "monotonic", return_value=100):
            with ThreadPoolExecutor(max_workers=4) as executor:
                list(executor.map(lambda _: attempt(), range(24)))
        self.assertEqual(passed.count(True), 20)
        self.assertEqual(passed.count(False), 4)
        with patch.object(web.time, "monotonic", return_value=159.99):
            attempt()
        self.assertFalse(passed[-1])
        with patch.object(web.time, "monotonic", return_value=160):
            attempt()
        self.assertTrue(passed[-1])
        self.assertEqual(len(web._request_times["127.0.0.1"]), 1)
        self.no_calls()

    def test_quota_reopens_if_window_expires_while_waiting_for_lock(self):
        handler = object.__new__(web.Handler)
        handler.client_address = ("127.0.0.1", 12345)
        with patch.object(web, "RATE_LIMIT", 1), patch.object(
                web.time, "monotonic", return_value=100.0) as now:
            self.assertTrue(handler._allow_request())
            now.return_value = 159.99
            self.assertFalse(handler._allow_request())

            class LockAcrossBoundary:
                def __enter__(self):
                    now.return_value = 160.0

                def __exit__(self, *exc):
                    pass

            with patch.object(web, "_rate_lock", LockAcrossBoundary()):
                self.assertTrue(handler._allow_request())
            self.assertEqual(list(web._request_times["127.0.0.1"]), [160.0])
            self.assertFalse(handler._allow_request())
        self.no_calls()

    def test_http_rate_limit_recovery(self):
        report = {"action": "summary", "host": TARGET}
        with patch.object(web, "RATE_LIMIT", 2), patch.object(web.time, "monotonic", return_value=100):
            self.assert_json_reply(request("POST", "/api/run", report), 200)
            self.assert_json_reply(request("POST", "/api/run", report), 200)
            self.assert_json_reply(request("POST", "/api/run", report), 429, False)
            self.assertEqual(self.probes["summary"].call_count, 2)
        with patch.object(web.time, "monotonic", return_value=160):
            self.assert_json_reply(request("POST", "/api/run", report), 200)
        self.assertEqual(self.probes["summary"].call_count, 3)

    def test_default_and_boundary_values(self):
        cases = [
            ("summary", {}, (TARGET,)),
            ("dns", {}, (TARGET,)),
            ("ipv6", {}, (TARGET,)),
            ("diagnose", {}, (TARGET, 3.0, "en")),
            ("diagnose", {"timeout": 0.5, "lang":"ru"}, (TARGET, 0.5, "ru")),
            ("diagnose", {"timeout": 10, "lang":"tg"}, (TARGET, 10.0, "tg")),
            ("port", {}, (TARGET, 443, 3.0)),
            ("port", {"port":1, "timeout":0.5}, (TARGET, 1, 0.5)),
            ("port", {"port":65535, "timeout":10.0}, (TARGET,65535,10.0)),
            ("port", {"port":"443", "timeout":"3"}, (TARGET,443,3.0)),
            ("port", {"port":443.0, "timeout":3}, (TARGET,443,3.0)),
            ("ping", {}, (TARGET,4,2)),
            ("ping", {"count":1, "timeout":1}, (TARGET,1,1)),
            ("ping", {"count":10, "timeout":5}, (TARGET,10,5)),
            ("ping", {"count":2.0, "timeout":2.0}, (TARGET,2,2)),
            ("trace", {}, (TARGET,12,2)),
            ("trace", {"max_hops":1, "timeout":1}, (TARGET,1,1)),
            ("trace", {"max_hops":30, "timeout":5}, (TARGET,30,5)),
            ("trace", {"max_hops":"5", "timeout":"2"}, (TARGET,5,2)),
        ]
        for action, fields, expected in cases:
            with self.subTest(action=action, fields=fields):
                response = self.assert_json_reply(request("POST", "/api/run",
                    {"action":action, "host": TARGET, **fields}), 200)
                self.assertEqual(response["action"], action)
                self.probes[action].assert_called_once_with(*expected)
                self.reset_calls()

    def test_regular_out_of_range_values(self):
        cases = (
            ("port", {"port":0}),
            ("port", {"port":65536}),
            ("port", {"timeout":0.25}),
            ("port", {"timeout":11}),
            ("ping", {"count":0}),
            ("ping", {"count":11}),
            ("ping", {"timeout":6}),
            ("trace", {"max_hops":0}),
            ("trace", {"max_hops":31}),
            ("trace", {"timeout":6}),
            ("diagnose", {"lang":"fr"}),
            ("diagnose", {"timeout":0.25}),
            ("diagnose", {"timeout":11}),
        )
        for action, fields in cases:
            with self.subTest(action=action, fields=fields):
                self.assert_json_reply(request("POST", "/api/run",
                    {"action":action, "host": TARGET, **fields}), 400, False)
        self.no_calls()

    def test_fractional_integers_and_booleans_are_not_silently_coerced(self):
        # Ordinary mistaken numeric inputs must not silently change requested settings.
        cases = (
            ("port", {"port":443.5}),
            ("ping", {"count":2.5}),
            ("ping", {"timeout":2.5}),
            ("trace", {"max_hops":5.5}),
            ("trace", {"timeout":2.5}),
            ("port", {"port":True}),
            ("ping", {"count":True}),
            ("trace", {"max_hops":True}),
            ("port", {"timeout":True}),
            ("diagnose", {"timeout":True}),
        )
        for action, fields in cases:
            with self.subTest(action=action, fields=fields):
                self.assert_json_reply(request("POST", "/api/run",
                    {"action":action, "host": TARGET, **fields}), 400, False)
                self.no_calls()

if __name__ == "__main__":
    unittest.main(verbosity=2)
