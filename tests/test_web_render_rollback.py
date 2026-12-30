"""An interrupted report render must never leave a partial export visible."""
import shutil
import subprocess
import unittest
from pathlib import Path


class WebRenderRollbackTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node needed for isolated UI test")
    def test_render_failure_clears_partial_report_and_allows_next_diagnosis(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const clearStart=html.indexOf("function clearResultContents("),clearEnd=html.indexOf("function downloadReport(",clearStart);
const start=html.indexOf("function dismissResult(){"),end=html.indexOf('$("language").addEventListener',start);
assert.ok(clearStart>=0&&clearEnd>clearStart&&start>=0&&end>start);
const nodes={},$=id=>nodes[id]??={value:"fixture.invalid",textContent:"",hidden:true,open:false,
 children:[],attrs:{},style:{removeProperty(){}},getAttribute(k){return this.attrs[k]},
 setAttribute(k,v){this.attrs[k]=v},removeAttribute(k){delete this.attrs[k]},
 replaceChildren(...values){this.children=values},focus(){}};
const data={status:"healthy",host:"fixture.invalid",findings:[],checks:{}};
let shouldThrow=true,requests=0,shares=0;
const ctx={$,lang:"en",words:{en:{resultCleared:"Result cleared."}},diagnosticLocales:["en","ru","tg"],reportLanguage:"",
 completed:null,resultCleared:false,serviceRateLimitMessage:"fixture",updateLanguageNotes(){},
 updateDraftNotice(){},clearHostError(){},showChecking(){},showCompleted(){},setActionLabel(){},node(){return {}},
 clearRawReportSelection(){},downloadFeedback:"",statusOnlyRevision:0,statusOnlyFeedback:"",
 updateDownloadFeedback(){},updateStatusOnlyPresentation(){},showStatusOnly(){shares++},
 async fetch(){requests++;return {ok:true,status:200,json:async()=>({ok:true,result:data})}},
 render(report){
  ctx.completed={kind:"result",data:report};
  $("checks").children=["partial"];
  $("raw").textContent=JSON.stringify(report);
  $("details").hidden=false;
  $("details").open=true;
  if(shouldThrow){
   $("statusOnly").hidden=false;$("statusOnly").open=true;
   $("statusOnlyText").value="fixture partial";
   $("copyStatusOnly").disabled=false;$("downloadStatusOnly").disabled=false;
   ctx.downloadFeedback="downloadRequested";ctx.statusOnlyFeedback="statusOnlyCopied";
   throw Error("synthetic interrupted renderer");
  }
 }};
// An optional height reset may fail in a restricted WebView. The clear
// and both diagnosis outcomes must still complete.
$("statusOnlyText").style.removeProperty=()=>{throw Error("restricted preview style")};
// DOM visibility is independent of optional CSSOM mutation.
Object.defineProperty($("result"),"style",{get(){throw Error("restricted result style")}});
let focusCount=0;$("diagnose").focus=()=>{focusCount++};
assert.ok(html.includes('id="result" aria-labelledby="resultTitle" aria-describedby="resultTarget" hidden>'));
assert.ok(html.includes(".result[hidden]{display:none}"));
vm.createContext(ctx);vm.runInContext(html.slice(clearStart,clearEnd)+html.slice(start,end),ctx);
(async()=>{
 await ctx.diagnose();
 assert.equal(requests,1);assert.equal(shares,0);
 assert.equal(ctx.completed.kind,"error");assert.equal(ctx.completed.reason,"invalidReply");
 assert.equal(ctx.reportLanguage,"");
 assert.deepEqual($("checks").children,[]);
 assert.equal($("raw").textContent,"");
 assert.equal($("details").hidden,true);assert.equal($("details").open,false);
 assert.equal($("statusOnly").hidden,true);assert.equal($("statusOnly").open,false);
 assert.equal($("statusOnlyText").value,"");
 for(const id of ["copyStatusOnly","downloadStatusOnly","statusOnlyFormat"])assert.equal($(id).disabled,true);
 assert.equal(ctx.downloadFeedback,"");assert.equal(ctx.statusOnlyFeedback,"");
 assert.equal($("result").attrs["aria-busy"],"false");
 assert.equal($("result").hidden,false);
 assert.equal($("diagnose").attrs["aria-disabled"],undefined);
 assert.equal($("clearResult").hidden,false);
 shouldThrow=false;
 await ctx.diagnose();
 assert.equal(requests,2);assert.equal(shares,1);
 assert.equal(ctx.completed.kind,"result");assert.equal(ctx.completed.data,data);
 assert.equal($("raw").textContent,JSON.stringify(data));
 assert.equal($("details").hidden,false);
 assert.equal($("result").hidden,false);
 ctx.dismissResult();
 assert.equal(ctx.completed,null);assert.equal($("result").hidden,true);
 assert.equal($("raw").textContent,"");assert.equal($("statusOnlyText").value,"");
 assert.equal($("details").hidden,true);assert.equal($("statusOnly").hidden,true);
 assert.equal($("result").attrs["aria-busy"],undefined);
 assert.equal($("diagnosisStatus").textContent,"Result cleared.");assert.equal(focusCount,1);
 assert.equal(requests,2);
 await ctx.diagnose();
 assert.equal(requests,3);assert.equal($("result").hidden,false);
 assert.equal(ctx.completed.kind,"result");
})().catch(e=>{console.error(e);process.exitCode=1});
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
