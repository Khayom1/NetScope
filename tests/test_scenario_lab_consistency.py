"""Reject internally impossible normalized fields without judging network health."""
from __future__ import annotations

import copy
import json
import unittest

from netscope.scenario_lab import run_scenarios
from netscope.scenario_lab_compat import compare_lab_results
from netscope.scenario_lab_schema import validate_observation

CASE = {"platform": "linux", "dns": "ipv4", "tcp": "open", "https": "http200",
        "ping": "success", "expect": {"gateway": "unavailable"}}
CORPUS = {"schema": "netscope-scenario-lab-v1", "cases": [CASE]}


def encoded(value):
    return json.dumps(value).encode()


class ScenarioObservationConsistency(unittest.TestCase):
    def setUp(self):
        self.wire = encoded(CORPUS)
        self.baseline = run_scenarios(self.wire)
        self.observed = self.baseline["cases"][0]["observed"]

    def test_impossible_internal_values_rejected_even_with_intact_oracle(self):
        cases = ({"dns_ok": False}, {"dns_families": "v6"}, {"dns_reason": "timeout"},
                 {"tcp_open": False}, {"tcp_reason": "refused"}, {"https_ok": False},
                 {"http_status": None}, {"https_reason": "tls"}, {"loss_percent": None},
                 {"ping_evidence": "unavailable"}, {"ping_reason": "missing"},
                 {"loss_percent": 100})
        for change in cases:
            with self.subTest(change=change):
                wrong = copy.deepcopy(self.baseline)
                row = wrong["cases"][0]
                row["observed"].update(change)
                # Oracles only check unavailable gateway; unchanged pass/mismatch
                # totals would look internally valid without semantic field checks.
                self.assertFalse(validate_observation(row["observed"]))
                result = compare_lab_results(self.wire, encoded(self.baseline), encoded(wrong))
                self.assertEqual(result["status"], "noncomparable")
                self.assertNotIn("cases", result)

    def test_true_scripted_contradiction_is_not_rejected(self):
        doc = copy.deepcopy(CORPUS)
        doc["cases"][0]["ping"] = "conflicting"
        result = run_scenarios(encoded(doc))
        actual = result["cases"][0]["observed"]
        self.assertEqual((actual["ping_ok"], actual["loss_percent"], actual["ping_evidence"]),
                         (True, 100, "contradictory"))
        self.assertTrue(validate_observation(actual))
        self.assertEqual(compare_lab_results(encoded(doc), encoded(result), encoded(result))["code"], "equal")
