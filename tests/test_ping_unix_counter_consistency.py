"""Check recorded native Unix counters without deriving a new measurement.

Synthetic fixtures; native iputils 20240117 finish() formula:
https://github.com/iputils/iputils/blob/20240117/ping/ping_common.c
"""
import io
import json
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import patch

from netscope.cli import main, parse_ping_output


class UnixCounterConsistencyTests(unittest.TestCase):
    def test_contradictory_full_summaries_do_not_verify_loss(self):
        for summary in (
            "4 packets transmitted, 3 received, 75% packet loss",
            "3 packets transmitted, 3 received, 25% packet loss",
            "4 packets transmitted, 0 received, 75% packet loss",
            "4 packets transmitted, 1 received, 100% packet loss",
            "3 packets transmitted, 4 packets received, 0% packet loss",
            "4 packets transmitted, 3 received, 24% packet loss",
            "4 packets transmitted, 2 received, +1 corrupted, +1 errors, 25% packet loss",
        ):
            with (
                self.subTest(summary=summary),
                patch("sys.argv", ["netscope", "ping", "fixture.test", "--json"]),
                patch("netscope.cli.platform.system", return_value="Linux"),
                patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                    stdout=summary, stderr="", returncode=1)) as call,
                redirect_stdout(io.StringIO()) as out,
            ):
                main()
                call.assert_called_once()
                self.assertEqual(json.loads(out.getvalue()), {
                    "host": "fixture.test", "ok": False, "returncode": 1,
                    "output": summary, "statistics": {},
                })

    def test_rounding_fragments_and_independent_timings_are_preserved(self):
        for summary, expected in (
            ("3 packets transmitted, 2 packets received, 33% packet loss", 33.0),
            ("3 packets transmitted, 1 received, 66% packet loss", 66.0),
            ("3 packets transmitted, 1 received, 67% packet loss", 67.0),
            ("3 packets transmitted, 2 received, 33.3333% packet loss", 33.3333),
            ("4 packets transmitted, 2 received, +1 duplicates, +1 corrupted, 50% packet loss", 50.0),
            ("4 packets transmitted, 4 received, +1 duplicates, 0% packet loss", 0.0),
            ("4 packets transmitted, 0 received, 100% packet loss", 100.0),
            ("2 received, 25% packet loss", 25.0),
            ("25% packet loss", 25.0),
        ):
            self.assertEqual(parse_ping_output(summary), {"packet_loss_percent": expected})
        self.assertEqual(
            parse_ping_output("4 packets transmitted, 3 received, 75% packet loss\n"
                              "rtt min/avg/max/mdev = 1/2/3/0 ms"),
            {"min_ms": 1.0, "avg_ms": 2.0, "max_ms": 3.0},
        )
