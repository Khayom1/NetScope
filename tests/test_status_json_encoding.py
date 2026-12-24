"""Offline byte-level compatibility of already-produced local status JSON."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from netscope.status_locale import localized_report_error

from test_source_archive_cli import (
    EXTERNAL_REPORT_AUDIT,
    REPO,
    external_report_env,
    external_report_fixture,
)


NOTE = "Status only; not a full diagnostic report or a security assessment."
MODULES = ("netscope", "netscope.cli")


class StatusJsonEncodingTests(unittest.TestCase):
    def invoke(self, guard, directory, folder, selected, module, flags, reads,
               expected_code, *, encoding="utf-8", output=None):
        env = external_report_env(guard, directory, folder, selected, reads, module)
        env["PYTHONIOENCODING"] = encoding
        args = [sys.executable, "-B", "-m", module, *flags]
        if output is not None:
            # The test is the caller: it chooses a fresh destination and
            # opens binary stdout. NetScope does not choose or write a file.
            with output.open("xb") as stdout:
                result = subprocess.run(
                    args, cwd=directory, env=env, stdout=stdout, stderr=subprocess.PIPE,
                    timeout=15, check=False,
                )
            raw = output.read_bytes()
        else:
            result = subprocess.run(
                args, cwd=directory, env=env, capture_output=True,
                timeout=15, check=False,
            )
            raw = result.stdout
        self.assertEqual(result.returncode, expected_code, result.stderr)
        error = result.stderr.decode(encoding)
        audit = EXTERNAL_REPORT_AUDIT.decode("utf-8")
        self.assertTrue(error.endswith(audit), error)
        error = error.removesuffix(audit)
        if expected_code == 0:
            self.assertEqual(error, "")
        else:
            self.assertEqual(raw, b"")
            self.assertTrue(error)
        self.assertNotIn("selected-private-marker", raw.decode(encoding) + error)
        self.assertNotIn("decoy-private-marker", raw.decode(encoding) + error)
        return raw, error

    def test_redirected_json_encoding_requires_utf8_without_bom_for_reopen(self):
        expected = {"status": "limited", "note": NOTE}
        canonical = (json.dumps(expected, indent=2) + "\n").replace("\n", os.linesep)
        utf8_setting = os.environ.get("NETSCOPE_SOURCE_ARCHIVE_EXPECT_UTF8", "1")
        self.assertIn(utf8_setting, ("0", "1"))
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            extracted, working, selected, decoy, guard = external_report_fixture(root)
            original, other = selected.read_bytes(), decoy.read_bytes()
            initial_files = sorted(
                p.relative_to(extracted) for p in extracted.rglob("*") if p.is_file()
            )
            for directory in (REPO, extracted):
                for module in MODULES:
                    for encoding in ("utf-8", "utf-8-sig", "utf-16"):
                        with self.subTest(source=directory.name, module=module, encoding=encoding):
                            name = f"{'checkout' if directory == REPO else 'archive'}-{module}-{encoding}"
                            output = working / (name + ".json")
                            raw, _ = self.invoke(
                                guard, directory, working, selected, module,
                                ["report-status", str(selected)], 1, 0,
                                encoding=encoding, output=output,
                            )
                            # The same two fields exist in every correctly
                            # decoded stream; encoding changes bytes only.
                            self.assertEqual(raw, canonical.encode(encoding))
                            self.assertEqual(json.loads(raw.decode(encoding)), expected)
                            expected_code = 0 if encoding == "utf-8" else 1
                            replay, error = self.invoke(
                                guard, directory, working, output, module,
                                ["report-status", str(output)], 1, expected_code,
                            )
                            if expected_code == 0:
                                self.assertEqual(replay, canonical.encode("utf-8"))
                                self.assertEqual(error, "")
                            else:
                                # Deliberately preserve current rejection
                                # rather than silently converting input.
                                self.assertEqual(
                                    error, localized_report_error("en") + os.linesep
                                )
                                text_flags = ["--utf8"] if utf8_setting == "1" else []
                                _, text_error = self.invoke(
                                    guard, directory, working, output, module,
                                    ["report-status", str(output), "--locale", "tg", *text_flags],
                                    1, 1,
                                )
                                line_end = "\n" if text_flags else os.linesep
                                self.assertEqual(text_error, localized_report_error("tg") + line_end)
                            self.assertEqual(output.read_bytes(), raw)
                            self.assertEqual(selected.read_bytes(), original)
                            self.assertEqual(decoy.read_bytes(), other)
                    if utf8_setting == "1":
                        # The human-text output flag without a selected
                        # locale must not read a JSON report.
                        _, error = self.invoke(
                            guard, directory, working, selected, module,
                            ["report-status", str(selected), "--utf8"], 0, 2,
                        )
                        self.assertIn("--utf8 requires --locale", error)
            self.assertEqual(
                sorted(p.relative_to(extracted) for p in extracted.rglob("*") if p.is_file()),
                initial_files,
            )


if __name__ == "__main__":
    unittest.main()
