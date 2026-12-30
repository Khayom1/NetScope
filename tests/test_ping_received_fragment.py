"""Native received-only summaries constrain replies but not a missing denominator."""
import io
import json
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import patch

from netscope.cli import main


class ReceivedFragmentTests(unittest.TestCase):
    def test_cli_preserves_fragment_and_withholds_contradictory_measurements(self):
        timing = "rtt min/avg/max/mdev = 1/2/3/0.1 ms"
        measured = {"min_ms": 1.0, "avg_ms": 2.0, "max_ms": 3.0}
        cases = (
            ("0 received, 0% packet loss", {}),
            ("000 packets received, 25% packet loss", {}),
            ("0 received, 100% packet loss", {"packet_loss_percent": 100.0}),
            ("2 received, 100% packet loss", measured),
            ("2 packets received, 25% packet loss", {"packet_loss_percent": 25.0, **measured}),
            ("2 received, 0% packet loss", {"packet_loss_percent": 0.0, **measured}),
            ("warning: 0 received, 25% packet loss", measured),
            ("25% packet loss\n0 received, 100% packet loss", {}),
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
