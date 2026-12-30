"""Report selection failures cannot leave a misleading new partial selection."""
import shutil
import subprocess
import unittest
from pathlib import Path


class WebPartialSelectionTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node needed for isolated UI test")
    def test_failed_range_cleanup_preserves_unrelated_selection(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const body=html.slice(html.indexOf("function rawOwnsSelection("),html.indexOf("function clearResultContents("));
const inside={},outside={};
const raw={textContent:'{"complete":true}',contains:n=>n===inside,focus(){}};
const detail={hidden:false,open:true};
let mode="complete",removals=0,feedback=[],range={selectNodeContents(node){assert.equal(node,raw)}};
const selection={rangeCount:1,isCollapsed:false,anchorNode:outside,focusNode:outside,data:"manual",
 toString(){return this.data},
 removeAllRanges(){removals++;this.rangeCount=0;this.isCollapsed=true;this.data=""},
 addRange(){
  this.rangeCount=1;this.isCollapsed=false;
  this.anchorNode=this.focusNode=mode==="outside"?outside:inside;
  this.data=mode==="complete"?raw.textContent:"partial";
  if(mode==="throws")throw new Error("platform range failure");
 }
};
const ctx={$:id=>id==="raw"?raw:detail,window:{getSelection:()=>selection},document:{
 createRange(){if(mode==="before")throw new Error("range unavailable");return range}},
 completed:{kind:"result"},downloadFeedback:"",updateDownloadFeedback(){feedback.push(ctx.downloadFeedback)}};
vm.createContext(ctx);vm.runInContext(body,ctx);
function reset(next,node=outside){
 mode=next;selection.rangeCount=1;selection.isCollapsed=false;selection.anchorNode=selection.focusNode=node;
 selection.data="manual";ctx.downloadFeedback="";removals=0;feedback=[];
}
reset("complete");ctx.selectReportText();
assert.equal(selection.data,raw.textContent);assert.equal(removals,1);
assert.deepEqual(feedback,["reportTextSelected"]);
for(const failure of ["partial","throws"]){
 reset(failure);ctx.selectReportText();
 assert.equal(selection.rangeCount,0,failure);assert.equal(removals,2);
 assert.deepEqual(feedback,["reportTextSelectionUnavailable"]);
}
for(const node of [outside,inside]){
 reset("before",node);ctx.selectReportText();
 assert.equal(removals,0);assert.equal(selection.data,"manual");
 assert.deepEqual(feedback,["reportTextSelectionUnavailable"]);
}
reset("outside");ctx.selectReportText();
assert.equal(removals,1);assert.equal(selection.anchorNode,outside);
assert.deepEqual(feedback,["reportTextSelectionUnavailable"]);
reset("complete");detail.open=false;ctx.selectReportText();
assert.equal(removals,0);assert.deepEqual(feedback,[]);
assert.equal(raw.textContent,'{"complete":true}');
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
