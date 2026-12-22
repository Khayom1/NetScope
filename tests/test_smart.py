import io
import json
import unittest
from contextlib import redirect_stdout
from urllib.error import HTTPError
from unittest.mock import patch

from netscope import cli
from netscope.smart import diagnose


class SmartDiagnosisTests(unittest.TestCase):
    @patch("netscope.smart.cli.ping_host", return_value={"ok": False, "error": "blocked"})
    @patch("netscope.smart.urlopen")
    @patch("netscope.smart.cli.check_port", return_value={"open": True, "port": 443})
    @patch("netscope.smart.cli.dns_lookup", return_value={"ok": True, "addresses": ["192.0.2.1"]})
    def test_healthy_https_even_when_ping_blocked(self, dns, port, urlopen, ping):
        response = urlopen.return_value.__enter__.return_value
        response.status = 200
        result = diagnose("example.com")
        self.assertEqual(result["status"], "healthy")
        self.assertTrue(any("secure connection" in item["title"].lower()
                            for item in result["findings"]))

    @patch("netscope.smart.cli.ping_host", return_value={"ok": False, "error": "blocked"})
    @patch("netscope.smart.urlopen", side_effect=OSError("offline"))
    @patch("netscope.smart.cli.check_port", return_value={"open": False})
    @patch("netscope.smart.cli.dns_lookup", return_value={"ok": False, "error": "no dns"})
    def test_dns_failure_is_explained(self, dns, port, urlopen, ping):
        result = diagnose("bad.invalid")
        self.assertEqual(result["status"], "problem")
        self.assertIn("DNS", result["findings"][0]["title"])

    def test_timeout_is_bounded(self):
        with self.assertRaises(ValueError):
            diagnose("example.com", timeout=99)


    @patch("netscope.smart.cli.ping_host", return_value={"ok": False, "error": "blocked"})
    @patch("netscope.smart.urlopen", side_effect=OSError("offline"))
    @patch("netscope.smart.cli.check_port", return_value={"open": False})
    @patch("netscope.smart.cli.dns_lookup", return_value={"ok": False, "error": "no dns"})
    def test_diagnosis_supports_three_languages(self, dns, port, urlopen, ping):
        tajik = diagnose("bad.invalid", lang="tg")
        russian = diagnose("bad.invalid", lang="ru")
        english = diagnose("bad.invalid", lang="en")
        self.assertIn("суроғаи IP", tajik["findings"][0]["title"])
        self.assertIn("не удалось", russian["findings"][0]["title"])
        self.assertIn("could not be resolved", english["findings"][0]["title"])

    def test_diagnosis_rejects_unsupported_language(self):
        with self.assertRaises(ValueError):
            diagnose("example.com", lang="fr")


    @patch("netscope.smart.cli.ping_host", return_value={"ok": False, "error": "blocked"})
    @patch("netscope.smart.urlopen", side_effect=OSError("TLS handshake failed"))
    @patch("netscope.smart.cli.check_port", return_value={"open": True, "port": 443})
    @patch("netscope.smart.cli.dns_lookup", return_value={"ok": True, "addresses": ["192.0.2.1"]})
    def test_open_tcp_port_does_not_mask_failed_https(self, dns, port, urlopen, ping):
        result = diagnose("example.com")
        self.assertEqual(result["status"], "limited")
        self.assertTrue(result["checks"]["tcp_443"]["open"])
        self.assertFalse(result["checks"]["https"]["ok"])
        self.assertIn("TCP port 443 was reachable, but HTTPS failed",
                      result["findings"][0]["title"])

    @patch("netscope.smart.cli.ping_host", return_value={"ok": False, "error": "blocked"})
    @patch("netscope.smart.urlopen")
    @patch("netscope.smart.cli.check_port", return_value={"open": False, "port": 443})
    @patch("netscope.smart.cli.dns_lookup", return_value={"ok": True, "addresses": ["192.0.2.1"]})
    def test_http_error_response_still_confirms_https_transport(self, dns, port, urlopen, ping):
        urlopen.side_effect = HTTPError(
            "https://example.com/", 503, "Unavailable", {}, None
        )
        result = diagnose("example.com")
        self.assertEqual(result["status"], "healthy")
        self.assertTrue(result["checks"]["https"]["ok"])


    def test_cli_explains_http_errors_without_marking_https_unreachable(self):
        # All network-dependent calls are mocked; .test never goes on the wire.
        expected = {
            ("en", 404): ("returned HTTP", "Check the URL"),
            ("en", 503): ("returned HTTP", "Retry later"),
            ("ru", 404): ("ответ HTTP", "Проверьте URL"),
            ("ru", 503): ("ответ HTTP", "Повторите попытку позже"),
            ("tg", 404): ("ҷавоби HTTP", "Суроға"),
            ("tg", 503): ("ҷавоби HTTP", "Баъдтар такрор кунед"),
        }
        for (lang, code), (title, action) in expected.items():
            with (
                self.subTest(lang=lang, code=code),
                patch("sys.argv", ["netscope", "diagnose", "fixture.test", "--lang", lang, "--json"]),
                patch("netscope.smart.cli.dns_lookup", return_value={"ok": True}),
                patch("netscope.smart.cli.check_port", return_value={"open": True}),
                patch("netscope.smart.cli.ping_host", return_value={"ok": True}),
                patch("netscope.smart.urlopen", side_effect=HTTPError(
                    "https://fixture.test/", code, "Fixture error", {}, None
                )),
                redirect_stdout(io.StringIO()) as out,
            ):
                cli.main()
                result = json.loads(out.getvalue())
                self.assertEqual(result["status"], "healthy")
                self.assertTrue(result["checks"]["https"]["ok"])
                self.assertEqual(result["checks"]["https"]["status_code"], code)
                self.assertEqual(len(result["findings"]), 2)
                finding = result["findings"][1]
                self.assertIn(f"{title} {code}", finding["title"])
                self.assertTrue(finding["action"].startswith(action))

    def test_cli_distinguishes_tcp_success_from_tcp_failure_when_https_fails(self):
        expected = {
            ("en", True): ("TCP port 443 was reachable", "date and time"),
            ("en", False): ("could not reach TCP port 443", "firewall"),
            ("ru", True): ("TCP-порт 443 доступен", "дату и время"),
            ("ru", False): ("TCP-портом 443 не удалось", "брандмауэра"),
            ("tg", True): ("TCP-порти 443 дастрас буд", "Сана ва вақт"),
            ("tg", False): ("ба TCP-порти 443 муваффақ нашуд", "сипар"),
        }
        for (lang, tcp_open), (title, action) in expected.items():
            with (
                self.subTest(lang=lang, tcp_open=tcp_open),
                patch("sys.argv", ["netscope", "diagnose", "fixture.test", "--lang", lang, "--json"]),
                patch("netscope.smart.cli.dns_lookup", return_value={"ok": True}),
                patch("netscope.smart.cli.check_port", return_value={"open": tcp_open}),
                patch("netscope.smart.cli.ping_host", return_value={"ok": True}),
                patch("netscope.smart.urlopen", side_effect=OSError("fixture HTTPS failure")),
                redirect_stdout(io.StringIO()) as out,
            ):
                cli.main()
                result = json.loads(out.getvalue())
                self.assertEqual(result["status"], "limited")
                self.assertIs(result["checks"]["tcp_443"]["open"], tcp_open)
                self.assertFalse(result["checks"]["https"]["ok"])
                self.assertEqual(len(result["findings"]), 1)
                self.assertIn(title, result["findings"][0]["title"])
                self.assertIn(action, result["findings"][0]["action"])

    def test_successful_https_response_has_no_http_error_finding(self):
        with (
            patch("netscope.smart.cli.dns_lookup", return_value={"ok": True}),
            patch("netscope.smart.cli.check_port", return_value={"open": True}),
            patch("netscope.smart.cli.ping_host", return_value={"ok": True}),
            patch("netscope.smart.urlopen") as request,
        ):
            request.return_value.__enter__.return_value.status = 200
            result = diagnose("fixture.test")
        self.assertEqual(result["status"], "healthy")
        self.assertEqual(len(result["findings"]), 1)

if __name__ == "__main__":
    unittest.main()
