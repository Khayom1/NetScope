"""Exercise the documented version-aware final-status boundary with fixtures."""
import inspect
import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

from netscope import cli, smart


class FinalStatusGuideTests(unittest.TestCase):
    def test_guide_describes_old_and_new_transport_and_web_evidence(self):
        doc = (Path(__file__).resolve().parents[1] / "docs/report-workflow.md").read_text("utf-8")
        section = " ".join(doc.split("### Read a usable final HTTP status", 1)[1]
                           .split("### Distinguish an HTTP response", 1)[0].split())
        for phrase in (
            "final integer status from 200 through 599",
            "response object or raises an HTTP error",
            "directly returned 5xx response as failed",
            "informational 1xx status alone is not a usable final response",
            "HTTPS exchange did not produce a usable HTTP response",
            "no `status_code`, without adding an HTTP attempt",
            "otherwise recorded check outcome",
            "not recomputed from the card",
            "without changing raw JSON",
        ):
            self.assertIn(phrase, section)

    def test_cli_fixture_works_on_both_revisions_without_new_requests(self):
        newer = "not 200 <= code <= 599" in inspect.getsource(smart.diagnose)
        for code in (101, 200, 404, 503, 600):
            for error_shape in (False, True):
                with (
                    self.subTest(code=code, http_error=error_shape),
                    patch("sys.argv", ["netscope", "diagnose", "fixture.invalid", "--json"]),
                    patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)) as dns,
                    patch("netscope.smart.cli.check_port", return_value={"open": True}) as tcp,
                    patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
                    patch("netscope.smart.urlopen") as fetch,
                    redirect_stdout(io.StringIO()) as out,
                ):
                    if error_shape:
                        fetch.side_effect = HTTPError("https://fixture.invalid/", code, "synthetic detail", {}, None)
                    else:
                        fetch.return_value.__enter__.return_value.status = code
                    cli.main()
                    report = json.loads(out.getvalue())
                    if newer and not 200 <= code <= 599:
                        expected = {"checked": True, "ok": False,
                                    "error": "HTTPS exchange did not produce a usable HTTP response"}
                    else:
                        expected = {"checked": True, "ok": newer or error_shape or 200 <= code < 500,
                                    "status_code": code}
                        if error_shape:
                            expected["note"] = (
                                "The HTTP adapter reported this response through an HTTPError exception."
                                if 200 <= code < 400 and "through an HTTPError exception" in inspect.getsource(smart.diagnose)
                                else "The server returned an HTTP error status."
                            )
                    self.assertEqual(report["checks"]["https"], expected)
                    self.assertEqual(report["status"], "healthy" if expected["ok"] else "limited")
                    for attempt in (dns, tcp, ping, fetch):
                        attempt.assert_called_once()
                    self.assertEqual(fetch.call_args.args[0].get_method(), "HEAD")

    def test_guide_distinguishes_explicit_unchecked_from_legacy_omission(self):
        doc = (Path(__file__).resolve().parents[1] / "docs/report-workflow.md").read_text("utf-8")
        section = " ".join(doc.split("When a report explicitly records", 1)[1]
                           .split("For newer revisions", 1)[0].split())
        for phrase in (
            "`checks.https.checked: false` or malformed checked metadata",
            "HTTPS outcome as unavailable",
            "status may still appear as evidence, not confirmation that the check ran",
            "Legacy reports that omit checked metadata",
            "Older Web revisions may instead show the recorded Boolean directly",
            "Keep the raw JSON and overall diagnosis unchanged",
        ):
            self.assertIn(phrase, section)

    def test_extracted_ui_card_preserves_legacy_and_unchecked_evidence(self):
        import shutil
        import subprocess
        node = shutil.which("node")
        if not node:
            self.skipTest("Node needed for isolated UI check")
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict");
const html=fs.readFileSync(process.argv[1],"utf8");
const start=html.indexOf("function showCompleted(t)"),end=html.indexOf("function sourceProse(",start);
assert.ok(start>=0&&end>start);
const source=html.slice(start,end),modern=source.includes("checkedUncertain");
const cells=[{},{},{},{}],nodes={checks:{querySelectorAll(){return cells}},findings:{querySelectorAll(){return []}}};
const ctx={$:id=>nodes[id]??={textContent:"",className:""},completed:null,lang:"en",
 checkLabels:[["dns"],["tcp_443"],["https"],["ping"]],pingStatus:()=>"ping",
 statusOnlyValues:["healthy","limited","problem"]};
const t={healthy:"healthy",limited:"limited",problem:"problem",badge:{healthy:"healthy",limited:"limited",problem:"problem"},
 passed:"passed",failed:"failed",checkUnavailable:"unavailable"};
vm.createContext(ctx);vm.runInContext(source,ctx);
for(const check of [{ok:true,status_code:200},{checked:true,ok:true,status_code:200},
 {checked:false,ok:true,status_code:200},{checked:null,ok:false,status_code:200},
 {checked:"true",ok:true,status_code:200}]){
 const data={status:"limited",checks:{https:check}},before=JSON.stringify(data);
 ctx.completed={kind:"result",data};ctx.showCompleted(t);
 const expected=modern&&Object.hasOwn(check,"checked")&&check.checked!==true?"unavailable":check.ok?"passed":"failed";
 assert.ok(cells[2].textContent===expected||cells[2].textContent===expected+" · HTTP 200");
 if(modern)assert.equal(cells[2].textContent,expected+" · HTTP 200");
 assert.equal(JSON.stringify(data),before);
 assert.equal(nodes.resultTitle.textContent,"limited");
}
'''
        result = subprocess.run([node, "-e", script, str(page)], capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
