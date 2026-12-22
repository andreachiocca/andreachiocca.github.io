"""Source checks for the per-publication pages (rendered output is checked by verify_site.py)."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BIB = (ROOT / "_bibliography/PersonalPub.bib").read_text(encoding="utf-8")


class PublicationPageTests(unittest.TestCase):
    def test_keys_are_unique_and_url_safe(self):
        keys = re.findall(r"^@\w+\s*\{\s*([^,\s]+)", BIB, re.M)
        self.assertEqual(len(keys), len({key.lower() for key in keys}))
        for key in keys:
            self.assertRegex(key, r"^[A-Za-z0-9_-]+$")

    def test_scholar_tags_are_emitted(self):
        tags = (ROOT / "_includes/citation_metadata.html").read_text(encoding="utf-8")
        for name in ("title", "author", "publication_date", "journal_title", "conference_title",
                     "dissertation_institution", "volume", "issue", "firstpage", "lastpage", "doi"):
            self.assertIn(f'name="citation_{name}"', tags)
        # PDFs are not advertised: redistribution rights differ by paper.
        self.assertNotIn("citation_pdf_url", tags)

    def test_lists_link_to_the_paper_page(self):
        self.assertIn("'/publications/'", (ROOT / "_layouts/bib.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
