"""Verify the existing offline status-only JSON handoff, not a new diagnosis."""

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from netscope.status_locale import STATUS_TEXT_LOCALES, localized_report_error, localized_status_text

from test_source_archive_cli import (
    ARCHIVE_LOCALES,
    EXTERNAL_REPORT_AUDIT,
    REPO,
    external_report_env,
    external_report_fixture,
)


NOTE = "Status only; not a full diagnostic report or a security assessment."
CODES = ("healthy", "limited", "problem", "unavailable")
PRIVATE = "sender-private-fixture"
MODULES = ("netscope", "netscope.cli")


class StatusRecipientTests(unittest.TestCase):
    def invoke(self, guard, working, selected, module, flags=(), exit_code=0):
        env = external_report_env(guard, REPO, working, selected, 1, module)
        result = subprocess.run(
            [sys.executable, "-B", "-m", module, "report-status", str(selected), *flags],
            cwd=REPO, env=env, capture_output=True, check=False, timeout=15,
        )
        self.assertEqual(result.returncode, exit_code, result.stderr)
        # The existing strict fixture audit confirms that only this selected
        # report was opened once, no sibling report was opened/enumerated,
        # nothing accessed the network, and the real local entry was used.
        self.assertTrue(result.stderr.endswith(EXTERNAL_REPORT_AUDIT), result.stderr)
        error = result.stderr.removesuffix(EXTERNAL_REPORT_AUDIT)
        self.assertNotIn(PRIVATE.encode(), result.stdout + error)
        self.assertNotIn(str(selected).encode("utf-8"), result.stdout + error)
        if exit_code == 0:
            self.assertEqual(error, b"")
        else:
            self.assertEqual(result.stdout, b"")
        return result.stdout, error

    def test_received_canonical_json_replays_all_recorded_codes_in_fifteen_locales(self):
        self.assertEqual(STATUS_TEXT_LOCALES, ARCHIVE_LOCALES)
        with tempfile.TemporaryDirectory() as folder:
            _, working, sender, decoy, guard = external_report_fixture(Path(folder))
            received = working / "netscope-status.json"
            original_decoy = decoy.read_bytes()
            for code in CODES:
                source = json.dumps({"status": code, "host": PRIVATE, "findings": [PRIVATE]}).encode()
                sender.write_bytes(source)
                expected = (json.dumps({"status": code, "note": NOTE}, indent=2) + "\n").replace(
                    "\n", os.linesep
                ).encode("utf-8")
                for module in MODULES:
                    with self.subTest(code=code, module=module, format="sender"):
                        # Simulate sharing the canonical output, not the
                        # private original. The test itself writes the mock
                        # recipient's file; NetScope does not.
                        payload, _ = self.invoke(guard, working, sender, module)
                        self.assertEqual(payload, expected)
                        received.write_bytes(payload)
                        actual, _ = self.invoke(guard, working, received, module)
                        self.assertEqual(actual, payload)
                    for locale in ARCHIVE_LOCALES:
                        with self.subTest(code=code, module=module, locale=locale):
                            actual, _ = self.invoke(
                                guard, working, received, module, ("--locale", locale, "--utf8")
                            )
                            self.assertEqual(actual, (localized_status_text(code, locale) + "\n").encode("utf-8"))
                            self.assertEqual(received.read_bytes(), payload)
                            self.assertEqual(sender.read_bytes(), source)
                            self.assertEqual(decoy.read_bytes(), original_decoy)
            self.assertEqual(sorted(working.iterdir()), sorted((sender, decoy, received)))

    def test_renaming_text_or_pdf_does_not_make_json_input(self):
        with tempfile.TemporaryDirectory() as folder:
            _, working, sender, decoy, guard = external_report_fixture(Path(folder))
            received = working / "netscope-status.json"
            originals = sender.read_bytes(), decoy.read_bytes()
            for data in (
                (localized_status_text("limited", "en") + "\n").encode("utf-8"),
                b"%PDF-1.7\n% fictional non-JSON print fixture\n%%EOF\n",
            ):
                received.write_bytes(data)
                for module in MODULES:
                    with self.subTest(kind=data[:4], module=module):
                        _, error = self.invoke(
                            guard, working, received, module, ("--locale", "tg", "--utf8"), 1
                        )
                        self.assertEqual(error, (localized_report_error("tg") + "\n").encode("utf-8"))
                        self.assertEqual(received.read_bytes(), data)
                        self.assertEqual((sender.read_bytes(), decoy.read_bytes()), originals)
            self.assertEqual(sorted(working.iterdir()), sorted((sender, decoy, received)))

    def test_each_localized_status_guide_points_to_received_json_workflow(self):
        docs = (REPO / "docs/status-sharing.md").read_text(encoding="utf-8")
        for locale in ARCHIVE_LOCALES:
            with self.subTest(locale=locale):
                section = re.search(rf"(?ms)^## {locale}\n(.*?)(?=^## |\Z)", docs)
                self.assertIsNotNone(section)
                self.assertIn(
                    f'python -m netscope report-status "netscope-status.json" --locale {locale} --utf8',
                    section[1],
                )
                self.assertIn("](#read-a-received-status-only-json)", section[1])
        self.assertIn("### Read a received status-only JSON", docs)
