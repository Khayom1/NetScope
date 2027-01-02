"""Bounded, data-only input contract for the offline scenario lab.

decode_scenarios(bytes) validates the *entire* corpus, then returns fresh case
dictionaries in input order. Only the optional ipv6 field is defaulted.
A nonempty expect mapping may contain any subset of the keys below. Its values
describe the expected result, not a recipe for generating the actual result.
No case supplies a target, native command, response body or arbitrary text.
"""

import json


SCHEMA = "netscope-scenario-lab-v1"
MAX_SCENARIO_BYTES = 64 * 1024
MAX_CASES = 32
_ERROR = "invalid_scenario_corpus"
_INPUTS = {
    "platform": ("linux", "darwin", "windows"),
    "dns": ("ipv4", "ipv6", "mixed", "empty", "timeout", "permission", "temporary"),
    "tcp": ("open", "refused", "timeout", "permission", "resolver"),
    "https": ("http200", "http403", "http504", "tls", "cert", "timeout", "invalid_status"),
    "ping": ("success", "partial", "no_reply", "missing", "blank", "conflicting", "interrupted",
             "timeout", "permission", "decode_error", "measured_nonzero"),
    "ipv6": ("not_requested", "empty", "unreachable", "reachable", "second_reachable"),
}
_CASE_KEYS = frozenset({"expect", *_INPUTS})
_REQUIRED = _CASE_KEYS - {"ipv6"}
_TEXT = {
    "smart_status": ("healthy", "limited", "problem"),
    "dns_families": ("none", "v4", "v6", "mixed"),
    "ping_evidence": ("observed", "unavailable", "contradictory"),
    "ping_reason": ("none", "missing", "timeout", "permission", "decode_error",
                    "interrupted", "no_measurements", "nonzero_exit"),
    "gateway": ("unavailable",),
    "dns_reason": ("none", "empty", "timeout", "permission", "temporary"),
    "tcp_reason": ("none", "refused", "timeout", "permission", "resolver"),
    "https_reason": ("none", "tls", "cert", "timeout", "invalid_status"),
    "ipv6_outcome": ("not_requested", "dns_unavailable", "unreachable", "reachable"),
}
_FLAGS = frozenset(("dns_ok", "tcp_open", "https_ok", "ping_ok"))
_INTEGERS = {
    "dns_ipv4_count": (0, 1),
    "dns_ipv6_count": (0, 1),
    "ipv6_attempts": (0, 1, 2),
    "http_status": (200, 403, 504),
    "loss_percent": range(101),
}
_OBSERVATION_FIELDS = _TEXT.keys() | _INTEGERS.keys() | _FLAGS
_NULLABLE = frozenset(("http_status", "loss_percent"))


def _reject(*_args):
    raise ValueError(_ERROR)


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            _reject()
        result[key] = value
    return result


def _integer(token):
    # Canonical unsigned integers only; never convert a long decimal string.
    if len(token) > 3 or token.startswith("-"):
        _reject()
    return int(token)


def _depth_guard(data):
    # Bound parser stack use *before* the JSON decoder sees the payload.
    # Syntax (including matched delimiters and escape validity) is checked by json.
    depth = 0
    quoted = escaped = False
    for b in data:
        if quoted:
            if escaped:
                escaped = False
            elif b == 92:  # backslash
                escaped = True
            elif b == 34:  # quote
                quoted = False
        elif b == 34:
            quoted = True
        elif b in (91, 123):  # [ or {
            depth += 1
            if depth > 4:
                _reject()
        elif b in (93, 125):  # ] or }
            depth -= 1
            if depth < 0:
                _reject()


def _expect_ok(key, value):
    if key in _TEXT:
        return type(value) is str and value in _TEXT[key]
    if key in _FLAGS:
        return type(value) is bool
    if key in _INTEGERS:
        if value is None:
            return key in _NULLABLE
        return type(value) is int and value in _INTEGERS[key]
    return False


def validate_observation(value: object) -> bool:
    """Check the complete normalized result and within-adapter consistency.

    This does not reinterpret Smart status or reconcile different probes.
    A reported contradictory ping remains valid evidence.
    """
    if not (type(value) is dict and len(value) == len(_OBSERVATION_FIELDS) and all(
        type(key) is str and _expect_ok(key, item) for key, item in value.items()
    )):
        return False
    v = value
    v4, v6 = v["dns_ipv4_count"], v["dns_ipv6_count"]
    families = "mixed" if v4 and v6 else "v4" if v4 else "v6" if v6 else "none"
    if (v["dns_families"] != families or v["dns_ok"] != bool(v4 or v6)
            or v["dns_ok"] != (v["dns_reason"] == "none")):
        return False
    if v["tcp_open"] != (v["tcp_reason"] == "none"):
        return False
    if not (v["https_ok"] == (v["http_status"] is not None) == (v["https_reason"] == "none")):
        return False
    loss, ping_ok, reason = v["loss_percent"], v["ping_ok"], v["ping_reason"]
    evidence = ("unavailable" if loss is None else
                "contradictory" if loss == 100 and ping_ok else "observed")
    if v["ping_evidence"] != evidence or ping_ok != (reason in ("none", "no_measurements")):
        return False
    if reason == "none" and loss is None or reason == "no_measurements" and loss is not None:
        return False
    if reason in ("missing", "timeout", "permission", "decode_error", "interrupted") and loss is not None:
        return False
    return True


def _decode(data):
    if type(data) is not bytes or not 0 < len(data) <= MAX_SCENARIO_BYTES:
        _reject()
    _depth_guard(data)
    doc = json.loads(data.decode("utf-8"), object_pairs_hook=_object,
                     parse_int=_integer, parse_float=_reject, parse_constant=_reject)
    if type(doc) is not dict or doc.keys() != {"schema", "cases"} or doc["schema"] != SCHEMA:
        _reject()
    cases = doc["cases"]
    if type(cases) is not list or not 1 <= len(cases) <= MAX_CASES:
        _reject()
    for case in cases:
        if type(case) is not dict or not _REQUIRED <= case.keys() <= _CASE_KEYS:
            _reject()
        case.setdefault("ipv6", "not_requested")
        for key, allowed in _INPUTS.items():
            value = case[key]
            if type(value) is not str or value not in allowed:
                _reject()
        expect = case["expect"]
        if type(expect) is not dict or not expect or not all(
            _expect_ok(k, v) for k, v in expect.items()
        ):
            _reject()
    return cases


def decode_scenarios(data: bytes) -> list[dict]:
    """Return validated cases, or raise ValueError('invalid_scenario_corpus').

    The rejection intentionally contains no input bytes, target, field value,
    source position, or underlying JSON decoder/Unicode exception.
    """
    try:
        return _decode(data)
    except ValueError:
        pass
    # Raise outside the handler: not even __context__ retains the parse error.
    raise ValueError(_ERROR)
