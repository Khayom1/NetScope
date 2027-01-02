"""Data-only comparison of replay evidence; not a native/platform benchmark."""
import copy
import json
import os
import socket
import subprocess
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

from netscope import scenario_lab as lab
from netscope import scenario_lab_compat as compat


FIXTURE = Path(__file__).parents[1] / "tests/fixtures/scenario-lab-v1.json"
MARK = "PRIVATE-NO-RESULT-RETAINED"


def wire(obj):
    return json.dumps(obj, separators=(",", ":")).encode("utf-8")


def bad_result():
    return {"schema": "netscope-scenario-lab-compat-v1", "synthetic": True,
            "status": "noncomparable", "code": "invalid_evidence"}


class CompatTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = FIXTURE.read_bytes()
        cls.corpus = json.loads(cls.raw)
        cls.before = lab.run_scenarios(cls.raw)
        cls.after = lab.run_scenarios(cls.raw)
        cls.baseline = wire(cls.before)

    def compare(self, after, corpus=None):
        return compat.compare_lab_results(self.raw if corpus is None else corpus, self.baseline, wire(after))

    def test_actual_two_independent_replays_are_equal_for_every_ordinal(self):
        result = self.compare(self.after)
        self.assertEqual(result, {"schema": "netscope-scenario-lab-compat-v1", "synthetic": True,
                                  "status": "comparable", "code": "equal", "changed_count": 0,
                                  "case_count": len(self.corpus["cases"]),
                                  "cases": [{"ordinal": n + 1, "changed_fields": [], "trace_changed": False}
                                            for n in range(len(self.corpus["cases"]))]})

    def test_changed_synthetic_observation_not_measured_and_no_values_revealed(self):
        # A test-only compatible value change, not evidence of a regression in either source.
        a = copy.deepcopy(self.after)
        row = a["cases"][0]
        self.assertEqual(self.corpus["cases"][0]["expect"]["http_status"], 200)
        row["observed"]["http_status"] = 403
        row.update(mismatches=["http_status"], status="mismatch")
        a.update(matched_count=a["matched_count"] - 1, status="mismatch")
        out = self.compare(a)
        self.assertEqual((out["code"], out["changed_count"]), ("different", 1))
        self.assertEqual(out["cases"][0], {"ordinal": 1, "changed_fields": ["http_status"], "trace_changed": False})
        self.assertNotIn("403", json.dumps(out))
        self.assertNotIn("input_sha256", out)

    def test_trace_changes_validated_and_reported_by_ordinal(self):
        # Vary how many addresses the synthetic adapter tried. Both traces
        # must be internally consistent; the comparator is not their author.
        target = {"platform": "linux", "dns": "ipv4", "tcp": "open", "https": "http200",
                  "ping": "success", "ipv6": "second_reachable", "expect": {"gateway": "unavailable"}}
        corpus = wire({"schema": "netscope-scenario-lab-v1", "cases": [target]})
        before = lab.run_scenarios(corpus)
        after = copy.deepcopy(before)
        row = after["cases"][0]
        row["observed"]["ipv6_attempts"] = 1
        self.assertEqual(compat.compare_lab_results(corpus, wire(before), wire(after)), bad_result())
        self.assertEqual(row["trace"].pop(), "ipv6_tcp_2")
        out = compat.compare_lab_results(corpus, wire(before), wire(after))
        self.assertEqual(out["cases"], [{"ordinal": 1, "changed_fields": ["ipv6_attempts"], "trace_changed": True}])

    def test_two_real_mismatching_runs_are_equal_not_reclassified_as_pass(self):
        corpus_obj = copy.deepcopy(self.corpus)
        corpus_obj["cases"][0]["expect"]["http_status"] = 504
        corpus = wire(corpus_obj)
        a, b = (lab.run_scenarios(corpus) for _ in range(2))
        self.assertEqual(a["status"], "mismatch")
        self.assertEqual(compat.compare_lab_results(corpus, wire(a), wire(b))["code"], "equal")
        self.assertEqual(self.compare(a), bad_result())
        self.assertEqual(self.compare(self.after, corpus), bad_result())

    def test_verifies_summaries_and_claimed_evidence_not_just_counts(self):
        for field, value in (("case_count", False), ("case_count", len(self.after["cases"]) - 1),
                             ("matched_count", False), ("matched_count", 0), ("status", "mismatch"),
                             ("synthetic", 1), ("schema", "netscope-report-v1"), ("input_sha256", "0" * 64),
                             (MARK, True)):
            with self.subTest(field=field, value=value):
                a = dict(self.after)
                a[field] = value
                self.assertEqual(self.compare(a), bad_result())
        rows = self.after["cases"]
        for adjust in (lambda a: a.pop(), lambda a: a.reverse(),
                       lambda a: a[-1].update(ordinal=1), lambda a: a[0].update(ordinal=True),
                       lambda a: a[-1].update(mismatches=["dns_ok"]), lambda a: a[-1].update(status="mismatch"),
                       lambda a: a[0].update(trace=["dns", "https", "ping"]),
                       lambda a: a[0].update(trace=["dns", "tcp", "https", "ping", "ipv6_dns"]),
                       lambda a: a[0]["observed"].update(ipv6_attempts=True),
                       lambda a: a[-1]["observed"].update(ping_reason=MARK),
                       lambda a: a[-1]["observed"].pop("gateway"),
                       lambda a: a[-1]["observed"].update(extra=MARK),
                       lambda a: a[0]["observed"].update(http_status=403)):
            a = copy.deepcopy(rows)
            adjust(a)
            self.assertEqual(self.compare(dict(self.after, cases=a)), bad_result())

    def test_invalid_documents_atomic_private_and_bounded(self):
        bad = (b"", b"\xff", bytearray(self.baseline), self.baseline + b"{}",
               self.baseline.replace(b'"synthetic":true', b'"synthetic":true,"synthe\\u0074ic":true'),
               self.baseline.replace(b'"ordinal":1,', b'"ordinal":1.0,', 1),
               self.baseline.replace(b'"ordinal":1,', b'"ordinal":1e0,', 1),
               self.baseline.replace(b'"ordinal":1,', b'"ordinal":-0,', 1),
               self.baseline.replace(b'"ordinal":1,', b'"ordinal":NaN,', 1),
               self.baseline.replace(b'"ordinal":1,', b'"ordinal":' + b'9' * 4400 + b',', 1),
               b"[" * 5000 + b"]" * 5000, self.baseline + b" " * compat.MAX_RESULT_BYTES,
               wire({"schema": MARK}), wire(None), wire([]))
        for payload in bad:
            for left, right in ((payload, self.baseline), (self.baseline, payload)):
                with self.subTest(length=len(payload)):
                    self.assertEqual(compat.compare_lab_results(self.raw, left, right), bad_result())
        self.assertEqual(compat.compare_lab_results(self.raw, self.baseline.ljust(compat.MAX_RESULT_BYTES),
                                                   self.baseline)["code"], "equal")

    def test_envelope_and_normalized_default_corpus_identity(self):
        # Explicit not_requested and absent ipv6 normalize identically.
        doc = copy.deepcopy(self.corpus)
        for case in doc["cases"]:
            case.setdefault("ipv6", "not_requested")
        envelope = wire({"corpus": doc, "before": self.after, "after": self.before})
        self.assertEqual(compat.compare_lab_envelope(envelope), self.compare(self.after))
        self.assertEqual(compat.compare_lab_envelope(envelope.ljust(compat.MAX_ENVELOPE_BYTES))["code"], "equal")
        self.assertEqual(compat.compare_lab_envelope(wire({"corpus": doc, "before": None, "after": self.before})),
                         bad_result())
        for data in (envelope + b"{}", envelope.ljust(compat.MAX_ENVELOPE_BYTES + 1),
                     envelope.replace(b'"before":', b'"befo\\u0072e":null,"before":'),
                     wire({"corpus": doc, "before": self.after, "after": self.before, MARK: {}}), wire([])):
            self.assertEqual(compat.compare_lab_envelope(data), {"schema": "netscope-scenario-lab-compat-v1",
                             "synthetic": True, "status": "invalid", "code": "invalid_envelope"})

    def test_comparison_itself_never_replays_or_opens_resources(self):
        envelope = wire({"corpus": self.corpus, "before": self.before, "after": self.after})
        with ExitStack() as stack:
            for name in ("builtins.open", "os.open", "os.system", "pathlib.Path.open",
                         "socket.socket", "socket.getaddrinfo", "subprocess.Popen",
                         "netscope.scenario_lab.replay_case_with_trace", "netscope.scenario_lab.run_scenarios"):
                stack.enter_context(patch(name, side_effect=AssertionError("unexpected resource access")))
            self.assertEqual(compat.compare_lab_results(self.raw, self.baseline, self.baseline)["code"], "equal")
            self.assertEqual(compat.compare_lab_envelope(envelope)["code"], "equal")
