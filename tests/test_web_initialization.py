"""The existing Diagnose action is unavailable until the local UI initializes."""
import shutil
import subprocess
import unittest
from pathlib import Path
from html.parser import HTMLParser


class InitialDiagnosisTests(unittest.TestCase):
    def test_static_action_starts_disabled_and_enables_after_initialization(self):
        page = (Path(__file__).resolve().parents[1] / "netscope/static/index.html").read_text(
            encoding="utf-8"
        )
        buttons = []

        class Parser(HTMLParser):
            def handle_starttag(self, tag, attrs):
                values = dict(attrs)
                if tag == "button" and values.get("id") == "diagnose":
                    buttons.append(values)

        Parser().feed(page)
        self.assertEqual(len(buttons), 1)
        self.assertIn("disabled", buttons[0])
        self.assertIn('applyTheme();\napplyLanguage();\n$("diagnose").disabled=false;', page)

    @unittest.skipUnless(shutil.which("node"), "Node is needed for the isolated UI function test")
    def test_disabled_action_never_starts_request_even_if_invoked(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const start=html.indexOf("async function diagnose(){");
const source=html.slice(start,html.indexOf('$("language").addEventListener',start));
const button={disabled:true,getAttribute(){return null}};
const ctx={$:id=>id==="diagnose"?button:{value:"example.com"},
 fetch(){throw Error("unavailable action started a request")}};
vm.createContext(ctx);vm.runInContext(source,ctx);
ctx.diagnose().then(()=>assert.equal(button.disabled,true)).catch(e=>{
 console.error(e);process.exitCode=1;
});
'''
        r = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                           capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(r.returncode, 0, r.stderr)
