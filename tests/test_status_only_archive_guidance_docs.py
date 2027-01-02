"""Static contract for incomplete status-only source extraction guidance.

The actual CLI archive and mock-adapter checks live in the two separately
documented preflight test modules; this test neither runs nor contacts them.
"""
import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUIDANCE = "Status-only report files are incomplete. Re-extract the complete NetScope source."


def prose(name):
    return " ".join((ROOT / name).read_text(encoding="utf-8").split())


class StatusOnlyArchiveGuidanceDocsTests(unittest.TestCase):
    def test_install_and_readme_document_the_fixed_repair_and_no_dispatch_scope(self):
        source = ast.parse((ROOT / "netscope/cli.py").read_text(encoding="utf-8"))
        matching = [node for node in ast.walk(source) if isinstance(node, ast.Constant)
                    and node.value == GUIDANCE]
        self.assertEqual(len(matching), 2, "both status-only CLI paths use this exact guidance")
        for name in ("INSTALL.txt", "README.md"):
            with self.subTest(name=name):
                text = prose(name)
                self.assertIn(GUIDANCE, text)
                self.assertIn("`report-status` has not opened the selected report", text)
                self.assertIn("`diagnose --status-only` has not started the diagnosis", text)
                self.assertIn("before retrying", text)

    def test_offline_guide_smoke_and_bom_recommendations_are_preserved(self):
        install = prose("INSTALL.txt")
        readme = prose("README.md")
        self.assertIn("python -m netscope.cli guide --locale en", install)
        self.assertIn("Version and help check the launcher, not the completeness of every module or asset", install)
        self.assertIn("python -m netscope guide", readme)
        self.assertIn("UTF-8 without a BOM for compatibility with older revisions", install)
        for name in ("INSTALL.txt", "README.md", "TESTING.md"):
            with self.subTest(name=name):
                text = prose(name)
                self.assertIn("UTF-8 with or without one leading BOM", text)
                self.assertIn("UTF-16", text)

    def test_testing_guide_names_the_distinct_regressions_and_their_limits(self):
        text = prose("TESTING.md")
        for name in ("test_report_status_missing_modules.py", "test_source_archive_status_only_preflight.py"):
            self.assertTrue((ROOT / "tests" / name).is_file())
            self.assertIn(name, text)
        for phrase in ("missing or empty status-only modules",
                       "invalid arguments before optional imports",
                       "no selected-file access", "mocked DNS, TCP, HTTPS and ping adapters",
                       "No actual network diagnosis"):
            self.assertIn(phrase, text)


if __name__ == "__main__":
    unittest.main()
