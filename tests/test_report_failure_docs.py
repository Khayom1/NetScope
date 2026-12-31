"""Keep native-command and unknown-status guidance precise without live checks."""
import json
import unittest
from unittest.mock import patch
from pathlib import Path
from netscope.report_presentation import status_only_report
from netscope.cli import traceroute_host

ROOT = Path(__file__).resolve().parents[1]


class ReportFailureDocsTests(unittest.TestCase):
    def test_report_reference_distinguishes_local_launch_failure(self):
        text = (ROOT / "docs/report-workflow.md").read_text(encoding="utf-8")
        for label in ("route trace command no longer available", "route trace command permission denied",
                      "route trace command could not be started"):
            self.assertIn(f"`{label}`", text)
        self.assertIn("without hop output", text)
        self.assertIn("no automatic\nsecond attempt or fabricated route measurement", text)
        self.assertIn("Older revisions can\ninclude native exception details", text)

    def test_missing_status_uses_existing_fixed_unavailable_summary(self):
        text = (ROOT / "docs/report-workflow.md").read_text(encoding="utf-8")
        self.assertIn("**Recorded status unavailable**", text)
        self.assertIn("`unavailable`, not `limited`", text)
        self.assertIn("not a fourth\nnetwork diagnosis outcome", text)
        for value in (None, "", "private-fixture", 17, [], {}):
            with self.subTest(value=value):
                original = {"status": value, "host": "private-fixture", "checks": {"dns": {"ok": True}}}
                summary = status_only_report(original)
                self.assertEqual(summary["status"], "unavailable")
                self.assertNotIn("private-fixture", json.dumps(summary))
        self.assertEqual(status_only_report({})["status"], "unavailable")
        for value in ("healthy", "limited", "problem"):
            self.assertEqual(status_only_report({"status": value})["status"], value)


    def test_missing_route_command_docs_distinguish_platform_setup(self):
        text = (ROOT / "docs/report-workflow.md").read_text(encoding="utf-8")
        self.assertIn("checking installation and PATH for your platform", text)
        self.assertIn("not universal desktop advice", text)
        for system in ("Linux", "Darwin", "Windows"):
            with self.subTest(system=system), patch(
                "netscope.cli.platform.system", return_value=system
            ), patch("netscope.cli.shutil.which", return_value=None) as which, patch(
                "netscope.cli.subprocess.run"
            ) as run:
                report = traceroute_host("fixture.invalid")
                command = "tracert" if system == "Windows" else "traceroute"
                which.assert_called_once_with(command)
                run.assert_not_called()
                self.assertFalse(report["ok"])
                self.assertNotIn("output", report)
                self.assertIn(command, report["error"])

    def test_individual_card_guidance_does_not_treat_missing_as_false(self):
        text = (ROOT / "docs/report-workflow.md").read_text(encoding="utf-8")
        for field in ("checks.dns.ok", "checks.tcp_443.open", "checks.https.ok"):
            self.assertIn(f"`{field}`", text)
        self.assertIn("literal JSON `true` or `false`, respectively", text)
        self.assertIn("not evidence of a failed or successful check", text)
        self.assertIn("does not rewrite the JSON or recompute", text)
        self.assertIn("Ping still uses its existing packet-loss and reply guidance", text)

    def test_unavailable_card_and_empty_findings_do_not_invent_report_status(self):
        text = (ROOT / "docs/report-workflow.md").read_text(encoding="utf-8")
        section = text.split("### Individual check cards: recorded failure versus missing evidence")[1].split(
            "### HTTP and local-service caveats")[0]
        self.assertIn("**Result unavailable**", section)
        self.assertIn("Older interfaces may use **Recorded status unavailable**", section)
        self.assertIn("The headline stays unavailable", section)
        self.assertIn("No recorded findings is not a claim of a healthy connection", text)
        original = {"status": "unknown-fixture", "checks": {
            "dns": {"ok": True}, "tcp_443": {"open": False}
        }, "findings": []}
        before = json.dumps(original, sort_keys=True)
        self.assertEqual(status_only_report(original)["status"], "unavailable")
        self.assertIs(original["checks"]["dns"]["ok"], True)
        self.assertIs(original["checks"]["tcp_443"]["open"], False)
        self.assertNotIn("https", original["checks"])
        self.assertEqual(original["findings"], [])
        self.assertEqual(json.dumps(original, sort_keys=True), before)

    def test_timing_unit_guidance_retains_valid_supported_examples(self):
        from netscope.cli import parse_ping_output
        text = (ROOT / "docs/report-workflow.md").read_text(encoding="utf-8")
        self.assertIn("round-trip min/avg/max = 1/2/3 ms", text)
        self.assertIn("round-trip min/avg/max = 1/2/3e9 ms", text)
        self.assertIn("Older parsers may accept a partial number or suffix", text)
        self.assertIn("not\nconverted to another unit", text)
        self.assertEqual(parse_ping_output("round-trip min/avg/max = 1/2/3 ms"),
                         {"min_ms": 1.0, "avg_ms": 2.0, "max_ms": 3.0})
        self.assertEqual(parse_ping_output("25% packet loss"), {"packet_loss_percent": 25.0})

    def test_total_and_partial_loss_guidance_preserves_original_measurements(self):
        from netscope.cli import parse_ping_output
        text = (ROOT / "docs/report-workflow.md").read_text(encoding="utf-8")
        self.assertIn("no\nsuccessful replies to time", text)
        self.assertIn("omits contradictory reply RTT fields", text)
        self.assertIn("Older revisions\nmay still show both", text)
        self.assertIn("below 0.01% as less than 0.01%", text)
        self.assertIn("above 99.99% as greater than 99.99%", text)
        self.assertIn("numeric JSON field is not\nrounded by the Web card", text)
        for raw in ("0.00001", "99.99999", "25.125"):
            with self.subTest(loss=raw):
                self.assertEqual(
                    parse_ping_output(f"{raw}% packet loss"),
                    {"packet_loss_percent": float(raw)},
                )
        self.assertEqual(parse_ping_output("100% packet loss"),
                         {"packet_loss_percent": 100.0})

    def test_loss_token_guidance_preserves_native_supported_decimal_examples(self):
        from netscope.cli import parse_ping_output
        text = (ROOT / "docs/report-workflow.md").read_text(encoding="utf-8")
        self.assertIn("`1e2% packet loss` is not 2%", text)
        self.assertIn("`12,5% packet loss` is not 5%", text)
        self.assertIn("loss field absent rather than\nextracting a numeric suffix", text)
        self.assertIn("not a promise\nthat every native terminal language is parsed", text)
        for summary, loss in (("25.5% packet loss", 25.5), ("(25% loss)", 25.0)):
            with self.subTest(summary=summary):
                self.assertEqual(parse_ping_output(summary),
                                 {"packet_loss_percent": loss})

    def test_documented_coherent_native_timing_examples_match_parser(self):
        from netscope.cli import parse_ping_output
        import re

        text = (ROOT / "docs/report-workflow.md").read_text(encoding="utf-8")
        section = text.split("### Read only a coherent native timing group")[1]
        section = section.split("If native ping output cannot be decoded")[0]
        self.assertIn("finite fourth number", section)
        self.assertIn("comma-separated group, not a combination of separate lines", section)
        self.assertIn("Older revisions may extract", section)
        self.assertIn("not a live measurement", section)
        examples = re.findall(r"^\| `([^`]+)` \|", section, re.MULTILINE)
        self.assertEqual(len(examples), 4)
        for sample in examples:
            with self.subTest(summary=sample):
                self.assertEqual(parse_ping_output(sample),
                                 {"min_ms": 1.0, "avg_ms": 2.0, "max_ms": 3.0})
                self.assertEqual(parse_ping_output("25% packet loss\n" + sample),
                                 {"packet_loss_percent": 25.0,
                                  "min_ms": 1.0, "avg_ms": 2.0, "max_ms": 3.0})

    def test_native_exit_and_recorded_summary_are_documented_separately(self):
        from netscope.cli import parse_ping_output
        text = (ROOT / "docs/report-workflow.md").read_text(encoding="utf-8")
        section = text.split("### Separate a native command error from its recorded measurements")[1]
        section = section.split("The Web ping card")[0]
        self.assertIn("nonzero exit code", section)
        self.assertIn("missing loss must not be read as 0%", section)
        self.assertIn("DNS/TCP/HTTPS diagnosis headline is\nunchanged", section)
        for native, expected in (
            ("100% packet loss", {"packet_loss_percent": 100.0}),
            ("25% packet loss", {"packet_loss_percent": 25.0}),
            ("0% packet loss", {"packet_loss_percent": 0.0}),
            ("rtt min/avg/max/mdev = 100/175/250/75 ms",
             {"min_ms": 100.0, "avg_ms": 175.0, "max_ms": 250.0}),
        ):
            with self.subTest(native=native):
                self.assertIn(f"`{native}`", section)
                self.assertEqual(parse_ping_output(native), expected)
        self.assertEqual(parse_ping_output("synthetic native error"), {})

    def test_ipv6_documentation_distinguishes_dns_and_tcp_observations(self):
        from netscope.cli import ipv6_check
        text = (ROOT / "docs/report-workflow.md").read_text(encoding="utf-8")
        section = text.split("### Read a standalone IPv6 result")[1].split("### Browser report handling")[0]
        for phrase in (
            "IPv6 TCP connection timed out",
            "IPv6 TCP connection failed",
            "IPv6 DNS lookup failed without an error description",
            "does not establish that no IPv6 DNS records exist",
            "not every address or the cause of the entire failure",
        ):
            self.assertIn(phrase, section.replace("\n", " "))
        with patch("netscope.cli.dns_lookup", return_value={"ok": False, "error": "fixture DNS failure"}), \
             patch("netscope.cli.socket.create_connection") as connection:
            result = ipv6_check("fixture.test")
            connection.assert_not_called()
            self.assertEqual(result["dns_error"], "fixture DNS failure")
            self.assertFalse(result["dns_available"])
        with patch("netscope.cli.dns_lookup", return_value={
            "ok": True, "addresses": ["2001:db8::1", "2001:db8::2"],
        }), patch("netscope.cli.socket.create_connection",
                  side_effect=[OSError("fixture first"), OSError("fixture last")]) as connection:
            result = ipv6_check("fixture.test")
            self.assertEqual(connection.call_count, 2)
            self.assertTrue(result["dns_available"])
            self.assertFalse(result["connectivity_available"])
            self.assertEqual(result["error"], "fixture last")

    def test_web_ping_labels_distinguish_recorded_measurements_from_outcome(self):
        text = (ROOT / "docs/report-workflow.md").read_text(encoding="utf-8")
        section = text.split("The Web ping card is a compact human presentation")[1]
        section = section.split("Revisions with stricter unit-boundary")[0]
        for label in (
            "Measurements recorded; ping error",
            "0% loss recorded; command outcome unknown",
            "Reply timing recorded",
            "Result unavailable",
            "No reply",
        ):
            self.assertIn(label, section)
        self.assertIn("Loss is 0% but `ok` is missing or is not a Boolean", section)
        self.assertIn("does not establish that every packet arrived", section)
        self.assertIn("Older Web revisions may show the general", section)
        self.assertIn("do not change the stored report, rerun a probe", section)

    def test_repeated_summary_guidance_does_not_choose_unverified_measurements(self):
        text = (ROOT / "docs/report-workflow.md").read_text(encoding="utf-8")
        section = text.split("A newer parser also checks for conflicting repeated summaries")[1]
        section = section.split("If native ping output cannot be decoded")[0]
        for phrase in (
            "Repeated identical measurements remain usable",
            "`0% packet loss` followed by `100% packet loss`",
            "rather than choosing either one",
            "A valid loss percentage can remain recorded",
            "consistent timing group can remain when loss is ambiguous",
            "not averaged or counted again",
            "older revisions may select the first matching summary",
        ):
            self.assertIn(phrase, section.replace("\n", " "))

    def test_standalone_dns_and_tcp_guidance_distinguishes_empty_observations(self):
        import socket
        from netscope.cli import dns_lookup, check_port, ipv6_check

        text = (ROOT / "docs/report-workflow.md").read_text(encoding="utf-8")
        section = text.split("### Read a standalone DNS or TCP failure")[1]
        section = section.split("### Read a standalone IPv6 result")[0]
        for label in (
            "DNS lookup returned no addresses",
            "IPv6 DNS lookup returned no addresses",
            "DNS lookup timed out",
            "IPv6 DNS lookup timed out",
            "DNS lookup failed without an error description",
            "IPv6 DNS lookup failed without an error description",
            "TCP connection timed out",
            "TCP connection failed without an error description",
        ):
            self.assertIn(f"`{label}`", section)
        for phrase in (
            "does not prove that a hostname has no DNS records",
            "does not prove that a port is closed",
            "without an error",
            "do not retry the operation or add targets",
        ):
            self.assertIn(phrase, " ".join(section.split()))

        with patch("netscope.cli.socket.getaddrinfo", return_value=[]) as resolve:
            result = dns_lookup("fixture.invalid")
            resolve.assert_called_once_with("fixture.invalid", None, socket.AF_UNSPEC, socket.SOCK_STREAM)
            self.assertFalse(result["ok"])
            self.assertEqual(result["addresses"], [])
        with (
            patch("netscope.cli.socket.getaddrinfo", return_value=[]) as resolve,
            patch("netscope.cli.socket.create_connection") as connect,
        ):
            result = ipv6_check("fixture.invalid")
            self.assertFalse(result["dns_available"])
            self.assertFalse(result["connectivity_available"])
            connect.assert_not_called()
            resolve.assert_called_once()
        with patch("netscope.cli.socket.create_connection", side_effect=TimeoutError("fixture timeout")) as connect:
            result = check_port("fixture.invalid", 443)
            connect.assert_called_once()
            self.assertFalse(result["open"])
            self.assertEqual(result["error"], "TCP connection timed out")
        # Similar native text without the typed exception is not a timeout diagnosis.
        with patch("netscope.cli.socket.create_connection", side_effect=OSError("fixture timeout")) as connect:
            result = check_port("fixture.invalid", 443)
            connect.assert_called_once()
            self.assertFalse(result["open"])
            self.assertEqual(result["error"], "fixture timeout")

    def test_https_failure_guidance_distinguishes_a_missing_description_from_http_status(self):
        from urllib.error import HTTPError, URLError
        from netscope.smart import diagnose

        guide = (ROOT / "docs/report-workflow.md").read_text(encoding="utf-8")
        section = guide.split("### HTTP and local-service caveats")[1].split(
            "### When a local response cannot become a completed report")[0]
        for phrase in (
            "HTTPS request timed out",
            "HTTPS request failed without an error description",
            "240 characters; it is not automatically redacted",
            "no `status_code`",
            "No automatic retry or extra request is added",
        ):
            self.assertIn(phrase, " ".join(section.split()))

        for native, reachable in (
            (URLError(TimeoutError("synthetic timeout")), False),
            (HTTPError("https://fixture.invalid/", 504, "fixture", {}, None), True),
        ):
            with (
                self.subTest(native=native),
                patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)),
                patch("netscope.smart.cli.check_port", return_value={"open": True}),
                patch("netscope.smart.cli.ping_host", return_value={"ok": True}),
                patch("netscope.smart.urlopen", side_effect=native) as fetch,
            ):
                result = diagnose("fixture.invalid")
                fetch.assert_called_once()
                self.assertEqual(fetch.call_args.args[0].get_method(), "HEAD")
                https = result["checks"]["https"]
                self.assertIs(https["ok"], reachable)
                if reachable:
                    self.assertEqual(https["status_code"], 504)
                    self.assertNotIn("error", https)
                else:
                    self.assertNotIn("status_code", https)
                    self.assertEqual(https["error"], "synthetic timeout")

    def test_successful_command_without_ping_measurements_is_not_zero_loss(self):
        from types import SimpleNamespace
        from netscope.cli import ping_host

        text = (ROOT / "docs/report-workflow.md").read_text(encoding="utf-8")
        section = text.split("The Web ping card is a compact human presentation")[1]
        section = section.split("Recent revisions display")[0]
        for phrase in (
            "Command finished; measurements unavailable",
            "Ping measurements unavailable",
            "malformed or contradictory code makes the command outcome unknown",
            "Empty `statistics: {}` is not 0% loss",
            "new label triggers a second ping or changes the DNS/TCP/HTTPS headline",
        ):
            self.assertIn(phrase, " ".join(section.split()))
        for sample in ("", "synthetic localized native output"):
            with (
                self.subTest(sample=sample),
                patch("netscope.cli.platform.system", return_value="Linux"),
                patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                    stdout=sample, stderr="", returncode=0)) as run,
            ):
                result = ping_host("fixture.invalid")
                run.assert_called_once()
                self.assertTrue(result["ok"])
                self.assertEqual(result["returncode"], 0)
                self.assertEqual(result["statistics"], {})
                self.assertEqual(result["output"], sample)

    def test_interrupted_ping_guidance_retains_recorded_measurements(self):
        from types import SimpleNamespace
        from netscope.cli import ping_host

        guide = (ROOT / "docs/report-workflow.md").read_text(encoding="utf-8")
        section = guide.split("A negative native return code indicates signal termination on POSIX.")[1]
        section = section.split("Check the actual `checks.ping.ok` field")[0]
        for phrase in (
            "Local ping command was interrupted",
            "`ok: false` produce **Command interrupted** without measurements",
            "Measurements recorded; command interrupted",
            "partial or total loss keeps its percentage",
            "contradictory or malformed code still cannot confirm interruption",
            "no extra probe is launched",
            "may cover only part of the check",
        ):
            self.assertIn(phrase, " ".join(section.split()))
        for output, stats in (
            ("", {}),
            ("0% packet loss", {"packet_loss_percent": 0.0}),
            ("25% packet loss", {"packet_loss_percent": 25.0}),
            ("100% packet loss", {"packet_loss_percent": 100.0}),
        ):
            with (
                self.subTest(output=output),
                patch("netscope.cli.platform.system", return_value="Linux"),
                patch("netscope.cli.subprocess.run", return_value=SimpleNamespace(
                    stdout=output, stderr="", returncode=-15)) as native,
            ):
                result = ping_host("fixture.invalid")
                native.assert_called_once()
                self.assertFalse(result["ok"])
                self.assertEqual(result["returncode"], -15)
                self.assertEqual(result["statistics"], stats)
                self.assertEqual(result["output"], output)

    def test_access_response_guidance_matches_recorded_https_evidence(self):
        from urllib.error import HTTPError
        from netscope.smart import diagnose

        guide = (ROOT / "docs/report-workflow.md").read_text(encoding="utf-8")
        section = guide.split("### HTTP and local-service caveats")[1].split(
            "### When a local response cannot become a completed report")[0]
        normalized = " ".join(section.split())
        for phrase in (
            "request lacks valid authentication",
            "does not establish that the connection failed",
            "server understood the request but refused it",
            "does not identify the access rule or reason",
            "`checks.https.ok: true`",
            "`checks.https.status_code: 401` or `403`",
            "older versions may use generic 4xx guidance",
            "does not attempt to sign in, send authentication credentials or retry",
        ):
            self.assertIn(phrase, normalized)
        host = "fixture.invalid"
        for code in (401, 403):
            for dns_ok in (True, False):
                with (
                    self.subTest(code=code, dns_ok=dns_ok),
                    patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": dns_ok}, None)) as dns,
                    patch("netscope.smart.cli.check_port", return_value={"open": True}) as tcp,
                    patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                    patch("netscope.smart.urlopen", side_effect=HTTPError(
                        f"https://{host}/", code, "fixture", {}, None
                    )) as fetch,
                ):
                    result = diagnose(host)
                    self.assertEqual(result["status"], "healthy" if dns_ok else "limited")
                    self.assertEqual(result["checks"]["https"], {
                        "checked": True, "ok": True, "status_code": code,
                        "note": "The server returned an HTTP error status.",
                    })
                    self.assertIn(str(code), result["findings"][-1]["title"])
                    for operation in (dns, tcp, ping, fetch):
                        operation.assert_called_once()
                    request = fetch.call_args.args[0]
                    self.assertEqual(request.get_method(), "HEAD")
                    self.assertFalse(request.has_header("Authorization"))
