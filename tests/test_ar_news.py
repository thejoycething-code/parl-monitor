"""Argentina's Congress in the news (19 November 2026): Parlamentario.com's
RSS, built blind (the cloud cannot reach the site): parsing, what is kept,
the store, the walk back, the edition section and the job's wiring."""

import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import ar_news  # noqa: E402
from src import ar_store, db  # noqa: E402
from src.editions import ar as edition  # noqa: E402


def item(n, title, desc, pub, cats=("Diputados",)):
    return ("<item><title>{1}</title><link>https://www.parlamentario.com/2026/11/{0}/nota-{0}/</link>"
            "<pubDate>{3}</pubDate>{4}<description><![CDATA[<p>{2} [&#8230;]</p>]]></description>"
            "<content:encoded><![CDATA[<p>FULL ARTICLE TEXT {0}</p>]]></content:encoded></item>"
            ).format(n, title, desc, pub, "".join("<category><![CDATA[{0}]]></category>".format(c)
                                                    for c in cats))


def feed(*items):
    return ('<?xml version="1.0" encoding="UTF-8"?><rss version="2.0" '
            'xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel>'
            "<title>Parlamentario</title>" + "".join(items) + "</channel></rss>")


PAGE1 = feed(
    item(18, "Diputados: dictamen sobre el aborto en comisión",
         "La comisión de Legislación Penal emitió dictamen sobre la ley 27.610.",
         "Wed, 18 Nov 2026 22:10:00 +0000", ("Diputados", "Comisiones")),
    item(17, "Obras viales en debate", "La comisión trató el presupuesto vial.",
         "Tue, 17 Nov 2026 02:30:00 +0000"))
PAGE2 = feed(
    item(10, "Eutanasia: nuevo proyecto en Diputados", "Un diputado presentó un proyecto de eutanasia.",
         "Tue, 10 Nov 2026 15:00:00 +0000", ("Proyectos",)),
    item(1, "Viejo", "Nada.", "Sun, 01 Nov 2026 15:00:00 +0000"))
PAGE_POPE = feed(
    item(15, "Lo que León XIV dijo y lo que la política escuchó",
         "La doctrina social de la Iglesia católica y el gobierno.", "Sun, 15 Nov 2026 12:00:00 +0000",
         ("Opinión",)))


class FakeClient:
    def __init__(self, pages):
        self.pages, self.asked = pages, []

    def get_text(self, url, feed_name, slug):
        self.asked.append(url)
        assert not url.endswith("paged=1"), url               # a 301 on the real site
        n = int(url.rsplit("=", 1)[1]) if "paged=" in url else 1
        return self.pages[n - 1] if n <= len(self.pages) else feed()


class ParseTests(unittest.TestCase):
    def test_headline_link_date_categories_summary_only(self):
        got = ar_news.parse_feed(PAGE1)
        self.assertEqual(len(got), 2)
        self.assertEqual(got[0]["url"], "https://www.parlamentario.com/2026/11/18/nota-18/")
        self.assertEqual(got[0]["date"], "2026-11-18")
        self.assertEqual(got[0]["categories"], ["Diputados", "Comisiones"])
        self.assertTrue(got[0]["summary"].endswith("27.610."))
        self.assertNotIn("FULL ARTICLE", json.dumps(got))
        self.assertEqual(got[1]["date"], "2026-11-16")          # 02:30 UTC is the 16th in Buenos Aires

    def test_summary_clipped_and_bad_feed_empty(self):
        long = feed(item(5, "t", "x" * 2000, "Thu, 05 Nov 2026 12:00:00 +0000"))
        self.assertEqual(len(ar_news.parse_feed(long)[0]["summary"]), ar_news.SUMMARY_CHARS)
        self.assertEqual(ar_news.parse_feed("<html>blocked</html"), [])
        self.assertEqual(ar_news.parse_feed(""), [])


class CollectTests(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(sqlite3.connect(":memory:"))
        ar_store.ensure_schema(self.conn)
        self.tax = ar_news.load_taxonomy()

    def test_walks_back_to_since_and_classifies(self):
        client = FakeClient([PAGE1, PAGE2, feed()])
        listed, new, on = ar_news.collect(self.conn, client, "2026-11-05", "2026-11-19", self.tax)
        self.assertEqual((listed, new), (3, 3))
        self.assertEqual(len(client.asked), 2)                 # page 2 reached past the cutoff
        rows = {r[0]: r for r in self.conn.execute("SELECT url, areas, source FROM ar_news")}
        self.assertEqual(len(rows), 3)
        areas = {u.rsplit("nota-", 1)[1].strip("/"): json.loads(a) for u, a, _ in rows.values()}
        self.assertTrue(areas["18"])
        self.assertTrue(areas["10"])
        self.assertEqual(areas["17"], [])
        self.assertEqual(on, 2)
        again = ar_news.collect(self.conn, FakeClient([PAGE1, PAGE2]), "2026-11-05", "2026-11-26", self.tax)
        self.assertEqual(again[1], 0)

    def test_edition_lists_matched_headlines_with_links(self):
        ar_news.collect(self.conn, FakeClient([PAGE1, PAGE2]), "2026-11-05", "2026-11-19", self.tax)
        self.conn.row_factory = sqlite3.Row
        lines = edition.news_section(self.conn, "2026-11-12", "2026-11-19")
        text = "\n".join(lines)
        self.assertIn("## Congress in the news", text)
        self.assertIn("(https://www.parlamentario.com/2026/11/18/nota-18/)", text)
        self.assertNotIn("Obras viales", text)                 # not our ground
        self.assertNotIn("Eutanasia", text)                    # outside the window
        self.assertNotIn("—", text)
        self.assertEqual(edition.news_section(self.conn, "2026-10-01", "2026-10-08"), [])

    def test_summary_only_match_stays_out_of_the_edition(self):
        ar_news.collect(self.conn, FakeClient([PAGE_POPE]), "2026-11-05", "2026-11-19", self.tax)
        areas, title = self.conn.execute("SELECT areas, title_areas FROM ar_news").fetchone()
        self.assertTrue(json.loads(areas))                     # in the store, on our ground
        self.assertEqual(json.loads(title), [])
        self.conn.row_factory = sqlite3.Row
        self.assertEqual(edition.news_section(self.conn, "2026-11-12", "2026-11-19"), [])


class SchemaTests(unittest.TestCase):
    def test_a_store_from_the_first_create_gains_title_areas(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE ar_news (url TEXT PRIMARY KEY, date TEXT, title TEXT, summary TEXT, "
                     "categories TEXT, source TEXT, areas TEXT, matched_terms TEXT, tier INTEGER, "
                     "first_seen TEXT, last_seen TEXT)")
        ar_store.ensure_schema(conn)
        ar_store.ensure_schema(conn)
        self.assertIn("title_areas", {r[1] for r in conn.execute("PRAGMA table_info(ar_news)")})


class WiringTests(unittest.TestCase):
    def test_in_the_weekly_and_the_store(self):
        job = open(os.path.join(ROOT, "jobs", "ar-weekly.sh"), encoding="utf-8").read()
        self.assertIn("python3 tools/ar_news.py ||", job)
        self.assertIn("python3 tools/ar_news.py --reclassify", job)
        half = job.split('if [ "${AR_GITHUB_HALF:-}" = "true" ]; then', 1)[1].split("\nfi\n", 1)[0]
        self.assertNotIn("ar_news", half)
        self.assertIn("ar_news", ar_store.TABLES)
        self.assertIn("ar_news", db.TABLES)


if __name__ == "__main__":
    unittest.main()
