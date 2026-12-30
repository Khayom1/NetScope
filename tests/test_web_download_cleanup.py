"""Temporary export cleanup cannot change the recorded request outcome."""
import shutil
import subprocess
import unittest
from pathlib import Path


class WebDownloadCleanupTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node needed for isolated UI test")
    def test_cleanup_failures_preserve_local_export_feedback(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
function section(start,end){const a=html.indexOf(start),b=html.indexOf(end,a);assert.ok(a>=0&&b>a);return html.slice(a,b)}
const code=section("function finishDownload(","function rawOwnsSelection(")+
 section("function downloadReport(","function dismissResult(");
for(const kind of ["full","json","text"]){
 for(const failure of ["none","create","append","click","remove","timer","revoke"]){
  let clicks=0,creates=0,removes=0,revokes=0,requests=0,updates=0,blob,link;
  const raw={textContent:'{"host":"fixture.invalid"}'};
  const payload=kind==="text"?"fixed status":"{\"status\":\"limited\"}";
  const ctx={completed:{kind:"result"},statusOnlyRevision:7,downloadFeedback:"",statusOnlyFeedback:"",
   $:id=>id==="raw"?raw:{hidden:false,open:true},
   statusOnlyFormat:()=>kind,openStatusOnlyPayload:()=>payload,
   updateDownloadFeedback(){updates++},updateStatusOnlyFeedback(){updates++},
   fetch(){requests++;throw Error("must not diagnose")},
   Blob:class{constructor(parts,options){blob={parts,options}}},
   URL:{createObjectURL(){creates++;if(failure==="create")throw Error("unavailable");return "blob:fixture"},
        revokeObjectURL(url){assert.equal(url,"blob:fixture");revokes++;if(failure==="revoke")throw Error("restricted")}},
   node(){return link={click(){clicks++;if(failure==="click")throw Error("restricted")},
                         remove(){removes++;if(failure==="remove")throw Error("restricted")}}},
   document:{body:{append(){if(failure==="append")throw Error("restricted")}}},
   setTimeout(fn,ms){assert.equal(ms,1000);if(failure==="timer")throw Error("restricted");fn()}};
  vm.createContext(ctx);vm.runInContext(code,ctx);
  if(kind==="full")ctx.downloadReport();else ctx.downloadStatusOnly();
  const failed=["create","append","click"].includes(failure);
  const feedback=kind==="full"?ctx.downloadFeedback:ctx.statusOnlyFeedback;
  assert.equal(feedback,failed?(kind==="text"?"statusOnlyTextDownloadUnavailable":"downloadUnavailable"):"downloadRequested");
  assert.equal(updates,1);assert.equal(requests,0);assert.equal(creates,1);
  assert.equal(clicks,["create","append"].includes(failure)?0:1);
  assert.equal(removes,failure==="create"?0:1);
  assert.equal(revokes,failure==="create"?0:1);
  assert.equal(blob.parts[0],kind==="full"?raw.textContent:payload);
  if(link)assert.equal(link.download,kind==="full"?"netscope-report.json":kind==="text"?"netscope-status.txt":"netscope-status.json");
  assert.equal(ctx.statusOnlyRevision,kind==="full"?7:8);
 }
}
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
