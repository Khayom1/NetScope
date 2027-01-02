"""Independent wire-contract tests: fixtures here never provide a target/command."""
import json
import unittest
from unittest.mock import patch

from netscope.scenario_lab_schema import MAX_SCENARIO_BYTES, decode_scenarios, validate_observation


def case(**updates):
    baseline = dict(platform="linux", dns="mixed", tcp="open", https="http200",
                    ping="success", expect={"smart_status": "healthy"})
    baseline.update(updates)
    return baseline


def encode(*cases):
    return json.dumps({"schema": "netscope-scenario-lab-v1", "cases": list(cases)},
                      separators=(",", ":")).encode()


class ScenarioSchemaTests(unittest.TestCase):
    def reject(self, data):
        with self.assertRaises(ValueError) as ctx:
            decode_scenarios(data)
        self.assertEqual(ctx.exception.args, ("invalid_scenario_corpus",))
        self.assertIsNone(ctx.exception.__context__)
        self.assertIsNone(ctx.exception.__cause__)

    def test_single_case_journey_keeps_order_and_explicit_expectations(self):
        exp = {"dns_ok": False, "tcp_open": True, "https_ok": True, "ping_ok": False,
               "dns_ipv4_count": 0, "dns_ipv6_count": 1, "dns_families": "v6",
               "http_status": 403, "loss_percent": 100, "ping_evidence": "contradictory",
               "gateway": "unavailable", "ipv6_outcome": "reachable", "ipv6_attempts": 2}
        raw = encode(case(), case(platform="windows", ipv6="second_reachable", expect=exp))
        cases = decode_scenarios(raw)
        self.assertEqual(cases, [case(ipv6="not_requested"),
                                 case(platform="windows", ipv6="second_reachable", expect=exp)])
        cases[0]["expect"].clear()
        self.assertEqual(decode_scenarios(raw)[0]["expect"], {"smart_status": "healthy"})

    def test_admits_only_documented_values(self):
        fields = {
            "platform": "linux darwin windows", "dns": "ipv4 ipv6 mixed empty timeout permission temporary",
            "tcp": "open refused timeout permission resolver",
            "https": "http200 http403 http504 tls cert timeout invalid_status",
            "ping": "success partial no_reply missing blank conflicting interrupted timeout permission decode_error measured_nonzero",
            "ipv6": "not_requested empty unreachable reachable second_reachable",
        }
        for k, seq in fields.items():
            for v in seq.split():
                with self.subTest(k=k, v=v):
                    self.assertEqual(decode_scenarios(encode(case(**{k: v})))[0][k], v)
            for v in (True, 1, None, [], {}, "", " fixture.invalid", "curl", "200", "SUCcess"):
                with self.subTest(k=k,v=v):
                    self.reject(encode(case(**{k: v})))

    def test_nullable_expected_types_and_nonempty_subset(self):
        for k in ("http_status", "loss_percent"):
            self.assertEqual(decode_scenarios(encode(case(expect={k: None})))[0]["expect"], {k: None})
        for e in ({}, None, [], False, "healthy", {"x": "unknown"}, {"ipv6_attempts": None},
                  {"gateway": True}, {"gateway": "online"}, {"smart_status": "maybe"},
                  {"dns_ok": 0}, {"tcp_open": "true"}, {"https_ok": 1}, {"ping_ok": None},
                  {"http_status": True}, {"http_status": 418}, {"loss_percent": -1},
                  {"loss_percent": 101}, {"loss_percent": 1.0}, {"ipv6_attempts": 3},
                  {"dns_ipv4_count": 2}, {"dns_ipv6_count": False}, {"ping_evidence": "invented"},
                  {"dns_families": "v6 only"}, {"ipv6_outcome": []}):
            with self.subTest(expect=e):
                self.reject(encode(case(expect=e)))

    def test_stable_reason_enums_no_guessed_classification(self):
        types = {"dns_reason": "none empty timeout permission temporary",
                 "tcp_reason": "none refused timeout permission resolver",
                 "https_reason": "none tls cert timeout invalid_status"}
        for key, names in types.items():
            for reason in names.split():
                self.assertEqual(decode_scenarios(encode(case(expect={key: reason})))[0]["expect"], {key: reason})
            self.reject(encode(case(expect={key: "connection failed: fixture.invalid"})))
            self.reject(encode(case(expect={key: None})))
        self.reject(encode(case(expect={"ping_reason": "guessed"})))

    def test_ping_fault_modes_and_reasons_are_independent(self):
        # Intentionally mismatched mode/reason combinations must remain legal:
        # a preflight decoder is not the oracle for actual execution evidence.
        for mode in ("success", "permission", "decode_error", "measured_nonzero"):
            for reason in ("none", "missing", "timeout", "permission", "decode_error",
                           "interrupted", "no_measurements", "nonzero_exit"):
                with self.subTest(mode=mode, reason=reason):
                    result = decode_scenarios(encode(case(ping=mode, expect={"ping_reason": reason})))
                    self.assertEqual(result[0]["ping"], mode)
                    self.assertEqual(result[0]["expect"], {"ping_reason": reason})

    def test_ping_reason_is_strict_typed_and_no_raw_message_retains(self):
        for reason in ("PermissionError: fixture.invalid", "Permission", "permission denied",
                       "unknown", "decode error", "none ", None, True, 0, [], {}, ["timeout"]):
            with self.subTest(reason=reason):
                self.reject(encode(case(ping="permission", expect={"ping_reason": reason})))
        for mode in ("permission denied", "decode", "nonzero", "native_ping", "raw",
                     "measured_nonzero ", "permission\x00", True, None, []):
            with self.subTest(mode=mode):
                self.reject(encode(case(ping=mode)))

    def test_observation_must_contain_every_field_and_nothing_else(self):
        observation = dict(smart_status="healthy", dns_ok=True, dns_families="mixed", dns_reason="none",
                           dns_ipv4_count=1, dns_ipv6_count=1, tcp_open=True, tcp_reason="none",
                           https_ok=True, http_status=200, https_reason="none", ping_ok=True,
                           loss_percent=0, ping_evidence="observed", ping_reason="none", gateway="unavailable",
                           ipv6_outcome="not_requested", ipv6_attempts=0)
        self.assertIs(validate_observation(observation), True)
        for key in observation:
            shorter = observation.copy()
            del shorter[key]
            self.assertIs(validate_observation(shorter), False)
            shorter["other"] = "unknown"
            self.assertIs(validate_observation(shorter), False)
        for obj in [[], None, {}, dict(observation, raw="secret"), dict(observation, loss_percent=True),
                    dict(observation, dns_ok=1), dict(observation, tcp_reason="closed"),
                    type("Untrusted", (dict,), {})(observation)]:
            self.assertIs(validate_observation(obj), False)

    def test_count_and_raw_byte_boundaries(self):
        self.assertEqual(MAX_SCENARIO_BYTES, 65536)
        raw = encode(case())
        self.assertEqual(len(decode_scenarios(encode(*([case()] * 32)))), 32)
        self.reject(encode())
        self.reject(encode(*([case()] * 33)))
        self.assertEqual(decode_scenarios(raw + b" " * (65536-len(raw))), decode_scenarios(raw))
        self.reject(raw + b" " * (65537-len(raw)))
        self.reject(b"")

    def test_missing_and_extra_keys_fail_closed_even_in_last_case(self):
        for k in case().keys():
            b = case()
            del b[k]
            self.reject(encode(case(), b))
        for k in ("id", "host", "address", "url", "shell", "command", "target",
                  "native_command", "raw_body", "result", "gateway", "timing"):
            self.reject(encode(case(**{k: "fixture.invalid"})))
        raw = encode(case())
        self.reject(raw.replace(b'"schema":', b'"debug":false,"schema":'))
        self.reject(raw.replace(b'v1"', b'v2"'))
        self.reject(raw.replace(b'"cases":', b'"case":'))
        self.reject(encode(case(), ["no"]))
        self.reject(raw[:-1] + b',"host":"127.0.0.1"}')

    def test_duplicate_members_rejected_including_escape_alias(self):
        raw = encode(case())
        for k, v in [(b"schema",b'"netscope-scenario-lab-v1"'),(b"cases",b'[]'),
                     (b"platform",b'"linux"'),(b"smart_status",b'"healthy"')]:
            old = b'"' + k + b'":'
            new = old + v + b',' + old
            with self.subTest(k=k):
                self.reject(raw.replace(old, new, 1))
        self.reject(raw.replace(b'"dns":', b'"d\\u006es":"mixed","dns":'))

    def test_utf8_json_errors_have_no_original_message(self):
        raw = encode(case())
        for invalid in (raw.decode(), bytearray(raw), memoryview(raw), None, 1,
                        b'\xef\xbb\xbf' + raw, raw.decode().encode("utf-16"),
                        raw[:-1], raw + raw, raw + b"\xff", b'\n{}\x00',
                        b'{"private-info": ["x",]}', b'{"private-info":"bad\\q"}',
                        raw.replace(b'"linux"', b'"lin\\ud800ux"'), raw + b"\nextra"):
            with self.subTest(type=type(invalid)):
                self.reject(invalid)

    def test_nonnative_numbers_rejected_before_conversion(self):
        raw = encode(case(expect={"loss_percent": 42}))
        for number in (b"-0", b"3.0", b"4e1", b"42e+0", b"NaN", b"Infinity",
                       b"-Infinity", b"1"*32000):
            self.reject(raw.replace(b":42", b":"+number))

    def test_deep_payloads_are_rejected_before_json_parser(self):
        raw = encode(case(expect={"IPv6": 42}))
        for data in [b"["*4000 + b"]"*4000,
                     raw.replace(b":42", b":[" + b"["*60 + b"]"*60 + b"]"),
                     b" " * 65537]:
            with patch("netscope.scenario_lab_schema.json.loads", side_effect=AssertionError):
                self.reject(data)

    def test_brackets_in_strings_do_not_distort_depth_or_bypass_validation(self):
        raw = encode(case())
        for k in (']'*20, "["*20 + "'}", r'"\\}{}', r'\"[]', "x\x00y"):
            self.reject(encode(case(**{k: 0})))
        for tail in (b']', b'{}[[]]', b'"""', b'', b']'*20):
            self.reject(raw[:-1] + tail)


if __name__ == "__main__":
    unittest.main()
