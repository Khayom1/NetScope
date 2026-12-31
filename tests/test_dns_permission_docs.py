"""Version-aware local DNS access-denial guidance, with no live networking."""
import errno
import inspect
import unittest
from pathlib import Path
from unittest.mock import patch

from netscope.cli import _dns_lookup_with_reason, dns_lookup, ipv6_check


class DnsPermissionGuideTests(unittest.TestCase):
    def test_guide_distinguishes_local_denial_from_authoritative_dns(self):
        guide = " ".join((Path(__file__).resolve().parents[1] /
                          "docs/report-workflow.md").read_text("utf-8").split())
        for text in (
            "DNS lookup access was denied locally",
            "IPv6 DNS lookup access was denied locally",
            "DNS: local lookup access was denied",
            "does not establish that DNS records are absent or that the network is down",
            "without adding a reason field to the raw JSON",
            "do not weaken existing permissions",
            "The lookup has `dns_available: false` and no TCP attempt is made",
        ):
            self.assertIn(text, guide)

    def test_version_aware_standalone_dns_and_ipv6_permission_evidence(self):
        supported = "dns_permission" in inspect.getsource(_dns_lookup_with_reason)
        for code in (errno.EACCES, errno.EPERM):
            failure = PermissionError(code, "synthetic local denial")
            with (
                self.subTest(code=code),
                patch("netscope.cli.socket.getaddrinfo", side_effect=failure) as resolve,
                patch("netscope.cli.socket.create_connection") as connect,
            ):
                direct = dns_lookup("fixture.invalid")
                ipv6 = ipv6_check("fixture.invalid")
            self.assertIs(direct["ok"], False)
            self.assertNotIn("reason", direct)
            self.assertEqual(direct["error"], "DNS lookup access was denied locally" if supported else str(failure))
            self.assertIs(ipv6["dns_available"], False)
            self.assertIs(ipv6["connectivity_available"], False)
            self.assertEqual(ipv6["dns_error"], "IPv6 DNS lookup access was denied locally" if supported else str(failure))
            self.assertEqual(resolve.call_count, 2)
            connect.assert_not_called()
