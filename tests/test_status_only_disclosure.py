"""Closing the local share panel invalidates stale copy feedback, not its data."""
import shutil
import subprocess
import unittest
from pathlib import Path


class StatusOnlyDisclosureTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node is needed for isolated UI script test")
    def test_late_copy_completion_does_not_label_reopened_share_panel(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const copy=html.slice(html.indexOf("async function copyStatusOnly("),html.indexOf("function downloadStatusOnly("));
const toggleStart=html.indexOf("function clearStatusOnlySession(");
const toggleEnd=html.indexOf("async function copyStatusOnly(",toggleStart);
assert.ok(toggleStart>=0&&toggleEnd>toggleStart);
const toggle=html.slice(toggleStart,toggleEnd);
assert.ok(html.includes('$("statusOnly").addEventListener("toggle",statusOnlyDisclosureChanged)'));
(async()=>{
 const share={open:true,hidden:false},text={value:'fixed canonical payload'};
 let resolve;
 const ctx={completed:{kind:"result"},statusOnlyRevision:0,statusOnlyFeedback:"",
  $:name=>name==="statusOnly"?share:text,
  statusOnlyFormat:()=>"json",
  openStatusOnlyPayload:()=>share.open&&!share.hidden?text.value:"",
  updateStatusOnlyFeedback(){},
  navigator:{clipboard:{writeText(value){assert.equal(value,text.value);return new Promise(r=>resolve=r)}}}
 };
 vm.createContext(ctx);vm.runInContext(copy+toggle,ctx);
 const pending=ctx.copyStatusOnly();
 share.open=false;ctx.statusOnlyDisclosureChanged();
 share.open=true;ctx.statusOnlyDisclosureChanged();
 resolve();await pending;
 assert.equal(ctx.statusOnlyFeedback,"");
 assert.equal(text.value,"fixed canonical payload");
 const next=ctx.copyStatusOnly();resolve();await next;
 assert.equal(ctx.statusOnlyFeedback,"statusOnlyCopied");
})().catch(e=>{console.error(e);process.exitCode=1});
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipUnless(shutil.which("node"), "Node needed for isolated UI script test")
    def test_new_copy_clears_previous_feedback_and_supersedes_pending_copy(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const copy=html.slice(html.indexOf("async function copyStatusOnly("),html.indexOf("function downloadStatusOnly("));
(async()=>{
 const share={open:true,hidden:false},pending=[],updates=[];
 const ctx={completed:{kind:"result"},statusOnlyRevision:0,statusOnlyFeedback:"statusOnlyCopied",
  $:()=>share,statusOnlyFormat:()=>"json",
  openStatusOnlyPayload:()=>share.open&&!share.hidden?"fixed":"",
  updateStatusOnlyFeedback(){updates.push(ctx.statusOnlyFeedback)},
  navigator:{clipboard:{writeText(value){assert.equal(value,"fixed");return new Promise((resolve,reject)=>pending.push({resolve,reject}))}}}
 };
 vm.createContext(ctx);vm.runInContext(copy,ctx);
 const first=ctx.copyStatusOnly();
 assert.equal(ctx.statusOnlyFeedback,"");assert.deepEqual(updates,[""]);
 const second=ctx.copyStatusOnly();
 assert.equal(ctx.statusOnlyFeedback,"");assert.equal(pending.length,2);
 pending[0].resolve();await first;
 assert.equal(ctx.statusOnlyFeedback,"");
 pending[1].reject(new Error("mock clipboard denied"));await second;
 assert.equal(ctx.statusOnlyFeedback,"statusOnlyCopyUnavailable");
 const third=ctx.copyStatusOnly();assert.equal(ctx.statusOnlyFeedback,"");
 pending[2].resolve();await third;
 assert.equal(ctx.statusOnlyFeedback,"statusOnlyCopied");
 share.open=false;await ctx.copyStatusOnly();
 assert.equal(pending.length,3);assert.equal(ctx.statusOnlyFeedback,"statusOnlyCopied");
})().catch(e=>{console.error(e);process.exitCode=1});
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipUnless(shutil.which("node"), "Node needed for isolated UI script test")
    def test_coalesced_close_and_reopen_still_invalidates_pending_feedback(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const start=html.indexOf("function clearStatusOnlySession(");
const end=html.indexOf("async function copyStatusOnly(",start);
const copyEnd=html.indexOf("function finishDownload(",end);
assert.ok(start>=0&&end>start&&copyEnd>end);
const source=html.slice(start,copyEnd);
(async()=>{
 const share={open:true,hidden:false},pending=[],updates=[];
 let observe,config;
 const ctx={completed:{kind:"result"},statusOnlyRevision:0,statusOnlyFeedback:"statusOnlyCopied",
  $:()=>share,statusOnlyFormat:()=>"json",
  openStatusOnlyPayload:()=>share.open&&!share.hidden?"fixed":"",
  updateStatusOnlyFeedback(){updates.push(ctx.statusOnlyFeedback)},
  navigator:{clipboard:{writeText(value){assert.equal(value,"fixed");return new Promise(resolve=>pending.push(resolve))}}},
  MutationObserver:class{constructor(callback){observe=callback}observe(node,options){
    assert.equal(node,share);config=options
  }}
 };
 vm.createContext(ctx);vm.runInContext(source,ctx);
 if(typeof ctx.watchStatusOnlyDisclosure==="function"){
  assert.ok(html.includes("watchStatusOnlyDisclosure();"));
  ctx.watchStatusOnlyDisclosure();
  assert.equal(config.attributeOldValue,true);assert.equal(config.attributes,true);
  assert.deepEqual(Array.from(config.attributeFilter),["open"]);
 }
 const first=ctx.copyStatusOnly();
 // A native toggle event may be coalesced; its final state is open.
 share.open=false;share.open=true;
 observe?.([{attributeName:"open",oldValue:""},{attributeName:"open",oldValue:null}]);
 ctx.statusOnlyDisclosureChanged();
 pending.shift()();await first;
 assert.equal(ctx.statusOnlyFeedback,"");
 const next=ctx.copyStatusOnly();
 // Opening only or unrelated attributes must not invalidate new feedback.
 observe([{attributeName:"open",oldValue:null}]);
 observe([{attributeName:"open",oldValue:""}]); // value-only mutation, remains open
 pending.shift()();await next;
 assert.equal(ctx.statusOnlyFeedback,"statusOnlyCopied");
 const copy=ctx.copyStatusOnly();
 share.open=false;observe([{attributeName:"open",oldValue:""}]);
 ctx.statusOnlyDisclosureChanged();
 pending.shift()();await copy;
 assert.equal(ctx.statusOnlyFeedback,"");
 // Optional observer registration must never block the native toggle fallback.
 for(const mode of ["missing","constructor","observe"]){
  ctx.MutationObserver=mode==="missing"?undefined:class{
   constructor(){if(mode==="constructor")throw Error("fixture")}
   observe(){throw Error("fixture")}
  };
  assert.doesNotThrow(()=>ctx.watchStatusOnlyDisclosure());
 }
})().catch(e=>{console.error(e);process.exitCode=1});
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
