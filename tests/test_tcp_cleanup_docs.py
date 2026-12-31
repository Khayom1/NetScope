"""Version-aware mock fixtures for connection establishment and later cleanup."""
import inspect
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from netscope.cli import check_port, ipv6_check


class TcpCleanupGuideTests(unittest.TestCase):
    def test_guide_distinguishes_cleanup_and_actual_connect_failure(self):
        text = (Path(__file__).resolve().parents[1] / "docs/report-workflow.md").read_text("utf-8")
        section = " ".join(text.split("### Read a standalone DNS or TCP failure")[1].split())
        for phrase in (
            "distinguish connection establishment from socket cleanup",
            "retains `open: true`",
            "no failed-connect error is invented and no retry is made",
            "actual connection or context entry failure still reports a failed check",
            "retain the first successfully connected address",
            "do not advance to another address merely because cleanup failed",
            "not proof that the first address was unreachable",
        ):
            self.assertIn(phrase, section)

    def test_version_aware_direct_and_ipv6_mock_outcomes(self):
        newer = "_connect_for_evidence" in inspect.getsource(check_port)
        first = MagicMock()
        first.__exit__.side_effect = OSError("synthetic cleanup")
        second = MagicMock()
        with patch("netscope.cli.socket.create_connection", return_value=first) as connect:
            direct = check_port("fixture.invalid", 443)
            self.assertEqual(direct["open"], newer)
            self.assertEqual(direct.get("error"), None if newer else "synthetic cleanup")
            connect.assert_called_once()
        addresses = ["2001:db8::1", "2001:db8::2"]
        with (
            patch("netscope.cli.dns_lookup", return_value={"ok": True, "addresses": addresses}) as dns,
            patch("netscope.cli.socket.create_connection", side_effect=[first, second]) as connect,
        ):
            result = ipv6_check("fixture.invalid")
            dns.assert_called_once()
            self.assertTrue(result["connectivity_available"])
            self.assertTrue(result["tcp_443_reachable"])
            self.assertEqual(result["tested_address"], addresses[0 if newer else 1])
            self.assertEqual(result["ipv6_addresses"], addresses)
            self.assertEqual(connect.call_count, 1 if newer else 2)
        with patch("netscope.cli.socket.create_connection", side_effect=OSError("synthetic refused")) as connect:
            failed = check_port("fixture.invalid", 443)
            self.assertFalse(failed["open"])
            self.assertEqual(failed["error"], "synthetic refused")
            connect.assert_called_once()
