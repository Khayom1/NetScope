// Optional, offline cross-path contract: one synthetic saved report is shared
// between the real local report-status CLI and an intercepted browser fixture.
import assert from "node:assert/strict";
import fs from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const repo = fileURLToPath(new URL("../", import.meta.url));
const dependencyRoot = process.env.NETSCOPE_PLAYWRIGHT_DIR;
if (!dependencyRoot) throw new Error("Set NETSCOPE_PLAYWRIGHT_DIR to a local Playwright installation.");
const require = createRequire(path.resolve(dependencyRoot, "package.json"));
const { chromium } = require("playwright");
const html = await fs.readFile(path.join(repo, "netscope/static/index.html"), "utf8");
const guide = await fs.readFile(path.join(repo, "docs/status-sharing.md"), "utf8");
const sections = guide.split(/^## ([a-z]{2}|Commands)$/m);
const localizedGuides = new Map();
for (let i = 1; i < sections.length; i += 2) localizedGuides.set(sections[i],sections[i+1]);
function documentedLabels(locale,labels) {
  const section=localizedGuides.get(locale);
  assert.ok(section,`Missing localized sharing guide: ${locale}`);
  for (const label of labels) assert.ok(section.includes("**"+label.trim()+"**"),`Missing guide control label for ${locale}: ${label}`);
}
const python = process.env.NETSCOPE_PYTHON ?? "python3";
const fixtureOrigin = "http://netscope-parity-fixture.invalid";
const localeMapping = [
  ["en","en"], ["tg","tg"], ["ru","ru"], ["uz","uz-Latn"], ["tr","tr"],
  ["es","es"], ["fr","fr"], ["de","de"], ["pt","pt"],
  ["it","it"], ["id","id"], ["az","az"],
  ["zh","zh","zh-Hans"], ["hi","hi"], ["ja","ja"],
];
// Default to the full matrix so an accidental loss of a locale cannot
// silently lower coverage. Earlier 9/12-locale revision checks must opt in.
const expectedLocaleCount = process.env.NETSCOPE_STATUS_PARITY_EXPECT_LOCALES ?? "15";
assert.ok(["9","12","15"].includes(expectedLocaleCount),"Expected locale count must be 9 or 12 (older baseline) or 15 (current)");
const locales = localeMapping.slice(0,Number(expectedLocaleCount));
const note = "Status only; not a full diagnostic report or a security assessment.";
const sentinels = [
  "parity-private-host.invalid", "192.0.2.77", "2001:db8::77",
  "parity-private-error", "parity-private-finding", "parity-private-path",
  "parity-private-ping", "parity-private-key", "parity-private-time",
  "parity-private-id", "parity-private-unknown-status",
];
const states = [
  ["healthy","healthy"], ["limited","limited"], ["problem","problem"],
  [sentinels[10],"unavailable"],
];
function fixture(status) {
  return {
    status, host: sentinels[0],
    checks: {
      dns: { addresses: [sentinels[1],sentinels[2]] },
      ping: { output: sentinels[6], error: sentinels[3] },
    },
    findings: [{title:sentinels[4],why:sentinels[0],action:sentinels[5]}],
    error:sentinels[3], path:sentinels[5], timestamp:sentinels[8],
    identifier:sentinels[9], [sentinels[7]]:sentinels[5],
  };
}
function noPrivateFields(value) {
  for (const sentinel of sentinels) assert.ok(!value.includes(sentinel),"private fixture text leaked into status-only output");
}
function stripTerminalLineEnd(stdout) {
  // The CLI prints its final terminal newline; the browser preview/download
  // does not include it. Normalize the platform's terminal line ending only.
  const normalized = stdout.replace(/\r\n/g,"\n");
  assert.ok(normalized.endsWith("\n"),"CLI stdout ends with a terminal newline");
  return normalized.slice(0,-1);
}

const work = await fs.mkdtemp(path.join(os.tmpdir(),"netscope-status-parity-"));
let browser;
try {
  const guard = path.join(work,"guard");
  const artifacts = path.join(work,"reports");
  const downloadsPath = path.join(work,"downloads");
  await fs.mkdir(guard);
  await fs.mkdir(artifacts);
  await fs.mkdir(downloadsPath);
  // Force the CLI child to remain offline even if report-status accidentally
  // starts a diagnostic. The only supplied input is one local JSON file.
  await fs.writeFile(path.join(guard,"sitecustomize.py"),[
    "import sys",
    "def offline(event, args):",
    "    if event.startswith('socket.') or event in {'subprocess.Popen', 'os.system', 'os.posix_spawn'}:",
    "        raise RuntimeError('No network or diagnostic subprocess in parity fixture')",
    "sys.addaudithook(offline)",
    "",
  ].join("\n"),"utf8");
  function localCommand(args) {
    const result = spawnSync(python,["-B","-m","netscope",...args],{
      cwd:repo,encoding:"utf8",timeout:15000,maxBuffer:1024*1024,
      env:{
        ...process.env, PYTHONPATH:guard, PYTHONUTF8:"1", PYTHONIOENCODING:"utf-8",
        PYTHONDONTWRITEBYTECODE:"1",
      },
    });
    assert.ifError(result.error);
    assert.equal(result.signal,null);
    assert.equal(result.status,0,result.stderr);
    assert.equal(result.stderr,"");
    return stripTerminalLineEnd(result.stdout);
  }
  function localStatus(file,locale) {
    const args = ["report-status",file];
    if (locale !== undefined) args.push("--locale",locale);
    const text=localCommand(args);
    noPrivateFields(text);
    return text;
  }
  const help=localCommand(["report-status","--help"]).replace(/\s+/g," ");
  const advertisedCLI=help.match(/show localized text rather than default JSON: ([a-z, ]+?) --version/);
  assert.ok(advertisedCLI,"The help must list all supported status-text locales");
  assert.deepEqual(advertisedCLI[1].split(",").map(x=>x.trim()).sort(),locales.map(([locale])=>locale).sort(),"CLI help coverage must equal the selected full test matrix");

  const inputs = [];
  for (const [i,[rawStatus,code]] of states.entries()) {
    const report=fixture(rawStatus);
    const file=path.join(artifacts,`report-${i}.json`);
    const bytes=JSON.stringify(report,null,2)+"\n";
    await fs.writeFile(file,bytes,"utf8");
    const canonical=localStatus(file);
    assert.deepEqual(JSON.parse(canonical),{status:code,note});
    const localized=new Map();
    for (const [locale] of locales) {
      const text=localStatus(file,locale);
      assert.equal(text.split("\n").length,2);
      assert.ok(text.split("\n")[0].includes(": "+code+" ("),"canonical status code is retained");
      localized.set(locale,text);
    }
    assert.equal(await fs.readFile(file,"utf8"),bytes,"saved input is unchanged");
    inputs.push({report,file,bytes,canonical,localized});
  }
  assert.deepEqual((await fs.readdir(artifacts)).sort(),inputs.map(x=>path.basename(x.file)).sort(),"CLI does not create output files");

  browser = await chromium.launch({
    headless:true, executablePath:process.env.NETSCOPE_CHROMIUM,
    downloadsPath,
    args:["--disable-background-networking","--host-resolver-rules=MAP * ~NOTFOUND"],
  });
  const unexpected=[],errors=[],requests=[],observedDownloads=[];
  let pageLoads=0,previews=0,downloadCount=0,fixtureRuns=0;
  // Independent groups keep browser download limits from coupling otherwise
  // independent matrix cases. Do not change any browser download policy.
  const groups=Array.from({length:locales.length/3},(_,i)=>locales.slice(i*3,i*3+3));
  for (const input of inputs) {
    for (const group of groups) {
      const context = await browser.newContext({
        serviceWorkers:"block",acceptDownloads:true,viewport:{width:640,height:900}
      });
      let activeReport=null;
      try {
        await context.route("**/*",async route=>{
          const request=route.request();
          if (request.url()===fixtureOrigin+"/" && request.method()==="GET") {
            pageLoads++;
            await route.fulfill({contentType:"text/html; charset=utf-8",body:html});
          } else if (request.url()===fixtureOrigin+"/api/run" && request.method()==="POST" && activeReport) {
            requests.push(request.postDataJSON());
            // Completely intercepted fixture response, not a diagnostic.
            await route.fulfill({json:{ok:true,result:activeReport}});
          } else {
            unexpected.push(request.url());
            await route.abort();
          }
        });
        const page=await context.newPage();
        page.on("pageerror",error=>errors.push(error.message));
        page.on("download",file=>observedDownloads.push(file.suggestedFilename()));
        await page.goto(fixtureOrigin+"/");
        const get=id=>page.locator("#"+id);
        const advertised=await get("language").locator("option").evaluateAll(options=>options.map(option=>option.value));
        assert.deepEqual(advertised.sort(),locales.map(([,uiLocale])=>uiLocale).sort(),"UI locale coverage must equal the selected full test matrix");
        const share=get("statusOnly"),preview=get("statusOnlyText"),choice=get("statusOnlyFormat"),download=get("downloadStatusOnly");
        async function compareCurrent(expected,filename) {
          assert.equal(await preview.inputValue(),expected,"browser preview equals real local CLI output");
          noPrivateFields(await preview.inputValue());
          previews++;
          const event=page.waitForEvent("download",{timeout:10000});
          await download.press("Enter");
          const file=await event.catch(error=>{
            throw new Error(`No download event after ${downloadCount} verified exports (${filename}): ${error.message}`);
          });
          assert.equal(file.suggestedFilename(),filename,"generic name contains no private fixture text");
          assert.equal(await file.failure(),null);
          const bytes=await fs.readFile(await file.path(),"utf8");
          assert.equal(bytes,expected,"download bytes equal preview and CLI (without terminal newline)");
          noPrivateFields(bytes);
          downloadCount++;
          await file.delete();
        }
        await get("language").selectOption(group[0][1]);
        assert.equal(await share.isHidden(),true,"no summary before the intercepted result");
        assert.equal(await choice.inputValue(),"json","fresh report defaults to canonical JSON");
        const beforeRequests=requests.length,beforeDownloads=observedDownloads.length;
        activeReport=input.report;
        await get("target").fill(sentinels[0]);
        const submitted=page.waitForRequest(fixtureOrigin+"/api/run");
        await get("diagnose").click();
        await submitted;
        await share.waitFor({state:"visible"});
        await page.waitForFunction(()=>document.querySelector("#result").getAttribute("aria-busy")==="false");
        activeReport=null;
        fixtureRuns++;
        assert.equal(requests.length,beforeRequests+1,"exactly one intercepted request for this fixture");
        assert.equal(requests.at(-1).host,sentinels[0]);
        assert.equal(await share.evaluate(el=>el.open),false);
        assert.equal(await choice.inputValue(),"json");
        const raw=await get("raw").textContent();
        assert.deepEqual(JSON.parse(raw),input.report,"completed full report retained locally");
        await share.locator("summary").click();
        for (const [locale,uiLocale,semanticLocale=uiLocale] of group) {
          await get("language").selectOption(uiLocale);
          assert.equal(await page.locator("html").getAttribute("lang"),semanticLocale);
          if(locale==="zh") {
            assert.equal(await get("language").locator('option[value="zh"]').getAttribute("lang"),"zh-Hans");
          }
          await choice.selectOption("json");
          assert.equal(await preview.getAttribute("lang"),"en");
          documentedLabels(locale,[
            await share.locator("summary").textContent(),
            await get("statusOnlyFormatLabel").textContent(),
            await choice.locator('option[value="json"]').textContent(),
            await get("copyStatusOnly").textContent(),
            await download.textContent(),
          ]);
          await compareCurrent(input.canonical,"netscope-status.json");
          await choice.selectOption("text");
          assert.equal(await preview.getAttribute("lang"),semanticLocale);
          documentedLabels(locale,[
            await choice.locator('option[value="text"]').textContent(),
            await get("copyStatusOnly").textContent(),
            await download.textContent(),
          ]);
          await compareCurrent(input.localized.get(locale),"netscope-status.txt");
          assert.equal(requests.length,beforeRequests+1,"language, format and downloads never submit a new request");
          assert.equal(await get("raw").textContent(),raw);
        }
        assert.equal(observedDownloads.length,beforeDownloads+group.length*2,"only explicit downloads create files");
        await get("clearResult").click();
        assert.equal(await share.isHidden(),true);
        assert.equal(await choice.inputValue(),"json");
        assert.equal(await preview.inputValue(),"");
        assert.equal(await fs.readFile(input.file,"utf8"),input.bytes);
        assert.equal(requests.length,beforeRequests+1,"clear does not submit again");
      } finally {
        await context.close();
      }
    }
  }
  assert.equal(fixtureRuns,states.length*groups.length);
  assert.equal(pageLoads,fixtureRuns);
  assert.equal(requests.length,fixtureRuns);
  assert.equal(previews,states.length*locales.length*2);
  assert.equal(downloadCount,previews);
  assert.deepEqual(unexpected,[],"no unmocked requests");
  assert.deepEqual(errors,[],"no browser exceptions");
  console.log(`Status parity: ${states.length} actual local JSON + ${states.length*locales.length} actual CLI localized text outputs; ${previews} browser previews + ${downloadCount} exact explicit downloads across ${locales.length} languages × 4 recorded statuses × 2 formats. Only ${requests.length} intercepted fixture POSTs; no additional requests, external requests, input changes or private field leaks.`);
} finally {
  if(browser) await browser.close();
  await fs.rm(work,{recursive:true,force:true});
}
