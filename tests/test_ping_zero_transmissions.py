"""Zero transmissions cannot establish an actual loss or reply measurement."""
import io
import json
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import patch

from netscope.cli import main, parse_ping_output


class ZeroTransmissionTests(unittest.TestCase):
    def test_no_divisor_never_publishes_loss_or_reply_timing(self):
        rtt = "rtt min/avg/max/mdev = 1/2/3/0 ms"
        cases = (
            ("Linux", "0 packets transmitted, 0 received, 0% packet loss", 1),
            ("Linux", "00 packets transmitted, 0 received, 100% packet loss, time 0ms", 1),
            ("Darwin", "0 packets transmitted, 0 packets received, 100.0% packet loss", 1),
            ("Linux", "0 packets transmitted, 0 received, +1 errors, 0% packet loss\n" + rtt, 1),
            ("Windows", "Packets: Sent = 0, Received = 0, Lost = 0 (0% loss),\n"
             "Minimum = 0ms, Maximum = 0ms, Average = 0ms", 0),
            ("Linux", "0 packets transmitted, 0 received, 0% packet loss\n"
             "2 packets transmitted, 2 received, 0% packet loss\n" + rtt, 1),
            ("Linux", "2 packets transmitted, 2 received, 0% packet loss\n"
             "0 packets transmitted, 0 received, 0% packet loss\n" + rtt, 1),
            ("Linux", "25% packet loss\n50% packet loss\n"
             "0 packets transmitted, 0 received, 0% packet loss\n" + rtt, 1),
        )
        for system, native, code in cases:
            with (
                self.subTest(system=system, native=native),
                patch("sys.argv", ["netscope", "ping", "fixture.test", "--json"]),
                patch("netscope.cli.platform.system", return_value=system),
                patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                    stdout=native, stderr="", returncode=code)) as command,
                redirect_stdout(io.StringIO()) as out,
            ):
                main()
                command.assert_called_once()
                self.assertEqual(json.loads(out.getvalue()), {
                    "host": "fixture.test", "ok": code == 0, "returncode": code,
                    "output": native, "statistics": {},
                })

    def test_standalone_fragments_and_positive_transmissions_remain_supported(self):
        for native, expected in (
            ("0% packet loss", 0.0),
            ("0 received, 100% packet loss", 100.0),
            ("3 packets transmitted, 3 received, 0% packet loss", 0.0),
            ("3 packets transmitted, 0 received, 100% packet loss", 100.0),
            ("4 packets transmitted, 2 received, +1 corrupted, 50% packet loss", 50.0),
            ("Packets: Sent = 3, Received = 2, Lost = 1 (33% loss),", 33.0),
        ):
            with self.subTest(native=native):
                self.assertEqual(parse_ping_output(native), {"packet_loss_percent": expected})
