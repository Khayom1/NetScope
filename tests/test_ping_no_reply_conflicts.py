"""Recorded zero replies cannot verify a contradictory timing group."""
import io
import json
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import patch

from netscope.cli import main, parse_ping_output


class NoReplyConflictTests(unittest.TestCase):
    def test_cli_never_reports_timings_when_zero_replies_are_recorded(self):
        timing = "rtt min/avg/max/mdev = 1/2/3/0.1 ms"
        cases = (
            ("4 packets transmitted, 0 received, 100% packet loss", {"packet_loss_percent": 100.0}),
            ("4 packets transmitted, 0 received, 75% packet loss", {}),
            ("Packets: Sent = 4, Received = 0, Lost = 4 (75% loss)", {}),
            ("100% packet loss\n25% packet loss", {}),
            ("25% packet loss\n100% packet loss", {}),
            ("4 packets transmitted, 0 received, 100% packet loss\n25% packet loss", {}),
            ("25% packet loss\nPackets: Sent = 4, Received = 0, Lost = 4 (100% loss)", {}),
            ("25% packet loss\nwarning: 100% packet loss",
             {"packet_loss_percent": 25.0, "min_ms": 1.0, "avg_ms": 2.0, "max_ms": 3.0}),
        )
        for summary, expected in cases:
            native = summary + "\n" + timing
            with (
                self.subTest(summary=summary),
                patch("sys.argv", ["netscope", "ping", "fixture.invalid", "--json"]),
                patch("netscope.cli.platform.system", return_value="Linux"),
                patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                    stdout=native, stderr="", returncode=1)) as run,
                redirect_stdout(io.StringIO()) as out,
            ):
                main()
                run.assert_called_once()
                self.assertEqual(json.loads(out.getvalue()), {
                    "host": "fixture.invalid", "ok": False, "returncode": 1,
                    "statistics": expected, "output": native,
                })

    def test_positive_reply_context_still_allows_independent_timing(self):
        expected = {"min_ms": 1.0, "avg_ms": 2.0, "max_ms": 3.0}
        for summary in ("25% packet loss\n50% packet loss",
                        "4 packets transmitted, 3 received, 75% packet loss"):
            self.assertEqual(parse_ping_output(
                summary + "\nrtt min/avg/max/mdev = 1/2/3/0 ms"), expected)
