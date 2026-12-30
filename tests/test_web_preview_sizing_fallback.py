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
  let resized, toggled, observed, attempts=0,requests=0;
  const preview={value:"fixed summary",style:{},getClientRects:()=>[{}],
    offsetHeight:104,clientHeight:100,scrollHeight:160};
  const share={hidden:false,open:true,addEventListener(type,callback){
    assert.equal(type,"toggle");toggled=callback;
  }};
  const label={};
  const ctx={$:id=>({statusOnly:share,statusOnlyText:preview,statusOnlyLabel:label}[id]),
    window:{addEventListener(type,callback){assert.equal(type,"resize");resized=callback}},
    fetch(){requests++;throw Error("preview should not diagnose")}};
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
    assert.equal(typeof resized,"function");assert.equal(typeof toggled,"function");
    assert.equal(attempts,observer==="absent"?0:1);
    toggled();assert.equal(preview.style.height,"164px");
    preview.scrollHeight=200;resized();assert.equal(preview.style.height,"204px");
    share.open=false;preview.scrollHeight=250;resized();assert.equal(preview.style.height,"204px");
    if(observer==="works"){share.open=true;observed();assert.equal(preview.style.height,"254px")}
  }
  assert.equal(preview.value,"fixed summary");
  assert.equal(requests,0);
 }
}
assert.ok(html.includes('applyTheme();\napplyLanguage();\n$("diagnose").disabled=false;'));
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
