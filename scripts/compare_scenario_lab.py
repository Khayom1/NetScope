"""Compare two explicitly supplied synthetic lab outputs for one corpus.

No real reports, source selection, process execution, file discovery or probes.
"""
from __future__ import annotations

import io
import json
import sys
from typing import BinaryIO, TextIO

from netscope.scenario_lab_compat import MAX_ENVELOPE_BYTES, compare_lab_envelope

_MAX_WRAPPER = MAX_ENVELOPE_BYTES


def _read(stream: BinaryIO) -> bytes:
    data = bytearray()
    while len(data) <= _MAX_WRAPPER:
        count = _MAX_WRAPPER + 1 - len(data)
        block = stream.read(count)
        if type(block) is not bytes or len(block) > count:
            raise ValueError
        if not block:
            return bytes(data)
        data.extend(block)
    raise ValueError


def run(stream: BinaryIO, sink: TextIO) -> int:
    try:
        result = compare_lab_envelope(_read(stream))
        # A comparable synthetic match is distinct from a malformed or
        # unqualified comparison. Never return success merely for parsing.
        exit_code = {("comparable", "equal"): 0, ("comparable", "different"): 1,
                     ("noncomparable", "invalid_evidence"): 2,
                     ("invalid", "invalid_envelope"): 3}[(result["status"], result["code"])]
    except (ValueError, OSError, KeyError):
        result = {"schema": "netscope-scenario-lab-compat-v1", "synthetic": True,
                  "status": "invalid", "code": "invalid_envelope"}
        exit_code = 3
    try:
        record = json.dumps(result, sort_keys=True, ensure_ascii=True, separators=(",", ":")) + "\n"
        written = sink.write(record)
        if type(written) is not int or written != len(record):
            return 3
        sink.flush()
    except (OSError, ValueError):
        return 3
    return exit_code


def main() -> int:
    args = sys.argv[1:]
    if args == ["--help"]:
        print("Usage: compare_scenario_lab.py < explicit-comparison.json")
        print("Compare structurally verified synthetic replay evidence only; no live diagnostics.")
        print("Exit 0 equal, 1 different, 2 noncomparable, 3 invalid input/output.")
        return 0
    if args:
        return run(io.BytesIO(), sys.stdout)
    return run(sys.stdin.buffer, sys.stdout)


if __name__ == "__main__":
    raise SystemExit(main())
