"""Exercise existing relative saved-report path and option-terminator syntax."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from netscope import __version__
from netscope.status_locale import STATUS_TEXT_LOCALES, localized_report_error, localized_status_text

from test_source_archive_cli import (
    ARCHIVE_LOCALES,
    EXTERNAL_REPORT_AUDIT,
    REPO,
    external_report_env,
    external_report_fixture,
)


NOTE = "Status only; not a full diagnostic report or a security assessment."
MODULES = ("netscope", "netscope.cli")


class LocalReportPathTests(unittest.TestCase):
    def expected_locales(self):
        count = os.environ.get("NETSCOPE_SOURCE_ARCHIVE_EXPECT_LOCALES", "15")
        self.assertIn(count, ("12", "15"))
        locales = ARCHIVE_LOCALES[:int(count)]
        self.assertEqual(STATUS_TEXT_LOCALES, locales)
        return locales

    def text_flags(self):
        expected = os.environ.get("NETSCOPE_SOURCE_ARCHIVE_EXPECT_UTF8", "1")
        self.assertIn(expected, ("0", "1"))
        # The older flag-free mode is explicitly selected by the same
        # source-archive gate; default validation requires explicit UTF-8.
        return ["--utf8"] if expected == "1" else []

    def invoke(self, guard, directory, folder, selected, module, flags, reads, exit_code):
        env = external_report_env(guard, directory, folder, selected, reads, module)
        result = subprocess.run(
            [sys.executable, "-B", "-m", module, *flags],
            cwd=directory, env=env, capture_output=True, timeout=15, check=False,
        )
        self.assertEqual(result.returncode, exit_code, result.stderr)
        self.assertTrue(result.stderr.endswith(EXTERNAL_REPORT_AUDIT), result.stderr)
        error = result.stderr.removesuffix(EXTERNAL_REPORT_AUDIT)
        if exit_code == 0:
            self.assertEqual(error, b"")
        else:
            self.assertEqual(result.stdout, b"")
            self.assertTrue(error)
        for marker in (b"selected-private-marker", b"decoy-private-marker", b"literal-private-marker"):
            self.assertNotIn(marker, result.stdout + error)
        return result.stdout, error

    def expected_json(self, status):
        return (json.dumps({"status": status, "note": NOTE}, indent=2) + "\n").replace(
            "\n", os.linesep
        ).encode("utf-8")

    def expected_text(self, text, explicit_utf8):
        result = text + "\n"
        return (result if explicit_utf8 else result.replace("\n", os.linesep)).encode("utf-8")

    def test_relative_path_resolves_only_the_explicit_local_report_from_selected_source(self):
        locales = self.expected_locales()
        utf8 = self.text_flags()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            extracted, working, selected, decoy, guard = external_report_fixture(root)
            original, other = selected.read_bytes(), decoy.read_bytes()
            relative_name = working / "-Ҳолат local report.json"
            selected.rename(relative_name)
            selected = relative_name
            initial_files = sorted(p.relative_to(extracted) for p in extracted.rglob("*") if p.is_file())
            for directory in (REPO, extracted):
                try:
                    relative = os.path.relpath(selected, directory)
                except ValueError:
                    # On Windows, a separate drive cannot be addressed by
                    # a relative path. Use its absolute path instead.
                    with self.subTest(source=directory == REPO):
                        self.skipTest("source and report on different drives")
                    continue
                self.assertFalse(os.path.isabs(relative))
                self.assertEqual((directory / relative).resolve(), selected.resolve())
                for module in MODULES:
                    with self.subTest(source=directory == REPO, module=module):
                        canonical, _ = self.invoke(
                            guard, directory, working, selected, module,
                            ["report-status", str(selected)], 1, 0,
                        )
                        self.assertEqual(canonical, self.expected_json("limited"))
                        for flags in (["report-status", relative], ["report-status", "--", relative]):
                            output, _ = self.invoke(
                                guard, directory, working, selected, module, flags, 1, 0,
                            )
                            self.assertEqual(output, canonical)
                        for locale in locales:
                            with self.subTest(locale=locale):
                                output, _ = self.invoke(
                                    guard, directory, working, selected, module,
                                    ["report-status", "--locale", locale, *utf8, "--", relative], 1, 0,
                                )
                                self.assertEqual(output, self.expected_text(
                                    localized_status_text("limited", locale), bool(utf8)
                                ))
            self.assertEqual((selected.read_bytes(), decoy.read_bytes()), (original, other))
            self.assertEqual(sorted(working.iterdir()), sorted((selected, decoy)))
            self.assertEqual(
                sorted(p.relative_to(extracted) for p in extracted.rglob("*") if p.is_file()),
                initial_files,
            )

    def test_option_like_path_uses_explicit_terminator_not_a_command_option(self):
        locales = self.expected_locales()
        utf8 = self.text_flags()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            extracted, _working, _unused, _decoy, guard = external_report_fixture(root)
            # The temporary extracted source is the only location that gets
            # a source-relative dash-prefixed directory or option-like file.
            dash_folder = extracted / "-Saved reports Хатлон"
            dash_folder.mkdir()
            selected = dash_folder / "-Ҳолат local report.json"
            selected.write_bytes(b'{"status":"limited","private":"selected-private-marker"}\n')
            decoy = dash_folder / "Other untouched report.json"
            decoy.write_bytes(b'{"status":"problem","private":"decoy-private-marker"}\n')
            literal = extracted / "--version"
            literal.write_bytes(b'{"status":"healthy","private":"literal-private-marker"}\n')
            # A no-space dash-prefixed spelling exhibits the ambiguity
            # reliably. argparse may accept a token containing spaces as
            # positional today, so don't depend on that incidental behavior.
            simple_dash = extracted / "-report.json"
            simple_dash.write_bytes(b'{"status":"limited","private":"selected-private-marker"}\n')
            originals = {path: path.read_bytes() for path in (selected, decoy, literal, simple_dash)}
            initial_files = sorted(p.relative_to(extracted) for p in extracted.rglob("*") if p.is_file())
            relative = str(selected.relative_to(extracted))
            prefixed = os.path.join(".", relative)
            self.assertTrue(relative.startswith("-"))

            for module in MODULES:
                with self.subTest(module=module):
                    # A bare no-space dash-prefixed operand is ambiguous.
                    # Confirm it is rejected before opening the selected file.
                    _, error = self.invoke(
                        guard, extracted, simple_dash, simple_dash, module,
                        ["report-status", simple_dash.name], 0, 2,
                    )
                    self.assertNotIn(simple_dash.name.encode(), error)
                    result, _ = self.invoke(
                        guard, extracted, simple_dash, simple_dash, module,
                        ["report-status", "--", simple_dash.name], 1, 0,
                    )
                    self.assertEqual(result, self.expected_json("limited"))
                    # Options after -- are operands rather than options.
                    # Even with the Unicode/space filename, extra operands
                    # are rejected before reading the selected file.
                    _, error = self.invoke(
                        guard, extracted, dash_folder, selected, module,
                        ["report-status", "--", relative, "--locale", "tg"], 0, 2,
                    )
                    self.assertNotIn(relative.encode("utf-8"), error)
                    for flags in (
                        ["report-status", str(selected)],
                        ["report-status", prefixed],
                        ["report-status", "--", relative],
                    ):
                        result, _ = self.invoke(
                            guard, extracted, dash_folder, selected, module, flags, 1, 0,
                        )
                        self.assertEqual(result, self.expected_json("limited"))
                    for locale in locales:
                        with self.subTest(locale=locale):
                            result, _ = self.invoke(
                                guard, extracted, dash_folder, selected, module,
                                ["report-status", "--locale", locale, *utf8, "--", relative], 1, 0,
                            )
                            self.assertEqual(result, self.expected_text(
                                localized_status_text("limited", locale), bool(utf8),
                            ))
                    missing = str((dash_folder / "Missing private report.json").relative_to(extracted))
                    _, error = self.invoke(
                        guard, extracted, dash_folder, selected, module,
                        ["report-status", "--locale", "tg", *utf8, "--", missing], 0, 1,
                    )
                    self.assertEqual(error, self.expected_text(
                        localized_report_error("tg"), bool(utf8),
                    ))
                    # The explicit option produces the version string even
                    # if a regular file with that name exists. The audit is
                    # restricted to that exact synthetic file, not the source
                    # directory used by Python imports.
                    version, _ = self.invoke(
                        guard, extracted, literal, literal, module,
                        ["report-status", "--version"], 0, 0,
                    )
                    self.assertEqual(version, ("netscope " + __version__ + os.linesep).encode())
                    result, _ = self.invoke(
                        guard, extracted, literal, literal, module,
                        ["report-status", "--", literal.name], 1, 0,
                    )
                    self.assertEqual(result, self.expected_json("healthy"))
            for path, original in originals.items():
                self.assertEqual(path.read_bytes(), original)
            self.assertEqual(sorted(dash_folder.iterdir()), sorted((selected, decoy)))
            self.assertEqual(
                sorted(p.relative_to(extracted) for p in extracted.rglob("*") if p.is_file()),
                initial_files,
            )


if __name__ == "__main__":
    unittest.main()
