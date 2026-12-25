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
        self.assertEqual(len(gaps), 3)                     # TOC, archive used, Open Legal Data down too
        self.assertTrue(gaps[2].startswith("Open Legal Data list page 1 unreadable"))
        rows, _ = de.read(Down(), "2010-01-01", "2026-12-23", log=lambda *a: None,
                          known={"de:KVRE000000002": "x"})
        self.assertEqual(rows, [])

    def test_site_down_reads_open_legal_data_and_skips_what_rii_gave(self):
        import gzip
        import json

        def fx(name):
            with gzip.open(os.path.join(FIX, name), "rb") as fh:
                return fh.read()

        class Down(FakeClient):
            raw_dir = None

            def get_bytes(self, url, feed, slug, **kw):
                self.urls.append(url)
                if url.startswith(de.OLDP + "?"):
                    return fx("oldp_l2020.json.gz")
                if url == de.OLDP + "326153/":
                    return fx("oldp_d326153.json.gz")
                if url == de.OLDP + "326346/":
                    return fx("oldp_d326346.json.gz")
                raise de.FetchError(url, feed, slug, 1, ValueError("timed out"))
        client = Down()
        rows, gaps = de.read(client, "2020-02-26", "2020-02-26", log=lambda *a: None)
        self.assertEqual([r["ruling_key"] for r in rows],
                         ["de:ecli:ECLI:DE:BVerfG:2020:rs20200226.2bvr234715",
                          "de:ecli:ECLI:DE:BVerfG:2020:lk20200226.1bvl000120"])
        judgment = rows[0]
        self.assertEqual(judgment["url"], "https://www.bundesverfassungsgericht.de/SharedDocs/"
                         "Entscheidungen/DE/2020/02/rs20200226_2bvr234715.html")
        self.assertIn("§ 217", judgment["summary"])
        self.assertIn("verletzt die Beschwerdeführer", judgment["decision"])
        areas = courts.classify(courts.load_taxonomy("de"), judgment["title"], judgment["summary"],
                                judgment["decision"])[0]
        self.assertIn(2, areas)                            # assisted suicide
        self.assertIn("2 decision(s) read from Open Legal Data instead", gaps)
        # held from rii (same first file number and day), or already from here: not again
        rows, _ = de.read(Down(), "2020-02-26", "2020-02-26", log=lambda *a: None,
                          known={"de:ecli:ECLI:DE:BVerfG:2020:lk20200226.1bvl000120": "x"},
                          cases={("2 BvR 2347/15", "2020-02-26")})
        self.assertEqual(rows, [])

    def test_rii_leaves_alone_a_decision_held_from_open_legal_data(self):
        rows, _ = de.read(FakeClient(), "2010-01-01", "2026-12-22", log=lambda *a: None,
                          cases={(de.first_az(az), d) for _k, d, _g, az, _l in
                                 de.toc_items(read("rii-toc-sample.xml"), "2010-01-01", "2026-12-22")})
        self.assertEqual(rows, [])

    def test_court_page_from_ecli(self):
        self.assertEqual(de.court_page("ECLI:DE:BVerfG:2026:es20261202.2bve001525", "2026-12-02"),
                         "https://www.bundesverfassungsgericht.de/SharedDocs/Entscheidungen/DE/2026/12/"
                         "es20261202_2bve001525.html")
        self.assertIsNone(de.court_page("ECLI:DE:BGH:2020:1", "2020-01-01"))

    def test_bulk_download_is_read_before_the_api(self):
        import gzip as gz, json as js, tempfile
        case = js.loads(gz.decompress(read("oldp_d326153.json.gz")))
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bverfg.jsonl.gz")
            with gz.open(path, "wt", encoding="utf-8") as fh:
                fh.write(js.dumps(case) + "\n")
            asked = []

            class Api:
                def get_bytes(self, url, *a, **k):
                    asked.append(url)
                    return b'{"results": [], "next": null}'

            os.environ[de.DUMP_ENV] = path
            try:
                rows, gaps = de.from_oldp(Api(), "2020-01-01", "2020-12-31", {}, set(), log=lambda *a: None)
                again, _ = de.from_oldp(Api(), "2020-01-01", "2020-12-31", {rows[0]["ruling_key"]: 1},
                                        set(), log=lambda *a: None)
            finally:
                del os.environ[de.DUMP_ENV]
        self.assertEqual([r["ruling_key"] for r in rows], ["de:ecli:" + case["ecli"]])
        self.assertIn("§ 217", rows[0]["decision"])
        self.assertEqual(gaps, [])
        self.assertTrue(all("/api/cases/?" in u for u in asked))   # the list only, no detail fetch
        self.assertEqual(again, [])

    def test_store_has_the_table(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        conn.execute("SELECT COUNT(*) FROM de_rulings").fetchone()


if __name__ == "__main__":
    unittest.main()
