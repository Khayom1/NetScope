"""Offline differential tests: only real diagnostic code selects the evidence."""
import socket
import subprocess
import threading
import unittest
from unittest.mock import patch

from netscope import cli, smart
from netscope.scenario_lab_replay import ReplayError, replay_case, replay_case_with_trace


def case(**changes):
    base = dict(platform="linux", dns="mixed", tcp="open", https="http200",
                ping="success", ipv6="not_requested", expect={"gateway": "unavailable"})
    base.update(changes)
    return base


class ActualReplayTests(unittest.TestCase):
    def test_conflicting_independent_observations(self):
        for dns, tcp, https, want in [
            ("empty", "open", "http403", ("limited", "empty", "none", "none", 403)),
            ("ipv4", "refused", "http504", ("healthy", "none", "refused", "none", 504)),
            ("timeout", "open", "tls", ("problem", "timeout", "none", "tls", None)),
            ("permission", "timeout", "cert", ("problem", "permission", "timeout", "cert", None)),
            ("temporary", "permission", "timeout", ("problem", "temporary", "permission", "timeout", None)),
            ("ipv6", "resolver", "invalid_status", ("limited", "none", "resolver", "invalid_status", None)),
        ]:
            with self.subTest(want=want):
                actual = replay_case(case(dns=dns, tcp=tcp, https=https))
                self.assertEqual(tuple(actual[k] for k in ("smart_status", "dns_reason", "tcp_reason",
                                                           "https_reason", "http_status")), want)
                self.assertEqual(actual["gateway"], "unavailable")

    def test_whole_loss_vs_successful_command_without_evidence(self):
        for mode, command_ok, loss, evidence in [
            ("success", True, 0, "observed"), ("partial", True, 33, "observed"),
            ("no_reply", False, 100, "observed"), ("conflicting", True, 100, "contradictory"),
            ("blank", True, None, "unavailable"), ("missing", False, None, "unavailable"),
            ("interrupted", False, None, "unavailable"), ("timeout", False, None, "unavailable"),
        ]:
            for system in ("linux", "darwin", "windows"):
                with self.subTest(system=system, mode=mode):
                    obs = replay_case(case(platform=system, ping=mode))
                    self.assertIs(obs["ping_ok"], command_ok)
                    self.assertEqual((obs["loss_percent"], obs["ping_evidence"]), (loss, evidence))

    def test_native_failure_and_measurement_are_independent(self):
        # Every synthetic platform builds and executes its *own* ping path in
        # the harness, including Windows byte decoding of both captured pipes.
        for platform in ("linux", "darwin", "windows"):
            for mode, expected in {
                "permission": ("permission", None, "unavailable", False),
                "decode_error": ("decode_error", None, "unavailable", False),
                "measured_nonzero": ("nonzero_exit", 0, "observed", False),
                "no_reply": ("nonzero_exit", 100, "observed", False),
                "interrupted": ("interrupted", None, "unavailable", False),
                "blank": ("no_measurements", None, "unavailable", True),
                "timeout": ("timeout", None, "unavailable", False),
                "missing": ("missing", None, "unavailable", False),
                "conflicting": ("none", 100, "contradictory", True),
            }.items():
                with self.subTest(platform=platform, mode=mode):
                    result, trace = replay_case_with_trace(case(platform=platform, ping=mode))
                    keys = ("ping_reason", "loss_percent", "ping_evidence", "ping_ok")
                    self.assertEqual(tuple(result[k] for k in keys), expected)
                    self.assertEqual(trace, ("dns", "tcp", "https", "ping"))
                    self.assertEqual(result["gateway"], "unavailable")

    def test_projection_does_not_echo_or_guess_unknown_native_errors(self):
        original = cli.ping_host
        def unexpected(*args, **kwargs):
            original(*args, **kwargs)
            return {"ok":False, "error":"unrecognized private fixture sentinel"}
        with patch.object(cli, "ping_host", unexpected):
            with self.assertRaisesRegex(ReplayError, "^invalid_replay_observation$"):
                replay_case(case(ping="missing"))

    def test_real_parse_is_authoritative_not_the_input_label(self):
        # A success fixture no longer reports zero measured loss if the
        # production parser cannot parse the synthetic response.
        with patch.object(cli, "parse_ping_output", return_value={}):
            obs = replay_case(case(ping="success"))
        self.assertIsNone(obs["loss_percent"])
        self.assertEqual(obs["ping_evidence"], "unavailable")

    def test_expect_is_not_an_outcome_source(self):
        left = replay_case(case(expect={"tcp_open": False}))
        right = replay_case(case(expect={"tcp_open": True}))
        self.assertEqual(left, right)
        self.assertIs(left["tcp_open"], True)

    def test_ipv6_independence_and_actual_stop_after_first_success(self):
        for mode, suffix, result in [
            ("not_requested", (), "not_requested"), ("empty", ("ipv6_dns",), "dns_unavailable"),
            ("unreachable", ("ipv6_dns", "ipv6_tcp_1"), "unreachable"),
            ("reachable", ("ipv6_dns", "ipv6_tcp_1"), "reachable"),
            ("second_reachable", ("ipv6_dns", "ipv6_tcp_1", "ipv6_tcp_2"), "reachable"),
        ]:
            with self.subTest(mode=mode):
                obs, trace = replay_case_with_trace(case(dns="empty", ipv6=mode))
                self.assertEqual(trace, ("dns", "tcp", "https", "ping") + suffix)
                self.assertEqual((obs["ipv6_outcome"], obs["ipv6_attempts"]), (result, max(0, len(suffix)-1)))
                self.assertEqual((obs["dns_ok"], obs["dns_ipv6_count"]), (False, 0))

    def test_duplicate_adapter_call_cannot_be_hidden(self):
        original = cli.ping_host
        def twice(*args, **kwargs):
            original(*args, **kwargs)
            return original(*args, **kwargs)
        with patch.object(cli, "ping_host", twice), self.assertRaisesRegex(ReplayError, "^invalid_replay_observation$"):
            replay_case(case())

    def test_no_raw_socket_or_process_and_full_restore_on_failure(self):
        pairs = [(socket, "socket"), (socket, "getaddrinfo"), (socket, "create_connection"),
                 (subprocess, "run"), (subprocess, "Popen"), (smart, "urlopen"),
                 (smart, "time"), (cli, "time"), (cli, "platform"), (cli, "locale")]
        before = [getattr(obj, name) for obj, name in pairs]
        for obj, name in ((socket, "socket"), (subprocess, "Popen")):
            with self.subTest(operation=name):
                def unexpected(*args, **kwargs):
                    return getattr(obj, name)()
                with patch.object(smart, "diagnose", unexpected):
                    with self.assertRaisesRegex(ReplayError, "^unplanned_native_operation$"):
                        replay_case(case())
                for (module, attr), expected in zip(pairs, before):
                    self.assertIs(getattr(module, attr), expected)
                self.assertTrue(replay_case(case())["dns_ok"])

    def test_missing_calls_bad_argument_and_invalid_result_fail_closed(self):
        def wrong_target(*args, **kwargs):
            socket.getaddrinfo("other.invalid", None, socket.AF_UNSPEC, socket.SOCK_STREAM)
        original = smart.diagnose
        def extra_private_data(*args, **kwargs):
            report = original(*args, **kwargs)
            report["checks"]["https"]["status_code"] = "not_a_status"
            return report
        for fn in (lambda *a, **k: {}, wrong_target, extra_private_data):
            with self.subTest(fn=fn):
                with patch.object(smart, "diagnose", fn):
                    with self.assertRaisesRegex(ReplayError, "^invalid_replay_observation$"):
                        replay_case(case())

    def test_reentrant_or_concurrent_use_fails_before_native_adapters(self):
        with patch.object(cli, "check_port", side_effect=lambda *a, **k: replay_case(case())):
            with self.assertRaisesRegex(ReplayError, "^standalone_replay_required$"):
                replay_case(case())
        start, release = threading.Event(), threading.Event()
        def other_thread():
            start.set()
            release.wait(timeout=5)
        worker = threading.Thread(target=other_thread)
        worker.start()
        try:
            self.assertTrue(start.wait(timeout=2))
            with patch.object(smart, "diagnose") as engine:
                with self.assertRaisesRegex(ReplayError, "^standalone_replay_required$"):
                    replay_case(case())
                engine.assert_not_called()
        finally:
            release.set()
            worker.join(timeout=2)
        self.assertFalse(worker.is_alive())

    def test_enum_only_no_custom_native_operation(self):
        for invalid in (case(dns="a.real.host"), case(ping="anything"),
                        case(command="ping example.com"), case(https={"host":"private"})):
            with patch.object(smart, "diagnose") as engine:
                with self.assertRaisesRegex(ReplayError, "^invalid_replay_case$"):
                    replay_case(invalid)
                engine.assert_not_called()
