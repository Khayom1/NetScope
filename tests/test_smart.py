import unittest
from unittest.mock import patch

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
        self.assertIn("secure connection could not be established",
                      result["findings"][0]["title"].lower())

    @patch("netscope.smart.cli.ping_host", return_value={"ok": False, "error": "blocked"})
    @patch("netscope.smart.urlopen")
    @patch("netscope.smart.cli.check_port", return_value={"open": False, "port": 443})
    @patch("netscope.smart.cli.dns_lookup", return_value={"ok": True, "addresses": ["192.0.2.1"]})
    def test_http_error_response_still_confirms_https_transport(self, dns, port, urlopen, ping):
        from urllib.error import HTTPError

        urlopen.side_effect = HTTPError(
            "https://example.com/", 503, "Unavailable", {}, None
        )
        result = diagnose("example.com")
        self.assertEqual(result["status"], "healthy")
        self.assertTrue(result["checks"]["https"]["ok"])


    @patch("netscope.smart.cli.ping_host", return_value={"ok": False, "error": "blocked"})
    @patch("netscope.smart.urlopen")
    @patch("netscope.smart.cli.check_port", return_value={"open": True, "port": 443})
    @patch("netscope.smart.cli.dns_lookup", return_value={"ok": True, "addresses": ["2001:db8::1"]})
    def test_ipv6_literal_is_bracketed_in_https_request(self, dns, port, urlopen, ping):
        urlopen.return_value.__enter__.return_value.status = 200
        result = diagnose("2001:db8::1")
        request = urlopen.call_args.args[0]
        self.assertEqual(request.full_url, "https://[2001:db8::1]/")
        self.assertEqual(result["status"], "healthy")


if __name__ == "__main__":
    unittest.main()
