"""A typed non-certificate TLS error does not establish certificate failure."""
import ssl
import unittest
from urllib.error import URLError
from unittest.mock import patch

from netscope.smart import diagnose


class HttpsTlsFindingsTests(unittest.TestCase):
    def test_typed_tls_error_is_independently_explained_without_retry(self):
        expected = {
            "en": ("HTTPS reported a TLS error", "Keep certificate verification enabled"),
            "ru": ("HTTPS сообщил об ошибке TLS", "Не отключайте проверку сертификатов"),
            "tg": ("HTTPS хатои TLS-ро хабар дод", "Санҷиши сертификатро хомӯш накунед"),
        }
        for lang, (title, safeguard) in expected.items():
            for dns_ok, tcp_open in ((True, True), (True, False), (False, True), (False, False)):
                for failure, typed in ((ssl.SSLError("synthetic TLS evidence"), True),
                                       (ssl.SSLEOFError("synthetic TLS evidence"), True),
                                       (OSError("synthetic TLS evidence"), False),
                                       (ssl.SSLCertVerificationError("synthetic TLS evidence"), False)):
                    for error in (failure, URLError(failure)):
                        with (
                            self.subTest(lang=lang, dns=dns_ok, tcp=tcp_open, error=type(failure)),
                            patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": dns_ok}, None)) as dns,
                            patch("netscope.smart.cli.check_port", return_value={"open": tcp_open}) as tcp,
                            patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                            patch("netscope.smart.urlopen", side_effect=error) as fetch,
                        ):
                            report = diagnose("fixture.invalid", lang=lang)
                            self.assertEqual(report["status"], "limited" if dns_ok else "problem")
                            self.assertEqual(report["checks"]["dns"], {"ok": dns_ok})
                            self.assertEqual(report["checks"]["tcp_443"], {"open": tcp_open})
                            self.assertEqual(report["checks"]["https"]["ok"], False)
                            self.assertNotIn("status_code", report["checks"]["https"])
                            self.assertIn("synthetic TLS evidence", report["checks"]["https"]["error"])
                            matches = [f for f in report["findings"] if f["title"] == title]
                            self.assertEqual(len(matches), int(typed))
                            if typed:
                                self.assertIn(safeguard, matches[0]["action"])
                                self.assertNotIn("synthetic TLS evidence", str(matches))
                            for operation in (dns, tcp, ping, fetch):
                                operation.assert_called_once()
                            self.assertEqual(fetch.call_args.args[0].get_method(), "HEAD")
