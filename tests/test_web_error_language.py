"""Exercise the existing UI error-language contract with a mocked fetch and DOM."""

import shutil
import subprocess
import unittest
from pathlib import Path


class ErrorLanguageTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node is needed for the isolated UI function test")
    def test_fixed_english_service_errors_keep_their_language(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const html = fs.readFileSync(process.argv[1], "utf8");
const start = html.indexOf("async function diagnose(){");
const end = html.indexOf('$("language").addEventListener', start);
assert.ok(start >= 0 && end > start);
const src = html.slice(start, end);
async function run(lang, reply) {
 const nodes = {};
 const $ = id => nodes[id] ||= {
   textContent: "", value: "example.com", style: {}, attrs: {},
   getAttribute(k){return this.attrs[k]}, setAttribute(k,v){this.attrs[k]=v},
   removeAttribute(k){delete this.attrs[k]}, replaceChildren(){}, focus(){}
 };
 const ctx = {
   $, lang, words:{[lang]:{}}, diagnosticLocales:["en","ru","tg"],
   serviceRateLimitMessage:"Too many requests. Wait one minute.",
   reportLanguage:"", completed:null, resultCleared:false,
   updateLanguageNotes(){}, updateDraftNotice(){}, clearHostError(){},
   clearResultContents(){}, showChecking(){}, showCompleted(){}, setActionLabel(){},
   node(){return {textContent:""}}, fetch: async (url, options)=>{
     assert.equal(url,"/api/run");
     assert.equal(JSON.parse(options.body).lang, ["en","ru","tg"].includes(lang)?lang:"en");
     if(reply.transportFailure)throw Error("mock transport failure");
     return {ok:false,status:reply.status,json: async()=>({ok:false,error:reply.error})};
   }
 };
 vm.createContext(ctx);
 vm.runInContext(src,ctx);
 await ctx.diagnose();
 assert.equal(ctx.completed.kind,"error");
 return ctx.completed;
}
(async()=>{
 for(const lang of ["en","tg","ru","de","zh"]){
   const result=await run(lang,{status:400,error:"Invalid request."});
   assert.equal(result.detail,"Invalid request.");
   assert.equal(result.messageNode.lang,"en",lang);
   const local=await run(lang,{transportFailure:true});
   assert.equal(local.detail,"");
   assert.equal(local.reason,"localUnavailable");
   assert.equal(local.messageNode.lang,undefined,lang);
   const limited=await run(lang,{status:429,error:"Too many requests. Wait one minute."});
   assert.equal(limited.reason,"rateLimited");
   assert.equal(limited.messageNode.lang,undefined,lang);
 }
})().catch(e=>{console.error(e);process.exitCode=1;});
'''
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(page)],
            capture_output=True, text=True, timeout=10, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
