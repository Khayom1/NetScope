"""A performed affirmative HTTPS check needs recorded final response evidence."""
import shutil
import subprocess
import unittest
from pathlib import Path


class WebHttpsFinalEvidenceTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node needed for isolated UI test")
    def test_checked_https_success_needs_a_final_status(self):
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
 ctx.lang=lang;const t=ctx.catalog[lang];
 for(const [https,expected] of [
  [{ok:true},t.passed],[{ok:true,status_code:null},t.passed],
  [{checked:true,ok:true},t.checkUnavailable],
  [{checked:true,ok:true,status_code:null},t.checkUnavailable],
  [{checked:true,ok:true,status_code:undefined},t.checkUnavailable],
  [{checked:true,ok:true,status_code:200},t.passed+" · HTTP 200"],
  [{checked:true,ok:true,status_code:503},t.passed+" · HTTP 503"],
  [{checked:true,ok:true,status_code:101},t.checkUnavailable+" · HTTP 101"],
  [{checked:true,ok:true,status_code:"200"},t.checkUnavailable],
  [{checked:true,ok:false},t.failed],
  [{checked:true,ok:false,status_code:null},t.failed],
  [{checked:true,ok:false,status_code:200},t.checkUnavailable+" · HTTP 200"],
  [{checked:true,ok:false,status_code:503},t.checkUnavailable+" · HTTP 503"],
  [{checked:true,ok:false,status_code:101},t.failed+" · HTTP 101"],
  [{ok:false,status_code:503},t.failed+" · HTTP 503"],
  [{checked:false,ok:true,status_code:200},t.checkUnavailable+" · HTTP 200"],
  [{checked:true,status_code:200},t.checkUnavailable+" · HTTP 200"]
 ]){
  const data={status:"limited",checks:{dns:{ok:true},tcp_443:{open:true},https}};
  const original=JSON.stringify(data);
  ctx.completed={kind:"result",data};
  ctx.showCompleted(t);
  assert.equal(cells[0].textContent,t.passed,lang);
  assert.equal(cells[1].textContent,t.passed,lang);
  assert.equal(cells[2].textContent,expected,lang+" "+JSON.stringify(https));
  assert.equal(cells[3].textContent,"Ping fixture",lang);
  assert.equal(JSON.stringify(data),original,lang);
  assert.equal($("resultTitle").textContent,t.limited,lang);
 }
}

'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
