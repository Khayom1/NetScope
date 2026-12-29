"""The main result heading must not infer an outcome absent from the report."""
import shutil
import subprocess
import unittest
from pathlib import Path


class WebRecordedStatusTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node needed for isolated UI test")
    def test_unrecognized_status_is_neutral_and_not_echoed(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const start=html.indexOf("function showCompleted(t)");
const end=html.indexOf("function sourceProse(",start);
const packsStart=html.indexOf("const statusOnlyTextPacks=");
const packsEnd=html.indexOf("\n};",packsStart)+2;
assert.ok(start>=0&&end>start&&packsStart>=0&&packsEnd>packsStart);
const cells=[{},{},{},{}],nodes={checks:{querySelectorAll(){return cells}},findings:{querySelectorAll(){return []}}};
const $=id=>nodes[id]??=( {textContent:"",className:""} );
const ctx={$: $,lang:"en",completed:null,checkLabels:[["dns"],["tcp_443"],["https"],["ping"]],
 pingStatus:()=>"Ping fixture",statusOnlyValues:["healthy","limited","problem"]};
vm.createContext(ctx);
vm.runInContext(html.slice(packsStart,packsEnd+1)+html.slice(start,end)+"\nthis.packs=statusOnlyTextPacks;",ctx);
const t={healthy:"healthy headline",problem:"problem headline",limited:"limited headline",
 badge:{healthy:"HEALTHY",limited:"LIMITED",problem:"PROBLEM"},passed:"Passed",failed:"Failed"};
for(const lang of Object.keys(ctx.packs)){
 ctx.lang=lang;
 const unavailable=ctx.packs[lang][1].unavailable;
 for(const status of [undefined,null,"","private-marker",false,42,[],{}]){
  ctx.completed={kind:"result",data:{status,checks:{dns:{ok:true}}}};
  ctx.showCompleted(t);
  assert.equal($("resultTitle").textContent,unavailable,lang);
  assert.equal($("resultTag").textContent,unavailable,lang);
  assert.equal($("resultTag").className,"tag",lang);
  assert.equal($("diagnosisStatus").textContent,unavailable,lang);
  assert.equal(cells[0].textContent,"Passed");
 }
 // Check cards distinguish an absent or malformed outcome from recorded false.
 for(const unclear of [undefined,null,"false","true",1,0,[],{}]){
  ctx.completed={kind:"result",data:{status:"limited",checks:{
   dns:{ok:unclear},tcp_443:{open:unclear},https:{ok:unclear}
  }}};
  ctx.showCompleted(t);
  for(const cell of cells.slice(0,3))assert.equal(cell.textContent,unavailable,lang);
 }
 for(const checks of [undefined,null,{}, {dns:null,tcp_443:null,https:null}]){
  ctx.completed={kind:"result",data:{status:"limited",checks}};
  ctx.showCompleted(t);
  for(const cell of cells.slice(0,3))assert.equal(cell.textContent,unavailable,lang);
 }
 ctx.completed={kind:"result",data:{status:"limited",checks:{dns:{ok:true},tcp_443:{open:false},https:{ok:false}}}};
 ctx.showCompleted(t);
 assert.deepEqual(cells.slice(0,3).map(cell=>cell.textContent),["Passed","Failed","Failed"]);
 assert.equal(cells[3].textContent,"Ping fixture");
 for(const status of ["healthy","limited","problem"]){
  ctx.completed={kind:"result",data:{status,checks:{}}};
  ctx.showCompleted(t);
  assert.equal($("resultTitle").textContent,t[status]);
  assert.equal($("resultTag").textContent,t.badge[status]);
  assert.equal($("resultTag").className,"tag "+status);
 }
}
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
