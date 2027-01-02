"""Offline local-file and CLI checks for status-only sharing of saved reports."""

import io
import json
import os
import runpy
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from netscope.local_report_status import MAX_LOCAL_REPORT_BYTES, status_from_local_report


NOTE = "Status only; not a full diagnostic report or a security assessment."
PRIVATE = (
    "private-host-fixture.invalid",
    "192.0.2.65",
    "2001:db8::65",
    "private-ping-fixture",
    "private-error-fixture",
    "private-file-fixture",
    "private-finding-fixture",
)


def fixture(status):
    return {
        "status": status,
        "host": PRIVATE[0],
        "checks": {
            "dns": {"addresses": [PRIVATE[1], PRIVATE[2]]},
            "ping": {"output": PRIVATE[3], "error": PRIVATE[4]},
        },
        "findings": [{"title": PRIVATE[6], "why": PRIVATE[0], "action": PRIVATE[4]}],
        "path": PRIVATE[5],
        "note": "Маълумоти махфӣ",
    }


def expected(status):
    return json.dumps({"status": status, "note": NOTE}, indent=2) + "\n"


class LocalReportStatusTests(unittest.TestCase):
    def assert_private_absent(self, text):
        for value in PRIVATE:
            self.assertNotIn(value, text)
        self.assertNotIn("Маълумоти махфӣ", text)

    def cli(self, *args, module="netscope"):
        return subprocess.run(
            [sys.executable, "-m", module, "report-status", *map(str, args)],
            capture_output=True, text=True, check=False, timeout=10,
        )

    def test_both_real_launchers_emit_fixed_json_without_editing_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / ("Маълумот " + PRIVATE[5] + ".json")
            for source, label in (("healthy", "healthy"), ("limited", "limited"),
                                  ("problem", "problem"), (PRIVATE[0], "unavailable"),
                                  (None, "unavailable"), ([], "unavailable"),
                                  (True, "unavailable"), (0, "unavailable"),
                                  ("HEALTHY", "unavailable"), (" healthy ", "unavailable"),
                                  ("healthy\n", "unavailable"), ("healthy\u200b", "unavailable"),
                                  ("he\u0430lthy", "unavailable"), ("Дастрас", "unavailable"),
                                  ({"hidden": PRIVATE[4]}, "unavailable")):
                with self.subTest(source=source):
                    raw = json.dumps(fixture(source), ensure_ascii=False).encode("utf-8")
                    path.write_bytes(raw)
                    for module in ("netscope", "netscope.cli"):
                        result = self.cli(path, module=module)
                        self.assertEqual(result.returncode, 0, result.stderr)
                        self.assertEqual(result.stdout, expected(label))
                        self.assertEqual(result.stderr, "")
                        self.assert_private_absent(result.stdout + result.stderr)
                        self.assertEqual(path.read_bytes(), raw)
                        self.assertEqual(list(Path(folder).iterdir()), [path])

    def test_existing_mocked_cli_saved_report_can_be_shared_without_another_check(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "ordinary-report.json"
            data = fixture("problem")
            stdout, stderr = io.StringIO(), io.StringIO()
            with (
                patch.object(sys, "argv", ["netscope", "diagnose", PRIVATE[0],
                             "--json", "--output", str(path)]),
                patch("netscope.smart.diagnose", return_value=data) as diagnose,
                redirect_stdout(stdout), redirect_stderr(stderr),
            ):
                runpy.run_module("netscope", run_name="__main__", alter_sys=True)
            diagnose.assert_called_once()
            raw = path.read_bytes()
            self.assertEqual(json.loads(raw), data)
            result = self.cli(path)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, expected("problem"))
            self.assertEqual(path.read_bytes(), raw)
            self.assertEqual(result.stderr, "")
            self.assert_private_absent(result.stdout)

    def test_missing_status_is_unavailable_not_inferred_from_checks(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "no-status.json"
            data = fixture("healthy")
            del data["status"]
            data["checks"]["dns"]["ok"] = True
            path.write_text(json.dumps(data), encoding="utf-8")
            self.assertEqual(status_from_local_report(str(path)),
                             {"status": "unavailable", "note": NOTE})

    def test_offline_entry_never_dispatches_existing_diagnostics_or_save(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "report.json"
            path.write_text(json.dumps(fixture("healthy")), encoding="utf-8")
            stdout, stderr = io.StringIO(), io.StringIO()
            with (
                patch.object(sys, "argv", ["netscope", "report-status", str(path)]),
                patch("netscope.smart.diagnose") as diagnose,
                patch("netscope.cli.build_report") as summary,
                patch("netscope.cli.dns_lookup") as dns,
                patch("netscope.cli.check_port") as port,
                patch("netscope.cli.ping_host") as ping,
                patch("netscope.cli.traceroute_host") as trace,
                patch("netscope.cli.ipv6_check") as ipv6,
                patch("netscope.cli.save_report") as save,
                redirect_stdout(stdout), redirect_stderr(stderr),
            ):
                runpy.run_module("netscope", run_name="__main__", alter_sys=True)
            for function in (diagnose, summary, dns, port, ping, trace, ipv6, save):
                function.assert_not_called()
            self.assertEqual(stdout.getvalue(), expected("healthy"))
            self.assertEqual(stderr.getvalue(), "")

    def test_invalid_json_non_utf8_ambiguous_and_non_object_are_generic(self):
        raws = (
            b"",
            b"{",
            b'{"status":"healthy","note":"\xff"}',
            b'{"status":"healthy","status":"problem"}',
            # Escaped equivalent keys and nested duplicates are also ambiguous.
            b'{"status":"healthy","st\\u0061tus":"problem"}',
            b'{"status":"healthy","metadata":{"fixture":1,"fixture":2}}',
            b'{"status":"healthy","some":NaN}',
            b'{"status":"healthy","some":Infinity}',
            b'["healthy"]',
            b'"healthy"',
        )
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / (PRIVATE[5] + ".json")
            for raw in raws:
                with self.subTest(raw=raw[:50]):
                    path.write_bytes(raw)
                    result = self.cli(path)
                    self.assertEqual(result.returncode, 1)
                    self.assertEqual(result.stdout, "")
                    self.assertIn("Could not read a local JSON report", result.stderr)
                    self.assert_private_absent(result.stderr)
                    self.assertEqual(path.read_bytes(), raw)

    def test_optional_single_utf8_bom_preserves_local_input_and_validation(self):
        bom = b"\xef\xbb\xbf"
        canonical = json.dumps(fixture("healthy"), ensure_ascii=False).encode("utf-8")
        boundary = b'{"status":"healthy"}'
        boundary += b" " * (MAX_LOCAL_REPORT_BYTES - len(bom) - len(boundary))
        accepted = (bom + canonical, bom + boundary)
        rejected = (
            bom + bom + canonical,
            bom + b'{"status":"healthy","status":"problem"}',
            bom + b'{"status":"healthy","other":NaN}',
            bom + b'{"status":"healthy","other":"\xff"}',
            bom + boundary + b" ",
            b" " + bom + canonical,
        )
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / (PRIVATE[5] + ".json")
            for raw in accepted + rejected:
                with self.subTest(prefix=raw[:32], size=len(raw)):
                    path.write_bytes(raw)
                    before = path.stat().st_mtime_ns
                    for module in ("netscope", "netscope.cli"):
                        result = self.cli(path, module=module)
                        if raw in accepted:
                            self.assertEqual(result.returncode, 0, result.stderr)
                            self.assertEqual(result.stdout, expected("healthy"))
                            self.assertEqual(result.stderr, "")
                        else:
                            self.assertEqual(result.returncode, 1, result.stderr)
                            self.assertEqual(result.stdout, "")
                            self.assertIn("Could not read a local JSON report", result.stderr)
                        self.assert_private_absent(result.stdout + result.stderr)
                        self.assertEqual(path.read_bytes(), raw)
                        self.assertEqual(path.stat().st_mtime_ns, before)
                        self.assertEqual(list(Path(folder).iterdir()), [path])

    def test_standard_json_whitespace_and_escaped_members_preserve_recorded_status(self):
        # Ordinary editors may use CRLF/indentation, and encoders may escape
        # even ASCII members. These are the same JSON value, not new statuses.
        accepted = (
            b' \r\n\t { "status" : "limited" } \r\n',
            b'{"st\\u0061tus":"lim\\u0069ted","note":"\\u0421\\u0430\\u043b\\u043e\\u043c"}',
            b'{"metadata":{"status":"healthy"},"status":"limited"}',
        )
        rejected = (
            b'{"status":"limited"} {"status":"healthy"}',
            b'{"status":"limited"}\x00',
            b'{"status":"limited",}',
        )
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / (PRIVATE[5] + ".json")
            for raw in accepted + rejected:
                with self.subTest(raw=raw):
                    path.write_bytes(raw)
                    for module in ("netscope", "netscope.cli"):
                        result = self.cli(path, module=module)
                        if raw in accepted:
                            self.assertEqual(result.returncode, 0, result.stderr)
                            self.assertEqual(result.stdout, expected("limited"))
                            self.assertEqual(result.stderr, "")
                        else:
                            self.assertEqual(result.returncode, 1)
                            self.assertEqual(result.stdout, "")
                            self.assertIn("Could not read a local JSON report", result.stderr)
                        self.assert_private_absent(result.stdout + result.stderr)
                        self.assertEqual(path.read_bytes(), raw)
                        self.assertEqual(list(Path(folder).iterdir()), [path])

    def test_permission_or_parser_failure_never_echoes_exception_or_path(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / (PRIVATE[5] + ".json")
            path.write_text(json.dumps(fixture("limited")), encoding="utf-8")
            for target, failure in (
                ("netscope.local_report_status.os.open", PermissionError(PRIVATE[4])),
                ("netscope.local_report_status.json.loads", RecursionError(PRIVATE[4])),
            ):
                with self.subTest(target=target):
                    stdout, stderr = io.StringIO(), io.StringIO()
                    with (
                        patch.object(sys, "argv", ["netscope", "report-status", str(path)]),
                        patch(target, side_effect=failure),
                        redirect_stdout(stdout), redirect_stderr(stderr),
                        self.assertRaises(SystemExit) as context,
                    ):
                        runpy.run_module("netscope", run_name="__main__", alter_sys=True)
                    self.assertEqual(context.exception.code, 1)
                    self.assertEqual(stdout.getvalue(), "")
                    self.assertIn("Could not read a local JSON report", stderr.getvalue())
                    self.assert_private_absent(stderr.getvalue())

    def test_exact_size_limit_allowed_one_extra_byte_rejected_before_open(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / (PRIVATE[5] + ".json")
            payload = b'{"status":"healthy"}'
            raw = payload + b" " * (MAX_LOCAL_REPORT_BYTES - len(payload))
            path.write_bytes(raw)
            result = self.cli(path)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, expected("healthy"))
            path.write_bytes(raw + b" ")
            with patch("netscope.local_report_status.os.open") as opened:
                with self.assertRaises(ValueError):
                    status_from_local_report(str(path))
            opened.assert_not_called()
            result = self.cli(path)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, "")
            self.assert_private_absent(result.stderr)

    def test_url_and_direct_network_share_names_never_access_filesystem(self):
        for filename in (
            "https://" + PRIVATE[0] + "/report.json",
            "file:///private-file-fixture.json",
            "//" + PRIVATE[0] + "/report.json",
            "\\\\" + PRIVATE[0] + "\\share\\report.json",
        ):
            with self.subTest(filename=filename):
                with patch("netscope.local_report_status.os.lstat") as inspect:
                    with self.assertRaises(ValueError):
                        status_from_local_report(filename)
                inspect.assert_not_called()
                result = self.cli(filename)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, "")
                self.assert_private_absent(result.stderr)

    def test_directory_and_missing_file_are_not_opened_or_echoed(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / PRIVATE[5]
            directory.mkdir()
            missing = root / (PRIVATE[5] + ".json")
            for path in (directory, missing):
                with self.subTest(path=path):
                    with patch("netscope.local_report_status.os.open") as opened:
                        with self.assertRaises((OSError, ValueError)):
                            status_from_local_report(str(path))
                    opened.assert_not_called()
                    result = self.cli(path)
                    self.assertEqual(result.returncode, 1)
                    self.assertEqual(result.stdout, "")
                    self.assert_private_absent(result.stderr)

    def test_symlink_is_rejected_without_opening(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "report.json"
            source.write_text(json.dumps(fixture("limited")), encoding="utf-8")
            link = root / (PRIVATE[5] + ".json")
            try:
                link.symlink_to(source)
            except (OSError, NotImplementedError):
                self.skipTest("symlink creation is unavailable on this platform")
            with patch("netscope.local_report_status.os.open") as opened:
                with self.assertRaises(ValueError):
                    status_from_local_report(str(link))
            opened.assert_not_called()
            result = self.cli(link)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, "")
            self.assert_private_absent(result.stderr)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "FIFO creation is unavailable")
    def test_fifo_is_rejected_without_opening(self):
        with tempfile.TemporaryDirectory() as folder:
            fifo = Path(folder) / PRIVATE[5]
            os.mkfifo(fifo)
            with patch("netscope.local_report_status.os.open") as opened:
                with self.assertRaises(ValueError):
                    status_from_local_report(str(fifo))
            opened.assert_not_called()
            result = self.cli(fifo)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, "")
            self.assert_private_absent(result.stderr)

    def test_wrong_number_or_extra_report_arguments_are_safe_usage_errors(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / (PRIVATE[5] + ".json")
            path.write_text(json.dumps(fixture("healthy")), encoding="utf-8")
            for args in ((), (path, path), (path, "--output", path),
                         ("--" + PRIVATE[5], path)):
                with self.subTest(args=args):
                    result = self.cli(*args)
                    self.assertEqual(result.returncode, 2)
                    self.assertEqual(result.stdout, "")
                    self.assert_private_absent(result.stderr)

    def test_offline_help_and_version_need_no_selected_file(self):
        for module in ("netscope", "netscope.cli"):
            with self.subTest(module=module):
                help_result = self.cli("--help", module=module)
                self.assertEqual(help_result.returncode, 0, help_result.stderr)
                self.assertIn("report-status", help_result.stdout)
                self.assertIn("FILE", help_result.stdout)
                version = self.cli("--version", module=module)
                self.assertEqual(version.returncode, 0, version.stderr)
                self.assertTrue(version.stdout.startswith("netscope "))


if __name__ == "__main__":
    unittest.main()
