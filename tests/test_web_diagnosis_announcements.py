"""Routine UI refresh must not repeat pending/cleared diagnosis announcements."""
import shutil
import subprocess
import unittest
from pathlib import Path


class WebDiagnosisAnnouncementTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node needed for isolated UI fixture")
    def test_pending_or_cleared_refresh_only_announces_changed_text(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const wordsStart=html.indexOf("const words="),wordsEnd=html.indexOf("\n};",wordsStart)+2;
const start=html.indexOf("function setActionLabel("),end=html.indexOf("function applyTheme(",start);
const langStart=html.indexOf("function applyLanguage("),langEnd=html.indexOf("function node(",langStart);
assert.ok(start>=0&&end>start&&langStart>=0&&langEnd>langStart);
let busy=false,completedCalls=0,requests=0;
function make(){
 let text="",writes=0;
 return {get textContent(){return text},set textContent(value){text=value;writes++},
  get writes(){return writes},options:[{value:"dark"},{value:"light"},{value:"system"}],
  getAttribute(key){return key==="aria-busy"&&busy?"true":null},querySelector(){return make()}};
}
const nodes={},$=id=>nodes[id]??=make();
const ctx={serviceRateLimitMessage:"Fixture limit",$: $,lang:"en",resultCleared:false,document:{documentElement:{},querySelector:()=>make(),querySelectorAll:()=>[]},
 interfaceLanguageTag:x=>x,updateLanguageNotes(){},updateDraftNotice(){},
 showHostError(){},showCompleted(){completedCalls++},updateStatusOnlyPresentation(){},
 updateDownloadFeedback(){},fetch(){requests++;throw Error("no request allowed")}};
vm.createContext(ctx);
vm.runInContext(html.slice(wordsStart,wordsEnd+1)+html.slice(start,end)+html.slice(langStart,langEnd)+"\nthis.catalog=words;",ctx);
let prior="";
for(const lang of Object.keys(ctx.catalog)){
 ctx.lang=lang;const t=ctx.catalog[lang],live=$("diagnosisStatus");
 busy=true;ctx.resultCleared=false;
 let before=live.writes;
 ctx.showChecking(t);
 assert.equal(live.textContent,t.checking);
 assert.equal(live.writes-before,prior===t.checking?0:1,lang);
 before=live.writes;ctx.applyLanguage();ctx.applyLanguage();
 assert.equal(live.writes,before,lang+" pending refresh");
 assert.equal($("diagnoseLabel").textContent,t.checking);
 busy=false;ctx.resultCleared=true;
 before=live.writes;ctx.applyLanguage();
 assert.equal(live.textContent,t.resultCleared);
 assert.equal(live.writes-before,t.checking===t.resultCleared?0:1,lang);
 before=live.writes;ctx.applyLanguage();ctx.applyLanguage();
 assert.equal(live.writes,before,lang+" cleared refresh");
 assert.equal($("diagnoseLabel").textContent,t.button);
 prior=t.resultCleared;
}
assert.ok(completedCalls>0);assert.equal(requests,0);
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
