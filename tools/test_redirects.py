import tempfile
import unittest
from pathlib import Path

from redirects import write_redirects


class RedirectsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.site = Path(tmp.name)
        for prefix in ("", "en/"):
            self.page(prefix + "new/")

    def page(self, route):
        path = self.site / route / "index.html"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("<html></html>", encoding="utf-8")

    def test_both_languages_lead_to_the_new_page(self):
        for _ in range(2):  # a second run is harmless
            self.assertEqual(write_redirects(self.site, {"old/": "new/"}, "https://x/"), 2)
        for prefix in ("", "en/"):
            html = (self.site / prefix / "old/index.html").read_text(encoding="utf-8")
            self.assertIn(f'content="0; url=https://x/{prefix}new/"', html)
            self.assertIn(f'<link rel="canonical" href="https://x/{prefix}new/">', html)

    def test_an_existing_page_is_not_overwritten(self):
        self.page("old/")
        with self.assertRaises(ValueError):
            write_redirects(self.site, {"old/": "new/"}, "https://x/")

    def test_a_missing_target_is_an_error(self):
        with self.assertRaises(ValueError):
            write_redirects(self.site, {"old/": "absent/"}, "https://x/")


if __name__ == "__main__":
    unittest.main()
