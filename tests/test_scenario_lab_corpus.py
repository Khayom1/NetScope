"""Independent, fixed examples for the offline diagnostic evidence contract.

Values are specified from core contracts; never regenerate the golden fixture
from the replay. These synthetic observations do not measure a local network.
"""
import json
import unittest
from pathlib import Path
from unittest.mock import patch

from netscope.scenario_lab import run_scenarios


CORPUS = Path(__file__).with_name("fixtures") / "scenario-lab-v1.json"


def replay(wire):
    # Fail closed at both real boundaries even if an adapter regresses.
    with (
        patch("socket.socket", side_effect=AssertionError("unexpected socket")) as sock,
        patch("socket.getaddrinfo", side_effect=AssertionError("unexpected DNS")) as dns,
        patch("subprocess.Popen", side_effect=AssertionError("unexpected native process")) as native,
    ):
        result = run_scenarios(wire)
        for boundary in (sock, dns, native):
            boundary.assert_not_called()
        return result


class ScenarioLabCorpusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wire = CORPUS.read_bytes()
        cls.scenarios = json.loads(cls.wire)["cases"]
        cls.report = replay(cls.wire)

    def row(self, **selectors):
        matches = [
            row for scenario, row in zip(self.scenarios, self.report["cases"])
            if all(scenario.get(k) == v for k, v in selectors.items())
        ]
        self.assertEqual(len(matches), 1, selectors)
        return matches[0]

    def test_every_named_expectation_matches_in_source_order(self):
        self.assertTrue(self.report["synthetic"])
        self.assertEqual(self.report["status"], "pass")
        self.assertEqual(self.report["case_count"], len(self.scenarios))
        self.assertEqual(self.report["matched_count"], len(self.scenarios))
        self.assertEqual(len(self.report["cases"]), len(self.scenarios))
        for index, (scenario, row) in enumerate(zip(self.scenarios, self.report["cases"]), 1):
            with self.subTest(case=index):
                self.assertEqual(row["ordinal"], index)
                self.assertEqual(row["mismatches"], [])
                for key, expected in scenario["expect"].items():
                    self.assertIs(type(row["observed"][key]), type(expected), key)
                    self.assertEqual(row["observed"][key], expected, key)
                # No adapter measured gateway, even when other probes succeeded.
                self.assertEqual(row["observed"]["gateway"], "unavailable")
                self.assertNotIn("gateway", row["trace"])

    def test_native_exit_code_is_not_a_packet_measurement(self):
        def metrics(row):
            observed = row["observed"]
            return (observed["ping_ok"], observed["loss_percent"], observed["ping_evidence"])

        blank = self.row(dns="ipv4", ping="blank")
        loss = self.row(ping="no_reply")
        contradiction = self.row(ping="conflicting")
        self.assertEqual(metrics(blank), (True, None, "unavailable"))
        self.assertEqual(metrics(loss), (False, 100, "observed"))
        self.assertEqual(metrics(contradiction), (True, 100, "contradictory"))

    def test_upstream_gateway_timeout_and_local_timeout_are_not_equivalent(self):
        response = self.row(https="http504")["observed"]
        timeout = self.row(platform="windows", dns="ipv4", https="timeout")["observed"]
        self.assertEqual((response["https_ok"], response["http_status"]), (True, 504))
        self.assertEqual((timeout["https_ok"], timeout["http_status"]), (False, None))
        self.assertEqual(response["gateway"], timeout["gateway"])

    def test_certificate_error_preserves_the_independent_direct_tcp_result(self):
        for tcp, connected, reason in (("open", True, "none"), ("refused", False, "refused")):
            with self.subTest(tcp=tcp):
                obs = self.row(tcp=tcp, https="cert")["observed"]
                self.assertEqual((obs["tcp_open"], obs["tcp_reason"]), (connected, reason))
                self.assertEqual((obs["https_reason"], obs["http_status"]), ("cert", None))

    def test_second_address_fallback_is_an_observed_attempt_not_a_declared_result(self):
        second = self.row(ipv6="second_reachable")
        no_v6 = self.row(ipv6="empty")
        self.assertEqual(second["trace"][-3:], ["ipv6_dns", "ipv6_tcp_1", "ipv6_tcp_2"])
        self.assertEqual(second["observed"]["dns_families"], "mixed")
        self.assertEqual(second["observed"]["ipv6_outcome"], "reachable")
        self.assertEqual(no_v6["trace"][-1], "ipv6_dns")
        self.assertEqual(no_v6["observed"]["ipv6_attempts"], 0)

    def test_mutating_only_an_expectation_cannot_change_observations(self):
        edited = json.loads(self.wire)
        index = next(i for i, case in enumerate(edited["cases"]) if case["https"] == "http504")
        edited["cases"][index]["expect"]["http_status"] = 200
        after = replay(json.dumps(edited).encode("utf-8"))
        self.assertEqual(after["status"], "mismatch")
        self.assertEqual(after["matched_count"], len(self.scenarios) - 1)
        self.assertEqual(after["cases"][index]["mismatches"], ["http_status"])
        self.assertEqual(after["cases"][index]["observed"]["http_status"], 504)
        for original, changed in zip(self.report["cases"], after["cases"]):
            self.assertEqual(changed["observed"], original["observed"])
            self.assertEqual(changed["trace"], original["trace"])

    def test_unavailable_ping_has_a_precise_reason_not_measured_loss(self):
        cases = (
            ({"dns": "ipv4", "ping": "blank"}, "no_measurements"),
            ({"platform": "windows", "ping": "missing"}, "missing"),
            ({"ping": "timeout"}, "timeout"),
            ({"ping": "interrupted"}, "interrupted"),
            ({"ping": "permission"}, "permission"),
            ({"platform": "windows", "ping": "decode_error"}, "decode_error"),
            ({"platform": "darwin", "ping": "decode_error"}, "decode_error"),
        )
        for selectors, reason in cases:
            with self.subTest(selectors=selectors):
                obs = self.row(**selectors)["observed"]
                self.assertEqual(obs["ping_reason"], reason)
                self.assertEqual(obs["ping_evidence"], "unavailable")
                self.assertIsNone(obs["loss_percent"])

    def test_nonzero_exit_does_not_overwrite_measured_loss(self):
        no_reply = self.row(ping="no_reply")["observed"]
        replied = self.row(ping="measured_nonzero")["observed"]
        for obs, measured_loss in ((no_reply, 100), (replied, 0)):
            with self.subTest(loss=measured_loss):
                self.assertIs(obs["ping_ok"], False)
                self.assertEqual(obs["ping_reason"], "nonzero_exit")
                self.assertEqual(obs["ping_evidence"], "observed")
                self.assertEqual(obs["loss_percent"], measured_loss)
        contradiction = self.row(ping="conflicting")["observed"]
        self.assertIs(contradiction["ping_ok"], True)
        self.assertEqual(contradiction["ping_reason"], "none")
        self.assertEqual(contradiction["ping_evidence"], "contradictory")
        self.assertEqual(contradiction["loss_percent"], 100)

    def test_mutating_only_ping_reason_does_not_invent_permission_error(self):
        edited = json.loads(self.wire)
        index = next(i for i, case in enumerate(edited["cases"])
                     if case["ping"] == "decode_error")
        edited["cases"][index]["expect"]["ping_reason"] = "permission"
        after = replay(json.dumps(edited).encode("utf-8"))
        self.assertEqual(after["status"], "mismatch")
        self.assertEqual(after["matched_count"], len(self.scenarios) - 1)
        self.assertEqual(after["cases"][index]["mismatches"], ["ping_reason"])
        self.assertEqual(after["cases"][index]["observed"]["ping_reason"], "decode_error")
        self.assertEqual(after["cases"][index]["observed"], self.report["cases"][index]["observed"])

    def test_replaying_identical_inputs_is_deterministic(self):
        self.assertEqual(replay(self.wire), self.report)
