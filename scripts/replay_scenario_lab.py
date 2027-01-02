"""Run a bounded explicitly supplied synthetic NetScope corpus from stdin.

The only outputs are fixed mock-evidence records; never performs a real probe.
No automatic file access or public diagnostic report.
"""
from __future__ import annotations

import io
import json
import sys
from typing import BinaryIO, TextIO

from netscope.scenario_lab import run_scenarios
from netscope.scenario_lab_schema import MAX_SCENARIO_BYTES


def _read_bounded(stream: BinaryIO) -> bytes:
    data = bytearray()
    while len(data) <= MAX_SCENARIO_BYTES:
        count = MAX_SCENARIO_BYTES + 1 - len(data)
        chunk = stream.read(count)
        if type(chunk) is not bytes or len(chunk) > count:
            raise ValueError("invalid_scenario_input")
        if not chunk:
            return bytes(data)
        data.extend(chunk)
    raise ValueError("invalid_scenario_input")


def run(stream: BinaryIO, sink: TextIO) -> int:
    try:
        result = run_scenarios(_read_bounded(stream))
        code = 0 if result["status"] == "pass" else 1
    except (ValueError, OSError):
        result = {"status": "invalid", "code": "invalid_scenario_input"}
        code = 3
    except RuntimeError:
        result = {"status": "invalid", "code": "scenario_replay_failed"}
        code = 3
    try:
        record = json.dumps(result, ensure_ascii=True, sort_keys=True, separators=(",", ":")) + "\n"
        written = sink.write(record)
        if type(written) is not int or written != len(record):
            return 3
        sink.flush()
    except (ValueError, OSError):
        return 3
    return code


def main() -> int:
    args = sys.argv[1:]
    if args == ["--help"]:
        print("Usage: replay_scenario_lab.py < synthetic-corpus.json")
        print("Local simulated adapters only. Exit 0 matched, 1 mismatch, 3 invalid/error.")
        return 0
    if args:
        return run(io.BytesIO(), sys.stdout)
    return run(sys.stdin.buffer, sys.stdout)


if __name__ == "__main__":
    raise SystemExit(main())
