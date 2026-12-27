"""Tests for sitemap hreflang and fallback canonical handling."""
import gzip
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from language_seo import ALT, ROBOTS, SERVICE, SM, apply_language_seo

BASE = "https://nikoriak.dev/notes_chat_app/"


class LanguageSEOTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.site = Path(self.tmp.name) / "site"
        self.docs = Path(self.tmp.name) / "docs"
        self.uk = BASE + "02_django_core/views_full/"
        self.en = BASE + "en/02_django_core/views_full/"
        self.fallback = BASE + "06_application_architecture/drf_rest_api_full/"
        self.en_fallback = BASE + "en/06_application_architecture/drf_rest_api_full/"
        for path in ("02_django_core/views_full.md", "02_django_core/views_full.en.md",
                     "06_application_architecture/drf_rest_api_full.md"):
            dest = self.docs / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text("# Test", encoding="utf-8")
        for url in (self.uk, self.en, self.fallback, self.en_fallback):
            self.page(url)
        self.sitemap("sitemap.xml", self.uk, self.fallback)
        self.sitemap("en/sitemap.xml", self.en, self.en_fallback)

    def page(self, url):
        path = self.site / url.removeprefix(BASE) / "index.html"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f'''<html><head>
<link href="{url}" rel="canonical">
<link rel="alternate" href="../../" hreflang="uk">
<link hreflang='en' href='../en/' rel='alternate' />
<link rel="alternate" type="application/rss+xml" href="/feed.xml">
</head><body><a href="../" hreflang="uk" class="md-select__link">Українська</a></body></html>''',
                        encoding="utf-8")
        return path

    def sitemap(self, name, *urls):
        path = self.site / name
        path.parent.mkdir(parents=True, exist_ok=True)
        root = ET.Element(SM + "urlset")
        for url in urls:
            entry = ET.SubElement(root, SM + "url")
            ET.SubElement(entry, SM + "loc").text = url
            ET.SubElement(entry, SM + "lastmod").text = "2026-12-20"
            ET.SubElement(entry, ALT, rel="alternate", hreflang="en", href=BASE + "en/")
        ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)

    def entries(self, name):
        return {e.findtext(SM + "loc"): e for e in ET.parse(self.site / name).getroot()}

    def alternates(self, entry):
        return {e.get("hreflang"): e.get("href") for e in entry.findall(ALT)}

    def test_pair_fallback_and_existing_links(self):
        extra = self.site / "404.html"
        extra.write_text('<head><link rel="alternate" hreflang="en" href="/en/"></head>',
                         encoding="utf-8")
        gz = self.site / "sitemap.xml.gz"
        gz.write_bytes(b"old")
        self.assertEqual(apply_language_seo(self.site, self.docs, BASE), (1, 1))
        uk, en = self.entries("sitemap.xml"), self.entries("en/sitemap.xml")
        self.assertEqual(set(uk), {self.uk, self.fallback})
        self.assertEqual(set(en), {self.en})
        self.assertEqual(self.alternates(uk[self.uk]), {"uk": self.uk, "en": self.en})
        self.assertEqual(self.alternates(en[self.en]), self.alternates(uk[self.uk]))
        self.assertEqual(self.alternates(uk[self.fallback]), {})
        self.assertEqual(uk[self.uk].findtext(SM + "lastmod"), "2026-12-20")
        self.assertEqual(gzip.decompress(gz.read_bytes()), (self.site / "sitemap.xml").read_bytes())
        self.assertNotIn("hreflang", extra.read_text())
        for url in (self.uk, self.en, self.fallback, self.en_fallback):
            html = (self.site / url.removeprefix(BASE) / "index.html").read_text()
            self.assertNotIn('rel="alternate" href="../../"', html)
            self.assertNotIn("hreflang='en'", html)
            self.assertIn('class="md-select__link"', html)
            self.assertIn('type="application/rss+xml"', html)
        fallback = (self.site / self.en_fallback.removeprefix(BASE) / "index.html").read_text()
        self.assertIn(f'rel="canonical" href="{self.fallback}"', fallback)

    def add_service_pages(self):
        """A planning document without a translation and a translated copy of an old index."""
        for name in ("_internal/PLAN.md", "reference/legacy_indexes/README.md",
                     "reference/legacy_indexes/README.en.md"):
            source = self.docs / name
            source.parent.mkdir(parents=True, exist_ok=True)
            source.write_text("# Service", encoding="utf-8")
        routes = ("_internal/PLAN/", "reference/legacy_indexes/")
        for route in routes:
            self.page(BASE + route)
            self.page(BASE + "en/" + route)
        self.sitemap("sitemap.xml", self.uk, self.fallback, *(BASE + r for r in routes))
        self.sitemap("en/sitemap.xml", self.en, self.en_fallback, *(BASE + "en/" + r for r in routes))
        return [prefix + route for route in routes for prefix in ("", "en/")]

    def test_service_pages_are_noindex_and_not_in_sitemaps(self):
        service = self.add_service_pages()
        self.assertEqual(apply_language_seo(self.site, self.docs, BASE), (1, 1))
        self.assertEqual(set(self.entries("sitemap.xml")), {self.uk, self.fallback})
        self.assertEqual(set(self.entries("en/sitemap.xml")), {self.en})
        self.assertEqual(self.entries("sitemap.xml")[self.uk].findtext(SM + "lastmod"), "2026-12-20")
        for route in service:
            html = (self.site / route / "index.html").read_text()
            self.assertEqual(html.partition("</head>")[0].count(ROBOTS), 1, route)
            self.assertIn(f'<link href="{BASE}{route}" rel="canonical">', html)
        for url in (self.uk, self.en, self.fallback, self.en_fallback):
            self.assertNotIn("robots", (self.site / url.removeprefix(BASE) / "index.html").read_text())

    def test_older_tutorials_are_service_pages_but_the_steps_are_not(self):
        for path in ("tutorials/03_crud/index.html", "en/tutorials/07_async/", "tutorials/README_9/", "tutorials/08_celery.en.md"):
            self.assertTrue(SERVICE.match(path), path)
        for path in ("tutorials/", "tutorials/README.md", "tutorials/03_crud_and_architecture/", "en/tutorials/07_async_django/index.html"):
            self.assertFalse(SERVICE.match(path), path)

    def test_diagrams_are_noindex_but_their_list_is_not(self):
        index = BASE + "interactive/"
        source = self.docs / "interactive/index.md"
        source.parent.mkdir(parents=True)
        source.write_text("# Diagrams", encoding="utf-8")
        for prefix in ("", "en/"):
            listing = self.page(BASE + prefix + "interactive/")
            (listing.parent / "request_lifecycle.html").write_text(
                "<html><head><title>Request</title></head><body></body></html>", encoding="utf-8")
        self.sitemap("sitemap.xml", self.uk, self.fallback, index, index + "request_lifecycle.html")
        apply_language_seo(self.site, self.docs, BASE)
        self.assertEqual(set(self.entries("sitemap.xml")), {self.uk, self.fallback, index})
        for prefix in ("", "en/"):
            folder = self.site / prefix / "interactive"
            self.assertEqual((folder / "request_lifecycle.html").read_text().count(ROBOTS), 1)
            self.assertNotIn("robots", (folder / "index.html").read_text())

    def test_idempotence(self):
        self.add_service_pages()
        apply_language_seo(self.site, self.docs, BASE)
        snapshot = {p: p.read_bytes() for p in self.site.rglob("*") if p.is_file()}
        apply_language_seo(self.site, self.docs, BASE)
        self.assertEqual(snapshot, {p: p.read_bytes() for p in snapshot})

    def test_combined_mkdocs_sitemap(self):
        self.sitemap("sitemap.xml", self.uk, self.en, self.fallback, self.en_fallback)
        (self.site / "en/sitemap.xml").unlink()
        self.assertEqual(apply_language_seo(self.site, self.docs, BASE), (1, 1))
        self.assertEqual(set(self.entries("en/sitemap.xml")), {self.en})

    def test_missing_english_translation_is_error(self):
        (self.site / self.en.removeprefix(BASE) / "index.html").unlink()
        self.sitemap("en/sitemap.xml", self.en_fallback)
        with self.assertRaisesRegex(ValueError, "Missing translated HTML"):
            apply_language_seo(self.site, self.docs, BASE)

    def test_bad_canonical_is_error(self):
        path = self.site / self.uk.removeprefix(BASE) / "index.html"
        path.write_text(path.read_text().replace(f'href="{self.uk}"', f'href="{BASE}"'))
        with self.assertRaisesRegex(ValueError, "Unexpected canonical"):
            apply_language_seo(self.site, self.docs, BASE)

    def test_unmatched_source_fails_closed(self):
        (self.docs / "unpublished.md").write_text("# Test")
        with self.assertRaisesRegex(ValueError, "Cannot uniquely map untranslated source"):
            apply_language_seo(self.site, self.docs, BASE)


if __name__ == "__main__":
    unittest.main()
