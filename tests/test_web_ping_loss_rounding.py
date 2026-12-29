"""Verify loss-card rounding without network requests or a browser."""
import shutil
import subprocess
import unittest
from pathlib import Path


class WebPingLossRoundingTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node needed for isolated UI test")
    def test_nonzero_partial_loss_never_displays_zero_or_all_packets(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const start=html.indexOf("function pingStatus("),end=html.indexOf("function showCompleted(",start);
assert.ok(start>=0&&end>start);
const ctx={lang:"en"};vm.createContext(ctx);vm.runInContext(html.slice(start,end),ctx);
const t={noReply:"no reply",partialLoss:"partial",passed:"passed",pingUnavailable:"unavailable"};
for(const lang of ["en","tg","ru","uz","tr","es","fr","de","pt","it","id","az","zh","hi","ja"]){
 ctx.lang=lang;
 const fmt=new Intl.NumberFormat([lang,"en"],{style:"percent",maximumFractionDigits:2});
 const local=value=>lang==="tg"?fmt.format(value).replace(".",","):fmt.format(value);
 const get=(loss,ok=true)=>ctx.pingStatus({statistics:{packet_loss_percent:loss},ok},t);
 assert.equal(get(0.00001),"partial (<"+local(0.0001)+")",lang);
 assert.equal(get(99.99999),"partial (>"+local(0.9999)+")",lang);
 assert.equal(get(25.125),"partial ("+local(0.25125)+")",lang);
 assert.equal(get(0),"passed");assert.equal(get(100),"no reply");
 assert.equal(get(0,false),"unavailable");
 for(const invalid of [undefined,null,"0",NaN,Infinity,-1,101])
  assert.equal(get(invalid),"unavailable");
}
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
