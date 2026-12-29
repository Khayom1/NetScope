"""Explain recorded access responses without adding credentials or requests."""
import io
import json
import unittest
from contextlib import redirect_stdout
from urllib.error import HTTPError
from unittest.mock import patch

from netscope import cli


class HttpAccessFindingTests(unittest.TestCase):
    def test_access_responses_are_not_connection_failures_or_credential_checks(self):
        expected = {
            "en": ("lacks valid authentication", "did not attempt to sign in",
                   "understood the request but refused it", "does not identify", "permission"),
            "ru": ("нет действительной аутентификации", "не пытался войти",
                   "понял запрос, но отказался", "не указывает", "разрешён ли"),
            "tg": ("аутентификатсияи дуруст надорад", "кӯшиши ворид шудан накард",
                   "дархостро фаҳмид, вале иҷрои онро рад кард", "сабаби радро нишон намедиҳад", "иҷозат аст"),
        }
        host = "fixture.test"
        for lang, terms in expected.items():
            for code in (401, 403):
                # Both native raised HTTPError and returned response are supported.
                for raised in (True, False):
                    with (
                        self.subTest(lang=lang, code=code, raised=raised),
                        patch("sys.argv", ["netscope", "diagnose", host, "--lang", lang, "--json"]),
                        patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)) as dns,
                        patch("netscope.smart.cli.check_port", return_value={"open": True}) as tcp,
                        patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                        patch("netscope.smart.urlopen") as fetch,
                        redirect_stdout(io.StringIO()) as out,
                    ):
                        if raised:
                            fetch.side_effect = HTTPError(
                                f"https://{host}/", code, "fixture",
                                {"WWW-Authenticate": 'Basic realm="fixture-private-value"'}, None
                            )
                        else:
                            fetch.return_value.__enter__.return_value.status = code
                        cli.main()
                        report = json.loads(out.getvalue())
                        self.assertEqual(report["status"], "healthy")
                        raw = {"checked": True, "ok": True, "status_code": code}
                        if raised:
                            raw["note"] = "The server returned an HTTP error status."
                        self.assertEqual(report["checks"]["https"], raw)
                        self.assertEqual(len(report["findings"]), 2)
                        finding = report["findings"][-1]
                        self.assertIn(str(code), finding["title"])
                        if code == 401:
                            self.assertIn(terms[0], finding["why"])
                            self.assertIn(terms[1], finding["action"])
                        else:
                            self.assertIn(terms[2], finding["why"])
                            self.assertIn(terms[3], finding["why"])
                            self.assertIn(terms[4], finding["action"])
                        self.assertNotIn("fixture-private-value", out.getvalue())
                        for attempt in (dns, tcp, ping, fetch):
                            attempt.assert_called_once()
                        request = fetch.call_args.args[0]
                        self.assertEqual(request.get_method(), "HEAD")
                        self.assertFalse(request.has_header("Authorization"))
