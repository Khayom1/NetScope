"""Parse synthetic OpenBSD-compatible summary text without running ping.

Format checked against OpenBSD ping.c revision 1.251 (2025-12-06),
summary(): https://github.com/openbsd/src/blob/master/sbin/ping/ping.c
This validates text compatibility, not live operation on BSD.
"""
import io
import json
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import patch

from netscope.cli import main, parse_ping_output


class BsdSummaryTests(unittest.TestCase):
    def test_hyphenated_spread_is_recognized_in_recorded_text(self):
        output = ("4 packets transmitted, 3 packets received, 1 duplicates, 25.0% packet loss\n"
                  "round-trip min/avg/max/std-dev = 1.000/2.000/3.000/0.816 ms")
        wanted = {"packet_loss_percent": 25.0, "min_ms": 1.0, "avg_ms": 2.0, "max_ms": 3.0}
        self.assertEqual(parse_ping_output(output), wanted)
        # A compatible wrapper can return this format on any existing
        # supported platform. No new command selection or probe is added.
        with (
            patch("sys.argv", ["netscope", "ping", "fixture.test", "--json"]),
            patch("netscope.cli.platform.system", return_value="Linux"),
            patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                stdout=output, stderr="", returncode=1)) as run,
            redirect_stdout(io.StringIO()) as out,
        ):
            main()
            run.assert_called_once()
        self.assertEqual(json.loads(out.getvalue()), {
            "host": "fixture.test", "ok": False, "returncode": 1,
            "statistics": wanted, "output": output,
        })

    def test_native_zero_counter_trailing_comma_withholds_measurements(self):
        timing = "round-trip min/avg/max/std-dev = 1.000/2.000/3.000/0.816 ms"
        for counter in ("0 packets transmitted, 0 packets received, ",
                        "0 packets transmitted, 0 packets received,\r"):
            with self.subTest(counter=counter):
                self.assertEqual(parse_ping_output(counter + "\n" + timing), {})
        # An unrelated message is not a native counter or a measurement.
        self.assertEqual(parse_ping_output("warning: 0 packets transmitted, 0 packets received,\n" + timing),
                         {"min_ms": 1.0, "avg_ms": 2.0, "max_ms": 3.0})

    def test_invalid_or_contradictory_timing_remains_unavailable(self):
        bad = ("1/2/3", "1/2/3/.", "1/2/3/-1", "3/2/1/0", "1/2/3/0 ms estimated",
               "1/2/3/" + "9" * 400)
        loss = "4 packets transmitted, 3 packets received, 25.0% packet loss\n"
        for value in bad:
            with self.subTest(value=value):
                self.assertEqual(parse_ping_output(loss + "round-trip min/avg/max/std-dev = " + value + " ms"),
                                 {"packet_loss_percent": 25.0})
        timing = "round-trip min/avg/max/std-dev = 1/2/3/0.5 ms"
        self.assertEqual(parse_ping_output(loss + timing + "\nrtt min/avg/max/mdev = 1/2/4/0.5 ms"),
                         {"packet_loss_percent": 25.0})
        self.assertEqual(parse_ping_output("4 packets transmitted, 0 packets received, 100.0% packet loss\n" + timing),
                         {"packet_loss_percent": 100.0})
        self.assertEqual(parse_ping_output("warning: " + timing), {})
