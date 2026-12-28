"""Exercise the Bash test runner without installing another Python."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


BASH = shutil.which("bash")
DIRNAME = shutil.which("dirname")
REPO = Path(__file__).resolve().parents[1]
RUNNER = REPO / "scripts" / "test.sh"
SUPPORTED = (os.name == "posix" and BASH and DIRNAME
             and not any(char.isspace() for char in BASH))


@unittest.skipUnless(SUPPORTED, "requires POSIX Bash and dirname")
class BashTestRunnerTests(unittest.TestCase):
    def run_fixture(self, launches, *, copied_source=False):
        with tempfile.TemporaryDirectory(prefix="netscope test runner ") as temp:
            outside = Path(temp)
            expected_root = REPO
            runner = RUNNER
            if copied_source:
                expected_root = outside / "NetScope source — Озмоиш"
                runner = expected_root / "scripts" / "test.sh"
                runner.parent.mkdir(parents=True)
                shutil.copyfile(RUNNER, runner)
            bin_dir = outside / "bin"
            bin_dir.mkdir()
            (bin_dir / "dirname").symlink_to(DIRNAME)
            log = outside / "commands"
            for name, (version_status, compile_status, *unit_statuses) in launches.items():
                unit_status = unit_statuses[0] if unit_statuses else 0
                launcher = bin_dir / name
                launcher.write_text(
                    f"#!{BASH}\n"
                    'printf "%s|%s|%s\\n" "${0##*/}" "$PWD" "$*" >> "$NETSCOPE_TEST_LOG"\n'
                    f'if [[ "$1" = "-c" ]]; then exit {version_status}; fi\n'
                    f'if [[ "$2" = "compileall" ]]; then exit {compile_status}; fi\n'
                    f'if [[ "$2" = "unittest" ]]; then exit {unit_status}; fi\n'
                    'exit 88\n',
                    encoding="utf-8",
                )
                launcher.chmod(0o755)
            env = os.environ.copy()
            env.pop("BASH_ENV", None)
            env.update(PATH=str(bin_dir), NETSCOPE_TEST_LOG=str(log), CDPATH=str(outside))
            result = subprocess.run(
                [BASH, str(runner)], cwd=outside, env=env, text=True,
                capture_output=True, timeout=15, check=False,
            )
            commands = [line.split("|", 2) for line in log.read_text().splitlines()] if log.exists() else []
            self.assertTrue(all(Path(directory).resolve() == expected_root for _, directory, _ in commands))
            return result, [(name, command) for name, _, command in commands]

    def test_supported_python3_is_preferred_and_runs_both_stages(self):
        result, calls = self.run_fixture({"python3": (0, 0), "python": (0, 0)})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertIn("All local checks passed.", result.stdout)
        self.assertEqual([name for name, _ in calls], ["python3"] * 3)
        self.assertEqual(calls[1:], [("python3", "-m compileall -q netscope tests"),
                                     ("python3", "-m unittest discover -s tests -v")])

    def test_unsupported_python3_falls_back_to_supported_python(self):
        result, calls = self.run_fixture({"python3": (1, 0), "python": (0, 0)})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([name for name, _ in calls], ["python3", "python", "python", "python"])
        self.assertEqual(calls[2:], [("python", "-m compileall -q netscope tests"),
                                     ("python", "-m unittest discover -s tests -v")])

    def test_no_supported_python_is_explained_without_running_checks(self):
        for launches in ({}, {"python3": (1, 0), "python": (1, 0)}):
            with self.subTest(launches=launches):
                result, calls = self.run_fixture(launches)
                self.assertEqual(result.returncode, 1)
                self.assertIn("Python 3.10 or newer is required", result.stderr)
                self.assertEqual(result.stdout, "")
                self.assertTrue(all(command.startswith("-c ") for _, command in calls))

    def test_compile_failure_is_returned_and_unit_tests_do_not_run(self):
        result, calls = self.run_fixture({"python3": (0, 7)})
        self.assertEqual(result.returncode, 7)
        self.assertNotIn("All local checks passed.", result.stdout)
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[1], ("python3", "-m compileall -q netscope tests"))

    def test_unit_failure_is_returned_without_false_success(self):
        result, calls = self.run_fixture({"python3": (0, 0, 9), "python": (0, 0)})
        self.assertEqual(result.returncode, 9)
        self.assertNotIn("All local checks passed.", result.stdout)
        self.assertEqual([name for name, _ in calls], ["python3"] * 3)
        self.assertEqual(calls[2], ("python3", "-m unittest discover -s tests -v"))

    def test_source_path_with_spaces_and_unicode_from_different_working_directory(self):
        result, calls = self.run_fixture({"python3": (0, 0)}, copied_source=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertIn("All local checks passed.", result.stdout)
        self.assertEqual([name for name, _ in calls], ["python3"] * 3)
        self.assertEqual(calls[1:], [("python3", "-m compileall -q netscope tests"),
                                     ("python3", "-m unittest discover -s tests -v")])
