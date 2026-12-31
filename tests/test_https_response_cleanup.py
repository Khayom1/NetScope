"""Response cleanup never changes recorded HEAD status or initiates another probe."""
import io
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError

from netscope.smart import diagnose


class ResponseCleanupTests(unittest.TestCase):
    def test_raised_response_closes_without_reading_body_or_repeating_request(self):
        for code in (404, 503, 101):
            for cleanup_error in (None, OSError("private cleanup marker")):
                with self.subTest(code=code, cleanup_error=cleanup_error):
                    stream = io.BytesIO(b"synthetic body")
                    error = HTTPError("https://fixture.invalid/", code, "fixture", {}, stream)
                    error.close = Mock(wraps=error.close) if cleanup_error is None else Mock(side_effect=cleanup_error)
                    error.read = Mock()
                    with (
                        patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)) as dns,
                        patch("netscope.smart.cli.check_port", return_value={"open": True}) as tcp,
                        patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                        patch("netscope.smart.urlopen", side_effect=error) as fetch,
                    ):
                        report = diagnose("fixture.invalid")
                    error.close.assert_called_once_with()
                    error.read.assert_not_called()
                    if cleanup_error is None:
                        self.assertTrue(stream.closed)
                    else:
                        self.assertEqual(stream.tell(), 0)
                        stream.close()
                    for operation in (dns, tcp, ping, fetch):
                        operation.assert_called_once()
                    valid = 200 <= code <= 599
                    expected = {"checked": True, "ok": valid}
                    if valid:
                        expected.update(status_code=code, note="The server returned an HTTP error status.")
                    else:
                        expected["error"] = "HTTPS exchange did not produce a usable HTTP response"
                    self.assertEqual(report["checks"]["https"], expected)
                    self.assertNotIn("private cleanup marker", str(report))

    def test_close_failure_after_final_status_preserves_response_without_contradictory_error(self):
        for code in (200, 404, 503):
            for dns_ok, tcp_open in ((True, True), (False, False)):
                with (
                    self.subTest(code=code, dns=dns_ok),
                    patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": dns_ok}, None)) as dns,
                    patch("netscope.smart.cli.check_port", return_value={"open": tcp_open}) as tcp,
                    patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                    patch("netscope.smart.urlopen") as fetch,
                ):
                    response = fetch.return_value
                    response.__enter__.return_value.status = code
                    response.__exit__.side_effect = OSError("private cleanup marker")
                    report = diagnose("fixture.invalid")
                    self.assertEqual(report["checks"]["https"], {"checked": True, "ok": True, "status_code": code})
                    self.assertEqual(report["status"], "healthy" if dns_ok else "limited")
                    self.assertNotIn("private cleanup marker", str(report))
                    response.__exit__.assert_called_once()
                    for operation in (dns, tcp, ping, fetch):
                        operation.assert_called_once()
