"""Offline synthetic input/change event parity; no browser or network."""
import shutil
import subprocess
import unittest
from pathlib import Path


class WebDraftChangeTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node needed for isolated UI fixture")
    def test_change_only_events_refresh_draft_and_validation_without_dispatch(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const section=(a,b)=>{const from=html.indexOf(a),to=html.indexOf(b,from);
 assert.ok(from>=0&&to>from);return html.slice(from,to)};
const nodes={};
function $(id){
 if(nodes[id])return nodes[id];
 let value="",hidden=true,writes=0;
 return nodes[id]={id,value:"",attrs:{},events:{},
  get hidden(){return hidden},set hidden(v){hidden=v;writes++},
  get textContent(){return value},set textContent(v){value=v;writes++},
  get writes(){return writes},
  getAttribute(k){return this.attrs[k]??null},
  hasAttribute(k){return Object.hasOwn(this.attrs,k)},
  setAttribute(k,v){this.attrs[k]=v;writes++},
  removeAttribute(k){delete this.attrs[k];writes++},
  addEventListener(kind,fn){(this.events[kind]??=[]).push(fn)},
  emit(kind){for(const cb of this.events[kind]??[])cb({target:this,type:kind})}
 };
}
let calls=0;
const ctx={$,lang:"en",words:{en:{draftNotice:"Draft not checked",emptyHost:"Host required"}},
 diagnose(){calls++},fetch(){throw new Error("unexpected fetch")}};
vm.createContext(ctx);
vm.runInContext(
 section("function updateDraftNotice(","function updateLanguageNotes(")+
 section("function showHostError(","function updateDownloadFeedback(")+
 section('$("target").addEventListener("keydown",',"// Holding Enter must not repeatedly export"),ctx);
const target=$("target"),result=$("result"),notice=$("resultDraft"),live=$("draftStatus");
$("resultTargetHost").textContent="first.invalid";
$("raw").textContent='{"host":"first.invalid","status":"limited"}';
const committed=$("raw").textContent;
const stable=()=>[target.writes,result.writes,notice.writes,live.writes,$("targetError").writes];
for(const event of ["input","change"]){
 target.value="first.invalid";ctx.updateDraftNotice();
 target.value="second.invalid";target.emit(event);
 assert.equal(notice.hidden,false,event+" draft warning");
 assert.equal(live.textContent,"Draft not checked");
 assert.equal(result.getAttribute("aria-describedby"),"resultTarget resultDraft");
 const draftWrites=stable();target.emit(event);assert.deepEqual(stable(),draftWrites,event+" repeated draft");
 target.value="first.invalid";target.emit(event);
 assert.equal(notice.hidden,true,event+" restored draft");
 assert.equal(live.textContent,"");
 assert.equal(result.getAttribute("aria-describedby"),"resultTarget");
 target.value="";ctx.showHostError(ctx.words.en);target.emit(event);
 assert.equal(target.getAttribute("aria-invalid"),"true",event+" blank remains invalid");
 assert.equal(target.getAttribute("aria-describedby"),"targetError");
 target.value="first.invalid";target.emit(event);
 assert.equal(target.getAttribute("aria-invalid"),null,event+" corrected invalid state");
 assert.equal(target.getAttribute("aria-describedby"),null);
 assert.equal($("targetError").textContent,"");
 const validWrites=stable();target.emit(event);assert.deepEqual(stable(),validWrites,event+" repeated valid");
 assert.equal($("resultTargetHost").textContent,"first.invalid");
 assert.equal($("raw").textContent,committed);
 assert.equal(calls,0,event+" must not run diagnosis");
}
'''
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(page)],
            capture_output=True, text=True, timeout=10, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
