"""iputils 20240117 finish() omits loss percentage for zero transmitted packets.

Official source: https://github.com/iputils/iputils/blob/20240117/ping/ping_common.c
All output below is synthetic; no network commands actually run.
"""
import io
import json
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import patch

from netscope.cli import main, parse_ping_output


class NoPercentageZeroTests(unittest.TestCase):
    def test_native_zero_counter_line_with_no_percentage_negates_measurement(self):
        rtt = "rtt min/avg/max/mdev = 1/2/3/0 ms"
        positive = "3 packets transmitted, 3 received, 0% packet loss"
        for native in (
            "0 packets transmitted, 0 received",
            "0 packets transmitted, 0 received, +1 errors",
            "00 packets transmitted, 0 received, +1 corrupted, +1 errors\r\n" + rtt,
            "0 packets transmitted, 0 received\n" + positive + "\n" + rtt,
            positive + "\n0 packets transmitted, 0 received\n" + rtt,
            "25% packet loss\n50% packet loss\n0 packets transmitted, 0 received\n" + rtt,
        ):
            with (
                self.subTest(native=native),
                patch("sys.argv", ["netscope", "ping", "fixture.test", "--json"]),
                patch("netscope.cli.platform.system", return_value="Linux"),
                patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                    stdout=native, stderr="", returncode=1)) as command,
                redirect_stdout(io.StringIO()) as out,
            ):
                main()
                command.assert_called_once()
                self.assertEqual(json.loads(out.getvalue()), {
                    "host": "fixture.test", "ok": False, "returncode": 1,
                    "output": native, "statistics": {},
                })

    def test_quoted_or_unrelated_lines_do_not_negate_recognized_measurements(self):
        valid = "3 packets transmitted, 3 received, 0% packet loss\n"
        valid += "rtt min/avg/max/mdev = 1/2/3/0 ms"
        expected = {"packet_loss_percent": 0.0, "min_ms": 1.0, "avg_ms": 2.0, "max_ms": 3.0}
        for fragment in (
            'warning: "0 packets transmitted, 0 received"',
            "0 packets transmitted, 0 received expected",
            "0 packets transmitted, 0 received, +1 unknown",
            "0 received",
            "1 packets transmitted, 0 received",
        ):
            with self.subTest(fragment=fragment):
                self.assertEqual(parse_ping_output(fragment + "\n" + valid), expected)
