"""Explain a received gateway response without deducing a local outage."""
import io
import json
import unittest
from contextlib import redirect_stdout
from urllib.error import HTTPError
from unittest.mock import patch

from netscope import cli


class HttpGatewayFindingTests(unittest.TestCase):
    def test_gateway_response_not_local_failure_and_no_new_request(self):
        terms = {
            "en": ("gateway or proxy", "invalid response from an upstream server", "does not establish", "service operator"),
            "ru": ("шлюз или прокси", "некорректный ответ", "не устанавливает", "оператору сервиса"),
            "tg": ("дарвоза ё прокси", "ҷавоби нодуруст", "нишон намедиҳад", "мудири хадамот"),
        }
        for lang, (gateway, reason, limit, action) in terms.items():
            for raised in (True, False):
                with (
                    self.subTest(lang=lang, raised=raised),
                    patch("sys.argv", ["netscope", "diagnose", "fixture.test", "--lang", lang, "--json"]),
                    patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)) as dns,
                    patch("netscope.smart.cli.check_port", return_value={"open": True}) as tcp,
                    patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                    patch("netscope.smart.urlopen") as fetch,
                    redirect_stdout(io.StringIO()) as out,
                ):
                    if raised:
                        fetch.side_effect = HTTPError("https://fixture.test/", 502, "fixture", {}, None)
                    else:
                        fetch.return_value.__enter__.return_value.status = 502
                    cli.main()
                    report = json.loads(out.getvalue())
                    # Retain existing adapter semantics in both response paths.
                    self.assertEqual(report["status"], "healthy" if raised else "limited")
                    expected = {"checked": True, "ok": raised, "status_code": 502}
                    if raised:
                        expected["note"] = "The server returned an HTTP error status."
                    self.assertEqual(report["checks"]["https"], expected)
                    self.assertEqual(len(report["findings"]), 2)
                    finding = report["findings"][-1]
                    self.assertIn("502", finding["title"])
                    self.assertIn(gateway, finding["why"])
                    self.assertIn(reason, finding["why"])
                    self.assertIn(limit, finding["why"])
                    self.assertIn(action, finding["action"])
                    for attempt in (dns, tcp, ping, fetch):
                        attempt.assert_called_once()
                    self.assertEqual(fetch.call_args.args[0].get_method(), "HEAD")
