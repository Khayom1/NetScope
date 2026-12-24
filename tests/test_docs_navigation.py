"""Offline checks for maintained documentation links and README language boundaries.

This intentionally checks the project's current inline Markdown/HTML link
style, rather than crawling the web or attempting to detect natural languages.
"""

import os
import re
import tempfile
import unittest
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


REPO = Path(__file__).resolve().parents[1]
ROOT_DOCUMENTS = ("README.md", "TESTING.md", "SECURITY.md", "CONTRIBUTING.md")
# The English labels, command locale, semantic Web tag and diagnosis prose
# scope are independent; do not conflate an installation translation with all
# diagnostic explanations.
LANGUAGES = (
    ("English", "en", "en", "English", "English"),
    ("Tajik", "tg", "tg", "Tajik", "Tajik"),
    ("Russian", "ru", "ru", "Russian", "Russian"),
    ("Uzbek (Latin script)", "uz", "uz-Latn", "Uzbek", "English fallback"),
    ("Turkish", "tr", "tr", "Turkish", "English fallback"),
    ("Spanish", "es", "es", "Spanish", "English fallback"),
    ("French", "fr", "fr", "French", "English fallback"),
    ("German", "de", "de", "German", "English fallback"),
    ("Portuguese", "pt", "pt", "Portuguese", "English fallback"),
    ("Italian", "it", "it", "Italian", "English fallback"),
    ("Indonesian", "id", "id", "Indonesian", "English fallback"),
    ("Azerbaijani (Latin script)", "az", "az", "Azerbaijani", "English fallback"),
    ("Simplified Chinese", "zh", "zh-Hans", "Simplified Chinese", "English fallback"),
    ("Hindi", "hi", "hi", "Hindi", "English fallback"),
    ("Japanese", "ja", "ja", "Japanese", "English fallback"),
)


def visible_markdown(text):
    """Ignore fenced code samples, which are not rendered link targets."""
    result = []
    fence = None
    for line in text.splitlines():
        marker = re.match(r"^\s*(`{3,}|~{3,})(.*)$", line)
        if fence:
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence) and not marker[2].strip():
                fence = None
            result.append("")
        elif marker:
            fence = marker[1]
            result.append("")
        else:
            result.append(line)
    return "\n".join(result)


class DocumentationHTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.references = []
        self.anchors = set()

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if value is None:
                continue
            if name in ("href", "src"):
                self.references.append(value)
            elif name == "id" or (tag == "a" and name == "name"):
                self.anchors.add(value)


# Inline links/images, including bracketed paths with spaces and optional
# quoted titles. Nested badge links expose both image and outer link targets.
INLINE_TARGET = re.compile(r"\]\(\s*(?:<([^>\n]+)>|([^\s)]+))(?:\s+[\"'][^\n]*?[\"'])?\s*\)")


def references(text):
    visible = visible_markdown(text)
    markdown_targets = [match[1] or match[2] for match in INLINE_TARGET.finditer(visible)]
    html = DocumentationHTML()
    html.feed(visible)
    return markdown_targets + html.references


def markdown_anchors(text):
    visible = visible_markdown(text)
    html = DocumentationHTML()
    html.feed(visible)
    result = html.anchors.copy()
    counts = Counter()
    for heading in re.findall(r"^ {0,3}#{1,6}\s+(.+?)\s*#*\s*$", visible, re.MULTILINE):
        # Current docs use GitHub-style ATX headings. Retain Unicode letters,
        # numbers, spaces and hyphens/underscores; drop Markdown punctuation.
        heading = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", heading)
        slug = re.sub(r"[^\w\s-]", "", heading.lower()).replace(" ", "-")
        suffix = counts[slug]
        counts[slug] += 1
        anchor = slug if not suffix else f"{slug}-{suffix}"
        while anchor in result:
            suffix += 1
            anchor = f"{slug}-{suffix}"
        result.add(anchor)
    return result


def check_reference(repo, source, destination, anchor_cache):
    """Return (is_local, error). External URLs are never fetched or resolved."""
    try:
        address = urlsplit(destination)
    except ValueError:
        return True, "malformed reference"
    if address.scheme == "file":
        return True, "file URLs are not repository-relative"
    if address.scheme or address.netloc:
        return False, None
    path = unquote(address.path)
    if not path:
        target = source
    else:
        target = (source.parent / path).resolve()
    try:
        target.relative_to(repo)
    except ValueError:
        return True, "reference escapes the repository"
    if path.startswith("/") or not (target.is_file() or target.is_dir()):
        return True, "missing or non-relative local target"
    fragment = unquote(address.fragment)
    if fragment and target.suffix.lower() in (".md", ".html"):
        if target not in anchor_cache:
            content = target.read_text(encoding="utf-8")
            if target.suffix.lower() == ".md":
                anchor_cache[target] = markdown_anchors(content)
            else:
                html = DocumentationHTML()
                html.feed(content)
                anchor_cache[target] = html.anchors
        if fragment not in anchor_cache[target]:
            return True, "missing local anchor"
    return True, None


def guide_destination(locale):
    return "INSTALL.txt" if locale == "en" else f"docs/quick-start-languages.md#{locale}"


class DocsNavigationTests(unittest.TestCase):
    def test_maintained_docs_reference_existing_local_assets_and_anchors(self):
        sources = [REPO / name for name in ROOT_DOCUMENTS]
        sources.extend(sorted((REPO / "docs").glob("*.md")))
        self.assertIn(REPO / "docs/quick-start-languages.md", sources)
        self.assertIn(REPO / "docs/status-sharing.md", sources)
        local_count = 0
        cache = {}
        for source in sources:
            self.assertTrue(source.is_file(), source)
            text = source.read_text(encoding="utf-8")
            self.assertNotIn("\ufffd", text, source)
            for destination in references(text):
                with self.subTest(source=source.relative_to(REPO), destination=destination):
                    is_local, error = check_reference(REPO, source, destination, cache)
                    local_count += int(is_local)
                    self.assertIsNone(error, error)
        # Guard against silently parsing no links, but permit intentional
        # documentation restructuring and additional local assets.
        self.assertGreaterEqual(local_count, 60)

    def test_readme_english_language_navigation_matches_actual_product_scope(self):
        expected = os.environ.get("NETSCOPE_DOCS_EXPECT_ENGLISH_README", "1")
        self.assertIn(expected, ("0", "1"))
        readme = (REPO / "README.md").read_text(encoding="utf-8")
        # In legacy source, the same destinations exist with native-language
        # link labels. The explicit baseline is evidence of the missing English
        # root requirement, not a silent success for the new README.
        non_ascii_words = [char for char in readme if char.isalpha() and not char.isascii()]
        if expected == "0":
            self.assertTrue(non_ascii_words, "the explicit old baseline must contain native labels")
            for target in (guide_destination(locale) for _, locale, _, _, _ in LANGUAGES):
                self.assertIn(target, references(readme))
            self.assertIn("[Тоҷикӣ](docs/quick-start-languages.md#tg)", readme)
            self.assertIn("[简体中文](docs/quick-start-languages.md#zh)", readme)
            return

        # This is a narrow regression for accidental native-script or
        # accent-bearing localized copy, not a claim to detect every language.
        self.assertFalse(non_ascii_words, "localized text belongs in docs, not the English README")
        self.assertNotRegex(readme, r"--(?:locale|lang)(?:=|\s+)(?!en\b)(?:tg|ru|uz|tr|es|fr|de|pt|it|id|az|zh|hi|ja)\b")
        header = "| Language | CLI locale | Web language tag | Installation guide | Diagnosis explanations |"
        self.assertIn(header, readme)
        after_header = readme.split(header, 1)[1].strip().splitlines()
        self.assertTrue(after_header[0].startswith("| ---"))
        rows = []
        for line in after_header[1:]:
            if not line.startswith("|"):
                break
            rows.append(tuple(cell.strip() for cell in line.strip("|").split("|")))
        expected_rows = [
            (name, f"`{locale}`", f"`{web_tag}`",
             f"[{label}]({guide_destination(locale)})", diagnosis)
            for name, locale, web_tag, label, diagnosis in LANGUAGES
        ]
        self.assertEqual(rows, expected_rows)
        # An English-language landing page must use its actual English visual
        # asset and retain existing translated guides as separate documents.
        self.assertIn("assets/netscope-mobile-interface-en.jpg", references(readme))
        self.assertTrue((REPO / "assets/netscope-mobile-interface-en.jpg").is_file())

    def test_link_checker_detects_missing_path_anchor_and_external_escape(self):
        # No real site, network or external filesystem path is touched.
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory).resolve()
            docs = repo / "docs"
            docs.mkdir()
            source = repo / "README.md"
            target = docs / "Local guide.md"
            target.write_text("# Guide\n## Repeat\n## Repeat\n<a id=\"manual\"></a>\n", encoding="utf-8")
            (docs / "sample.svg").write_text("<svg/>", encoding="utf-8")
            source.write_text(
                "# Root\n"
                "[guide](<docs/Local guide.md#guide>) [repeat](docs/Local%20guide.md#repeat-1)\n"
                '<a href="docs/Local%20guide.md#manual">Manual</a> <img src="docs/sample.svg">\n'
                "[missing](docs/no-file.md) [anchor](docs/Local%20guide.md#absent)\n"
                "[outside](../elsewhere.md) [web](https://example.invalid/no-fetch)\n"
                "```sh\n[not-a-link](missing-example.md)\n```\n",
                encoding="utf-8",
            )
            targets = references(source.read_text(encoding="utf-8"))
            self.assertEqual(len(targets), 8)
            answers = {dest: check_reference(repo, source, dest, {}) for dest in targets}
            for dest in (
                "docs/Local guide.md#guide", "docs/Local%20guide.md#repeat-1",
                "docs/Local%20guide.md#manual", "docs/sample.svg",
            ):
                self.assertEqual(answers[dest], (True, None))
            self.assertEqual(answers["docs/no-file.md"], (True, "missing or non-relative local target"))
            self.assertEqual(answers["docs/Local%20guide.md#absent"], (True, "missing local anchor"))
            self.assertEqual(answers["../elsewhere.md"], (True, "reference escapes the repository"))
            self.assertEqual(answers["https://example.invalid/no-fetch"], (False, None))
            self.assertNotIn("missing-example.md", targets)


if __name__ == "__main__":
    unittest.main()
