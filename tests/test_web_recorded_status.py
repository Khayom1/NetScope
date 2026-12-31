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
const wordsStart=html.indexOf("const words="),wordsEnd=html.indexOf("\n};",wordsStart)+2;
const packsStart=html.indexOf("const statusOnlyTextPacks=");
const packsEnd=html.indexOf("\n};",packsStart)+2;
assert.ok(start>=0&&end>start&&packsStart>=0&&packsEnd>packsStart);
const cells=[{},{},{},{}],nodes={checks:{querySelectorAll(){return cells}},findings:{querySelectorAll(){return []}}};
const $=id=>nodes[id]??=( {textContent:"",className:""} );
const ctx={$: $,lang:"en",completed:null,serviceRateLimitMessage:"fixture",checkLabels:[["dns"],["tcp_443"],["https"],["ping"]],
 pingStatus:()=>"Ping fixture",statusOnlyValues:["healthy","limited","problem"]};
vm.createContext(ctx);
vm.runInContext(html.slice(wordsStart,wordsEnd+1)+html.slice(packsStart,packsEnd+1)+html.slice(start,end)+"\nthis.packs=statusOnlyTextPacks;this.catalog=words;",ctx);
for(const lang of Object.keys(ctx.packs)){
 ctx.lang=lang;
 const unavailable=ctx.packs[lang][1].unavailable,t=ctx.catalog[lang];
 assert.equal(typeof t.checkUnavailable,"string");
 assert.notEqual(t.checkUnavailable,unavailable,lang);
 assert.notEqual(t.checkUnavailable,t.passed,lang);
 assert.notEqual(t.checkUnavailable,t.failed,lang);
 for(const status of [undefined,null,"","private-marker",false,42,[],{}]){
  ctx.completed={kind:"result",data:{status,checks:{dns:{ok:true}}}};
  ctx.showCompleted(t);
  assert.equal($("resultTitle").textContent,unavailable,lang);
  assert.equal($("resultTag").textContent,unavailable,lang);
  assert.equal($("resultTag").className,"tag",lang);
  assert.equal($("diagnosisStatus").textContent,unavailable,lang);
  assert.equal(cells[0].textContent,t.passed);
 }
 ctx.completed={kind:"result",data:{status:"private-marker",checks:{dns:{ok:true},tcp_443:{open:false}}}};
 ctx.showCompleted(t);
 assert.equal($("resultTitle").textContent,unavailable);
 assert.deepEqual(cells.slice(0,3).map(cell=>cell.textContent),[t.passed,t.failed,t.checkUnavailable]);
 // Check cards distinguish an absent or malformed outcome from recorded false.
 for(const unclear of [undefined,null,"false","true",1,0,[],{}]){
  ctx.completed={kind:"result",data:{status:"limited",checks:{
   dns:{ok:unclear},tcp_443:{open:unclear},https:{ok:unclear}
  }}};
  ctx.showCompleted(t);
  for(const cell of cells.slice(0,3))assert.equal(cell.textContent,t.checkUnavailable,lang);
 }
 for(const checks of [undefined,null,{}, {dns:null,tcp_443:null,https:null}]){
  ctx.completed={kind:"result",data:{status:"limited",checks}};
  ctx.showCompleted(t);
  for(const cell of cells.slice(0,3))assert.equal(cell.textContent,t.checkUnavailable,lang);
 }
 ctx.completed={kind:"result",data:{status:"limited",checks:{dns:{ok:true},tcp_443:{open:false},https:{ok:false}}}};
 ctx.showCompleted(t);
 assert.deepEqual(cells.slice(0,3).map(cell=>cell.textContent),[t.passed,t.failed,t.failed]);
 assert.equal(cells[3].textContent,"Ping fixture");
 // A recorded HTTP response is meaningful even when the underlying
 // reachability outcome is unavailable or false; never infer a status.
 for(const [ok,expected] of [[true,t.passed],[false,t.failed],[undefined,t.checkUnavailable]]){
  for(const code of [100,101,199,200,301,401,429,503,599]){
   const data={status:"limited",checks:{https:{ok,status_code:code},dns:{ok:true,status_code:503}}};
   const unchanged=JSON.stringify(data);
   ctx.completed={kind:"result",data};
   ctx.showCompleted(t);
   assert.equal(cells[2].textContent,(ok===true&&code<200?t.checkUnavailable:expected)+" · HTTP "+code,lang);
   assert.equal(cells[0].textContent,t.passed,lang);
   assert.equal(JSON.stringify(data),unchanged,lang);
  }
 }
 // Explicitly unperformed or malformed HTTPS check metadata cannot
 // verify an affirmative or negative outcome. Legacy omissions remain usable.
 for(const checked of [false,null,"true",0,1,{},[]]){
  for(const ok of [true,false,undefined]){
   const data={status:"limited",checks:{https:{checked,ok,status_code:200}}};
   const original=JSON.stringify(data);
   ctx.completed={kind:"result",data};ctx.showCompleted(t);
   assert.equal(cells[2].textContent,t.checkUnavailable+" · HTTP 200",lang);
   assert.equal(JSON.stringify(data),original,lang);
  }
 }
 for(const ok of [true,false]){
  ctx.completed={kind:"result",data:{status:"limited",checks:{https:{checked:true,ok,status_code:200}}}};
  ctx.showCompleted(t);assert.equal(cells[2].textContent,(ok?t.passed:t.checkUnavailable)+" · HTTP 200",lang);
 }
 for(const malformed of [undefined,null,99,600,200.5,"401",true,{},[],NaN,Infinity,"private-marker"]){
  ctx.completed={kind:"result",data:{status:"limited",checks:{https:{ok:true,status_code:malformed}}}};
  ctx.showCompleted(t);
  assert.equal(cells[2].textContent,malformed==null?t.passed:t.checkUnavailable,lang);
 }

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
