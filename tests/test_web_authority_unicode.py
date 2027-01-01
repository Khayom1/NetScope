"""Composition of request authority validation with UTF-8 response preservation."""
from __future__ import annotations

import io
import json
from contextlib import ExitStack
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from netscope import web


class InMemoryHandler(web.Handler):
    def setup(self):
        self.rfile = io.BytesIO(self.request)
        self.wfile = io.BytesIO()

    def finish(self):
        self.response = self.wfile.getvalue()

    def log_message(self, *_):
        pass


def request(body, host_fields=("localhost:8765",), size_fields=None, encoding_fields=()):
    raw = json.dumps(body).encode("utf-8")
    fields = [("Host", host) for host in host_fields]
    fields += [("Origin", "http://localhost:8765"), ("Content-Type", "application/json")]
    fields += [("Content-Length", size) for size in
               ((str(len(raw)),) if size_fields is None else size_fields)]
    fields += list(encoding_fields)
    message = ("POST /api/run HTTP/1.0\r\n" +
               "".join(f"{key}: {value}\r\n" for key, value in fields) + "\r\n").encode() + raw
    handler = InMemoryHandler(message, ("127.0.0.1", 32123), SimpleNamespace(server_port=8765))
    header, payload = handler.response.split(b"\r\n\r\n", 1)
    status, *lines = header.decode("ascii").split("\r\n")
    response = dict(line.split(": ", 1) for line in lines)
    assert response["Content-Type"] == "application/json; charset=utf-8"
    assert int(response["Content-Length"]) == len(payload)
    assert response["Cache-Control"] == "no-store"
    return int(status.split()[1]), json.loads(payload.decode("utf-8", errors="strict")), payload


class AuthorityUnicodeTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        for name in ("socket.socket", "socket.getaddrinfo", "socket.create_connection", "subprocess.Popen"):
            stack.enter_context(patch(name, side_effect=AssertionError("local-only fixture")))
        stack.enter_context(patch.object(web, "_request_times", {}))
        self.report = stack.enter_context(patch.object(web.cli, "build_report"))
        self.port = stack.enter_context(patch.object(web.cli, "check_port"))
        self.diagnose = stack.enter_context(patch.object(web, "diagnose"))

    def test_malformed_header_does_not_dispatch_even_if_mock_would_return_unicode(self):
        body = {"action": "summary", "host": "fixture.invalid"}
        size = str(len(json.dumps(body).encode("utf-8")))
        self.report.return_value = {"host":"fixture.invalid", "error":"Санҷиш \udcff"}
        cases = (
            ({"host_fields": ("localhost:8765/",)}, 403),
            ({"host_fields": ("localhost:8765", "localhost:8765")}, 403),
            ({"size_fields": (size, size)}, 400),
            ({"encoding_fields": (("Transfer-Encoding", ""),)}, 400),
        )
        for fields, code in cases:
            with self.subTest(fields=fields):
                self.report.reset_mock()
                status, data, payload = request(body, **fields)
                self.assertEqual(status, code)
                self.assertIs(data["ok"], False)
                self.assertEqual(set(data), {"ok", "error"})
                self.assertEqual(payload, json.dumps(data, ensure_ascii=False).encode("utf-8"))
                self.report.assert_not_called()
                self.port.assert_not_called()
                self.diagnose.assert_not_called()

    def test_authorized_multilingual_result_is_exact_utf8(self):
        expected = {"host":"Fixture.Invalid.", "status":"limited",
                    "detail":"Санҷиш 日本語 🙂 \\literal"}
        self.diagnose.return_value = expected
        status, data, payload = request({"action":"diagnose", "host":" Fixture.Invalid. ",
                                         "timeout":2.5, "lang":"tg"})
        self.assertEqual(status, 200)
        self.assertEqual(data, {"ok":True, "action":"diagnose", "result":expected})
        self.assertEqual(payload, json.dumps(data, ensure_ascii=False).encode("utf-8"))
        self.diagnose.assert_called_once_with("Fixture.Invalid.", 2.5, "tg")
        self.report.assert_not_called()
        self.port.assert_not_called()

    def test_authorized_surrogate_evidence_keeps_the_recorded_result(self):
        # Synthetic native error bytes are represented as a lone code unit.
        # No operating-system lookup or connection is performed.
        expected = {"host":"fixture.invalid", "open":False,
                    "error":"Сабаб: " + "\udcff" + ' "\\literal 🙂'}
        self.port.return_value = expected
        status, data, payload = request({"action":"port", "host":"fixture.invalid",
                                         "port":443.0, "timeout":1.25})
        self.assertEqual(status, 200)
        self.assertEqual(data, {"ok":True, "action":"port", "result":expected})
        self.assertEqual(payload, json.dumps(data, ensure_ascii=False).encode(
            "utf-8", errors="backslashreplace"))
        self.assertIn(b"\\udcff", payload)
        self.port.assert_called_once_with("fixture.invalid", 443, 1.25)
        self.report.assert_not_called()
        self.diagnose.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
