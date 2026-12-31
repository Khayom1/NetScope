"""Optional preview-sizing support cannot make local diagnosis unavailable."""
import shutil
import subprocess
import unittest
from pathlib import Path


class WebPreviewSizingFallbackTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node needed for isolated UI test")
    def test_optional_feature_detection_and_observer_failures_preserve_preview(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const start=html.indexOf("function supportsNativeStatusPreviewSizing(");
const end=html.indexOf("function setActionLabel(",start);
const fit=html.indexOf("function fitStatusOnlyPreview("),fitEnd=html.indexOf("function updateStatusOnlyPresentation(",fit);
const watch=html.indexOf('if(!nativeStatusPreviewSizing){',fitEnd);
const watchEnd=html.indexOf('$("statusOnly").addEventListener("toggle",statusOnlyDisclosureChanged)',watch);
assert.ok(start>=0&&end>start&&fit>=0&&fitEnd>fit&&watch>=0&&watchEnd>watch);
for(const css of ["absent","null","unsupported","throws","supported"]){
 for(const observer of ["absent","throws","observe-throws","works"]){
 for(const resize of ["works","missing","throws"]){
  let resized, toggled, observed, attempts=0,requests=0;
  const preview={value:"fixed summary",style:{},getClientRects:()=>[{}],
    offsetHeight:104,clientHeight:100,scrollHeight:160};
  const share={hidden:false,open:true,addEventListener(type,callback){
    assert.equal(type,"toggle");toggled=callback;
  }};
  const label={};
  const ctx={$:id=>({statusOnly:share,statusOnlyText:preview,statusOnlyLabel:label}[id]),
    window:{},
    fetch(){requests++;throw Error("preview should not diagnose")}};
  if(resize!=="missing")ctx.window.addEventListener=(type,callback)=>{
    assert.equal(type,"resize");if(resize==="throws")throw Error("restricted event");resized=callback;
  };
  if(css!=="absent")ctx.CSS=css==="null"?null:{supports(prop,value){
    assert.equal(prop,"field-sizing");assert.equal(value,"content");
    if(css==="throws")throw Error("restricted CSS");
    return css==="supported";
  }};
  if(observer!=="absent")ctx.ResizeObserver=class{
    constructor(fn){attempts++;if(observer==="throws")throw Error("restricted");observed=fn}
    observe(node){assert.equal(node,label);if(observer==="observe-throws")throw Error("restricted observe")}
  };
  vm.createContext(ctx);
  vm.runInContext(html.slice(start,end)+html.slice(fit,fitEnd)+html.slice(watch,watchEnd),ctx);
  const native=css==="supported";
  if(native){assert.equal(resized,undefined);assert.equal(attempts,0);ctx.fitStatusOnlyPreview();assert.equal(preview.style.height,undefined)}
  else{
    assert.equal(typeof resized,resize==="works"?"function":"undefined");assert.equal(typeof toggled,"function");
    assert.equal(attempts,observer==="absent"?0:1);
    toggled();assert.equal(preview.style.height,"164px");
    preview.scrollHeight=200;(resized||toggled)();assert.equal(preview.style.height,"204px");
    share.open=false;preview.scrollHeight=250;(resized||toggled)();assert.equal(preview.style.height,"204px");
    if(observer==="works"){share.open=true;observed();assert.equal(preview.style.height,"254px")}
  }
  assert.equal(preview.value,"fixed summary");
  assert.equal(requests,0);
 }
 }
}
assert.ok(html.includes('applyTheme();\napplyLanguage();\n$("diagnose").disabled=false;'));
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipUnless(shutil.which("node"), "Node needed for isolated UI test")
    def test_unavailable_layout_measurements_leave_fixed_preview_and_native_height(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const start=html.indexOf("function fitStatusOnlyPreview("),
 end=html.indexOf("function updateStatusOnlyPresentation(",start);
const share={hidden:false,open:true};
for(const failure of ["rects","offset","client","scroll","NaN","Infinity","zero","negativeBorders","style"]){
 let entries=0,requests=0;
 const preview={value:"fixed summary",style:{height:"164px"},getClientRects(){
  entries++;if(failure==="rects")throw Error("restricted");return [{}];
 }};
 Object.defineProperties(preview,{
  offsetHeight:{get(){if(failure==="offset")throw Error("restricted");return 104}},
  clientHeight:{get(){if(failure==="client")throw Error("restricted");return failure==="negativeBorders"?105:100}},
  scrollHeight:{get(){if(failure==="scroll")throw Error("restricted");return failure==="NaN"?NaN:failure==="Infinity"?Infinity:failure==="zero"?-4:160}}
 });
 if(failure==="style")Object.defineProperty(preview.style,"height",{set(){throw Error("restricted")}});
 const ctx={nativeStatusPreviewSizing:false,$:id=>id==="statusOnly"?share:preview,
  fetch(){requests++;throw Error("No network")}};
 vm.createContext(ctx);vm.runInContext(html.slice(start,end),ctx);
 assert.doesNotThrow(()=>ctx.fitStatusOnlyPreview(),failure);
 if(failure!=="style")assert.equal(preview.style.height,"",failure);
 assert.equal(preview.value,"fixed summary");assert.equal(entries,1);assert.equal(requests,0);
}
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
