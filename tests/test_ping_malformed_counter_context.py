"""Retain explicit native counter context even if its loss token is malformed.

All native outputs are synthetic; no ping, traceroute or network I/O runs.
"""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from netscope.cli import parse_ping_output, ping_host


class MalformedCounterContextTests(unittest.TestCase):
    RTT = "rtt min/avg/max/mdev = 1/2/3/0.1 ms"
    MEASURED = {"min_ms": 1.0, "avg_ms": 2.0, "max_ms": 3.0}

    def test_explicit_zero_counters_withhold_false_rtt(self):
        cases = (
            ("Linux", "4 packets transmitted, 0 received, 10..0% packet loss"),
            ("Linux", "4 packets transmitted, 0 received, +1 errors, 1e2% packet loss, time 10ms"),
            ("Darwin", "4 packets transmitted, 0 packets received, 100,% packet loss"),
            ("Linux", "000 packets received, 100.% packet loss"),
            ("Linux", "0 received, -100% packet loss"),
            ("Windows", "Packets: Sent = 4, Received = 0, Lost = 4 (1e2% loss),"),
            ("Windows", "Packets: Sent = 4, Received = 0, Lost = 4 (100..0% loss)"),
            ("Linux", "0 packets transmitted, 0 received, 0.% packet loss"),
            ("Windows", "Packets: Sent = 0, Received = 0, Lost = 0 (0.% loss),"),
        )
        for platform, summary in cases:
            output = summary + "\n" + self.RTT
            with (
                self.subTest(platform=platform, summary=summary),
                patch("netscope.cli.platform.system", return_value=platform),
                patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                    stdout=output, stderr="", returncode=1)) as native,
            ):
                self.assertEqual(ping_host("fixture.invalid"), {
                    "host": "fixture.invalid", "ok": False, "returncode": 1,
                    "statistics": {}, "output": output,
                })
                native.assert_called_once()

    def test_malformed_zero_counter_group_conflicts_in_both_orders(self):
        zero = "4 packets transmitted, 0 received, 100..0% packet loss"
        positive = "4 packets transmitted, 4 received, 0% packet loss"
        for left, right in ((zero, positive), (positive, zero)):
            self.assertEqual(parse_ping_output(left + "\n" + right + "\n" + self.RTT), {})

    def test_malformed_positive_summary_leaves_independent_rtt(self):
        for summary in (
            "4 packets transmitted, 3 received, 25..0% packet loss",
            "3 packets received, 25,% packet loss",
            "Packets: Sent = 4, Received = 3, Lost = 1 (2.5e1% loss)",
        ):
            with self.subTest(summary=summary):
                self.assertEqual(parse_ping_output(summary + "\n" + self.RTT), self.MEASURED)

    def test_non_native_prose_does_not_set_zero_context(self):
        valid_summary = "4 packets transmitted, 4 received, 0% packet loss"
        expected = {"packet_loss_percent": 0.0, **self.MEASURED}
        for ignored in (
            "warning: 4 packets transmitted, 0 received, 100..0% packet loss",
            "4 packets transmitted, 0 received, 100..0% packet loss expected",
            "Packets: Sent = 4, Received = 0, Lost = 4 (100..0% loss",
            "prefix100% packet loss",
            "1e2% packet loss",
        ):
            with self.subTest(ignored=ignored):
                self.assertEqual(parse_ping_output(ignored + "\n" + valid_summary + "\n" + self.RTT), expected)


if __name__ == "__main__":
    unittest.main()
