"""Offline differential replay of the three version-1 profile contracts.

The fixed integer-loss fixture tests transport and projection, not every native
ping spelling, decimal percentage, localization or Linux/Android distribution.
No physical host, emulator, permission dialog, shell utility or network is required.
"""
from contextlib import ExitStack
import inspect
import json
import socket
import subprocess
import unittest
from unittest.mock import patch

from netscope import cli, smart, scenario_lab_replay as replay
from netscope.scenario_lab_schema import decode_scenarios, validate_observation


# These are expected adapter argv, independently specified, not read from the runner.
PROFILES = {
    "linux": ["ping", "-c", "3", "-W", "1", "fixture.invalid"],
    "darwin": ["ping", "-c", "3", "-W", "1000", "fixture.invalid"],
    "windows": ["ping", "-n", "3", "-w", "1000", "fixture.invalid"],
}
BASE_TRACE = ("dns", "tcp", "https", "ping")
V6_TRACE = ("ipv6_dns", "ipv6_tcp_1", "ipv6_tcp_2")
# Native command exit status and usable measurement are distinct.
PING_EVIDENCE = {
    "success": (True, 0, "observed", "none"),
    "partial": (True, 33, "observed", "none"),
    "no_reply": (False, 100, "observed", "nonzero_exit"),
    "blank": (True, None, "unavailable", "no_measurements"),
    "interrupted": (False, None, "unavailable", "interrupted"),
    "missing": (False, None, "unavailable", "missing"),
    "timeout": (False, None, "unavailable", "timeout"),
    "conflicting": (True, 100, "contradictory", "none"),
    "permission": (False, None, "unavailable", "permission"),
    "decode_error": (False, None, "unavailable", "decode_error"),
    "measured_nonzero": (False, 0, "observed", "nonzero_exit"),
}


def case_for(platform, **updates):
    case = {"platform": platform, "dns": "mixed", "tcp": "open", "https": "http200",
            "ping": "success", "expect": {"gateway": "unavailable"}}
    case.update(updates)
    blob = json.dumps({"schema": "netscope-scenario-lab-v1", "cases": [case]}).encode()
    return decode_scenarios(blob)[0]


class ScenarioLabPlatformContract(unittest.TestCase):
    def setUp(self):
        # Outside barriers also protect these tests if harness installation regresses.
        stack = ExitStack()
        self.addCleanup(stack.close)

        def forbidden(*args, **kwargs):
            self.fail("attempted native operation during offline profile test")

        for obj, name in [(socket, "getaddrinfo"), (socket, "create_connection"),
                          (socket, "socket"), (subprocess, "run"), (subprocess, "Popen"),
                          (smart, "urlopen")]:
            stack.enter_context(patch.object(obj, name, forbidden))

    def test_actual_core_negotiates_each_simulated_native_capture_and_normalizes_it(self):
        actual_ping = replay._Harness.ping
        for platform, argv in PROFILES.items():
            with self.subTest(platform=platform):
                captured = []

                def observe(harness, command, **kwargs):
                    proc = actual_ping(harness, command, **kwargs)
                    captured.append((list(command), kwargs, proc))
                    return proc

                with patch.object(replay._Harness, "ping", observe):
                    result, trace = replay.replay_case_with_trace(case_for(platform))
                self.assertEqual(trace, BASE_TRACE)
                self.assertEqual(len(captured), 1)
                command, kwargs, proc = captured[0]
                self.assertEqual(command, argv)
                self.assertEqual(kwargs, {"capture_output": True, "text": platform != "windows",
                                          "timeout": 8})
                stream_type = bytes if platform == "windows" else str
                self.assertIs(type(proc.stdout), stream_type)
                self.assertIs(type(proc.stderr), stream_type)
                self.assertEqual(proc.returncode, 0)
                self.assertEqual((result["ping_ok"], result["loss_percent"], result["ping_evidence"]),
                                 (True, 0, "observed"))

    def test_equivalent_platforms_preserve_the_entire_projection_even_with_v6_fallback(self):
        for mode, expected_ping in PING_EVIDENCE.items():
            baseline = None
            for platform in PROFILES:
                with self.subTest(ping=mode, platform=platform):
                    result, trace = replay.replay_case_with_trace(
                        case_for(platform, ping=mode, ipv6="second_reachable"))
                    self.assertTrue(validate_observation(result))
                    self.assertEqual(trace, BASE_TRACE + V6_TRACE)
                    self.assertEqual((result["ping_ok"], result["loss_percent"],
                                      result["ping_evidence"], result["ping_reason"]), expected_ping)
                    self.assertEqual((result["dns_families"], result["ipv6_outcome"],
                                      result["ipv6_attempts"], result["gateway"]),
                                     ("mixed", "reachable", 2, "unavailable"))
                    if baseline is None:
                        baseline = result
                    else:
                        self.assertEqual(result, baseline)

    def test_platform_interrupt_codes_reach_smart_before_projection_erases_the_difference(self):
        original = smart.diagnose
        for platform in PROFILES:
            with self.subTest(platform=platform):
                seen = []

                def observe(*args, **kwargs):
                    report = original(*args, **kwargs)
                    seen.append(report)
                    return report

                with patch.object(smart, "diagnose", observe):
                    result, trace = replay.replay_case_with_trace(case_for(platform, ping="interrupted"))
                self.assertEqual(trace, BASE_TRACE)
                self.assertEqual(len(seen), 1)
                raw = seen[0]["checks"]["ping"]
                self.assertEqual(raw["returncode"], 0xC000013A if platform == "windows" else -2)
                self.assertEqual(raw["statistics"], {})
                interruptions = [f["why"] for f in seen[0]["findings"]
                                 if f["title"] == "Local ping command was interrupted"]
                self.assertEqual(len(interruptions), 1)
                self.assertIn("console control" if platform == "windows" else "signal",
                              interruptions[0])
                self.assertIsNone(result["loss_percent"])

    def test_decode_and_permission_are_distinct_from_measured_nonzero_native_exit(self):
        actual_ping, original_smart = replay._Harness.ping, smart.diagnose
        for platform in PROFILES:
            for mode in ("decode_error", "permission", "measured_nonzero"):
                with self.subTest(platform=platform, mode=mode):
                    calls, raw_checks = [], []

                    def observe_capture(harness, command, **kwargs):
                        try:
                            proc = actual_ping(harness, command, **kwargs)
                        except (PermissionError, UnicodeDecodeError) as exc:
                            calls.append(type(exc))
                            raise
                        calls.append(proc)
                        return proc

                    def observe_report(*args, **kwargs):
                        report = original_smart(*args, **kwargs)
                        raw_checks.append(report["checks"]["ping"])
                        return report

                    with patch.object(replay._Harness, "ping", observe_capture), \
                         patch.object(smart, "diagnose", observe_report):
                        result, trace = replay.replay_case_with_trace(case_for(platform, ping=mode))
                    self.assertEqual(trace, BASE_TRACE)
                    self.assertEqual((len(calls), len(raw_checks)), (1, 1))
                    capture, raw = calls[0], raw_checks[0]
                    if mode == "decode_error":
                        if platform == "windows":
                            # Even a seemingly valid loss on stdout cannot hide undecodable stderr.
                            self.assertIs(type(capture.stdout), bytes)
                            self.assertIs(type(capture.stderr), bytes)
                            self.assertIn("0% loss", capture.stdout.decode("ascii"))
                            with self.assertRaises(UnicodeDecodeError):
                                capture.stderr.decode("ascii")
                        else:
                            # POSIX subprocess text decoding fails inside the adapter.
                            self.assertIs(capture, UnicodeDecodeError)
                        self.assertEqual(raw["error"], "ping command output could not be decoded")
                        self.assertEqual(result["ping_reason"], "decode_error")
                        self.assertIsNone(result["loss_percent"])
                    elif mode == "permission":
                        self.assertIs(capture, PermissionError)
                        self.assertEqual(raw["error"], "ping command permission denied")
                        self.assertEqual(result["ping_reason"], "permission")
                        self.assertIsNone(result["loss_percent"])
                    else:
                        self.assertEqual(capture.returncode, 1)
                        self.assertEqual(raw["statistics"]["packet_loss_percent"], 0)
                        self.assertEqual((result["ping_ok"], result["ping_reason"],
                                          result["ping_evidence"], result["loss_percent"]),
                                         (False, "nonzero_exit", "observed", 0))

    def test_no_separate_termux_profile_is_claimed(self):
        with self.assertRaisesRegex(ValueError, "^invalid_scenario_corpus$"):
            case_for("termux")

    def test_optional_core_checkpoints_when_present_and_legacy_default_when_absent(self):
        original_smart, original_v6 = smart.diagnose, cli.ipv6_check
        supports_gate = "checkpoint" in inspect.signature(original_smart).parameters
        self.assertEqual(supports_gate, "checkpoint" in inspect.signature(original_v6).parameters)
        phases = []
        record = replay._Harness.record

        def observe(harness, kind):
            record(harness, kind)
            phases.append(kind)

        def gate():
            phases.append("gate")

        def wrapper(original):
            def wrapped(*args, **kwargs):
                if supports_gate:
                    return original(*args, checkpoint=gate, **kwargs)
                # On the frozen core a checkpoint is unsupported, not silently accepted.
                with self.assertRaises(TypeError):
                    original(*args, checkpoint=gate, **kwargs)
                return original(*args, **kwargs)
            return wrapped

        with patch.object(smart, "diagnose", wrapper(original_smart)), \
             patch.object(cli, "ipv6_check", wrapper(original_v6)), \
             patch.object(replay._Harness, "record", observe):
            result, trace = replay.replay_case_with_trace(case_for("linux", ipv6="second_reachable"))
        expected = BASE_TRACE + V6_TRACE
        self.assertEqual(trace, expected)
        self.assertEqual(phases, ([item for step in expected for item in ("gate", step)]
                                 if supports_gate else list(expected)))
        self.assertEqual(result["ipv6_attempts"], 2)


if __name__ == "__main__":
    unittest.main()
