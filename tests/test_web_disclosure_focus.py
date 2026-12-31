"""Return keyboard focus from a closed visible disclosure, not from elsewhere."""
import shutil
import subprocess
import unittest
from pathlib import Path


class WebDisclosureFocusTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node needed for isolated UI test")
    def test_closed_disclosures_restore_focus_only_from_hidden_contents(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const start=html.indexOf("function restoreDisclosureFocus(");
const end=html.indexOf('// Keep disclosure focus',start);
assert.ok(start>=0&&end>start,"shared focus handler exists");
const outside={},inner={},summary={focus(){focused++}},handlers=new Map();
let focused=0;
const document={activeElement:inner};
const details={open:false,hidden:false,contains:n=>n===inner||n===summary,querySelector:q=>q==="summary"?summary:null};
const nodes={details:{...details},statusOnly:{...details}};
for(const [id,node] of Object.entries(nodes))node.addEventListener=(type,fn)=>{assert.equal(type,"toggle");handlers.set(id,fn)};
const ctx={document,$:id=>nodes[id]};
vm.createContext(ctx);
vm.runInContext(html.slice(start,end),ctx);
const bind=html.indexOf('// Keep disclosure focus',end);
const stop=html.indexOf('$("statusOnlyFormat").addEventListener',bind);
assert.ok(stop>bind);
vm.runInContext(html.slice(bind,stop),ctx);
assert.deepEqual([...handlers.keys()],["details","statusOnly"]);
for(const [id,handle] of handlers){
 const panel=nodes[id];
 for(const [active,open,hidden,expected] of [
  [inner,false,false,1],[summary,false,false,0],[outside,false,false,0],
  [inner,true,false,0],[inner,false,true,0],[null,false,false,0]
 ]){
   document.activeElement=active;panel.open=open;panel.hidden=hidden;
   const before=focused;handle();assert.equal(focused-before,expected,id);
 }
 panel.open=false;panel.hidden=false;document.activeElement=inner;
 const saved=summary.focus;summary.focus=()=>{throw Error("restricted")};
 assert.doesNotThrow(handle);summary.focus=saved;
}
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
