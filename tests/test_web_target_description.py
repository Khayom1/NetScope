"""Language fallback and validation remain discoverable at the host field."""
import shutil
import subprocess
import unittest
from pathlib import Path


class TargetDescriptionTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node needed for isolated UI fixture")
    def test_target_description_combines_only_current_visible_guidance(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const section=(a,b)=>html.slice(html.indexOf(a),html.indexOf(b,html.indexOf(a)));
const nodes={};
const $=id=>nodes[id]??={id,hidden:true,textContent:"",attrs:{},writes:0,
 getAttribute(k){return this.attrs[k]??null},
 hasAttribute(k){return Object.hasOwn(this.attrs,k)},
 setAttribute(k,v){this.attrs[k]=v;this.writes++},
 removeAttribute(k){delete this.attrs[k];this.writes++}
};
const ctx={$,lang:"en",reportLanguage:"",diagnosticLocales:["en","tg","ru"],diagnosticLocaleNames:{},serviceRateLimitMessage:"fixture",
 updateResultDescription(){}};
vm.createContext(ctx);
const wordsStart=html.indexOf("const words="),wordsEnd=html.indexOf("\n};",wordsStart)+3;
vm.runInContext(html.slice(wordsStart,wordsEnd)+
 section("function updateTargetDescription(","function applyLanguage(")+
 section("function showHostError(","function updateDownloadFeedback(")+
 "\nthis.catalog=words;",ctx);
const target=$("target"),desc=()=>target.getAttribute("aria-describedby");
for(const lang of Object.keys(ctx.catalog)){
 ctx.lang=lang;
 const t=ctx.catalog[lang],fallback=!ctx.diagnosticLocales.includes(lang);
 ctx.updateLanguageNotes(t);
 assert.equal(desc(),fallback?"languageFallback":null,lang);
 assert.equal($("languageFallback").hidden,!fallback);
 assert.equal($("languageFallback").textContent,t.languageFallback);
 ctx.showHostError(t);
 assert.equal(desc(),fallback?"targetError languageFallback":"targetError",lang);
 assert.equal($("targetError").textContent,t.emptyHost);
 // Already-invalid input must not rewrite its accessible invalid state
 // merely because a preference refresh or another submit reuses the label.
 const stableInvalidWrites=target.writes;
 ctx.showHostError(t);ctx.showHostError(t);
 assert.equal(target.writes,stableInvalidWrites,lang+" repeated validation");
 assert.equal(target.getAttribute("aria-invalid"),"true");
 assert.equal(desc(),fallback?"targetError languageFallback":"targetError");
 ctx.updateLanguageNotes(t);
 assert.equal(desc(),fallback?"targetError languageFallback":"targetError",lang);
 const writes=target.writes;
 ctx.updateLanguageNotes(t);
 assert.equal(target.writes,writes,"unchanged references are not written again");
 ctx.clearHostError();
 assert.equal(desc(),fallback?"languageFallback":null,lang);
 assert.equal($("targetError").textContent,"");
}
ctx.lang="de";ctx.updateLanguageNotes(ctx.catalog.de);ctx.showHostError(ctx.catalog.de);
ctx.lang="tg";ctx.updateLanguageNotes(ctx.catalog.tg);
assert.equal(desc(),"targetError");
ctx.showHostError(ctx.catalog.tg);
assert.equal($("targetError").textContent,ctx.catalog.tg.emptyHost);
ctx.clearHostError();assert.equal(desc(),null);
assert.ok(html.includes('id="languageFallback" hidden'));
assert.ok(html.includes('id="targetError" role="alert"'));
'''
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(page)],
            capture_output=True, text=True, timeout=10, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
