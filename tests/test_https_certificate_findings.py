"""Typed certificate failures are not a reason to weaken verification."""
import ssl
import unittest
from urllib.error import URLError
from unittest.mock import patch

from netscope.smart import diagnose


class CertificateFindingTests(unittest.TestCase):
    def test_certificate_validation_failure_uses_typed_evidence_only(self):
        expected = {
            "en": ("certificate verification failed", "does not establish", "Keep certificate verification enabled"),
            "ru": ("проверка сертификата HTTPS не удалась", "не определяет", "Не отключайте проверку сертификатов"),
            "tg": ("тасдиқи сертификати HTTPS ноком шуд", "нишон намедиҳад", "Санҷиши сертификатро хомӯш накунед"),
        }
        phrase = "synthetic certificate verification failed"
        for lang, (title, why, action) in expected.items():
            cases = (
                (ssl.SSLCertVerificationError(phrase), True),
                (URLError(ssl.SSLCertVerificationError(phrase)), True),
                (ssl.SSLError(phrase), False),
                (URLError(phrase), False),
                (OSError(phrase), False),
            )
            for error, typed in cases:
                with (
                    self.subTest(lang=lang, error=type(error).__name__, typed=typed),
                    patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)) as dns,
                    patch("netscope.smart.cli.check_port", return_value={"open": True}) as tcp,
                    patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                    patch("netscope.smart.urlopen", side_effect=error) as fetch,
                ):
                    result = diagnose("fixture.invalid", lang=lang)
                    self.assertEqual(result["status"], "limited")
                    raw = result["checks"]["https"]
                    self.assertIs(raw["ok"], False)
                    self.assertNotIn("status_code", raw)
                    self.assertIn(phrase, raw["error"])
                    finding = result["findings"][0]
                    if typed:
                        self.assertIn(title, finding["title"])
                        self.assertIn(why, finding["why"])
                        self.assertIn(action, finding["action"])
                    else:
                        self.assertNotIn(title, finding["title"])
                    for attempt in (dns, tcp, ping, fetch):
                        attempt.assert_called_once()
                    self.assertEqual(fetch.call_args.kwargs, {"timeout": 3.0})
                    self.assertEqual(fetch.call_args.args[0].get_method(), "HEAD")

    def test_typed_https_certificate_failure_keeps_independent_dns_and_tcp_evidence(self):
        titles = {
            "en": "The separate HTTPS request reported a certificate verification failure",
            "ru": "Отдельный запрос HTTPS сообщил об ошибке проверки сертификата",
            "tg": "Дархости ҷудогонаи HTTPS хатои тасдиқи сертификатро нишон дод",
        }
        keep = {"en": "Keep certificate verification enabled", "ru": "Не отключайте проверку сертификатов",
                "tg": "Санҷиши сертификатро хомӯш накунед"}
        for lang, title in titles.items():
            for dns_ok, tcp_open in ((False, False), (False, True), (True, False), (True, True)):
                for error, typed in (
                    (ssl.SSLCertVerificationError("synthetic certificate"), True),
                    (URLError(ssl.SSLCertVerificationError("synthetic certificate")), True),
                    (ssl.SSLError("synthetic certificate"), False),
                ):
                    with (
                        self.subTest(lang=lang, dns=dns_ok, tcp=tcp_open, typed=typed),
                        patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": dns_ok}, None)) as dns,
                        patch("netscope.smart.cli.check_port", return_value={"open": tcp_open}) as tcp,
                        patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                        patch("netscope.smart.urlopen", side_effect=error) as fetch,
                    ):
                        report = diagnose("fixture.invalid", lang=lang)
                        self.assertEqual(report["status"], "limited" if dns_ok else "problem")
                        self.assertEqual(report["checks"]["dns"], {"ok": dns_ok})
                        self.assertEqual(report["checks"]["tcp_443"], {"open": tcp_open})
                        self.assertFalse(report["checks"]["https"]["ok"])
                        self.assertNotIn("status_code", report["checks"]["https"])
                        independent = [f for f in report["findings"] if f["title"] == title]
                        self.assertEqual(len(independent), int(typed and not (dns_ok and tcp_open)))
                        if typed:
                            safeguards = [f for f in report["findings"] if keep[lang] in f["action"]]
                            self.assertEqual(len(safeguards), 1)
                        for operation in (dns, tcp, ping, fetch):
                            operation.assert_called_once()
                        self.assertEqual(fetch.call_args.args[0].get_method(), "HEAD")
