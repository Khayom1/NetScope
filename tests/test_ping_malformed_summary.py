"""Malformed synthetic native ping summaries must not crash the existing JSON CLI."""
import io
import json
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import patch

from netscope.cli import main


class MalformedPingSummaryTests(unittest.TestCase):
    def test_malformed_numbers_are_not_reported_as_measurements(self):
        cases = (
            ("Linux", "3 packets transmitted, 2 received, 3..3% packet loss\n"
             "rtt min/avg/max/mdev = 1.0/2.0/3.0/0.5 ms",
             {"min_ms": 1.0, "avg_ms": 2.0, "max_ms": 3.0}),
            ("Darwin", "3 packets transmitted, 2 packets received, 33.3% packet loss\n"
             "round-trip min/avg/max/stddev = ./2.0/3.0/0.5 ms",
             {"packet_loss_percent": 33.3}),
            ("Linux", "9" * 400 + "% packet loss", {}),
            ("Linux", "25% packet loss\nrtt min/avg/max/mdev = 1./2/3/0.5 ms",
             {"packet_loss_percent": 25.0}),
            ("Darwin", "25% packet loss\nround-trip min/avg/max/stddev = 1/2/3/0. ms",
             {"packet_loss_percent": 25.0}),
            ("Windows", "25% packet loss\nMinimum = 1ms, Maximum = 3ms, Average = 2.ms",
             {"packet_loss_percent": 25.0}),
            ("Linux", "25% packet loss\nrtt min/avg/max/mdev = ١/٢/٣/٠ ms",
             {"packet_loss_percent": 25.0}),
            ("Linux", "rtt min/avg/max/mdev = 1/2/3/0 ms\n"
             "rtt min/avg/max/mdev = 1./2/3/0 ms", {}),
            ("Darwin", "round-trip min/avg/max = .5/1/2.5 ms",
             {"min_ms": 0.5, "avg_ms": 1.0, "max_ms": 2.5}),
            ("Windows", "Packets: Sent = 3, Received = 2, Lost = 1 (33% loss),\n"
             "Minimum = 1ms, Maximum = 3..0ms, Average = 2ms",
             {"packet_loss_percent": 33.0}),
        )
        for system, native, expected in cases:
            with self.subTest(system=system):
                output = io.StringIO()
                with (
                    patch("sys.argv", ["netscope", "ping", "example.test", "--json"]),
                    patch("netscope.cli.platform.system", return_value=system),
                    patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                        stdout=native, stderr="", returncode=0)) as run,
                    redirect_stdout(output),
                ):
                    main()
                run.assert_called_once()
                self.assertEqual(json.loads(output.getvalue()), {
                    "host": "example.test", "ok": True, "returncode": 0,
                    "statistics": expected, "output": native,
                })
