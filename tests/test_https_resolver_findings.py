"""The HTTPS adapter's name-resolution error is not the standalone DNS result."""
import socket
import unittest
from urllib.error import URLError
from unittest.mock import patch

from netscope.smart import diagnose


class HttpsResolverFindingsTests(unittest.TestCase):
    def test_separate_resolver_error_does_not_replace_independent_dns(self):
        for lang, title in (
            ("en", "HTTPS reported a name-resolution error"),
            ("ru", "HTTPS сообщил об ошибке разрешения имени"),
            ("tg", "HTTPS хатои ҳалкунии номро хабар дод"),
        ):
            for dns_ok, tcp_open in ((True, True), (True, False), (False, True), (False, False)):
                for failure, typed in (
                    (socket.gaierror(socket.EAI_AGAIN, "synthetic resolver evidence"), True),
                    (socket.gaierror(socket.EAI_NONAME, "synthetic resolver evidence"), True),
                    (OSError("synthetic resolver evidence"), False),
                ):
                    for error in (failure, URLError(failure)):
                        with (
                            self.subTest(lang=lang, dns=dns_ok, tcp=tcp_open, error=type(failure)),
                            patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": dns_ok}, None)) as dns,
                            patch("netscope.smart.cli.check_port", return_value={"open": tcp_open}) as tcp,
                            patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                            patch("netscope.smart.urlopen", side_effect=error) as request,
                        ):
                            report = diagnose("fixture.invalid", lang=lang)
                            self.assertEqual(report["status"], "limited" if dns_ok else "problem")
                            self.assertEqual(report["checks"]["dns"], {"ok": dns_ok})
                            self.assertEqual(report["checks"]["tcp_443"], {"open": tcp_open})
                            self.assertEqual(report["checks"]["https"], {"checked": True, "ok": False,
                                "error": str(failure)})
                            matching = [f for f in report["findings"] if f["title"] == title]
                            self.assertEqual(len(matching), int(typed))
                            if matching:
                                self.assertNotIn("synthetic resolver evidence", str(matching))
                            for attempt in (dns, tcp, ping, request):
                                attempt.assert_called_once()
                            self.assertEqual(request.call_args.args[0].get_method(), "HEAD")
