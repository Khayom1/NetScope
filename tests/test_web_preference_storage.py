"""A restricted storage preference must not block another valid preference."""
import shutil
import subprocess
import unittest
from pathlib import Path


class WebPreferenceStorageTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node needed for isolated UI test")
    def test_language_and_theme_read_independently(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const start=html.indexOf("let lang=\"tg\",reportLanguage=");
const end=html.indexOf("const checkLabels=",start);
assert.ok(start>=0&&end>start);
const source=html.slice(start,end)+"\n({lang,theme})";
const keys=["netscope-language","netscope-theme"];
for(const [language,theme,blocked,expectedLanguage,expectedTheme] of [
 ["ru","system",[],"ru","system"],
 ["ru","light",[keys[0]],"tg","light"],
 ["ru","light",[keys[1]],"ru","dark"],
 ["ru","light",keys,"tg","dark"],
 ["unknown","light",[],"tg","light"],
 ["ru","unknown",[],"ru","dark"],
 ["constructor","light",[],"tg","light"],
 [null,null,[],"tg","dark"]
]){
 const calls=[];
 const ctx={interfaceLocale:code=>["tg","ru","en"].includes(code),
  localStorage:{getItem(key){
   calls.push(key);
   if(blocked.includes(key))throw Error("fixture");
   return key===keys[0]?language:theme;
  },setItem(){throw Error("startup must not write storage")}},
  fetch(){throw Error("startup must not diagnose")}};
 const result=vm.runInNewContext(source,ctx);
 assert.equal(result.lang,expectedLanguage);
 assert.equal(result.theme,expectedTheme);
 assert.deepEqual(calls,keys);
}
for(const inaccessible of ["absent","throws"]){
 const ctx={interfaceLocale:()=>false};
 if(inaccessible==="throws")Object.defineProperty(ctx,"localStorage",{get(){throw Error("restricted")}});
 const result=vm.runInNewContext(source,ctx);
 assert.equal(result.lang,"tg");assert.equal(result.theme,"dark");
}
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
