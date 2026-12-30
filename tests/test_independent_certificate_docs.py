"""Version-aware guide evidence for independent failures, using no network."""
import inspect
import ssl
import unittest
from pathlib import Path
from urllib.error import URLError
from unittest.mock import patch
from netscope.smart import diagnose


class IndependentCertificateDocs(unittest.TestCase):
    def test_guide_does_not_infer_direct_tcp_or_valid_certificate(self):
        doc = (Path(__file__).resolve().parents[1] / "docs/report-workflow.md").read_text("utf-8")
        section = " ".join(doc.split("### Read a certificate verification failure")[1]
                           .split("### When a local response")[0].split())
        for phrase in (
            "even when DNS or the direct TCP check failed",
            "The separate HTTPS request reported a certificate verification failure",
            "does not claim that the direct TCP check connected",
            "absence of that finding is not proof of a valid certificate",
            "headline remains `problem` if DNS and HTTPS failed, or `limited` if only HTTPS failed",
            "Keep certificate verification enabled",
        ):
            self.assertIn(phrase, section)

    def test_recorded_checks_and_headline_remain_independent(self):
        new_independent = "https_certificate_independent_title" in inspect.getsource(diagnose)
        typed_recognition = "https_certificate_failed" in inspect.getsource(diagnose)
        titles = {
            "en": "The separate HTTPS request reported a certificate verification failure",
            "ru": "Отдельный запрос HTTPS сообщил об ошибке проверки сертификата",
            "tg": "Дархости ҷудогонаи HTTPS хатои тасдиқи сертификатро нишон дод",
        }
        guards = {"en": "Keep certificate verification enabled",
                  "ru": "Не отключайте проверку сертификатов",
                  "tg": "Санҷиши сертификатро хомӯш накунед"}
        phrase = "synthetic certificate error"
        for lang, title in titles.items():
            for dns_ok, tcp_open in ((False, False), (False, True), (True, False), (True, True)):
                for exc, typed in (
                    (ssl.SSLCertVerificationError(phrase), True),
                    (URLError(ssl.SSLCertVerificationError(phrase)), True),
                    (URLError(phrase), False),
                ):
                    with (
                        self.subTest(lang=lang, dns=dns_ok, tcp=tcp_open, typed=typed),
                        patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": dns_ok}, None)) as dns,
                        patch("netscope.smart.cli.check_port", return_value={"open": tcp_open}) as tcp,
                        patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                        patch("netscope.smart.urlopen", side_effect=exc) as fetch,
                    ):
                        result = diagnose("fixture.invalid", lang=lang)
                        self.assertEqual(result["status"], "limited" if dns_ok else "problem")
                        self.assertEqual(result["checks"]["dns"], {"ok": dns_ok})
                        self.assertEqual(result["checks"]["tcp_443"], {"open": tcp_open})
                        self.assertEqual(result["checks"]["https"],
                                         {"checked": True, "ok": False, "error": str(getattr(exc, "reason", exc))})
                        findings = result["findings"]
                        expected_independent = typed and new_independent and not (dns_ok and tcp_open)
                        self.assertEqual(sum(f["title"] == title for f in findings), int(expected_independent))
                        if typed and typed_recognition and (new_independent or (dns_ok and tcp_open)):
                            self.assertEqual(sum(guards[lang] in f["action"] for f in findings), 1)
                        for once in (dns, tcp, ping, fetch):
                            once.assert_called_once()
                        self.assertEqual(fetch.call_args.args[0].get_method(), "HEAD")
                        self.assertEqual(fetch.call_args.kwargs, {"timeout": 3.0})
