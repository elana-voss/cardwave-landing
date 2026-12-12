"""Tests of build.py: the language pages it writes, their structured data, the sitemap and the guide's page (that one
on a fixture folder, never the site's own files).

    python -m unittest discover -s tools/tests
"""

import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import build  # noqa: E402


def page(code):
    template = (build.ROOT / "src" / "index.template.html").read_text(encoding="utf-8")
    hl, locale = next((hl, locale) for c, hl, locale, _ in build.LANGS if c == code)
    return build.render(template, code, hl, locale, build.read_texts(code))


def structured(text):
    return [json.loads(m) for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S)]


class Build(unittest.TestCase):
    def test_a_section_without_heading_and_text_is_left_out(self):
        self.assertNotIn("<h2></h2>", page("en"))
        self.assertIn('<a href="/providers.html">', page("de").split("<h2>Unterstützte Anbieter</h2>")[1])

    def test_home_pages_name_the_organization_and_the_site(self):
        [data] = structured(page("ja"))
        types = {item["@type"]: item for item in data["@graph"]}
        self.assertEqual(types["Organization"]["logo"], "https://cardwave.cc/logo_icon.png")
        self.assertEqual(types["WebSite"]["name"], "Cardwave")

    def test_articles_carry_their_headline_and_publisher(self):
        [data] = structured(build.article_schema("ccv4.html"))
        self.assertEqual(data["@type"], "Article")
        self.assertEqual(data["headline"], "CCV4, a new character card format — Cardwave")
        self.assertEqual(data["publisher"]["name"], "Cardwave")

    def test_every_page_in_the_sitemap_has_its_day(self):
        original = build.lastmod
        build.lastmod = lambda name: "2026-11-13"
        try:
            sitemap = build.sitemap()
        finally:
            build.lastmod = original
        self.assertEqual(sitemap.count("<lastmod>2026-11-13</lastmod>"), sitemap.count("<url>"))


class GuidePage(unittest.TestCase):
    """build.guide_page() on a fixture site: style.css and, unless a test removes it, src/card-writing-guide.html."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        root = Path(self.folder.name)
        (root / "src").mkdir()
        (root / "style.css").write_text("body { margin: 0; }\n", encoding="utf-8")
        self.fragment = root / "src" / "card-writing-guide.html"
        self.fragment.write_bytes(b'  <p class="page-title"><strong>Writing character cards</strong></p>\n  <h2>1. First</h2>\n')
        self.original, build.ROOT = build.ROOT, root

    def tearDown(self):
        build.ROOT = self.original
        self.folder.cleanup()

    def test_the_fragment_gets_the_sites_head_header_footer_and_article_data(self):
        text = build.guide_page()
        self.assertIn("<title>How to write a character card</title>", text)
        self.assertIn('<link rel="canonical" href="https://cardwave.cc/card-writing-guide.html" />', text)
        self.assertIn('\n<body>\n', text)
        self.assertIn('  <meta name="twitter:title" content="How to write a character card" />\n'
                      '  <meta name="twitter:description" content="How to write a character card for AI roleplay', text)
        self.assertIn('<meta name="twitter:image" content="https://cardwave.cc/landing_desktop.jpg" />', text)
        self.assertIn('<header>\n    <h1><a href="/"><img src="/logo_icon.png" alt="" /> Cardwave</a></h1>\n'
                      + build.SOCIAL + '  </header>\n\n  <p class="page-title"><strong>Writing character cards</strong></p>\n  <h2>1. First</h2>\n\n  <hr />', text)
        self.assertTrue(text.endswith('<footer>Cardwave © 2026. <a href="/">Home</a></footer>\n\n</body>\n\n</html>\n'))
        [data] = structured(text)
        self.assertEqual((data["@type"], data["headline"], data["datePublished"]),
                         ("Article", "How to write a character card", build.ARTICLES["card-writing-guide.html"]))

    def test_every_run_and_either_line_end_give_the_same_bytes(self):
        first = build.guide_page()
        self.assertEqual(build.guide_page(), first)
        self.fragment.write_bytes(self.fragment.read_bytes().replace(b"\n", b"\r\n"))
        self.assertEqual(build.guide_page(), first)

    def test_a_missing_fragment_stops_the_build_naming_it_before_any_page_is_written(self):
        self.fragment.unlink()
        before = sorted(p.name for p in build.ROOT.rglob("*"))
        with mock.patch.object(sys, "argv", ["build.py"]), self.assertRaises(SystemExit) as stop:
            build.main()
        self.assertIn("src/card-writing-guide.html", str(stop.exception.code))
        self.assertEqual(sorted(p.name for p in build.ROOT.rglob("*")), before)


if __name__ == "__main__":
    unittest.main()
