"""Keep the documented request boundary distinct from adapter behavior."""
import unittest
from pathlib import Path


class HttpsRedirectDocsTests(unittest.TestCase):
    def test_readme_explains_initial_method_and_reported_status(self):
        readme = (Path(__file__).resolve().parents[1] / "README.md").read_text("utf-8")
        section = " ".join(readme.split("## How the diagnosis works", 1)[1]
                           .split("## Reports and evidence", 1)[0].split())
        for phrase in (
            "initial HEAD request to Python's URL opener",
            "default redirect handling may issue further requests, including GET",
            "recorded HTTP status is the response delivered by the adapter",
            "not necessarily the original address's response",
            "NetScope adds no custom retry or redirect loop",
        ):
            self.assertIn(phrase, section)

    def test_report_guide_limits_method_status_and_retry_inferences(self):
        guide = (Path(__file__).resolve().parents[1] / "docs/report-workflow.md").read_text("utf-8")
        http = " ".join(guide.split("### HTTP and local-service caveats", 1)[1]
                        .split("### Read a usable final HTTP status", 1)[0].split())
        for phrase in (
            "initial HEAD request to Python's `urllib` opener",
            "default redirect handling may follow a redirect with a GET request",
            "a redirected request may reach another destination",
            "NetScope does not add a custom retry or redirect loop",
            "recorded status is the response delivered by the adapter, not necessarily the initial response",
            "The report does not contain per-request methods, redirect history, or the number of wire requests",
            "recorded response after a redirect may belong to GET",
            "only when the adapter reports that redirect as the recorded outcome",
            "The URL opener's existing redirect handling is separate from this",
        ):
            self.assertIn(phrase, http)
        normalized = " ".join(guide.split())
        self.assertNotIn("same single HEAD request", normalized)
        self.assertNotIn("HTTP 405 means the resource refused the existing HEAD request", normalized)
        self.assertIn("not disable verification or add its own retry", normalized)
        self.assertIn("initial checks refer to different targets", normalized)
        self.assertIn("Later requests from the URL opener's redirect handling can reach another destination", normalized)
