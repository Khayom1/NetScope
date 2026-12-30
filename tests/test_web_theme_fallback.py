"""Optional system appearance preference must not prevent local UI startup."""
import shutil
import subprocess
import unittest
from pathlib import Path


class WebThemeFallbackTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node needed for isolated UI test")
    def test_absent_or_restricted_media_queries_leave_explicit_themes_usable(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const readStart=html.indexOf("function readSystemLight("),readEnd=html.indexOf("try{\n const saved=",readStart);
const applyStart=html.indexOf("function applyTheme("),applyEnd=html.indexOf("function updateDraftNotice(",applyStart);
const watchStart=html.indexOf("const followSystemTheme="),watchEnd=html.indexOf('$("diagnose").addEventListener',watchStart);
assert.ok(readStart>=0&&readEnd>readStart&&applyStart>=0&&applyEnd>applyStart&&watchStart>=0&&watchEnd>watchStart);
for(const kind of ["absent","throws","null","no-listeners","modern","legacy","modern-throws","both-throw"]){
 let callback=null,modern=0,legacy=0,requests=0;
 const query={matches:true};
 if(["modern","modern-throws","both-throw"].includes(kind))
  query.addEventListener=(event,fn)=>{modern++;assert.equal(event,"change");if(kind!=="modern")throw Error("fixture");callback=fn};
 if(["legacy","modern-throws","both-throw"].includes(kind))
  query.addListener=fn=>{legacy++;if(kind==="both-throw")throw Error("fixture");callback=fn};
 const themeNode={value:""},root={dataset:{}},meta={content:""};
 const context={theme:"system",$:()=>themeNode,document:{documentElement:root,querySelector:()=>meta},
   getComputedStyle:()=>({getPropertyValue:()=>root.dataset.theme==="light"?" #fff ":" #000 "}),
   fetch(){requests++;throw Error("appearance must not diagnose")}};
 if(kind!=="absent")context.matchMedia=()=>{if(kind==="throws")throw Error("unsupported");return kind==="null"?null:query};
 vm.createContext(context);
 vm.runInContext(html.slice(readStart,readEnd)+html.slice(applyStart,applyEnd)+html.slice(watchStart,watchEnd),context);
 context.applyTheme();
 const first=["absent","throws","null"].includes(kind)?"dark":"light";
 assert.equal(root.dataset.theme,first,kind);
 assert.equal(themeNode.value,"system");
 assert.equal(meta.content,first==="light"?"#fff":"#000");
 for(const explicit of ["dark","light"]){
  context.theme=explicit;context.applyTheme();
  assert.equal(root.dataset.theme,explicit);assert.equal(themeNode.value,explicit);
  if(callback){query.matches=false;callback();assert.equal(root.dataset.theme,explicit)}
 }
 context.theme="system";query.matches=false;
 context.applyTheme();assert.equal(root.dataset.theme,"dark");
 if(callback){query.matches=true;callback();assert.equal(root.dataset.theme,"light")}
 assert.equal(modern,["modern","modern-throws","both-throw"].includes(kind)?1:0);
 assert.equal(legacy,["legacy","modern-throws","both-throw"].includes(kind)?1:0);
 assert.equal(requests,0);
}
assert.ok(html.includes('applyTheme();\napplyLanguage();\n$("diagnose").disabled=false;'));
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
