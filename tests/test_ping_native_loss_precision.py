"""Validate recorded full-counter loss at the native token's printed precision.

Synthetic Linux, BSD/macOS and Windows English text only; no actual ping.
"""
import unittest
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_EVEN, ROUND_HALF_UP
from types import SimpleNamespace
from unittest.mock import patch

from netscope.cli import parse_ping_output, ping_host


RTT_STATS = {"min_ms": 1.0, "avg_ms": 2.0, "max_ms": 3.0}


def native_line(platform, sent, received, token):
    if platform == "Windows":
        return (f"    Packets: Sent = {sent}, Received = {received}, "
                f"Lost = {sent - received} ({token}% loss),")
    if platform == "Darwin":
        return (f"{sent} packets transmitted, {received} packets received, "
                f"{token}% packet loss")
    return (f"{sent} packets transmitted, {received} received, +1 duplicates, "
            f"+1 errors, {token}% packet loss, time 2000ms")


def timing_line(platform):
    if platform == "Windows":
        return "    Minimum = 1ms, Maximum = 3ms, Average = 2ms"
    if platform == "Darwin":
        return "round-trip min/avg/max/stddev = 1/2/3/0.0 ms"
    return "rtt min/avg/max/mdev = 1/2/3/0.0 ms"


class NativeLossPrecisionTests(unittest.TestCase):
    def test_inconsistent_loss_does_not_hide_independent_reply_timing(self):
        cases = (
            ("Linux", 4, 3, "24.9"),
            ("Linux", 4, 3, "25.9"),
            ("Linux", 3, 2, "34"),
            ("Linux", 3, 2, "33.4"),
            ("Linux", 3, 2, "33.3334"),
            ("Darwin", 4, 3, "24.9"),
            ("Darwin", 3, 2, "33.4"),
            ("Darwin", 6, 5, "16.1"),
            ("Windows", 3, 2, "34"),
            ("Windows", 4, 3, "25.9"),
            ("Windows", 4, 3, "24.9"),
        )
        for platform, sent, received, token in cases:
            # Decimal Windows values are malformed compatible fixture text,
            # not a claim that Windows normally prints fractional percentages.
            raw = native_line(platform, sent, received, token) + "\r\n" + timing_line(platform)
            with (
                self.subTest(platform=platform, sent=sent, received=received, token=token),
                patch("netscope.cli.platform.system", return_value=platform),
                patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                    stdout=raw, stderr="", returncode=1)) as native,
            ):
                self.assertEqual(ping_host("fixture.invalid", count=sent), {
                    "host": "fixture.invalid", "ok": False, "returncode": 1,
                    "statistics": RTT_STATS, "output": raw.strip(),
                })
                native.assert_called_once()

    def test_actual_count_range_allows_only_rounding_or_truncation_at_shown_precision(self):
        # The independent Decimal oracle generates legitimate native display
        # tokens at the normal platform precisions. It also checks neighboring
        # tokens that are not the actual truncated/rounded counter fraction.
        for platform, digits_list in (
            ("Windows", (0,)), ("Darwin", (0, 1)), ("Linux", (0, 1, 4)),
        ):
            for sent in range(2, 21):
                for received in range(1, sent):
                    ratio = Decimal(100 * (sent - received)) / Decimal(sent)
                    for digits in digits_list:
                        step = Decimal(10) ** -digits
                        legitimate = {
                            ratio.quantize(step, rounding=mode)
                            for mode in (ROUND_DOWN, ROUND_HALF_EVEN, ROUND_HALF_UP)
                        }
                        for value in sorted(legitimate):
                            with self.subTest(platform=platform, sent=sent, received=received, token=str(value)):
                                line = native_line(platform, sent, received, str(value))
                                self.assertEqual(parse_ping_output(line),
                                                 {"packet_loss_percent": float(value)})
                        for outsider in {min(legitimate)-step, max(legitimate)+step}:
                            if outsider in legitimate or outsider < 0 or outsider > 100:
                                continue
                            with self.subTest(platform=platform, sent=sent, received=received, token=str(outsider)):
                                self.assertEqual(parse_ping_output(native_line(platform, sent, received, str(outsider))), {})

    def test_standalone_and_received_only_fragments_keep_their_independent_decimal(self):
        for line in ("24.9% packet loss", "(24.9% loss),", "3 received, 24.9% packet loss"):
            with self.subTest(line=line):
                self.assertEqual(parse_ping_output(line), {"packet_loss_percent": 24.9})

    def test_conflicting_full_summary_does_not_choose_one_measurement(self):
        for platform in ("Linux", "Darwin", "Windows"):
            good = native_line(platform, 3, 2, "33")
            bad = native_line(platform, 3, 2, "34")
            for first, second in ((good, bad), (bad, good)):
                raw = "\n".join((first, second, timing_line(platform)))
                self.assertEqual(parse_ping_output(raw), RTT_STATS)


if __name__ == "__main__":
    unittest.main()
