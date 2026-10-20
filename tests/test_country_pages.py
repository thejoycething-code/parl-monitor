"""The country editions' reference pages (src/country_pages.py).

Christopher, 20 October 2026: every country section of the staff site gets
the UK section's issue pages, petitions, questions and answers, 5CA pages,
debate packs, archive and search, drawn by the UK's renderers, linked from
the country's sidebar only when the country has the page, a section with no
data left out or said to be not collected, and the UK pages byte for byte
as they were. These tests build from a small fixture store and fixture
5CA sheets and packs, never the real store."""

import datetime
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import country_home, country_pages, country_site, debate_packs, home_page, intel, site_search  # noqa: E402

TODAY = datetime.date(2026, 10, 20)
SITE = os.path.join(ROOT, "partner_site")


def _labels():
    return intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml"))


def _on(value):
    return mock.patch.dict(os.environ, {country_site.SWITCH: value})


CSV_HEAD = "Decision-Maker,++,+,0,-,--,Target (Y/N),Based on,Confidence,Evidence items,Profile,Comments,Party,Where\n"


def _store(path):
    conn = sqlite3.connect(path)
    conn.executescript("""
    CREATE TABLE country_petitions (cc TEXT, item_id TEXT, source TEXT, kind TEXT, title TEXT, status TEXT,
      opened TEXT, closes TEXT, signatures INTEGER, url TEXT, areas TEXT, watch_keys TEXT, first_seen TEXT,
      last_seen TEXT, body TEXT);
    CREATE TABLE country_petition_snapshots (cc TEXT, item_id TEXT, captured_at TEXT, signatures INTEGER);
    CREATE TABLE pq_answers (cc TEXT, question_key TEXT, status TEXT, question_text TEXT, answer_text TEXT,
      answered TEXT, due TEXT, ministry TEXT, answered_by TEXT, asker TEXT, url TEXT, key_line TEXT, areas TEXT,
      tier INTEGER);
    CREATE TABLE gov_docs (cc TEXT, doc_id TEXT, title TEXT, doc_type TEXT, body TEXT, published TEXT,
      closing_date TEXT, url TEXT, areas TEXT);
    """)
    conn.executemany("INSERT INTO country_petitions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", [
        ("pl", "k:1", "k", "consultation", "Projekt ustawy o ochronie życia", "ACTIVE", "2026-10-01", "2026-11-07",
         1200, "https://example.pl/1", "[1]", "[]", "2026-10-01", "2026-10-18", None),
        ("pl", "k:2", "k", "petition", "Migracja petycja", "ACTIVE", None, None, 50, "https://example.pl/2",
         "[11]", "[]", "2026-10-01", "2026-10-18", None),
        ("pl", "k:3", "k", "petition", "Old one", "closed", None, None, 10, "https://example.pl/3",
         "[1]", "[]", "2026-01-01", "2026-03-01", None)])
    conn.execute("INSERT INTO country_petition_snapshots VALUES ('pl','k:1','2026-10-11',1000)")
    conn.execute("INSERT INTO pq_answers VALUES ('pl','I 10/1','answered','Pytanie o aborcję','Długa odpowiedź.',"
                 "'2026-10-07',NULL,'Minister Zdrowia',NULL,'Posłanka X','https://example.pl/q1',"
                 "'Ministerstwo nie planuje zmian.','[1]',1)")
    conn.execute("INSERT INTO gov_docs VALUES ('pl','d1','Rozporządzenie w sprawie aborcji','regulation',"
                 "'Ministerstwo Zdrowia','2026-09-01',NULL,'https://example.pl/d1','[1]')")
    conn.commit()
    conn.row_factory = sqlite3.Row
    return conn


class Build(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.site = os.path.join(cls.tmp, "site")
        os.makedirs(cls.site)
        cls.fca = os.path.join(cls.tmp, "5ca")
        os.makedirs(cls.fca)
        with open(os.path.join(cls.fca, "pl-5ca-sejm-abortion.csv"), "w", encoding="utf-8") as h:
            h.write(CSV_HEAD + "Anna Nowak (PiS),1,,,,,,a vote,strong,3,,,PiS,\n"
                    "Jan Kowalski (KO),,,,,1,,a vote,strong,2,,,KO,\n"
                    "Ewa Byla (KO) [FORMER],,,,,1,,a vote,strong,2,,,KO,\n"
                    "\"Totals - 2 sitting decision-makers\",1,0,0,0,1,,,,,,,,\n")
        with open(os.path.join(cls.fca, "pl-5ca-sejm-migration.csv"), "w", encoding="utf-8") as h:
            h.write(CSV_HEAD + "Anna Nowak (PiS),1,,,,,,a vote,strong,3,,,PiS,\n")
        cls.packs = os.path.join(cls.tmp, "packs")
        for slug, sample in (("pl-2026-10-14-ustawa-o-zyciu", False), ("pl-2026-10-30-probka", True)):
            os.makedirs(os.path.join(cls.packs, slug))
            with open(os.path.join(cls.packs, slug, "pack.json"), "w", encoding="utf-8") as h:
                json.dump({"cc": "pl", "date": slug[3:13], "sample": sample, "title": "Pack " + slug,
                           "areas": [1], "chamber": "sejm", "speakers": ["A", "B"]}, h)
            with open(os.path.join(cls.packs, slug, "pack.md"), "w", encoding="utf-8") as h:
                h.write("# Pack\n\n## Głosowania\n\nNic.\n")
        cls.eds = os.path.join(cls.tmp, "editions")
        os.makedirs(cls.eds)
        for date, text in (("2026-10-11", "# Poland Monitor\n\nOld week.\n"), ("2026-10-18", "# Poland Monitor\n\nThis week.\n"),
                           ("2026-10-04", "# Poland Monitor\n\nSAMPLE EDITION\n")):
            with open(os.path.join(cls.eds, "pl-monitor-{0}.md".format(date)), "w", encoding="utf-8") as h:
                h.write(text)
        cls.conn = _store(os.path.join(cls.tmp, "store.db"))
        tracker = [{"id": "pl-10-611", "type": "bill", "cc": "pl", "title": "Projekt ustawy - Kodeks karny",
                    "url": "https://example.pl/b", "areas": ["Abortion"], "where": "Poland", "stage": "Komisja",
                    "next": "2026-10-28", "next_label": "Drugie czytanie", "date": "2026-10-08", "keys": ["10/611"]}]
        cls.gathered = [
            {"cc": "pl", "kind": "vote", "key": "pl-10-65-10", "date": "2026-09-17", "title": "Głosowanie nad ustawą",
             "url": "https://example.pl/v", "areas": [1], "lines": ["Tally: 232 for, 199 against"],
             "meaning": {"yes": "To pass the bill."}},
            {"cc": "pl", "kind": "moved", "key": "10/611", "date": "2026-10-08", "title": "Projekt ustawy - Kodeks karny",
             "url": "https://example.pl/b", "areas": [1], "takeaway": "In committee"},
            {"cc": "pl", "kind": "vote", "key": "pl-10-65-11", "date": "2026-09-17", "title": "Migration vote",
             "areas": [11], "lines": []}]
        with _on("pl"):
            country_site.use_site(cls.site)
            cls.res = country_pages.build(cls.site, cls.conn, "pl", TODAY, _labels(), tracker, cls.gathered,
                                          cls.eds, cls.fca, cls.packs)
            cls.side = home_page.sidebar("home", None, None, country_site.edition("pl"))

    @classmethod
    def tearDownClass(cls):
        cls.conn.close()
        country_site.use_site(SITE)
        shutil.rmtree(cls.tmp)

    def read(self, *rel):
        with open(os.path.join(self.site, "pl", *rel), encoding="utf-8") as h:
            return h.read()

    def test_files_and_no_migration(self):
        for rel in ("issues.html", "issue-abortion.html", "petitions.html", "questions.html",
                    "5ca-sheets-sejm.html", "5ca-matrix-sejm.html", "5ca-chamber-sejm.html", "debate-packs.html",
                    "archive/index.html", "archive/2026-10-18.html"):
            self.assertTrue(os.path.exists(os.path.join(self.site, "pl", rel)), rel)
        self.assertFalse(os.path.exists(os.path.join(self.site, "pl", "issue-migration.html")))
        self.assertNotIn("Migration", self.read("issues.html"))

    def test_issue_page(self):
        page = self.read("issue-abortion.html")
        for text in ("Bills we track (1)", "Projekt ustawy - Kodeks karny", "2026-10-28: Drugie czytanie",
                     "Recorded votes (1)", "232 for, 199 against", "To pass the bill.", "not decided",
                     "Questions and answers (1)", "Ministerstwo nie planuje zmian.", "Petitions (1)",
                     "Government publications (1)", "Rozporządzenie w sprawie aborcji"):
            self.assertIn(text, page)
        self.assertNotIn("Migration vote", page)
        self.assertIn("Not collected for Poland", page)          # secondary legislation, debates
        self.assertIn('href="/pl/issues.html" class="on"', page)

    def test_petitions_page(self):
        page = self.read("petitions.html")
        self.assertIn("Projekt ustawy o ochronie życia", page)
        self.assertIn("+200", page)                              # the movement since the last snapshot
        self.assertNotIn("Migracja petycja", page)               # migration only: hidden
        self.assertNotIn("Old one", page)                        # no longer listed by its platform

    def test_questions_page(self):
        page = self.read("questions.html")
        self.assertIn("Minister Zdrowia", page)
        self.assertIn("“Ministerstwo nie planuje zmian.”", page)
        self.assertNotIn("Długa odpowiedź", page)               # the key line, never the whole answer

    def test_5ca(self):
        page = self.read("5ca-sheets-sejm.html")
        self.assertIn("Anna Nowak", page)
        self.assertNotIn("Ewa Byla", page)                       # a former member is not counted
        import re
        data = json.loads(re.search(r"const DATA = (\{.*?\});\n", page).group(1))
        self.assertEqual(sorted(m["n"] for m in data["members"]), ["Anna Nowak", "Jan Kowalski"])   # no totals row
        self.assertIn('" members"', page)
        self.assertNotIn("await postcode(q.value)", page)
        self.assertIn("Sejm &middot;", page)
        self.assertIn("<option value=\"1\">Abortion</option>", page)
        self.assertNotIn("Migration</option>", page)
        self.assertIn('const WHO = "members";', self.read("5ca-chamber-sejm.html"))
        self.assertIn('class="fca-bar"', page)
        self.assertIn('href="/pl/5ca-matrix-sejm.html"', page)
        self.assertEqual(self.res["pages"]["5ca"], 3)

    def test_packs_leave_out_samples(self):
        page = self.read("debate-packs.html")
        self.assertIn("Pack pl-2026-10-14-ustawa-o-zyciu", page)
        self.assertIn('href="/pl/debate-packs/pl-2026-10-14-ustawa-o-zyciu.html"', page)
        self.assertNotIn("probka", page)
        self.assertIn("One pack per key debate in Poland", page)

    def test_archive(self):
        index = self.read("archive", "index.html")
        self.assertIn("/pl/archive/2026-10-18.html", index)
        self.assertIn("/pl/archive/2026-10-11.html", index)
        self.assertNotIn("2026-10-04", index)                    # a sample edition
        self.assertEqual(self.res["archive"], ["2026-10-18", "2026-10-11"])
        self.assertIn("/pl/archive/", country_pages.archive_nav("pl", self.res["archive"]))

    def test_sidebar_links_only_the_pages_there(self):
        for href in ('href="/pl/issues.html"', 'href="/pl/petitions.html"', 'href="/pl/questions.html"',
                     'href="/pl/5ca-sheets-sejm.html"', 'href="/pl/debate-packs.html"'):
            self.assertIn(href, self.side)
        self.assertNotIn("Debate packs (UK)", self.side)
        with _on("pl"):
            country_site.use_site(os.path.join(self.tmp, "empty"))
            try:
                bare = home_page.sidebar("home", None, None, country_site.edition("pl"))
            finally:
                country_site.use_site(self.site)
        self.assertNotIn('href="/pl/issues.html"', bare)
        self.assertIn("Debate packs (UK)", bare)

    def test_search_rows(self):
        kinds = {r["k"] for r in self.res["search"]}
        self.assertTrue({"Issue", "Petition", "Question", "Member", "Event"} <= kinds)
        self.assertTrue(all(r["u"].startswith("/pl/") for r in self.res["search"]))


class Verdicts(unittest.TestCase):
    def test_no_table_no_verdict(self):
        conn = sqlite3.connect(":memory:")
        self.assertIsNone(country_pages.verdict_source(conn))
        self.assertEqual(country_pages.verdicts(conn, ("pl",)), {})

    def test_a_stored_verdict_is_shown(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE country_vote_verdicts (cc TEXT, division_key TEXT, verdict TEXT)")
        conn.execute("INSERT INTO country_vote_verdicts VALUES ('pl', 'pl-10-65-10', 'against us')")
        vmap = country_pages.verdicts(conn, ("pl",))
        data = country_pages.issue_data(1, "Abortion", [], [
            {"cc": "pl", "kind": "vote", "key": "pl-10-65-10", "date": "2026-09-17", "title": "V", "areas": [1],
             "lines": []}], [], [], [], [], vmap, TODAY)
        self.assertEqual(data["votes"][0]["verdict"], "against us")
        self.assertIn("| against us |", country_pages.issue_page(data, "Abortion", "Poland", TODAY))

    def test_an_automatic_verdict_says_so(self):
        # 20 October 2026, branch country-verdicts: the vote_verdicts table is
        # read through src/vote_verdicts.combined, and an automatic verdict is
        # always worded as one.
        from src import vote_verdicts as vv
        conn = sqlite3.connect(":memory:")
        vv.ensure_table(conn)
        conn.execute("INSERT INTO vote_verdicts (cc, division_key, with_us_side, basis, confidence, "
                     "reason, positions_version) VALUES ('pl', 'pl-zz-test-1', 'no', 'judge', "
                     "'medium', 'Judge: x.', '1')")
        vmap = country_pages.verdicts(conn, ("pl",))
        self.assertEqual(vmap[("pl", "pl-zz-test-1")],
                         "with us: Przeciw (automatic, not signed off; judge, medium confidence)")
        self.assertEqual(country_pages.verdict_words("pl", {"side": "yes", "automatic": False,
                                                             "basis": "signed reading"}),
                         "with us: Za (signed reading)")


class UKUnchanged(unittest.TestCase):
    """The UK pages are byte for byte what they were."""

    def test_uk_search_index(self):
        rows = site_search.build(SITE, None)
        with open(os.path.join(SITE, "search.json"), encoding="utf-8") as h:
            committed = [r for r in json.load(h) if r["k"] not in ("MP", "Peer")]
        self.assertEqual(rows, committed)

    def test_uk_pages_never_get_a_country_toolbar(self):
        with _on("all"):
            for path in list(home_page.FCA_VIEWS) + ["issues.html", "petitions.html", "ca-votes.html"]:
                page = '<div class="cgo-main">x</div>'
                self.assertEqual(country_site.fca_bar(page, path), page, path)

    def test_every_committed_page_wraps_as_without_the_country_toolbar(self):
        pages = []
        for base, _dirs, files in os.walk(SITE):
            if os.path.relpath(base, SITE).startswith((".vercel", "logos", "brand", "portraits")):
                continue
            pages += [os.path.join(base, f) for f in files if f.endswith(".html")]
        with _on("all"):
            for p in pages:
                rel = os.path.relpath(p, SITE).replace(os.sep, "/")
                with open(p, encoding="utf-8") as handle:
                    page = handle.read()
                now = home_page.wrap(page, rel)
                with mock.patch.object(country_site, "fca_bar", lambda page, path: page):
                    before = home_page.wrap(page, rel)
                self.assertEqual(now, before, rel)

    def test_home_questions_window_unchanged(self):
        import inspect
        self.assertEqual(inspect.signature(country_home.question_rows).parameters["days"].default,
                         country_home.QUESTIONS_DAYS)


class TemplateAnchors(unittest.TestCase):
    """Every UK string a country page rewrites is still in the UK template."""

    def test_5ca_templates(self):
        web, matrix = country_pages._tools()
        for old, _new in country_pages.FCA_SWAPS_SHEETS:
            self.assertIn(old, web.PAGE)
        self.assertIn(country_pages.SHEETS_NOTE_UK, web.PAGE)
        with open(matrix.TEMPLATE, encoding="utf-8") as h:
            page = h.read()
        for old, _new in country_pages.FCA_SWAPS_MATRIX:
            self.assertIn(old, page)
        with open(web.CHAMBER_TEMPLATE, encoding="utf-8") as h:
            page = h.read()
        for old, _new in country_pages.FCA_SWAPS_CHAMBER:
            self.assertIn(old, page)

    def test_debate_packs_library(self):
        page = debate_packs.render([], None, "", {})
        self.assertIn("UK packs only for now.", page)
        self.assertIn("One pack per key debate in Parliament: the round-up", page)


if __name__ == "__main__":
    unittest.main()
