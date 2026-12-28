"""Static accessibility relationships in the shipped offline Web UI.

These checks do not execute JavaScript or establish rendered accessibility.
"""

import unittest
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
            self.assertEqual(option["attrs"]["lang"], "zh-Hans" if code == "zh" else code)
        notice = next(node for node in self.nodes if node["tag"] == "noscript")
        wording = "".join(notice["text"])
        self.assertIn("JavaScript is required", wording)
        self.assertIn("NetScope command line", wording)
        self.assertIn("No diagnosis can start", wording)
