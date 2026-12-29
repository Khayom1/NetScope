"""Reject physically impossible statistics from synthetic native summaries."""
import unittest

from netscope.cli import parse_ping_output


class PingMeasurementBoundsTests(unittest.TestCase):
    def test_invalid_loss_stays_absent(self):
        for loss in ("101", "999", "-5", "-0.5", "100.01"):
            with self.subTest(loss=loss):
                self.assertEqual(parse_ping_output(f"{loss}% packet loss"), {})
        self.assertEqual(parse_ping_output("100% packet loss"), {"packet_loss_percent": 100.0})
        self.assertEqual(parse_ping_output("0% packet loss"), {"packet_loss_percent": 0.0})

    def test_reversed_rtt_does_not_hide_valid_loss(self):
        for summary in (
            "rtt min/avg/max/mdev = 12/9/15/1 ms",
            "round-trip min/avg/max = 2/30/20 ms",
            "Minimum = 12ms, Maximum = 15ms, Average = 9ms",
        ):
            with self.subTest(summary=summary):
                self.assertEqual(parse_ping_output("25% packet loss\n" + summary),
                                 {"packet_loss_percent": 25.0})

    def test_zero_and_equal_timings_are_valid(self):
        for summary in (
            "rtt min/avg/max/mdev = 0/0/0/0 ms",
            "Minimum = 0ms, Maximum = 0ms, Average = 0ms",
        ):
            self.assertEqual(parse_ping_output(summary),
                             {"min_ms": 0.0, "avg_ms": 0.0, "max_ms": 0.0})

    def test_partial_numbers_and_non_native_units_are_not_measurements(self):
        for summary in (
            "round-trip min/avg/max = 1/2/3e9 ms",
            "rtt min/avg/max/mdev = 1/2/3-4/0.5 ms",
            "round-trip min/avg/max = 1/2/3 seconds",
            "round-trip min/avg/max = 1/2/3 msExtra",
            "Minimum = 1ms, Maximum = 3ms, Average = 2msExtra",
            "Minimum = 1msExtra, Maximum = 3ms, Average = 2ms",
        ):
            with self.subTest(summary=summary):
                self.assertEqual(parse_ping_output("25% packet loss\n" + summary),
                                 {"packet_loss_percent": 25.0})
        self.assertEqual(parse_ping_output("25% packet lossExtra"), {})
