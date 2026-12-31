"""DNS check cards must not assert outcomes contradicted by recorded address lists."""
import shutil
import subprocess
import unittest
from pathlib import Path


class WebDnsAddressEvidenceTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node needed for isolated UI test")
    def test_dns_addresses_are_consistent_with_recorded_outcome(self):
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
 for(const [dns,expected] of [
  [{ok:true},t.passed],[{ok:false},t.failed],
  [{ok:true,addresses:["192.0.2.1","2001:db8::1"]},t.passed],
  [{ok:false,addresses:[]},t.failed],
  [{ok:true,addresses:[]},t.checkUnavailable],
  [{ok:false,addresses:["192.0.2.1"]},t.checkUnavailable],
  ...[null,undefined,false,42,"private-marker",{},[""],[" "],[42],["192.0.2.1",null]].flatMap(addresses=>[
   [{ok:true,addresses},t.checkUnavailable],[{ok:false,addresses},t.checkUnavailable]
  ]),
  [{addresses:["192.0.2.1"]},t.checkUnavailable],
  [{ok:"true",addresses:["192.0.2.1"]},t.checkUnavailable]
 ]){
  const data={status:"limited",checks:{dns,tcp_443:{open:true},https:{ok:false}}};
  const original=JSON.stringify(data);
  ctx.completed={kind:"result",data};
  ctx.showCompleted(t);
  assert.equal(cells[0].textContent,expected,lang+" "+JSON.stringify(dns));
  assert.equal(cells[1].textContent,t.passed,lang);
  assert.equal(cells[2].textContent,t.failed,lang);
  assert.equal(cells[3].textContent,"Ping fixture",lang);
  assert.equal(JSON.stringify(data),original,lang);
  assert.equal($("resultTitle").textContent,t.limited,lang);
 }
}

'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
