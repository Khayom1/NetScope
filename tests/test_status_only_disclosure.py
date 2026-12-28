"""Closing the local share panel invalidates stale copy feedback, not its data."""
import shutil
import subprocess
import unittest
from pathlib import Path


class StatusOnlyDisclosureTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node is needed for isolated UI script test")
    def test_late_copy_completion_does_not_label_reopened_share_panel(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const copy=html.slice(html.indexOf("async function copyStatusOnly("),html.indexOf("function downloadStatusOnly("));
const toggleStart=html.indexOf("function statusOnlyDisclosureChanged(");
const toggleEnd=html.indexOf("async function copyStatusOnly(",toggleStart);
assert.ok(toggleStart>=0&&toggleEnd>toggleStart);
const toggle=html.slice(toggleStart,toggleEnd);
assert.ok(html.includes('$("statusOnly").addEventListener("toggle",statusOnlyDisclosureChanged)'));
(async()=>{
 const share={open:true,hidden:false},text={value:'fixed canonical payload'};
 let resolve;
 const ctx={completed:{kind:"result"},statusOnlyRevision:0,statusOnlyFeedback:"",
  $:name=>name==="statusOnly"?share:text,
  statusOnlyFormat:()=>"json",
  openStatusOnlyPayload:()=>share.open&&!share.hidden?text.value:"",
  updateStatusOnlyFeedback(){},
  navigator:{clipboard:{writeText(value){assert.equal(value,text.value);return new Promise(r=>resolve=r)}}}
 };
 vm.createContext(ctx);vm.runInContext(copy+toggle,ctx);
 const pending=ctx.copyStatusOnly();
 share.open=false;ctx.statusOnlyDisclosureChanged();
 share.open=true;ctx.statusOnlyDisclosureChanged();
 resolve();await pending;
 assert.equal(ctx.statusOnlyFeedback,"");
 assert.equal(text.value,"fixed canonical payload");
 const next=ctx.copyStatusOnly();resolve();await next;
 assert.equal(ctx.statusOnlyFeedback,"statusOnlyCopied");
})().catch(e=>{console.error(e);process.exitCode=1});
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
