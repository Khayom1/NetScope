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

    @unittest.skipUnless(shutil.which("node"), "Node needed for isolated UI test")
    def test_report_shortcut_respects_prior_handlers_and_composition(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const start=html.indexOf('$("raw").addEventListener("keydown"'),end=html.indexOf('$("details").addEventListener',start);
assert.ok(start>=0&&end>start);
let handler,calls=0,available=true;
const raw={addEventListener(type,fn){assert.equal(type,"keydown");handler=fn}};
const ctx={$:()=>raw,document:{activeElement:raw},fullReportSelectionAvailable:()=>available,selectReportText(){calls++}};
vm.createContext(ctx);vm.runInContext(html.slice(start,end),ctx);
function press(extra,expectedCanceled,expectedCalls){
 const before=calls;let canceled=false;
 handler({currentTarget:raw,key:"a",ctrlKey:true,...extra,preventDefault(){canceled=true}});
 assert.equal(canceled,expectedCanceled,JSON.stringify(extra));
 assert.equal(calls-before,expectedCalls,JSON.stringify(extra));
}
press({},true,1);
press({repeat:true},true,0);
press({ctrlKey:false,metaKey:true,key:"A"},true,1);
for(const extra of [{defaultPrevented:true},{isComposing:true},{keyCode:229},{shiftKey:true},{altKey:true},{ctrlKey:false},{key:"b"}])press(extra,false,0);
ctx.document.activeElement={};press({},false,0);
ctx.document.activeElement=raw;available=false;press({},false,0);
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
