"""Keep native action-button key repeats from resubmitting a completed result."""
import shutil
import subprocess
import unittest
from pathlib import Path


class WebButtonRepeatTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node is needed for isolated keyboard-listener test")
    def test_native_button_rejects_unintended_enter_activation_only(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const start=html.indexOf('$("diagnose").addEventListener("click",diagnose);');
const end=html.indexOf('$("clearResult").addEventListener',start);
assert.ok(start>=0&&end>start);
const listeners={};let calls=0;
const ctx={$:name=>({addEventListener(type,fn){assert.equal(name,"diagnose");listeners[type]=fn}}),
 diagnose(){calls++}};
vm.createContext(ctx);vm.runInContext(html.slice(start,end),ctx);
for(const [event,expectedCancel] of [
 [{key:"Enter",repeat:true},true],
 [{key:"Enter",repeat:false},false],
 [{key:"Enter",isComposing:true},true],
 [{key:"Enter",keyCode:229},true],
 [{key:"Enter",ctrlKey:true},true],
 [{key:"Enter",metaKey:true},true],
 [{key:"Enter",altKey:true},true],
 [{key:"Enter",shiftKey:true},true],
 [{key:"Enter",repeat:true,defaultPrevented:true},false],
 [{key:" ",repeat:true},false],
 [{key:"Tab",repeat:true},false]
]){
 let cancelled=false;
 listeners.keydown?.({...event,preventDefault(){cancelled=true}});
 assert.equal(cancelled,expectedCancel,JSON.stringify(event));
 if(event.key==="Enter"&&!cancelled&&!event.defaultPrevented)listeners.click();
}
assert.equal(calls,1);
listeners.click(); // click/touch is still intentional
assert.equal(calls,2);
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
