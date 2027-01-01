/* Offline Web response model for the cross-interface journey.
 * Runs selected production functions against a small in-memory DOM contract.
 * No browser, transport, real downloads, localStorage, user data or network.
 * Reads the real Python handler response envelopes from stdin.
 */
"use strict";
const fs = require("node:fs"), vm = require("node:vm");
const assert = require("node:assert/strict"), {Blob} = require("node:buffer");
const html = fs.readFileSync(process.argv[2], "utf8");
const journeys = JSON.parse(fs.readFileSync(0, "utf8"));
assert.ok(Array.isArray(journeys) && journeys.length);
const part = (a, b) => {
  const start = html.indexOf(a), end = html.indexOf(b, start + a.length);
  assert.ok(start >= 0 && end > start, "Required production section " + a);
  return html.slice(start, end);
};
const object = key => {
  const begin = html.indexOf("const " + key + "=");
  const end = html.indexOf("\n};", begin);
  assert.ok(begin >= 0 && end > begin, "Required catalog " + key);
  return html.slice(begin, end + 3);
};
const source = [
  part("const serviceRateLimitMessage=", ";")+";",
  object("words"), object("statusOnlyTextPacks"),
  part("const checkLabels=", "\nlet completed="),
  part("const diagnosticLocales=", ";")+";",
  part("const statusOnlyCaveat=", "\n// The fixed labels"),
  part("function node(", "function showHostError("),
  part("function statusOnlyFormat(", "// Keep the whole fixed preview"),
  part("function openStatusOnlyPayload(", "function clearStatusOnlySession("),
  part("async function copyStatusOnly(", "function rawOwnsSelection("),
  part("function clearResultContents(", "function downloadReport("),
  part("function downloadReport(", "function dismissResult("),
  part("function dismissResult(", '$("language").addEventListener("change"'),
  "\nthis.app={diagnose,dismissResult,statusOnlyPayload,downloadReport,downloadStatusOnly,copyStatusOnly}; this.words=words;"
].join("\n");
class Element {
  constructor(tag = "") {
    this.tag = tag; this.hidden = false; this.open = false; this.disabled = false;
    this.value = ""; this.className = ""; this.textContent = ""; this.children = [];
    this.attrs = new Map();
    this.style = {removeProperty(){}};
  }
  setAttribute(name, value) { this.attrs.set(name, String(value)); }
  getAttribute(name) { return this.attrs.has(name) ? this.attrs.get(name) : null; }
  removeAttribute(name) { this.attrs.delete(name); }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; }
  querySelectorAll(selector) {
    const all = [], visit = n => { for (const c of n.children) { all.push(c); visit(c); } };
    visit(this);
    if (selector === ".check dd") return all.filter(n => n.tag === "dd");
    if (selector === ".finding b") return all.filter(n => n.tag === "b");
    if (selector === ".findings-empty") return all.filter(n => n.className === "findings-empty");
    throw Error("Unimplemented virtual selector: " + selector);
  }
  focus(){}
}
function model() {
  const elements = new Map(), $ = id => {
    if (!elements.has(id)) elements.set(id, new Element());
    return elements.get(id);
  };
  $("statusOnly").hidden = true;
  $("statusOnlyFormat").value = "json";
  let queued = null, calls = 0, requested = null, nextUrl = 0;
  const urlBlobs = new Map(), files = [], clipboard = [], links = new Set();
  const doc = {createElement: tag => {const el=new Element(tag);
    el.click=()=>{assert.equal(el.tag,"a");assert.ok(links.has(el));assert.ok(urlBlobs.has(el.href));files.push({name:el.download,blob:urlBlobs.get(el.href)});};
    el.remove=()=>links.delete(el);return el;},body:{append:el=>links.add(el)}};
  const context = {
    $, document: doc, lang: "en", completed: null, resultCleared: false,
    Blob, URL:{createObjectURL(blob){const key="blob:synthetic/"+(++nextUrl);urlBlobs.set(key,blob);return key;},
    revokeObjectURL(key){urlBlobs.delete(key);}}, setTimeout(fn){fn();},
    navigator:{clipboard:{async writeText(text){clipboard.push(text);}}},
    reportLanguage: "", downloadFeedback: "", statusOnlyFeedback: "", statusOnlyRevision: 0,
    // Only unrelated layout, feedback and preference side effects are mocked.
    // The validation, render, check interpretation, summary, and reset functions
    // above are the real embedded Web UI code.
    clearHostError(){}, updateLanguageNotes(){}, updateDraftNotice(){}, setActionLabel(){},
    clearRawReportSelection(){}, updateDownloadFeedback(){}, showChecking(){},
    updateStatusOnlyPresentation(){}, updateStatusOnlyFeedback(){}, showHostError(){ throw Error("Unexpected empty host"); },
    fetch(path, options) {
      assert.equal(path, "/api/run"); assert.equal(options.method, "POST");
      assert.equal(options.headers["Content-Type"], "application/json");
      calls++; requested = JSON.parse(options.body);
      assert.ok(queued, "Unexpected request: no fixture scheduled");
      const next = queued; queued = null;
      return next;
    }
  };
  vm.createContext(context, {codeGeneration: {strings: false, wasm: false}});
  vm.runInContext(source, context, {timeout: 1000, filename:"netscope-embedded-ui.js"});
  const app = context.app;
  function prepare(c, response = c.envelope, status = 200) {
    context.lang = c.language;
    $("target").value = " " + c.host + " ";
    let release;
    queued = new Promise(resolve => {release = () => resolve({
      ok: status >= 200 && status < 300, status, json: async () => response
    });});
    const previous = calls;
    const pending = app.diagnose();
    assert.equal(calls, previous + 1);
    assert.equal($("result").getAttribute("aria-busy"), "true");
    assert.equal($("diagnose").getAttribute("aria-disabled"), "true");
    assert.equal($("raw").textContent, "");
    assert.equal($("statusOnly").hidden, true);
    assert.equal(app.statusOnlyPayload("json"), "", "No export while pending");
    assert.deepEqual(requested, {action: "diagnose", host: c.host, lang: c.language});
    const size=files.length;app.downloadReport();app.downloadStatusOnly();
    assert.equal(files.length,size,"No stale download while a request is pending");
    return {pending, release, previous};
  }
  async function success(c) {
    const op = prepare(c);
    await app.diagnose(); // actual busy guard must not dispatch twice
    assert.equal(calls, op.previous + 1);
    op.release(); await op.pending;
    assert.equal($("result").getAttribute("aria-busy"), "false");
    assert.equal($("diagnose").getAttribute("aria-disabled"), null);
    assert.equal($("statusOnly").hidden, false);
    assert.equal($("copyStatusOnly").disabled, false);
    assert.equal($("downloadStatusOnly").disabled, false);
    assert.equal($("details").hidden, false);
    const data = JSON.parse($("raw").textContent);
    assert.deepEqual(data, c.envelope.result);
    assert.deepEqual(JSON.parse(app.statusOnlyPayload("json")), c.summary);
    assert.equal(app.statusOnlyPayload("text"), c.summaryText);
    const t = context.words[c.language], status = c.summary.status, chk = data.checks;
    const recorded = $("checks").querySelectorAll(".check dd").map(n=>n.textContent);
    assert.equal(recorded[0], chk.dns.ok ? t.passed : t.failed);
    assert.equal(recorded[1], chk.tcp_443.open ? t.passed : t.failed);
    assert.equal(recorded[2], (chk.https.ok ? t.passed : t.failed) +
                              (chk.https.status_code ? " · HTTP "+chk.https.status_code : ""));
    if (chk.ping.statistics?.packet_loss_percent === 0) assert.equal(recorded[3], t.passed);
    else if (chk.ping.statistics?.packet_loss_percent > 0) assert.ok(recorded[3].startsWith(t.partialLoss));
    else assert.equal(recorded[3], t.checkUnavailable);
    assert.equal($("resultTag").textContent, t.badge[status]);
    assert.equal($("resultTag").className, "tag "+status);
    assert.equal($("resultTargetHost").textContent, c.host);
    assert.equal($("findings").children.length, data.findings.length);
    $("findings").children.forEach((item, i) => {
      const f = data.findings[i];
      assert.deepEqual(item.children.slice(0,2).map(n=>n.textContent), [f.title, f.why]);
      assert.equal(item.children[2].children[1].textContent, f.action);
      assert.equal(item.children[0].lang, c.language);
    });
    for(const marker of [c.host,"192.0.2.34","JOURNEY_RAW_ONLY_73"]){
      assert.ok(!app.statusOnlyPayload("json").includes(marker));
      assert.ok(!app.statusOnlyPayload("text").includes(marker));
    }
  }
  async function exportFiles(c) {
    const first = files.length, oldCalls = calls, oldClipboard = clipboard.length;
    // Both disclosure controls must be opened by the user first.
    app.downloadReport();app.downloadStatusOnly();
    assert.equal(files.length,first);
    $("details").open=true; $("statusOnly").open=true;
    $("statusOnlyFormat").value="json";
    app.downloadReport();app.downloadStatusOnly();await app.copyStatusOnly();
    $("statusOnlyFormat").value="text";
    app.downloadStatusOnly();await app.copyStatusOnly();
    const entries=await Promise.all(files.slice(first).map(async f=>({name:f.name,type:f.blob.type,body:await f.blob.text()})));
    assert.deepEqual(entries.map(e=>e.name),["netscope-report.json","netscope-status.json","netscope-status.txt"]);
    assert.deepEqual(entries.map(e=>e.type),["application/json","application/json","text/plain;charset=utf-8"]);
    assert.deepEqual(JSON.parse(entries[0].body),c.envelope.result);
    assert.deepEqual(JSON.parse(entries[1].body),c.summary);
    assert.equal(entries[2].body,c.summaryText);
    assert.deepEqual(clipboard.slice(oldClipboard),[entries[1].body,c.summaryText]);
    assert.equal(calls,oldCalls,"Exports cannot re-run a diagnostic");
    assert.equal(urlBlobs.size,0,"Temporary Blob URLs must be revoked");
    assert.equal(links.size,0,"Temporary anchors must be removed");
    $("details").open=false;$("statusOnly").open=false;
    return {id:c.id,language:c.language,full:entries[0].body,status:entries[1].body};
  }
  async function reject(c, body, status=200) {
    const op = prepare(c, body, status); op.release(); await op.pending;
    assert.equal($("raw").textContent, "");
    assert.equal($("details").hidden, true);
    assert.equal($("statusOnly").hidden, true);
    assert.equal($("copyStatusOnly").disabled, true);
    assert.equal($("downloadStatusOnly").disabled, true);
    assert.equal($("result").getAttribute("aria-busy"), "false");
    assert.equal($("diagnose").getAttribute("aria-disabled"), null);
    assert.equal(app.statusOnlyPayload("json"), "");
    assert.equal(app.statusOnlyPayload("text"), "");
    assert.equal($("resultTag").className,"tag problem");
  }
  function clear(){
    app.dismissResult(); assert.equal($("result").hidden, true);
    assert.equal($("resultTargetHost").textContent, "");
    assert.equal($("raw").textContent, "");
    assert.equal($("statusOnly").hidden, true);
    assert.equal(app.statusOnlyPayload("json"), "");
  }
  return {success,reject,clear,exportFiles};
}
(async()=>{
 const m = model();
 let cleared = 0;const exports=[];
 for(const c of journeys){await m.success(c);exports.push(await m.exportFiles(c));m.clear();cleared++;}
 // One live flow through success, an invalid host echo, a malformed result,
 // an actual error envelope, and a recovered success. No stale prior export.
 const c=journeys[0];
 await m.success(c);
 await m.reject(c,{...c.envelope,result:{...c.envelope.result,host:"other.invalid"}});
 await m.success(c);
 await m.reject(c,{...c.envelope,result:{...c.envelope.result,findings:null}});
 await m.success(c);
 await m.reject(c,{ok:false,error:"Synthetic service unavailable"},500);
 await m.success(c);m.clear();
 process.stdout.write(JSON.stringify({journeys:journeys.length,rejected:3,cleared,exports}));
})().catch(e=>{console.error(e);process.exitCode=1;});
