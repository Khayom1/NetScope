"""Independent offline acceptance for the public, synthetic replay boundary."""
import copy
import hashlib
import io
import json
import os
import socket
import subprocess
import sys
import threading
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

from netscope import cli, scenario_lab as lab, smart
from scripts import replay_scenario_lab as command

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "tests/fixtures/scenario-lab-v1.json"
BASE = ("dns", "tcp", "https", "ping")
FIELDS = {
    "smart_status", "dns_ok", "dns_reason", "dns_families", "dns_ipv4_count",
    "dns_ipv6_count", "tcp_open", "tcp_reason", "https_ok", "https_reason",
    "http_status", "ping_ok", "loss_percent", "ping_evidence", "ping_reason", "gateway",
    "ipv6_outcome", "ipv6_attempts",
}
PRIVATE_MARKER = "PRIVATE-SCENARIO-CANARY"


def case(**changes):
    return dict({
        "platform": "linux", "dns": "mixed", "tcp": "open", "https": "http200",
        "ping": "success", "expect": {"gateway": "unavailable", "tcp_open": True},
    }, **changes)


def encode(*cases):
    return json.dumps({"schema": "netscope-scenario-lab-v1", "cases": cases}).encode()


def run_cli(data):
    output = io.StringIO()
    code = command.run(io.BytesIO(data), output)
    return code, output.getvalue()


class ReplayAcceptance(unittest.TestCase):
    def setUp(self):
        # Fail closed even if a later lab refactor forgets to replace a seam.
        stack = ExitStack()
        self.addCleanup(stack.close)
        def unexpected(*args, **kwargs):
            raise AssertionError("a real resource boundary was reached")
        for obj, attr in ((socket, "socket"), (socket, "create_connection"),
                          (socket, "getaddrinfo"), (smart, "urlopen"),
                          (subprocess, "Popen"), (subprocess, "run"), (os, "system")):
            stack.enter_context(patch.object(obj, attr, unexpected))

    def test_entire_request_preflights_before_one_case_can_run(self):
        good = encode(case())
        bad = (
            b'{"schema":', good + b" junk",
            good.replace(b'"tcp": "open"', b'"tcp": "open", "t\\u0063p": "closed"'),
            b'{"schema":"netscope-scenario-lab-v1","cases":' + b'[' * 9000 + b']' * 9000 + b'}',
            good + b' ' * (65537 - len(good)),
            encode(case(), case(ping="typo")),
            encode(case(), case(expect={"loss_percent": False})),
            encode(case(), case(expect={"gateway": "detected"})),
            encode(case(), case(expect={"http_status": 201})),
            encode(case(), case(expect={PRIVATE_MARKER: 1})),
            encode(case(), case(platform=PRIVATE_MARKER)),
        )
        with patch.object(lab, "replay_case_with_trace", side_effect=AssertionError) as spy:
            for data in bad:
                with self.subTest(data_length=len(data)):
                    with self.assertRaisesRegex(ValueError, "^invalid_scenario_input$"):
                        lab.run_scenarios(data)
                    code, wire = run_cli(data)
                    self.assertEqual(code, 3)
                    self.assertEqual(json.loads(wire), {"code": "invalid_scenario_input", "status": "invalid"})
                    self.assertNotIn(PRIVATE_MARKER, wire)
            spy.assert_not_called()

    def test_valid_wrong_expectation_is_not_used_to_generate_actual_result(self):
        target = case(ipv6="second_reachable")
        observed = lab.run_scenarios(encode(target))["cases"][0]["observed"]
        expected_values = {"smart_status": "healthy", "dns_families": "mixed",
                           "tcp_open": True, "http_status": 200, "loss_percent": 0,
                           "gateway": "unavailable", "ipv6_outcome": "reachable", "ipv6_attempts": 2}
        self.assertEqual({key: observed[key] for key in expected_values}, expected_values)
        wrong = dict(target, expect={"smart_status": "problem", "tcp_open": False, "http_status": 504})
        with patch.object(lab, "replay_case_with_trace", wraps=lab.replay_case_with_trace) as spy:
            code, wire = run_cli(encode(target, wrong))
        result = json.loads(wire)
        self.assertEqual(spy.call_count, 2)
        self.assertEqual((code, result["status"], result["matched_count"]), (1, "mismatch", 1))
        first, second = result["cases"]
        self.assertEqual(first["ordinal"], 1)
        self.assertEqual(second["ordinal"], 2)
        self.assertEqual(first["observed"], second["observed"])
        self.assertEqual(second["mismatches"], ["http_status", "smart_status", "tcp_open"])

    def test_actual_core_and_ipv6_secondary_path_preserve_order(self):
        events = []
        # Wrap the real core functions, NOT substitutes for their results.
        with ExitStack() as spies:
            for module, name in ((smart, "diagnose"), (cli, "_dns_lookup_with_reason"),
                                 (cli, "check_port"), (cli, "ping_host"), (cli, "ipv6_check")):
                original = getattr(module, name)
                def recording(*args, _fn=original, _name=name, **kwargs):
                    events.append(_name)
                    return _fn(*args, **kwargs)
                spies.enter_context(patch.object(module, name, recording))
            row = lab.run_scenarios(encode(case(ipv6="second_reachable")))["cases"][0]
        self.assertEqual(events, ["diagnose", "_dns_lookup_with_reason", "check_port",
                                  "ping_host", "ipv6_check", "_dns_lookup_with_reason"])
        self.assertEqual(tuple(row["trace"]), BASE + ("ipv6_dns", "ipv6_tcp_1", "ipv6_tcp_2"))
        self.assertEqual(row["observed"]["ipv6_attempts"], 2)

    def test_gateway_remains_unobserved_for_success_and_failure(self):
        targets = (
            case(ipv6="reachable"),
            case(dns="empty", tcp="refused", https="timeout", ping="missing", ipv6="unreachable"),
            case(dns="temporary", tcp="timeout", https="http403", ping="partial", ipv6="empty"),
        )
        rows = lab.run_scenarios(encode(*targets))["cases"]
        self.assertEqual([row["observed"]["gateway"] for row in rows], ["unavailable"] * len(targets))
        self.assertEqual(len({row["observed"]["smart_status"] for row in rows}), 3)

    def test_full_corpus_emits_only_contract_fields_and_fixed_provenance(self):
        data = json.loads(CORPUS.read_bytes())
        code, wire = run_cli(encode(*data["cases"]))
        self.assertEqual(code, 0)
        report = json.loads(wire)
        self.assertIs(report["synthetic"], True)
        self.assertEqual(report["matched_count"], len(data["cases"]))
        self.assertRegex(report["input_sha256"], r"^[a-f0-9]{64}$")
        for ordinal, (target, row) in enumerate(zip(data["cases"], report["cases"], strict=True), 1):
            self.assertEqual(set(row), {"ordinal", "observed", "trace", "mismatches", "status"})
            self.assertEqual(set(row["observed"]), FIELDS)
            self.assertEqual((row["ordinal"], row["status"], row["mismatches"]), (ordinal, "pass", []))
            for key, wanted in target["expect"].items():
                self.assertIs(type(row["observed"][key]), type(wanted))
                self.assertEqual(row["observed"][key], wanted)
        # The oracle is the authored fixture, never the returned observations.
        altered = copy.deepcopy(data["cases"])
        i = next(i for i, c in enumerate(altered) if "dns_ok" in c["expect"])
        altered[i]["expect"]["dns_ok"] = not data["cases"][i]["expect"]["dns_ok"]
        bad_code, bad_wire = run_cli(encode(*altered))
        bad = json.loads(bad_wire)
        self.assertEqual(bad_code, 1)
        self.assertEqual(bad["matched_count"], len(altered) - 1)
        self.assertEqual(bad["cases"][i]["mismatches"], ["dns_ok"])
        self.assertNotEqual(bad["input_sha256"], report["input_sha256"])

    def test_ignored_raw_core_details_do_not_seep_into_public_output(self):
        payload = encode(case())
        before = run_cli(payload)
        real_diagnose = smart.diagnose
        def include_raw_prose(*args, **kwargs):
            report = real_diagnose(*args, **kwargs)
            report["checks"]["ping"]["output"] = PRIVATE_MARKER
            report["findings"] = [{"title": PRIVATE_MARKER}]
            report["duration_ms"] = 12345
            report["unstructured_note"] = PRIVATE_MARKER
            return report
        with patch.object(smart, "diagnose", include_raw_prose):
            code, wire = run_cli(payload)
        self.assertEqual(code, 0)
        self.assertNotIn(PRIVATE_MARKER, wire)
        self.assertEqual((code, wire), before)

    def test_incompatible_trace_or_private_observation_discards_entire_report(self):
        real_replay = lab.replay_case_with_trace
        def corrupted(change):
            seen = 0
            def adapter(item):
                nonlocal seen
                seen += 1
                obs, trace = real_replay(item)
                if seen == 2:
                    return change(obs, trace)
                return obs, trace
            return adapter
        variants = (
            lambda o, t: (dict(o, private_note=PRIVATE_MARKER), t),
            lambda o, t: (dict(o, smart_status=PRIVATE_MARKER), t),
            lambda o, t: (o, (PRIVATE_MARKER,)),
            lambda o, t: (o, BASE),  # legal trace, but the observed second IPv6 attempt is absent
        )
        for variant in variants:
            with self.subTest(variant=variant), patch.object(lab, "replay_case_with_trace", corrupted(variant)):
                code, wire = run_cli(encode(case(), case(ipv6="second_reachable")))
                self.assertEqual(code, 3)
                self.assertEqual(json.loads(wire), {"code": "scenario_replay_failed", "status": "invalid"})
                self.assertNotIn(PRIVATE_MARKER, wire)

    def test_mid_replay_failure_restores_all_native_boundaries(self):
        attrs = ((socket, "socket"), (socket, "getaddrinfo"), (socket, "create_connection"),
                 (smart, "urlopen"), (subprocess, "run"), (subprocess, "Popen"),
                 (cli, "platform"), (cli, "locale"), (cli, "time"), (smart, "time"))
        originals = [getattr(obj, name) for obj, name in attrs]
        entered = []
        def fail_during_diagnose(*args, **kwargs):
            entered.append(socket.getaddrinfo is not originals[1])
            raise LookupError(PRIVATE_MARKER)
        with patch.object(smart, "diagnose", fail_during_diagnose):
            code, wire = run_cli(encode(case()))
        self.assertEqual(entered, [True], "core must be invoked inside the installed adapter scope")
        self.assertEqual((code, json.loads(wire)), (3, {"code": "scenario_replay_failed", "status": "invalid"}))
        for (obj, name), original in zip(attrs, originals):
            self.assertIs(getattr(obj, name), original, name)
        self.assertEqual(lab.run_scenarios(encode(case()))["status"], "pass")

    def test_busy_or_nonmain_interpreter_does_not_start_a_replay(self):
        ready, release = threading.Event(), threading.Event()
        worker_results = []
        def other_thread():
            worker_results.append(run_cli(encode(case())))
            ready.set()
            release.wait(5)

        with patch.object(smart, "diagnose", side_effect=AssertionError) as start:
            thread = threading.Thread(target=other_thread, daemon=True)
            thread.start()
            try:
                self.assertTrue(ready.wait(3))
                current = run_cli(encode(case()))
            finally:
                release.set()
                thread.join(3)
            self.assertFalse(thread.is_alive())
            start.assert_not_called()
        self.assertEqual(len(worker_results), 1)
        for code, output in (*worker_results, current):
            self.assertEqual(code, 3)
            self.assertEqual(json.loads(output), {"code": "scenario_replay_failed", "status": "invalid"})
        self.assertEqual(lab.run_scenarios(encode(case()))["status"], "pass")

    def test_replay_is_identical_after_key_reordering_and_optional_defaults(self):
        a = case()
        b = dict(reversed(list(dict(a, ipv6="not_requested").items())))
        first = run_cli(encode(a))
        second = run_cli(encode(b))
        self.assertEqual(first[0], 0)
        self.assertEqual(first, second)
        self.assertEqual(first, run_cli(encode(a)))


class NativeBoundaryAudit(unittest.TestCase):
    def test_whole_corpus_without_socket_or_native_process_in_fresh_interpreters(self):
        # Keep Python's non-removable audit hook inside a throw-away interpreter.
        # Only the test harness starts Python; the guarded replay may not launch anything.
        script = """
import io, sys
from scripts.replay_scenario_lab import run
data = sys.stdin.buffer.read()
events = []
def guard(event, args):
    if (event.startswith(('socket.', 'subprocess.')) or event in
            {'os.system', 'os.fork', 'os.forkpty', 'os.exec', 'os.posix_spawn', 'os.spawn'}):
        events.append(event)
        raise AssertionError('real resource boundary')
sys.addaudithook(guard)
sink = io.StringIO()
code = run(io.BytesIO(data), sink)
if events or code:
    raise SystemExit(9)
sys.stdout.write(sink.getvalue())
"""
        outputs = []
        for seed in ("1", "31"):
            proc = subprocess.run([sys.executable, "-c", script], cwd=ROOT,
                                  env={**os.environ, "PYTHONHASHSEED": seed},
                                  input=CORPUS.read_bytes(), capture_output=True, timeout=12, check=False)
            self.assertEqual(proc.returncode, 0, proc.stderr.decode(errors="replace"))
            report = json.loads(proc.stdout)
            self.assertIs(report["synthetic"], True)
            self.assertEqual(report["status"], "pass")
            outputs.append(hashlib.sha256(proc.stdout).digest())
        self.assertEqual(*outputs)
