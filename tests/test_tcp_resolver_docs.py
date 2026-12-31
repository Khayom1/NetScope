"""Offline, version-aware direct TCP resolver documentation."""
import inspect
import os
import socket
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
from urllib.error import URLError

from netscope.smart import diagnose


class TcpResolverGuideTests(unittest.TestCase):
    def test_guide_distinguishes_direct_resolver_from_independent_dns(self):
        doc = (Path(__file__).resolve().parents[1] / "docs/report-workflow.md").read_text("utf-8")
        section = " ".join(doc.split("### Read a direct TCP adapter name-resolution error separately", 1)[1]
                           .split("In a supporting revision", 1)[0].split())
        for phrase in ("TCP connection reported a name-resolution error",
                       "TCP: the direct connection reported a name-resolution error",
                       "successful standalone DNS lookup can coexist",
                       "not prove that a remote port is closed",
                       "other check records remain unchanged",
                       "Earlier revisions may retain native exception text",
                       "untyped error", "later cleanup error", "no new connection, request, retry or target"):
            self.assertIn(phrase, section)

    def test_pinned_old_and_new_mocked_diagnosis(self):
        modern = '"tcp_resolver_title"' in inspect.getsource(diagnose)
        if "NETSCOPE_TCP_RESOLVER_DOCS_EXPECT" in os.environ:
            self.assertEqual(modern, os.environ["NETSCOPE_TCP_RESOLVER_DOCS_EXPECT"] == "1")
        for error, typed in ((socket.gaierror(socket.EAI_AGAIN, "fixture resolver detail"), True),
                             (socket.gaierror(socket.EAI_NONAME, "fixture resolver detail"), True),
                             (OSError("fixture resolver detail"), False)):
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
                        self.assertEqual(record["error"], "TCP connection reported a name-resolution error"
                                         if modern and typed else str(error))
                        matching = [f for f in result["findings"] if f["title"] == "TCP: the direct connection reported a name-resolution error"]
                        self.assertEqual(len(matching), int(modern and typed))
                        for operation in (dns, tcp, ping, https):
                            operation.assert_called_once()
                        self.assertEqual(https.call_args.args[0].get_method(), "HEAD")
