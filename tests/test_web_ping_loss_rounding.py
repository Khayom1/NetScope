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
const wordsStart=html.indexOf("const words={"),wordsEnd=html.indexOf("\n};",wordsStart)+2;
assert.ok(wordsStart>=0&&wordsEnd>wordsStart);
const ctx={lang:"en",serviceRateLimitMessage:"fixture"};
vm.createContext(ctx);vm.runInContext(html.slice(wordsStart,wordsEnd+1)+html.slice(start,end)+"\nthis.catalog=words;",ctx);
const t={noReply:"no reply",partialLoss:"partial",passed:"passed",checkUnavailable:"unavailable",
 pingMeasuredError:"measured despite error",pingTimingOnly:"timing recorded",pingZeroLossUnknown:"zero loss recorded; command outcome unknown",pingFinishedNoMeasurements:"command finished; measurements unavailable"};
for(const lang of ["en","tg","ru","uz-Latn","tr","es","fr","de","pt","it","id","az","zh","hi","ja"]){
 ctx.lang=lang;
 const pack=ctx.catalog[lang];
 assert.ok(pack.pingMeasuredError&&pack.pingTimingOnly&&pack.pingZeroLossUnknown);
 assert.ok(pack.pingFinishedNoMeasurements,lang);
 assert.notEqual(pack.pingFinishedNoMeasurements,pack.checkUnavailable);
 assert.notEqual(pack.pingFinishedNoMeasurements,pack.passed);
 assert.ok(pack.pingInterrupted&&pack.pingInterruptedMeasured,lang);
 assert.notEqual(pack.pingInterrupted,pack.pingInterruptedMeasured);
 assert.notEqual(pack.pingInterrupted,pack.checkUnavailable);
 if(lang!=="en"){
  assert.notEqual(pack.pingInterrupted,ctx.catalog.en.pingInterrupted);
  assert.notEqual(pack.pingInterruptedMeasured,ctx.catalog.en.pingInterruptedMeasured);
 }
 for(const statistics of [undefined,{}, {packet_loss_percent:"0"}, {avg_ms:1}]){
  assert.equal(ctx.pingStatus({ok:false,returncode:-15,statistics},pack),pack.pingInterrupted,lang);
  assert.equal(ctx.pingStatus({ok:true,returncode:-15,statistics},pack),pack.checkUnavailable,lang);
 }
 assert.equal(ctx.pingStatus({ok:false,returncode:-15,statistics:{packet_loss_percent:0}},pack),pack.pingInterruptedMeasured,lang);
 assert.equal(ctx.pingStatus({ok:false,returncode:-15,statistics:{min_ms:1,avg_ms:2,max_ms:3}},pack),pack.pingInterruptedMeasured,lang);
 assert.equal(ctx.pingStatus({ok:false,returncode:-15,statistics:{packet_loss_percent:100}},pack),pack.noReply+" · "+pack.pingInterrupted,lang);
 const partial=ctx.pingStatus({ok:false,returncode:1,statistics:{packet_loss_percent:25}},pack);
 assert.equal(ctx.pingStatus({ok:false,returncode:-15,statistics:{packet_loss_percent:25}},pack),partial+" · "+pack.pingInterrupted,lang);
 if(lang!=="en")assert.notEqual(pack.pingFinishedNoMeasurements,ctx.catalog.en.pingFinishedNoMeasurements);
 for(const statistics of [undefined,{}, {packet_loss_percent:"0"},{avg_ms:1}]){
  assert.equal(ctx.pingStatus({ok:true,returncode:0,statistics},t),"command finished; measurements unavailable",lang);
  assert.equal(ctx.pingStatus({ok:true,statistics},t),"unavailable",lang);
  assert.equal(ctx.pingStatus({ok:false,returncode:1,statistics},t),"unavailable",lang);
  assert.equal(ctx.pingStatus({ok:true,returncode:"0",statistics},t),"unavailable",lang);
 }
 assert.notEqual(pack.pingZeroLossUnknown,pack.passed);
 assert.notEqual(pack.pingZeroLossUnknown,pack.checkUnavailable);
 if(lang!=="en")assert.notEqual(pack.pingZeroLossUnknown,ctx.catalog.en.pingZeroLossUnknown);
 assert.notEqual(pack.pingMeasuredError,pack.checkUnavailable);
 if(lang!=="en")assert.notEqual(pack.pingMeasuredError,ctx.catalog.en.pingMeasuredError);
 const fmt=new Intl.NumberFormat([lang,"en"],{style:"percent",maximumFractionDigits:2});
 const local=value=>lang==="tg"?fmt.format(value).replace(".",","):fmt.format(value);
 const get=(loss,ok=true)=>ctx.pingStatus({statistics:{packet_loss_percent:loss},ok},t);
 assert.equal(get(0.00001),"partial (<"+local(0.0001)+")",lang);
 assert.equal(get(99.99999),"partial (>"+local(0.9999)+")",lang);
 assert.equal(get(25.125),"partial ("+local(0.25125)+")",lang);
 assert.equal(get(0),"passed");assert.equal(get(100),"no reply");
 assert.equal(get(0,false),"measured despite error");
 for(const [ok,returncode] of [[true,1],[false,0],[true,2],[true,-9]]){
  assert.equal(ctx.pingStatus({ok,returncode,statistics:{packet_loss_percent:0}},t),
    "zero loss recorded; command outcome unknown",lang);
 }
 // An absent code remains compatible with older reports; an explicit
 // malformed code cannot confirm a native command outcome.
 for(const returncode of [null,"0","1",false,[],{},1.5,NaN,Infinity,Number.MAX_SAFE_INTEGER+1]){
  for(const ok of [true,false]){
   assert.equal(ctx.pingStatus({ok,returncode,statistics:{packet_loss_percent:0}},t),
     "zero loss recorded; command outcome unknown",lang);
   assert.equal(ctx.pingStatus({ok,returncode,statistics:{min_ms:1,avg_ms:2,max_ms:3}},t),
     "timing recorded",lang);
   assert.equal(ctx.pingStatus({ok,returncode,statistics:{packet_loss_percent:100}},t),"no reply",lang);
  }
 }
 assert.equal(ctx.pingStatus({ok:true,returncode:0,statistics:{packet_loss_percent:0}},t),"passed");
 assert.equal(ctx.pingStatus({ok:false,returncode:1,statistics:{packet_loss_percent:0}},t),"measured despite error");

 for(const unknown of [null,undefined,"true","false",0,1,{}])
  assert.equal(ctx.pingStatus({statistics:{packet_loss_percent:0},ok:unknown},t),
    "zero loss recorded; command outcome unknown",lang);
 const timing={min_ms:1,avg_ms:2,max_ms:3};
 assert.equal(ctx.pingStatus({ok:false,statistics:timing},t),"measured despite error");
 assert.equal(ctx.pingStatus({ok:true,statistics:timing},t),"timing recorded");
 assert.equal(ctx.pingStatus({ok:false,returncode:0,statistics:timing},t),"timing recorded");
 assert.equal(ctx.pingStatus({ok:false,returncode:2,statistics:timing},t),"measured despite error");
 // Simultaneous coherent reply timing and 100% loss conflict. Keep
 // the recorded evidence unchanged and do not assert either outcome.
 for(const ok of [true,false,undefined]){
  const value={ok,statistics:{...timing,packet_loss_percent:100}};
  const before=JSON.stringify(value);
  assert.equal(ctx.pingStatus(value,t),"unavailable",lang);
  assert.equal(JSON.stringify(value),before);
 }
 assert.equal(ctx.pingStatus({ok:false,returncode:-15,statistics:{...timing,packet_loss_percent:100}},pack),
   pack.checkUnavailable+" · "+pack.pingInterrupted,lang);
 assert.equal(ctx.pingStatus({ok:false,statistics:{avg_ms:2,packet_loss_percent:100}},t),"no reply");
 for(const invalid of [{avg_ms:2},{min_ms:3,avg_ms:2,max_ms:4},{min_ms:-1,avg_ms:2,max_ms:3},
   {min_ms:0,avg_ms:2,max_ms:"3"},{min_ms:0,avg_ms:2,max_ms:Infinity}])
  assert.equal(ctx.pingStatus({ok:false,statistics:invalid},t),"unavailable");
 for(const invalid of [undefined,null,"0",NaN,Infinity,-1,101])
  assert.equal(get(invalid),"unavailable");
 // A missing or throwing Intl implementation must not break report rendering.
 const original=vm.runInContext("Intl",ctx);
 for(const unavailable of [undefined,null,{}, {NumberFormat(){throw Error("unsupported")}},
                           {NumberFormat:class{constructor(){throw Error("restricted")}}}]){
  ctx.Intl=unavailable;
  const separator=lang==="tg"?",":".";
  assert.equal(get(0.00001),"partial (<0"+separator+"01%)",lang);
  assert.equal(get(99.99999),"partial (>99"+separator+"99%)",lang);
  assert.equal(get(25.125),"partial (25"+separator+"13%)",lang);
  assert.equal(get(0),"passed",lang);
  assert.equal(get(100),"no reply",lang);
  assert.equal(ctx.pingStatus({ok:false,returncode:-15,statistics:{packet_loss_percent:25}},pack),
   pack.partialLoss+" (25%) · "+pack.pingInterrupted,lang);
 }
 ctx.Intl=original;
}
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
