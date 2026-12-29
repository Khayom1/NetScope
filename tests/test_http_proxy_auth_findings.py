"""Distinguish a recorded proxy authentication response from origin sign-in."""
import io
import json
import unittest
from contextlib import redirect_stdout
from urllib.error import HTTPError
from unittest.mock import patch

from netscope import cli


class HttpProxyAuthFindingTests(unittest.TestCase):
    def test_proxy_response_does_not_infer_origin_auth_or_retry(self):
        terms = {
            "en": ("proxy requires valid authentication", "does not establish", "configured proxy", "did not attempt"),
            "ru": ("прокси требует действительной аутентификации", "не означает", "настройки прокси", "не пытался"),
            "tg": ("прокси барои ин дархост аутентификатсияи дуруст", "нишон намедиҳад", "Танзимоти проксиро", "кӯшиши аутентификатсия"),
        }
        for lang, (reason, limitation, next_step, no_auth) in terms.items():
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
                        fetch.side_effect = HTTPError("https://fixture.test/", 407, "fixture",
                                                     {"Proxy-Authenticate": 'Basic realm="fixture-secret"'}, None)
                    else:
                        fetch.return_value.__enter__.return_value.status = 407
                    cli.main()
                    report = json.loads(out.getvalue())
                    self.assertEqual(report["status"], "healthy")
                    raw = {"checked": True, "ok": True, "status_code": 407}
                    if raised:
                        raw["note"] = "The server returned an HTTP error status."
                    self.assertEqual(report["checks"]["https"], raw)
                    self.assertEqual(len(report["findings"]), 2)
                    finding = report["findings"][-1]
                    self.assertIn("407", finding["title"])
                    self.assertIn(reason, finding["why"])
                    self.assertIn(limitation, finding["why"])
                    self.assertIn(next_step, finding["action"])
                    self.assertIn(no_auth, finding["action"])
                    self.assertNotIn("fixture-secret", out.getvalue())
                    for attempt in (dns, tcp, ping, fetch):
                        attempt.assert_called_once()
                    request = fetch.call_args.args[0]
                    self.assertEqual(request.get_method(), "HEAD")
                    self.assertFalse(request.has_header("Authorization"))
                    self.assertFalse(request.has_header("Proxy-Authorization"))
