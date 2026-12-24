"""Offline presentation checks for opt-in status-only diagnostic output."""

import copy
import io
import json
import runpy
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from netscope.report_presentation import status_only_report


NOTE = "Status only; not a full diagnostic report or a security assessment."
SENTINELS = (
    "private-fixture.invalid",
    "192.0.2.45",
    "2001:db8::45",
    "private-error-fixture",
    "private-finding-fixture",
    "private-path-fixture",
    "private-ping-fixture",
    "private-key-fixture",
)


def fixture(status="healthy"):
    return {
        "status": status,
        "host": SENTINELS[0],
        "checks": {
            "dns": {"addresses": [SENTINELS[1], SENTINELS[2]]},
            "ping": {"output": SENTINELS[6], "error": SENTINELS[3]},
        },
        "findings": [{"title": SENTINELS[4], "why": SENTINELS[0], "action": SENTINELS[5]}],
        "error": SENTINELS[3],
        SENTINELS[7]: SENTINELS[5],
    }


class StatusOnlyPresentationTests(unittest.TestCase):
    def test_only_existing_status_is_read_and_constants_are_returned(self):
        class StatusReadOnly(dict):
            def get(self, key, default=None):
                if key != "status":
                    raise AssertionError("unnecessary report field was read")
                return super().get(key, default)

            def __iter__(self):
                raise AssertionError("report keys must not be enumerated")

            def items(self):
                raise AssertionError("report must not be copied or traversed")

        for status in ("healthy", "limited", "problem"):
            with self.subTest(status=status):
                original = fixture(status)
                self.assertEqual(
                    status_only_report(StatusReadOnly(original)),
                    {"status": status, "note": NOTE},
                )

    def test_unknown_missing_and_non_string_status_are_not_echoed(self):
        for status in (None, SENTINELS[0], 5, {}, [], "HEALTHY"):
            with self.subTest(status=status):
                original = fixture(status)
                before = copy.deepcopy(original)
                self.assertEqual(status_only_report(original),
                                 {"status": "unavailable", "note": NOTE})
                self.assertEqual(original, before)
        self.assertEqual(status_only_report({"host": SENTINELS[0]}),
                         {"status": "unavailable", "note": NOTE})

    def _run(self, args, data):
        before = copy.deepcopy(data)
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            patch.object(sys, "argv", ["netscope", *args]),
            patch("netscope.smart.diagnose", return_value=data) as diagnose,
            redirect_stdout(stdout), redirect_stderr(stderr),
        ):
            runpy.run_module("netscope", run_name="__main__", alter_sys=True)
        diagnose.assert_called_once()
        self.assertEqual(data, before)
        return stdout.getvalue(), stderr.getvalue(), diagnose.call_args.args

    def assert_no_private_fields(self, *contents):
        for text in contents:
            for sentinel in SENTINELS:
                self.assertNotIn(sentinel, text)

    def test_package_entry_json_status_only_and_existing_diagnosis_call(self):
        for lang in ("tg", "ru", "en"):
            for status in ("healthy", "limited", "problem", SENTINELS[0]):
                with self.subTest(status=status, lang=lang):
                    data = fixture(status)
                    stdout, stderr, args = self._run(
                        ["diagnose", SENTINELS[0], "--timeout", "2",
                         "--lang", lang, "--status-only", "--json"], data
                    )
                    expected = status if status in ("healthy", "limited", "problem") else "unavailable"
                    self.assertEqual(json.loads(stdout), {"status": expected, "note": NOTE})
                    self.assertEqual(stderr, "")
                    self.assertEqual(args, (SENTINELS[0], 2.0, lang))
                    self.assert_no_private_fields(stdout, stderr)

    def test_print_and_local_save_use_same_narrowed_payload(self):
        data = fixture("limited")
        expected = {"status": "limited", "note": NOTE}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name, flags in (
                ("private-path-fixture.json", ["--json"]),
                ("private-path-fixture.txt", []),
                ("private-path-fixture.md", ["--save-format", "markdown"]),
            ):
                with self.subTest(name=name):
                    path = root / name
                    stdout, stderr, args = self._run(
                        ["diagnose", SENTINELS[0], "--status-only",
                         "--output", str(path), *flags], data
                    )
                    artifact = path.read_text(encoding="utf-8")
                    self.assertEqual(stderr, "Saved status-only report.\n")
                    self.assertEqual(args, (SENTINELS[0], 3.0, "tg"))
                    if name.endswith(".json"):
                        self.assertEqual(json.loads(stdout), expected)
                        self.assertEqual(json.loads(artifact), expected)
                    elif name.endswith(".txt"):
                        self.assertEqual(json.loads(artifact.split("\n", 2)[2]), expected)
                    else:
                        literal = "\n".join(line[4:] for line in artifact.splitlines()
                                            if line.startswith("    "))
                        self.assertEqual(json.loads(literal), expected)
                    if not name.endswith(".json"):
                        self.assertIn("STATUS:", stdout)
                        self.assertIn("limited", stdout)
                        self.assertIn(NOTE, stdout)
                    self.assert_no_private_fields(stdout, stderr, artifact)

    def test_default_full_report_and_save_remain_unchanged(self):
        data = fixture("problem")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "full.json"
            stdout, stderr, args = self._run(
                ["diagnose", SENTINELS[0], "--json", "--output", str(path)], data
            )
            self.assertEqual(json.loads(stdout), data)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), data)
            self.assertEqual(stderr, f"Saved report: {path}\n")
            self.assertEqual(args, (SENTINELS[0], 3.0, "tg"))

    def test_status_only_save_failure_keeps_report_and_omits_destination(self):
        stdout, stderr = io.StringIO(), io.StringIO()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / SENTINELS[5] / "result.json"
            with (
                patch.object(sys, "argv", ["netscope", "diagnose", SENTINELS[0],
                             "--status-only", "--json", "--output", str(path)]),
                patch("netscope.smart.diagnose", return_value=fixture()) as diagnose,
                redirect_stdout(stdout), redirect_stderr(stderr),
                self.assertRaises(SystemExit) as context,
            ):
                runpy.run_module("netscope", run_name="__main__", alter_sys=True)
            diagnose.assert_called_once()
            self.assertEqual(context.exception.code, 1)
            self.assertEqual(json.loads(stdout.getvalue()), {"status": "healthy", "note": NOTE})
            self.assertEqual(stderr.getvalue(),
                             "Could not save status-only report. Check the local destination.\n")
            self.assert_no_private_fields(stdout.getvalue(), stderr.getvalue())
            self.assertFalse(path.exists())

    def test_status_only_option_does_not_apply_to_other_commands(self):
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            patch.object(sys, "argv", ["netscope", "dns", SENTINELS[0], "--status-only"]),
            patch("netscope.cli.dns_lookup") as lookup,
            redirect_stdout(stdout), redirect_stderr(stderr),
            self.assertRaises(SystemExit) as context,
        ):
            runpy.run_module("netscope", run_name="__main__", alter_sys=True)
        lookup.assert_not_called()
        self.assertEqual(context.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
