// Optional browser regression. App requests are fulfilled locally with fixtures.
import assert from "node:assert/strict";
import fs from "node:fs/promises";
import {createRequire} from "node:module";
import path from "node:path";

const dependencyRoot = process.env.NETSCOPE_PLAYWRIGHT_DIR;
if (!dependencyRoot) throw new Error("Set NETSCOPE_PLAYWRIGHT_DIR to a local Playwright installation.");
const require = createRequire(path.resolve(dependencyRoot, "package.json"));
const {chromium} = require("playwright");
const html = await fs.readFile(process.env.NETSCOPE_FIXTURE_HTML ??
  new URL("../netscope/static/index.html", import.meta.url), "utf8");
const fixtureOrigin = "http://netscope-fixture.invalid";
const browser = await chromium.launch({
  headless: true,
  executablePath: process.env.NETSCOPE_CHROMIUM,
  args: ["--disable-background-networking", "--host-resolver-rules=MAP * ~NOTFOUND"],
});
const errors = [], unexpected = [];
let cases = 0;
try {
  for (const width of [360, 1280]) {
    const context = await browser.newContext({
      viewport: {width, height: 800}, serviceWorkers: "block",
    });
    const requests = [];
    await context.route("**/*", async route => {
      const request = route.request();
      if (request.url() === fixtureOrigin + "/" && request.method() === "GET") {
        await route.fulfill({contentType: "text/html; charset=utf-8", body: html});
      } else if (request.url() === fixtureOrigin + "/api/run" && request.method() === "POST") {
        requests.push({route, body: request.postDataJSON()});
      } else {
        unexpected.push(request.url());
        await route.abort();
      }
    });
    const page = await context.newPage();
    page.on("pageerror", error => errors.push(error.message));
    await page.goto(fixtureOrigin + "/");
    const get = id => page.locator("#" + id);
    const expectBusy = async (value) => {
      await page.waitForFunction((busy) => document.querySelector("#result")
        .getAttribute("aria-busy") === busy, value, {timeout: 3000});
      assert.equal(await get("diagnosisStatus").textContent(),
        await get("resultTitle").textContent(), "announce only the current status");
    };
    for (const lang of ["tg", "ru", "en"]) {
      await get("language").selectOption(lang);
      const first = page.waitForRequest(fixtureOrigin + "/api/run");
      await get("target").fill("first.example.invalid");
      await get("diagnose").click();
      await first;
      await expectBusy("true");
      const success = requests.at(-1);
      await success.route.fulfill({json: {ok:true,result:{
        host:"first.example.invalid", status:"healthy", checks:{dns:{ok:true}},
        findings:[{title:"Fixture finding",why:"Fixture explanation",action:"Fixture step"}],
      }}});
      await expectBusy("false");
      assert.equal(await get("checks").locator(".check").count(), 4);
      assert.equal(await get("findings").locator(".finding").count(), 1);
      assert.equal(await get("details").isVisible(), true);
      await get("details").locator("summary").click();
      assert.match(await get("raw").innerText(), /first\.example\.invalid/);

      const before = requests.length;
      const second = page.waitForRequest(fixtureOrigin + "/api/run");
      await get("target").fill("second.example.invalid");
      await get("target").press("Enter");
      await second;
      await expectBusy("true");
      await get("target").press("Enter");
      assert.equal(await get("checks").locator(".check").count(), 0, "old check tiles cleared");
      assert.equal(await get("findings").locator(".finding").count(), 0, "old findings cleared");
      assert.equal(await get("raw").textContent(), "", "old JSON cleared");
      assert.equal(await get("details").isHidden(), true, "no details while waiting");
      assert.equal(await get("resultTag").getAttribute("class"), "tag", "no stale color");
      assert.equal(requests.length, before + 1, "no duplicate submit while waiting");

      const failure = requests.at(-1);
      assert.deepEqual(failure.body, {action:"diagnose",host:"second.example.invalid",lang});
      await failure.route.fulfill({status:400,json:{ok:false,error:"Fixture error"}});
      await expectBusy("false");
      assert.equal(await get("diagnose").isEnabled(), true);
      assert.equal(await get("findings").innerText(), "Fixture error");
      assert.equal(await get("checks").locator(".check").count(), 0);
      assert.equal(await get("details").isHidden(), true);
      assert.equal(await get("diagnosisStatus").getAttribute("role"), "status");
      assert.equal(await get("result").getAttribute("aria-live"), null);
      cases += 1;
    }
    await context.close();
  }
  assert.deepEqual(errors, [], "no page errors");
  assert.deepEqual(unexpected, [], "no external requests (all unrecognized requests are blocked)");
  console.log("NetScope result lifecycle verification: " + cases + "/6, no external requests.");
} finally {
  await browser.close();
}
