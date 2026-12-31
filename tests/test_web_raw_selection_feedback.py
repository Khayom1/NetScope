"""Selection feedback must not survive the full report's collapse."""
import shutil
import subprocess
import unittest
from pathlib import Path


class WebRawSelectionFeedbackTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node needed for isolated UI test")
    def test_collapse_clears_selection_messages_not_download_status_or_other_selection(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const start=html.indexOf("function rawOwnsSelection("),end=html.indexOf("function fullReportSelectionAvailable(",start);
assert.ok(start>=0&&end>start);
const inside={},outside={},raw={contains:n=>n===inside};
let removals=0,updates=0;
const selection={rangeCount:1,isCollapsed:false,anchorNode:inside,focusNode:inside,
 removeAllRanges(){removals++}};
const ctx={$:id=>raw,window:{getSelection:()=>selection},downloadFeedback:"",
 updateDownloadFeedback(){updates++}};
vm.createContext(ctx);vm.runInContext(html.slice(start,end),ctx);
for(const feedback of ["reportTextSelected","reportTextSelectionUnavailable"]){
 ctx.downloadFeedback=feedback;selection.anchorNode=inside;selection.focusNode=inside;
 const n=removals,u=updates;
 ctx.clearRawReportSelection();
 assert.equal(ctx.downloadFeedback,"",feedback);
 assert.equal(removals,n+1);assert.equal(updates,u+1);
}
for(const feedback of ["downloadRequested","downloadUnavailable",""]){
 ctx.downloadFeedback=feedback;selection.anchorNode=outside;selection.focusNode=outside;
 const n=removals,u=updates;
 ctx.clearRawReportSelection();
 assert.equal(ctx.downloadFeedback,feedback);assert.equal(removals,n);assert.equal(updates,u);
}
// Anchor and focus alone cannot confirm ownership of a multi-range selection.
for(const feedback of ["reportTextSelected","reportTextSelectionUnavailable"]){
 ctx.downloadFeedback=feedback;selection.anchorNode=inside;selection.focusNode=inside;selection.rangeCount=2;
 const n=removals,u=updates;
 ctx.clearRawReportSelection();
 assert.equal(ctx.downloadFeedback,"");assert.equal(removals,n);assert.equal(updates,u+1);
}
selection.rangeCount=1;
ctx.downloadFeedback="reportTextSelectionUnavailable";ctx.window.getSelection=()=>null;
ctx.clearRawReportSelection();assert.equal(ctx.downloadFeedback,"");
const listener='$("details").addEventListener("toggle",()=>{if(!$("details").open)clearRawReportSelection()});';
assert.ok(html.includes(listener));
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipUnless(shutil.which("node"), "Node needed for isolated UI test")
    def test_report_shortcut_respects_prior_handlers_and_composition(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const start=html.indexOf('$("raw").addEventListener("keydown"'),end=html.indexOf('$("details").addEventListener',start);
assert.ok(start>=0&&end>start);
let handler,calls=0,available=true;
const raw={addEventListener(type,fn){assert.equal(type,"keydown");handler=fn}};
const ctx={$:()=>raw,document:{activeElement:raw},fullReportSelectionAvailable:()=>available,selectReportText(){calls++}};
vm.createContext(ctx);vm.runInContext(html.slice(start,end),ctx);
function press(extra,expectedCanceled,expectedCalls){
 const before=calls;let canceled=false;
 handler({currentTarget:raw,key:"a",ctrlKey:true,...extra,preventDefault(){canceled=true}});
 assert.equal(canceled,expectedCanceled,JSON.stringify(extra));
 assert.equal(calls-before,expectedCalls,JSON.stringify(extra));
}
press({},true,1);
press({repeat:true},true,0);
press({ctrlKey:false,metaKey:true,key:"A"},true,1);
for(const extra of [{defaultPrevented:true},{isComposing:true},{keyCode:229},{shiftKey:true},{altKey:true},{ctrlKey:false},{key:"b"}])press(extra,false,0);
ctx.document.activeElement={};press({},false,0);
ctx.document.activeElement=raw;available=false;press({},false,0);
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipUnless(shutil.which("node"), "Node needed for isolated UI test")
    def test_selectionchange_withdraws_stale_success_when_range_cannot_be_verified(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const slice=(start,end)=>html.slice(html.indexOf(start),html.indexOf(end,html.indexOf(start)));
const inside={},outside={},raw={textContent:'{"status":"limited"}',contains:n=>n===inside};
let handler,updates=0,accesses=0,removals=0;
const selection={rangeCount:1,isCollapsed:false,anchorNode:inside,focusNode:inside,
 toString:()=>raw.textContent,removeAllRanges(){removals++}};
const ctx={$:()=>raw,window:{getSelection(){accesses++;return selection}},
 document:{addEventListener(type,fn){assert.equal(type,"selectionchange");handler=fn}},
 downloadFeedback:"reportTextSelected",updateDownloadFeedback(){updates++}};
vm.createContext(ctx);
vm.runInContext(slice("function rawOwnsSelection(","function clearRawReportSelection(")+
 slice('document.addEventListener("selectionchange"','if(!nativeStatusPreviewSizing)'),ctx);
assert.equal(typeof handler,"function");
handler();
assert.equal(ctx.downloadFeedback,"reportTextSelected");assert.equal(updates,0);
for(const failure of ["absent","getSelection","contains","string","partial","outside","collapsed","multiple"]){
 ctx.downloadFeedback="reportTextSelected";
 ctx.window.getSelection=()=>{accesses++;if(failure==="getSelection")throw Error("restricted");return failure==="absent"?null:selection};
 raw.contains=n=>{if(failure==="contains")throw Error("restricted");return n===inside};
 selection.toString=()=>{if(failure==="string")throw Error("restricted");return failure==="partial"?"partial":raw.textContent};
 selection.anchorNode=failure==="outside"?outside:inside;
 selection.isCollapsed=failure==="collapsed";
 selection.rangeCount=failure==="multiple"?2:1;
 const old=updates;
 assert.doesNotThrow(handler,failure);
 assert.equal(ctx.downloadFeedback,"",failure);assert.equal(updates,old+1,failure);
 assert.equal(removals,0);
}
for(const feedback of ["downloadRequested","downloadUnavailable","reportTextSelectionUnavailable",""]){
 ctx.downloadFeedback=feedback;const old=updates,seen=accesses;
 handler();
 assert.equal(ctx.downloadFeedback,feedback);
 assert.equal(updates,old);assert.equal(accesses,seen);
}
assert.equal(raw.textContent,'{"status":"limited"}');
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipUnless(shutil.which("node"), "Node needed for isolated UI test")
    def test_coalesced_close_reopen_clears_old_selection_session(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const start=html.indexOf("function rawOwnsSelection("),end=html.indexOf("function fullReportSelectionAvailable(",start);
assert.ok(start>=0&&end>start);
const inside={},outside={},raw={contains:n=>n===inside},details={open:true};
let callback,config,removals=0,updates=0;
const selection={rangeCount:1,isCollapsed:false,anchorNode:inside,focusNode:inside,
 removeAllRanges(){removals++}};
const ctx={$:id=>id==="details"?details:raw,window:{getSelection:()=>selection},downloadFeedback:"reportTextSelected",
 updateDownloadFeedback(){updates++},
 MutationObserver:class{constructor(fn){callback=fn}observe(node,options){assert.equal(node,details);config=options}}};
vm.createContext(ctx);vm.runInContext(html.slice(start,end),ctx);
assert.equal(typeof ctx.watchRawReportDisclosure,"function");
assert.ok(html.includes("watchRawReportDisclosure();"));
ctx.watchRawReportDisclosure();
assert.equal(config.attributeOldValue,true);assert.deepEqual(Array.from(config.attributeFilter),["open"]);
for(const feedback of ["reportTextSelected","reportTextSelectionUnavailable","downloadRequested","downloadUnavailable"]){
 for(const owned of [true,false]){
  ctx.downloadFeedback=feedback;selection.anchorNode=owned?inside:outside;selection.focusNode=selection.anchorNode;
  const r=removals,u=updates;
  details.open=false;details.open=true;
  callback([{attributeName:"open",oldValue:""},{attributeName:"open",oldValue:null}]);
  const isSelection=feedback.startsWith("reportText");
  assert.equal(ctx.downloadFeedback,isSelection?"":feedback);
  assert.equal(removals-r,owned?1:0);
  assert.equal(updates-u,isSelection?1:0);
 }
}
// Two observer deliveries can occur before one coalesced native toggle.
// A closure must end selection feedback even if reopening follows later.
for(const feedback of ["reportTextSelected","reportTextSelectionUnavailable","downloadRequested","downloadUnavailable"]){
 for(const owned of [true,false]){
  ctx.downloadFeedback=feedback;selection.anchorNode=owned?inside:outside;selection.focusNode=selection.anchorNode;
  const r=removals,u=updates;
  details.open=false;
  callback([{attributeName:"open",oldValue:""}]);
  details.open=true;
  callback([{attributeName:"open",oldValue:null}]);
  const isSelection=feedback.startsWith("reportText");
  assert.equal(ctx.downloadFeedback,isSelection?"":feedback);
  assert.equal(removals-r,owned?1:0);
  assert.equal(updates-u,isSelection?1:0);
 }
}
ctx.downloadFeedback="reportTextSelected";selection.anchorNode=inside;selection.focusNode=inside;
const old=removals;
callback([{attributeName:"open",oldValue:null}]);
callback([{attributeName:"open",oldValue:""}]);
callback([{attributeName:"class",oldValue:""}]);
assert.equal(removals,old);assert.equal(ctx.downloadFeedback,"reportTextSelected");
for(const mode of ["missing","constructor","observe"]){
 ctx.MutationObserver=mode==="missing"?undefined:class{
  constructor(){if(mode==="constructor")throw Error("fixture")}
  observe(){throw Error("fixture")}
 };
 assert.doesNotThrow(()=>ctx.watchRawReportDisclosure());
}
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
