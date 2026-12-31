"""Preserve independent typed timeout evidence in mock-only diagnostics."""
import unittest
from urllib.error import URLError, HTTPError
from unittest.mock import patch

from netscope.smart import diagnose


class IndependentHttpsTimeoutTests(unittest.TestCase):
    def test_typed_timeout_remains_distinct_from_http_408_and_generic_error(self):
        texts = {
            "en": ("The separate HTTPS request timed out", "does not establish"),
            "ru": ("Истекло время ожидания отдельного запроса HTTPS", "не определяет"),
            "tg": ("Муҳлати интизории дархости ҷудогонаи HTTPS ба охир расид", "муайян намекунад"),
        }
        for lang, (title, limit) in texts.items():
            for dns_ok, tcp_open in ((False, False), (False, True), (True, False), (True, True)):
                for failure, typed, response in (
                    (TimeoutError(), True, False),
                    (URLError(TimeoutError("fixture timeout")), True, False),
                    (URLError("fixture timeout"), False, False),
                    (HTTPError("https://fixture.invalid/", 408, "fixture", {}, None), False, True),
                ):
                    with (
                        self.subTest(lang=lang, dns=dns_ok, tcp=tcp_open, typed=typed, response=response),
                        patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": dns_ok}, None)) as dns,
                        patch("netscope.smart.cli.check_port", return_value={"open": tcp_open}) as tcp,
                        patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                        patch("netscope.smart.urlopen", side_effect=failure) as fetch,
                    ):
                        report = diagnose("fixture.invalid", lang=lang)
                        self.assertEqual(report["checks"]["dns"], {"ok": dns_ok})
                        self.assertEqual(report["checks"]["tcp_443"], {"open": tcp_open})
                        self.assertEqual(report["checks"]["https"]["ok"], response)
                        self.assertEqual(report["status"], ("healthy" if dns_ok else "limited") if response
                                         else ("limited" if dns_ok else "problem"))
                        if response:
                            self.assertEqual(report["checks"]["https"]["status_code"], 408)
                        else:
                            self.assertNotIn("status_code", report["checks"]["https"])
                            detail = str(getattr(failure, "reason", failure))
                            self.assertEqual(report["checks"]["https"]["error"], detail or "HTTPS request timed out")
                        independent = [f for f in report["findings"] if f["title"] == title]
                        self.assertEqual(len(independent), int(typed and not (dns_ok and tcp_open)))
                        if independent:
                            self.assertIn(limit, independent[0]["why"])
                        for attempt in (dns, tcp, ping, fetch):
                            attempt.assert_called_once()
                        self.assertEqual(fetch.call_args.kwargs, {"timeout": 3.0})
                        self.assertEqual(fetch.call_args.args[0].get_method(), "HEAD")
