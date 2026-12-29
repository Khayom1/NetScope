"""A recorded HTTP Gone response concerns one resource, not a site's availability."""
import io
import json
import unittest
from contextlib import redirect_stdout
from urllib.error import HTTPError
from unittest.mock import patch

from netscope import cli


class HttpGoneFindingTests(unittest.TestCase):
    def test_gone_response_does_not_infer_whole_site_outage_or_retry(self):
        terms = {
            "en": ("no longer available at the requested address", "likely permanent", "whole site", "current address"),
            "ru": ("больше недоступен по запрошенному адресу", "вероятно, постоянное", "весь сайт", "актуальный адрес"),
            "tg": ("дигар дар суроғаи дархостшуда дастрас нест", "эҳтимол ин ҳолат доимӣ", "тамоми сомона", "Суроғаи ҷориро"),
        }
        for lang, (reason, likelihood, limit, action) in terms.items():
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
                        fetch.side_effect = HTTPError("https://fixture.test/", 410, "fixture", {}, None)
                    else:
                        fetch.return_value.__enter__.return_value.status = 410
                    cli.main()
                    report = json.loads(out.getvalue())
                    self.assertEqual(report["status"], "healthy")
                    raw = {"checked": True, "ok": True, "status_code": 410}
                    if raised:
                        raw["note"] = "The server returned an HTTP error status."
                    self.assertEqual(report["checks"]["https"], raw)
                    self.assertEqual(len(report["findings"]), 2)
                    finding = report["findings"][-1]
                    self.assertIn("410", finding["title"])
                    self.assertIn(reason, finding["why"])
                    self.assertIn(likelihood, finding["why"])
                    self.assertIn(limit, finding["why"])
                    self.assertIn(action, finding["action"])
                    for attempt in (dns, tcp, ping, fetch):
                        attempt.assert_called_once()
                    self.assertEqual(fetch.call_args.args[0].get_method(), "HEAD")
