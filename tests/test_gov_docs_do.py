"""Dominican Republic gov_docs reader (src/gov_doc_sources/do.py): the
Consultoría Jurídica's document list, each gazette's índice and the public
consultations. Fixtures captured live on 20 October 2026
(tests/fixtures/gov_docs/do/): the document list (cut to the six newest
gazettes, a 2015 issue uploaded in October 2026 and three other documents),
the consultations (each body cut to 400 characters), and the text of the
first pages of gazettes 11264, 11263 and 11261 up to the first act."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, gov_docs as G  # noqa: E402
from src import secondary_leg as SL  # noqa: E402
from src.gov_doc_sources import do  # noqa: E402
from tests.gov_docs_latam_helpers import fixture  # noqa: E402

TODAY = "2026-10-20"


class FakeClient:
    def __init__(self):
        self.urls = []

    def get_text(self, url, feed, slug, **kw):
        self.urls.append(url)
        if url == do.DOCUMENTS:
            return fixture("do", "api-documents.json")
        if url == do.CONSULTATIONS:
            return fixture("do", "api-public-consultations.json")
        raise AssertionError(url)

    def get_bytes(self, url, feed, slug, **kw):
        self.urls.append(url)
        return url.encode()


class ParseTests(unittest.TestCase):
    def test_documents(self):
        got = do.parse_documents(fixture("do", "api-documents.json"))
        self.assertEqual([g["number"] for g in got][:3], [11264, 11263, 11262])
        self.assertEqual(got[0]["month"], (2026, 10))
        self.assertTrue(got[0]["pdf"].startswith("https://www.consultoria.gov.do/uploads/"))
        self.assertTrue(got[0]["pdf"].endswith(".pdf"))
        old = [g for g in got if g["number"] == 10792][0]
        self.assertFalse(do.in_months(old["month"], TODAY))       # uploaded in October, issued 2015

    def test_decrees_index(self):
        meta, got = do.parse_index(fixture("do", "gaceta-11264-index.txt"), "u")
        self.assertEqual(meta, {"number": 11264, "date": "2026-10-08"})
        self.assertEqual(len(got), 41)
        last = got[-1]
        self.assertEqual(last["doc_id"], "go:dec-683-26")
        self.assertEqual(last["doc_type"], "regulation")
        self.assertTrue(last["title"].startswith("Dec. núm. 683-26 que designa como organización terrorista"))
        self.assertEqual(last["refs"], ["Decreto núm. 683-26"])
        self.assertEqual(last["status"], "Gaceta Oficial núm. 11264")

    def test_a_law(self):
        meta, got = do.parse_index(fixture("do", "gaceta-11263-index.txt"))
        self.assertEqual([(e["doc_id"], e["doc_type"]) for e in got], [("go:ley-86-26", "law")])
        meta, got = do.parse_index(fixture("do", "gaceta-11261-index.txt"))
        self.assertIn(("go:ley-77-26", "law"), [(e["doc_id"], e["doc_type"]) for e in got])

    def test_consultations(self):
        got = do.parse_consultations(fixture("do", "api-public-consultations.json"))
        self.assertEqual(len(got), 10)
        e = got[0]
        self.assertEqual(e["doc_type"], "regulation_draft")
        self.assertEqual(e["closing_date"], "2026-11-30")
        self.assertEqual(e["status"], "consulta pública abierta")
        self.assertTrue(e["url"].startswith("https://www.consultoria.gov.do/consultas/publicas/"))


class CollectTests(unittest.TestCase):
    def setUp(self):
        self._text = do.index_text
        pages = {"11264": "gaceta-11264-index.txt", "11263": "gaceta-11263-index.txt"}
        import json
        rows = {d["title"]: d for d in json.loads(fixture("do", "api-documents.json"))}

        def fake(data):
            for num, name in pages.items():
                if rows[num]["fileUrl"].split("|")[0] in data.decode():
                    return fixture("do", name)
            return "no index here"
        do.index_text = fake

    def tearDown(self):
        do.index_text = self._text

    def test_fetch_reads_the_gazettes_of_the_window_only(self):
        c = FakeClient()
        res = do.fetch_gazette(c, TODAY)
        pdfs = [u for u in c.urls if u.endswith(".pdf")]
        self.assertEqual(len(pdfs), 4)                  # 11264-11261 (Sept and Oct), never 10792
        self.assertEqual(len([e for e in res.entries if e["doc_id"].startswith("go:dec-")]), 41)
        self.assertEqual(len(res.gaps), 2)              # the two pages the fake has no índice for

    def test_collect_and_mirror(self):
        conn = db.init_db(db.connect(":memory:"))
        G.collect(conn, "do", FakeClient(), TODAY, log=lambda *a: None)
        SL.collect(conn, "do", None, TODAY, log=lambda *a: None)
        self.assertEqual(SL.coverage_lines(conn, "do")[0][:22], "Secondary legislation:")
        runs = {r[0]: r[1] for r in conn.execute("SELECT source, ok FROM gov_doc_runs WHERE cc='do'")}
        self.assertEqual(runs, {"go": 0, "cp": 1})


if __name__ == "__main__":
    unittest.main()
