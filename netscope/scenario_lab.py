"""Verify explicit synthetic scenarios against actual adapter replay.

A test laboratory, not a health report or a network diagnostic service.
Only permitted fixed fixture enums reach the mock adapter runner.
"""
from __future__ import annotations

import hashlib
import json

from .scenario_lab_replay import replay_case_with_trace
from .scenario_lab_schema import decode_scenarios, validate_observation

_RESULT_SCHEMA = "netscope-scenario-lab-result-v1"
_BASE_TRACE = ("dns", "tcp", "https", "ping")
_TRACES = (
    _BASE_TRACE,
    _BASE_TRACE + ("ipv6_dns",),
    _BASE_TRACE + ("ipv6_dns", "ipv6_tcp_1"),
    _BASE_TRACE + ("ipv6_dns", "ipv6_tcp_1", "ipv6_tcp_2"),
)


def _canonical_input(cases: list[dict]) -> str:
    # Only validated closed-vocabulary inputs. No real host, native output or
    # arbitrary private text enters the digest. This is fixture identity, not
    # a signature or authentication of the core executable.
    wire = json.dumps(
        {"schema": "netscope-scenario-lab-v1", "cases": cases},
        ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False,
    ).encode("ascii")
    return hashlib.sha256(wire).hexdigest()


def _safe_trace(case: dict, observed: dict, trace: object) -> bool:
    if type(trace) is not tuple or not all(type(item) is str for item in trace):
        return False
    attempts = observed["ipv6_attempts"]
    outcome = observed["ipv6_outcome"]
    requested = case["ipv6"] != "not_requested"
    if not requested:
        return trace == _BASE_TRACE and attempts == 0 and outcome == "not_requested"
    if outcome == "not_requested" or (outcome == "dns_unavailable") != (attempts == 0):
        return False
    # Bind returned evidence to actual fixed call trace and the requested
    # optional adapter. Don't preordain the outcome from the input fixture.
    return trace == _TRACES[attempts + 1]


def run_scenarios(data: bytes) -> dict:
    """Run a fully preflighted explicit corpus, return fixed synthetic evidence.

    Malformed input raises ValueError("invalid_scenario_input") before any
    adapter replay. An unexpected replay/normalization failure is not a
    successful diagnostic or a mismatch with expected evidence: the whole
    request raises RuntimeError("scenario_replay_failed") without raw prose.
    """
    try:
        cases = decode_scenarios(data)
    except ValueError:
        cases = None
    if cases is None:
        raise ValueError("invalid_scenario_input")
    digest = _canonical_input(cases)
    results = []
    for ordinal, case in enumerate(cases, 1):
        try:
            observed, trace = replay_case_with_trace(case)
            if not validate_observation(observed) or not _safe_trace(case, observed, trace):
                raise RuntimeError
            mismatches = sorted(
                key for key, expected in case["expect"].items()
                if key not in observed or type(observed[key]) is not type(expected)
                or observed[key] != expected
            )
            results.append({
                "ordinal": ordinal,
                "observed": observed,
                "trace": list(trace),
                "mismatches": mismatches,
                "status": "mismatch" if mismatches else "pass",
            })
        except Exception:
            # Leave the exception handler before raising the public fixed
            # error; no underlying adapter message or raw report is returned.
            break
    if len(results) != len(cases):
        raise RuntimeError("scenario_replay_failed")
    matched = sum(row["status"] == "pass" for row in results)
    return {
        "schema": _RESULT_SCHEMA,
        "synthetic": True,
        "status": "pass" if matched == len(cases) else "mismatch",
        "case_count": len(cases),
        "matched_count": matched,
        "input_sha256": digest,
        "cases": results,
    }
