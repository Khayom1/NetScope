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
async function run(body,ok=true,status=ok?200:400){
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
  async fetch(){requests++;return {ok,status,json:async()=>body}}};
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
  {ok:true,result:{status:"healthy",findings:[],checks:[]}},
  {ok:true,result:{status:"healthy",findings:[],checks:"malformed"}},
  {ok:true,result:{status:"healthy",findings:[],checks:12}},
  {ok:true,result:{status:"healthy",findings:[],checks:false}},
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
 // A malformed measurement record cannot turn into a completed report
 // just because the surrounding response claims a healthy status.
 for(const key of ["dns","tcp_443","https","ping"]){
  for(const check of ["invalid",7,false,[],[{}]]){
   const invalid=await run({ok:true,result:{status:"healthy",checks:{[key]:check},findings:[]}});
   assert.equal(invalid.renders,0);assert.equal(invalid.shares,0);
   assert.equal(invalid.ctx.completed.kind,"error");
   assert.equal(invalid.ctx.completed.reason,"invalidReply");
   assert.equal(invalid.ctx.reportLanguage,"");
  }
 }
 // A scalar or array in the known nested statistics container is also
 // malformed. Unknown individual metrics must remain available as raw evidence.
 for(const statistics of ["invalid",0,12,false,true,[],[{}]]){
  const invalid=await run({ok:true,result:{status:"healthy",checks:{ping:{statistics}},findings:[]}});
  assert.equal(invalid.renders,0);assert.equal(invalid.shares,0);
  assert.equal(invalid.ctx.completed.kind,"error");assert.equal(invalid.ctx.completed.reason,"invalidReply");
  assert.equal(invalid.ctx.reportLanguage,"");
 }
 for(const statistics of [undefined,null,{}, {packet_loss_percent:"unknown",future_metric:[]}]){
  const data={status:"limited",checks:{ping:{statistics}},findings:[]};
  const valid=await run({ok:true,result:data});
  assert.equal(valid.renders,1);assert.equal(valid.shares,1);
  assert.equal(valid.ctx.completed.data,data);
 }
 // Blank required prose is not an actual finding or a usable action.
 for(const key of ["title","why","action"]){
  for(const blank of [""," ","\t\r\n","\u00a0","\u3000","\ufeff"]){
   const malformed={title:"Local finding",why:"Recorded reason",action:"Try this",[key]:blank};
   const invalid=await run({ok:true,result:{status:"limited",checks:{},findings:[malformed]}});
   assert.equal(invalid.renders,0);assert.equal(invalid.shares,0);
   assert.equal(invalid.ctx.completed.kind,"error");
   assert.equal(invalid.ctx.completed.reason,"invalidReply");
   assert.equal(invalid.ctx.completed.detail,"");
   assert.equal(invalid.ctx.reportLanguage,"");
  }
 }
 // Meaningful prose in other scripts and surrounding whitespace is
 // preserved exactly in the report, rather than trimmed or translated.
 for(const finding of [
  {title:"  Сабаб  ",why:"Шарҳи сабтшуда",action:"\nСанҷед\t"},
  {title:"\u3000結果\u3000",why:"記録された理由",action:"確認する"},
  {title:"عنوان",why:"سبب مسجل",action:"تحقق"}
 ]){
  const data={status:"limited",checks:{},findings:[finding]};
  const original=JSON.stringify(data);
  const valid=await run({ok:true,result:data});
  assert.equal(valid.renders,1);assert.equal(valid.shares,1);
  assert.equal(JSON.stringify(valid.ctx.completed.data),original);
 }
 const report={status:"healthy",checks:{},findings:[]};
 const result=await run({ok:true,action:"diagnose",result:report});
 assert.equal(result.renders,1);assert.equal(result.shares,1);
 assert.equal(result.ctx.completed.data,report);
 // Older/missing measurement data is still unavailable, not a failed request.
 for(const checks of [undefined,null,{dns:null},{dns:{ok:"unknown"}},
  {tcp_443:{open:false},https:null,ping:{},future_extension:[1,2]}]){
  const partial={status:"limited",checks,findings:[]};
  const okay=await run({ok:true,result:partial});
  assert.equal(okay.renders,1);assert.equal(okay.shares,1);
  assert.equal(okay.ctx.completed.data,partial);
 }

 // The service preserves the submitted trimmed host. Older replies may
 // omit the label, but an explicit contradictory label cannot be shared.
 const matched={...report,host:"fixture.invalid"};
 const confirmed=await run({ok:true,action:"diagnose",result:matched});
 assert.equal(confirmed.renders,1);assert.equal(confirmed.shares,1);
 assert.equal(confirmed.ctx.completed.data,matched);
 for(const host of ["other.invalid","",null,12,true,[],{}, " fixture.invalid "]){
  const mismatch=await run({ok:true,action:"diagnose",result:{...report,host}});
  assert.equal(mismatch.renders,0);assert.equal(mismatch.shares,0);
  assert.equal(mismatch.ctx.completed.kind,"error");
  assert.equal(mismatch.ctx.completed.reason,"invalidReply");
  assert.equal(mismatch.ctx.completed.detail,"");
  assert.equal(mismatch.ctx.reportLanguage,"");
 }
 const withFindings={...report,findings:[{title:"Local finding",why:"Reason",action:"Try this"}]};
 const okay=await run({ok:true,result:withFindings});
 assert.equal(okay.renders,1);assert.equal(okay.shares,1);
 assert.equal(okay.ctx.completed.data,withFindings);
 for(const [body,goodHttp,status] of [
  [{ok:true,result:null,error:"synthetic malformed detail"},true,200],
  [{ok:true,result:report,error:"synthetic contradictory detail"},true,200],
  [{ok:true,result:report,error:{message:"synthetic detail"}},true,200],
  [{ok:true,result:report,error:""},true,200],
  [{ok:true,result:report,action:"ping"},true,200],
  [{ok:true,result:report,action:17},true,200],
  [{ok:true,result:report,action:""},true,200],
  [{ok:false,error:"synthetic contradictory detail"},true,200],
  [{ok:true,result:report,error:"synthetic contradictory detail"},false,500],
  [{error:"synthetic missing marker"},false,400],
  [{ok:"false",error:"synthetic nonboolean marker"},false,400],
  [{ok:true,error:"fixture"},false,429],
  // A failed response cannot simultaneously contain a result or another action.
  [{ok:false,result:report,error:"synthetic incompatible result"},false,400],
  [{ok:false,result:[],error:"synthetic invalid result"},false,400],
  [{ok:false,result:0,error:"synthetic invalid result"},false,400],
  [{ok:false,action:"ping",error:"synthetic other action"},false,400],
  [{ok:false,action:12,error:"synthetic malformed action"},false,400],
  [{ok:false,action:"",error:"synthetic empty action"},false,400],
  [{ok:false,result:report,error:"fixture"},false,429],
  [{ok:false,action:"ping",error:"fixture"},false,429],
 ]){
  const invalid=await run(body,goodHttp,status);
  assert.equal(invalid.renders,0);assert.equal(invalid.shares,0);
  assert.equal(invalid.ctx.completed.reason,"invalidReply");
  assert.equal(invalid.ctx.completed.detail,"");
  assert.equal(invalid.ctx.completed.messageNode.lang,undefined);
 }
 const actualError=await run({ok:false,error:"Invalid request."},false,400);
 assert.equal(actualError.ctx.completed.detail,"Invalid request.");
 assert.equal(actualError.ctx.completed.messageNode.lang,"en");
 const legacy=await run({ok:false,result:null,action:"diagnose",error:"Invalid request."},false,400);
 assert.equal(legacy.ctx.completed.detail,"Invalid request.");
 assert.equal(legacy.ctx.completed.messageNode.lang,"en");
 const rate=await run({ok:false,error:"fixture"},false,429);
 assert.equal(rate.ctx.completed.reason,"rateLimited");
 assert.equal(rate.ctx.completed.detail,"");
 const failed=await run({ok:true,result:report},false);
 assert.equal(failed.renders,0);assert.equal(failed.shares,0);
})().catch(e=>{console.error(e);process.exitCode=1});
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
