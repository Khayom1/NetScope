"""Separate a received HTTP 408 response from a local transport timeout."""
import io
import json
import unittest
from contextlib import redirect_stdout
from urllib.error import HTTPError, URLError
from unittest.mock import patch

from netscope import cli


class HttpRequestTimeoutTests(unittest.TestCase):
    def test_response_and_local_timeout_keep_distinct_evidence(self):
        terms = {
            "en": ("did not receive a complete request in time", "not the same as its local HTTPS timeout", "does not identify"),
            "ru": ("не получил полный запрос вовремя", "не то же самое", "не показывает"),
            "tg": ("дархости пурраро сари вақт нагирифт", "ин аз анҷоми муҳлати интизории маҳаллии HTTPS фарқ мекунад", "нишон намедиҳад"),
        }
        for lang, (meaning, distinction, limit) in terms.items():
            for scenario in ("http_error", "response", "local_timeout"):
                with (
                    self.subTest(lang=lang, scenario=scenario),
                    patch("sys.argv", ["netscope", "diagnose", "fixture.test", "--lang", lang, "--json"]),
                    patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)) as dns,
                    patch("netscope.smart.cli.check_port", return_value={"open": True}) as tcp,
                    patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                    patch("netscope.smart.urlopen") as fetch,
                    redirect_stdout(io.StringIO()) as out,
                ):
                    if scenario == "http_error":
                        fetch.side_effect = HTTPError("https://fixture.test/", 408, "fixture", {}, None)
                    elif scenario == "response":
                        fetch.return_value.__enter__.return_value.status = 408
                    else:
                        fetch.side_effect = URLError(TimeoutError("fixture timeout"))
                    cli.main()
                    report = json.loads(out.getvalue())
                    https = report["checks"]["https"]
                    if scenario == "local_timeout":
                        self.assertEqual(report["status"], "limited")
                        self.assertFalse(https["ok"])
                        self.assertNotIn("status_code", https)
                        self.assertEqual(len(report["findings"]), 1)
                        self.assertNotIn(meaning, report["findings"][0]["why"])
                    else:
                        self.assertEqual(report["status"], "healthy")
                        expected = {"checked": True, "ok": True, "status_code": 408}
                        if scenario == "http_error":
                            expected["note"] = "The server returned an HTTP error status."
                        self.assertEqual(https, expected)
                        self.assertEqual(len(report["findings"]), 2)
                        finding = report["findings"][-1]
                        self.assertIn("408", finding["title"])
                        self.assertIn(meaning, finding["why"])
                        self.assertIn(distinction, finding["why"])
                        self.assertIn(limit, finding["action"])
                    for attempt in (dns, tcp, ping, fetch):
                        attempt.assert_called_once()
                    self.assertEqual(fetch.call_args.args[0].get_method(), "HEAD")
