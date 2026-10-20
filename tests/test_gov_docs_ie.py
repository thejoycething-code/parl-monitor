"""Ireland's gov_docs reader (src/gov_doc_sources/ie.py) on fixtures captured
live on 16 October 2026 from the electronic Irish Statute Book: the 2026 SI
list (trimmed to its first rows and the tail from S.I. 330) and two SI pages.

The live run kept nothing: the three SIs whose titles match (S.I. 350 to 352,
data protection regulations for the Commission of Investigation into
historical child sexual abuse in schools) match at tier 2, and a made
regulation needs tier 1. The collect test asserts exactly that.

20 October 2026, the routes round gov.ie's block (the module docstring),
captured live that day: the Department of Enterprise's sitemap (trimmed to
the pages last modified from July, and three of its pages: a consultation,
a press release, a publication), Coimisiún na Meán's RSS feed, and the
Oireachtas API's committee debate records from 20 July (trimmed to the
General Scheme sections, each turn cut at 2,500 characters)."""

import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, gov_docs as G  # noqa: E402
from src.gov_doc_sources import ie  # noqa: E402

TODAY = "2026-10-16"
FIX = os.path.join(ROOT, "tests", "fixtures", "gov_docs", "ie")


def fixture(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as f:
        return f.read()


DETE_PAGES = {
    ie.DETE + "/en/consultations/public-consultation-cada.html": "dete-consultation-cada.html",
    ie.DETE + "/en/news-and-events/department-news/2026/october/20261015.html": "dete-news-20261015.html",
    ie.DETE + "/en/publications/a-sectoral-study-on-ai-in-enterprise-in-ireland.html":
        "dete-publication-ai.html",
}


class FakeClient:
    def __init__(self, only_isb=False):
        self.urls = []
        self.only_isb = only_isb

    def get_json(self, url, feed, slug, *a, **kw):
        self.urls.append(url)
        if url.startswith("https://api.oireachtas.ie/v1/debates?chamber_type=committee"):
            return json.loads(fixture("oireachtas-committee-debates.json"))
        raise AssertionError("unexpected URL " + url)

    def get_text(self, url, feed, slug, *a, **kw):
        self.urls.append(url)
        if url == ie.DETE_SITEMAP:
            return fixture("dete-sitemap.xml")
        if url in DETE_PAGES:
            return fixture(DETE_PAGES[url])
        if url.startswith(ie.DETE + "/en/"):
            return "<html><body>not captured</body></html>"      # no title: not a document
        if url == ie.CNAM_FEED:
            return fixture("cnam-feed.xml")
        if url == ie.YEAR_LIST.format(2026):
            return fixture("si-2026-list.html")
        if url.startswith(ie.ISB + "/eli/2026/si/"):
            # the three titles on our ground are S.I. 350-352, one ministerial
            # regulation each; the captured 350 stands in for all three
            return fixture("si-2026-350.html")
        raise AssertionError("unexpected URL " + url)


class ParseTests(unittest.TestCase):
    def test_year_list(self):
        rows = ie.parse_year_list(fixture("si-2026-list.html"))
        self.assertEqual(rows[0][0], 1)
        nums = [r[0] for r in rows]
        self.assertIn(515, nums)
        linked = {r[0]: r[2] for r in rows}
        self.assertTrue(linked[500])
        self.assertFalse(linked[506])          # PDF only, no HTML page yet
        self.assertEqual(dict((r[0], r[1]) for r in rows)[500][:30], "Planning and Development (Shor")

    def test_si_page_with_note(self):
        got = ie.parse_si_page(fixture("si-2026-500.html"))
        self.assertEqual(got["published"], "2026-10-02")          # notified in Iris Oifigiuil
        self.assertEqual(got["body"], "Minister for Housing, Local Government and Heritage")
        self.assertTrue(got["summary"].startswith("These Regulations amend Articles 22 and 33"))

    def test_si_page_without_note(self):
        got = ie.parse_si_page(fixture("si-2026-350.html"))
        self.assertEqual(got["published"], "2026-07-24")
        self.assertEqual(got["body"], "Minister for Education and Youth")
        self.assertTrue(got["summary"].startswith("in exercise of the powers"))


class CollectTests(unittest.TestCase):
    def test_collect(self):
        conn = db.init_db(db.connect(":memory:"))
        client = FakeClient()
        listed, kept, gaps = G.collect(conn, "ie", client, TODAY, read_text=False, log=lambda *a: None)
        self.assertEqual(gaps, 0)
        pages = [u for u in client.urls if u.endswith("/made/en/html")]
        self.assertEqual(sorted(pages), [ie.SI_PAGE.format(2026, n) for n in (350, 351, 352)])
        run = conn.execute("SELECT ok, listed, kept, note FROM gov_doc_runs WHERE cc='ie' "
                           "AND source='isb'").fetchone()
        self.assertEqual(tuple(run[:3]), (1, 3, 0))   # tier 2 ('child sexual abuse'): a regulation needs tier 1
        self.assertIn("3 titles on our ground", run[3])
        runs = {r[0]: r[1] for r in conn.execute(
            "SELECT source, ok FROM gov_doc_runs WHERE cc='ie'").fetchall()}
        self.assertEqual(runs, {"isb": 1, "dete": 1, "pls": 1, "cnam": 1})
        got = [r[0] for r in conn.execute("SELECT doc_id FROM gov_docs WHERE cc='ie'").fetchall()]
        self.assertEqual(kept, len(got))
        # The regulator's own name (a tier 2 term) no longer keeps every post.
        self.assertFalse([d for d in got if d.startswith("cnam:")])

    def test_dete_pages_read_once(self):
        # read_text on: the DETE pages listed are matched from the text the
        # reader already holds (page_text), never asked a second time.
        conn = db.init_db(db.connect(":memory:"))
        client = FakeClient()
        G.collect(conn, "ie", client, TODAY, read_text=True, log=lambda *a: None)
        dete = [u for u in client.urls if u.startswith(ie.DETE + "/en/")]
        self.assertTrue(dete)
        self.assertEqual(len(dete), len(set(dete)))
        reads = conn.execute("SELECT COUNT(*) FROM gov_doc_text_reads WHERE cc='ie' AND "
                             "doc_id LIKE 'dete:%'").fetchone()[0]
        self.assertEqual(reads, 3)          # the three captured pages; the rest have no title

    def test_pregnancy_loss_is_tier_2(self):
        # The DETE press release on the Pregnancy Loss Leave Bill matches area 1
        # on "pregnancy loss", a tier 2 term (v1.22): below the precision gate
        # for a press release, so not stored unless its page has a tier 1 passage.
        g = ie.parse_dete_page(fixture("dete-news-20261015.html"), "press_release")
        e = G.classify(G.entry("dete", "x", g["title"], "press_release", summary=g["summary"],
                               published=g["published"]), G.taxonomies("ie"), G.watchlist("ie"))
        self.assertEqual((e["areas"], e["tier"]), ([1], 2))
        self.assertFalse(G.on_ground(e))

    def test_classified_entries(self):
        res = ie.fetch_isb(FakeClient(), TODAY, lambda *a: None)
        taxes, wl = G.taxonomies("ie"), G.watchlist("ie")
        got = [G.classify(e, taxes, wl) for e in res.entries]
        self.assertEqual(len(got), 3)
        for e in got:
            self.assertEqual(e["doc_type"], "regulation")
            self.assertEqual(e["published"], "2026-07-24")
            self.assertIn(6, e["areas"])
            self.assertEqual(e["tier"], 2)
            self.assertFalse(G.on_ground(e))


class DeteTests(unittest.TestCase):
    def test_sitemap_window_and_sections(self):
        rows = ie.parse_sitemap(fixture("dete-sitemap.xml"), "2026-07-20")
        kinds = {k for _u, k, _d in rows}
        self.assertEqual(kinds, {"consultation", "publication", "press_release"})
        self.assertTrue(all(d >= "2026-07-20" for _u, _k, d in rows))
        self.assertEqual([d for _u, _k, d in rows], sorted([d for _u, _k, d in rows], reverse=True))
        urls = [u for u, _k, _d in rows]
        self.assertFalse([u for u in urls if "/ga/" in u or "/legislation/" in u or not u.endswith(".html")])

    def test_consultation(self):
        got = ie.parse_dete_page(fixture("dete-consultation-cada.html"), "consultation")
        self.assertTrue(got["title"].startswith("Public consultation on the European Commission proposal"))
        self.assertEqual(got["published"], "2026-08-14")
        self.assertEqual(got["closing_date"], "2026-09-18")   # "by 18 September 2026"
        self.assertEqual(got["status"], "Closed")

    def test_press_release(self):
        got = ie.parse_dete_page(fixture("dete-news-20261015.html"), "press_release")
        self.assertEqual(got["published"], "2026-10-15")
        self.assertIn("Pregnancy Loss Leave Bill", got["summary"])
        self.assertIsNone(got["closing_date"])

    def test_publication(self):
        got = ie.parse_dete_page(fixture("dete-publication-ai.html"), "publication")
        self.assertEqual(got["title"], "A Sectoral Study on Artificial Intelligence in Enterprise in Ireland")
        self.assertEqual(got["published"], "2026-10-13")
        self.assertTrue(got["summary"].startswith("An independent study by Accenture"))


class PlsTests(unittest.TestCase):
    def test_scheme_names(self):
        self.assertEqual(ie.schemes_in("General Scheme of the Heat (Networks and Miscellaneous Provisions) "
                                       "Bill 2026: Discussion (Resumed)"),
                         ["Heat (Networks and Miscellaneous Provisions) Bill 2026"])
        self.assertEqual(ie.schemes_in("General Schemes of Regulation of Artificial Intelligence Bill 2026 "
                                       "and Data Bill 2025: Discussion (Resumed)"),
                         ["Regulation of Artificial Intelligence Bill 2026", "Data Bill 2025"])
        self.assertEqual(ie.schemes_in("Competition in Ireland Report December 2025, and General Scheme of "
                                       "the Data Bill 2025: Competition and Consumer Protection Commission"),
                         ["Data Bill 2025"])
        self.assertEqual(ie.schemes_in("Estimates for Public Services 2026: Vote 38"), [])

    def test_parse(self):
        got = {e["doc_id"]: e for e in ie.parse_committee_debates(
            json.loads(fixture("oireachtas-committee-debates.json")))}
        e = got["pls:childrens-health-ireland-bill-2026"]
        self.assertEqual(e["doc_type"], "bill_draft")
        self.assertEqual(e["title"], "General Scheme of the Children’s Health Ireland Bill 2026")
        self.assertEqual(e["published"], "2026-10-07")
        self.assertEqual(e["body"], "Joint Committee on Health")
        self.assertTrue(e["summary"].startswith("The main purpose of the Bill is to provide for the integration"))
        self.assertTrue(e["url"].startswith("https://www.oireachtas.ie/en/debates/debate/joint_committee_on_health/"
                                            "2026-10-07/"))
        heat = got["pls:heat-networks-and-miscellaneous-provisions-bill-2026"]
        self.assertEqual(heat["published"], "2026-09-23")
        self.assertIsNone(heat["closing_date"])
        dogs = got["pls:dog-breeding-establishments-amendment-bill-2026"]
        # two sessions: the first is the published date, both are in status
        self.assertEqual(dogs["published"], "2026-09-30")
        self.assertIn("30 September 2026, 7 October 2026", dogs["status"])


class CnamTests(unittest.TestCase):
    def test_feed(self):
        got = ie.parse_cnam_feed(fixture("cnam-feed.xml"))
        self.assertEqual(len(got), 10)
        cons = [e for e in got if e["doc_type"] == "consultation"]
        self.assertEqual(len(cons), 3)
        strategy = [e for e in cons if "Broadcasting Services Strategy" in e["title"]][0]
        self.assertEqual(strategy["published"], "2026-09-28")
        self.assertEqual(strategy["closing_date"], "2026-11-09")
        self.assertTrue(all(e["body"] == "Coimisiún na Meán" for e in got))
        self.assertFalse([e for e in got if "appeared first on" in (e["summary"] or "")])
        self.assertFalse([e for e in got if "Coimisiún na Meán" in (e["summary"] or "")])


if __name__ == "__main__":
    unittest.main()
