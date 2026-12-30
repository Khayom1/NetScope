"""Static accessibility relationships in the shipped offline Web UI.

These checks do not execute JavaScript or establish rendered accessibility.
"""

import unittest
import shutil
import subprocess
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path


class WebMarkup(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.nodes = []
        self.stack = []

    def handle_starttag(self, tag, attrs):
        node = {"tag": tag, "attrs": dict(attrs), "text": []}
        self.nodes.append(node)
        if tag not in {"area", "base", "br", "col", "embed", "hr", "img", "input",
                       "link", "meta", "param", "source", "track", "wbr"}:
            self.stack.append(node)

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index]["tag"] == tag:
                del self.stack[index:]
                break

    def handle_data(self, data):
        if any(node["attrs"].get("aria-hidden") == "true" for node in self.stack):
            return
        for node in self.stack:
            node["text"].append(data)


class StaticWebAccessibilityTests(unittest.TestCase):
    def setUp(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        markup = WebMarkup()
        markup.feed(page.read_text(encoding="utf-8"))
        self.nodes = markup.nodes
        self.ids = {node["attrs"]["id"]: node for node in self.nodes if "id" in node["attrs"]}

    def test_print_keeps_open_technical_report_privacy_warning(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        html = page.read_text(encoding="utf-8")
        rules = html.split("@media print{", 1)[1].split("</style>", 1)[0]
        hidden = next(line.split("{", 1)[0].strip().split(",")
                      for line in rules.splitlines() if "display:none!important" in line)
        self.assertIn("#rawSelectionNote", hidden)
        self.assertIn(".download-report", hidden)
        self.assertIn("#statusOnly", hidden)
        self.assertNotIn("#downloadNote", hidden)
        self.assertNotIn(".download-note", hidden)
        self.assertIn("#details[open]:not([hidden]) #downloadNote{display:block", rules)
        self.assertIn("network addresses", "".join(self.ids["downloadNote"]["text"]))
        self.assertEqual(self.ids["downloadReport"]["attrs"]["aria-describedby"], "downloadNote")
        self.assertIn("hidden", self.ids["details"]["attrs"])

    def test_technical_report_and_check_labels_use_readable_relative_text_sizes(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        css = page.read_text(encoding="utf-8").split("<style>", 1)[1].split("</style>", 1)[0]
        screen, printing = css.split("@media print{", 1)
        self.assertRegex(screen, r"\.check dt\{[^}]*font-size:0\.8125rem")
        self.assertRegex(screen, r"\.check dd\{[^}]*font-size:0\.9375rem")
        # The full JSON remains a wrapping, focusable region instead of a
        # tiny fixed-width panel; the print-specific scale remains separate.
        self.assertRegex(screen, r"\.raw\{[^}]*white-space:pre-wrap;overflow-wrap:anywhere;[^}]*font:\.875rem/1\.55")
        self.assertIn(".raw{font-size:10pt}", printing)
        self.assertEqual(self.ids["raw"]["attrs"]["tabindex"], "0")

    def test_finding_explanations_and_actions_are_readable_without_zoom(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        css = page.read_text(encoding="utf-8").split("<style>", 1)[1].split("</style>", 1)[0]
        screen, printing = css.split("@media print{", 1)
        self.assertRegex(screen, r"\.finding h3\{[^}]*font-size:1rem;line-height:1\.4")
        self.assertRegex(screen, r"\.finding p\{[^}]*font-size:0\.875rem;line-height:1\.6")
        self.assertIn(".findings{display:grid;gap:10px;overflow-wrap:anywhere}", screen)
        self.assertIn(".finding h3{font-size:11pt}", printing)
        self.assertIn(".finding p{font-size:10pt;line-height:1.5}", printing)
        self.assertIn(".check,.finding{break-inside:avoid}", printing)

    def test_long_translated_action_labels_can_wrap_inside_narrow_layout(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        css = page.read_text(encoding="utf-8").split("<style>", 1)[1].split("</style>", 1)[0]
        screen = css.split("@media print{", 1)[0]
        self.assertIn(".hostrow button{min-inline-size:0;max-inline-size:100%;min-block-size:44px;white-space:normal;overflow-wrap:anywhere}", screen)
        self.assertIn(".clear-result,.download-report,.select-report{min-inline-size:0;max-inline-size:100%;white-space:normal;overflow-wrap:anywhere}", screen)
        self.assertIn(".status-only-actions button{min-inline-size:0;max-width:100%;white-space:normal;overflow-wrap:anywhere}", screen)
        self.assertRegex(screen, r"\.clear-result,\.download-report,\.select-report,#statusOnly button\{[^}]*min-block-size:44px")

    def test_pending_primary_action_uses_full_contrast_in_both_palettes(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        css = page.read_text(encoding="utf-8").split("<style>", 1)[1].split("</style>", 1)[0]
        rule = '.primary[aria-disabled="true"],.primary:disabled{opacity:1;background:var(--bg);color:var(--text);box-shadow:inset 0 0 0 1px var(--control-line)}'
        self.assertIn(rule, css)
        self.assertGreater(css.index(rule), css.index('[data-theme="light"] :is(.logo,.primary)'))
        self.assertIn('background:Canvas;color:CanvasText;opacity:1;box-shadow:none', css)

    def test_static_ids_and_accessible_relationships_resolve_once(self):
        ids = Counter(node["attrs"]["id"] for node in self.nodes if "id" in node["attrs"])
        self.assertTrue(ids)
        self.assertTrue(all(count == 1 for count in ids.values()))
        for node in self.nodes:
            attrs = node["attrs"]
            for key in ("aria-labelledby", "aria-describedby", "aria-controls"):
                if key in attrs:
                    self.assertTrue(attrs[key].split(), key)
                    for ref in attrs[key].split():
                        self.assertIn(ref, self.ids, (node["tag"], key, ref))
            if node["tag"] == "label" and "for" in attrs:
                self.assertIn(attrs["for"], self.ids)
                self.assertIn(self.ids[attrs["for"]]["tag"], {"input", "select", "textarea"})

    def test_initial_inputs_and_buttons_have_visible_accessible_names(self):
        labels = {node["attrs"]["for"]: "".join(node["text"]).strip()
                  for node in self.nodes if node["tag"] == "label" and "for" in node["attrs"]}
        for node in self.nodes:
            attrs = node["attrs"]
            if node["tag"] in {"input", "select", "textarea"}:
                self.assertTrue(labels.get(attrs.get("id", "")), attrs)
            elif node["tag"] == "button":
                self.assertTrue("".join(node["text"]).strip(), attrs)
        self.assertEqual(self.ids["targetError"]["attrs"]["role"], "alert")
        self.assertEqual(self.ids["diagnosisStatus"]["attrs"]["role"], "status")
        self.assertEqual(self.ids["raw"]["attrs"]["aria-labelledby"], "technicalSummary")
        self.assertEqual(self.ids["raw"]["attrs"]["tabindex"], "0")

    def test_uninitialized_document_has_honest_language_and_no_script_guidance(self):
        document = next(node for node in self.nodes if node["tag"] == "html")
        selected = [node for node in self.nodes
                    if node["tag"] == "option" and "selected" in node["attrs"]
                    and node["attrs"].get("lang") == "en"]
        # JSON format is also selected and declared English. The language
        # selector itself must agree with the untranslated initial document.
        self.assertEqual(document["attrs"]["lang"], "en")
        self.assertEqual([node["attrs"]["value"] for node in selected], ["en", "json"])
        language_options = [node for node in self.nodes if node["tag"] == "option"
                            and node["attrs"].get("value") in
                            {"tg", "ru", "en", "uz-Latn", "tr", "es", "fr", "de",
                             "pt", "it", "id", "az", "zh", "hi", "ja"}]
        self.assertEqual(len(language_options), 15)
        for option in language_options:
            code = option["attrs"]["value"]
            self.assertEqual(option["attrs"]["lang"], {"zh": "zh-Hans", "az": "az-Latn"}.get(code, code))
        notice = next(node for node in self.nodes if node["tag"] == "noscript")
        wording = "".join(notice["text"])
        self.assertIn("JavaScript is required", wording)
        self.assertIn("NetScope command line", wording)
        self.assertIn("No diagnosis can start", wording)

    @unittest.skipUnless(shutil.which("node"), "Node needed for isolated language tag check")
    def test_script_specific_tags_preserve_the_existing_locale_keys(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r"""
const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict");
const html=fs.readFileSync(process.argv[1],"utf8");
const start=html.indexOf("const interfaceLanguageTag=");
const end=html.indexOf("let lang=",start);
assert.ok(start>=0&&end>start);
const ctx={};vm.createContext(ctx);
vm.runInContext(html.slice(start,end)+"\nthis.tag=interfaceLanguageTag;",ctx);
for(const code of ["en","tg","ru","uz-Latn","tr","es","fr","de","pt","it","id","az","zh","hi","ja"]){
 const expected=({az:"az-Latn",zh:"zh-Hans"})[code]||code;
 assert.equal(ctx.tag(code),expected,code);
}
assert.ok(html.includes("document.documentElement.lang=interfaceLanguageTag(lang)"));
assert.ok(html.includes('previewLanguage=isText?interfaceLanguageTag(lang):"en"'));
assert.ok(html.includes('value="az" lang="az-Latn"'));
"""
        result = subprocess.run([shutil.which("node"), "-e", script, str(page)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
