"""Offline, version-aware direct TCP timeout documentation."""
import inspect
import os
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
from urllib.error import URLError

from netscope.smart import diagnose
from netscope.cli import check_port


class TcpTimeoutGuideTests(unittest.TestCase):
    def test_guide_distinguishes_timeout_from_remote_refusal(self):
        doc = (Path(__file__).resolve().parents[1] / "docs/report-workflow.md").read_text("utf-8")
        section = " ".join(doc.split("### Read a direct TCP timeout separately", 1)[1]
                           .split("In a supporting revision", 1)[0].split())
        for phrase in ("TCP connection timed out", "TCP: the direct connection timed out",
                       "not evidence of a remote refusal, a closed port, or a service outage",
                       "primary status and other observations remain unchanged",
                       "Earlier revisions may retain the nonblank native timeout description",
                       "ordinary untyped error", "later cleanup failure", "no new connection, request, retry or target"):
            self.assertIn(phrase, section)

    def test_pinned_old_and_new_mocked_diagnosis(self):
        modern = '"tcp_timeout_title"' in inspect.getsource(diagnose)
        blank_fallback = "TCP connection timed out" in inspect.getsource(check_port)
        if "NETSCOPE_TCP_TIMEOUT_DOCS_EXPECT" in os.environ:
            self.assertEqual(modern, os.environ["NETSCOPE_TCP_TIMEOUT_DOCS_EXPECT"] == "1")
        for error, typed in ((TimeoutError(), True), (TimeoutError("fixture timeout detail"), True),
                             (OSError("fixture timeout detail"), False)):
            for dns_ok in (False, True):
                for https_ok in (False, True):
                    with (
                        self.subTest(error=type(error), dns=dns_ok, https=https_ok),
                        patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": dns_ok}, None)) as dns,
                        patch("netscope.cli.socket.create_connection", side_effect=error) as tcp,
                        patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                        patch("netscope.smart.urlopen", side_effect=None if https_ok else URLError("fixture")) as https,
                    ):
                        response = MagicMock()
                        response.__enter__.return_value.status = 200
                        https.return_value = response
                        result = diagnose("fixture.invalid")
                        self.assertEqual(result["status"], "healthy" if dns_ok and https_ok else
                                         "limited" if dns_ok or https_ok else "problem")
                        self.assertEqual(result["checks"]["dns"], {"ok": dns_ok})
                        self.assertEqual(result["checks"]["https"]["ok"], https_ok)
                        record = result["checks"]["tcp_443"]
                        self.assertIs(record["open"], False)
                        self.assertEqual(record["error"], "TCP connection timed out"
                                         if typed and (modern or (blank_fallback and not str(error))) else str(error))
                        matching = [f for f in result["findings"] if f["title"] == "TCP: the direct connection timed out"]
                        self.assertEqual(len(matching), int(modern and typed))
                        for operation in (dns, tcp, ping, https):
                            operation.assert_called_once()
                        self.assertEqual(https.call_args.args[0].get_method(), "HEAD")
