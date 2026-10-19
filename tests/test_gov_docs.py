"""The shared government consultations and publications layer (src/gov_docs.py,
tools/country_gov_docs.py) and the US Federal Register mirror (16 October 2026)."""

import json
import os
import sys
import types
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, gov_docs as G  # noqa: E402
from src.gov_doc_sources import us  # noqa: E402

TODAY = "2026-10-16"


def store():
    return db.init_db(db.connect(":memory:"))


def fake_module(fetch, code="x", taxonomies=(("taxonomy.yaml", None),)):
    return types.SimpleNamespace(CC="zz", TAXONOMIES=taxonomies,
                                 SOURCES=(G.Source(code=code, name="Test source", fetch=fetch),))


class HelperTests(unittest.TestCase):
    def test_dates(self):
        self.assertEqual(G.iso("2026-11-04T12:00:00Z"), "2026-11-04")
        self.assertEqual(G.iso("4.11.2026"), "2026-11-04")
        self.assertEqual(G.iso("04/11/2026"), "2026-11-04")
        self.assertIsNone(G.iso("31.02.2026"))
        self.assertEqual(G.long_date("bis 4. November 2026"), "2026-11-04")
        self.assertEqual(G.long_date("hasta el 4 de noviembre de 2026"), "2026-11-04")
        self.assertEqual(G.long_date("jusqu'au 4 decembre 2026"), "2026-12-04")
        self.assertEqual(G.long_date("1 março 2026"), "2026-03-01")

    def test_entry_refuses_an_unknown_type(self):
        with self.assertRaises(ValueError):
            G.entry("x", "1", "T", "memo")

    def test_entry_shape(self):
        e = G.entry("bmj", "abc", "  Entwurf  eines\nGesetzes ", "bill_draft", published="1.10.2026",
                    closing_date="2026-11-01", summary="x" * 5000)
        self.assertEqual(e["doc_id"], "bmj:abc")
        self.assertEqual(e["title"], "Entwurf eines Gesetzes")
        self.assertEqual(e["published"], "2026-10-01")
        self.assertEqual(len(e["summary"]), G.SUMMARY_CAP)

    def test_window(self):
        old = G.entry("x", "1", "T", "consultation", published="2026-01-01", closing_date="2026-11-01")
        self.assertTrue(G.in_window(old, TODAY))           # still open
        stale = G.entry("x", "2", "T", "publication", published="2026-01-01")
        self.assertFalse(G.in_window(stale, TODAY))
        recent = G.entry("x", "3", "T", "publication", published="2026-09-01")
        self.assertTrue(G.in_window(recent, TODAY))


class GateTests(unittest.TestCase):
    def setUp(self):
        self.taxes = G.taxonomies("us")
        self.wl = {}

    def test_consultation_kept_on_any_match_publication_needs_tier_1(self):
        c = G.classify(G.entry("x", "1", "Consultation on relationships and sex education in schools",
                               "consultation"), self.taxes, self.wl)
        self.assertTrue(c["areas"])
        self.assertTrue(G.on_ground(c))
        p = dict(c, doc_type="publication", tier=2)
        self.assertFalse(G.on_ground(p))
        self.assertTrue(G.on_ground(dict(p, tier=1)))

    def test_migration_alone_is_not_our_ground(self):
        self.assertFalse(G.on_ground({"areas": [11], "doc_type": "consultation", "tier": 1}))

    def test_watched_is_kept(self):
        e = G.classify(G.entry("x", "K-1", "Unrelated title", "publication"), self.taxes, {"K-1": {}})
        self.assertEqual(e["watch_keys"], ["K-1"])
        self.assertTrue(G.on_ground(e))

    def test_preclassified_is_kept_as_it_is(self):
        e = G.entry("fr", "1", "Unrelated title", "regulation", classified=("[1, 6]", '["abortion"]', 1))
        got = G.classify(e, self.taxes, self.wl)
        self.assertEqual(got["areas"], [1, 6])
        self.assertEqual(got["tier"], 1)


class CollectTests(unittest.TestCase):
    def test_collect_stores_what_is_on_our_ground_and_records_the_run(self):
        def fetch(client, today, log):
            return G.fetched([
                G.entry("x", "a", "Consultation on assisted dying for terminally ill adults", "consultation",
                        body="Ministry", published="2026-10-01", closing_date="2026-11-20", url="https://e/a"),
                G.entry("x", "b", "Road haulage permits", "consultation", published="2026-10-01",
                        closing_date="2026-11-20"),
            ], note="2 listed")
        conn = store()
        listed, kept, gaps = G.collect(conn, "zz", None, TODAY, log=lambda *a: None, mod=fake_module(fetch))
        self.assertEqual((listed, kept, gaps), (2, 1, 0))
        row = conn.execute("SELECT * FROM gov_docs").fetchone()
        self.assertEqual((row["cc"], row["doc_id"], row["closing_date"], row["body"]),
                         ("zz", "x:a", "2026-11-20", "Ministry"))
        run = conn.execute("SELECT ok, listed, kept FROM gov_doc_runs").fetchone()
        self.assertEqual(tuple(run), (1, 2, 1))
        dl = G.deadline_rows(conn, "zz", TODAY, "2026-12-31")
        self.assertEqual([d["doc_id"] for d in dl], ["x:a"])
        self.assertEqual(G.deadline_rows(conn, "zz", TODAY, "2026-11-01"), [])
        self.assertIn("Test source: read 2026-10-16, 2 listed, 1 on our ground",
                      G.coverage_lines(conn, "zz", mod=fake_module(fetch))[0])

    def test_a_rerun_keeps_first_seen_and_a_known_closing_date(self):
        calls = []

        def fetch(client, today, log):
            calls.append(today)
            close = "2026-11-20" if len(calls) == 1 else None
            return G.fetched([G.entry("x", "a", "Consultation on abortion services", "consultation",
                                      published="2026-10-01", closing_date=close)])
        conn = store()
        mod = fake_module(fetch)
        G.collect(conn, "zz", None, TODAY, log=lambda *a: None, mod=mod)
        G.collect(conn, "zz", None, "2026-10-23", log=lambda *a: None, mod=mod)
        r = conn.execute("SELECT first_seen, last_seen, closing_date FROM gov_docs").fetchone()
        self.assertEqual(tuple(r), (TODAY, "2026-10-23", "2026-11-20"))

    def test_a_failed_source_is_a_gap_not_a_crash(self):
        def fetch(client, today, log):
            raise RuntimeError("boom")
        conn = store()
        listed, kept, gaps = G.collect(conn, "zz", None, TODAY, log=lambda *a: None, mod=fake_module(fetch))
        self.assertEqual((listed, kept, gaps), (0, 0, 1))
        self.assertEqual(conn.execute("SELECT feed FROM gaps").fetchone()[0], "zz-govdocs-x")
        self.assertEqual(conn.execute("SELECT ok FROM gov_doc_runs").fetchone()[0], 0)

    def test_an_empty_answer_is_a_gap(self):
        conn = store()
        _l, _k, gaps = G.collect(conn, "zz", None, TODAY, log=lambda *a: None,
                                 mod=fake_module(lambda c, t, l: G.fetched([])))
        self.assertEqual(gaps, 1)
        line = G.coverage_lines(conn, "zz")[0]
        self.assertIn("gap: answered but nothing parsed", line)

    def test_every_reader_module_imports_and_declares_sources(self):
        for cc in G.countries():
            mod = G.module(cc)
            self.assertTrue(mod.SOURCES, cc)
            for s in mod.SOURCES:
                self.assertTrue(s.fetch or s.mirror, (cc, s.code))
                self.assertNotIn(":", s.code)
            self.assertTrue(G.taxonomies(cc, mod=mod), cc)


class PageClient:
    """get_text from a dict of pages; records every URL and its archive flag."""

    def __init__(self, pages):
        self.pages, self.asked = pages, []

    def get_text(self, url, feed, slug, archive=True):
        from src.http import FetchError
        self.asked.append((url, archive))
        if url not in self.pages:
            raise FetchError(url, feed, slug, 3, "HTTP Error 404")
        return self.pages[url]


CHOICES_PAGE = (
    "<html><head><script>var x = 'abortion';</script></head><body>"
    "<nav><a href='/'>Home</a> <a>Abortion statistics and other menu links here</a></nav>"
    "<main><h1>New support to help millions of women gain greater choice over pregnancy</h1>"
    "<p>New investment will help avert 14 million unintended pregnancies and prevent maternal deaths.</p>"
    "<p>Access to high-quality contraceptives and safe abortion products will be expanded for millions "
    "more women across 54 countries, including conflict zones.</p></main>"
    "<footer>Cookies, accessibility statement and other footer text about abortion</footer></body></html>")


class TextReadTests(unittest.TestCase):
    """READING THE TEXT (18 October 2026): the CHOICES blind spot, every country."""

    def _fetch(self, entries):
        return lambda client, today, log: G.fetched(entries)

    def _entries(self):
        return [
            G.entry("x", "choices", "New support to help millions of women gain greater choice over pregnancy",
                    "press_release", published="2026-10-14", url="https://e/choices"),
            G.entry("x", "trade", "Trade minister visits partners", "press_release",
                    published="2026-10-14", url="https://e/trade"),
            G.entry("x", "pdf", "Annual report", "report", published="2026-10-14", url="https://e/r.pdf"),
        ]

    def _pages(self):
        return {"https://e/choices": CHOICES_PAGE,
                "https://e/trade": "<main><p>The minister met trade partners to discuss tariffs and ports.</p></main>"}

    def test_page_text_keeps_main_and_drops_scripts_navigation_and_footer(self):
        t = G.page_text(CHOICES_PAGE)
        self.assertIn("safe abortion products", t)
        self.assertNotIn("var x", t)
        self.assertNotIn("menu links", t)
        self.assertNotIn("footer text", t)

    def test_a_title_miss_found_in_the_text_is_stored_with_its_passage(self):
        conn, client = store(), PageClient(self._pages())
        listed, kept, _gaps = G.collect(conn, "zz", client, TODAY, log=lambda *a: None,
                                        mod=fake_module(self._fetch(self._entries())))
        self.assertEqual((listed, kept), (3, 1))
        row = conn.execute("SELECT * FROM gov_docs").fetchone()
        self.assertEqual((row["doc_id"], row["matched_in"], row["tier"]), ("x:choices", "text", 1))
        self.assertIn("safe abortion products", row["excerpt"])
        self.assertIn(1, json.loads(row["areas"]))
        # PDFs are not opened; pages are read without a raw-archive copy
        self.assertNotIn("https://e/r.pdf", [u for u, _a in client.asked])
        self.assertTrue(all(a is False for _u, a in client.asked))

    def test_a_page_is_read_once_until_its_date_changes(self):
        conn = store()
        first = PageClient(self._pages())
        G.collect(conn, "zz", first, TODAY, log=lambda *a: None, mod=fake_module(self._fetch(self._entries())))
        again = PageClient(self._pages())
        G.collect(conn, "zz", again, TODAY, log=lambda *a: None, mod=fake_module(self._fetch(self._entries())))
        self.assertEqual(again.asked, [])
        self.assertEqual(conn.execute("SELECT matched_in FROM gov_docs WHERE doc_id='x:choices'").fetchone()[0],
                         "text")
        moved = self._entries()
        moved[1] = dict(moved[1], published="2026-10-15")
        later = PageClient(self._pages())
        G.collect(conn, "zz", later, TODAY, log=lambda *a: None, mod=fake_module(self._fetch(moved)))
        self.assertEqual([u for u, _a in later.asked], ["https://e/trade"])

    def test_a_failed_page_is_tried_again_and_costs_nothing_else(self):
        conn = store()
        G.collect(conn, "zz", PageClient({}), TODAY, log=lambda *a: None,
                  mod=fake_module(self._fetch(self._entries())))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM gov_doc_text_reads").fetchone()[0], 0)
        G.collect(conn, "zz", PageClient(self._pages()), TODAY, log=lambda *a: None,
                  mod=fake_module(self._fetch(self._entries())))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM gov_docs").fetchone()[0], 1)

    def test_heading_matches_and_mirrors_are_not_read(self):
        conn, client = store(), PageClient(self._pages())
        e = G.entry("x", "a", "Consultation on assisted dying for terminally ill adults", "consultation",
                    published="2026-10-01", closing_date="2026-11-20", url="https://e/a")
        G.collect(conn, "zz", client, TODAY, log=lambda *a: None, mod=fake_module(self._fetch([e])))
        self.assertEqual(client.asked, [])
        self.assertEqual(conn.execute("SELECT matched_in FROM gov_docs").fetchone()[0], "heading")
        mirror = types.SimpleNamespace(CC="zz", TAXONOMIES=(("taxonomy.yaml", None),), SOURCES=(
            G.Source(code="m", name="Mirror", mirror=lambda conn, cc, today: G.fetched(self._entries())),))
        G.collect(conn, "zz", client, TODAY, log=lambda *a: None, mod=mirror)
        self.assertEqual(client.asked, [])

    def test_reads_are_capped_newest_first(self):
        many = [G.entry("x", "n%03d" % i, "Trade minister visits partner %d" % i, "press_release",
                        published="2026-10-%02d" % (1 + i % 15), url="https://e/n%d" % i) for i in range(90)]
        conn, client = store(), PageClient({})
        G.collect(conn, "zz", client, TODAY, log=lambda *a: None, mod=fake_module(self._fetch(many)))
        self.assertEqual(len(client.asked), G.TEXT_READS_PER_SOURCE)

    def test_laws_listing_pages_and_skip_terms_are_not_text_matches(self):
        page = "<main><p>Access to high-quality contraceptives and safe abortion products will be expanded.</p></main>"
        entries = [
            G.entry("x", "law", "Act on public procurement", "law", published="2026-10-14", url="https://e/law"),
            G.entry("x", "c1", "Consultation on water quality", "consultation", published="2026-10-14",
                    closing_date="2026-11-30", url="https://e/list"),
            G.entry("x", "c2", "Consultation on noise limits", "consultation", published="2026-10-14",
                    closing_date="2026-11-30", url="https://e/list"),
        ]
        conn, client = store(), PageClient({"https://e/law": page, "https://e/list": page})
        G.collect(conn, "zz", client, TODAY, log=lambda *a: None, mod=fake_module(self._fetch(entries)))
        self.assertEqual(client.asked, [])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM gov_docs").fetchone()[0], 0)
        self.assertEqual(G.TEXT_SKIP_TERMS & {"transition"}, {"transition"})

    def test_reads_stop_at_the_time_budget(self):
        entries = [{"doc_id": "x:%d" % i, "url": "https://e/%d" % i} for i in range(20)]
        client = PageClient({})
        self.assertEqual(G.read_texts(client, "zz-govdocs-x", entries, budget=-1), {})
        self.assertEqual(client.asked, [])                  # nothing started past the budget
        self.assertEqual(len(G.read_texts(client, "zz-govdocs-x", entries, budget=60)), 20)

    def test_the_country_edition_quotes_the_passage(self):
        from src import country_countdown as ccd
        conn = store()
        G.collect(conn, "zz", PageClient(self._pages()), TODAY, log=lambda *a: None,
                  mod=fake_module(self._fetch(self._entries())))
        country = types.SimpleNamespace(cc="zz", name="Testland")
        pubs, _note = ccd.publications(conn, country, "2026-10-09", TODAY)
        md = ccd.render_publications(pubs, country)
        self.assertIn("New support to help millions of women", md)
        self.assertIn('  - In the text: "', md)
        self.assertIn("safe abortion products", md)


class RendererContractTests(unittest.TestCase):
    """The names the country countdown reads (keep them stable)."""

    def test_publications_and_drafts_in_preparation(self):
        def fetch(client, today, log):
            return G.fetched([
                G.entry("x", "p", "Report on abortion statistics", "publication", published="2026-10-10"),
                G.entry("x", "d", "Draft bill on surrogacy", "bill_draft", published="2026-10-10"),
                G.entry("x", "c", "Consultation on euthanasia", "consultation", published="2026-10-10",
                        closing_date="2026-11-01"),
            ])
        conn = store()
        G.collect(conn, "zz", None, TODAY, log=lambda *a: None, mod=fake_module(fetch))
        tiers = {r["doc_id"]: r["tier"] for r in conn.execute("SELECT doc_id, tier FROM gov_docs")}
        pubs = [r["doc_id"] for r in G.publication_rows(conn, "zz", "2026-10-01", TODAY)]
        self.assertEqual(pubs, ["x:p"] if tiers.get("x:p") == 1 else [])
        self.assertEqual([r["doc_id"] for r in G.in_preparation_rows(conn, "zz", "2026-10-01", TODAY)],
                         ["x:d"])
        self.assertEqual([r["doc_id"] for r in G.deadline_rows(conn, "zz", TODAY, "2026-12-31")], ["x:c"])
        for name in ("deadline_rows", "publication_rows", "in_preparation_rows", "coverage_lines"):
            self.assertTrue(callable(getattr(G, name)))


class RobotsTests(unittest.TestCase):
    """A reader fetches through the guarded client: a disallowed page is a gap."""

    def run_with(self, robots):
        from tests.robots_fakes import guarded_api

        class Inner:
            asked = []

            def get_text(self, url, feed, slug, *a, **kw):
                self.asked.append(url)
                return "Consultation on abortion services|2026-11-30"

        inner = Inner()
        inner.asked = []
        client, _ = guarded_api(inner, {"ex.gov": robots}, "country-gov-docs")

        def fetch(client, today, log):
            title, close = client.get_text("https://ex.gov/consultations", "f", "s").split("|")
            return G.fetched([G.entry("x", "1", title, "consultation", published=today,
                                      closing_date=close)])
        conn = store()
        got = G.collect(conn, "zz", client, TODAY, log=lambda *a: None, mod=fake_module(fetch))
        return got, inner, conn

    def test_disallowed_is_a_gap_and_never_fetched(self):
        (listed, kept, gaps), inner, conn = self.run_with("User-agent: *\nDisallow: /consultations\n")
        self.assertEqual((listed, kept, gaps), (0, 0, 1))
        self.assertEqual(inner.asked, [])
        self.assertIn("robots.txt disallows", conn.execute("SELECT detail FROM gaps").fetchone()[0])

    def test_allowed_is_read(self):
        (listed, kept, gaps), inner, _ = self.run_with(404)
        self.assertEqual((listed, kept, gaps), (1, 1, 0))
        self.assertEqual(inner.asked, ["https://ex.gov/consultations"])


class UsMirrorTests(unittest.TestCase):
    def test_proposed_rules_become_deadlines(self):
        conn = store()
        rows = [
            ("2026-20277", "Proposed Rule", None, "Federal Scholarship Tax Credit", "abs", "Proposed rule.",
             json.dumps(["Treasury Department"]), "2026-10-02", "2026-12-01", "https://fr/a", "[6]",
             '["scholarship"]', 2),
            ("2026-1", "Rule", None, "Hospice wage index", None, "Final rule.", "[]", "2026-09-01", None,
             None, "[2]", "[]", 2),
            ("2026-2", "Rule", None, "Recodification of Title IX Rules", None, "Final rule.", "[]",
             "2026-09-01", None, None, "[5]", "[]", 1),
            ("2025-1", "Proposed Rule", None, "Old", None, None, "[]", "2025-01-01", "2025-02-01", None,
             "[1]", "[]", 1),
        ]
        conn.executemany("INSERT INTO us_fr_documents (document_number, doc_type, subtype, title, abstract, "
                         "action, agencies, publication_date, comments_close_on, html_url, areas, "
                         "matched_terms, tier) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)
        G.collect(conn, "us", None, TODAY, log=lambda *a: None)
        got = {r["doc_id"]: dict(r) for r in conn.execute("SELECT * FROM gov_docs WHERE cc='us'")}
        self.assertEqual(set(got), {"fr:2026-20277", "fr:2026-2"})
        self.assertEqual(got["fr:2026-20277"]["doc_type"], "regulation_draft")
        self.assertEqual(got["fr:2026-20277"]["closing_date"], "2026-12-01")
        self.assertEqual(got["fr:2026-20277"]["body"], "Treasury Department")
        self.assertEqual(got["fr:2026-2"]["doc_type"], "regulation")
        self.assertEqual([d["doc_id"] for d in G.deadline_rows(conn, "us", TODAY, "2026-12-31")],
                         ["fr:2026-20277"])

    def test_an_empty_mirror_is_a_gap(self):
        conn = store()
        _l, _k, gaps = G.collect(conn, "us", None, TODAY, log=lambda *a: None)
        self.assertEqual(gaps, 1)


if __name__ == "__main__":
    unittest.main()
