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

    def test_invalid_context_status_survives_cleanup_without_leaking_cleanup_details(self):
        from http.client import HTTPException
        from urllib.error import URLError

        for lang, title in (
            ("en", "HTTPS did not produce a usable HTTP response"),
            ("ru", "HTTPS не получил пригодный ответ HTTP"),
            ("tg", "HTTPS ҷавоби қобили истифодаи HTTP нагирифт"),
        ):
            for code in (101, 600, None, "200", True):
                for error in (None, OSError("private cleanup marker"),
                              TimeoutError("private cleanup marker"),
                              HTTPException("private cleanup marker"),
                              URLError("private cleanup marker"),
                              HTTPError("https://fixture.invalid/", 200, "private cleanup marker", {}, None)):
                    for dns_ok, tcp_open in ((True, True), (False, False)):
                        with (
                            self.subTest(lang=lang, code=code, error=error, dns=dns_ok),
                            patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": dns_ok}, None)) as dns,
                            patch("netscope.smart.cli.check_port", return_value={"open": tcp_open}) as tcp,
                            patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                            patch("netscope.smart.urlopen") as fetch,
                        ):
                            response = fetch.return_value
                            response.__enter__.return_value.status = code
                            response.__exit__.side_effect = error
                            report = diagnose("fixture.invalid", lang=lang)
                            self.assertEqual(report["checks"]["https"], {
                                "checked": True, "ok": False,
                                "error": "HTTPS exchange did not produce a usable HTTP response",
                            })
                            self.assertEqual(sum(f["title"] == title for f in report["findings"]), 1)
                            self.assertNotIn("private cleanup marker", str(report))
                            response.__exit__.assert_called_once()
                            response.__enter__.return_value.read.assert_not_called()
                            for operation in (dns, tcp, ping, fetch):
                                operation.assert_called_once()
                            self.assertEqual(fetch.call_args.args[0].get_method(), "HEAD")

    def test_missing_response_status_is_protocol_failure_even_when_cleanup_fails(self):
        from contextlib import AbstractContextManager

        class MissingStatus(AbstractContextManager):
            def __init__(self, error):
                self.error = error
                self.closed = 0
            def __exit__(self, *_args):
                self.closed += 1
                if self.error:
                    raise self.error

        for failure in (None, OSError("synthetic cleanup marker")):
            for lang, title in (
                ("en", "HTTPS did not produce a usable HTTP response"),
                ("ru", "HTTPS не получил пригодный ответ HTTP"),
                ("tg", "HTTPS ҷавоби қобили истифодаи HTTP нагирифт"),
            ):
                response = MissingStatus(failure)
                with (
                    self.subTest(failure=failure, lang=lang),
                    patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)) as dns,
                    patch("netscope.smart.cli.check_port", return_value={"open": True}) as tcp,
                    patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                    patch("netscope.smart.urlopen", return_value=response) as request,
                ):
                    result = diagnose("fixture.invalid", lang=lang)
                    self.assertEqual(result["checks"]["https"], {"checked": True, "ok": False,
                        "error": "HTTPS exchange did not produce a usable HTTP response"})
                    self.assertEqual(result["status"], "limited")
                    self.assertEqual(sum(f["title"] == title for f in result["findings"]), 1)
                    self.assertNotIn("synthetic cleanup marker", str(result))
                    self.assertEqual(response.closed, 1)
                    for operation in (dns, tcp, ping, request):
                        operation.assert_called_once()
                    self.assertEqual(request.call_args.args[0].get_method(), "HEAD")
