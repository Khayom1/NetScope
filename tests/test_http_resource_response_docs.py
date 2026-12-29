"""The documented raw response information holds without live diagnostic calls."""
import unittest
from pathlib import Path
from urllib.error import HTTPError
from unittest.mock import patch

from netscope.smart import diagnose


class HttpResourceResponseDocsTests(unittest.TestCase):
    def test_proxy_and_gone_response_fields_are_distinct_from_origin_access(self):
        doc = (Path(__file__).resolve().parents[1] / "docs/report-workflow.md").read_text(encoding="utf-8")
        section = doc.split("### HTTP and local-service caveats")[1].split(
            "### Distinguish an HTTP response from a local timeout")[0]
        for phrase in (
            "proxy requires valid authentication",
            "not that the destination account requires sign-in",
            "likely gone permanently",
            "whole site is offline",
            "independently recorded",
            "not successful authentication or content retrieval",
            "Older\nrevisions may use generic 4xx guidance",
            "proxy credential check or retry the old address automatically",
        ):
            self.assertIn(phrase, section)
        for code in (407, 410):
            for returned in (False, True):
                for lang in ("en", "ru", "tg"):
                    with (
                        self.subTest(code=code, returned=returned, lang=lang),
                        patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)) as dns,
                        patch("netscope.smart.cli.check_port", return_value={"open": True}) as tcp,
                        patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                        patch("netscope.smart.urlopen") as fetch,
                    ):
                        if returned:
                            fetch.return_value.__enter__.return_value.status = code
                        else:
                            fetch.side_effect = HTTPError("https://fixture.invalid/", code, "fixture", {}, None)
                        report = diagnose("fixture.invalid", lang=lang)
                        expected = {"checked": True, "ok": True, "status_code": code}
                        if not returned:
                            expected["note"] = "The server returned an HTTP error status."
                        self.assertEqual(report["checks"]["https"], expected)
                        self.assertEqual(report["status"], "healthy")
                        for attempt in (dns, tcp, ping, fetch):
                            attempt.assert_called_once()
                        request = fetch.call_args.args[0]
                        self.assertEqual(request.get_method(), "HEAD")
                        self.assertFalse(request.has_header("Authorization"))
                        self.assertFalse(request.has_header("Proxy-Authorization"))
