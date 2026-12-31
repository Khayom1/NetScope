"""Unchanged share feedback must not be written again during UI refresh."""
import shutil
import subprocess
import unittest
from pathlib import Path


class WebFeedbackAnnouncementTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node needed for isolated UI fixture")
    def test_feedback_unchanged_refresh_and_deliberate_repeat(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync(process.argv[1],"utf8");
const start=html.indexOf("function updateDownloadFeedback("),end=html.indexOf("function statusOnlyFormat(",start);
assert.ok(start>=0&&end>start);
function make(){let value="",writes=0;return {get textContent(){return value},set textContent(v){value=v;writes++},get writes(){return writes}}}
const nodes={downloadStatus:make(),statusOnlyFeedback:make()};
const words={en:{downloadRequested:"Requested"},tg:{downloadRequested:"Дархост шуд"}};
const ctx={$:id=>nodes[id],words,lang:"en",downloadFeedback:"",statusOnlyFeedback:""};
vm.createContext(ctx);vm.runInContext(html.slice(start,end),ctx);
for(const [fn,key,id] of [["updateDownloadFeedback","downloadFeedback","downloadStatus"],["updateStatusOnlyFeedback","statusOnlyFeedback","statusOnlyFeedback"]]){
 const node=nodes[id];ctx.lang="en";
 ctx[fn]();assert.equal(node.writes,0);
 ctx[key]="downloadRequested";ctx[fn]();assert.equal(node.writes,1);assert.equal(node.textContent,"Requested");
 ctx[fn]();ctx[fn]();assert.equal(node.writes,1);
 ctx[fn](undefined,true);assert.equal(node.writes,2);
 ctx.lang="tg";ctx[fn]();assert.equal(node.writes,3);assert.equal(node.textContent,"Дархост шуд");
 ctx[key]="";ctx[fn]();ctx[fn]();assert.equal(node.writes,4);assert.equal(node.textContent,"");
}
assert.match(html,/function downloadReport\([\s\S]*?updateDownloadFeedback\(undefined,true\)/);
assert.match(html,/function downloadStatusOnly\([\s\S]*?updateStatusOnlyFeedback\(undefined,true\)/);
assert.match(html,/function selectReportText\([\s\S]*?updateDownloadFeedback\(undefined,true\)/);
'''
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
