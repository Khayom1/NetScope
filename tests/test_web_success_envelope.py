"""A malformed local reply cannot become an exportable completed report."""
import shutil
import subprocess
import unittest
from pathlib import Path


class WebSuccessEnvelopeTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node needed for isolated UI test")
    def test_requires_literal_success_and_well_formed_findings(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const start=html.indexOf("async function diagnose(){");
const end=html.indexOf('$("language").addEventListener',start);
assert.ok(start>=0&&end>start);
async function run(body,ok=true){
 const nodes={},$=id=>nodes[id]??={value:"fixture.invalid",style:{},attrs:{},
  getAttribute(k){return this.attrs[k]},setAttribute(k,v){this.attrs[k]=v},
  removeAttribute(k){delete this.attrs[k]},replaceChildren(){},focus(){}};
 let renders=0,shares=0,requests=0;
 const ctx={$,lang:"en",words:{en:{}},diagnosticLocales:["en","ru","tg"],
  reportLanguage:"",completed:null,resultCleared:false,
  serviceRateLimitMessage:"fixture",updateLanguageNotes(){},updateDraftNotice(){},
  clearHostError(){},clearResultContents(){},showChecking(){},showCompleted(){},
  setActionLabel(){},node(){return {}},showStatusOnly(){shares++},
  render(data){renders++;ctx.completed={kind:"result",data}},
  async fetch(){requests++;return {ok,status:200,json:async()=>body}}};
 vm.createContext(ctx);vm.runInContext(html.slice(start,end),ctx);
 await ctx.diagnose();
 assert.equal(requests,1);
 assert.equal($("result").attrs["aria-busy"],"false");
 assert.equal($("diagnose").attrs["aria-disabled"],undefined);
 return {ctx,renders,shares};
}
(async()=>{
 for(const body of [null,{}, {ok:"true",result:{}}, {ok:1,result:{}},
  {ok:true,result:null}, {ok:true,result:[]}, {ok:true,result:"report"},
  {ok:true,result:7}, {ok:true},
  {ok:true,result:{status:"healthy",checks:{}}},
  {ok:true,result:{status:"healthy",findings:null}},
  {ok:true,result:{status:"healthy",findings:{}}},
  {ok:true,result:{status:"healthy",findings:[null]}},
  {ok:true,result:{status:"healthy",findings:[{title:"valid",why:"valid",action:"valid"},{}]}},
  {ok:true,result:{status:"healthy",findings:[{title:"valid",why:12,action:"valid"}]}},
  {ok:true,result:{status:"healthy",findings:[{title:"valid",why:"valid",action:["bad"]}]}}]){
  const result=await run(body);
  assert.equal(result.renders,0);assert.equal(result.shares,0);
  assert.equal(result.ctx.completed.kind,"error");
  assert.equal(result.ctx.completed.reason,"invalidReply");
  assert.equal(result.ctx.reportLanguage,"");
 }
 const report={status:"healthy",checks:{},findings:[]};
 const result=await run({ok:true,result:report});
 assert.equal(result.renders,1);assert.equal(result.shares,1);
 assert.equal(result.ctx.completed.data,report);
 const withFindings={...report,findings:[{title:"Local finding",why:"Reason",action:"Try this"}]};
 const okay=await run({ok:true,result:withFindings});
 assert.equal(okay.renders,1);assert.equal(okay.shares,1);
 assert.equal(okay.ctx.completed.data,withFindings);
 const failed=await run({ok:true,result:report},false);
 assert.equal(failed.renders,0);assert.equal(failed.shares,0);
})().catch(e=>{console.error(e);process.exitCode=1});
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
