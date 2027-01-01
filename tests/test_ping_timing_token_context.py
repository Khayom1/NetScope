"""Synthetic complete RTT groups with malformed numeric-looking tokens."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from netscope.cli import parse_ping_output, ping_host


LOSS = "25% packet loss"
VALID = "rtt min/avg/max/mdev = 1/2/3/0.5 ms"
VALID_STATS = {"packet_loss_percent": 25.0, "min_ms": 1.0, "avg_ms": 2.0, "max_ms": 3.0}


class TimingTokenContextTests(unittest.TestCase):
    def test_malformed_numeric_token_does_not_allow_choosing_another_timing_group(self):
        templates = (
            "rtt min/avg/max/mdev = {}/2/3/0.5 ms",
            "round-trip min/avg/max/stddev = 1/2/3/{} ms",
            "Minimum = 1ms, Maximum = 3ms, Average = {}ms",
        )
        # Numeric-looking invalid tokens in otherwise complete native-shaped
        # groups must not silently disappear beside valid recorded timings.
        for token in ("-1", "+2", "1e2", "1e", "1,5", "1_2", "1-2"):
            for template in templates:
                malformed = template.format(token)
                for first, second in ((VALID, malformed), (malformed, VALID)):
                    with self.subTest(token=token, template=template, first=first):
                        self.assertEqual(parse_ping_output("\n".join((LOSS, first, second))),
                                         {"packet_loss_percent": 25.0})

    def test_unrecognized_prefix_and_suffix_are_not_competing_native_groups(self):
        for malformed_prose in (
            "warning: rtt min/avg/max/mdev = -1/2/3/0.5 ms",
            "rtt min/avg/max/mdev = -1/2/3/0.5 ms predicted",
            "diagnostic: Minimum = 1ms, Maximum = 3ms, Average = 1,5ms",
            "Minimum = 1ms, Maximum = 3ms, Average = 1,5ms example",
            "round-trip min/avg/max = -1/2/3 msExtra",
            '"rtt min/avg/max/mdev = -1/2/3/0.5 ms"',
        ):
            for first, second in ((VALID, malformed_prose), (malformed_prose, VALID)):
                with self.subTest(prose=malformed_prose, first=first):
                    self.assertEqual(parse_ping_output("\n".join((LOSS, first, second))),
                                     VALID_STATS)

    def test_valid_same_measurements_and_supported_suffix_are_unchanged(self):
        for other in (
            "rtt min/avg/max/mdev = 1/2/3/0.5 ms, pipe 2, ipg/ewma 3.000/2.000 ms",
            "round-trip min/avg/max/stddev = 1/2/3/.5 ms",
            "Minimum = 1ms, Maximum = 3ms, Average = 2ms",
        ):
            with self.subTest(other=other):
                self.assertEqual(parse_ping_output("\n".join((LOSS, VALID, other))), VALID_STATS)

    def test_mocked_ping_keeps_raw_text_and_exit_code_when_timing_conflicts(self):
        native = "\n".join((LOSS, VALID, "round-trip min/avg/max/stddev = 1/2/3/+0.5 ms"))
        for code in (0, 1):
            with (
                self.subTest(code=code),
                patch("netscope.cli.platform.system", return_value="Linux"),
                patch("netscope.cli.subprocess.run",
                      return_value=SimpleNamespace(stdout=native, stderr="", returncode=code)) as run,
            ):
                report = ping_host("fixture.invalid")
                run.assert_called_once()
                self.assertEqual(report["statistics"], {"packet_loss_percent": 25.0})
                self.assertEqual(report["output"], native)
                self.assertEqual(report["returncode"], code)
                self.assertEqual(report["ok"], code == 0)
