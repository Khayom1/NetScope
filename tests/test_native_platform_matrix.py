"""Cross-platform recorded-output and adapter contract matrix, entirely mocked.

Platform names and native output here are synthetic recorded-text fixtures;
they neither certify an OS device nor start a network operation.
"""
import subprocess
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from netscope.cli import ping_host, traceroute_host


HOST = "fixture.invalid"
RTT = {"min_ms": 1.0, "avg_ms": 2.0, "max_ms": 3.0}


class NativePlatformMatrixTests(unittest.TestCase):
    def test_recorded_english_ping_and_non_english_diagnostics_remain_distinct(self):
        linux = ("PING fixture.invalid (192.0.2.42) 56(84) bytes of data.\n"
                 "64 bytes from 192.0.2.42: icmp_seq=1 ttl=58 time=1.0 ms\n\n"
                 "--- fixture.invalid ping statistics ---\n"
                 "3 packets transmitted, 2 received, +1 errors, 33.3333% packet loss, time 2000ms\n"
                 "rtt min/avg/max/mdev = 1/2/3/0.5 ms, pipe 2, ipg/ewma 1000.000/1.125 ms\n")
        mac = ("PING fixture.invalid (192.0.2.42): 56 data bytes\n"
               "Request timeout for icmp_seq 1\n"
               "--- fixture.invalid ping statistics ---\n"
               "3 packets transmitted, 2 packets received, 33.3% packet loss\n"
               "\tround-trip min/avg/max/stddev = 1/2/3/0.5 ms\n")
        windows = ("Pinging fixture.invalid [192.0.2.42] with 32 bytes of data:\r\n"
                   "Reply from 192.0.2.42: bytes=32 time=1ms TTL=58\r\n"
                   "Request timed out.\r\n\r\n"
                   "Ping statistics for 192.0.2.42:\r\n"
                   "    Packets: Sent = 3, Received = 2, Lost = 1 (33% loss),\r\n"
                   "Approximate round trip times in milli-seconds:\r\n"
                   "    Minimum = 1ms, Maximum = 3ms, Average = 2ms\r\n")
        # The parser intentionally recognizes English native summary forms
        # only; unsupported local-language text is raw evidence, not zero loss.
        russian = ("Статистика Ping для 192.0.2.42:\r\n"
                   "    Пакетов: отправлено = 3, получено = 2, потеряно = 1 (33% потерь),\r\n")
        cases = (
            ("Linux", linux, "unused warning on stderr", 0, linux.strip(),
             {"packet_loss_percent": 33.3333, **RTT}, ["-c", "3", "-W", "3"]),
            ("Darwin", mac, "", 1, mac.strip(),
             {"packet_loss_percent": 33.3, **RTT}, ["-c", "3", "-W", "3000"]),
            ("Windows", windows, "unused stderr text", 0, windows.strip(),
             {"packet_loss_percent": 33.0, **RTT}, ["-n", "3", "-w", "3000"]),
            ("Windows", russian, "", 1, russian.strip(), {}, ["-n", "3", "-w", "3000"]),
            ("Linux", " \r\n\t", "ping: socket: Operation not permitted\n", 2,
             "ping: socket: Operation not permitted", {}, ["-c", "3", "-W", "3"]),
            # A generic platform fallback is observed, not newly supported.
            ("FixtureOther", "", "ping: invalid option in fixture\n", 2,
             "ping: invalid option in fixture", {}, ["-c", "3", "-W", "3"]),
            ("Windows", " \t", "名前解決の失敗 (fixture)\r\n", 1,
             "名前解決の失敗 (fixture)", {}, ["-n", "3", "-w", "3000"]),
            ("Linux", linux, "3 packets transmitted, 0 received, 100% packet loss", 1,
             linux.strip(), {"packet_loss_percent": 33.3333, **RTT}, ["-c", "3", "-W", "3"]),
            ("Darwin", " \r\n", mac, 1, mac.strip(),
             {"packet_loss_percent": 33.3, **RTT}, ["-c", "3", "-W", "3000"]),
        )
        for platform, stdout, stderr, code, output, statistics, args in cases:
            with (
                self.subTest(platform=platform, code=code, stdout=stdout[:28]),
                patch("netscope.cli.platform.system", return_value=platform),
                patch("netscope.cli.locale.getpreferredencoding", return_value="utf-8"),
                patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                    stdout=stdout.encode("utf-8") if platform == "Windows" else stdout,
                    stderr=stderr.encode("utf-8") if platform == "Windows" else stderr,
                    returncode=code)) as native,
            ):
                self.assertEqual(ping_host(HOST, count=3, timeout=3), {
                    "host": HOST, "ok": code == 0, "returncode": code,
                    "statistics": statistics,
                    "output": output.replace("\r\n", "\n").replace("\r", "\n") if platform == "Windows" else output,
                })
                native.assert_called_once_with(["ping", *args, HOST], capture_output=True,
                                               text=platform != "Windows", timeout=14)

    def test_route_native_return_code_and_partial_hop_text_never_infer_reachability(self):
        win = ("Tracing route to fixture.invalid [192.0.2.42]\r\n"
               "over a maximum of 7 hops:\r\n"
               "  1     1 ms     2 ms     2 ms  192.0.2.1\r\n"
               "  2     *        *        *     Request timed out.\r\n"
               "Trace complete.\r\n")
        unix = ("traceroute to fixture.invalid (192.0.2.42), 7 hops max\n"
                " 1  192.0.2.1  1.200 ms  1.300 ms  1.400 ms\n"
                " 2  * * *\n")
        cases = (
            ("Windows", "tracert", r"C:\Fixture Tools\tracert.exe",
             ["-h", "7", "-w", "3000"], win, "", 0, win.strip(), None),
            ("Linux", "traceroute", "/fixture/bin/traceroute",
             ["-I", "-m", "7", "-w", "3"], unix, "unused warning", 0, unix.strip(), None),
            ("Darwin", "traceroute", "/fixture tools/traceroute",
             ["-I", "-m", "7", "-w", "3"], " \n", unix, 2, unix.strip(), None),
            ("FixtureOther", "traceroute", "/fixture/bin/traceroute",
             ["-I", "-m", "7", "-w", "3"], "", "route locale: хатои маҳаллӣ", 1,
             "route locale: хатои маҳаллӣ", None),
            ("Windows", "tracert", r"C:\Fixture Tools\tracert.exe",
             ["-h", "7", "-w", "3000"], " \t", "\r\n", -15, "",
             "route trace command was interrupted without output"),
        )
        for platform, name, executable, args, stdout, stderr, code, output, error in cases:
            with (
                self.subTest(platform=platform, code=code),
                patch("netscope.cli.platform.system", return_value=platform),
                patch("netscope.cli.shutil.which", return_value=executable) as lookup,
                patch("netscope.cli.locale.getpreferredencoding", return_value="utf-8"),
                patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                    stdout=stdout.encode("utf-8") if platform == "Windows" else stdout,
                    stderr=stderr.encode("utf-8") if platform == "Windows" else stderr,
                    returncode=code)) as native,
            ):
                expected = {"host": HOST, "ok": code == 0, "returncode": code,
                            "output": output.replace("\r\n", "\n").replace("\r", "\n") if platform == "Windows" else output}
                if error:
                    expected["error"] = error
                self.assertEqual(traceroute_host(HOST, max_hops=7, timeout=3), expected)
                lookup.assert_called_once_with(name)
                native.assert_called_once_with([executable, *args, HOST], capture_output=True,
                                               text=platform != "Windows", timeout=26)

    def test_adapter_failures_do_not_fabricate_stats_or_retry(self):
        cases = (
            (UnicodeEncodeError("fixture", "private", 0, 1, "detail"),
             "ping command arguments could not be encoded", "route trace command arguments could not be encoded"),
            (UnicodeDecodeError("fixture", b"\xff", 0, 1, "detail"),
             "ping command output could not be decoded", "route trace command output could not be decoded"),
            (subprocess.TimeoutExpired("fixture-private-command", 2, output="partial private fixture"),
             "ping command timed out", "traceroute timed out"),
            (FileNotFoundError("private fixture utility"),
             "ping command not found", "route trace command no longer available"),
            (PermissionError("private fixture permission"),
             "ping command permission denied", "route trace command permission denied"),
            (OSError("private fixture execution"),
             "ping command could not be started", "route trace command could not be started"),
        )
        for platform in ("Linux", "Darwin", "Windows"):
            for fault, ping_error, trace_error in cases:
                for adapter, error in ((ping_host, ping_error), (traceroute_host, trace_error)):
                    with (
                        self.subTest(platform=platform, fault=type(fault).__name__, adapter=adapter.__name__),
                        patch("netscope.cli.platform.system", return_value=platform),
                        patch("netscope.cli.shutil.which", return_value="/fixture/traceroute") as lookup,
                        patch("netscope.cli.subprocess.run", side_effect=fault) as native,
                    ):
                        self.assertEqual(adapter(HOST), {"host": HOST, "ok": False, "error": error})
                        native.assert_called_once()
                        if adapter is ping_host:
                            lookup.assert_not_called()
                        else:
                            lookup.assert_called_once_with("tracert" if platform == "Windows" else "traceroute")

    def test_native_route_lookup_failures_do_not_start_a_command(self):
        for platform in ("Linux", "Darwin", "Windows", "FixtureOther"):
            name = "tracert" if platform == "Windows" else "traceroute"
            for fault in (None, OSError("fixture private PATH"), UnicodeError("fixture private PATH")):
                with (
                    self.subTest(platform=platform, fault=type(fault).__name__),
                    patch("netscope.cli.platform.system", return_value=platform),
                    patch("netscope.cli.shutil.which", return_value=None, side_effect=fault) as lookup,
                    patch("netscope.cli.subprocess.run") as native,
                ):
                    error = (name + " command not found; check installation and PATH for your platform"
                             if fault is None else
                             "route trace command lookup failed; check local installation and PATH")
                    self.assertEqual(traceroute_host(HOST), {"host": HOST, "ok": False, "error": error})
                    lookup.assert_called_once_with(name)
                    native.assert_not_called()


if __name__ == "__main__":
    unittest.main()
