"""Offline HTTP Host and body framing contract; a single in-memory request only."""
from __future__ import annotations

import io
import json
from contextlib import ExitStack
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from netscope import web


HOST = "localhost:8765"
IP = "127.0.0.1:8765"
PAYLOAD = json.dumps({"action": "summary", "host": "fixture.invalid"}).encode()
SIZE = str(len(PAYLOAD))


class MemoryBody(io.BytesIO):
    def __init__(self, raw):
        super().__init__(raw)
        self.body_reads = []

    def read(self, length=-1):
        self.body_reads.append(length)
        return super().read(length)


class MemoryHandler(web.Handler):
    def setup(self):
        self.rfile = MemoryBody(self.request)
        self.wfile = io.BytesIO()

    def finish(self):
        self.response = self.wfile.getvalue()

    def log_message(self, *_):
        pass


def request(headers, method="POST", path="/api/run", body=PAYLOAD):
    raw = (f"{method} {path} HTTP/1.0\r\n" +
           "".join(f"{key}: {value}\r\n" for key, value in headers) +
           "\r\n").encode("ascii") + body
    handler = MemoryHandler(raw, ("127.0.0.1", 32768), SimpleNamespace(server_port=8765))
    lines, body = handler.response.split(b"\r\n\r\n", 1)
    status = int(lines.split(b"\r\n", 1)[0].split()[1])
    return status, json.loads(body), handler.rfile.body_reads


class WebAuthorityFramingTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch("socket.socket", side_effect=AssertionError("socket forbidden")))
        stack.enter_context(patch("socket.getaddrinfo", side_effect=AssertionError("DNS forbidden")))
        stack.enter_context(patch("socket.create_connection", side_effect=AssertionError("connection forbidden")))
        stack.enter_context(patch("subprocess.Popen", side_effect=AssertionError("subprocess forbidden")))
        stack.enter_context(patch.object(web, "_request_times", {}))
        self.summary = stack.enter_context(patch.object(web.cli, "build_report", return_value={"fixture": True}))

    def request(self, *args, **kwargs):
        self.summary.reset_mock()
        return request(*args, **kwargs)

    def reject(self, req, status):
        self.assertEqual(req[0], status)
        self.assertIs(req[1]["ok"], False)
        self.assertEqual(req[2], [], "invalid framing/authority consumed body")
        self.summary.assert_not_called()

    def test_loopback_authority_controls(self):
        for host in (HOST, IP, HOST.upper(), HOST + " \t", "localhost:08765"):
            with self.subTest(host=host):
                status, data, reads = self.request([("Host", host), ("Content-Length", SIZE)])
                self.assertEqual(status, 200)
                self.assertEqual(data["result"], {"fixture": True})
                self.assertEqual(reads, [len(PAYLOAD)])
                self.summary.assert_called_once_with("fixture.invalid")
                self.summary.reset_mock()

    def test_decimal_length_variants_keep_existing_valid_requests(self):
        for value in ("0" + SIZE, SIZE + " \t"):
            with self.subTest(value=value):
                status, data, reads = self.request([("Host", HOST), ("Content-Length", value)])
                self.assertEqual(status, 200)
                self.assertEqual(data["result"], {"fixture": True})
                self.assertEqual(reads, [len(PAYLOAD)])
                self.summary.assert_called_once_with("fixture.invalid")

    def test_regular_host_failures(self):
        for hosts in ([], [("Host","")], [("Host","localhost:1")],
                      [("Host","fixture.invalid:8765")]):
            with self.subTest(hosts=hosts):
                self.reject(self.request(hosts + [("Content-Length", SIZE)]), 403)

    def test_host_is_authority_only(self):
        for host in (HOST + "/", HOST + "/index.html", HOST + "?lang=tg",
                     HOST + "#help", HOST + "?", HOST + "#"):
            with self.subTest(host=host):
                self.reject(self.request([("Host", host), ("Content-Length", SIZE)]), 403)

    def test_duplicate_host_headers_are_invalid(self):
        for hosts in ((HOST, HOST), (HOST, IP)):
            with self.subTest(hosts=hosts):
                self.reject(self.request([("Host", host) for host in hosts] +
                                    [("Content-Length", SIZE)]), 403)

    def test_host_authority_contract_applies_to_get(self):
        for headers in ([("Host", HOST + "/")], [("Host", HOST), ("Host", HOST)]):
            with self.subTest(headers=headers):
                self.reject(self.request(headers, method="GET", path="/api/health", body=b""), 403)

    def test_normal_bad_body_lengths(self):
        for length in ("", "0", "abc", "1", "16385", "-1"):
            with self.subTest(length=length):
                status, data, _ = self.request([("Host", HOST), ("Content-Length", length)])
                self.assertEqual(status, 400)
                self.assertIs(data["ok"], False)
                self.summary.assert_not_called()

    def test_content_length_requires_one_decimal_field(self):
        for lengths in ((SIZE, SIZE), (SIZE, str(len(PAYLOAD)-1)),
                        ("+" + SIZE,), (SIZE + "," + SIZE,)):
            with self.subTest(lengths=lengths):
                self.reject(self.request([("Host", HOST)] +
                                    [("Content-Length", value) for value in lengths]), 400)

    def test_transfer_encoding_not_supported_when_field_present(self):
        for fields in ([("Transfer-Encoding", "")], [("Transfer-Encoding", "chunked")]):
            with self.subTest(fields=fields):
                self.reject(self.request([("Host", HOST), ("Content-Length", SIZE)] + fields), 400)


if __name__ == "__main__":
    unittest.main(verbosity=2)
