"""src/court_sources/de.py: the Bundesverfassungsgericht from Rechtsprechung im Internet."""

import io
import os
import sqlite3
import unittest
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIX = os.path.join(ROOT, "tests", "fixtures", "courts", "de")

from src import courts, db  # noqa: E402
from src.court_sources import de  # noqa: E402


def read(name):
    with open(os.path.join(FIX, name), "rb") as fh:
        return fh.read()


def zipped(xml):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("jb-KVRE000000002.xml", xml)
    return buf.getvalue()


class FakeClient:
    def __init__(self):
        self.urls = []

    def get_bytes(self, url, feed, slug, timeout=None, archive=True, **kw):
        self.urls.append(url)
        if url == de.TOC:
            return read("rii-toc-sample.xml")
        if url.endswith("jb-KVRE000000002.zip"):
            return zipped(read("jb-KVRE000000002.xml"))
        raise de.FetchError(url, feed, slug, 1, ValueError("404"))


class TocTests(unittest.TestCase):
    def test_only_bverfg_in_window_newest_first_https(self):
        got = de.toc_items(read("rii-toc-sample.xml"), "2010-01-01", "2026-12-22")
        self.assertEqual([g[0] for g in got], ["KVRE000012442", "KVRE000000002"])
        self.assertTrue(got[0][4].startswith("https://"))
        self.assertEqual(got[1][1], "2020-02-26")


class DocTests(unittest.TestCase):
    def test_parse_and_row(self):
        doc = de.parse_doc(read("jb-KVRE000000002.xml"))
        self.assertEqual(doc["doknr"], "KVRE000000002")
        self.assertEqual(doc["date"], "2020-02-26")
        row = de.row_of(doc)
        self.assertEqual(row["ruling_key"], "de:KVRE000000002")
        self.assertTrue(row["title"].startswith("Nichtigkeit des Verbots"))
        self.assertIn("selbstbestimmtes Sterben", row["summary"])
        self.assertIn("nichtig", row["decision"])
        self.assertEqual(row["formation"], "2. Senat")

    def test_assisted_suicide_judgment_on_ground(self):
        row = de.row_of(de.parse_doc(read("jb-KVRE000000002.xml")))
        areas = courts.classify(courts.load_taxonomy("de"), row["title"], row["summary"],
                                row["decision"])[0]
        self.assertIn(2, areas)


class ReadTests(unittest.TestCase):
    def test_read_skips_known_and_records_unreadable(self):
        client = FakeClient()
        rows, gaps = de.read(client, "2010-01-01", "2026-12-22", log=lambda *a: None,
                             known={"de:KVRE000000099": "x"})
        self.assertEqual([r["ruling_key"] for r in rows], ["de:KVRE000000002"])
        self.assertEqual(len(gaps), 1)                     # KVRE000012442 not in the fake
        rows, gaps = de.read(FakeClient(), "2010-01-01", "2026-12-22", log=lambda *a: None,
                             known={"de:KVRE000012442": "x", "de:KVRE000000002": "y"})
        self.assertEqual((rows, gaps), ([], []))

    def test_site_down_stores_the_archived_documents(self):
        import gzip
        import tempfile
        tmp = tempfile.mkdtemp()
        day = os.path.join(tmp, "2026-12-22")
        os.makedirs(day)
        with gzip.open(os.path.join(day, "de-courts_rii-kvre000000002.json.gz"), "wb") as fh:
            fh.write(zipped(read("jb-KVRE000000002.xml")))

        class Down(FakeClient):
            raw_dir = tmp

            def get_bytes(self, url, feed, slug, **kw):
                raise de.FetchError(url, feed, slug, 1, ValueError("timed out"))
        rows, gaps = de.read(Down(), "2010-01-01", "2026-12-23", log=lambda *a: None)
        self.assertEqual([r["ruling_key"] for r in rows], ["de:KVRE000000002"])
        self.assertEqual(len(gaps), 2)
        rows, _ = de.read(Down(), "2010-01-01", "2026-12-23", log=lambda *a: None,
                          known={"de:KVRE000000002": "x"})
        self.assertEqual(rows, [])

    def test_store_has_the_table(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        conn.execute("SELECT COUNT(*) FROM de_rulings").fetchone()


if __name__ == "__main__":
    unittest.main()
