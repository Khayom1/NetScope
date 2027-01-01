"""Local diagnostic evidence must survive JSON response encoding."""
import io
import json
from http.client import HTTPMessage
import socket
import unittest
from unittest.mock import Mock, patch

from netscope import web


class WebResponseEncodingTests(unittest.TestCase):
    def request(self, action, error):
        body = json.dumps({"action": action, "host": "fixture.invalid"}).encode()
        handler = object.__new__(web.Handler)
        handler.path = "/api/run"
        handler.headers = HTTPMessage()
        handler.headers["Content-Length"] = str(len(body))
        handler.rfile = io.BytesIO(body)
        handler._check_host = Mock(return_value=True)
        handler._check_origin = Mock(return_value=True)
        handler._allow_request = Mock(return_value=True)
        handler._send = Mock()
        with patch("socket.socket", side_effect=AssertionError("real socket forbidden")) as sock, \
             patch("subprocess.Popen", side_effect=AssertionError("real subprocess forbidden")) as proc, \
             patch("socket.getaddrinfo", side_effect=OSError(error)) as dns, \
             patch("socket.create_connection", side_effect=OSError(error)) as connect:
            handler.do_POST()
            sock.assert_not_called()
            proc.assert_not_called()
            if action == "port":
                connect.assert_called_once_with(("fixture.invalid", 443), timeout=3.0)
                dns.assert_not_called()
            else:
                dns.assert_called_once_with("fixture.invalid", None,
                                            socket.AF_INET6 if action == "ipv6" else socket.AF_UNSPEC,
                                            socket.SOCK_STREAM)
                connect.assert_not_called()
        handler._send.assert_called_once()
        status, payload, content_type = handler._send.call_args.args
        self.assertEqual(content_type, "application/json; charset=utf-8")
        decoded = json.loads(payload.decode("utf-8", errors="strict"))
        self.assertEqual(status, 200)
        self.assertIs(decoded["ok"], True)
        self.assertEqual(decoded["action"], action)
        self.assertEqual(decoded["result"]["host"], "fixture.invalid")
        self.assertIs(decoded["result"]["dns_available" if action == "ipv6" else
                                        "open" if action == "port" else "ok"], False)
        self.assertEqual(decoded["result"]["dns_error" if action == "ipv6" else "error"], error)
        return payload, decoded

    def test_native_surrogateescape_error_is_preserved(self):
        # Represents a POSIX undecodable byte, without invoking host I/O.
        for action in ("dns", "port", "ipv6"):
            with self.subTest(action=action):
                payload, _ = self.request(action, "Сабаб: " + "\udcff" + ' "\\end')
                self.assertIn(b"\\udcff", payload)

    def test_multilingual_evidence_retains_exact_utf8_wire_format(self):
        for action in ("dns", "port", "ipv6"):
            with self.subTest(action=action):
                payload, decoded = self.request(action, "Сабаб: 日本語 🙂 \\u00ff")
                self.assertEqual(payload, json.dumps(decoded, ensure_ascii=False).encode("utf-8"))


if __name__ == "__main__":
    unittest.main()
