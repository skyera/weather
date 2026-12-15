"""Tests that outside text cannot become markup or script links.

Run with: python3 -m unittest discover -s tests
"""
import json
import re
import shutil
import subprocess
import unittest
from unittest import mock

import requests

from support import REPO_DIR, load_temporary_app

PAGE = REPO_DIR / "templates" / "index.html"
HARNESS = REPO_DIR / "tests" / "render_harness.js"
FILLED_ELEMENTS = (
    "bible-verse-box", "quote-box", "word-card", "news-list-top",
    "news-list-ai", "news-list-hn", "holidays-list", "system-list",
    "algo-meta", "shortcut-keys", "history-events", "history-births",
    "history-deaths",
)


class RenderTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node is not installed")
    def test_render_functions_escape_hostile_text(self):
        result = subprocess.run(
            ["node", str(HARNESS), str(PAGE)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            universal_newlines=True, encoding="utf-8", timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        written = json.loads(result.stdout)

        for element_id in FILLED_ELEMENTS:
            with self.subTest(element_id):
                self.assertNotIn("<img src=x", written[element_id])
                self.assertIn("&lt;img src=x", written[element_id])

    def test_every_markup_template_escapes_its_values(self):
        page = PAGE.read_text(encoding="utf-8")

        for match in re.finditer(r"(html)?`([^`]*)`", page):
            tag, body = match.groups()
            if "<" in body and "${" in body:
                self.assertEqual(tag, "html", body.strip()[:60])


class LinkTest(unittest.TestCase):
    def setUp(self):
        self.app = load_temporary_app(self)

    def test_only_web_links_are_kept(self):
        for url in ("http://a.example/x", "HTTPS://a.example/x"):
            self.assertEqual(self.app.keep_web_link(url), url)

        for url in ("javascript:alert(1)", " javascript:alert(1)",
                    "data:text/html,x", "", None):
            self.assertEqual(self.app.keep_web_link(url), "#", url)

    def test_news_sources_drop_script_links(self):
        feed = (b"<rss><channel><item><title>t</title>"
                b"<link>javascript:alert(1)</link>"
                b"<pubDate>d</pubDate></item></channel></rss>")

        def fake_get(url, **kwargs):
            body = [1] if "topstories" in url else {
                "title": "t", "url": "javascript:alert(1)"
            }
            return mock.Mock(status_code=200, content=feed,
                             json=lambda: body)

        with mock.patch.object(requests, "get", side_effect=fake_get):
            for read in (self.app.get_news, self.app.get_ai_news,
                         self.app.get_hacker_news):
                self.assertEqual(read()[0]["link"], "#", read.__name__)


if __name__ == "__main__":
    unittest.main()
