"""Compare two supplied *synthetic* scenario results, not real device reports.

Inputs can be checked against their common corpus and their own summaries;
they cannot establish which binary produced them, or whether any run happened.
There is no replay, file lookup, process launch or network I/O here.
"""
from __future__ import annotations

import json

from .scenario_lab import _canonical_input, _safe_trace
from .scenario_lab_schema import decode_scenarios, validate_observation

MAX_RESULT_BYTES = 65536
MAX_ENVELOPE_BYTES = 262144
_SCHEMA = "netscope-scenario-lab-compat-v1"
_RESULT_SCHEMA = "netscope-scenario-lab-result-v1"
_TOP = {"schema", "synthetic", "status", "case_count", "matched_count", "input_sha256", "cases"}
_ROW = {"ordinal", "status", "observed", "mismatches", "trace"}


def _reject(*_):
    raise ValueError


def _pairs(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            _reject()
        obj[key] = value
    return obj


def _uint(token):
    if len(token) > 3 or token.startswith("-"):
        _reject()
    return int(token)


def _json(data, limit, max_depth):
    if type(data) is not bytes or not 0 < len(data) <= limit:
        _reject()
    depth = 0
    quoted = escaped = False
    for b in data:
        if quoted:
            if escaped:
                escaped = False
            elif b == 92:
                escaped = True
            elif b == 34:
                quoted = False
        elif b == 34:
            quoted = True
        elif b in (91, 123):
            depth += 1
            if depth > max_depth:
                _reject()
        elif b in (93, 125):
            depth -= 1
            if depth < 0:
                _reject()
    return json.loads(data.decode("utf-8"), object_pairs_hook=_pairs, parse_int=_uint,
                      parse_float=_reject, parse_constant=_reject)


def _bounded_result(value, cases, digest):
    if (type(value) is not dict or value.keys() != _TOP
            or value["schema"] != _RESULT_SCHEMA or value["synthetic"] is not True
            or value["input_sha256"] != digest
            or type(value["case_count"]) is not int or value["case_count"] != len(cases)
            or type(value["matched_count"]) is not int
            or type(value["cases"]) is not list or len(value["cases"]) != len(cases)):
        _reject()
    matched = 0
    for ordinal, (row, case) in enumerate(zip(value["cases"], cases), 1):
        if (type(row) is not dict or row.keys() != _ROW
                or type(row["ordinal"]) is not int or row["ordinal"] != ordinal):
            _reject()
        observed = row["observed"]
        trace = row["trace"]
        if (not validate_observation(observed) or type(trace) is not list
                or len(trace) > 7 or not _safe_trace(case, observed, tuple(trace))):
            _reject()
        mismatches = sorted(key for key, want in case["expect"].items()
                            if type(want) is not type(observed[key]) or want != observed[key])
        status = "mismatch" if mismatches else "pass"
        if row["mismatches"] != mismatches or row["status"] != status:
            _reject()
        matched += not mismatches
    if (value["matched_count"] != matched
            or value["status"] != ("pass" if matched == len(cases) else "mismatch")):
        _reject()
    return value["cases"]


def _summary(status, code):
    return {"schema": _SCHEMA, "synthetic": True, "status": status, "code": code}


def _compare(cases, before, after):
    digest = _canonical_input(cases)
    left = _bounded_result(before, cases, digest)
    right = _bounded_result(after, cases, digest)
    rows = []
    changed_count = 0
    for ordinal, (a, b) in enumerate(zip(left, right), 1):
        changed_fields = sorted(k for k in a["observed"] if a["observed"][k] != b["observed"][k])
        trace_changed = a["trace"] != b["trace"]
        changed_count += bool(changed_fields or trace_changed)
        rows.append({"ordinal": ordinal, "changed_fields": changed_fields, "trace_changed": trace_changed})
    out = _summary("comparable", "different" if changed_count else "equal")
    out.update(case_count=len(rows), changed_count=changed_count, cases=rows)
    return out


def compare_lab_results(corpus: bytes, before: bytes, after: bytes) -> dict:
    """Compare two result-v1 byte documents against the same closed corpus."""
    try:
        return _compare(decode_scenarios(corpus), _json(before, MAX_RESULT_BYTES, 4),
                        _json(after, MAX_RESULT_BYTES, 4))
    except ValueError:
        return _summary("noncomparable", "invalid_evidence")


def compare_lab_envelope(data: bytes) -> dict:
    """Explicit stdin-friendly wrapper: {corpus: object, before: object, after: object}.

    Invalid JSON or wrapper keys is invalid_envelope. Within a valid frame,
    malformed evidence never yields partial per-case differences.
    """
    try:
        wrapper = _json(data, MAX_ENVELOPE_BYTES, 5)
        if type(wrapper) is not dict or wrapper.keys() != {"corpus", "before", "after"}:
            _reject()
    except ValueError:
        return _summary("invalid", "invalid_envelope")
    # Duplicate detection occurred on the original input, including its nested
    # objects. Compact re-encoding applies the ordinary per-document byte caps.
    def packed(key):
        return json.dumps(wrapper[key], ensure_ascii=True, separators=(",", ":")).encode("ascii")
    return compare_lab_results(packed("corpus"), packed("before"), packed("after"))
