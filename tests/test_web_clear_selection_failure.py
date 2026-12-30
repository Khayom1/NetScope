"""Unavailable selection APIs must not block report reset or a new request."""
import shutil
import subprocess
import unittest
from pathlib import Path


class WebClearSelectionFailureTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node needed for isolated UI test")
    def test_cleanup_failure_does_not_interrupt_report_lifecycle(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const section=(a,b)=>html.slice(html.indexOf(a),html.indexOf(b,html.indexOf(a)));
const inside={},nodes={};
const make=id=>({id,textContent:"old report",value:"old",hidden:false,open:true,disabled:false,
 contains:n=>n===inside,style:{removeProperty(){}},replaceChildren(){this.textContent=""}});
const $=id=>nodes[id]??=make(id);
let feedbackUpdates=0;
const ctx={$,
 window:{getSelection(){throw new Error("selection API unavailable")}},
 downloadFeedback:"reportTextSelected",statusOnlyRevision:0,statusOnlyFeedback:"statusOnlyCopied",
 updateDownloadFeedback(){feedbackUpdates++},updateStatusOnlyPresentation(){}};
vm.createContext(ctx);
vm.runInContext(section("function rawOwnsSelection(","function fullReportSelectionAvailable(")+
 section("function clearResultContents(","function downloadReport("),ctx);
for(const failure of ["getSelection","removeAllRanges","contains","height-remove","height-both","height-missing"]){
 ctx.downloadFeedback="reportTextSelected";ctx.statusOnlyFeedback="statusOnlyCopied";
 $("raw").textContent='{"old":true}';$("details").open=true;$("statusOnly").open=true;
 $("clearResult").hidden=false;$("copyStatusOnly").disabled=false;
 const selection={rangeCount:1,isCollapsed:false,anchorNode:inside,focusNode:inside,
   removeAllRanges(){throw new Error("range cleanup refused")}};
 ctx.window.getSelection=()=>{if(failure==="getSelection")throw new Error("not available");return selection};
 $("raw").contains=n=>{if(failure==="contains")throw new Error("invalid range");return n===inside};
 const preview=$("statusOnlyText");
 preview.style={height:"120px",removeProperty(){this.height=""}};
 if(failure==="height-remove"||failure==="height-both"){
  preview.style.removeProperty=()=>{throw Error("CSSOM restricted")};
 }
 if(failure==="height-both")Object.defineProperty(preview.style,"height",{
  get(){return "120px"},set(){throw Error("height restricted")}
 });
 if(failure==="height-missing")preview.style=undefined;
 const previousRevision=ctx.statusOnlyRevision;
 assert.doesNotThrow(()=>ctx.clearResultContents());
 assert.equal($("raw").textContent,"",failure);
 assert.equal($("details").hidden,true);assert.equal($("details").open,false);
 assert.equal($("statusOnly").hidden,true);assert.equal($("statusOnly").open,false);
 assert.equal($("statusOnlyText").value,"");assert.equal($("copyStatusOnly").disabled,true);
 if(failure==="height-remove")assert.equal(preview.style.height,"");
 assert.equal($("clearResult").hidden,true);
 assert.equal(ctx.downloadFeedback,"");assert.equal(ctx.statusOnlyFeedback,"");
 assert.equal(ctx.statusOnlyRevision,previousRevision+1);
}
assert.ok(feedbackUpdates>0);
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
