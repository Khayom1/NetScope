"""Offline checks for report output at the CLI entry point."""

import errno
import io
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from netscope import cli


class CLIReportOutputTests(unittest.TestCase):
    data = {"host": "example.test", "ok": False, "error": "Ҷавоб нест"}

    def run_report(self, report, *options, expected_exit=None):
        stdout = io.StringIO()
        stderr = io.StringIO()
        args = ["netscope", "dns", "example.test", "--output", str(report), *options]
        with (
            patch.object(sys, "argv", args),
            patch.object(cli, "dns_lookup", return_value=self.data) as lookup,
            redirect_stdout(stdout),
            redirect_stderr(stderr),
        ):
            if expected_exit is None:
                cli.main()
            else:
                with self.assertRaises(SystemExit) as exit_context:
                    cli.main()
                self.assertEqual(exit_context.exception.code, expected_exit)
        lookup.assert_called_once()
        return stdout.getvalue(), stderr.getvalue()

    def test_explicit_empty_output_is_rejected_before_diagnostics(self):
        for output_args in (["--output", ""], ["--output="]):
            with self.subTest(output_args=output_args):
                stdout = io.StringIO()
                stderr = io.StringIO()
                args = ["netscope", "dns", "example.test", "--json", *output_args]
                with (
                    patch.object(sys, "argv", args),
                    patch.object(cli, "dns_lookup", return_value=self.data) as lookup,
                    patch.object(cli, "save_report") as save,
                    redirect_stdout(stdout),
                    redirect_stderr(stderr),
                    self.assertRaises(SystemExit) as exit_context,
                ):
                    cli.main()

                self.assertEqual(exit_context.exception.code, 2)
                lookup.assert_not_called()
                save.assert_not_called()
                self.assertEqual(stdout.getvalue(), "")
                self.assertIn("provide a non-empty report path or omit --output", stderr.getvalue())

    def test_directory_style_output_is_rejected_without_writing(self):
        separators = (os.sep, os.altsep) if os.altsep else (os.sep,)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            existing = root / "existing.json"
            existing.write_bytes(b"keep this file\n")
            for ending in (*separators, *(separator + "." for separator in separators)):
                for report in (root / "missing.json", existing, root):
                    target = str(report) + ending
                    for options in (["--output", target], [f"--output={target}"]):
                        with self.subTest(options=options):
                            stdout = io.StringIO()
                            stderr = io.StringIO()
                            args = ["netscope", "dns", "example.test", "--json", *options]
                            with (
                                patch.object(sys, "argv", args),
                                patch.object(cli, "dns_lookup", return_value=self.data) as lookup,
                                redirect_stdout(stdout),
                                redirect_stderr(stderr),
                                self.assertRaises(SystemExit) as exit_context,
                            ):
                                cli.main()

                            self.assertEqual(exit_context.exception.code, 2)
                            lookup.assert_not_called()
                            self.assertEqual(stdout.getvalue(), "")
                            self.assertIn("provide a report filename, not a directory-style path",
                                          stderr.getvalue())
                            self.assertEqual(list(root.iterdir()), [existing])
                            self.assertEqual(existing.read_bytes(), b"keep this file\n")

    def test_parent_directory_marker_is_rejected_before_diagnostics(self):
        with tempfile.TemporaryDirectory() as folder:
            local = Path(folder) / "nested"
            local.mkdir()
            for target in ("..", "." + os.sep + "..", str(local) + os.sep + ".."):
                for options in (["--output", target], [f"--output={target}"]):
                    with self.subTest(options=options):
                        stdout = io.StringIO()
                        stderr = io.StringIO()
                        args = ["netscope", "dns", "fixture.test", "--json", *options]
                        with (
                            patch.object(sys, "argv", args),
                            patch.object(cli, "dns_lookup", return_value=self.data) as lookup,
                            patch.object(cli, "save_report") as save,
                            redirect_stdout(stdout),
                            redirect_stderr(stderr),
                        ):
                            with self.assertRaises(SystemExit) as exit_context:
                                cli.main()
                        self.assertEqual(exit_context.exception.code, 2)
                        lookup.assert_not_called()
                        save.assert_not_called()
                        self.assertEqual(stdout.getvalue(), "")
                        self.assertIn("provide a report filename, not a directory-style path",
                                      stderr.getvalue())

    def test_repeated_output_is_rejected_before_diagnostics_or_writes(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            first = root / "new report.json"
            second = root / "previous report.json"
            for destinations in (
                ["--output", str(first), f"--output={second}"],
                [f"--output={first}", "--output", str(second)],
                ["--output", str(second), "--output", str(second)],
            ):
                with self.subTest(destinations=destinations):
                    second.write_bytes(b"keep previous report\n")
                    stdout = io.StringIO()
                    stderr = io.StringIO()
                    args = ["netscope", "dns", "example.test", "--json", *destinations]
                    with (
                        patch.object(sys, "argv", args),
                        patch.object(cli, "dns_lookup", return_value=self.data) as lookup,
                        redirect_stdout(stdout),
                        redirect_stderr(stderr),
                        self.assertRaises(SystemExit) as exit_context,
                    ):
                        cli.main()

                    self.assertEqual(exit_context.exception.code, 2)
                    lookup.assert_not_called()
                    self.assertEqual(stdout.getvalue(), "")
                    self.assertIn("choose a single report destination", stderr.getvalue())
                    self.assertFalse(first.exists())
                    self.assertEqual(second.read_bytes(), b"keep previous report\n")

    def test_omitting_output_keeps_json_stdout_only(self):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with (
            patch.object(sys, "argv", ["netscope", "dns", "example.test", "--json"]),
            patch.object(cli, "dns_lookup", return_value=self.data) as lookup,
            patch.object(cli, "save_report") as save,
            redirect_stdout(stdout),
            redirect_stderr(stderr),
        ):
            cli.main()

        lookup.assert_called_once()
        save.assert_not_called()
        self.assertEqual(json.loads(stdout.getvalue()), self.data)
        self.assertEqual(stderr.getvalue(), "")

    def test_json_stdout_stays_parseable_when_saving_a_report(self):
        with tempfile.TemporaryDirectory() as folder:
            for extension in ("json", "txt"):
                with self.subTest(extension=extension):
                    report = Path(folder) / f"local report.{extension}"
                    stdout, stderr = self.run_report(report, "--json")

                    self.assertEqual(json.loads(stdout), self.data)
                    self.assertEqual(stderr, f"Saved report: {report}\n")
                    saved = report.read_text(encoding="utf-8")
                    if extension == "json":
                        self.assertEqual(saved, stdout)
                    else:
                        self.assertEqual(saved, "NetScope Report\n" + "=" * 40 + "\n" + stdout)

    def test_report_filename_selects_same_format_in_writer_and_cli(self):
        cases = {".json": True, "summary.JSON": True, "summary.log": False,
                 "summary": False, "summary.json.txt": False}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            direct = root / "direct"
            invoked = root / "cli"
            direct.mkdir()
            invoked.mkdir()
            for name, is_json in cases.items():
                with self.subTest(name=name):
                    cli.save_report(self.data, str(direct / name))
                    stdout, stderr = self.run_report(invoked / name, "--json")
                    self.assertEqual(json.loads(stdout), self.data)
                    self.assertEqual(stderr, f"Saved report: {invoked / name}\n")
                    prefix = "" if is_json else "NetScope Report\n" + "=" * 40 + "\n"
                    expected = (prefix + stdout).encode("utf-8")
                    self.assertEqual((invoked / name).read_bytes(), expected)
                    self.assertEqual((direct / name).read_bytes(), expected)

    def test_save_format_overrides_filename_independently_of_terminal_output(self):
        with tempfile.TemporaryDirectory() as directory:
            text_file = Path(directory) / "structured.log"
            stdout, stderr = self.run_report(text_file, "--save-format", "json")
            self.assertIn("NetScope — Network Diagnostics", stdout)
            self.assertEqual(stderr, "")
            self.assertEqual(json.loads(text_file.read_bytes()), self.data)

            json_file = Path(directory) / "readable.json"
            stdout, stderr = self.run_report(json_file, "--json", "--save-format=text")
            self.assertEqual(json.loads(stdout), self.data)
            self.assertEqual(stderr, f"Saved report: {json_file}\n")
            self.assertEqual(
                json_file.read_bytes(),
                ("NetScope Report\n" + "=" * 40 + "\n" + stdout).encode("utf-8"),
            )

    def test_markdown_export_warns_about_sharing_and_keeps_data_as_code(self):
        self.data = {**self.data, "note": "Санҷиш ````\n<label> & spaces\u2028next"}
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "for review.md"
            stdout, stderr = self.run_report(report, "--json", "--save-format", "markdown")
            self.assertEqual(json.loads(stdout), self.data)
            self.assertEqual(stderr, f"Saved report: {report}\n")
            heading, guidance, block = report.read_text(encoding="utf-8").split("\n\n", 2)
            self.assertEqual(heading, "# NetScope Report")
            self.assertIn("Review before sharing", guidance)
            self.assertIn("not redacted", guidance)
            lines = block.rstrip("\n").split("\n")
            self.assertTrue(all(line.startswith("    ") for line in lines))
            self.assertEqual(json.loads("\n".join(line[4:] for line in lines)), self.data)

    def test_save_format_without_output_is_rejected_before_diagnostics(self):
        stdout = io.StringIO()
        stderr = io.StringIO()
        args = ["netscope", "dns", "fixture.test", "--json", "--save-format=json"]
        with (
            patch.object(sys, "argv", args),
            patch.object(cli, "dns_lookup", return_value=self.data) as lookup,
            patch.object(cli, "save_report") as save,
            redirect_stdout(stdout),
            redirect_stderr(stderr),
            self.assertRaises(SystemExit) as exit_context,
        ):
            cli.main()
        self.assertEqual(exit_context.exception.code, 2)
        lookup.assert_not_called()
        save.assert_not_called()
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("--save-format requires --output PATH", stderr.getvalue())

    def test_existing_report_contents_are_replaced_in_all_save_formats(self):
        runner = """
import runpy
from unittest.mock import patch
from netscope import cli
with patch.object(cli, "dns_lookup", return_value={"host": "fixture.test", "ok": True}):
    runpy.run_module("netscope", run_name="__main__", alter_sys=True)
"""
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / "previous report"
            for save_format in ("json", "text", "markdown"):
                with self.subTest(save_format=save_format):
                    report.write_bytes(b"earlier synthetic report\n" * 100)
                    result = subprocess.run(
                        [sys.executable, "-c", runner, "dns", "fixture.test", "--json",
                         "--output", str(report), "--save-format", save_format],
                        capture_output=True, encoding="utf-8", timeout=10,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stderr, f"Saved report: {report}\n")
                    self.assertEqual(json.loads(result.stdout), {"host": "fixture.test", "ok": True})
                    saved = report.read_text(encoding="utf-8")
                    self.assertLess(len(saved), 1000)
                    self.assertNotIn("earlier synthetic report", saved)
                    if save_format == "json":
                        self.assertEqual(saved, result.stdout)
                    elif save_format == "text":
                        self.assertEqual(saved, "NetScope Report\n" + "=" * 40 + "\n" + result.stdout)
                    else:
                        _, _, block = saved.split("\n\n", 2)
                        self.assertTrue(all(line.startswith("    ") for line in block.rstrip("\n").split("\n")))
                        self.assertEqual(json.loads("\n".join(line[4:] for line in block.rstrip("\n").split("\n"))),
                                         json.loads(result.stdout))

    @unittest.skipUnless(os.name == "posix", "checks POSIX creation modes")
    def test_posix_reports_start_private_without_changing_existing_permissions(self):
        runner = """
import os
import runpy
import sys
from unittest.mock import patch
from netscope import cli

os.umask(int(sys.argv.pop(1), 8))
with patch.object(cli, "dns_lookup", return_value={"host": "fixture.test", "ok": True}):
    runpy.run_module("netscope", run_name="__main__", alter_sys=True)
"""
        expected_result = {"host": "fixture.test", "ok": True}
        with tempfile.TemporaryDirectory() as folder:
            for save_format, umask, existing_mode, expected_mode in (
                ("json", "000", None, 0o600),
                ("text", "000", None, 0o600),
                ("markdown", "000", None, 0o600),
                ("json", "277", None, 0o400),
                ("json", "000", 0o640, 0o640),
            ):
                with self.subTest(format=save_format, umask=umask, existing_mode=existing_mode):
                    report = Path(folder) / f"result-{save_format}-{umask}-{existing_mode}"
                    if existing_mode is not None:
                        report.write_text("Old report contents", encoding="utf-8")
                        report.chmod(existing_mode)
                    result = subprocess.run(
                        [sys.executable, "-c", runner, umask, "dns", "fixture.test", "--json",
                         "--output", str(report), "--save-format", save_format],
                        capture_output=True, encoding="utf-8", timeout=10,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(json.loads(result.stdout), expected_result)
                    self.assertEqual(result.stderr, f"Saved report: {report}\n")
                    self.assertEqual(stat.S_IMODE(report.stat().st_mode), expected_mode)
                    saved = report.read_text(encoding="utf-8")
                    self.assertIn("fixture.test", saved)
                    self.assertNotIn("Old report contents", saved)

    def test_saved_reports_use_lf_when_the_platform_default_is_crlf(self):
        open_file = open

        def with_crlf_default(report, *args, **kwargs):
            if kwargs.get("mode") == "w" and kwargs.get("newline") is None:
                kwargs["newline"] = "\r\n"
            return open_file(report, *args, **kwargs)

        with tempfile.TemporaryDirectory() as folder:
            for extension in ("json", "txt"):
                with self.subTest(extension=extension):
                    report = Path(folder) / f"local report.{extension}"
                    with patch.object(cli, "open", side_effect=with_crlf_default, create=True) as opens:
                        stdout, _ = self.run_report(report, "--json")
                    opens.assert_called_once()
                    prefix = "NetScope Report\n" + "=" * 40 + "\n" if extension == "txt" else ""
                    expected = (prefix + stdout).encode("utf-8")
                    self.assertEqual(report.read_bytes(), expected)

    def test_legacy_stdout_encoding_preserves_json_and_utf8_file(self):
        with tempfile.TemporaryDirectory() as folder:
            for encoding, errors in (("ascii", "strict"), ("cp1252", "replace")):
                with self.subTest(encoding=encoding, errors=errors):
                    report = Path(folder) / "diagnosis.json"
                    raw_stdout = io.BytesIO()
                    stderr = io.StringIO()
                    with io.TextIOWrapper(raw_stdout, encoding=encoding, errors=errors) as stdout:
                        args = ["netscope", "dns", "example.test", "--json", "--output", str(report)]
                        with (
                            patch.object(sys, "argv", args),
                            patch.object(cli, "dns_lookup", return_value=self.data) as lookup,
                            redirect_stdout(stdout),
                            redirect_stderr(stderr),
                        ):
                            cli.main()
                        stdout.flush()
                        terminal_json = raw_stdout.getvalue().decode(encoding)

                    lookup.assert_called_once()
                    self.assertEqual(json.loads(terminal_json), self.data)
                    self.assertIn(r"\u04b6", terminal_json)
                    self.assertEqual(stderr.getvalue(), f"Saved report: {report}\n")
                    saved_json = report.read_text(encoding="utf-8")
                    self.assertEqual(json.loads(saved_json), self.data)
                    self.assertIn("Ҷавоб нест", saved_json)

    def test_legacy_human_output_preserves_report_and_save_confirmation(self):
        with tempfile.TemporaryDirectory() as folder:
            for encoding, errors, err_text, filename in (
                ("ascii", "strict", r"\u04b6\u0430\u0432\u043e\u0431 \u043d\u0435\u0441\u0442",
                 r"\u04b7\u0430\u0432\u043e\u0431.json"),
                ("cp1252", "replace", r"\u04b6\u0430\u0432\u043e\u0431 \u043d\u0435\u0441\u0442",
                 r"\u04b7\u0430\u0432\u043e\u0431.json"),
                ("utf-8", "strict", "Ҷавоб нест", "ҷавоб.json"),
            ):
                with self.subTest(encoding=encoding, errors=errors):
                    report = Path(folder) / "ҷавоб.json"
                    raw_stdout = io.BytesIO()
                    stderr = io.StringIO()
                    with io.TextIOWrapper(raw_stdout, encoding=encoding, errors=errors) as stdout:
                        args = ["netscope", "dns", "example.test", "--output", str(report)]
                        with (
                            patch.object(sys, "argv", args),
                            patch.object(cli, "dns_lookup", return_value=self.data) as lookup,
                            redirect_stdout(stdout),
                            redirect_stderr(stderr),
                        ):
                            cli.main()
                        stdout.flush()
                        terminal_text = raw_stdout.getvalue().decode(encoding)

                    lookup.assert_called_once()
                    self.assertIn("Network Diagnostics", terminal_text)
                    self.assertIn(err_text, terminal_text)
                    self.assertIn("Saved report: ", terminal_text)
                    self.assertTrue(terminal_text.endswith(filename + "\n"))
                    self.assertEqual(stderr.getvalue(), "")
                    self.assertEqual(json.loads(report.read_text(encoding="utf-8")), self.data)

    def test_legacy_stderr_handles_save_error_after_json(self):
        stdout = io.StringIO()
        raw_stderr = io.BytesIO()
        with io.TextIOWrapper(raw_stderr, encoding="ascii", errors="strict") as stderr:
            args = ["netscope", "dns", "example.test", "--json", "--output", "report.json"]
            with (
                patch.object(sys, "argv", args),
                patch.object(cli, "dns_lookup", return_value=self.data) as lookup,
                patch.object(cli, "save_report", side_effect=OSError("Ҷавоб нест")),
                redirect_stdout(stdout),
                redirect_stderr(stderr),
                self.assertRaises(SystemExit) as exit_context,
            ):
                cli.main()
            stderr.flush()
            self.assertEqual(raw_stderr.getvalue().decode("ascii"),
                             r"Could not save report: \u04b6\u0430\u0432\u043e\u0431 "
                             r"\u043d\u0435\u0441\u0442" + "\n")

        lookup.assert_called_once()
        self.assertEqual(exit_context.exception.code, 1)
        self.assertEqual(json.loads(stdout.getvalue()), self.data)

    def test_human_output_keeps_save_confirmation_on_stdout(self):
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / "local report.json"
            stdout, stderr = self.run_report(report)

            self.assertIn("NetScope — Network Diagnostics", stdout)
            self.assertTrue(stdout.endswith(f"Saved report: {report}\n"))
            self.assertEqual(stderr, "")
            self.assertEqual(json.loads(report.read_text(encoding="utf-8")), self.data)

    def test_failed_file_save_keeps_json_stdout_and_reports_error(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            before = set(root.iterdir())
            for report in (root, root / "absent parent" / "report.json"):
                with self.subTest(report=report):
                    stdout, stderr = self.run_report(report, "--json", expected_exit=1)

                    self.assertEqual(json.loads(stdout), self.data)
                    self.assertTrue(stderr.startswith("Could not save report: "))
                    self.assertEqual(len(stderr.splitlines()), 1)
                    self.assertNotIn("Traceback", stderr)
                    self.assertNotIn("Saved report:", stderr)
                    self.assertEqual(set(root.iterdir()), before)

    def test_missing_output_folder_explains_the_next_step_without_losing_json(self):
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory) / "reports not yet created"
            report = parent / "local.json"
            stdout, stderr = self.run_report(report, "--json", expected_exit=1)
            self.assertEqual(json.loads(stdout), self.data)
            self.assertIn("Use a report path in an existing folder.", stderr)
            self.assertEqual(len(stderr.splitlines()), 1)
            self.assertFalse(parent.exists())

    def test_non_directory_parent_gets_the_same_output_folder_hint(self):
        with (
            patch.object(cli, "save_report", side_effect=NotADirectoryError("not a directory")),
            tempfile.TemporaryDirectory() as directory,
        ):
            report = Path(directory) / "local.json"
            stdout, stderr = self.run_report(report, "--json", expected_exit=1)
            self.assertEqual(json.loads(stdout), self.data)
            self.assertIn("Use a report path in an existing folder.", stderr)
            self.assertFalse(report.exists())

    def test_unresolvable_home_keeps_json_and_suggests_a_full_path(self):
        report = "~missing-home/net-report.json"
        with (
            patch.object(Path, "expanduser", side_effect=RuntimeError("home unavailable")),
            patch.object(cli, "open", create=True) as opens,
        ):
            stdout, stderr = self.run_report(report, "--json", expected_exit=1)

        opens.assert_not_called()
        self.assertEqual(json.loads(stdout), self.data)
        self.assertEqual(stderr, "Could not save report: use a full path; the home directory "
                                 "in --output could not be resolved.\n")

    def test_home_prefix_still_expands_to_the_local_report(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch.dict("os.environ", {"HOME": folder, "USERPROFILE": folder}):
                stdout, stderr = self.run_report("~/local report.json", "--json")
            self.assertEqual(json.loads(stdout), self.data)
            self.assertEqual(stderr, "Saved report: ~/local report.json\n")
            self.assertEqual((Path(folder) / "local report.json").read_text(encoding="utf-8"), stdout)

    def test_permission_error_keeps_human_report_without_confirming_save(self):
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / "local report.json"
            denied = PermissionError(errno.EACCES, "Permission denied", str(report))
            with patch.object(cli.os, "open", side_effect=denied):
                stdout, stderr = self.run_report(report, expected_exit=1)

            self.assertIn("NetScope — Network Diagnostics", stdout)
            self.assertNotIn("Saved report:", stdout + stderr)
            self.assertEqual(stderr, f"Could not save report: {denied}\n")
            self.assertFalse(report.exists())
