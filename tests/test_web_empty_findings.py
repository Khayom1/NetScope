"""An explicitly empty findings list has honest, localized presentation."""
import shutil
import subprocess
import unittest
from pathlib import Path


class WebEmptyFindingsTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node needed for local UI fixture")
    def test_empty_findings_note_is_neutral_and_replaced_with_report(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const wordsStart=html.indexOf("const words="),wordsEnd=html.indexOf("\n};",wordsStart)+2;
const packsStart=html.indexOf("const statusOnlyTextPacks="),packsEnd=html.indexOf("\n};",packsStart)+2;
const start=html.indexOf("function node("),end=html.indexOf("function showHostError(",start);
assert.ok(wordsStart>=0&&wordsEnd>wordsStart&&packsStart>=0&&packsEnd>packsStart&&start>=0&&end>start);
function make(tag="div"){
 return {tag,children:[],className:"",textContent:"",hidden:true,
  append(...items){this.children.push(...items)},replaceChildren(...items){this.children=items},
  querySelectorAll(selector){
   if(selector===".check dd")return this.children.flatMap(c=>c.children.filter(n=>n.tag==="dd"));
   if(selector===".finding b")return this.children.filter(n=>n.className==="finding").flatMap(n=>n.children.flatMap(p=>p.children.filter(c=>c.tag==="b")));
   if(selector===".findings-empty")return this.children.filter(n=>n.className==="findings-empty");
   throw Error(selector);
  }};
}
const nodes={},$=id=>nodes[id]??=make();
const ctx={$,document:{createElement:make},serviceRateLimitMessage:"fixture",lang:"en",completed:null,
 checkLabels:[["dns","DNS"],["tcp_443","TCP 443"],["https","HTTPS"],["ping","PING"]],
 statusOnlyValues:["healthy","limited","problem"]};
vm.createContext(ctx);
vm.runInContext(html.slice(wordsStart,wordsEnd+1)+html.slice(packsStart,packsEnd+1)+
 html.slice(start,end)+"\nthis.packs=words;",ctx);
const notes=()=> $("findings").querySelectorAll(".findings-empty");
const distinct=new Set();
for(const [lang,t] of Object.entries(ctx.packs)){
 assert.equal(typeof t.noFindings,"string",lang);
 assert.ok(t.noFindings.length>20,lang);
 distinct.add(t.noFindings);
 ctx.lang=lang;
 for(const status of ["healthy","limited","problem",undefined]){
  const data={status,checks:{},findings:[]},before=JSON.stringify(data);
  ctx.render(data,"en");
  assert.equal(notes().length,1);
  assert.equal(notes()[0].tag,"p");
  assert.equal(notes()[0].textContent,t.noFindings);
  assert.equal(JSON.stringify(data),before);
  assert.deepEqual(JSON.parse($("raw").textContent),JSON.parse(before));
  assert.notEqual($("resultTitle").textContent,t.noFindings);
  ctx.lang="en";ctx.showCompleted(ctx.packs.en);
  assert.equal(notes()[0].textContent,ctx.packs.en.noFindings);
  ctx.lang=lang;
  const detail={title:"Recorded fixture",why:"Observed explanation",action:"Review it"};
  ctx.render({...data,findings:[detail]},"en");
  assert.equal(notes().length,0);
  assert.equal($("findings").children.length,1);
  assert.equal($("findings").children[0].children[0].textContent,detail.title);
  assert.equal($("findings").children[0].children[0].lang,"en");
 }
}
assert.equal(distinct.size,15);
assert.equal(Object.keys(ctx.packs).length,15);
ctx.lang="en";ctx.render({status:"limited",checks:{}},"en");
assert.equal(notes().length,0,"missing findings cannot become an asserted empty list");
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
