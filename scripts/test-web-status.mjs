// Optional browser regression. App requests are fulfilled locally with fixtures.
import assert from "node:assert/strict";
import fs from "node:fs/promises";
import {EventEmitter, once} from "node:events";
import {createRequire} from "node:module";
import path from "node:path";

const dependencyRoot = process.env.NETSCOPE_PLAYWRIGHT_DIR;
if (!dependencyRoot) throw new Error("Set NETSCOPE_PLAYWRIGHT_DIR to a local Playwright installation.");
const require = createRequire(path.resolve(dependencyRoot, "package.json"));
const {chromium} = require("playwright");
const html = await fs.readFile(process.env.NETSCOPE_FIXTURE_HTML ??
  new URL("../netscope/static/index.html", import.meta.url), "utf8");
const fixtureOrigin = "http://netscope-fixture.invalid";
// Statistics are returned by the existing ping JSON contract, even on nonzero exit.
const pingFixtures = [
  ["partialLoss", {ok:false, returncode:1, statistics:{packet_loss_percent:33.3}}],
  ["partialLoss", {ok:true, returncode:0, statistics:{packet_loss_percent:25}}],
  ["passed", {ok:true, returncode:0, statistics:{packet_loss_percent:0}}],
  ["noReply", {ok:false, returncode:1, statistics:{packet_loss_percent:100}}],
  ["noReply", {ok:true, returncode:0, statistics:{packet_loss_percent:100}}],
  ["unavailable", {ok:false, returncode:1, statistics:{}}],
  ["unavailable", {ok:false, error:"ping command not found"}],
  ["unavailable", {ok:false, returncode:1, statistics:{packet_loss_percent:"33.3"}}],
  ["unavailable", {ok:true, returncode:0, statistics:{}}],
  ["unavailable", undefined],
  ["unavailable", {ok:false, statistics:{packet_loss_percent:0}}],
];
const languageNames = {tg: "Забон", ru: "Язык", en: "Language"};
const pageTitles = {
  tg:"NetScope — Ташхиси пайвасти интернет",
  ru:"NetScope — Диагностика подключения к интернету",
  en:"NetScope — Understand your connection",
};
const downloadWords = {
  tg:["Боргирии JSON","Файл метавонад суроғаҳои шабакаро дар бар гирад."],
  ru:["Скачать JSON","Файл может содержать сетевые адреса."],
  en:["Download JSON","The file may contain network addresses."],
};
const downloadFeedbackWords={
  tg:["Боргирӣ дархост шуд. Бахши боргириҳои браузерро бинед.","Боргирӣ дастрас нест. Метавонед матни JSON-ро интихоб ва нусхабардорӣ кунед."],
  ru:["Запрошено сохранение файла. Проверьте загрузки браузера.","Сохранение недоступно. Можно выделить и скопировать текст JSON."],
  en:["Download requested. Check your browser’s downloads.","Download unavailable. You can select and copy the JSON text."],
};
const clearWords = {
  tg:["Пок кардани натиҷа","Натиҷа пок шуд."],
  ru:["Очистить результат","Результат очищен."],
  en:["Clear result","Result cleared."],
};
const cardGlyphs=["◎","⌕","⇄","⌁","◇","⌖"];
const cardNames={
  tg:["Ташхиси ҳушманд","Санҷиши DNS","Санҷиши порти TCP","Ping","Санҷиши IPv6","Traceroute"],
  ru:["Умная диагностика","Проверка DNS","Проверка TCP-порта","Ping","Проверка IPv6","Traceroute"],
  en:["Smart diagnosis","DNS lookup","TCP port check","Ping","IPv6 check","Traceroute"],
};
const actionName=lang=>uiWords[lang].button.replace(/ ↗$/,"");
const draftNoticeWords={
  tg:"Суроға дар майдон аз суроғаи фиристодашуда фарқ мекунад. Тағйирот ҳанӯз санҷида нашудааст.",
  ru:"Адрес в поле отличается от отправленного. Изменения ещё не проверены.",
  en:"The address in the field differs from the submitted address. Edits have not been checked.",
};
const appearanceWords = {
  tg:["Намуд","Торик","Равшан","Мисли дастгоҳ"],
  ru:["Оформление","Тёмное","Светлое","Как в системе"],
  en:["Appearance","Dark","Light","System"],
};
const addressLabels = {tg:"Сомона ё суроға барои санҷиш", ru:"Сайт или адрес для проверки",
  en:"Website or host to diagnose"};
const uiWords = {
  tg: {checking:"Санҷиш…", running:"САНҶИШ", button:"Пайвастро санҷед ↗",
    healthy:"Пайвасти бехатар дастрас аст", error:"Санҷиш анҷом наёфт", failed:"Ноком", tryLabel:"Чӣ кор кунед: "},
  ru: {checking:"Проверка…", running:"ПРОВЕРКА", button:"Проверить соединение ↗",
    healthy:"Защищённое соединение доступно", error:"Не удалось завершить проверку", failed:"Ошибка", tryLabel:"Что сделать: "},
  en: {checking:"Checking…", running:"RUNNING", button:"Diagnose connection ↗",
    healthy:"Your secure connection is reachable", error:"Could not complete diagnosis", failed:"Failed", tryLabel:"Try this: "},
};
const switchTo = {tg:"ru", ru:"en", en:"tg"};
const localizedFinding = {
  tg:{title:"Пайваст дастрас аст", why:"Ҷавоб гирифта шуд.", action:"Баъдтар санҷед."},
  ru:{title:"Соединение доступно", why:"Получен ответ.", action:"Проверьте позже."},
  en:{title:"Connection is reachable", why:"A response was received.", action:"Check again later."},
};
const targetLabelWords = {tg:"Суроғаи санҷиш:", ru:"Проверяемый адрес:", en:"Diagnosis target:"};
const longTarget = "a".repeat(63) + "." + "b".repeat(63) + "." + "c".repeat(63) + ".example.invalid";
const emptyHostWords = {
  tg:"Номи сомона ё суроғаи онро ворид кунед.",
  ru:"Введите адрес сайта или имя узла.",
  en:"Enter a website or host to start the diagnosis.",
};
const serviceErrors = {
  tg: {rateLimited:"Дархостҳо аз ҳад зиёданд. Як дақиқа интизор шавед ва боз кӯшиш кунед.", localUnavailable:"Ба хидмати маҳаллии NetScope пайваст шуда натавонистем. Санҷед, ки NetScope кор мекунад ва боз кӯшиш кунед.",
    invalidReply:"Ҷавоби хидмати маҳаллии NetScope хонда нашуд. Саҳифаро аз нав бор кунед ва боз кӯшиш кунед."},
  ru: {rateLimited:"Слишком много запросов. Подождите одну минуту и повторите попытку.", localUnavailable:"Не удалось связаться с локальной службой NetScope. Убедитесь, что NetScope запущен, и повторите попытку.",
    invalidReply:"Не удалось прочитать ответ локальной службы NetScope. Обновите страницу и повторите попытку."},
  en: {rateLimited:"Too many requests. Wait one minute.", localUnavailable:"Could not reach the local NetScope service. Check that NetScope is running and try again.",
    invalidReply:"Could not read the local NetScope service response. Reload the page and try again."},
};
const pingWords = {
  en: {partialLoss:"Partial loss", passed:"Passed", noReply:"No reply", unavailable:"Result unavailable"},
  ru: {partialLoss:"Частичная потеря", passed:"Успешно", noReply:"Нет ответа", unavailable:"Результат недоступен"},
  tg: {partialLoss:"Талафи қисмӣ", passed:"Муваффақ", noReply:"Ҷавоб нест", unavailable:"Натиҷа дастрас нест"},
};
const partialPercent = {
  tg:{25:"25%",33.3:"33,3%"},
  ru:{25:"25 %",33.3:"33,3 %"},
  en:{25:"25%",33.3:"33.3%"},
};
const partialPing = (lang,loss) => pingWords[lang].partialLoss + " (" + partialPercent[lang][loss] + ")";
const badgeWords = {
  en: {healthy:"HEALTHY", limited:"LIMITED", problem:"PROBLEM"},
  ru: {healthy:"ДОСТУПНО", limited:"ЧАСТИЧНО ДОСТУПНО", problem:"ПРОБЛЕМА"},
  tg: {healthy:"ДАСТРАС", limited:"ҚИСМАН ДАСТРАС", problem:"МУШКИЛ"},
};
const badgeCasesByStatus = ["healthy", "limited", "problem", "fixture-status", undefined];
// Measure the rendered placeholder, including opacity/alpha, against its actual field background.
const placeholderContrast=page=>page.locator("#target").evaluate(field=>{
  const rgb=value=>value.match(/[\d.]+/g).map(Number);
  const style=getComputedStyle(field,"::placeholder"), background=rgb(getComputedStyle(field).backgroundColor);
  const channels=rgb(style.color), opacity=Number(style.opacity)*(channels[3]??1);
  const foreground=channels.slice(0,3).map((channel,i)=>channel*opacity+background[i]*(1-opacity));
  const luminance=components=>{
    const [r,g,b]=components.map(channel=>{
      const v=channel/255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4;
    });
    return .2126*r+.7152*g+.0722*b;
  };
  const a=luminance(foreground),b=luminance(background.slice(0,3));
  return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
});
// A visible input/control border must be distinguishable from both its fill and
// surrounding surface. For a gradient, use the conservative minimum across
// opaque endpoints and underlying background; do not assume a single page color.
const controlBoundaryObservations=[];
async function observeControlBoundaries(page,ids,context){
  const samples=await page.evaluate(ids=>{
    const rgb=value=>value.match(/[\d.]+/g).map(Number);
    const luminance=components=>components.slice(0,3).map(channel=>{
      const v=channel/255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4;
    }).reduce((n,v,i)=>n+v*[.2126,.7152,.0722][i],0);
    const contrast=(a,b)=>{
      const A=luminance(a),B=luminance(b);
      return (Math.max(A,B)+.05)/(Math.min(A,B)+.05);
    };
    return ids.map(id=>{
      const el=document.getElementById(id),style=getComputedStyle(el),
        surface=getComputedStyle(el.closest(".resultbox")??document.body);
      const adjacent=[surface.backgroundColor,...(surface.backgroundImage.match(/rgba?\([^)]+\)/g)??[])]
        .map(rgb).filter(c=>(c[3]??1)===1);
      const fill=rgb(style.backgroundColor),edge=rgb(style.borderTopColor);
      const backgrounds=fill[3]===0?adjacent:[...adjacent,fill];
      return {id,ratio:Math.min(...backgrounds.map(c=>contrast(edge,c))),
        visible:el.getClientRects().length>0,style:style.borderTopStyle,
        width:parseFloat(style.borderTopWidth),palette:style.forcedColorAdjust,
        scheme:document.documentElement.dataset.theme,forced:matchMedia("(forced-colors: active)").matches};
    });
  },ids);
  for(const sample of samples){
    assert.ok(sample.visible&&sample.style==="solid"&&sample.width>=1,
      context+" existing visible control border: "+sample.id);
    assert.equal(sample.palette,"auto",context+" preserve the native forced-color palette");
    assert.ok(Number.isFinite(sample.ratio),context+" measured boundary: "+sample.id);
    controlBoundaryObservations.push({...sample,context});
  }
}
// Inline footer links need a visible non-color cue even without hover/focus.
const footerLinkObservations=[];
async function observeFooterLinks(page,sourceLabel,context){
  const links=await page.locator(".foot a").evaluateAll(elements=>elements.map(el=>{
    const style=getComputedStyle(el);
    const rgb=value=>value.match(/[\d.]+/g).map(Number);
    const luminance=v=>v.slice(0,3).map(c=>{
      c/=255;return c<=.04045?c/12.92:((c+.055)/1.055)**2.4;
    }).reduce((sum,c,i)=>sum+c*[.2126,.7152,.0722][i],0);
    const contrast=(a,b)=>{
      const A=luminance(a),B=luminance(b);
      return (Math.max(A,B)+.05)/(Math.min(A,B)+.05);
    };
    const surface=getComputedStyle(document.body);
    const adjacent=[surface.backgroundColor,...(surface.backgroundImage.match(/rgba?\([^)]+\)/g)??[])]
      .map(rgb).filter(c=>(c[3]??1)===1);
    const rectangles=[...el.getClientRects()];
    return {name:el.textContent,href:el.getAttribute("href"),target:el.target,rel:el.rel,
      underline:style.textDecorationLine.split(" ").includes("underline"),
      palette:style.forcedColorAdjust,style:style.textDecorationStyle,
      offset:parseFloat(style.textUnderlineOffset),ratio:Math.min(...adjacent.map(c=>contrast(rgb(style.color),c))),
      visible:rectangles.length>0&&rectangles.every(r=>r.width>0&&r.height>0),
      print:matchMedia("print").matches,forced:matchMedia("(forced-colors: active)").matches};
  }));
  assert.deepEqual(links.map(({name,href,target,rel})=>[name,href,target,rel]),[
    ["Khayom1","https://github.com/Khayom1","_blank","noopener"],
    [sourceLabel,"https://github.com/Khayom1/NetScope","_blank","noopener"]
  ],context+" existing destinations and names are unchanged");
  for(const link of links){
    assert.ok(link.visible,context+" footer link remains visible");
    assert.ok(link.underline&&link.style==="solid"&&link.offset>0,
      context+" resting link is recognizable without color, hover or focus");
    assert.equal(link.palette,"auto",context+" retain the user's system palette");
    assert.ok(Number.isFinite(link.ratio)&&link.ratio>=4.5,context+" readable link foreground");
    assert.equal(await page.getByRole("link",{name:link.name,exact:true}).count(),1);
    footerLinkObservations.push({...link,context});
  }
}
const browser = await chromium.launch({
  headless: true,
  executablePath: process.env.NETSCOPE_CHROMIUM,
  args: ["--disable-background-networking", "--host-resolver-rules=MAP * ~NOTFOUND"],
});
const errors = [], unexpected = [];
let cases = 0, pingCases = 0, languageCases = 0, badgeCases = 0, pendingLanguageCases = 0, completedLanguageCases = 0, findingLanguageCases = 0, emptyHostCases = 0;
let pendingFocusCases = 0, targetCases = 0, serviceErrorCases = 0, resultPlacementCases = 0, addressLabelCases = 0, compositionCases = 0;
try {
  const mobile = await browser.newContext({
    serviceWorkers:"block", isMobile:true, hasTouch:true,
    viewport:{width:360,height:800}, deviceScaleFactor:2,
  });
  const mobileRequests = [];
  await mobile.route("**/*", async route => {
    const request = route.request();
    if (request.url() === fixtureOrigin + "/" && request.method() === "GET") {
      await route.fulfill({contentType:"text/html; charset=utf-8",body:html});
    } else if (request.url() === fixtureOrigin + "/api/run" && request.method() === "POST") {
      const submitted = request.postDataJSON();
      mobileRequests.push(submitted);
      await route.fulfill({json:{ok:true,result:{host:submitted.host,status:"healthy",checks:{},findings:[]}}});
    } else {
      unexpected.push(request.url());
      await route.abort();
    }
  });
  const mobilePage = await mobile.newPage();
  const mobileDownloads = [];
  mobilePage.on("download",file=>mobileDownloads.push(file.suggestedFilename()));
  mobilePage.on("pageerror", error => errors.push(error.message));
  await mobilePage.goto(fixtureOrigin + "/");
  assert.equal(await mobilePage.title(), pageTitles.tg, "first visit uses the Tajik title");
  assert.equal(await mobilePage.locator("#language option").count(),15,"fifteen named interface languages");
  const mobileTheme = mobilePage.locator("#theme");
  const expectTheme = async (page, preference, appearance) => {
    await page.waitForFunction(value => document.documentElement.dataset.theme === value, appearance);
    assert.equal(await page.locator("#theme").inputValue(), preference);
    assert.equal(await page.evaluate(() => getComputedStyle(document.documentElement).colorScheme), appearance);
    assert.equal(await page.locator('meta[name="theme-color"]').getAttribute("content"),
      appearance === "light" ? "#f7fbfe" : "#09111f");
  };
  assert.equal(await mobileTheme.count(), 1, "appearance is a native user control");
  await expectTheme(mobilePage,"dark","dark");
  const mobileHost = mobilePage.locator("#target");
  assert.equal(await mobileHost.inputValue(),"","first-time users must choose an address themselves");
  assert.match(await mobileHost.getAttribute("placeholder"),/example\.com/,"example remains only a hint");
  assert.equal(mobileRequests.length,0,"first visit does not diagnose");
  assert.equal(await mobilePage.locator("#statusOnly").count(),1,"status-only sharing has a separate local control");
  assert.equal(await mobilePage.locator("#statusOnlyFormat").count(),1,"status-only sharing has an explicit format choice");
  assert.equal(await mobilePage.locator("#selectReportText").count(),1,"full JSON manual-copy path has a keyboard selection control");
  assert.equal(await mobilePage.locator("#statusOnly").isHidden(),true,"no export before a completed report");
  const firstContrast=await placeholderContrast(mobilePage);
  assert.ok(firstContrast>=4.5,`first-visit default-dark placeholder contrast ${firstContrast.toFixed(3)}:1 is below 4.5:1`);
  for(const activation of ["tap","Enter"]){
    if(activation==="tap")await mobilePage.locator("#diagnose").tap();
    else await mobileHost.press(activation);
    assert.equal(mobileRequests.length,0,"blank first-use activation never makes a request");
    assert.equal(await mobileHost.evaluate(el=>el===document.activeElement),true);
    assert.equal(await mobileHost.getAttribute("aria-invalid"),"true");
    assert.equal(await mobileHost.evaluate(el=>{
      const css=getComputedStyle(el),reference=document.createElement("span");
      reference.style.color="var(--red)";el.parentNode.append(reference);
      const expected=getComputedStyle(reference).color;reference.remove();
      return css.borderTopColor===expected;
    }),true,"invalid address preserves the distinct error border");
    assert.equal(await mobilePage.locator("#targetError").textContent(),emptyHostWords.tg);
    assert.equal(await mobilePage.locator("#result").isHidden(),true);
  }
  assert.deepEqual(await mobileHost.evaluate(field => ({
    type:field.type, inputMode:field.inputMode, enterKeyHint:field.enterKeyHint,
    autoCapitalize:field.autocapitalize, spellcheck:field.spellcheck,
    autocorrect:field.getAttribute("autocorrect"),
  })), {
    type:"text", inputMode:"url", enterKeyHint:"go",
    autoCapitalize:"none", spellcheck:false, autocorrect:"off",
  }, "hint an address keyboard without requiring a URL scheme or rewriting the user’s text");
  const mobileCases = [
    {lang:"tg",host:"camera.example.invalid"},
    {lang:"ru",host:"192.0.2.41"},
    {lang:"en",host:"2001:db8::41"},
  ];
  for (const [i,{lang,host}] of mobileCases.entries()) {
    await mobilePage.locator("#language").selectOption(lang);
    const [name,...options] = appearanceWords[lang];
    assert.equal(await mobilePage.getByRole("combobox",{name,exact:true}).count(), 1);
    assert.deepEqual(await mobileTheme.locator("option").allTextContents(), options);
    assert.equal(await mobilePage.evaluate(() => document.documentElement.scrollWidth),360);
    await mobileHost.tap();
    await mobileHost.fill(" " + host + " ");
    assert.equal(mobileRequests.length, i, "editing an address never submits");
    if (i === 0) await mobilePage.locator("#diagnose").tap();
    else await mobileHost.press("Enter");
    await mobilePage.getByRole("heading", {name:uiWords[lang].healthy,exact:true}).waitFor();
    assert.deepEqual(mobileRequests.at(-1), {action:"diagnose",host,lang});
    assert.equal(await mobilePage.locator("#resultTargetHost").textContent(), host);
    const details = mobilePage.locator("#details");
    const summary = details.locator("summary");
    const bounds = await summary.boundingBox();
    assert.ok(bounds && bounds.height >= 44, `technical details touch target is ${bounds?.height}px in ${lang}`);
    assert.equal(await details.evaluate(el => el.open), false);
    await summary.tap({position:{x:20,y:39}});
    assert.equal(await details.evaluate(el => el.open), true, "tap in lower part opens native details");
    assert.equal(await mobilePage.locator("#raw").isVisible(), true);
    const [downloadName,downloadNote] = downloadWords[lang];
    const saveButton = mobilePage.getByRole("button",{name:downloadName,exact:true});
    assert.equal(await saveButton.isVisible(), true, "a finished report can be saved");
    assert.equal(await saveButton.getAttribute("aria-describedby"), "downloadNote");
    assert.equal(await mobilePage.locator("#downloadNote").textContent(), downloadNote);
    const feedback=mobilePage.locator("#downloadStatus");
    assert.equal(await feedback.count(),1,"a local live region explains the result of a download action");
    assert.equal(await feedback.textContent(),"","a new report has no old download feedback");
    assert.equal(await feedback.getAttribute("role"),"status");
    const raw = await mobilePage.locator("#raw").textContent();
    const file = mobilePage.waitForEvent("download", {timeout:3000});
    if(i === 0) await saveButton.tap();
    else await saveButton.press("Enter");
    const saved = await file;
    assert.equal(saved.suggestedFilename(), "netscope-report.json", "do not include the address in the filename");
    assert.equal(await saved.failure(), null);
    assert.equal(await fs.readFile(await saved.path(),"utf8"),raw, "the file preserves the displayed JSON");
    assert.equal(JSON.parse(raw).host, host);
    assert.equal(await mobilePage.locator("#raw").textContent(),raw, "saving does not change the current report");
    assert.equal(await feedback.textContent(),downloadFeedbackWords[lang][0],"announce the request, not an unconfirmed save");
    await mobilePage.locator("#language").selectOption(switchTo[lang]);
    assert.equal(await feedback.textContent(),downloadFeedbackWords[switchTo[lang]][0]);
    await mobilePage.locator("#language").selectOption(lang);
    if(i===0){
      await mobilePage.evaluate(()=>{
        window.fixtureOriginalCreate=URL.createObjectURL;
        URL.createObjectURL=()=>{throw new Error("fixture unavailable")};
      });
      try{
        await saveButton.press("Enter");
        assert.equal(await feedback.textContent(),downloadFeedbackWords[lang][1],
          "when local download fails, give a readable fallback");
        assert.equal(await mobilePage.locator("#raw").textContent(),raw,"a failed save preserves the report");
      }finally{
        await mobilePage.evaluate(()=>{URL.createObjectURL=window.fixtureOriginalCreate;delete window.fixtureOriginalCreate});
      }
    }
    await summary.press("Enter");
    assert.equal(await details.evaluate(el => el.open), false, "Enter closes native details");
    assert.equal(await mobilePage.locator("#raw").isVisible(), false);
    assert.equal(await saveButton.isHidden(), true, "the download action stays inside technical details");
    assert.equal(mobileRequests.length, i + 1, "opening technical details never resubmits");
  }
  assert.equal(mobileRequests.length, mobileCases.length, "no extra mobile requests");
  const previousRaw = await mobilePage.locator("#raw").textContent();
  await mobileTheme.selectOption("light");
  await expectTheme(mobilePage,"light","light");
  assert.equal(await mobilePage.locator("#raw").textContent(), previousRaw, "a theme change leaves results intact");
  const contrast = await mobilePage.evaluate(() => {
    const luminance = css => {
      const [r,g,b] = css.match(/\d+/g).slice(0,3).map(Number).map(value => {
        const v = value/255;
        return v <= 0.04045 ? v/12.92 : ((v+0.055)/1.055)**2.4;
      });
      return 0.2126*r + 0.7152*g + 0.0722*b;
    };
    return ["#target","#theme","#resultTag",".notice"].map(selector => {
      const style = getComputedStyle(document.querySelector(selector));
      const fg = luminance(style.color), bg = luminance(style.backgroundColor);
      return [selector,(Math.max(fg,bg)+0.05)/(Math.min(fg,bg)+0.05)];
    });
  });
  for (const [selector,ratio] of contrast) assert.ok(ratio >= 4.5, `light-mode text contrast ${selector}: ${ratio}`);
  const mobileClear=mobilePage.getByRole("button",{name:clearWords.en[0],exact:true});
  assert.equal(await mobileClear.isVisible(),true,"the completed mobile result has a clear action");
  await mobileClear.tap();
  assert.equal(await mobilePage.locator("#result").isHidden(), true, "touch can clear the report");
  assert.equal(await mobilePage.locator("#raw").textContent(), "");
  assert.equal(await mobilePage.locator("#downloadReport").isHidden(),true,"a cleared report is not available to download");
  assert.equal(await mobilePage.locator("#downloadStatus").textContent(),"","clearing also clears download feedback");
  await mobilePage.reload();
  await expectTheme(mobilePage,"light","light");
  await mobilePage.emulateMedia({colorScheme:"dark"});
  await mobileTheme.selectOption("system");
  await expectTheme(mobilePage,"system","dark");
  await mobilePage.emulateMedia({colorScheme:"light"});
  await expectTheme(mobilePage,"system","light");
  await mobilePage.reload();
  await expectTheme(mobilePage,"system","light");
  await mobileTheme.selectOption("dark");
  await expectTheme(mobilePage,"dark","dark");
  assert.equal(mobileRequests.length,mobileCases.length,"appearance settings do not request data");
  assert.deepEqual(mobileDownloads,Array(mobileCases.length).fill("netscope-report.json"),
    "only user-activated exports create files");
  await mobile.close();

  const context = await browser.newContext({serviceWorkers: "block"});
  const requests = [];
  // Playwright's request event may precede the route callback. Wait until the
  // intercepted fixture route is recorded so a test never fulfills a stale
  // route from the previous fixture.
  const recordedFixtureRoutes = new EventEmitter();
  const waitForFixtureRequest = async testPage => {
    const previous = requests.length;
    const [request] = await once(recordedFixtureRoutes, "recorded", {
      signal: AbortSignal.timeout(30000),
    });
    assert.equal(request.frame().page(), testPage, "fixture request belongs to the active test page");
    assert.equal(requests.length, previous + 1, "one new fixture route was recorded");
    return request;
  };
  const routeFixture = async route => {
    const request = route.request();
    if (request.url() === fixtureOrigin + "/" && request.method() === "GET") {
      await route.fulfill({contentType: "text/html; charset=utf-8", body: html});
    } else if (request.url() === fixtureOrigin + "/api/run" && request.method() === "POST") {
      requests.push({route, body: request.postDataJSON()});
      recordedFixtureRoutes.emit("recorded",request);
    } else {
      unexpected.push(request.url());
      await route.abort();
    }
  };
  await context.route("**/*",routeFixture);
  const page = await context.newPage();
  const cdp = await context.newCDPSession(page);
  await cdp.send("Accessibility.enable");
  let documentTitleCases = 0;
  const expectDocumentTitle = async (lang) => {
    assert.equal(await page.title(), pageTitles[lang], "localized browser tab title");
    const {node} = await cdp.send("Accessibility.getRootAXNode");
    assert.equal(node.role.value, "RootWebArea");
    assert.equal(node.name.value, pageTitles[lang], "localized accessible document name");
    documentTitleCases++;
  };
  page.on("pageerror", error => errors.push(error.message));
  for (const width of [320, 360, 1280]) {
    await page.setViewportSize({width, height: 800});
    await page.goto(fixtureOrigin + "/");
    const get = id => page.locator("#" + id);
    assert.equal(await get("resultTarget").isVisible(), false, "no target caption before submission");
    assert.equal(await get("resultDraft").isHidden(),true,"no draft notice without a submitted address");
    assert.equal(await get("clearResult").count(), 1, "the completed report can be cleared");
    assert.equal(await get("clearResult").isHidden(), true, "no clear action before the first result");
    const exerciseClear = async (locale,otherLocale) => {
      const before = requests.length;
      const draft = "unsent-draft.example.invalid";
      await get("target").fill(draft);
      const clear = page.getByRole("button",{name:clearWords[locale][0],exact:true});
      assert.equal(await clear.isVisible(), true);
      await clear.press("Enter");
      assert.equal(await get("result").isHidden(), true);
      assert.equal(await get("clearResult").isHidden(), true);
      assert.equal(await get("resultTargetHost").textContent(), "");
      assert.equal(await get("resultDraft").isHidden(),true);
      assert.equal(await get("result").getAttribute("aria-describedby"),"resultTarget");
      assert.equal(await get("resultTitle").textContent(), "");
      assert.equal(await get("resultTag").textContent(), "");
      assert.equal(await get("checks").textContent(), "");
      assert.equal(await get("findings").textContent(), "");
      assert.equal(await get("raw").textContent(), "");
      assert.equal(await get("details").isHidden(), true);
      assert.equal(await get("diagnose").evaluate(el => document.activeElement === el), true);
      assert.equal(await get("diagnosisStatus").textContent(), clearWords[locale][1]);
      assert.equal(await get("target").inputValue(), draft, "clear does not erase an unsent address");
      await get("language").selectOption(otherLocale);
      assert.equal(await get("result").isHidden(), true, "changing language cannot restore a cleared report");
      assert.equal(await get("diagnosisStatus").textContent(), clearWords[otherLocale][1]);
      await get("language").selectOption(locale);
      assert.equal(requests.length,before,"clearing and changing language make no requests");
    };
    const expectBusy = async (value, guidance = "") => {
      await page.waitForFunction((busy) => document.querySelector("#result")
        .getAttribute("aria-busy") === busy, value, {timeout: 3000});
      const title = await get("resultTitle").textContent();
      assert.equal(await get("diagnosisStatus").textContent(),
        guidance ? title + ". " + guidance : title, "announce current status and actionable guidance");
    };
    const expectPendingLanguage = async (lang) => {
      await expectBusy("true");
      const t = uiWords[lang];
      assert.equal(await get("resultTitle").textContent(), t.checking, "pending heading follows language");
      assert.equal(await get("diagnosisStatus").textContent(), t.checking, "live status follows language");
      assert.equal(await get("resultTag").textContent(), t.running, "pending badge follows language");
      assert.equal(await get("diagnose").textContent(), t.checking, "disabled button still says checking");
      assert.equal(await page.getByRole("button",{name:t.checking,exact:true}).count(),1);
      assert.equal(await get("diagnose").isDisabled(), true);
      assert.equal(await get("clearResult").isHidden(), true, "there is no clear action while pending");
      assert.equal(await get("resultTag").getAttribute("class"), "tag");
    };
    for (const lang of ["tg", "ru", "en"]) {
      await get("language").selectOption(lang);
      await expectDocumentTitle(lang);
      const firstAX=await cdp.send("DOM.getDocument");
      const {nodeId:actionID}=await cdp.send("DOM.querySelector",{nodeId:firstAX.root.nodeId,selector:"#diagnose"});
      const actionAX=await cdp.send("Accessibility.getPartialAXTree",{nodeId:actionID,fetchRelatives:false});
      assert.equal(actionAX.nodes[0].name?.value,actionName(lang),"Diagnose's spoken name omits the decorative arrow");
      assert.equal(await get("diagnose").textContent(),uiWords[lang].button,"visual action label and arrow are unchanged");
      for(const [i,name] of cardNames[lang].entries()){
        const heading=page.locator(".card h2").nth(i);
        assert.equal(await page.locator(".card").nth(i).getByRole("heading",{name,exact:true}).count(),1);
        assert.equal(await heading.textContent(),cardGlyphs[i]+" "+name,"keep the visible heading glyph");
      }
      assert.equal(await page.locator(".logo").getAttribute("aria-hidden"),"true");
      assert.equal(await get("privacyPill").locator('[aria-hidden="true"]').textContent(),"● ");
      const languageName = languageNames[lang];
      assert.equal(await get("languageLabel").textContent(), languageName);
      const namedLanguage = page.getByRole("combobox", {name: languageName, exact: true});
      assert.equal(await namedLanguage.count(), 1, `localized combobox name: ${lang} @ ${width}px`);
      assert.equal(await namedLanguage.inputValue(), lang);
      languageCases += 1;
      const fieldLabel = page.locator('label[for="target"]');
      const address = page.getByRole("textbox", {name: addressLabels[lang], exact:true});
      const beforeLabel = requests.length;
      await address.fill("label.example.invalid");
      assert.equal(await fieldLabel.isVisible(), true, "address label remains visible with a filled field");
      assert.equal(await fieldLabel.textContent(), addressLabels[lang]);
      assert.equal(await address.evaluate(el => el.labels?.length), 1, "native label association");
      await page.locator("#diagnose").focus();
      await fieldLabel.click();
      assert.equal(await address.evaluate(el => document.activeElement === el), true, "clicking the label focuses the field");
      assert.equal(await address.inputValue(), "label.example.invalid", "label does not change the address");
      assert.equal(requests.length, beforeLabel, "label never submits a diagnosis");
      addressLabelCases += 1;
      const header = await page.evaluate(() => {
        const top = document.querySelector(".top");
        const controls = [".brand", "#languageLabel", "#language", "#themeLabel", "#theme", "#privacyPill"];
        const bounds = element => {
          const {left, right, top, bottom} = element.getBoundingClientRect();
          return {left, right, top, bottom};
        };
        return {top: bounds(top), controls: controls.map(s => bounds(top.querySelector(s))),
          documentWidth: document.documentElement.scrollWidth};
      });
      const contextLabel = `${lang} @ ${width}px`;
      assert.equal(header.documentWidth, width, `horizontal page overflow: ${contextLabel}`);
      for (const control of header.controls) {
        assert.ok(control.left >= header.top.left && control.right <= header.top.right,
          `header control outside content bounds: ${contextLabel} ${JSON.stringify(control)}`);
      }
      const [brand, languageLabel] = header.controls;
      if (width === 320) assert.ok(brand.bottom <= languageLabel.top,
        `brand and controls should stack at 320px: ${contextLabel}`);
      if (width === 1280) assert.ok(brand.top < languageLabel.bottom &&
        languageLabel.top < brand.bottom, `desktop header should stay on one row: ${contextLabel}`);
      const nextLanguage = switchTo[lang];
      const expectTarget = async (host, uiLanguage, phase) => {
        const caption = get("resultTarget");
        assert.equal(await caption.isVisible(), true, "visible diagnosis target: " + phase + " " + contextLabel);
        assert.equal(await caption.locator("span").textContent(), targetLabelWords[uiLanguage]);
        assert.equal(await caption.locator("bdi").textContent(), host);
        assert.equal(await caption.locator("bdi").getAttribute("dir"), "auto");
        const differs=(await get("target").inputValue()).trim()!==host;
        const draft=get("resultDraft");
        assert.equal(await draft.isVisible(),differs,"show the draft warning only when the addresses differ");
        if(differs)assert.equal(await draft.textContent(),draftNoticeWords[uiLanguage]);
        assert.equal(await get("result").getAttribute("aria-describedby"),
          differs?"resultTarget resultDraft":"resultTarget");
        const {root} = await cdp.send("DOM.getDocument");
        const {nodeId} = await cdp.send("DOM.querySelector", {nodeId:root.nodeId,selector:"#result"});
        const {nodes} = await cdp.send("Accessibility.getPartialAXTree", {nodeId,fetchRelatives:false});
        assert.equal(nodes[0].description?.value,
          targetLabelWords[uiLanguage] + " " + host + (differs?" "+draftNoticeWords[uiLanguage]:""));
        const fits = await caption.evaluate(el => el.scrollWidth <= el.clientWidth);
        assert.equal(fits, true, "long target fits within result caption");
        targetCases += 1;
      };
      const expectResultPlacement = async (phase) => {
        const placement = await page.evaluate(() => {
          const button = document.querySelector("#diagnose").getBoundingClientRect();
          const result = document.querySelector("#result").getBoundingClientRect();
          const title = document.querySelector("#resultTitle").getBoundingClientRect();
          const cards = document.querySelector(".grid").getBoundingClientRect();
          return {buttonBottom:button.bottom, resultTop:result.top, resultBottom:result.bottom,
            titleTop:title.top, titleBottom:title.bottom, cardsTop:cards.top, viewport:window.innerHeight};
        });
        const label = `${phase}, ${contextLabel}: ${JSON.stringify(placement)}`;
        assert.ok(placement.buttonBottom <= placement.resultTop &&
          placement.resultTop - placement.buttonBottom < 80, "diagnosis stays near its button: " + label);
        assert.ok(placement.resultBottom <= placement.cardsTop, "diagnosis appears before feature cards: " + label);
        assert.ok(placement.titleTop >= 0 && placement.titleBottom <= placement.viewport,
          "diagnosis heading is visible without scrolling: " + label);
        resultPlacementCases += 1;
      };
      const firstCount = requests.length;
      const first = waitForFixtureRequest(page);
      await get("target").fill("first.example.invalid");
      if (width === 360) {
        await get("diagnose").focus();
        await page.keyboard.press("Enter");
      } else {
        await get("diagnose").click();
      }
      await first;
      await expectPendingLanguage(lang);
      await expectResultPlacement("pending");
      const button = get("diagnose");
      assert.equal(await button.evaluate(el => el === document.activeElement), true,
        `diagnose retains focus while pending: ${contextLabel}`);
      const {root: focusRoot} = await cdp.send("DOM.getDocument");
      const {nodeId: buttonId} = await cdp.send("DOM.querySelector",
        {nodeId:focusRoot.nodeId, selector:"#diagnose"});
      const {nodes: focusNodes} = await cdp.send("Accessibility.getPartialAXTree",
        {nodeId:buttonId, fetchRelatives:false});
      assert.equal(focusNodes[0].properties.find(p => p.name === "disabled")?.value.value, true);
      assert.equal(focusNodes[0].properties.find(p => p.name === "focused")?.value.value, true);
      await page.keyboard.press("Enter");
      await page.keyboard.press("Space");
      await button.evaluate(el => el.click());
      assert.equal(requests.length, firstCount + 1, "activation of the unavailable button does not submit");
      await page.keyboard.press("Shift+Tab");
      assert.equal(await get("target").evaluate(el => el === document.activeElement), true);
      await page.keyboard.press("Tab");
      assert.equal(await button.evaluate(el => el === document.activeElement), true, "button remains in tab order");
      pendingFocusCases += 1;
      const success = requests.at(-1);
      assert.deepEqual(success.body, {action:"diagnose",host:"first.example.invalid",lang});
      await get("target").fill("draft.example.invalid");
      await get("language").selectOption(nextLanguage);
      await expectPendingLanguage(nextLanguage);
      await expectDocumentTitle(nextLanguage);
      await expectTarget("first.example.invalid", nextLanguage, "pending after editing input");
      await get("target").fill("  first.example.invalid  ");
      await expectTarget("first.example.invalid",nextLanguage,"reverted to submitted address");
      await get("target").fill("draft.example.invalid");
      await expectTarget("first.example.invalid",nextLanguage,"edited again");
      assert.equal(requests.length, firstCount + 1, "editing or changing language does not submit during success");
      // A local diagnostic can quote an unbroken hostname or OS token.
      const sourceFinding = {...localizedFinding[lang], why:localizedFinding[lang].why + " " + longTarget};
      const resultFixture = {
        host:"first.example.invalid", status:"healthy",
        checks:{dns:{ok:true}, ping:{ok:false, statistics:{packet_loss_percent:33.3}}},
        findings:[sourceFinding],
      };
      await success.route.fulfill({json: {ok:true,result:resultFixture}});
      await expectBusy("false");
      await expectResultPlacement("completed");
      assert.equal(await get("checks").locator(".check").count(), 4);
      const tiles = get("checks").locator(".check");
      assert.equal(await get("checks").evaluate(el => el.tagName), "DL", "native description list");
      const expectedChecks = ["DNS","TCP 443","HTTPS","PING"];
      const expectedStates = [pingWords[nextLanguage].passed,
        uiWords[nextLanguage].failed, uiWords[nextLanguage].failed, partialPing(nextLanguage,33.3)];
      for (let i=0;i<expectedChecks.length;i++) {
        const tile = tiles.nth(i);
        assert.deepEqual(await tile.getByRole("term").allTextContents(), [expectedChecks[i]]);
        assert.deepEqual(await tile.getByRole("definition").allTextContents(), [expectedStates[i]],
          "each accessible check definition contains only that check’s current result");
      }
      const finding = get("findings").locator(".finding");
      assert.equal(await finding.count(), 1);
      const findingText = finding.locator("p").first();
      assert.equal(await findingText.textContent(), sourceFinding.why, "keep the long finding intact");
      const layout = await findingText.evaluate(el => ({
        client:el.clientWidth, scroll:el.scrollWidth,
        viewport:document.documentElement.clientWidth, page:document.documentElement.scrollWidth,
      }));
      assert.equal(layout.page, layout.viewport, `long finding must not widen the page: ${contextLabel}`);
      assert.equal(layout.scroll, layout.client, "the complete finding wraps inside its own paragraph");
      const expectFindingLanguages = async (uiLanguage) => {
        assert.equal(await page.locator("html").getAttribute("lang"), uiLanguage);
        assert.equal(await finding.locator(`h3:lang(${lang})`).textContent({timeout: 1000}), localizedFinding[lang].title);
        assert.equal(await finding.locator(`p:lang(${lang})`).first().textContent({timeout: 1000}), sourceFinding.why);
        assert.equal(await finding.locator(`p:last-child span:lang(${lang})`).textContent({timeout: 1000}), localizedFinding[lang].action);
        assert.equal(await finding.locator(`p:last-child b:lang(${uiLanguage})`).textContent({timeout: 1000}), uiWords[uiLanguage].tryLabel);
        findingLanguageCases += 1;
      };
      await expectFindingLanguages(nextLanguage);
      assert.equal(await get("details").isVisible(), true);
      await get("details").locator("summary").click();
      assert.match(await get("raw").innerText(), /first\.example\.invalid/);
      assert.equal(await get("resultTitle").textContent(), uiWords[nextLanguage].healthy);
      await expectTarget("first.example.invalid", nextLanguage, "completed success after editing input");
      assert.equal(await get("diagnose").textContent(), uiWords[nextLanguage].button);
      assert.equal(await page.getByRole("button",{name:actionName(nextLanguage),exact:true}).count(),1);
      pendingLanguageCases += 1;
      const originalFinding = await get("findings").locator(".finding").elementHandle();
      assert.ok(originalFinding);
      const originalRaw = await get("raw").textContent();
      await get("language").selectOption(lang);
      await expectBusy("false");
      assert.equal(await get("resultTitle").textContent(), uiWords[lang].healthy, "completed heading follows language");
      assert.equal(await get("resultTag").textContent(), badgeWords[lang].healthy);
      assert.equal(await get("resultTag").getAttribute("class"), "tag healthy");
      assert.deepEqual(await get("checks").getByRole("definition").allTextContents(),
        [pingWords[lang].passed, uiWords[lang].failed, uiWords[lang].failed, partialPing(lang,33.3)]);
      assert.equal(await get("findings").locator("h3").textContent(), resultFixture.findings[0].title);
      assert.equal(await get("findings").locator("p").first().textContent(), resultFixture.findings[0].why);
      assert.equal(await get("findings").locator("p").last().textContent(),
        uiWords[lang].tryLabel + resultFixture.findings[0].action);
      await expectFindingLanguages(lang);
      assert.equal(await originalFinding.evaluate(el => el.isConnected), true, "preserve server prose nodes");
      await originalFinding.dispose();
      assert.deepEqual(JSON.parse(originalRaw), resultFixture);
      assert.equal(await get("raw").textContent(), originalRaw, "changing language leaves raw JSON unchanged");
      assert.equal(await get("details").evaluate(el => el.open), true, "changing language keeps open details open");
      assert.equal(requests.length, firstCount + 1, "changing language does not resubmit a completed result");
      completedLanguageCases += 1;

      const before = requests.length;
      // Accepting an IME candidate is editing, not a diagnosis request.
      await get("target").fill("editing.example.invalid");
      for (const init of [{isComposing:true, keyCode:13}, {isComposing:false, keyCode:229}]) {
        const unchanged = await get("target").evaluate((field, init) => {
          const event = new KeyboardEvent("keydown", {key:"Enter", bubbles:true, cancelable:true, ...init});
          const notCancelled = field.dispatchEvent(event);
          return notCancelled && document.querySelector("#result").getAttribute("aria-busy") === "false"
            && document.querySelector("#details").open;
        }, init);
        assert.ok(unchanged, "accepting an input-method candidate must not start a diagnosis");
        assert.equal(requests.length, before, "no request while composing the address");
        compositionCases++;
      }
      const second = waitForFixtureRequest(page);
      await get("target").fill("  " + longTarget + "  ");
      await get("target").press("Enter");
      await second;
      assert.equal(await get("resultDraft").isHidden(),true,"a new explicit submission is no longer a draft");
      await get("language").selectOption(nextLanguage);
      await expectPendingLanguage(nextLanguage);
      await get("target").fill("another-draft.example.invalid");
      await get("target").press("Enter");
      await expectTarget(longTarget, nextLanguage, "pending longer target");
      assert.equal(await get("checks").locator(".check").count(), 0, "old check tiles cleared");
      assert.equal(await get("findings").locator(".finding").count(), 0, "old findings cleared");
      assert.equal(await get("raw").textContent(), "", "old JSON cleared");
      assert.equal(await get("details").isHidden(), true, "no details while waiting");
      assert.equal(await get("resultTag").getAttribute("class"), "tag", "no stale color");
      assert.equal(requests.length, before + 1, "no duplicate submit while waiting");

      const failure = requests.at(-1);
      assert.deepEqual(failure.body, {action:"diagnose",host:longTarget,lang});
      await failure.route.fulfill({status:400,json:{ok:false,error:"Fixture error"}});
      await expectBusy("false");
      assert.equal(await get("diagnose").isEnabled(), true);
      assert.equal(await get("findings").innerText(), "Fixture error");
      assert.equal(await get("checks").locator(".check").count(), 0);
      assert.equal(await get("details").isHidden(), true);
      assert.equal(await get("diagnosisStatus").getAttribute("role"), "status");
      assert.equal(await get("result").getAttribute("aria-live"), null);
      assert.equal(await get("resultTitle").textContent(), uiWords[nextLanguage].error);
      assert.equal(await get("diagnose").textContent(), uiWords[nextLanguage].button);
      assert.equal(await page.getByRole("button",{name:actionName(nextLanguage),exact:true}).count(),1);
      pendingLanguageCases += 1;
      await get("language").selectOption(lang);
      await expectBusy("false");
      assert.equal(await get("resultTitle").textContent(), uiWords[lang].error, "completed error heading follows language");
      await expectTarget(longTarget, lang, "completed error and locale switch");
      assert.equal(await get("resultTag").textContent(), uiWords[lang].failed);
      assert.equal(await get("resultTag").getAttribute("class"), "tag problem");
      assert.equal(await get("findings").innerText(), "Fixture error", "preserve the server error unchanged");
      assert.equal(await get("raw").textContent(), "");
      assert.equal(await get("details").isHidden(), true);
      assert.equal(requests.length, before + 1, "changing language does not retry a failed request");
      completedLanguageCases += 1;

      const preservedTitle = await get("resultTitle").textContent();
      for (const [value, trigger] of [["", "click"], ["   ", "Enter"]]) {
        await get("target").fill(value);
        if (trigger === "click") await get("diagnose").click();
        else await get("target").press(trigger);
        assert.equal(await get("target").evaluate(el => el === document.activeElement), true);
        assert.equal(await get("target").getAttribute("aria-invalid"), "true",
          "empty host is marked invalid (" + trigger + ", " + contextLabel + ")");
        assert.equal(await get("target").getAttribute("aria-describedby"), "targetError");
        const message = get("targetError");
        assert.equal(await message.isVisible(), true);
        assert.equal(await message.getAttribute("role"), "alert");
        assert.equal(await message.textContent(), emptyHostWords[lang]);
        const {root} = await cdp.send("DOM.getDocument");
        const {nodeId} = await cdp.send("DOM.querySelector", {nodeId:root.nodeId,selector:"#target"});
        const {nodes} = await cdp.send("Accessibility.getPartialAXTree", {nodeId,fetchRelatives:false});
        assert.equal(nodes[0].description?.value, emptyHostWords[lang]);
        assert.equal(await get("resultTitle").textContent(), preservedTitle, "keep previous result visible");
        assert.equal(requests.length, before + 1, "empty host never submits");
        assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
        await get("language").selectOption(nextLanguage);
        assert.equal(await message.textContent(), emptyHostWords[nextLanguage], "open error follows interface language");
        assert.equal(requests.length, before + 1, "switching language does not submit");
        await get("language").selectOption(lang);
        await get("target").fill("  still-correcting.example.invalid  ");
        assert.equal(await message.isVisible(), false, "correction clears the error");
        assert.equal(await get("target").getAttribute("aria-invalid"), null);
        assert.equal(await get("target").getAttribute("aria-describedby"), null);
        assert.equal(requests.length, before + 1, "typing a correction does not submit");
        emptyHostCases += 1;
      }
      for (const [errorKey, completeRequest] of [
        ["localUnavailable", route => route.abort("failed")],
        ["invalidReply", route => route.fulfill({status:502, contentType:"text/html", body:"<h1>Bad gateway</h1>"})],
        ["invalidReply", route => route.fulfill({status:500, json:{ok:false}})],
        ["invalidReply", route => route.fulfill({json:{ok:true,result:{status:"healthy"}}})],
        ["rateLimited", route => route.fulfill({status:429,json:{ok:false,error:"Too many requests. Wait one minute."}})],
      ]) {
        const beforeService = requests.length;
        const next = waitForFixtureRequest(page);
        await get("diagnose").click();
        await next;
        await expectBusy("true");
        await completeRequest(requests.at(-1).route);
        await expectBusy("false", serviceErrors[lang][errorKey]);
        assert.equal(await page.getByRole("status").count(), 1, "one status announcement region");
        assert.equal(await get("diagnose").isEnabled(), true);
        assert.equal(await get("findings").innerText(), serviceErrors[lang][errorKey],
          `localized service failure: ${errorKey}, ${contextLabel}`);
        assert.equal(await get("checks").locator(".check").count(), 0);
        assert.equal(await get("details").isHidden(), true);
        assert.equal(await get("raw").textContent(), "");
        await get("language").selectOption(nextLanguage);
        await expectBusy("false", serviceErrors[nextLanguage][errorKey]);
        assert.equal(await get("findings").innerText(), serviceErrors[nextLanguage][errorKey],
          "a previously displayed service failure follows the current interface language");
        assert.equal(requests.length, beforeService + 1, "no implicit retry after a service failure");
        assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
        await get("language").selectOption(lang);
        if(errorKey === "rateLimited") await exerciseClear(lang,nextLanguage);
        serviceErrorCases += 1;
      }
      cases += 1;
      for (const [key, ping] of pingFixtures) {
        const beforePing = requests.length;
        const next = waitForFixtureRequest(page);
        await get("diagnose").click();
        await next;
        await expectBusy("true");
        assert.equal(requests.length, beforePing + 1);
        await requests.at(-1).route.fulfill({json: {ok:true,result:{
          host:"second.example.invalid", status:"healthy", checks:{ping}, findings:[],
        }}});
        await expectBusy("false");
        const pingTile = get("checks").locator(".check").filter({
          has: page.getByText("PING", {exact:true}),
        });
        const expectedPing = key === "partialLoss" ? partialPing(lang,ping.statistics.packet_loss_percent)
          : pingWords[lang][key];
        assert.equal(await pingTile.getByRole("definition").textContent(), expectedPing,
          `ping state for ${contextLabel}, fixture ${JSON.stringify(ping)}`);
        assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
        assert.deepEqual(JSON.parse(await get("raw").textContent()).checks.ping, ping,
          "technical details preserve the source ping result");
        pingCases += 1;
      }
      for (const sourceStatus of badgeCasesByStatus) {
        const next = waitForFixtureRequest(page);
        await get("diagnose").click();
        await next;
        await expectBusy("true");
        const fixtureResult = {
          host:"second.example.invalid",
          ...(sourceStatus === undefined ? {} : {status:sourceStatus}),
          checks:{}, findings:sourceStatus === undefined ? [localizedFinding[lang]] : [],
        };
        await requests.at(-1).route.fulfill({json: {ok:true, result:fixtureResult}});
        await expectBusy("false");
        const status = sourceStatus ?? "limited";
        assert.equal(await get("resultTag").textContent(),
          badgeWords[lang][status] ?? "FIXTURE-STATUS", `badge text for ${contextLabel}: ${status}`);
        assert.equal(await get("resultTag").getAttribute("class"), "tag " + status,
          "keep the canonical status class");
        assert.deepEqual(JSON.parse(await get("raw").textContent()), fixtureResult,
          "technical details preserve the canonical result");
        assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
        badgeCases += 1;
      }
      await exerciseClear(lang,nextLanguage);
    }
  }
  let forcedColorCases = 0;
  for (const colorScheme of ["light", "dark"]) {
    await page.emulateMedia({forcedColors:"active", colorScheme});
    await page.goto(fixtureOrigin + "/");
    await page.locator("#target").fill("focus-colors.example.invalid");
    await page.locator(".brand").click();
    const button = page.locator("#diagnose");
    const getAppearance = () => button.evaluate(el => {
      const css = getComputedStyle(el);
      return {
        forced:matchMedia("(forced-colors: active)").matches,
        border:parseFloat(css.borderTopWidth), borderColor:css.borderTopColor,
        background:css.backgroundColor, opacity:css.opacity,
        focus:el.matches(":focus-visible"), outline:parseFloat(css.outlineWidth),
        outlineStyle:css.outlineStyle, offset:parseFloat(css.outlineOffset),
      };
    });
    const idle = await getAppearance();
    assert.equal(idle.forced, true);
    assert.ok(idle.border >= 1 && idle.borderColor !== idle.background,
      `the main action should have a visible control boundary in forced-colors ${colorScheme}`);
    for (let i=0;i<4;i++) await page.keyboard.press("Tab");
    const focused = await getAppearance();
    assert.equal(focused.focus, true, "Tab follows the existing focus order");
    assert.ok(focused.outline >= 2 && focused.offset >= 2 && focused.outlineStyle === "solid",
      "the focused action has a distinct outline separated from its border");
    const before = requests.length;
    const next = waitForFixtureRequest(page);
    await page.keyboard.press("Enter");
    await next;
    await page.waitForFunction(() => document.querySelector("#result").getAttribute("aria-busy") === "true");
    const pending = await getAppearance();
    assert.equal(await button.isDisabled(), true);
    assert.ok(pending.focus && pending.outline >= 2, "keyboard focus is visible while waiting");
    assert.equal(pending.opacity, "1", "pending control does not fade the system focus outline");
    assert.equal(requests.length, before + 1);
    await requests.at(-1).route.fulfill({json:{ok:true,result:{status:"healthy",checks:{},findings:[]}}});
    await page.waitForFunction(() => document.querySelector("#result").getAttribute("aria-busy") === "false");
    assert.equal(await button.isEnabled(), true);
    forcedColorCases++;
  }
  await page.emulateMedia({forcedColors:null, colorScheme:null});
  let printCases = 0;
  for (const scheme of ["dark","light"]) {
    await page.emulateMedia({media:"screen"});
    await page.setViewportSize({width:800,height:900});
    await page.goto(fixtureOrigin + "/");
    await page.locator("#language").selectOption("en");
    await page.locator("#theme").selectOption(scheme);
    await page.locator("#target").fill("print.example.invalid");
    const before = requests.length;
    const next = waitForFixtureRequest(page);
    await page.locator("#diagnose").click();
    await next;
    const report = {host:"print.example.invalid",status:scheme === "dark" ? "healthy" : "limited",
      checks:{},findings:[{title:"Printable finding",why:"Keep the report readable.",action:"This is a fixture."}]};
    await requests.at(-1).route.fulfill({json:{ok:true,result:report}});
    await page.waitForFunction(() => document.querySelector("#result").getAttribute("aria-busy") === "false");
    if(scheme==="light"){
      await page.locator("#details summary").click();
      await page.locator("#statusOnly summary").click();
      assert.equal(await page.locator("#statusOnly").evaluate(el=>el.open),true);
      await page.locator("#statusOnlyFormat").selectOption("text");
    }
    const raw=await page.locator("#raw").textContent();
    await page.locator("#target").fill("unsubmitted-print-draft.example.invalid");
    assert.equal(await page.locator("#resultDraft").isVisible(),true);
    await page.emulateMedia({media:"print"});
    const palette=await page.evaluate(() => ({
      text:getComputedStyle(document.querySelector("#resultTitle")).color,
      resultBackground:getComputedStyle(document.querySelector(".resultbox")).backgroundColor,
      colorScheme:getComputedStyle(document.documentElement).colorScheme,
    }));
    assert.deepEqual(palette,{text:"rgb(22, 22, 22)",resultBackground:"rgb(255, 255, 255)",colorScheme:"light"},
      "a report prints with dark text on white even when screen appearance is dark");
    for(const selector of ["#theme","#target","#diagnose","#downloadReport","#selectReportText","#rawSelectionNote","#clearResult","#resultDraft","#statusOnly",".grid"])
      assert.equal(await page.locator(selector).isHidden(),true, "print omits unnecessary control " + selector);
    assert.equal(await page.locator("#resultTargetHost").innerText(),report.host);
    assert.equal(await page.getByText("Printable finding",{exact:true}).isVisible(),true);
    assert.equal(await page.locator("#resultTag").isVisible(),true);
    assert.equal(await page.locator("#raw").isVisible(),scheme==="light", "respect open or closed technical details");
    const pdf=await page.pdf({format:"A4",printBackground:false});
    assert.equal(pdf.subarray(0,4).toString(),"%PDF","Chromium produces a printable document");
    assert.ok(pdf.length>1000);
    await page.emulateMedia({media:"screen"});
    await expectTheme(page,scheme,scheme);
    assert.equal(await page.locator("#diagnose").isVisible(),true);
    assert.equal(await page.locator("#statusOnly").evaluate(el=>el.open),scheme==="light",
      "printing does not open or close the separate status-only disclosure");
    assert.equal(await page.locator("#statusOnlyFormat").inputValue(),scheme==="light"?"text":"json",
      "printing preserves the selected status-only presentation");
    assert.equal(await page.locator("#resultDraft").isVisible(),true);
    assert.equal(await page.locator("#raw").textContent(),raw,"print does not change the report");
    assert.equal(requests.length,before+1,"printing never re-diagnoses");
    printCases++;
  }
  let largeTextCases = 0;
  for (const lang of ["tg","ru","en"]) {
    await page.setViewportSize({width:320,height:900});
    await page.goto(fixtureOrigin + "/");
    await cdp.send("Page.setFontSizes",{fontSizes:{standard:32,fixed:32}});
    await page.locator("#language").selectOption(lang);
    const sizes=await page.evaluate(() => Object.fromEntries(
      ["html","body","#target","#targetLabel","#resultTitle",".primary",".top-tools select"].map(selector=>
        [selector,parseFloat(getComputedStyle(document.querySelector(selector)).fontSize)])));
    assert.equal(sizes.html,32,"actual browser default font setting doubled");
    assert.equal(sizes.body,30,"body follows the browser’s 200% text preference");
    assert.equal(sizes["#target"],30,"address field text doubles");
    assert.equal(sizes["#targetLabel"],28,"visible address label doubles");
    assert.equal(sizes["#resultTitle"],40,"report title doubles");
    assert.ok(sizes[".primary"]>=26 && sizes[".top-tools select"]>=26,"action and selection controls scale");
    const assertReflow = async () => {
      const dimensions=await page.evaluate(()=>({page:document.documentElement.scrollWidth,
        viewport:document.documentElement.clientWidth,
        rootFont:getComputedStyle(document.documentElement).fontSize,
        clipped:[...document.querySelectorAll(".hero h1,.host-label,.primary,.statusline h2,.tag,.check dd,#raw,.clear-result,.download-report")]
          .filter(el=>el.getClientRects().length && el.scrollWidth>el.clientWidth)
          .map(el=>el.textContent)}));
      assert.equal(dimensions.rootFont,"32px","the large-text preference stays active during each reflow check");
      assert.equal(dimensions.page,dimensions.viewport,"large text must not create horizontal page scrolling");
      assert.deepEqual(dimensions.clipped,[],"large text wraps within the readable report and controls");
    };
    await assertReflow();
    const before=requests.length;
    const next=waitForFixtureRequest(page);
    await page.locator("#target").fill("text-size.example.invalid");
    await page.locator("#diagnose").click();
    await next;
    await requests.at(-1).route.fulfill({json:{ok:true,result:{
      host:"text-size.example.invalid",status:"limited",
      checks:{ping:{ok:true,statistics:{packet_loss_percent:33.3}}},
      findings:[localizedFinding[lang]],
    }}});
    await page.waitForFunction(()=>document.querySelector("#result").getAttribute("aria-busy")==="false");
    await assertReflow();
    await page.locator("#details summary").click();
    await assertReflow();
    assert.equal(await page.getByRole("button",{name:downloadWords[lang][0],exact:true}).isVisible(),true);
    assert.equal(await page.getByRole("button",{name:clearWords[lang][0],exact:true}).isVisible(),true);
    assert.equal(requests.length,before+1);
    largeTextCases++;
  }
  await cdp.send("Page.setFontSizes",{fontSizes:{standard:16,fixed:13}});
  let visibleFocusCases = 0;
  for(const scheme of ["dark","light"]){
    await page.emulateMedia({media:"screen",forcedColors:"none"});
    await page.setViewportSize({width:360,height:800});
    await page.goto(fixtureOrigin + "/");
    await page.locator("#theme").selectOption(scheme);
    await page.reload();
    await page.locator("#target").fill("keyboard-focus.example.invalid");
    await page.locator(".brand").click();
    const verifyFocus=async selector=>{
      const state=await page.locator(selector).evaluate(el=>{
        const css=getComputedStyle(el),rgb=value=>value.match(/[\d.]+/g).map(Number);
        let backdrop;
        for(let parent=el.parentElement;parent;parent=parent.parentElement){
          const channels=rgb(getComputedStyle(parent).backgroundColor);
          if(channels.length===3||channels[3]===1){backdrop=channels.slice(0,3);break}
        }
        const ring=rgb(css.outlineColor).slice(0,3),opacity=Number(css.opacity);
        const visible=ring.map((channel,i)=>channel*opacity+backdrop[i]*(1-opacity));
        const luminance=channels=>{
          const [r,g,b]=channels.map(channel=>{
            const v=channel/255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4;
          });
          return .2126*r+.7152*g+.0722*b;
        };
        const a=luminance(visible),b=luminance(backdrop);
        return {focus:document.activeElement===el&&el.matches(":focus-visible"),width:parseFloat(css.outlineWidth),
          offset:parseFloat(css.outlineOffset),style:css.outlineStyle,contrast:(Math.max(a,b)+.05)/(Math.min(a,b)+.05)};
      });
      assert.equal(state.focus,true,"keyboard focus order: "+selector);
      assert.ok(state.width>=3&&state.offset>=2&&state.style==="solid"&&state.contrast>=3,
        `visible focus for ${scheme} ${selector}: ${JSON.stringify(state)}`);
      visibleFocusCases++;
    };
    for(const selector of ["#language","#theme","#target","#diagnose"]){
      await page.keyboard.press("Tab");
      await verifyFocus(selector);
    }
    const before=requests.length;
    const next=waitForFixtureRequest(page);
    await page.keyboard.press("Enter");
    await next;
    await page.waitForFunction(()=>document.querySelector("#result").getAttribute("aria-busy")==="true");
    await verifyFocus("#diagnose");
    await requests.at(-1).route.fulfill({json:{ok:true,result:{status:"healthy",checks:{},findings:[]}}});
    await page.waitForFunction(()=>document.querySelector("#result").getAttribute("aria-busy")==="false");
    await page.keyboard.press("Tab");
    await verifyFocus("#statusOnly summary");
    await page.keyboard.press("Tab");
    await verifyFocus("#details summary");
    await page.keyboard.press("Enter");
    for(const selector of ["#downloadReport","#selectReportText","#raw","#clearResult",".foot a:first-of-type",".foot a:last-of-type"]){
      await page.keyboard.press("Tab");
      await verifyFocus(selector);
    }
    assert.equal(requests.length,before+1,"focus traversal does not issue requests");
  }
  // Additional UI locales must be complete without assuming new server-language support.
  const extras={
    "uz-Latn":{name:"O‘zbekcha",language:"Til",theme:"Ko‘rinish",action:"Ulanishni tekshirish",
      checking:"Tekshirilmoqda…",healthy:"Xavfsiz ulanish mavjud",clear:"Natijani tozalash",download:"JSON faylini yuklab olish",
      explanation:"Izohlar tili:",rate:"So‘rovlar juda ko‘p. Bir daqiqa kuting."},
    tr:{name:"Türkçe",language:"Dil",theme:"Görünüm",action:"Bağlantıyı kontrol et",
      checking:"Kontrol ediliyor…",healthy:"Güvenli bağlantınız erişilebilir",clear:"Sonucu temizle",download:"JSON indir",
      explanation:"Açıklama dili:",rate:"Çok fazla istek var. Bir dakika bekleyin."},
    es:{name:"Español",language:"Idioma",theme:"Apariencia",action:"Comprobar conexión",
      checking:"Comprobando…",healthy:"Tu conexión segura es accesible",clear:"Borrar resultado",download:"Descargar JSON",
      explanation:"Idioma de las explicaciones:",rate:"Demasiadas solicitudes. Espera un minuto."},
    fr:{name:"Français",language:"Langue",theme:"Apparence",action:"Vérifier la connexion",
      checking:"Vérification…",healthy:"Votre connexion sécurisée est accessible",clear:"Effacer le résultat",download:"Télécharger le JSON",
      explanation:"Langue des explications :",rate:"Trop de requêtes. Attendez une minute."},
    de:{name:"Deutsch",language:"Sprache",theme:"Darstellung",action:"Verbindung prüfen",
      checking:"Prüfung läuft…",healthy:"Ihre sichere Verbindung ist erreichbar",clear:"Ergebnis löschen",download:"JSON herunterladen",
      explanation:"Sprache der Erklärungen:",rate:"Zu viele Anfragen. Warten Sie eine Minute."},
    pt:{name:"Português",language:"Idioma",theme:"Aparência",action:"Verificar conexão",
      checking:"Verificando…",healthy:"Sua conexão segura está acessível",clear:"Limpar resultado",download:"Baixar JSON",
      explanation:"Idioma das explicações:",rate:"Muitas solicitações. Aguarde um minuto."},
    "it":{"name":"Italiano","language":"Lingua","theme":"Aspetto","action":"Verifica la connessione","checking":"Verifica in corso…","healthy":"La connessione sicura è accessibile","clear":"Cancella risultato","download":"Scarica JSON","explanation":"Lingua delle spiegazioni:","rate":"Troppe richieste. Attendi un minuto.","fallback":"L’interfaccia è in italiano. Le spiegazioni delle nuove verifiche sono ancora generate in inglese. I rapporti precedenti mantengono la propria lingua.","localUnavailable":"Impossibile contattare il servizio locale NetScope. Verifica che NetScope sia in esecuzione e riprova.","invalidReply":"Impossibile leggere la risposta del servizio locale NetScope. Ricarica la pagina e riprova."},
    "id":{"name":"Bahasa Indonesia","language":"Bahasa","theme":"Tampilan","action":"Periksa koneksi","checking":"Memeriksa…","healthy":"Koneksi aman dapat diakses","clear":"Hapus hasil","download":"Unduh JSON","explanation":"Bahasa penjelasan:","rate":"Terlalu banyak permintaan. Tunggu satu menit.","fallback":"Antarmuka menggunakan bahasa Indonesia. Penjelasan untuk pemeriksaan baru masih diberikan dalam bahasa Inggris. Laporan sebelumnya mempertahankan bahasanya.","localUnavailable":"Tidak dapat menghubungi layanan NetScope lokal. Pastikan NetScope sedang berjalan lalu coba lagi.","invalidReply":"Respons layanan NetScope lokal tidak dapat dibaca. Muat ulang halaman lalu coba lagi."},
    "az":{"name":"Azərbaycanca","language":"Dil","theme":"Görünüş","action":"Bağlantını yoxla","checking":"Yoxlanılır…","healthy":"Təhlükəsiz bağlantı əlçatandır","clear":"Nəticəni təmizlə","download":"JSON-u endir","explanation":"İzahların dili:","rate":"Həddindən çox sorğu var. Bir dəqiqə gözləyin.","fallback":"İnterfeys Azərbaycan dilindədir. Yeni yoxlamaların izahları hələ ingilis dilində verilir. Əvvəlki hesabatlar öz dilini saxlayır.","localUnavailable":"Yerli NetScope xidmətinə qoşulmaq mümkün olmadı. NetScope-un işlədiyini yoxlayın və yenidən cəhd edin.","invalidReply":"Yerli NetScope xidmətinin cavabı oxunmadı. Səhifəni yenidən yükləyin və cəhd edin."},
    "zh":{"name":"简体中文","language":"语言","theme":"外观","action":"诊断连接","checking":"正在检查…","healthy":"你的安全连接可访问","clear":"清除结果","download":"下载 JSON","explanation":"说明语言：","rate":"请求过多。请等待一分钟。","fallback":"界面使用简体中文。新的诊断说明目前仍以英文生成。先前的报告保留原语言。","localUnavailable":"无法连接到本地 NetScope 服务。请确认 NetScope 正在运行，然后重试。","invalidReply":"无法读取本地 NetScope 服务的响应。请重新加载页面后重试。"},
    "hi":{"name":"हिन्दी","language":"भाषा","theme":"दिखावट","action":"कनेक्शन जाँचें","checking":"जाँच हो रही है…","healthy":"आपका सुरक्षित कनेक्शन उपलब्ध है","clear":"नतीजा हटाएँ","download":"JSON डाउनलोड करें","explanation":"स्पष्टीकरण की भाषा:","rate":"बहुत ज़्यादा अनुरोध। एक मिनट इंतज़ार करें।","fallback":"इंटरफ़ेस हिंदी में है। नई जाँचों के स्पष्टीकरण अभी अंग्रेज़ी में तैयार होते हैं। पिछली रिपोर्टें अपनी भाषा बनाए रखती हैं।","localUnavailable":"स्थानीय NetScope सेवा से जुड़ नहीं सके। जाँचें कि NetScope चल रहा है, फिर दोबारा कोशिश करें।","invalidReply":"स्थानीय NetScope सेवा का जवाब पढ़ा नहीं जा सका। पेज फिर से लोड करके दोबारा कोशिश करें।"},
    "ja":{"name":"日本語","language":"言語","theme":"外観","action":"接続を診断","checking":"チェック中…","healthy":"安全な接続はアクセス可能です","clear":"結果を消去","download":"JSON をダウンロード","explanation":"説明の言語：","rate":"リクエストが多すぎます。1 分お待ちください。","fallback":"画面は日本語です。新しい診断の説明は現在も英語で生成されます。以前のレポートは元の言語のままです。","localUnavailable":"ローカルの NetScope サービスに接続できませんでした。NetScope が実行中か確認して再試行してください。","invalidReply":"ローカルの NetScope サービスの応答を読み取れませんでした。ページを再読み込みして再試行してください。"},
  };
  let expandedLocaleCases=0;
  await page.setViewportSize({width:320,height:900});
  await page.goto(fixtureOrigin + "/");
  const packs=await page.evaluate(()=>words);
  const shape=value=>{
    if(typeof value==="string")return value.trim()?"text":"EMPTY";
    if(Array.isArray(value))return value.map(shape);
    return Object.fromEntries(Object.keys(value).sort().map(key=>[key,shape(value[key])]));
  };
  const localeCodes=["tg","ru","en",...Object.keys(extras)];
  const localeTag=locale=>locale==="zh"?"zh-Hans":locale;
  assert.deepEqual(Object.keys(packs).sort(),[...localeCodes].sort(),"all fifteen UI packs exist");
  for(const lang of localeCodes)assert.deepEqual(shape(packs[lang]),shape(packs.en),"complete UI messages: "+lang);
  assert.deepEqual(await page.locator("#language option").evaluateAll(options=>
    options.map(option=>[option.value,option.lang])),localeCodes.map(lang=>[lang,localeTag(lang)]),
    "native language choices have appropriate language metadata");
  for(const [locale,expected] of Object.entries(extras)){
    await page.goto(fixtureOrigin + "/");
    const before=requests.length;
    const pack=packs[locale],get=id=>page.locator("#"+id);
    const fits=async()=>assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),320,
      "new locale stays readable at 320 CSS pixels: "+locale);
    await get("language").selectOption(locale);
    assert.equal(await page.locator("html").getAttribute("lang"),localeTag(locale));
    assert.equal(await page.title(),pack.pageTitle);
    assert.equal(await get("language").locator("option:checked").textContent(),expected.name);
    assert.equal(await page.getByRole("combobox",{name:expected.language,exact:true}).count(),1);
    assert.equal(await page.getByRole("combobox",{name:expected.theme,exact:true}).count(),1);
    assert.equal(await page.getByRole("button",{name:expected.action,exact:true}).count(),1);
    assert.equal(await get("targetLabel").textContent(),pack.hostLabel);
    assert.equal(await get("languageFallback").isVisible(),true,"new prose fallback is disclosed before request");
    assert.equal(await get("languageFallback").textContent(),pack.languageFallback);
    if(expected.fallback)assert.equal(await get("languageFallback").textContent(),expected.fallback,
      "explicit localized English diagnostic fallback");
    assert.equal(await get("target").inputValue(),"");
    assert.equal(requests.length,before,"language selection sends no request");
    await get("diagnose").click();
    assert.equal(await get("targetError").textContent(),pack.emptyHost);
    assert.equal(requests.length,before);
    await fits();
    await get("target").fill("localized.example.invalid");
    const next=waitForFixtureRequest(page);
    await get("target").press("Enter");
    await next;
    assert.equal(await get("diagnoseLabel").textContent(),expected.checking);
    assert.deepEqual(requests.at(-1).body,{action:"diagnose",host:"localized.example.invalid",lang:"en"},
      "only the existing English diagnostic service locale is requested");
    assert.equal(await get("reportLanguageNote").isVisible(),true);
    assert.equal(await get("reportLanguageLabel").textContent(),expected.explanation);
    assert.equal(await get("reportLanguageName").textContent(),"English");
    assert.equal(await get("reportLanguageName").getAttribute("lang"),"en");
    await get("language").selectOption("en");
    assert.equal(await get("reportLanguageNote").isHidden(),true);
    await get("language").selectOption(locale);
    assert.equal(await get("reportLanguageNote").isVisible(),true);
    assert.equal(requests.length,before+1,"changing languages while pending does not restart a request");
    const report={host:"localized.example.invalid",status:"healthy",checks:{},
      findings:[{title:"English fixture",why:"Mock data only.",action:"Shown without translation."}]};
    await requests.at(-1).route.fulfill({json:{ok:true,result:report}});
    await page.waitForFunction(()=>document.querySelector("#result").getAttribute("aria-busy")==="false");
    assert.equal(await get("resultTitle").textContent(),expected.healthy);
    assert.equal(await page.locator(".finding h3").getAttribute("lang"),"en","original prose language is marked");
    assert.equal(await page.locator(".finding h3").textContent(),report.findings[0].title);
    const raw=await get("raw").textContent();
    assert.deepEqual(JSON.parse(raw),report,"raw data and server prose are not translated or replaced");
    await get("details").locator("summary").click();
    assert.equal(await page.getByRole("button",{name:expected.download,exact:true}).isVisible(),true);
    assert.equal(await page.getByRole("button",{name:expected.clear,exact:true}).isVisible(),true);
    await fits();
    await get("language").selectOption("ru");
    assert.equal(await get("reportLanguageName").textContent(),"English");
    assert.equal(await get("reportLanguageNote").isVisible(),true);
    assert.equal(await get("languageFallback").isHidden(),true,"Russian needs no fallback for future requests");
    await get("language").selectOption(locale);
    assert.equal(await get("raw").textContent(),raw);
    assert.equal(requests.length,before+1);
    const failed=waitForFixtureRequest(page);
    await get("diagnose").click();
    await failed;
    assert.equal(requests.at(-1).body.lang,"en");
    await requests.at(-1).route.fulfill({status:429,json:{ok:false,error:"Too many requests. Wait one minute."}});
    await page.waitForFunction(()=>document.querySelector("#result").getAttribute("aria-busy")==="false");
    assert.equal(await get("findings").textContent(),expected.rate);
    assert.equal(await get("diagnosisStatus").textContent(),pack.errorTitle+". "+expected.rate);
    assert.equal(await get("target").inputValue(),"localized.example.invalid");
    assert.equal(await get("reportLanguageNote").isHidden(),true,"a local failure has no successful diagnostic prose");
    if(expected.localUnavailable){
      for(const [reason,message] of [["localUnavailable",expected.localUnavailable],["invalidReply",expected.invalidReply]]){
        const failure=waitForFixtureRequest(page);
        await get("diagnose").click();await failure;
        assert.equal(requests.at(-1).body.lang,"en");
        if(reason==="localUnavailable")await requests.at(-1).route.abort("failed");
        else await requests.at(-1).route.fulfill({status:200,contentType:"text/plain",body:"synthetic unreadable reply"});
        await page.waitForFunction(()=>document.querySelector("#result").getAttribute("aria-busy")==="false");
        assert.equal(await get("findings").textContent(),message);
        assert.equal(await get("diagnosisStatus").textContent(),pack.errorTitle+". "+message);
        assert.equal(await get("reportLanguageNote").isHidden(),true);
        assert.equal(await get("statusOnly").isHidden(),true,"no status sharing of a failed request");
        assert.equal(await get("target").inputValue(),"localized.example.invalid");
        await fits();
      }
    }
    await fits();
    await page.getByRole("button",{name:expected.clear,exact:true}).press("Enter");
    assert.equal(await get("diagnosisStatus").textContent(),pack.resultCleared);
    assert.equal(await get("result").isHidden(),true);
    await page.reload();
    assert.equal(await page.locator("html").getAttribute("lang"),localeTag(locale),"local preference persists");
    assert.equal(await get("languageFallback").isVisible(),true);
    assert.equal(requests.length,before+(expected.localUnavailable?4:2),"only explicit user activations send requests");
    expandedLocaleCases++;
  }
  // Preferences remain readable and touch-friendly at narrow widths and actual 200% browser text.
  let preferenceCases=0, preferenceForcedCases=0;
  let footerLinkFocusCases=0;
  const lowestContrast={dark:Infinity,light:Infinity};
  let shortestSelector=Infinity;
  const beforePreferences=requests.length;
  await page.goto(fixtureOrigin + "/");
  for(const fontSize of [16,32]){
    await cdp.send("Page.setFontSizes",{fontSizes:{standard:fontSize,fixed:fontSize}});
    for(const width of [320,390]){
      await page.setViewportSize({width,height:800});
      for(const scheme of ["dark","light"]){
        await page.locator("#theme").selectOption(scheme);
        for(const forced of [false,true]){
          await page.emulateMedia({media:"screen",forcedColors:forced?"active":"none",colorScheme:scheme});
          for(const locale of localeCodes){
            const contextLabel=`${locale} ${scheme} ${width}px ${fontSize}px${forced?" forced colors":""}`;
            await page.locator("#language").selectOption(locale);
            const state=await page.evaluate(()=>{
              const header=document.querySelector(".top").getBoundingClientRect();
              const selectors=["#language","#theme"].map(id=>{
                const el=document.querySelector(id),bounds=el.getBoundingClientRect(),
                  css=getComputedStyle(el);
                const canvas=document.createElement("canvas");
                const ctx=canvas.getContext("2d");
                ctx.font=css.fontSize+" "+css.fontFamily;
                const textWidth=ctx.measureText(el.selectedOptions[0].textContent).width;
                // A native arrow needs space beyond the selected option's text and padding.
                return {id,height:bounds.height,left:bounds.left,right:bounds.right,
                  optionFits:el.clientWidth-textWidth>=parseFloat(css.paddingInlineStart)+
                    parseFloat(css.paddingInlineEnd)+12};
              });
              const clipped=[...document.querySelectorAll(".top-choice label,.pill,.hero h1,.host-label,.primary")]
                .filter(el=>el.getClientRects().length&&el.scrollWidth>el.clientWidth).map(el=>el.textContent);
              return {font:parseFloat(getComputedStyle(document.documentElement).fontSize),
                width:document.documentElement.scrollWidth,viewport:document.documentElement.clientWidth,
                selectors,headerLeft:header.left,headerRight:header.right,clipped,
                forced:matchMedia("(forced-colors: active)").matches};
            });
            assert.equal(state.font,fontSize,contextLabel+" actual default font preference");
            assert.equal(state.forced,forced,contextLabel+" system palette setting");
            assert.equal(state.width,state.viewport,contextLabel+" horizontal overflow");
            assert.deepEqual(state.clipped,[],contextLabel+" clipped visible text");
            for(const control of state.selectors){
              assert.ok(control.left>=state.headerLeft&&control.right<=state.headerRight,
                contextLabel+" selector outside header: "+JSON.stringify(control));
              assert.ok(control.height>=44,contextLabel+" selector target height: "+JSON.stringify(control));
              assert.ok(control.optionFits,contextLabel+" selected option should fit: "+JSON.stringify(control));
              shortestSelector=Math.min(shortestSelector,control.height);
            }
            if(!forced){
              const ratio=await placeholderContrast(page);
              lowestContrast[scheme]=Math.min(lowestContrast[scheme],ratio);
              assert.ok(ratio>=4.5,contextLabel+" placeholder contrast "+ratio.toFixed(3)+":1");
              preferenceCases++;
            }else{
              const appearance=await page.locator("#target").evaluate(el=>{
                const css=getComputedStyle(el,"::placeholder");
                return {adjust:css.forcedColorAdjust,color:css.color,background:getComputedStyle(el).backgroundColor};
              });
              assert.equal(appearance.adjust,"auto","keep the system forced color palette");
              assert.notEqual(appearance.color,appearance.background,"system placeholder remains distinguishable");
              preferenceForcedCases++;
            }
            await observeControlBoundaries(page,["language","theme","target"],contextLabel);
            await observeFooterLinks(page,packs[locale].openSource,contextLabel);
            // Real Tab traversal in every locale/layout, not a programmatic focus assertion alone.
            await page.locator("#theme").focus();
            await page.keyboard.press("Shift+Tab");
            for(const [i,selector] of ["#language","#theme","#target","#diagnose"].entries()){
              if(i)await page.keyboard.press("Tab");
              const focus=await page.locator(selector).evaluate(el=>{
                const css=getComputedStyle(el);
                return el===document.activeElement&&el.matches(":focus-visible")&&
                  parseFloat(css.outlineWidth)>=(matchMedia("(forced-colors: active)").matches?2:3)&&
                  parseFloat(css.outlineOffset)>=2&&css.outlineStyle==="solid";
              });
              assert.ok(focus,contextLabel+" keyboard focus: "+selector);
            }
            // Navigate to each existing link but never activate an external destination.
            for(const selector of [".foot a:first-of-type",".foot a:last-of-type"]){
              await page.keyboard.press("Tab");
              const focus=await page.locator(selector).evaluate(el=>{
                const css=getComputedStyle(el);
                return el===document.activeElement&&el.matches(":focus-visible")&&
                  css.textDecorationLine.includes("underline")&&
                  parseFloat(css.outlineWidth)>=(matchMedia("(forced-colors: active)").matches?2:3)&&
                  parseFloat(css.outlineOffset)>=2&&css.outlineStyle==="solid";
              });
              assert.ok(focus,contextLabel+" footer link retains native keyboard focus: "+selector);
              footerLinkFocusCases++;
            }
          }
        }
      }
    }
  }
  await page.emulateMedia({media:"screen",forcedColors:null,colorScheme:null});
  await cdp.send("Page.setFontSizes",{fontSizes:{standard:16,fixed:13}});
  assert.equal(requests.length,beforePreferences,"changing language, theme, text size and focus does not diagnose");
  assert.equal(preferenceCases,120);
  assert.equal(preferenceForcedCases,120);
  assert.equal(footerLinkFocusCases,480);
  // Measure the same persistent cue in print for both saved themes and all
  // translations. Choose the locale in screen mode (print hides those controls).
  for(const scheme of ["dark","light"]){
    await page.emulateMedia({media:"screen",forcedColors:"none",colorScheme:scheme});
    await page.locator("#theme").selectOption(scheme);
    for(const locale of localeCodes){
      await page.emulateMedia({media:"screen"});
      await page.locator("#language").selectOption(locale);
      await page.emulateMedia({media:"print"});
      await observeFooterLinks(page,packs[locale].openSource,locale+" "+scheme+" print");
    }
  }
  await page.emulateMedia({media:"screen",forcedColors:null,colorScheme:null});
  assert.equal(requests.length,beforePreferences,"footer visibility, focus and print never open an external link or diagnose");
  assert.equal(footerLinkObservations.filter(item=>!item.print&&!item.forced).length,240);
  assert.equal(footerLinkObservations.filter(item=>!item.print&&item.forced).length,240);
  assert.equal(footerLinkObservations.filter(item=>item.print).length,60);
  console.log(`Footer link accessibility: 240 screen + 240 simulated forced-color + 60 print observations, 480 native keyboard focus checks, persistent non-color cue in all 15 languages; minimum text contrast ${Math.min(...footerLinkObservations.map(item=>item.ratio)).toFixed(3)}:1. Existing targets only, no external activations.`);
  console.log(`Preference accessibility: ${preferenceCases} normal + ${preferenceForcedCases} forced-color layouts; minimum placeholder contrast dark ${lowestContrast.dark.toFixed(3)}:1, light ${lowestContrast.light.toFixed(3)}:1; shortest selector ${shortestSelector}px; zero diagnoses.`);
  // The four existing result tiles must adapt to actual browser text preferences:
  // ordinary localized words should not split just because the grid is fixed at two columns.
  const beforeCheckLayouts=requests.length;
  let checkLayouts=0,checkKeyboardObservations=0;
  const splitCheckLayouts=[],wrongCheckColumns=[];
  let smallestLargeMobileCell=Infinity;
  for(const [fixtureName,pingState] of [
    ["unavailable",{ok:false,statistics:{}}],
    ["partial",{ok:true,statistics:{packet_loss_percent:33.3}}],
  ]){
    await page.goto(fixtureOrigin + "/");
    await page.locator("#target").fill("layout-fixture.invalid");
    const report={host:"layout-fixture.invalid",status:"limited",checks:{
      dns:{ok:true},tcp_443:{open:true},https:{ok:false},ping:pingState
    },findings:[]};
    const next=waitForFixtureRequest(page);
    await page.locator("#diagnose").click();
    await next;
    await requests.at(-1).route.fulfill({json:{ok:true,result:report}});
    await page.waitForFunction(()=>document.querySelector("#result").getAttribute("aria-busy")==="false");
    const raw=await page.locator("#raw").textContent();
    assert.deepEqual(JSON.parse(raw),report);
    for(const fontSize of [16,32]){
      await cdp.send("Page.setFontSizes",{fontSizes:{standard:fontSize,fixed:fontSize}});
      for(const width of [320,390,1280]){
        await page.setViewportSize({width,height:900});
        const scheme=width===320?"dark":width===390?"light":fixtureName==="unavailable"?"dark":"light";
        await page.locator("#theme").selectOption(scheme);
        for(const forced of [false,true]){
          await page.emulateMedia({media:"screen",forcedColors:forced?"active":"none",colorScheme:scheme});
          for(const locale of localeCodes){
            await page.locator("#language").selectOption(locale);
            const contextLabel=[fixtureName,locale,width,fontSize,forced?"forced":"normal"].join("/");
            const layout=await page.evaluate(()=>{
              const grid=document.querySelector(".checks"),dds=[...grid.querySelectorAll(".check dd")],broken=[];
              for(const dd of dds){
                const node=dd.firstChild;
                // Inspect actual line boxes, not only page overflow (overflow-wrap can hide mid-word breaks).
                const tag=document.documentElement.lang,cjk=/^(zh|ja)(-|$)/.test(tag);
                // CJK may wrap naturally between grapheme clusters. Keep the
                // original lexical-word check for other languages, including Hindi.
                const tokens=cjk
                  ? [...new Intl.Segmenter(tag,{granularity:"grapheme"}).segment(node.textContent)]
                    .filter(item=>/[\p{L}\p{M}\p{N}]/u.test(item.segment)).map(item=>({text:item.segment,index:item.index}))
                  : [...node.textContent.matchAll(/[\p{L}\p{M}\p{N}]+/gu)]
                    .filter(word=>word[0].length>=2).map(word=>({text:word[0],index:word.index}));
                for(const token of tokens){
                  const range=document.createRange();
                  range.setStart(node,token.index);range.setEnd(node,token.index+token.text.length);
                  const lines=new Set([...range.getClientRects()].filter(rect=>rect.width>.5)
                    .map(rect=>Math.round(rect.top*10)));
                  if(lines.size>1)broken.push(token.text);
                }
              }
              return {
                width:document.documentElement.scrollWidth,
                font:parseFloat(getComputedStyle(document.documentElement).fontSize),
                columns:getComputedStyle(grid).gridTemplateColumns.split(" ").filter(x=>parseFloat(x)>0).length,
                cellWidth:Math.min(...dds.map(el=>el.clientWidth)),
                broken,values:dds.map(dd=>dd.textContent),
                labels:[...grid.querySelectorAll(".check dt")].map(dt=>dt.textContent),
                clipped:dds.some(dd=>dd.scrollWidth>dd.clientWidth),
                forced:matchMedia("(forced-colors: active)").matches,
              };
            });
            assert.equal(layout.width,width,contextLabel+" horizontal layout");
            assert.equal(layout.font,fontSize,contextLabel+" actual text preference");
            assert.equal(layout.forced,forced);
            assert.equal(layout.clipped,false,contextLabel+" clipped check value");
            assert.deepEqual(layout.labels,["DNS","TCP 443","HTTPS","PING"]);
            const pack=packs[locale];
            assert.deepEqual(layout.values.slice(0,3),[pack.passed,pack.passed,pack.failed]);
            if(fixtureName==="unavailable")assert.equal(layout.values[3],pack.pingUnavailable);
            else assert.ok(layout.values[3].startsWith(pack.partialLoss+" ("),contextLabel+" existing localized result");
            if(layout.broken.length)splitCheckLayouts.push({contextLabel,words:layout.broken});
            const expectedColumns=width===1280?4:fontSize===32?1:2;
            if(layout.columns!==expectedColumns)wrongCheckColumns.push({contextLabel,actual:layout.columns,expectedColumns});
            if(fontSize===32&&width<1280)smallestLargeMobileCell=Math.min(smallestLargeMobileCell,layout.cellWidth);
            assert.equal(await page.locator("#raw").textContent(),raw,"reflow keeps original report bytes");
            if(fontSize===32&&width<1280){
              await page.locator("#diagnose").focus();
              for(const selector of ["#statusOnly summary","#details summary","#clearResult"]){
                await page.keyboard.press("Tab");
                const focus=await page.locator(selector).evaluate(el=>{
                  const css=getComputedStyle(el);
                  return el===document.activeElement&&el.matches(":focus-visible")&&
                    parseFloat(css.outlineWidth)>=(matchMedia("(forced-colors: active)").matches?2:3)&&
                    parseFloat(css.outlineOffset)>=2&&css.outlineStyle==="solid";
                });
                assert.ok(focus,contextLabel+" keyboard order "+selector);
                checkKeyboardObservations++;
              }
            }
            checkLayouts++;
          }
        }
      }
    }
  }
  await page.emulateMedia({media:"screen",forcedColors:null,colorScheme:null});
  await cdp.send("Page.setFontSizes",{fontSizes:{standard:16,fixed:13}});
  assert.equal(requests.length,beforeCheckLayouts+2,"only two explicit synthetic reports, no rechecks");
  assert.equal(checkLayouts,360);
  assert.equal(checkKeyboardObservations,360);
  assert.equal(splitCheckLayouts.length,0,
    `broken localized words in ${splitCheckLayouts.length}/${checkLayouts} check layouts; examples: ${JSON.stringify(splitCheckLayouts.slice(0,5))}`);
  assert.deepEqual(wrongCheckColumns,[],"retain compact normal-size/desktop columns and adapt narrow large-text columns");
  console.log(`Check value legibility: ${checkLayouts}/360 layouts without mid-word splits, min large-text mobile cell ${smallestLargeMobileCell}px; ${checkKeyboardObservations} keyboard focus observations; original report unchanged.`);
  // A status-only export is a new fixed-vocabulary summary of the existing result,
  // not a filtered copy of the report. All data here are synthetic and intercepted.
  const statusOnlyLabels={
    tg:["Танҳо ҳолатро мубодила кунед","Нусхабардории JSON-и танҳо ҳолат","Боргирии JSON-и танҳо ҳолат"],
    ru:["Поделиться только статусом","Копировать JSON только со статусом","Скачать JSON только со статусом"],
    en:["Share status only","Copy status-only JSON","Download status-only JSON"],
    "uz-Latn":["Faqat holatni ulashish","Faqat holat JSON faylini nusxalash","Faqat holat JSON faylini yuklab olish"],
    tr:["Yalnızca durumu paylaş","Yalnızca durum JSON’unu kopyala","Yalnızca durum JSON’unu indir"],
    es:["Compartir solo el estado","Copiar JSON de solo estado","Descargar JSON de solo estado"],
    fr:["Partager uniquement le statut","Copier le JSON du statut seul","Télécharger le JSON du statut seul"],
    de:["Nur den Status teilen","Nur-Status-JSON kopieren","Nur-Status-JSON herunterladen"],
    pt:["Compartilhar apenas o estado","Copiar JSON apenas com o estado","Baixar JSON apenas com o estado"],
    "it":["Condividi solo lo stato","Copia il JSON del solo stato","Scarica il JSON del solo stato"],
    "id":["Bagikan status saja","Salin JSON khusus status","Unduh JSON khusus status"],
    "az":["Yalnız vəziyyəti paylaş","Yalnız vəziyyət JSON-unu kopyala","Yalnız vəziyyət JSON-unu endir"],
    "zh":["仅分享状态","复制仅状态 JSON","下载仅状态 JSON"],
    "hi":["केवल स्थिति साझा करें","केवल स्थिति वाला JSON कॉपी करें","केवल स्थिति वाला JSON डाउनलोड करें"],
    "ja":["状態のみを共有","状態のみの JSON をコピー","状態のみの JSON をダウンロード"],
  };
  const cliCaveat="Status only; not a full diagnostic report or a security assessment.";
  // Fixed strings from the CLI's status_locale.py (lane04 95b3d87); uz-Latn uses its uz vocabulary.
  const cliStatusText={
  "en": [
    "Status",
    {
      "healthy": "Healthy",
      "limited": "Limited",
      "problem": "Problem",
      "unavailable": "Recorded status unavailable"
    },
    null
  ],
  "tg": [
    "Ҳолат",
    {
      "healthy": "Дастрас",
      "limited": "Қисман дастрас",
      "problem": "Мушкил",
      "unavailable": "Ҳолати сабтшуда дастрас нест"
    },
    "Ин танҳо ҳолат аст, на ҳисоботи пурраи ташхисӣ ва на арзёбии амниятӣ."
  ],
  "ru": [
    "Статус",
    {
      "healthy": "Доступно",
      "limited": "Частично доступно",
      "problem": "Проблема",
      "unavailable": "Записанный статус недоступен"
    },
    "Только статус; это не полный диагностический отчёт и не оценка безопасности."
  ],
  "uz-Latn": [
    "Holat",
    {
      "healthy": "Mavjud",
      "limited": "Qisman mavjud",
      "problem": "Muammo",
      "unavailable": "Qayd etilgan holat mavjud emas"
    },
    "Faqat holat; bu to‘liq diagnostika hisoboti yoki xavfsizlik bahosi emas."
  ],
  "tr": [
    "Durum",
    {
      "healthy": "Erişilebilir",
      "limited": "Kısmi erişim",
      "problem": "Sorun",
      "unavailable": "Kayıtlı durum mevcut değil"
    },
    "Yalnızca durum; tam bir tanılama raporu veya güvenlik değerlendirmesi değildir."
  ],
  "es": [
    "Estado",
    {
      "healthy": "Accesible",
      "limited": "Parcial",
      "problem": "Problema",
      "unavailable": "Estado registrado no disponible"
    },
    "Solo el estado; no es un informe completo de diagnóstico ni una evaluación de seguridad."
  ],
  "fr": [
    "Statut",
    {
      "healthy": "Accessible",
      "limited": "Partiel",
      "problem": "Problème",
      "unavailable": "Statut enregistré indisponible"
    },
    "Statut uniquement ; il ne s’agit ni d’un rapport de diagnostic complet ni d’une évaluation de sécurité."
  ],
  "de": [
    "Status",
    {
      "healthy": "Erreichbar",
      "limited": "Teilweise",
      "problem": "Problem",
      "unavailable": "Gespeicherter Status nicht verfügbar"
    },
    "Nur der Status; dies ist weder ein vollständiger Diagnosebericht noch eine Sicherheitsbewertung."
  ],
  "pt": [
    "Estado",
    {
      "healthy": "Acessível",
      "limited": "Parcial",
      "problem": "Problema",
      "unavailable": "Estado registrado indisponível"
    },
    "Apenas o estado; não é um relatório completo de diagnóstico nem uma avaliação de segurança."
  ],
  "it": [
    "Stato",
    {
      "healthy": "Accessibile",
      "limited": "Parziale",
      "problem": "Problema",
      "unavailable": "Stato registrato non disponibile"
    },
    "Solo lo stato; non è un rapporto diagnostico completo né una valutazione della sicurezza."
  ],
  "id": [
    "Status",
    {
      "healthy": "Dapat diakses",
      "limited": "Terbatas",
      "problem": "Masalah",
      "unavailable": "Status tercatat tidak tersedia"
    },
    "Hanya status; ini bukan laporan diagnostik lengkap atau penilaian keamanan."
  ],
  "az": [
    "Vəziyyət",
    {
      "healthy": "Əlçatandır",
      "limited": "Qismən əlçatan",
      "problem": "Problem",
      "unavailable": "Qeydə alınmış vəziyyət mövcud deyil"
    },
    "Yalnız vəziyyət; bu, tam diaqnostika hesabatı və ya təhlükəsizlik qiymətləndirməsi deyil."
  ],
  "zh": [
    "状态",
    {
      "healthy": "可访问",
      "limited": "部分可访问",
      "problem": "存在问题",
      "unavailable": "记录的状态不可用"
    },
    "仅包含状态；这不是完整的诊断报告，也不是安全评估。"
  ],
  "hi": [
    "स्थिति",
    {
      "healthy": "उपलब्ध",
      "limited": "आंशिक उपलब्धता",
      "problem": "समस्या",
      "unavailable": "दर्ज स्थिति उपलब्ध नहीं है"
    },
    "केवल स्थिति; यह पूरी निदान रिपोर्ट या सुरक्षा आकलन नहीं है।"
  ],
  "ja": [
    "状態",
    {
      "healthy": "アクセス可能",
      "limited": "一部アクセス可能",
      "problem": "問題あり",
      "unavailable": "記録された状態は利用できません"
    },
    "状態のみの概要です。完全な診断レポートやセキュリティ評価ではありません。"
  ]
};
  const statusFormatLabels={
  "en": [
    "Summary format",
    "JSON (EN)",
    "Text",
    "Status-only text",
    "Copy status-only text",
    "Download status-only text"
  ],
  "tg": [
    "Шакли хулоса",
    "JSON (EN)",
    "Матн",
    "Матни танҳо ҳолат",
    "Нусхабардории матни ҳолат",
    "Боргирии матни ҳолат"
  ],
  "ru": [
    "Формат сводки",
    "JSON (EN)",
    "Текст",
    "Текст только со статусом",
    "Копировать текст статуса",
    "Скачать текст статуса"
  ],
  "uz-Latn": [
    "Qisqa hisobot formati",
    "JSON (EN)",
    "Matn",
    "Faqat holat matni",
    "Holat matnini nusxalash",
    "Holat matnini yuklab olish"
  ],
  "tr": [
    "Özet biçimi",
    "JSON (EN)",
    "Metin",
    "Yalnızca durum metni",
    "Durum metnini kopyala",
    "Durum metnini indir"
  ],
  "es": [
    "Formato del resumen",
    "JSON (EN)",
    "Texto",
    "Texto de solo estado",
    "Copiar texto del estado",
    "Descargar texto del estado"
  ],
  "fr": [
    "Format du résumé",
    "JSON (EN)",
    "Texte",
    "Texte du statut seul",
    "Copier le texte du statut",
    "Télécharger le texte du statut"
  ],
  "de": [
    "Zusammenfassungsformat",
    "JSON (EN)",
    "Text",
    "Nur-Status-Text",
    "Statustext kopieren",
    "Statustext herunterladen"
  ],
  "pt": [
    "Formato do resumo",
    "JSON (EN)",
    "Texto",
    "Texto apenas com o estado",
    "Copiar texto do estado",
    "Baixar texto do estado"
  ],
  "it": [
    "Formato del riepilogo",
    "JSON (EN)",
    "Testo",
    "Testo del solo stato",
    "Copia il testo dello stato",
    "Scarica il testo dello stato"
  ],
  "id": [
    "Format ringkasan",
    "JSON (EN)",
    "Teks",
    "Teks khusus status",
    "Salin teks status",
    "Unduh teks status"
  ],
  "az": [
    "Xülasə formatı",
    "JSON (EN)",
    "Mətn",
    "Yalnız vəziyyət mətni",
    "Vəziyyət mətnini kopyala",
    "Vəziyyət mətnini endir"
  ],
  "zh": [
    "摘要格式",
    "JSON (EN)",
    "文本",
    "仅状态文本",
    "复制状态文本",
    "下载状态文本"
  ],
  "hi": [
    "सारांश का प्रारूप",
    "JSON (EN)",
    "टेक्स्ट",
    "केवल स्थिति का टेक्स्ट",
    "स्थिति का टेक्स्ट कॉपी करें",
    "स्थिति का टेक्स्ट डाउनलोड करें"
  ],
  "ja": [
    "概要の形式",
    "JSON (EN)",
    "テキスト",
    "状態のみのテキスト",
    "状態テキストをコピー",
    "状態テキストをダウンロード"
  ]
};

  const fixtureSentinels=["private-fixture.invalid","192.0.2.45","2001:db8::45","private-error-fixture",
    "private-finding-fixture","private-path-fixture","private-ping-fixture","private-key-fixture",
    "private-time-fixture","private-id-fixture","private-status-fixture","private-draft.invalid"];
  const exportedStatusCases=["healthy","limited","problem",fixtureSentinels[10],undefined,"__proto__",null,"HEALTHY",0,"healthy","limited","problem","healthy","limited","problem"];
  const safeStatuses=new Set(["healthy","limited","problem"]);
  const expectedStatus=(status)=>JSON.stringify({status:safeStatuses.has(status)?status:"unavailable",note:cliCaveat},null,2);
  const expectedTextStatus=(status,locale)=>{
    const code=safeStatuses.has(status)?status:"unavailable";
    const [heading,labels,caveat]=cliStatusText[locale];
    return heading+": "+code+" ("+labels[code]+")\n"+(caveat??cliCaveat);
  };
  const noPrivateText=value=>{
    for(const sentinel of fixtureSentinels)assert.ok(!value.includes(sentinel),"status text leaked private fixture data");
    assert.equal(value.split("\n").length,2,"exact two fixed text lines; no metadata");
  };
  const noPrivateFields=value=>{
    for(const sentinel of fixtureSentinels)assert.ok(!value.includes(sentinel),"status-only payload leaked private fixture data");
    assert.deepEqual(Object.keys(JSON.parse(value)).sort(),["note","status"],"exact two-field allowlist, no metadata");
    assert.equal(JSON.parse(value).note,cliCaveat);
  };
  const beforeStatusOnly=requests.length;
  let statusOnlyCases=0,statusTextCases=0,localizedTextMatrix=0,latestShareActionCases=0;
  const statusFiles=[];
  let statusPage=page,statusCdp=cdp,extraStatusContext=null;
  const statusGet=id=>statusPage.locator("#"+id);
  let share,shareText,formatChoice,copyButton,saveStatus,shareFeedback;
  async function setupStatusFixturePage(){
    statusPage.on("download",file=>statusFiles.push(file.suggestedFilename()));
    await statusPage.setViewportSize({width:320,height:900});
    await statusPage.goto(fixtureOrigin + "/");
    await statusCdp.send("Page.setFontSizes",{fontSizes:{standard:32,fixed:32}});
    share=statusGet("statusOnly");shareText=statusGet("statusOnlyText");formatChoice=statusGet("statusOnlyFormat");
    copyButton=statusGet("copyStatusOnly");saveStatus=statusGet("downloadStatusOnly");shareFeedback=statusGet("statusOnlyFeedback");
    await statusPage.evaluate(()=>{
    window.fixtureClipboardWrites=[];
    window.fixtureClipboardMode="normal";
    Object.defineProperty(navigator,"clipboard",{configurable:true,value:{
      writeText(value){
        window.fixtureClipboardWrites.push(value);
        if(window.fixtureClipboardMode==="denied")return Promise.reject(new Error("fixture denied"));
        if(window.fixtureClipboardMode==="deferred")return new Promise((resolve,reject)=>{
          window.resolveFixtureClipboard=resolve;
          window.rejectFixtureClipboard=()=>reject(new Error("fixture deferred denial"));
        });
        return Promise.resolve();
      }
    }});
    });
  }
  await setupStatusFixturePage();
  const copyCount=()=>statusPage.evaluate(()=>window.fixtureClipboardWrites.length);
  const hiddenStatus=async()=>{
    assert.equal(await share.isHidden(),true);
    assert.equal(await share.evaluate(el=>el.open),false);
    assert.equal(await shareText.inputValue(),"","no stale status-only payload");
    assert.equal(await shareFeedback.textContent(),"","no stale status-only feedback");
    assert.equal(await formatChoice.inputValue(),"json","a fresh report uses the original JSON format");
    assert.equal(await formatChoice.isDisabled(),true);
    assert.equal(await copyButton.isDisabled(),true);
    assert.equal(await saveStatus.isDisabled(),true);
  };
  await hiddenStatus();
  for(const id of ["#copyStatusOnly","#downloadStatusOnly"])
    await statusPage.locator(id).evaluate(el=>el.click());
  assert.equal(await copyCount(),0,"no clipboard write without a completed report");
  assert.equal(statusFiles.length,0,"no file without a completed report");
  for(const [i,locale] of localeCodes.entries()){
    if(i>0&&i%3===0){
      // Independent groups of three, just as in test-status-parity.mjs:
      // do not couple fixture cases through a shared browser download limit.
      await statusCdp.send("Page.setFontSizes",{fontSizes:{standard:16,fixed:13}});
      if(extraStatusContext)await extraStatusContext.close();
      extraStatusContext=await browser.newContext({serviceWorkers:"block"});
      await extraStatusContext.route("**/*",routeFixture);
      statusPage=await extraStatusContext.newPage();
      statusPage.on("pageerror",error=>errors.push(error.message));
      statusCdp=await extraStatusContext.newCDPSession(statusPage);
      await setupStatusFixturePage();
      await hiddenStatus();
    }
    const pack=packs[locale], [summaryName,copyName,downloadName]=statusOnlyLabels[locale],
      state=exportedStatusCases[i], expected=expectedStatus(state), before=requests.length, writesBefore=await copyCount();
    await statusGet("language").selectOption(locale);
    await statusGet("theme").selectOption(i%2?"dark":"light");
    await statusGet("target").fill(fixtureSentinels[0]);
    const submitted=waitForFixtureRequest(statusPage);
    await statusGet("diagnose").press("Enter");await submitted;
    await hiddenStatus();
    assert.equal(requests.length,before+1);
    const report={host:fixtureSentinels[0],checks:{dns:{addresses:[fixtureSentinels[1],fixtureSentinels[2]]},
      ping:{output:fixtureSentinels[6],error:fixtureSentinels[3]}},
      findings:[{title:fixtureSentinels[4],why:fixtureSentinels[0],action:fixtureSentinels[5]}],
      error:fixtureSentinels[3],path:fixtureSentinels[5],timestamp:fixtureSentinels[8],
      identifier:fixtureSentinels[9],[fixtureSentinels[7]]:fixtureSentinels[5]};
    if(state!==undefined)report.status=state;
    await requests.at(-1).route.fulfill({json:{ok:true,result:report}});
    await statusPage.waitForFunction(()=>document.querySelector("#result").getAttribute("aria-busy")==="false");
    assert.equal(await share.isVisible(),true,"status-only action is available with a completed report");
    assert.equal(await share.evaluate(el=>el.open),false,"separate local disclosure starts closed");
    assert.equal(await share.locator("summary").textContent(),summaryName);
    const raw=await statusGet("raw").textContent();
    assert.deepEqual(JSON.parse(raw),report,"existing full JSON stays exact");
    assert.equal(await copyCount(),writesBefore,"rendering a report never writes the clipboard");
    assert.equal(statusFiles.length,2*i,"rendering a report never downloads");
    await copyButton.evaluate(el=>el.click());
    await saveStatus.evaluate(el=>el.click());
    assert.equal(await copyCount(),writesBefore,"closed disclosure cannot write the clipboard");
    assert.equal(statusFiles.length,2*i,"closed disclosure cannot download");
    await share.locator("summary").press("Enter");
    assert.equal(await share.evaluate(el=>el.open),true);
    assert.equal(await statusGet("statusOnlyNote").textContent(),pack.statusOnlyNote);
    assert.equal(await statusGet("statusOnlyLabel").textContent(),pack.statusOnlyJson);
    const [formatLabel,jsonOption,textOption,textLabel,textCopy,textDownload]=statusFormatLabels[locale];
    assert.equal(await statusPage.getByRole("combobox",{name:formatLabel,exact:true}).count(),1);
    assert.equal(await formatChoice.inputValue(),"json","default JSON is unchanged");
    assert.equal(await formatChoice.isEnabled(),true);
    assert.deepEqual(await formatChoice.locator("option").allTextContents(),[jsonOption,textOption]);
    assert.equal(await formatChoice.getAttribute("aria-describedby"),"statusOnlyNote");
    assert.equal(await shareText.getAttribute("lang"),"en","fixed English CLI caveat and data");
    assert.equal(await shareText.evaluate(el=>el.readOnly),true);
    assert.equal(await shareText.getAttribute("aria-describedby"),"statusOnlyNote");
    assert.equal(await statusPage.getByRole("textbox",{name:pack.statusOnlyJson,exact:true}).count(),1);
    assert.equal(await shareText.inputValue(),expected);noPrivateFields(expected);
    assert.equal(await statusPage.getByRole("button",{name:copyName,exact:true}).count(),1);
    assert.equal(await statusPage.getByRole("button",{name:downloadName,exact:true}).count(),1);
    assert.equal(await copyButton.getAttribute("aria-describedby"),"statusOnlyNote");
    assert.equal(await saveStatus.getAttribute("aria-describedby"),"statusOnlyNote");
    assert.equal(await shareFeedback.getAttribute("role"),"status");
    assert.equal(await shareFeedback.textContent(),"");
    const bounds=await share.evaluate(el=>({
      width:document.documentElement.scrollWidth,
      clipped:[...el.querySelectorAll("summary,label,p,button")].filter(el=>el.getClientRects().length&&el.scrollWidth>el.clientWidth).map(el=>el.textContent),
      controls:[...el.querySelectorAll("summary,select,button")].map(el=>el.getBoundingClientRect().height)
    }));
    assert.equal(bounds.width,320);
    assert.deepEqual(bounds.clipped,[],"all status-only labels and caveats wrap at 320px/200% text");
    assert.ok(bounds.controls.every(height=>height>=44),"touch targets at least 44 CSS px");
    for(const control of [formatChoice,shareText,copyButton,saveStatus]){
      await statusPage.keyboard.press("Tab");
      assert.equal(await control.evaluate(el=>el===document.activeElement&&el.matches(":focus-visible")),true,
        "native keyboard order: "+locale);
    }
    await statusGet("target").fill(fixtureSentinels[11]);
    assert.equal(await statusGet("resultDraft").isVisible(),true);
    assert.equal(await shareText.inputValue(),expected,"a changed draft never replaces the completed summary");
    await copyButton.press("Enter");
    await statusPage.waitForFunction(text=>document.querySelector("#statusOnlyFeedback").textContent===text,pack.statusOnlyCopied);
    const copied=await statusPage.evaluate(()=>window.fixtureClipboardWrites.at(-1));
    assert.equal(copied,expected);noPrivateFields(copied);
    // An earlier unresolved copy must not overwrite the newer explicit download's
    // feedback, even if the report, format and language have not changed.
    await statusPage.evaluate(()=>{window.fixtureClipboardMode="deferred";delete window.resolveFixtureClipboard});
    const beforeDelayedJson=await copyCount();
    await copyButton.press("Enter");
    await statusPage.waitForFunction(()=>typeof window.resolveFixtureClipboard==="function");
    assert.equal(await copyCount(),beforeDelayedJson+1);
    assert.equal(await statusPage.evaluate(()=>window.fixtureClipboardWrites.at(-1)),expected);
    const fileEvent=statusPage.waitForEvent("download",{timeout:3000});
    await saveStatus.press("Enter");
    const file=await fileEvent.catch(error=>{throw new Error(locale+" JSON fixture download after "+statusFiles.length+" downloads: "+error.message)});
    assert.equal(file.suggestedFilename(),"netscope-status.json","generic filename contains no address or identifier");
    assert.equal(await file.failure(),null);
    const saved=await fs.readFile(await file.path(),"utf8");
    assert.equal(saved,expected);noPrivateFields(saved);
    assert.equal(await shareFeedback.textContent(),pack.downloadRequested);
    await statusPage.evaluate(async()=>{window.resolveFixtureClipboard();await Promise.resolve();window.fixtureClipboardMode="normal"});
    assert.equal(await shareFeedback.textContent(),pack.downloadRequested,locale+" late copy success must not overwrite newer download feedback");
    assert.equal(await saveStatus.evaluate(el=>el===document.activeElement),true,"late completion must not steal keyboard focus");
    latestShareActionCases++;
    assert.equal(await statusGet("raw").textContent(),raw,"status-only actions do not alter the full report");
    const alternative=locale==="en"?"ru":"en";
    await statusGet("language").selectOption(alternative);
    assert.equal(await shareFeedback.textContent(),packs[alternative].downloadRequested);
    assert.equal(await shareText.inputValue(),expected,"locale changes preserve the fixed summary");
    await statusGet("language").selectOption(locale);
    if(i===0||i>=9){
      await statusPage.evaluate(()=>window.fixtureClipboardMode="denied");
      await copyButton.press("Enter");
      await statusPage.waitForFunction(text=>document.querySelector("#statusOnlyFeedback").textContent===text,pack.statusOnlyCopyUnavailable);
      assert.equal(await shareText.inputValue(),expected,"clipboard denial leaves selectable status-only JSON");
      await statusPage.evaluate(()=>window.fixtureClipboardMode="normal");
      await statusPage.evaluate(()=>{
        window.fixtureStatusCreate=URL.createObjectURL;
        URL.createObjectURL=()=>{throw new Error("fixture cannot create download")};
      });
      try{
        await saveStatus.press("Enter");
        assert.equal(await shareFeedback.textContent(),pack.downloadUnavailable);
        assert.equal(await shareText.inputValue(),expected);
      }finally{
        await statusPage.evaluate(()=>{URL.createObjectURL=window.fixtureStatusCreate;delete window.fixtureStatusCreate});
      }
    }
    const beforeFormatWrites=await copyCount();
    await formatChoice.selectOption("text");
    const expectedText=expectedTextStatus(state,locale);
    assert.equal(await shareText.inputValue(),expectedText);noPrivateText(expectedText);
    assert.equal(await shareText.getAttribute("lang"),localeTag(locale),"local language metadata for the selected text");
    assert.equal(await statusPage.getByRole("textbox",{name:textLabel,exact:true}).count(),1);
    assert.equal(await statusPage.getByRole("button",{name:textCopy,exact:true}).count(),1);
    assert.equal(await statusPage.getByRole("button",{name:textDownload,exact:true}).count(),1);
    assert.equal(await shareFeedback.textContent(),"","format changes clear old artifact feedback");
    assert.equal(await copyCount(),beforeFormatWrites,"choosing a format never copies");
    assert.equal(statusFiles.length,2*i+1,"choosing a format never downloads");
    assert.equal(await statusGet("raw").textContent(),raw);
    // Across four recorded states verify all nine localized previews, with no new requests.
    if(i<4){
      for(const nextLocale of localeCodes){
        await statusGet("language").selectOption(nextLocale);
        assert.equal(await formatChoice.inputValue(),"text");
        assert.equal(await shareText.getAttribute("lang"),localeTag(nextLocale));
        const displayed=await shareText.inputValue();
        assert.equal(displayed,expectedTextStatus(state,nextLocale),"exact CLI two-line presentation");
        noPrivateText(displayed);localizedTextMatrix++;
      }
      await statusGet("language").selectOption(locale);
    }
    for(const width of [320,390]){
      await statusPage.setViewportSize({width,height:900});
      const layout=await share.evaluate(el=>{
        const field=el.querySelector("select"),css=getComputedStyle(field),canvas=document.createElement("canvas"),
          ctx=canvas.getContext("2d");ctx.font=css.fontSize+" "+css.fontFamily;
        return {width:document.documentElement.scrollWidth,font:parseFloat(getComputedStyle(document.documentElement).fontSize),
          clipped:[...el.querySelectorAll("summary,label,p,button")].filter(el=>el.getClientRects().length&&el.scrollWidth>el.clientWidth).map(el=>el.textContent),
          optionsFit:[...field.options].every(option=>field.clientWidth-ctx.measureText(option.textContent).width>=
             parseFloat(css.paddingInlineStart)+parseFloat(css.paddingInlineEnd)+12),
          controls:[...el.querySelectorAll("summary,select,button")].map(el=>el.getBoundingClientRect().height)};
      });
      assert.equal(layout.width,width,locale+" text preview reflows");
      assert.equal(layout.font,32,"actual 200% browser font setting");
      assert.deepEqual(layout.clipped,[],locale+" status-only text controls wrap");
      assert.equal(layout.optionsFit,true,locale+" both format option labels fit");
      assert.ok(layout.controls.every(height=>height>=44));
    }
    await statusPage.setViewportSize({width:320,height:900});
    await formatChoice.focus();
    for(const control of [shareText,copyButton,saveStatus]){
      await statusPage.keyboard.press("Tab");
      assert.equal(await control.evaluate(el=>el===document.activeElement&&el.matches(":focus-visible")),true);
    }
    await copyButton.press("Enter");
    await statusPage.waitForFunction(text=>document.querySelector("#statusOnlyFeedback").textContent===text,pack.statusOnlyTextCopied);
    const copiedText=await statusPage.evaluate(()=>window.fixtureClipboardWrites.at(-1));
    assert.equal(copiedText,expectedText);noPrivateText(copiedText);
    // Out-of-order clipboard promises must describe the newest click, not
    // the last promise to settle. Both explicit clicks retain exact fixed bytes.
    const beforeDelayedText=await copyCount();
    await statusPage.evaluate(()=>{window.fixtureClipboardMode="deferred";delete window.rejectFixtureClipboard});
    await copyButton.press("Enter");
    await statusPage.waitForFunction(()=>typeof window.rejectFixtureClipboard==="function");
    await statusPage.evaluate(()=>window.fixtureClipboardMode="normal");
    await copyButton.press("Enter");
    await statusPage.waitForFunction(text=>document.querySelector("#statusOnlyFeedback").textContent===text,pack.statusOnlyTextCopied);
    await statusPage.evaluate(async()=>{window.rejectFixtureClipboard();await Promise.resolve()});
    assert.equal(await shareFeedback.textContent(),pack.statusOnlyTextCopied,locale+" late copy denial must not overwrite newer copy success");
    assert.equal(await copyCount(),beforeDelayedText+2);
    assert.deepEqual(await statusPage.evaluate(()=>window.fixtureClipboardWrites.slice(-2)),[expectedText,expectedText]);
    assert.equal(await copyButton.evaluate(el=>el===document.activeElement),true);
    latestShareActionCases++;
    const textFileEvent=statusPage.waitForEvent("download",{timeout:3000});
    await saveStatus.press("Enter");
    const textFile=await textFileEvent.catch(error=>{throw new Error(locale+" text fixture download after "+statusFiles.length+" downloads: "+error.message)});
    assert.equal(textFile.suggestedFilename(),"netscope-status.txt");
    assert.equal(await textFile.failure(),null);
    const savedText=await fs.readFile(await textFile.path(),"utf8");
    assert.equal(savedText,expectedText);noPrivateText(savedText);
    assert.equal(await shareFeedback.textContent(),pack.downloadRequested);
    assert.equal(await statusGet("raw").textContent(),raw);
    if(i===0||i>=9){
      await statusPage.evaluate(()=>window.fixtureClipboardMode="denied");
      await copyButton.press("Enter");
      await statusPage.waitForFunction(text=>document.querySelector("#statusOnlyFeedback").textContent===text,pack.statusOnlyTextCopyUnavailable);
      assert.equal(await shareText.inputValue(),expectedText,"clipboard rejection leaves selectable text");
      await statusPage.evaluate(()=>window.fixtureClipboardMode="normal");
      await statusPage.evaluate(()=>{
        window.fixtureStatusCreate=URL.createObjectURL;
        URL.createObjectURL=()=>{throw new Error("fixture cannot create download")};
      });
      try{
        await saveStatus.press("Enter");
        assert.equal(await shareFeedback.textContent(),pack.statusOnlyTextDownloadUnavailable);
      }finally{
        await statusPage.evaluate(()=>{URL.createObjectURL=window.fixtureStatusCreate;delete window.fixtureStatusCreate});
      }
    }
    if(i<2){
      // The clicked payload is fixed at activation, but feedback cannot describe a different format or locale.
      await statusPage.evaluate(()=>{window.fixtureClipboardMode="deferred";delete window.resolveFixtureClipboard});
      await copyButton.press("Enter");
      await statusPage.waitForFunction(()=>typeof window.resolveFixtureClipboard==="function");
      if(i===0)await formatChoice.selectOption("json");
      else await statusGet("language").selectOption(alternative);
      await statusPage.evaluate(async()=>{window.resolveFixtureClipboard();await Promise.resolve()});
      assert.equal(await shareFeedback.textContent(),"","late copy cannot label the changed preview");
      assert.equal(await shareText.inputValue(),i===0?expected:expectedTextStatus(state,alternative));
      await statusPage.evaluate(()=>window.fixtureClipboardMode="normal");
      await statusGet("language").selectOption(locale);
      await formatChoice.selectOption("text");
    }
    await formatChoice.selectOption("json");
    assert.equal(await shareText.inputValue(),expected,"switching back preserves original JSON bytes");
    assert.equal(await shareText.getAttribute("lang"),"en");
    assert.equal(await statusGet("raw").textContent(),raw);
    await formatChoice.selectOption("text");
    assert.equal(await shareText.inputValue(),expectedText,"switching formats cannot replace the completed report");
    assert.equal(requests.length,before+1,"share, edit, format, language and appearance never submit again");
    assert.equal(statusFiles.length,2*(i+1),"only explicit downloads create two files per fixture");
    statusTextCases++;
    if(i<localeCodes.length-1){
      await statusGet("clearResult").press("Enter");
      await hiddenStatus();
    }
    statusOnlyCases++;
  }
  // A delayed clipboard completion cannot reintroduce an old summary or feedback
  // after the user starts a new check. A failed request creates no shareable report.
  await statusPage.evaluate(()=>{window.fixtureClipboardMode="deferred";delete window.resolveFixtureClipboard});
  await copyButton.press("Enter");
  await statusPage.waitForFunction(()=>typeof window.resolveFixtureClipboard==="function");
  const retry=waitForFixtureRequest(statusPage);
  await statusGet("diagnose").press("Enter");await retry;
  await hiddenStatus();
  await statusPage.evaluate(()=>window.resolveFixtureClipboard());
  await hiddenStatus();
  await requests.at(-1).route.fulfill({status:429,json:{ok:false,error:"Too many requests. Wait one minute."}});
  await statusPage.waitForFunction(()=>document.querySelector("#result").getAttribute("aria-busy")==="false");
  await hiddenStatus();
  const stoppedWrites=await copyCount();
  for(const id of ["#copyStatusOnly","#downloadStatusOnly"])
    await statusPage.locator(id).evaluate(el=>el.click());
  assert.equal(await copyCount(),stoppedWrites);
  assert.equal(statusFiles.length,2*localeCodes.length);
  await statusGet("clearResult").press("Enter");
  await hiddenStatus();
  assert.equal(requests.length,beforeStatusOnly+16,"only fifteen explicit fixture reports and one explicit retry");
  assert.equal(statusOnlyCases,15);
  assert.deepEqual(statusFiles,localeCodes.flatMap(()=>["netscope-status.json","netscope-status.txt"]));
  assert.equal(statusTextCases,15);
  assert.equal(localizedTextMatrix,60);
  assert.equal(latestShareActionCases,30);
  await statusCdp.send("Page.setFontSizes",{fontSizes:{standard:16,fixed:13}});
  if(extraStatusContext)await extraStatusContext.close();
  console.log("Status-only sharing: 15 reports, 15 unchanged JSON + 15 localized text downloads, 60 localized text/status previews exact CLI vocabulary, clipboard success/denial/stale format/locale/result completion and 30 newest-action feedback order cases, 320/390px at 200% text, no implicit requests or private fields.");
  // The shareable summary is short and fixed; all of it, including the caveat,
  // should be readable in the native readonly textbox without nested scrolling.
  const beforePreviewSizing=requests.length;
  let previewLayouts=0,previewAXCases=0,previewSelections=0,previewFocusChecks=0,stableResizeChecks=0;
  const clippedPreviews=[];
  let largestHiddenPreview=0,previewDownloads=0;
  for(const mode of ["native","fallback"]){
    const previewContext=await browser.newContext({serviceWorkers:"block"});
    try{
      await previewContext.route("**/*",routeFixture);
      const previewPage=await previewContext.newPage();
      previewPage.on("pageerror",error=>errors.push(error.message));
      previewPage.on("download",()=>previewDownloads++);
      await previewPage.addInitScript(mode=>{
        window.fixtureUnexpectedClipboardWrites=0;
        Object.defineProperty(navigator,"clipboard",{configurable:true,value:{
          writeText(){window.fixtureUnexpectedClipboardWrites++;return Promise.resolve()}
        }});
        if(mode==="fallback"){
          // Simulate an engine lacking this CSS sizing feature only; no security,
          // clipboard or download permissions are changed.
          const supports=CSS.supports.bind(CSS);
          CSS.supports=(...args)=>args[0]==="field-sizing"&&args[1]==="content"?false:supports(...args);
        }
      },mode);
      const previewCdp=await previewContext.newCDPSession(previewPage);
      await previewCdp.send("Accessibility.enable");
      await previewPage.goto(fixtureOrigin+"/");
      if(mode==="fallback")await previewPage.addStyleTag({content:".status-only textarea{field-sizing:fixed!important}"});
      const get=id=>previewPage.locator("#"+id),field=get("statusOnlyText"),choice=get("statusOnlyFormat");
      assert.equal(await get("statusOnly").isHidden(),true);
      const previewReport={host:"preview-fixture.invalid",status:fixtureSentinels[10],checks:{},findings:[]};
      await get("target").fill(previewReport.host);
      const submitted=waitForFixtureRequest(previewPage);
      await get("diagnose").press("Enter");await submitted;
      await requests.at(-1).route.fulfill({json:{ok:true,result:previewReport}});
      await previewPage.waitForFunction(()=>document.querySelector("#result").getAttribute("aria-busy")==="false");
      await get("statusOnly").locator("summary").press("Enter");
      const raw=await get("raw").textContent();
      assert.deepEqual(JSON.parse(raw),previewReport);
      const {root}=await previewCdp.send("DOM.getDocument");
      const {nodeId}=await previewCdp.send("DOM.querySelector",{nodeId:root.nodeId,selector:"#statusOnlyText"});
      for(const fontSize of [16,32]){
        await previewCdp.send("Page.setFontSizes",{fontSizes:{standard:fontSize,fixed:fontSize}});
        for(const width of [320,390]){
          await previewPage.setViewportSize({width,height:900});
          const scheme=width===320?"dark":"light";
          await get("theme").selectOption(scheme);
          for(const forced of [false,true]){
            await previewPage.emulateMedia({media:"screen",forcedColors:forced?"active":"none",colorScheme:scheme});
            for(const locale of localeCodes){
              await get("language").selectOption(locale);
              for(const format of ["json","text"]){
                await choice.selectOption(format);
                // Observe the settled measured size after a viewport, font or text change.
                await previewPage.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
                const state=await field.evaluate(el=>({
                  height:el.clientHeight,scrollHeight:el.scrollHeight,width:el.clientWidth,scrollWidth:el.scrollWidth,
                  pageWidth:document.documentElement.scrollWidth,
                  font:parseFloat(getComputedStyle(document.documentElement).fontSize),
                  readOnly:el.readOnly,fieldSizing:getComputedStyle(el).fieldSizing,
                }));
                const name=[mode,locale,width,fontSize,forced?"forced":"normal",format].join("/");
                const hidden=state.scrollHeight-state.height;
                if(hidden>1){clippedPreviews.push({name,hidden});largestHiddenPreview=Math.max(largestHiddenPreview,hidden);}
                assert.equal(state.pageWidth,width,name+" page reflow");
                assert.equal(state.font,fontSize,name+" actual default font");
                assert.equal(state.readOnly,true,name+" native readonly field");
                assert.ok(state.scrollWidth-state.width<=1,name+" horizontal preview clipping");
                const expected=format==="text"?expectedTextStatus(previewReport.status,locale):expectedStatus(previewReport.status);
                assert.equal(await field.inputValue(),expected,name+" exact fixed summary bytes");
                assert.equal(await field.getAttribute("lang"),format==="text"?localeTag(locale):"en");
                assert.equal(await get("raw").textContent(),raw,"preview layout cannot change full report");
                await observeControlBoundaries(previewPage,
                  ["statusOnlyFormat","statusOnlyText","copyStatusOnly","downloadStatusOnly"],name);
                if(fontSize===32&&width===320){
                  const {nodes}=await previewCdp.send("Accessibility.getPartialAXTree",{nodeId,fetchRelatives:false});
                  const ax=nodes.find(item=>!item.ignored);
                  assert.equal(ax.role.value,"textbox");
                  assert.equal(ax.name.value,format==="text"?packs[locale].statusOnlyTextLabel:packs[locale].statusOnlyJson);
                  assert.equal(ax.description.value,packs[locale].statusOnlyNote);
                  assert.equal(ax.value.value,expected);
                  assert.equal(ax.properties.find(prop=>prop.name==="readonly").value.value,true);
                  previewAXCases++;
                  await choice.focus();
                  await previewPage.keyboard.press("Tab");
                  assert.equal(await field.evaluate(el=>el===document.activeElement&&el.matches(":focus-visible")),true);
                  await previewPage.keyboard.press("Control+a");
                  assert.deepEqual(await field.evaluate(el=>[el.selectionStart,el.selectionEnd]),[0,expected.length],
                    name+" ordinary keyboard selects the whole exact payload");
                  previewSelections++;
                  previewFocusChecks++;
                  for(const button of [get("copyStatusOnly"),get("downloadStatusOnly")]){
                    await previewPage.keyboard.press("Tab");
                    assert.equal(await button.evaluate(el=>el===document.activeElement&&el.matches(":focus-visible")),true);
                    previewFocusChecks++;
                  }
                }
                previewLayouts++;
              }
            }
          }
        }
      }
      // Keep exactly the same field value and selection while the user's browser
      // text preference and viewport change, including resize while collapsed.
      await get("language").selectOption("az");
      await choice.selectOption("text");
      await previewPage.emulateMedia({media:"screen",forcedColors:"none"});
      await previewCdp.send("Page.setFontSizes",{fontSizes:{standard:16,fixed:16}});
      await previewPage.setViewportSize({width:390,height:900});
      const settle=()=>previewPage.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
      await settle();
      const stableValue=await field.inputValue();
      await field.focus();await previewPage.keyboard.press("Control+a");
      for(const resize of [
        ()=>previewCdp.send("Page.setFontSizes",{fontSizes:{standard:32,fixed:32}}),
        ()=>previewPage.setViewportSize({width:320,height:900}),
      ]){
        await resize();await settle();
        const state=await field.evaluate(el=>({value:el.value,selection:[el.selectionStart,el.selectionEnd],
          hidden:el.scrollHeight-el.clientHeight}));
        assert.equal(state.value,stableValue);
        assert.deepEqual(state.selection,[0,stableValue.length],"resize retains native selection");
        assert.ok(state.hidden<=1,mode+" resize without value change reveals the whole preview");
        stableResizeChecks++;
      }
      await get("statusOnly").locator("summary").press("Enter");
      assert.equal(await get("statusOnly").evaluate(el=>el.open),false);
      await previewPage.setViewportSize({width:390,height:900});
      await settle();
      await get("statusOnly").locator("summary").press("Enter");
      await settle();
      assert.equal(await field.inputValue(),stableValue);
      assert.ok(await field.evaluate(el=>el.scrollHeight-el.clientHeight<=1),mode+" reopening fits the unchanged preview");
      stableResizeChecks++;
      assert.equal(await previewPage.evaluate(()=>window.fixtureUnexpectedClipboardWrites),0,"resizing/selection does not copy");
      assert.equal(await get("statusOnlyFeedback").textContent(),"","no implicit export feedback");
      await get("clearResult").press("Enter");
      assert.equal(await get("statusOnly").isHidden(),true);
      assert.equal(await field.inputValue(),"");
      assert.equal(await get("diagnose").evaluate(el=>el===document.activeElement),true);
    }finally{await previewContext.close()}
  }
  assert.equal(requests.length,beforePreviewSizing+2,"only two explicit synthetic reports; no sizing requests");
  assert.equal(previewDownloads,0,"layout and keyboard navigation never download");
  assert.equal(previewLayouts,480);
  assert.equal(previewAXCases,120);
  assert.equal(previewSelections,120);
  assert.equal(previewFocusChecks,360);
  assert.equal(stableResizeChecks,6);
  assert.equal(clippedPreviews.length,0,
    `nested preview scrolling in ${clippedPreviews.length}/${previewLayouts} layouts; worst ${largestHiddenPreview}px: ${JSON.stringify(clippedPreviews.slice(0,4))}`);
  console.log(`Status preview sizing: ${previewLayouts}/480 complete views without internal clipping (native + simulated older browser), ${previewAXCases} accessible textbox values, ${previewSelections} exact keyboard selections, ${previewFocusChecks} focus checks + ${stableResizeChecks} same-value resize/reopen checks; no new export or automatic request.`);
  // The existing full JSON remains local and unchanged. An explicit selection
  // action and a shortcut scoped to its focused region make the manual-copy
  // fallback accessible without writing to the clipboard or creating a file.
  const selectionLabels={
  "en": [
    "Select JSON text",
    "Full JSON may contain private network addresses and other report details. Review it before sharing. When this JSON area is focused, Ctrl+A or Command+A selects only this JSON.",
    "Displayed JSON text selected. Use your usual copy shortcut if you want to copy it.",
    "Could not select the JSON automatically. Select the text manually or use the download button."
  ],
  "tg": [
    "Интихоби матни JSON",
    "JSON-и пурра метавонад суроғаҳои хусусии шабака ва дигар ҷузъиёти ҳисоботро дар бар гирад. Пеш аз мубодила онро санҷед. Ҳангоми фаъол будани майдони JSON, Ctrl+A ё Command+A танҳо ҳамин JSON-ро интихоб мекунад.",
    "Матни нишон додашудаи JSON интихоб шуд. Барои нусхабардорӣ аз миёнбури одатии худ истифода баред.",
    "Интихоби худкори JSON имконпазир нашуд. Матнро дастӣ интихоб кунед ё аз тугмаи боргирӣ истифода баред."
  ],
  "ru": [
    "Выделить текст JSON",
    "Полный JSON может содержать конфиденциальные сетевые адреса и другие сведения отчёта. Проверьте его перед передачей. Когда область JSON в фокусе, Ctrl+A или Command+A выделяет только этот JSON.",
    "Отображаемый текст JSON выделен. Для копирования используйте обычное сочетание клавиш.",
    "Не удалось выделить JSON автоматически. Выделите текст вручную или воспользуйтесь кнопкой скачивания."
  ],
  "uz-Latn": [
    "JSON matnini belgilash",
    "To‘liq JSON maxfiy tarmoq manzillari va hisobotning boshqa tafsilotlarini o‘z ichiga olishi mumkin. Ulashishdan oldin tekshiring. JSON maydoni faol bo‘lganda Ctrl+A yoki Command+A faqat shu JSON matnini belgilaydi.",
    "Ko‘rsatilgan JSON matni belgilandi. Nusxalash uchun odatdagi klaviatura yorlig‘idan foydalaning.",
    "JSON matnini avtomatik belgilab bo‘lmadi. Matnni qo‘lda belgilang yoki yuklab olish tugmasidan foydalaning."
  ],
  "tr": [
    "JSON metnini seç",
    "Tam JSON, özel ağ adresleri ve diğer rapor ayrıntılarını içerebilir. Paylaşmadan önce gözden geçirin. JSON alanı odaktayken Ctrl+A veya Command+A yalnızca bu JSON’u seçer.",
    "Görüntülenen JSON metni seçildi. Kopyalamak için her zamanki klavye kısayolunuzu kullanın.",
    "JSON otomatik olarak seçilemedi. Metni elle seçin veya indirme düğmesini kullanın."
  ],
  "es": [
    "Seleccionar texto JSON",
    "El JSON completo puede contener direcciones de red privadas y otros datos del informe. Revísalo antes de compartirlo. Cuando esta área JSON tiene el foco, Ctrl+A o Command+A selecciona solo este JSON.",
    "Se ha seleccionado el texto JSON mostrado. Usa tu atajo habitual si quieres copiarlo.",
    "No se pudo seleccionar el JSON automáticamente. Selecciona el texto manualmente o usa el botón de descarga."
  ],
  "fr": [
    "Sélectionner le texte JSON",
    "Le JSON complet peut contenir des adresses réseau privées et d’autres détails du rapport. Relisez-le avant de le partager. Lorsque cette zone JSON est active, Ctrl+A ou Command+A sélectionne uniquement ce JSON.",
    "Le texte JSON affiché est sélectionné. Utilisez votre raccourci habituel pour le copier si vous le souhaitez.",
    "La sélection automatique du JSON a échoué. Sélectionnez le texte manuellement ou utilisez le bouton de téléchargement."
  ],
  "de": [
    "JSON-Text auswählen",
    "Das vollständige JSON kann private Netzwerkadressen und andere Berichtsdetails enthalten. Prüfen Sie es vor dem Teilen. Wenn dieser JSON-Bereich fokussiert ist, wählt Strg+A oder Command+A nur dieses JSON aus.",
    "Der angezeigte JSON-Text ist ausgewählt. Verwenden Sie zum Kopieren Ihr gewohntes Tastenkürzel.",
    "Das JSON konnte nicht automatisch ausgewählt werden. Wählen Sie den Text manuell aus oder verwenden Sie die Download-Schaltfläche."
  ],
  "pt": [
    "Selecionar texto JSON",
    "O JSON completo pode conter endereços de rede privados e outros detalhes do relatório. Revise-o antes de compartilhar. Quando esta área JSON está em foco, Ctrl+A ou Command+A seleciona apenas este JSON.",
    "O texto JSON exibido foi selecionado. Use seu atalho habitual de cópia se quiser copiá-lo.",
    "Não foi possível selecionar o JSON automaticamente. Selecione o texto manualmente ou use o botão de download."
  ],
  "it": [
    "Seleziona il testo JSON",
    "Il JSON completo può contenere indirizzi di rete privati e altri dettagli del rapporto. Controllalo prima di condividerlo. Quando quest’area JSON ha il focus, Ctrl+A o Command+A seleziona solo questo JSON.",
    "Il testo JSON visualizzato è selezionato. Se vuoi copiarlo, usa la scorciatoia di copia abituale.",
    "Impossibile selezionare automaticamente il JSON. Seleziona il testo manualmente o usa il pulsante di download."
  ],
  "id": [
    "Pilih teks JSON",
    "JSON lengkap dapat memuat alamat jaringan privat dan rincian laporan lainnya. Tinjau sebelum membagikannya. Saat area JSON ini aktif, Ctrl+A atau Command+A hanya memilih JSON ini.",
    "Teks JSON yang ditampilkan telah dipilih. Gunakan pintasan salin biasa jika ingin menyalinnya.",
    "JSON tidak dapat dipilih secara otomatis. Pilih teks secara manual atau gunakan tombol unduh."
  ],
  "az": [
    "JSON mətnini seç",
    "Tam JSON-da məxfi şəbəkə ünvanları və hesabatın digər təfərrüatları ola bilər. Paylaşmazdan əvvəl onu yoxlayın. Bu JSON sahəsi aktiv olduqda Ctrl+A və ya Command+A yalnız bu JSON-u seçir.",
    "Göstərilən JSON mətni seçildi. Kopyalamaq istəyirsinizsə, adi klaviatura qısayolunuzdan istifadə edin.",
    "JSON-u avtomatik seçmək mümkün olmadı. Mətni əllə seçin və ya endirmə düyməsindən istifadə edin."
  ],
  "zh": [
    "选择 JSON 文本",
    "完整 JSON 可能包含私有网络地址和其他报告详情。分享前请先检查。此 JSON 区域获得焦点时，Ctrl+A 或 Command+A 只选择此处的 JSON。",
    "已选择显示的 JSON 文本。如需复制，请使用常用的复制快捷键。",
    "无法自动选择 JSON。请手动选择文本或使用下载按钮。"
  ],
  "hi": [
    "JSON टेक्स्ट चुनें",
    "पूरे JSON में निजी नेटवर्क पते और रिपोर्ट के अन्य विवरण हो सकते हैं। साझा करने से पहले इसे जाँचें। JSON क्षेत्र पर फ़ोकस होने पर Ctrl+A या Command+A केवल इसी JSON को चुनता है।",
    "दिखाया गया JSON टेक्स्ट चुना गया है। कॉपी करने के लिए अपना सामान्य शॉर्टकट इस्तेमाल करें।",
    "JSON को अपने आप चुनना संभव नहीं हुआ। टेक्स्ट स्वयं चुनें या डाउनलोड बटन इस्तेमाल करें।"
  ],
  "ja": [
    "JSON テキストを選択",
    "完全な JSON には非公開のネットワークアドレスやレポートのその他の詳細が含まれる場合があります。共有する前に確認してください。この JSON 領域にフォーカスがあるとき、Ctrl+A または Command+A はこの JSON のみを選択します。",
    "表示中の JSON テキストを選択しました。コピーする場合は通常のコピー操作を使ってください。",
    "JSON を自動で選択できませんでした。手動で選択するか、ダウンロードボタンを使用してください。"
  ]
};
  const beforeFullSelection=requests.length;
  let fullSelectionCases=0,fullSelectionAXCases=0,scopedShortcutCases=0,selectionFailureCases=0;
  let selectionDownloads=0;
  const selectionContext=await browser.newContext({serviceWorkers:"block"});
  try{
    await selectionContext.route("**/*",routeFixture);
    const selectionPage=await selectionContext.newPage();
    selectionPage.on("pageerror",error=>errors.push(error.message));
    selectionPage.on("download",()=>selectionDownloads++);
    await selectionPage.addInitScript(()=>{
      window.unexpectedFullSelectionCopyCalls=0;
      Object.defineProperty(navigator,"clipboard",{configurable:true,value:{
        writeText(){window.unexpectedFullSelectionCopyCalls++;return Promise.resolve()}
      }});
      URL.createObjectURL=()=>{throw new Error("synthetic download unavailable")};
    });
    const selectionCdp=await selectionContext.newCDPSession(selectionPage);
    await selectionCdp.send("Accessibility.enable");
    await selectionPage.goto(fixtureOrigin+"/");
    const get=id=>selectionPage.locator("#"+id),raw=get("raw"),details=get("details"),
      select=get("selectReportText"),download=get("downloadReport"),feedback=get("downloadStatus");
    const fixture={host:"selection-fixture.invalid",status:"limited",
      checks:{dns:{addresses:["192.0.2.77","2001:db8::77"]}},findings:[{
        title:"Synthetic report",why:"Fixture only",action:"Review local report"}]};
    await get("target").fill(fixture.host);
    const submitted=waitForFixtureRequest(selectionPage);
    await get("diagnose").press("Enter");await submitted;
    await requests.at(-1).route.fulfill({json:{ok:true,result:fixture}});
    await selectionPage.waitForFunction(()=>document.querySelector("#result").getAttribute("aria-busy")==="false");
    const rawValue=await raw.textContent(),statusOnlyValue=await get("statusOnlyText").inputValue();
    assert.deepEqual(JSON.parse(rawValue),fixture);
    await details.locator("summary").press("Enter");
    const {root}=await selectionCdp.send("DOM.getDocument");
    const {nodeId}=await selectionCdp.send("DOM.querySelector",{nodeId:root.nodeId,selector:"#raw"});
    const selected=()=>selectionPage.evaluate(()=>window.getSelection()?.toString()??"");
    const selectsOnlyRaw=()=>selectionPage.evaluate(()=>{
      const s=window.getSelection(),raw=document.querySelector("#raw");
      return !!s?.rangeCount&&!s.isCollapsed&&raw.contains(s.anchorNode)&&raw.contains(s.focusNode)&&s.toString()===raw.textContent;
    });
    const assertExactSelection=async()=>{
      assert.equal(await selected(),rawValue,"selection contains only exact existing full JSON, not the page");
      assert.equal(await selectsOnlyRaw(),true);
    };
    const waitSelectionEvent=()=>selectionPage.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
    for(const font of [16,32]){
      await selectionCdp.send("Page.setFontSizes",{fontSizes:{standard:font,fixed:font}});
      for(const width of [320,390]){
        await selectionPage.setViewportSize({width,height:900});
        const scheme=width===320?"dark":"light";
        await get("theme").selectOption(scheme);
        for(const forced of [false,true]){
          await selectionPage.emulateMedia({media:"screen",forcedColors:forced?"active":"none",colorScheme:scheme});
          for(const locale of localeCodes){
            const [label,note,selectedMessage,failureMessage]=selectionLabels[locale],pack=packs[locale];
            const labelContext=[locale,font,width,forced?"forced":"normal"].join("/");
            await get("language").selectOption(locale);
            assert.equal(await select.textContent(),label);
            assert.equal(await get("rawSelectionNote").textContent(),note,"full report private-data warning");
            assert.equal(await selectionPage.getByRole("button",{name:label,exact:true}).count(),1);
            assert.equal(await selectionPage.getByRole("region",{name:pack.technical,exact:true}).count(),1);
            assert.equal(await select.getAttribute("aria-describedby"),"rawSelectionNote");
            const layout=await details.evaluate(el=>({
              page:document.documentElement.scrollWidth,rootFont:parseFloat(getComputedStyle(document.documentElement).fontSize),
              clipped:[...el.querySelectorAll("summary,p,button,pre")].filter(n=>n.getClientRects().length&&n.scrollWidth>n.clientWidth).map(n=>n.id),
              buttonHeight:el.querySelector("#selectReportText").getBoundingClientRect().height,
            }));
            assert.equal(layout.page,width,labelContext+" horizontal layout");
            assert.equal(layout.rootFont,font);
            assert.deepEqual(layout.clipped,[],labelContext+" readable label/privacy note/raw");
            assert.ok(layout.buttonHeight>=44);
            await observeControlBoundaries(selectionPage,["downloadReport","selectReportText","clearResult"],labelContext);
            // The existing failed-download guidance must have an immediately reachable keyboard path.
            await download.press("Enter");
            assert.equal(await feedback.textContent(),pack.downloadUnavailable);
            await selectionPage.keyboard.press("Tab");
            assert.equal(await select.evaluate(el=>el===document.activeElement&&el.matches(":focus-visible")),true,labelContext+" manual selection focus");
            await selectionPage.keyboard.press("Enter");
            await selectionPage.waitForFunction(text=>document.querySelector("#downloadStatus").textContent===text,selectedMessage);
            assert.equal(await raw.evaluate(el=>el===document.activeElement&&el.matches(":focus-visible")),true,labelContext+" raw keyboard focus");
            await assertExactSelection();
            const {nodes}=await selectionCdp.send("Accessibility.getPartialAXTree",{nodeId,fetchRelatives:false});
            const ax=nodes.find(item=>!item.ignored);
            assert.equal(ax.role.value,"region");
            assert.equal(ax.name.value,pack.technical);
            assert.equal(ax.description.value,note);
            assert.equal(ax.properties.find(prop=>prop.name==="focusable").value.value,true);
            fullSelectionAXCases++;
            // Native one-region Ctrl/Command+A, not a global key handler or app clipboard write.
            for(const modifier of ["Control","Meta"]){
              await selectionPage.evaluate(()=>window.getSelection()?.removeAllRanges());
              await raw.press(modifier+"+a");
              await assertExactSelection();
              scopedShortcutCases++;
            }
            await selectionPage.keyboard.press("Tab");
            assert.equal(await get("clearResult").evaluate(el=>el===document.activeElement&&el.matches(":focus-visible")),true,"raw region does not trap Tab");
            await get("target").focus();
            await selectionPage.keyboard.press("Control+a");
            assert.deepEqual(await get("target").evaluate(el=>[el.selectionStart,el.selectionEnd]),[0,fixture.host.length],
              "normal input select-all outside the raw region is not intercepted");
            assert.equal(await raw.evaluate(el=>el.dispatchEvent(new KeyboardEvent("keydown",{
              key:"a",code:"KeyA",ctrlKey:true,bubbles:true,cancelable:true
            }))),true,"unfocused raw region cannot intercept even a synthetic shortcut");
            assert.equal(await get("target").evaluate(el=>el===document.activeElement),true);
            if(font===16&&width===320&&!forced){
              await selectionPage.evaluate(()=>{
                window.fixtureCreateRange=document.createRange;
                document.createRange=()=>{throw new Error("synthetic selection unavailable")};
              });
              try{
                await select.press("Enter");
                assert.equal(await feedback.textContent(),failureMessage);
              }finally{
                await selectionPage.evaluate(()=>{document.createRange=window.fixtureCreateRange;delete window.fixtureCreateRange});
              }
              selectionFailureCases++;
            }
            assert.equal(await raw.textContent(),rawValue,"selection never changes the completed JSON");
            assert.equal(await get("statusOnlyText").inputValue(),statusOnlyValue,"status-only summary stays separate");
            assert.equal(await selectionPage.evaluate(()=>window.unexpectedFullSelectionCopyCalls),0,"selection never writes clipboard");
            fullSelectionCases++;
          }
        }
      }
    }
    // Closing or replacing a report removes only a selection contained in that raw region.
    await select.press("Enter");await assertExactSelection();
    await details.locator("summary").press("Enter");await waitSelectionEvent();
    assert.equal(await details.evaluate(el=>el.open),false);
    assert.equal(await selectsOnlyRaw(),false,"no old selected JSON in a collapsed disclosure");
    await details.locator("summary").press("Enter");
    const outside=await selectionPage.evaluate(()=>{
      const range=document.createRange(),heading=document.querySelector(".hero h1"),s=window.getSelection();
      range.selectNodeContents(heading);s.removeAllRanges();s.addRange(range);return s.toString();
    });
    assert.ok(outside);
    await details.evaluate(el=>{el.open=false});await waitSelectionEvent();
    assert.equal(await selected(),outside,"closing raw details preserves an unrelated selection");
    await details.locator("summary").press("Enter");
    await select.press("Enter");await assertExactSelection();
    const retry=waitForFixtureRequest(selectionPage);
    await get("diagnose").press("Enter");await retry;
    assert.equal(await raw.textContent(),"");
    assert.equal(await details.isHidden(),true);
    assert.equal(await selectsOnlyRaw(),false,"new pending report removes only old raw selection");
    await requests.at(-1).route.fulfill({json:{ok:true,result:fixture}});
    await selectionPage.waitForFunction(()=>document.querySelector("#result").getAttribute("aria-busy")==="false");
    const outsideBeforeClear=await selectionPage.evaluate(()=>{
      const range=document.createRange(),heading=document.querySelector(".hero h1"),s=window.getSelection();
      range.selectNodeContents(heading);s.removeAllRanges();s.addRange(range);return s.toString();
    });
    await get("clearResult").evaluate(el=>el.click());await waitSelectionEvent();
    assert.equal(await selected(),outsideBeforeClear,"clearing the report preserves an unrelated selection");
    assert.equal(await raw.textContent(),"");
    assert.equal(await get("diagnose").evaluate(el=>el===document.activeElement),true);
    assert.equal(await selectionPage.evaluate(()=>window.unexpectedFullSelectionCopyCalls),0);
  }finally{
    await selectionContext.close();
  }
  assert.equal(fullSelectionCases,120);
  assert.equal(fullSelectionAXCases,120);
  assert.equal(scopedShortcutCases,240);
  assert.equal(selectionFailureCases,15);
  assert.equal(selectionDownloads,0,"selecting the existing full report creates no files");
  assert.equal(requests.length,beforeFullSelection+2,"only two explicit intercepted fixture reports");
  console.log(`Full JSON keyboard fallback: ${fullSelectionCases}/120 accessible layouts, ${fullSelectionAXCases} named warning/region AX checks, ${scopedShortcutCases} exact scoped Ctrl/Command+A selections, ${selectionFailureCases} localized selection failures; no new copy, export, or request.`);
  const storageOrigin = "http://netscope-storage.invalid";
  let storageCases = 0;
  for (const mode of ["blocked", "quota", "normal"]) {
    const storageRequests = [];
    const storagePage = await context.newPage();
    await storagePage.addInitScript(mode => {
      if (mode === "blocked") {
        Object.defineProperty(window, "localStorage", {get() {
          throw new DOMException("Storage access denied", "SecurityError");
        }});
      } else if (mode === "quota") {
        localStorage.setItem("netscope-language", "ru");
        Storage.prototype.setItem = () => { throw new DOMException("Storage full", "QuotaExceededError"); };
      } else if (!sessionStorage.getItem("storage-test-started")) {
        localStorage.removeItem("netscope-language");
        sessionStorage.setItem("storage-test-started", "true");
      }
    }, mode);
    await storagePage.route("**/*", async route => {
      const req = route.request();
      if (req.url() === storageOrigin + "/" && req.method() === "GET") {
        await route.fulfill({contentType: "text/html; charset=utf-8", body: html});
      } else if (req.url() === storageOrigin + "/api/run" && req.method() === "POST") {
        storageRequests.push(req.postDataJSON());
        await route.fulfill({json:{ok:true,result:{status:"healthy",checks:{},findings:[]}}});
      } else {
        unexpected.push(req.url());
        await route.abort();
      }
    });
    storagePage.on("pageerror", error => errors.push(error.message));
    await storagePage.goto(storageOrigin + "/");
    const initial = mode === "quota" ? "ru" : "tg";
    assert.equal(await storagePage.locator("html").getAttribute("lang"), initial, mode + " initial language");
    assert.equal(await storagePage.locator("#diagnose").textContent(), uiWords[initial].button);
    assert.equal(await storagePage.title(), pageTitles[initial], "initial title follows saved or default language");
    await expectTheme(storagePage,"dark","dark");
    await storagePage.locator("#theme").selectOption("light");
    await expectTheme(storagePage,"light","light");
    await storagePage.locator("#language").selectOption("en");
    assert.equal(await storagePage.locator("html").getAttribute("lang"), "en", mode + " language switch");
    assert.equal(await storagePage.locator("#diagnose").textContent(), uiWords.en.button);
    assert.deepEqual(storageRequests, [], "language selection never starts a diagnosis");
    await storagePage.locator("#target").fill("storage.example.invalid");
    await storagePage.locator("#diagnose").click();
    await storagePage.getByRole("heading", {name: uiWords.en.healthy, exact:true}).waitFor();
    assert.deepEqual(storageRequests, [{action:"diagnose",host:"storage.example.invalid",lang:"en"}]);
    await storagePage.reload();
    assert.equal(await storagePage.locator("html").getAttribute("lang"),
      mode === "normal" ? "en" : initial, mode + " reload language");
    assert.equal(await storagePage.title(), pageTitles[mode === "normal" ? "en" : initial],
      "reloaded title follows saved or default language");
    await expectTheme(storagePage,mode === "normal" ? "light" : "dark",mode === "normal" ? "light" : "dark");
    assert.equal(storageRequests.length, 1, "reload never starts a diagnosis");
    await storagePage.close();
    storageCases += 1;
  }
  assert.equal(storageCases, 3);
  await context.close();
  assert.deepEqual(errors, [], "no page errors");
  assert.deepEqual(unexpected, [], "no external requests (all unrecognized requests are blocked)");
  assert.equal(pingCases, 99);
  assert.equal(languageCases, 9);
  assert.equal(badgeCases, 45);
  assert.equal(pendingLanguageCases, 18);
  assert.equal(completedLanguageCases, 18);
  assert.equal(findingLanguageCases, 18);
  assert.equal(emptyHostCases, 18);
  assert.equal(pendingFocusCases, 9);
  assert.equal(targetCases, 54);
  assert.equal(serviceErrorCases, 45);
  assert.equal(resultPlacementCases, 18);
  assert.equal(addressLabelCases, 9);
  assert.equal(compositionCases, 18);
  assert.equal(documentTitleCases, 18);
  assert.equal(forcedColorCases, 2);
  assert.equal(printCases,2);
  assert.equal(largeTextCases,3);
  assert.equal(visibleFocusCases,26);
  assert.equal(expandedLocaleCases,12);
  assert.equal(requests.length, 274, "only explicit diagnoses issue requests");
  // Existing layout matrices exercise all 15 languages, normal and enlarged
  // text, both schemes, native forced colors, and both preview fitting paths.
  const normalBoundaries=controlBoundaryObservations.filter(item=>!item.forced);
  const forcedBoundaries=controlBoundaryObservations.filter(item=>item.forced);
  assert.equal(normalBoundaries.length,1500);
  assert.equal(forcedBoundaries.length,1500);
  const weakest=(items,scheme)=>Math.min(...items.filter(item=>item.scheme===scheme).map(item=>item.ratio));
  const lowContrast=controlBoundaryObservations.filter(item=>item.ratio<3);
  assert.equal(lowContrast.length,0,
    "visible control boundaries below 3:1: "+JSON.stringify(lowContrast.slice(0,5)));
  console.log(`Control boundaries: ${normalBoundaries.length} normal + ${forcedBoundaries.length} simulated forced-color observations; minimum contrast dark ${weakest(normalBoundaries,"dark").toFixed(3)}:1, light ${weakest(normalBoundaries,"light").toFixed(3)}:1, forced dark ${weakest(forcedBoundaries,"dark").toFixed(3)}:1 and light ${weakest(forcedBoundaries,"light").toFixed(3)}:1. Visible form and result controls only; no palette overrides or extra requests.`);
  console.log(`NetScope browser verification: ${cases}/9 lifecycle, ${pingCases}/99 ping states, ${languageCases}/9 localized combobox names, ${badgeCases}/45 status badges, ${pendingLanguageCases}/18 in-flight and ${completedLanguageCases}/18 completed language changes, ${findingLanguageCases}/18 mixed-language findings, ${emptyHostCases}/18 accessible blank-address states, ${pendingFocusCases}/9 pending keyboard focus states, ${targetCases}/54 diagnosis-target and draft captions, ${serviceErrorCases}/45 localized service errors, ${resultPlacementCases}/18 nearby visible result placements, ${addressLabelCases}/9 persistent address labels, ${compositionCases}/18 composition key states, ${storageCases}/3 language storage states, ${mobileCases.length}/3 mobile address entries and disclosure controls, ${documentTitleCases}/18 localized document names, ${forcedColorCases}/2 high-contrast control states, ${printCases}/2 printable report states, ${largeTextCases}/3 large-text reflow states, ${visibleFocusCases}/26 visible keyboard focus states, ${expandedLocaleCases}/12 extra interface locales, no external requests.`);
} finally {
  await browser.close();
}
