"""Exercise ping's JSON CLI with synthetic Linux ping summaries."""

import io
import json
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import patch

from netscope.cli import main


class PingSummaryCompatibilityTests(unittest.TestCase):
    def test_ping_json_keeps_timing_and_loss_for_linux_summary_variants(self):
        cases = (
            (
                "compact BusyBox-style",
                "3 packets transmitted, 2 packets received, 33% packet loss\n"
                "round-trip min/avg/max = 12.125/22.250/32.375 ms",
                0,
                {"packet_loss_percent": 33.0, "min_ms": 12.125,
                 "avg_ms": 22.25, "max_ms": 32.375},
            ),
            (
                "iputils-style with deviation",
                "3 packets transmitted, 3 received, 0% packet loss, time 2001ms\n"
                "rtt min/avg/max/mdev = 12.125/22.250/32.375/10.000 ms",
                0,
                {"packet_loss_percent": 0.0, "min_ms": 12.125,
                 "avg_ms": 22.25, "max_ms": 32.375},
            ),
            (
                "iputils corrupted counter retained with native packet loss",
                "4 packets transmitted, 2 received, +1 corrupted, 50% packet loss, time 2001ms",
                1,
                {"packet_loss_percent": 50.0},
            ),
            (
                "iputils duplicate, corrupted and error counters with timing",
                "5 packets transmitted, 3 received, +1 duplicates, +1 corrupted, +1 errors, 40% packet loss, time 4000ms\n"
                "rtt min/avg/max/mdev = 12.125/22.250/32.375/10.000 ms",
                1,
                {"packet_loss_percent": 40.0, "min_ms": 12.125,
                 "avg_ms": 22.25, "max_ms": 32.375},
            ),
            (
                "corrupted counter with unsupported prose is not a native summary",
                "4 packets transmitted, 2 received, +1 corrupted packets, 50% packet loss, time 2001ms",
                1,
                {},
            ),
            (
                "native corrupted summary followed by prediction is not evidence",
                "4 packets transmitted, 2 received, +1 corrupted, 50% packet loss expected",
                1,
                {},
            ),
            (
                "no replies and no RTT line",
                "3 packets transmitted, 0 packets received, 100% packet loss",
                1,
                {"packet_loss_percent": 100.0},
            ),
        )
        for name, summary, returncode, statistics in cases:
            with self.subTest(name=name):
                completed = SimpleNamespace(
                    stdout=summary + "\n",
                    stderr="",
                    returncode=returncode,
                )
                out = io.StringIO()
                with (
                    patch("sys.argv", [
                        "netscope", "ping", "example.test", "-c", "3", "--json",
                    ]),
                    patch("netscope.cli.platform.system", return_value="Linux"),
                    patch("netscope.cli.subprocess.run", return_value=completed) as run,
                    redirect_stdout(out),
                ):
                    main()
                run.assert_called_once()
                self.assertEqual(json.loads(out.getvalue()), {
                    "host": "example.test",
                    "ok": returncode == 0,
                    "returncode": returncode,
                    "statistics": statistics,
                    "output": summary,
                })


if __name__ == "__main__":
    unittest.main()
