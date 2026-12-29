"""Exercise the actual local target keyboard listener with no request or browser."""
import shutil
import subprocess
import unittest
from pathlib import Path


class WebEnterRepeatTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node is needed for isolated keyboard-listener test")
    def test_one_enter_action_without_repeat_composition_modifier_or_prior_handling(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const start=html.indexOf('$("target").addEventListener("keydown"');
const end=html.indexOf('$("target").addEventListener("input"',start);
assert.ok(start>=0&&end>start);
let listener, calls=0;
const ctx={$:name=>({addEventListener(type,fn){assert.equal(name,"target");assert.equal(type,"keydown");listener=fn}}),
 diagnose(){calls++}};
vm.createContext(ctx);vm.runInContext(html.slice(start,end),ctx);
for(const event of [
 {key:"Enter",repeat:true},
 {key:"Enter",isComposing:true},
 {key:"Enter",keyCode:229},
 {key:"Escape"},
 {key:"Enter",ctrlKey:true},
 {key:"Enter",metaKey:true},
 {key:"Enter",altKey:true},
 {key:"Enter",shiftKey:true},
 {key:"Enter",defaultPrevented:true},
 {key:"Enter",repeat:true,isComposing:false,keyCode:13}
])listener(event);
assert.equal(calls,0);
listener({key:"Enter",repeat:false,isComposing:false,keyCode:13});
assert.equal(calls,1);
// A later distinct press is intentional and remains available.
listener({key:"Enter",repeat:false,isComposing:false,keyCode:13});
assert.equal(calls,2);
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
