"""Do not silently choose between conflicting native summary measurements."""
import io
import json
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import patch

from netscope.cli import main


class ConflictingPingSummariesTests(unittest.TestCase):
    def test_cli_preserves_raw_output_without_choosing_a_conflicting_summary(self):
        timing = "rtt min/avg/max/mdev = 1/2/3/0 ms"
        cases = (
            ("0% packet loss\n100% packet loss", {}),
            ("100% packet loss\n0% packet loss", {}),
            ("25% packet loss\n50% packet loss\n" + timing,
             {"min_ms": 1.0, "avg_ms": 2.0, "max_ms": 3.0}),
            ("25% packet loss\n25% packet loss\n" + timing,
             {"packet_loss_percent": 25.0, "min_ms": 1.0, "avg_ms": 2.0, "max_ms": 3.0}),
            ("25% packet loss\n" + timing + "\nround-trip min/avg/max = 4/5/6 ms",
             {"packet_loss_percent": 25.0}),
            ("25% packet loss\n" + timing + "\nMinimum = 1ms, Maximum = 3ms, Average = 2ms",
             {"packet_loss_percent": 25.0, "min_ms": 1.0, "avg_ms": 2.0, "max_ms": 3.0}),
            ("25% packet loss\n" + timing + "\nMinimum = 4ms, Maximum = 6ms, Average = 5ms",
             {"packet_loss_percent": 25.0}),
        )
        for native, expected in cases:
            with (
                self.subTest(native=native),
                patch("sys.argv", ["netscope", "ping", "fixture.test", "--json"]),
                patch("netscope.cli.platform.system", return_value="Linux"),
                patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                    stdout=native, stderr="", returncode=1)) as run,
                redirect_stdout(io.StringIO()) as out,
            ):
                main()
                run.assert_called_once()
                self.assertEqual(json.loads(out.getvalue()), {
                    "host": "fixture.test", "ok": False, "returncode": 1,
                    "statistics": expected, "output": native,
                })

    def test_cli_does_not_treat_quoted_timing_diagnostics_as_measurements(self):
        cases = (
            ('warning: "rtt min/avg/max/mdev = 1/2/3/0 ms"', {}),
            ('rtt min/avg/max/mdev = 1/2/3/0 ms estimated', {}),
            ('Minimum = 1ms, Maximum = 3ms, Average = 2ms predicted', {}),
            ('rtt min/avg/max/mdev = 1/2/3/0 ms, pipe 2, ipg/ewma 3.000/2.000 ms',
             {"min_ms": 1.0, "avg_ms": 2.0, "max_ms": 3.0}),
            ('error: Minimum = 1ms, Maximum = 3ms, Average = 2ms', {}),
            ('diagnostic: round-trip min/avg/max = 1/2/3 ms\n25% packet loss',
             {"packet_loss_percent": 25.0}),
            ('warning: rtt min/avg/max/mdev = 9/9/9/0 ms\n  rtt min/avg/max/mdev = 1/2/3/0 ms',
             {"min_ms": 1.0, "avg_ms": 2.0, "max_ms": 3.0}),
            ('error: Minimum = 9ms, Maximum = 9ms, Average = 9ms\n\tMinimum = 1ms, Maximum = 3ms, Average = 2ms',
             {"min_ms": 1.0, "avg_ms": 2.0, "max_ms": 3.0}),
        )
        for native, expected in cases:
            with (
                self.subTest(native=native),
                patch("sys.argv", ["netscope", "ping", "fixture.test", "--json"]),
                patch("netscope.cli.platform.system", return_value="Linux"),
                patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                    stdout=native, stderr="", returncode=1)) as run,
                redirect_stdout(io.StringIO()) as out,
            ):
                main()
                run.assert_called_once()
                report = json.loads(out.getvalue())
                self.assertEqual(report["statistics"], expected)
                self.assertEqual(report["output"], native)
                self.assertEqual(report["returncode"], 1)
                self.assertFalse(report["ok"])

    def test_cli_uses_native_loss_lines_not_quoted_diagnostic_examples(self):
        cases = (
            ('warning: "100% packet loss"', {}),
            ('100% packet loss expected for disconnected simulation', {}),
            ('25% packet loss, example only', {}),
            ('Packets: Sent = 4, Received = 0, Lost = 4 (100% loss', {}),
            ('(100% loss) is a quoted fixture', {}),
            ('25% packet loss expected\n0% packet loss, time 100ms',
             {"packet_loss_percent": 0.0}),
            ('25% packet loss, time 100ms\r\n', {"packet_loss_percent": 25.0}),
            ('(25% loss),', {"packet_loss_percent": 25.0}),
            ('error: Packets: Sent = 4, Received = 0, Lost = 4 (100% loss)', {}),
            ('error: 3 packets transmitted, 0 received, 100% packet loss\n'
             '3 packets transmitted, 2 received, +1 errors, 33.3% packet loss, time 20ms',
             {"packet_loss_percent": 33.3}),
            ('4 packets transmitted, 4 packets received, +1 duplicates, 0.0% packet loss',
             {"packet_loss_percent": 0.0}),
            ('    Packets: Sent = 4, Received = 3, Lost = 1 (25% loss),',
             {"packet_loss_percent": 25.0}),
        )
        for native, expected in cases:
            with (
                self.subTest(native=native),
                patch("sys.argv", ["netscope", "ping", "fixture.test", "--json"]),
                patch("netscope.cli.platform.system", return_value="Linux"),
                patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                    stdout=native, stderr="", returncode=1)) as run,
                redirect_stdout(io.StringIO()) as out,
            ):
                main()
                run.assert_called_once()
                report = json.loads(out.getvalue())
                self.assertEqual(report["statistics"], expected)
                self.assertEqual(report["output"], native.strip())
                self.assertEqual(report["returncode"], 1)
                self.assertFalse(report["ok"])
