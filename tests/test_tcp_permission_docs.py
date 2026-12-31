"""Keep local access-denial guidance consistent with version-aware evidence."""
import errno
import inspect
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from netscope.cli import check_port, ipv6_check


class TcpPermissionGuideTests(unittest.TestCase):
    def test_guide_distinguishes_local_permission_and_remote_port(self):
        guide = " ".join((Path(__file__).resolve().parents[1] /
                          "docs/report-workflow.md").read_text("utf-8").split())
        for phrase in (
            "TCP connection access was denied locally",
            "IPv6 TCP connection access was denied locally",
            "TCP: local connection access was denied",
            "does not establish whether the remote port is open or closed",
            "English, Russian or Tajik",
            "Do not weaken existing permissions",
            "the last error describes the last attempted address",
            "a later successful address remains successful",
        ):
            self.assertIn(phrase, guide)

    def test_direct_and_ipv6_guidance_matches_local_denial_and_existing_attempts(self):
        supported = "TCP connection access was denied locally" in inspect.getsource(check_port)
        ipv6_supported = "IPv6 TCP connection access was denied locally" in inspect.getsource(ipv6_check)
        addresses = ["2001:db8::1", "2001:db8::2"]
        for code in (errno.EACCES, errno.EPERM):
            denial = PermissionError(code, "synthetic local denial")
            with self.subTest(code=code), patch("netscope.cli.socket.create_connection", side_effect=denial) as connect:
                result = check_port("fixture.invalid", 443)
                self.assertIs(result["open"], False)
                self.assertEqual(result["error"], "TCP connection access was denied locally" if supported else str(denial))
                connect.assert_called_once()
            for later_success in (True, False):
                with (
                    self.subTest(code=code, later_success=later_success),
                    patch("netscope.cli.dns_lookup", return_value={"ok": True, "addresses": addresses}) as dns,
                    patch("netscope.cli.socket.create_connection", side_effect=[
                        denial, MagicMock() if later_success else denial
                    ]) as connect,
                ):
                    result = ipv6_check("fixture.invalid")
                    self.assertTrue(result["dns_available"])
                    self.assertEqual(result["ipv6_addresses"], addresses)
                    self.assertEqual(result["connectivity_available"], later_success)
                    if later_success:
                        self.assertEqual(result["tested_address"], addresses[1])
                        self.assertNotIn("error", result)
                    else:
                        self.assertEqual(result["error"], "IPv6 TCP connection access was denied locally" if ipv6_supported else str(denial))
                    dns.assert_called_once()
                    self.assertEqual(connect.call_count, 2)
