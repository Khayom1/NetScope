"""Selection feedback must not survive the full report's collapse."""
import shutil
import subprocess
import unittest
from pathlib import Path


class WebRawSelectionFeedbackTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node needed for isolated UI test")
    def test_collapse_clears_selection_messages_not_download_status_or_other_selection(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const start=html.indexOf("function rawOwnsSelection("),end=html.indexOf("function fullReportSelectionAvailable(",start);
assert.ok(start>=0&&end>start);
const inside={},outside={},raw={contains:n=>n===inside};
let removals=0,updates=0;
const selection={rangeCount:1,isCollapsed:false,anchorNode:inside,focusNode:inside,
 removeAllRanges(){removals++}};
const ctx={$:id=>raw,window:{getSelection:()=>selection},downloadFeedback:"",
 updateDownloadFeedback(){updates++}};
vm.createContext(ctx);vm.runInContext(html.slice(start,end),ctx);
for(const feedback of ["reportTextSelected","reportTextSelectionUnavailable"]){
 ctx.downloadFeedback=feedback;selection.anchorNode=inside;selection.focusNode=inside;
 const n=removals,u=updates;
 ctx.clearRawReportSelection();
 assert.equal(ctx.downloadFeedback,"",feedback);
 assert.equal(removals,n+1);assert.equal(updates,u+1);
}
for(const feedback of ["downloadRequested","downloadUnavailable",""]){
 ctx.downloadFeedback=feedback;selection.anchorNode=outside;selection.focusNode=outside;
 const n=removals,u=updates;
 ctx.clearRawReportSelection();
 assert.equal(ctx.downloadFeedback,feedback);assert.equal(removals,n);assert.equal(updates,u);
}
ctx.downloadFeedback="reportTextSelectionUnavailable";ctx.window.getSelection=()=>null;
ctx.clearRawReportSelection();assert.equal(ctx.downloadFeedback,"");
const listener='$("details").addEventListener("toggle",()=>{if(!$("details").open)clearRawReportSelection()});';
assert.ok(html.includes(listener));
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
