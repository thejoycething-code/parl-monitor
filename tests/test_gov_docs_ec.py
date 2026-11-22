"""Ecuador gov_docs reader (src/gov_doc_sources/ec.py): the Registro
Oficial's WordPress feeds, one post per issue whose body is the issue's
sumario. Fixtures captured live on 20 October 2026 (tests/fixtures/gov_docs/ec/,
untrimmed: the first page of three category feeds)."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, gov_docs as G  # noqa: E402
from src import secondary_leg as SL  # noqa: E402
from src.gov_doc_sources import ec  # noqa: E402
from tests.gov_docs_latam_helpers import fixture  # noqa: E402

TODAY = "2026-10-20"
# The Ediciones Constitucionales feed: one old issue (none in the window).
OLD = ('<rss><channel><item><title>Edición Constitucional No. 51</title>'
       '<link>https://www.registroficial.gob.ec/edicion-constitucional-no-51/</link>'
       '<pubDate>Tue, 02 Jun 2026 13:00:00 +0000</pubDate>'
       '<content:encoded><![CDATA[<p>CORTE CONSTITUCIONAL<br>SENTENCIA:<br>12-25-IN Se declara</p>]]>'
       '</content:encoded></item></channel></rss>')


class FakeClient:
    def __init__(self):
        self.urls = []

    def get_text(self, url, feed, slug, **kw):
        from src.http import FetchError
        self.urls.append(url)
        for cat, name in (("registro-oficial", "registro-oficial-p1.xml"),
                          ("suplemento", "suplemento-p1.xml"),
                          ("edicion-especial", "edicion-especial-p1.xml")):
            if url == ec.FEED.format(cat):
                return fixture("ec", name)
        if url == ec.FEED.format("ediciones-constitucionales"):
            return OLD
        raise FetchError(url, feed, slug, 1, "HTTP Error 404")


def issue(name, n):
    return ec.parse_feed(fixture("ec", name))[n]


class ParseTests(unittest.TestCase):
    def test_feed(self):
        posts = ec.parse_feed(fixture("ec", "suplemento-p1.xml"))
        self.assertEqual(len(posts), 20)
        title, slug, day, link, _c = posts[1]
        self.assertEqual((title, slug, day), ("Octavo Suplemento No. 392", "octavo-suplemento-no-392",
                                              "2026-10-19"))
        self.assertEqual(link, "https://www.registroficial.gob.ec/octavo-suplemento-no-392/")

    def test_decrees(self):
        t, s, d, l, c = issue("suplemento-p1.xml", 1)
        got = ec.parse_issue(c, t, s, d, l)
        self.assertEqual([e["doc_id"] for e in got], ["ro:octavo-suplemento-no-392:520",
                                                       "ro:octavo-suplemento-no-392:521",
                                                       "ro:octavo-suplemento-no-392:522"])
        e = got[1]
        self.assertEqual(e["title"], "Decreto 521: Se crea el Programa “Emprende Violeta Micro”")
        self.assertEqual(e["doc_type"], "regulation")
        self.assertEqual(e["body"], "Presidencia de la República")
        self.assertEqual(e["status"], "Registro Oficial, Octavo Suplemento No. 392, Función Ejecutiva")
        self.assertEqual(e["published"], "2026-10-19")

    def test_a_law_with_no_number(self):
        t, s, d, l, c = issue("suplemento-p1.xml", 0)
        got = ec.parse_issue(c, t, s, d, l)
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0]["doc_type"], "law")
        self.assertIn("LEY ORGÁNICA REFORMATORIA AL CÓDIGO TRIBUTARIO", got[0]["title"])

    def test_bodies_split_over_lines_and_continuations(self):
        t, s, d, l, c = issue("registro-oficial-p1.xml", 0)
        got = ec.parse_issue(c, t, s, d, l)
        self.assertEqual(got[0]["title"][:28], "Acuerdo 00018-2026: Se aprue")
        self.assertEqual(got[0]["body"], "Ministerio de Salud Pública")
        self.assertEqual(got[1]["body"], "Ministerio de Educación, Deporte y Cultura")
        # A summary printed over two lines is one entry, never two.
        titles = [e["title"] for e in ec.parse_issue(*issue("registro-oficial-p1.xml", 3)[0:1],
                                                     *issue("registro-oficial-p1.xml", 3)[1:])]
        self.assertFalse(any(x.startswith(("Valores y Seguros", "Resolución: Valores")) for x in titles))

    def test_ordinances(self):
        t, s, d, l, c = issue("edicion-especial-p1.xml", 1)
        got = ec.parse_issue(c, t, s, d, l)
        self.assertTrue(all(e["doc_type"] == "regulation" for e in got))
        self.assertTrue(any("embarazo en niñas y adolescentes" in e["title"] for e in got))


class CollectTests(unittest.TestCase):
    def test_fetch_reads_page_one_of_each_category_in_the_window(self):
        client = FakeClient()
        res = ec.fetch(client, TODAY)
        self.assertGreater(len(res.entries), 60)
        self.assertEqual(res.gaps, [])
        self.assertTrue(all(e["published"] >= "2026-10-06" for e in res.entries))
        self.assertIn(ec.FEED.format("ediciones-constitucionales"), client.urls)

    def test_collect_and_mirror_into_secondary_legislation(self):
        conn = db.init_db(db.connect(":memory:"))
        G.collect(conn, "ec", FakeClient(), TODAY, log=lambda *a: None)
        stored = conn.execute("SELECT doc_id, doc_type, areas FROM gov_docs WHERE cc='ec'").fetchall()
        # Rioverde's LGBTIQ+ inclusion ordinance (Edición Especial 1689) is on our ground.
        self.assertIn(("ro:edicion-especial-no-1689-4:5", "regulation", "[5]"),
                      [tuple(r) for r in stored])
        listed, kept, gaps = SL.collect(conn, "ec", None, TODAY, log=lambda *a: None)
        self.assertEqual(gaps, 0)
        self.assertEqual(kept, conn.execute("SELECT COUNT(*) FROM sec_leg WHERE cc='ec'").fetchone()[0])
        self.assertEqual(SL.coverage_lines(conn, "ec")[0][:22], "Secondary legislation:")


if __name__ == "__main__":
    unittest.main()
