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

    def test_total_loss_does_not_publish_contradictory_reply_timings(self):
        for summary in (
            "100% packet loss\nrtt min/avg/max/mdev = 1/2/3/0.5 ms",
            "100% packet loss\nround-trip min/avg/max = 1/2/3 ms",
            "(100% loss)\nMinimum = 0ms, Maximum = 0ms, Average = 0ms",
        ):
            with self.subTest(summary=summary):
                self.assertEqual(parse_ping_output(summary), {"packet_loss_percent": 100.0})

    def test_partial_loss_retains_valid_recorded_reply_timings(self):
        self.assertEqual(
            parse_ping_output("75% packet loss\nrtt min/avg/max/mdev = 2/2/2/0 ms"),
            {"packet_loss_percent": 75.0, "min_ms": 2.0, "avg_ms": 2.0, "max_ms": 2.0},
        )

    def test_loss_token_does_not_extract_suffix_of_malformed_or_localized_numbers(self):
        for loss in ("1e2", "1E2", "12,5", "prefix25", "1_25", "1.2.5"):
            with self.subTest(loss=loss):
                self.assertEqual(
                    parse_ping_output(f"{loss}% packet loss\nrtt min/avg/max/mdev = 1/2/3/0 ms"),
                    {"min_ms": 1.0, "avg_ms": 2.0, "max_ms": 3.0},
                )
        for summary, expected in (
            ("4 received, 25.5% packet loss", 25.5),
            ("(25% loss)", 25.0),
            ("0.001% packet loss", 0.001),
        ):
            self.assertEqual(parse_ping_output(summary), {"packet_loss_percent": expected})

    def test_rtt_header_and_summary_field_counts_must_match(self):
        for summary in (
            "round-trip min/avg/max = 1/2/3/0 ms",
            "rtt min/avg/max/mdev = 1/2/3 ms",
            "round-trip min/avg/max/stddev = 1/2/3 ms",
            "rtt min/avg/max/mdev = 1/2/3/. ms",
            "rtt min/avg/max/mdev = 1/2/3/1.2.3 ms",
            "rtt min/avg/max/mdev = 1/2/3/" + "9" * 400 + " ms",
        ):
            with self.subTest(summary=summary[:80]):
                self.assertEqual(
                    parse_ping_output("25% packet loss\n" + summary),
                    {"packet_loss_percent": 25.0},
                )
        for summary in (
            "round-trip min/avg/max = 1/2/3 ms",
            "rtt min/avg/max/mdev = 1/2/3/0.5 ms",
            "round-trip min/avg/max/stddev = 1/2/3/0.5 ms",
        ):
            with self.subTest(summary=summary):
                self.assertEqual(
                    parse_ping_output(summary),
                    {"min_ms": 1.0, "avg_ms": 2.0, "max_ms": 3.0},
                )

    def test_windows_timing_requires_one_complete_comma_separated_group(self):
        for summary in (
            "Minimum = 1ms\nMaximum = 3ms\nAverage = 2ms",
            "Minimum = 1ms, unrelated text, Maximum = 3ms, Average = 2ms",
            "Minimum = 1ms, Maximum = 3ms\nother summary: Average = 2ms",
            "NotMinimum = 1ms, Maximum = 3ms, Average = 2ms",
            "Minimum = 1ms Maximum = 3ms Average = 2ms",
        ):
            with self.subTest(summary=summary):
                self.assertEqual(
                    parse_ping_output("(25% loss)\n" + summary),
                    {"packet_loss_percent": 25.0},
                )
        for summary in (
            "Minimum = 1ms, Maximum = 3ms, Average = 2ms",
            "    Minimum = 1 ms,\t Maximum = 3 ms, Average = 2 ms\r\n",
        ):
            with self.subTest(summary=summary):
                self.assertEqual(
                    parse_ping_output(summary),
                    {"min_ms": 1.0, "max_ms": 3.0, "avg_ms": 2.0},
                )

    def test_unix_summary_never_combines_separate_lines(self):
        for summary in (
            "rtt\nmin/avg/max/mdev = 1/2/3/0 ms",
            "rtt min/avg/max/mdev\n= 1/2/3/0 ms",
            "rtt min/avg/max/mdev =\n1/2/3/0 ms",
            "round-trip min/avg/max = 1/2/3\nms",
            "notrtt min/avg/max/mdev = 1/2/3/0 ms",
        ):
            with self.subTest(summary=summary):
                self.assertEqual(parse_ping_output("25% packet loss\n" + summary),
                                 {"packet_loss_percent": 25.0})
        for summary in (
            "rtt\tmin/avg/max/mdev\t=\t1/2/3/0\tms\r\n",
            "    round-trip min/avg/max = 1/2/3 ms\n",
        ):
            self.assertEqual(parse_ping_output(summary),
                             {"min_ms": 1.0, "avg_ms": 2.0, "max_ms": 3.0})

    def test_timing_summary_requires_complete_native_ending(self):
        # Synthetic values; suffix order follows the upstream iputils finish()
        # format (20240117, ping/ping_common.c), no live ping.
        base = "rtt min/avg/max/mdev = 1/2/3/0.5 ms"
        for suffix in ("", ", pipe 2", ", ipg/ewma 4.500/1.250 ms",
                       ", pipe 2, ipg/ewma 4.500/1.250 ms", " \r\n"):
            self.assertEqual(parse_ping_output(base + suffix),
                             {"min_ms": 1.0, "avg_ms": 2.0, "max_ms": 3.0})
        for suffix in (" estimated", " (example)", ", pipe", ", pipe 2 expected",
                       ", ipg/ewma 4.500/ ms", ", pipe 2, ipg/ewma 4.500/1.250 ms expected"):
            self.assertEqual(parse_ping_output("25% packet loss\n" + base + suffix),
                             {"packet_loss_percent": 25.0})
        windows = "Minimum = 1ms, Maximum = 3ms, Average = 2ms"
        self.assertEqual(parse_ping_output(windows + " \r\n"),
                         {"min_ms": 1.0, "max_ms": 3.0, "avg_ms": 2.0})
        self.assertEqual(parse_ping_output(windows + " predicted"), {})

    def test_loss_phrase_requires_one_line(self):
        for summary in ("25%\npacket loss", "25% packet\nloss", "25%\nloss"):
            self.assertEqual(parse_ping_output(summary), {})
        self.assertEqual(parse_ping_output("25%\tpacket\tloss"),
                         {"packet_loss_percent": 25.0})

    def test_windows_loss_rejects_contradictory_recorded_counters(self):
        for summary in (
            "Packets: Sent = 4, Received = 4, Lost = 1 (25% loss),",
            "Packets: Sent = 4, Received = 0, Lost = 3 (75% loss),",
            "Packets: Sent = 0, Received = 0, Lost = 0 (0% loss),",
            "Packets: Sent = 4, Received = 4, Lost = 0 (25% loss),",
            "Packets: Sent = 4, Received = 0, Lost = 4 (75% loss),",
            "Packets: Sent = 4, Received = 1, Lost = 3 (100% loss),",
            "Packets: Sent = 4, Received = 1, Lost = 3 (25% loss),",
            "Packets: Sent = 4, Received = 3, Lost = 1 (0% loss),",
            "Packets: Sent = 4, Received = 3, Lost = 1 (24% loss),",
        ):
            with self.subTest(summary=summary):
                self.assertEqual(parse_ping_output(summary), {})
        for summary, expected in (
            ("Packets: Sent = 3, Received = 2, Lost = 1 (33% loss),", 33.0),
            ("Packets: Sent = 3, Received = 1, Lost = 2 (66% loss),", 66.0),
            ("Packets: Sent = 3, Received = 1, Lost = 2 (67% loss),", 67.0),
            ("Packets: Sent = 4, Received = 4, Lost = 0 (0% loss),", 0.0),
            ("Packets: Sent = 4, Received = 0, Lost = 4 (100% loss),", 100.0),
        ):
            self.assertEqual(parse_ping_output(summary), {"packet_loss_percent": expected})
