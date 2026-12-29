"""Static-script DOM fixture for report provenance in accessible descriptions."""
import shutil
import subprocess
import unittest
from pathlib import Path


class ResultDescriptionTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node is needed for the isolated UI function test")
    def test_description_keeps_only_visible_draft_and_language_notes(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const source=html.slice(html.indexOf("function updateDraftNotice("),
                        html.indexOf("function applyLanguage("));
const nodes={};
let draftAnnouncements=0;
const $=id=>nodes[id] ||= {
 hidden:true,textContent:"",value:"",attrs:{},
 getAttribute(k){return this.attrs[k]},
 setAttribute(k,v){this.attrs[k]=v},
 removeAttribute(k){delete this.attrs[k]}
};
const live=$("draftStatus");
let liveText="";
Object.defineProperty(live,"textContent",{get(){return liveText},set(value){liveText=value;draftAnnouncements++}});
const words={tg:{draftNotice:"draft",languageFallback:"fallback",explanationLanguage:"language"},
 de:{draftNotice:"draft",languageFallback:"fallback",explanationLanguage:"language"},
 en:{draftNotice:"draft",languageFallback:"fallback",explanationLanguage:"language"}};
const ctx={$,words,lang:"tg",reportLanguage:"en",diagnosticLocales:["en","tg","ru"],
 diagnosticLocaleNames:{en:"English",tg:"Тоҷикӣ",ru:"Русский"}};
vm.createContext(ctx);vm.runInContext(source,ctx);
const description=()=>$("result").getAttribute("aria-describedby");
$("resultTargetHost").textContent="example.com";$("target").value="example.com";
ctx.updateDraftNotice();ctx.updateLanguageNotes();
assert.equal(description(),"resultTarget reportLanguageNote");
$("target").value="other.example";ctx.updateDraftNotice();
assert.equal(description(),"resultTarget resultDraft reportLanguageNote");
assert.equal(live.textContent,"draft");assert.equal(draftAnnouncements,1);
$("target").value="another.invalid";ctx.updateDraftNotice();
assert.equal(draftAnnouncements,1); // No announcement for every edit.
assert.ok(!live.textContent.includes("another.invalid"));
$("target").value="example.com";ctx.updateDraftNotice();
assert.equal(live.textContent,"");assert.equal(draftAnnouncements,2);
$("target").value="other.example";ctx.updateDraftNotice();
assert.equal(live.textContent,"draft");assert.equal(draftAnnouncements,3);
ctx.lang="en";ctx.updateLanguageNotes();
assert.equal(description(),"resultTarget resultDraft");
ctx.lang="de";ctx.updateLanguageNotes();
assert.equal(description(),"resultTarget resultDraft reportLanguageNote");
ctx.reportLanguage="";ctx.updateLanguageNotes();
assert.equal(description(),"resultTarget resultDraft");
$("resultTargetHost").textContent="";ctx.updateDraftNotice();
assert.equal(description(),"resultTarget");
assert.equal($("reportLanguageNote").hidden,true);
assert.equal(live.textContent,"");assert.equal(draftAnnouncements,4);
assert.ok(html.includes('<div class="sr-only" id="draftStatus" role="status"></div>'));

'''
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(page)],
            capture_output=True, text=True, timeout=10, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
