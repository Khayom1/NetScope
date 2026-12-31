"""Typed local HTTPS access denials retain independent observations."""
import unittest
from unittest.mock import patch
from urllib.error import URLError

from netscope.smart import diagnose


class HttpsPermissionTests(unittest.TestCase):
    def test_direct_and_wrapped_denial_does_not_expose_native_text(self):
        for lang, title in (
            ("en", "HTTPS: local request access was denied"),
            ("ru", "HTTPS: локальный доступ к запросу запрещён"),
            ("tg", "HTTPS: иҷозати дархости маҳаллӣ дода нашуд"),
        ):
            for dns_ok, tcp_open in ((True, True), (True, False), (False, True), (False, False)):
                failure = PermissionError("synthetic private marker")
                for error in (failure, URLError(failure)):
                    with (
                        self.subTest(lang=lang, dns=dns_ok, tcp=tcp_open, error=type(error)),
                        patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": dns_ok}, None)) as dns,
                        patch("netscope.smart.cli.check_port", return_value={"open": tcp_open}) as tcp,
                        patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                        patch("netscope.smart.urlopen", side_effect=error) as request,
                    ):
                        result = diagnose("fixture.invalid", lang=lang)
                        self.assertEqual(result["checks"]["https"], {"checked": True, "ok": False,
                            "error": "HTTPS request access was denied locally"})
                        self.assertEqual(result["checks"]["dns"], {"ok": dns_ok})
                        self.assertEqual(result["checks"]["tcp_443"], {"open": tcp_open})
                        self.assertEqual(result["status"], "limited" if dns_ok else "problem")
                        self.assertEqual(sum(f["title"] == title for f in result["findings"]), 1)
                        self.assertNotIn("synthetic private marker", str(result))
                        for operation in (dns, tcp, ping, request):
                            operation.assert_called_once()
                        self.assertEqual(request.call_args.args[0].get_method(), "HEAD")

    def test_untyped_failure_with_similar_words_is_not_a_permission_verdict(self):
        with (
            patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)),
            patch("netscope.smart.cli.check_port", return_value={"open": True}),
            patch("netscope.smart.cli.ping_host", return_value={"ok": True}),
            patch("netscope.smart.urlopen", side_effect=OSError("access denied fixture")),
        ):
            report = diagnose("fixture.invalid")
        self.assertEqual(report["checks"]["https"]["error"], "access denied fixture")
        self.assertFalse(any(f["title"] == "HTTPS: local request access was denied" for f in report["findings"]))
