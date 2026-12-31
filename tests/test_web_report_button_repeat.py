"""Prevent held or composing Enter from triggering duplicate report exports and disclosure toggles."""
import shutil
import subprocess
import unittest
from pathlib import Path


class WebReportButtonRepeatTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node is needed for isolated keyboard-listener test")
    def test_report_controls_keep_only_deliberate_enter_and_native_pointer_activation(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const start=html.indexOf('for(const id of ["clearResult","downloadReport","selectReportText","copyStatusOnly","downloadStatusOnly","technicalSummary","statusOnlySummary"])');
const end=html.indexOf("applyTheme();",start);
assert.ok(start>=0&&end>start);
const handlers=new Map();
const ctx={$:id=>({addEventListener(type,fn){
 assert.equal(type,"keydown");assert.ok(!handlers.has(id));handlers.set(id,fn);
}})};
vm.createContext(ctx);vm.runInContext(html.slice(start,end),ctx);
assert.deepEqual([...handlers.keys()],["clearResult","downloadReport","selectReportText","copyStatusOnly","downloadStatusOnly","technicalSummary","statusOnlySummary"]);
for(const [id,listener] of handlers){
 if(id.endsWith("Summary"))assert.ok(html.includes('<summary id="'+id+'"'),id+" retains a native disclosure");
 else assert.ok(html.includes('$("'+id+'").addEventListener("click",'),id+" retains a native click action");
 let nativeActions=0;
 for(const [event,cancelled] of [
  [{key:"Enter"},false],
  [{key:"Enter",repeat:true},true],
  [{key:"Enter",isComposing:true},true],
  [{key:"Enter",keyCode:229},true],
  [{key:"Enter",ctrlKey:true},true],
  [{key:"Enter",metaKey:true},true],
  [{key:"Enter",altKey:true},true],
  [{key:"Enter",shiftKey:true},true],
  [{key:"Enter",repeat:true,defaultPrevented:true},false],
  [{key:" "},false],
  [{key:"Tab",repeat:true},false],
 ]){
  let prevented=false;
  listener({...event,preventDefault(){prevented=true}});
  assert.equal(prevented,cancelled,id+" "+JSON.stringify(event));
  // Model the browser's Enter-generated activation; do not execute an export.
  if(event.key==="Enter"&&!event.defaultPrevented&&!prevented)nativeActions++;
 }
 assert.equal(nativeActions,1,id);
}
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
