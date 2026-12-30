"""Exercise the documented local failure flow without network access."""
import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class LocalResponseFailureDocsTests(unittest.TestCase):
    def test_docs_separate_local_failures_from_recorded_status(self):
        text = (ROOT / "docs/report-workflow.md").read_text(encoding="utf-8")
        section = text.split("### When a local response cannot become a completed report")[1]
        section = section.split("## Save and read local reports")[0]
        self.assertIn("completed diagnosis with status `problem`", section)
        self.assertIn("a new completed report to download or share", section)
        self.assertIn("An explicitly empty list is allowed", section)
        self.assertIn("does not automatically retry either failure", section)
        self.assertIn("unrecognized recorded status is a different case", section)

    def test_synthetic_envelope_examples_are_valid_json_and_distinct(self):
        import json
        import re

        text = (ROOT / "docs/report-workflow.md").read_text(encoding="utf-8")
        examples = re.findall(r"^\| (Successful|Failed) \| `(\{.*?\})` \|", text, re.MULTILINE)
        self.assertEqual(len(examples), 8)
        bodies = [(http, json.loads(raw)) for http, raw in examples]
        self.assertEqual(bodies[0][1]["result"]["status"], "problem")
        self.assertIs(bodies[1][1]["ok"], False)
        self.assertIs(bodies[3][1]["ok"], True)
        self.assertEqual(bodies[4][1]["result"]["checks"], [])
        self.assertEqual(bodies[5], ("Failed", {"ok": False, "result": {"findings": []}, "error": "Example error."}))
        self.assertEqual(bodies[6][1]["action"], "ping")
        self.assertEqual(bodies[7][1]["result"]["host"], "other.invalid")
        self.assertIn("instead of attaching it to that target", text)
        self.assertIn("different explicitly recorded host", text)
        self.assertIn("absent or null collection can mean measurements are", text)
        self.assertIn("not a set of\nrequests to send to a live service", text)

    @unittest.skipUnless(shutil.which("node"), "Node needed for isolated Web test")
    def test_mocked_transport_and_decode_failures_clear_prior_report(self):
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const start=html.indexOf("async function diagnose(){"),end=html.indexOf('$("language").addEventListener',start);
assert.ok(start>=0&&end>start);
async function run(decodeFailure){
 const nodes={},$=id=>nodes[id]??={value:"fixture.invalid",style:{},attrs:{},
  getAttribute(k){return this.attrs[k]},setAttribute(k,v){this.attrs[k]=v},
  removeAttribute(k){delete this.attrs[k]},replaceChildren(){},focus(){}};
 let requests=0,clears=0,exports=0;
 const ctx={$,lang:"en",words:{en:{}},diagnosticLocales:["en","ru","tg"],
  reportLanguage:"en",completed:{kind:"result",data:{status:"healthy"}},resultCleared:false,
  serviceRateLimitMessage:"fixture",updateLanguageNotes(){},updateDraftNotice(){},
  clearHostError(){},clearResultContents(){clears++;$("raw").textContent="";$("details").hidden=true},
  showChecking(){},showCompleted(){},setActionLabel(){},node(){return {}},
  showStatusOnly(){exports++},render(){throw Error("unexpected render")},
  async fetch(){requests++;if(!decodeFailure)throw Error("synthetic transport error");
   return {ok:true,status:200,json:async()=>{throw Error("synthetic decode error")}}}};
 $("raw").textContent="previous report";$("details").hidden=false;
 vm.createContext(ctx);vm.runInContext(html.slice(start,end),ctx);
 await ctx.diagnose();
 // Clear the previous report before fetching, then roll back any partial render on failure.
 assert.equal(requests,1);assert.equal(clears,2);assert.equal(exports,0);
 assert.equal(ctx.completed.kind,"error");
 assert.equal(ctx.completed.reason,decodeFailure?"invalidReply":"localUnavailable");
 assert.equal(ctx.reportLanguage,"");
 assert.equal($("raw").textContent,"");assert.equal($("details").hidden,true);
 assert.equal($("result").attrs["aria-busy"],"false");
 assert.equal($("diagnose").attrs["aria-disabled"],undefined);
}
(async()=>{await run(false);await run(true)})().catch(e=>{console.error(e);process.exitCode=1});
'''
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(ROOT / "netscope/static/index.html")],
            capture_output=True, text=True, timeout=10, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_diagnosis_records_exact_validated_host(self):
        from unittest.mock import patch
        from netscope.smart import diagnose
        from netscope.web import validate_host

        entered = "  Fixture.Invalid  "
        target = validate_host(entered)
        self.assertEqual(target, "Fixture.Invalid")
        with (
            patch("netscope.smart.cli._dns_lookup_with_reason", return_value=({"ok": True}, None)) as dns,
            patch("netscope.smart.cli.check_port", return_value={"open": True}) as tcp,
            patch("netscope.smart.cli.ping_host", return_value={"ok": True}) as ping,
            patch("netscope.smart.urlopen") as fetch,
        ):
            fetch.return_value.__enter__.return_value.status = 200
            report = diagnose(target)
            self.assertEqual(report["host"], target)
            for attempt in (dns, tcp, ping, fetch):
                attempt.assert_called_once()
            self.assertEqual(dns.call_args.args[0], target)
            self.assertEqual(tcp.call_args.args[0], target)
            self.assertEqual(ping.call_args.args[0], target)
