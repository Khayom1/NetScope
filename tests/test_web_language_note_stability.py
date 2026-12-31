"""Stable language provenance descriptions across repeated UI refreshes."""
import shutil
import subprocess
import unittest
from pathlib import Path


class WebLanguageNoteStabilityTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node needed for isolated UI fixture")
    def test_language_notes_change_only_when_their_recorded_state_changes(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const wordsStart=html.indexOf("const words="),wordsEnd=html.indexOf("\n};",wordsStart)+3;
const start=html.indexOf("function updateTargetDescription("),end=html.indexOf("function applyLanguage(",start);
assert.ok(wordsStart>=0&&wordsEnd>wordsStart&&start>=0&&end>start);
const nodes={};
function make(){
 let hidden=true,text="",writes=0;
 const attrs={};
 return {get hidden(){return hidden},set hidden(v){hidden=v;writes++},
  get textContent(){return text},set textContent(v){text=v;writes++},
  get lang(){return attrs.lang??""},set lang(v){attrs.lang=v;writes++},
  get writes(){return writes},getAttribute(k){return attrs[k]??null},
  setAttribute(k,v){attrs[k]=v;writes++},removeAttribute(k){delete attrs[k];writes++}};
}
const $=id=>nodes[id]??=make();
const names={en:"English",tg:"Тоҷикӣ",ru:"Русский"};
const ctx={$,lang:"en",reportLanguage:"",diagnosticLocales:Object.keys(names),diagnosticLocaleNames:names,
 serviceRateLimitMessage:"fixture",updateResultDescription(){}};
vm.createContext(ctx);vm.runInContext(html.slice(wordsStart,wordsEnd)+html.slice(start,end)+"\nthis.catalog=words;",ctx);
const fallback=$("languageFallback"),note=$("reportLanguageNote"),label=$("reportLanguageLabel"),name=$("reportLanguageName");
for(const lang of Object.keys(ctx.catalog)){
 ctx.lang=lang;const t=ctx.catalog[lang];
 for(const source of ["en","ru","tg",""]){
  ctx.reportLanguage=source;ctx.updateLanguageNotes(t);
  assert.equal(fallback.hidden,Object.hasOwn(names,lang));
  assert.equal(fallback.textContent,t.languageFallback);
  assert.equal(note.hidden,!source||source===lang);
  assert.equal(label.textContent,t.explanationLanguage);
  assert.equal(name.textContent,source?names[source]:"");
  assert.equal(name.getAttribute("lang"),source||null);
  const before=[fallback,note,label,name].map(n=>n.writes);
  ctx.updateLanguageNotes(t);ctx.updateLanguageNotes(t);
  assert.deepEqual([fallback,note,label,name].map(n=>n.writes),before,lang+" "+source);
 }
}
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
