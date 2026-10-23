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


class EuFiveCA(unittest.TestCase):
    """The EU's one cross-issue 5CA grid (briefs/eu-5ca.csv, tools/make_eu_5ca.py)
    drawn as the other countries' 5CA pages (21 October 2026)."""

    SHEET = ('Decision-Maker,Country,Group,Column,Comments,"Evidence: A (2026-07-07); B (2026-07-08)"\n'
             "Christine ANDERSON,Germany,Europe of Sovereign Nations Group,++,,\n"
             'Marcin SYPNIEWSKI,Poland,Europe of Sovereign Nations Group,+,"CAPPED at +: x",\n'
             "Ana ABSENT,Spain,Renew Europe Group,0,,\n"
             "Jan VOTER,Czechia,Renew Europe Group,-,,\n"
             "Ola ONE [AUTOMATIC],Sweden,Renew Europe Group,+,\"AUTOMATIC (1 with, 0 against)\",\n"
             "Eva AGAINST,Ireland,The Left group in the European Parliament,--,,\n")

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.path = os.path.join(self.tmp, "eu-5ca.csv")
        with open(self.path, "w", encoding="utf-8") as h:
            h.write(self.SHEET)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_the_grid_is_one_chamber_with_column_0_left_out(self):
        chambers = country_pages.fiveca_sheets("eu", _labels(), self.tmp, eu_path=self.path)
        self.assertEqual(len(chambers), 1)
        ch = chambers[0]
        self.assertEqual((ch["key"], ch["name"], ch["areas"]), ("ep", "European Parliament", [("all", "All signed EP readings")]))
        rows = {r["name"]: r for r in ch["rows"]["all"]}
        self.assertNotIn("Ana ABSENT", rows)                      # attended no signed reading: not placed
        self.assertEqual(rows["Christine ANDERSON"]["col"], 0)
        self.assertEqual((rows["Christine ANDERSON"]["party"], rows["Christine ANDERSON"]["seat"]),
                         ("Europe of Sovereign Nations Group", "Germany"))
        self.assertEqual(rows["Eva AGAINST"]["col"], 4)
        self.assertIn("Ola ONE [AUTOMATIC]", rows)
        # Without the store, the least evidence the column needs.
        self.assertEqual([rows[n]["evidence"] for n in ("Christine ANDERSON", "Marcin SYPNIEWSKI", "Jan VOTER",
                                                       "Eva AGAINST")], [2, 1, 2, 1])

    def test_evidence_counts_come_from_the_store_when_it_is_there(self):
        conn = sqlite3.connect(":memory:")
        conn.executescript("""
        CREATE TABLE eu_meps (person_id TEXT, name TEXT, country TEXT, group_label TEXT);
        CREATE TABLE eu_divisions (vote_id TEXT, date TEXT, label TEXT);
        CREATE TABLE eu_votes (person_id TEXT, vote_id TEXT, position TEXT);
        INSERT INTO eu_meps VALUES ('1', 'Christine ANDERSON', 'Germany', 'ESN');
        """)
        signed = [{"vote_id": v} for v in ("a", "b", "c")]
        conn.executemany("INSERT INTO eu_votes VALUES ('1', ?, ?)",
                         [("a", "favor"), ("b", "favor"), ("c", "favor"), ("z", "favor"), ("b", "abstention")])
        tools = country_pages._tools()  # noqa: F841 -- puts tools/ on the path
        import make_eu_5ca
        with mock.patch.object(make_eu_5ca, "signed_divisions", return_value=signed), \
                mock.patch.object(make_eu_5ca, "automatic_divisions", return_value=[]):
            ch = country_pages.eu_sheet(self.path, conn)
        rows = {r["name"]: r["evidence"] for r in ch["rows"]["all"]}
        self.assertEqual(rows["Christine ANDERSON"], 3)

    def test_the_pages_are_drawn_from_the_uk_templates(self):
        ch = country_pages.eu_sheet(self.path)
        ch["key"] = "ep"
        pages = country_pages.fiveca_pages("eu", ch, TODAY)
        self.assertEqual(sorted(pages), ["5ca-chamber-ep.html", "5ca-matrix-ep.html", "5ca-sheets-ep.html"])
        page = pages["5ca-sheets-ep.html"]
        self.assertIn("European Parliament &middot;", page)
        self.assertIn('<option value="all">All signed EP readings</option>', page)
        self.assertIn("marked AUTOMATIC", page)
        self.assertNotIn(country_pages.SHEETS_NOTE_UK, page)
        self.assertIn("Christine ANDERSON", page)
        self.assertNotIn("Ana ABSENT", page)

    def test_the_published_sheet_places_members(self):
        ch = country_pages.eu_sheet()
        self.assertIsNotNone(ch)
        self.assertGreater(len(ch["rows"]["all"]), 600)

    def test_no_sheet_no_chamber(self):
        self.assertIsNone(country_pages.eu_sheet(os.path.join(self.tmp, "none.csv")))
        self.assertEqual(country_pages.fiveca_sheets("pl", _labels(), self.tmp, eu_path=self.path), [])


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


def _vote(key, title, tally, group="B1", final=False, date="2026-06-20"):
    return {"cc": "fr", "kind": "vote", "key": key, "date": date, "title": title, "url": "https://example.fr/" + key,
            "areas": [2], "lines": ["Tally: " + tally], "group": group, "group_title": "Fin de vie", "final": final,
            "meaning": {"yes": "Yes to " + key}}


class VoteGroups(unittest.TestCase):
    """Christopher, 20 October 2026: France's assisted-dying page listed 396
    votes, one row per amendment. A bill with more than GROUP_OVER votes on a
    page is drawn one row per article, its votes in a <details>; final votes
    stay as their own rows above; a page without such a bill is unchanged."""

    REJ = "20 for, 50 against (scrutin public ordinaire); result as recorded: “rejeté”"
    ADO = "50 for, 20 against (scrutin public ordinaire); result as recorded: “adopté”"

    def votes(self):
        out = [_vote("a{0}".format(i), "l'amendement n° {0} de M. X à l'article 2 de la proposition".format(i),
                     self.REJ if i else self.ADO, date="2026-06-{0:02d}".format(10 + i)) for i in range(4)]
        out += [_vote("b{0}".format(i), "l'amendement n° 9{0} de Mme Y après l'article 3 de la proposition".format(i),
                      self.REJ) for i in range(2)]
        out += [_vote("c", "l'article 5 de la proposition", self.ADO),
                _vote("d", "la motion de rejet préalable", self.REJ),
                _vote("f", "l'ensemble de la proposition de loi", self.ADO, final=True, date="2026-07-15"),
                _vote("s", "un autre texte", self.REJ, group="B2")]
        return out

    def page(self, gathered, vmap=None):
        data = country_pages.issue_data(2, "Assisted dying", [], gathered, [], [], [], [], vmap or {}, TODAY)
        return data, country_pages.issue_html(data, "Assisted dying", "France", TODAY)

    def test_article_and_outcome_readings(self):
        va, vo = country_pages.vote_article, country_pages.vote_outcome
        self.assertEqual(va("l'amendement n° 636 de M. Renault après l'article 3 du projet de loi"), "After article 3")
        self.assertEqual(va("l’amendement n° 1345 à l’article 3 bis de la proposition"), "Article 3 bis")
        self.assertEqual(va("l'article 7 de la proposition de loi"), "Article 7")
        self.assertEqual(va("Em. 2.0.2 (1a parte) , D'Elia e altri"), "After article 2")
        self.assertEqual(va("Emm. 3.1 e 3.2"), "Article 3")
        self.assertIsNone(va("poprawka 1"))
        self.assertEqual(vo(self.REJ), "rejected")
        self.assertEqual(vo(self.ADO), "adopted")
        self.assertEqual(vo("0 for, 79 against; result as recorded: “Návrh neprešiel”"), "rejected")
        self.assertEqual(vo("78 for, 1 against; result as recorded: “Návrh prešiel”"), "adopted")
        self.assertEqual(vo("49 for, 209 against (Sénat, scrutin public)"), "rejected")   # no result stored: the tally
        self.assertIsNone(vo("10 for, 10 against"))
        self.assertIsNone(vo(""))

    def test_a_big_bill_is_grouped_by_article(self):
        data, page = self.page(self.votes())
        self.assertEqual(len(data["votes"]), 10)
        self.assertIn("Recorded votes (10)", page)
        self.assertIn("Final and whole-bill votes (1)", page)
        self.assertIn("l'ensemble de la proposition de loi", page.split("Final and whole-bill votes (1)")[1].split("<details>")[0])
        self.assertIn("Amendments and other votes, by bill and article (8 votes in 3 rows)", page)
        self.assertIn("Fin de vie (B1): 8 votes", page)
        self.assertIn("<span>Article 2</span><span>4</span><span>2026-06-10 to 2026-06-13</span>"
                      "<span>4 votes: 3 rejected, 1 adopted</span><span>not decided</span>", page)
        self.assertIn("<span>After article 3</span><span>2</span>", page)
        # two single votes (article 5, the motion) share one row rather than a row each
        self.assertIn("<span>{0}</span><span>2</span>".format(country_pages.OTHERS), page)
        self.assertEqual(page.count("<details>"), 3)
        self.assertIn("Yes to a2", page)                            # each vote's own row, inside its group
        self.assertIn('href="https://example.fr/a2"', page)
        self.assertIn("Other votes (1)", page)                      # a bill with one vote: as before
        self.assertIn("un autre texte", page.split("Other votes (1)")[1])
        self.assertNotIn(country_pages.VOTE_GROUPS_TOKEN, page)
        self.assertLess(page.index("Final and whole-bill votes (1)"), page.index('<div class="vg">'))

    def test_a_shared_verdict_is_shown_else_mixed(self):
        vs = self.votes()
        vmap = {("fr", "a{0}".format(i)): "with us: Contre (signed reading)" for i in range(4)}
        vmap[("fr", "b0")] = "with us: Contre (signed reading)"
        _data, page = self.page(vs, vmap)
        self.assertIn("<span>4 votes: 3 rejected, 1 adopted</span><span>with us: Contre (signed reading)</span>", page)
        self.assertIn("<span>2 votes: 2 rejected</span><span>mixed</span>", page)

    def test_a_small_page_is_drawn_as_before(self):
        vs = [v for v in self.votes() if v["key"] in ("a0", "a1", "c", "f", "s")]
        data, page = self.page(vs)
        self.assertIsNone(country_pages.group_votes(data["votes"]))
        self.assertNotIn("<details>", page)
        self.assertNotIn("Final and whole-bill votes", page)
        md = country_pages.issue_page(data, "Assisted dying", "France", TODAY)
        self.assertIn("| Date | Vote | Tally | What a Yes meant | Verdict |", md)
        self.assertEqual(md.count("| 2026-"), 5)

    def test_votes_without_a_bill_are_never_grouped(self):
        vs = [dict(v, group=None) for v in self.votes()]
        data, page = self.page(vs)
        self.assertIsNone(country_pages.group_votes(data["votes"]))
        self.assertNotIn("<details>", page)

    def test_the_amendment_text_names_the_article_when_the_title_does_not(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE amendment_text (cc TEXT, division_key TEXT, texts TEXT)")
        conn.execute("INSERT INTO amendment_text VALUES ('pl', 'p1', ?)",
                     (json.dumps([{"kind": "poprawka", "purpose": "w art. 12 ust. 2 nadać brzmienie"}]),))
        conn.execute("INSERT INTO amendment_text VALUES ('pl', 'p2', ?)",
                     (json.dumps([{"kind": "poprawka", "purpose": "skreślić pkt 3"}]),))
        got = country_pages.vote_articles(conn, [{"cc": "pl", "kind": "vote", "key": "p1", "group": "10/1"},
                                                 {"cc": "pl", "kind": "vote", "key": "p2", "group": "10/1"}])
        self.assertEqual(got, {("pl", "p1"): "Article 12", ("pl", "p2"): "poprawka, no article given"})
        self.assertEqual(country_pages.vote_articles(sqlite3.connect(":memory:"), []), {})


class GermanSections(unittest.TestCase):
    """Germany's own sections, moved from src/de_issuepages.py when the
    older /de-issues.html pages were retired (20 October 2026)."""

    def _conn(self):
        from src import db
        return db.init_db(db.connect(":memory:"))

    def _spoke(self, conn, pid, speaker, areas="[5]", stance=2, constituency=None, mandate_won=None):
        conn.execute("INSERT INTO de_members (person_id, name, party, parliament, constituency, mandate_won, "
                     "first_seen, last_seen) VALUES (?,?,'AfD','5',?,?,?,?)",
                     (pid, speaker, constituency, mandate_won, "2026-09-24", "2026-09-24"))
        conn.execute("INSERT INTO de_speeches (speech_id, protocol, date, speaker, party, role, person_id, excerpt, "
                     "text, areas, tier, first_seen, last_seen) VALUES (?,?,?,?,'AfD','member',?,'Etwas Gesagtes',"
                     "'...',?,1,?,?)", ("s" + pid, "21/94", "2026-09-10", speaker, pid, areas, "2026-09-24", "2026-09-24"))
        conn.execute("CREATE TABLE IF NOT EXISTS stance (ref TEXT PRIMARY KEY, stance INTEGER, why TEXT, model TEXT, "
                     "scored_at TEXT)")
        if stance is not None:
            conn.execute("INSERT INTO stance (ref, stance) VALUES (?,?)", ("de-speech:s" + pid, stance))
        conn.commit()

    def test_a_member_is_shown_the_seat_they_hold(self):
        seat = country_pages.de_seat
        self.assertEqual(seat("92 - Köln I (Bundestag 2025 - 2029)", "constituency"), "92 - Köln I (Bundestag 2025 - 2029)")
        self.assertEqual(seat("92 - Köln I (Bundestag 2025 - 2029)", "list"), "list (92 - Köln I)")
        self.assertEqual(seat(None, "list"), "list")
        self.assertEqual(seat("92 - Köln I", None), "-")             # not profiled: no seat claimed

    def test_the_page_reads_speakers_divisions_and_nothing_else(self):
        conn = self._conn()
        self._spoke(conn, "1", "Fabian Jacobi", constituency="92 - Köln I (Bundestag 2025 - 2029)", mandate_won="list")
        self._spoke(conn, "2", "Ein Mitglied", stance=None)
        self._spoke(conn, "3", "Anderes Thema", areas="[1]")
        conn.execute("INSERT INTO de_divisions (vote_id, parliament, parliament_label, date, label, yes, no, areas, "
                     "tier, first_seen, last_seen) VALUES ('v1','13','Bayern','2025-07-24','Keine Liberalisierung',"
                     "110,36,'[5]',1,'2026-09-24','2026-09-24')")
        conn.commit()
        text = country_pages.german_extra(conn, 5, "Sex based rights", TODAY)
        self.assertTrue(text.startswith("## Who has spoken (2)"))
        self.assertIn("list (92 - Köln I)", text)
        self.assertIn("not yet scored", text)                         # never read as neutral
        self.assertNotIn("Anderes Thema", text)                       # another area
        self.assertIn("No verdicts", text)
        self.assertIn("110 yes / 36 no", text)
        self.assertEqual(country_pages.german_extra(self._conn(), 1, "Abortion", TODAY), "")


class RetiredGermanPages(unittest.TestCase):
    """The older German issue pages are gone and their addresses redirect,
    permanently, to the Germany edition's own pages."""

    OLD = ("abortion", "assisted-dying", "conversion-practices", "free-speech-online-safety", "freedom-of-religion",
           "gender-medicine-children", "marriage-family", "organ-donation", "parental-rights-education",
           "prostitution", "sex-based-rights", "surrogacy-embryology")

    def test_every_old_address_redirects_to_the_page_for_its_area(self):
        from src import partner
        got = dict(partner.DE_ISSUE_REDIRECTS)
        self.assertEqual(got.pop("/de-issues.html"), "/de/issues.html")
        self.assertEqual(sorted(got), sorted("/de-issue-{0}.html".format(s) for s in self.OLD))
        old_names = intel.area_names(os.path.join(ROOT, "config", "taxonomy-de.yaml"))
        labels = _labels()
        for area, name in old_names.items():
            if area in country_pages.HIDDEN:
                continue
            source = "/de-issue-{0}.html".format(country_pages.slug(name))
            self.assertEqual(got[source], "/de/issue-{0}.html".format(country_pages.slug(labels[area])), source)

    def test_the_committed_vercel_json_carries_them(self):
        from src import partner
        with open(os.path.join(SITE, "vercel.json"), encoding="utf-8") as h:
            committed = h.read()
        self.assertEqual(committed, partner.vercel_json())
        conf = json.loads(committed)
        self.assertEqual((conf["version"], conf["public"], conf["github"]), (2, False, {"enabled": False}))
        # The retired German addresses are permanent; the /uk/ alias of the
        # root is not (23 October 2026: Chris, the UK dashboard as the template).
        self.assertTrue(all(r["permanent"] for r in conf["redirects"] if r["source"].startswith("/de-")))
        self.assertEqual([(r["source"], r["destination"], r["permanent"]) for r in conf["redirects"]
                          if not r["source"].startswith("/de-")],
                         [("/uk", "/", False), ("/uk/:path*", "/:path*", False)])

    def test_the_old_pages_are_gone_and_nothing_links_them(self):
        names = os.listdir(SITE)
        self.assertEqual([n for n in names if n.startswith("de-issue")], [])
        for rel in ("issues.html", "edition.html"):
            with open(os.path.join(SITE, rel), encoding="utf-8") as h:
                page = h.read()
            self.assertNotIn('href="/de-issue', page, rel)
            self.assertIn('href="/de/issues.html"', page, rel)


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



class DebateToday(unittest.TestCase):
    """21 October 2026 (UK-parity package 15): the same-day countries get the
    UK's debate-today.json shape, with the 16:45 read (data/debate-today/<cc>.json)
    as `live`; the others get none."""

    def setUp(self):
        from src import agenda, country_live
        self.tmp = tempfile.mkdtemp()
        self.feeds = os.path.join(self.tmp, "debate-today")
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        agenda.ensure_schema(self.conn)
        rows = (("nl", "p1", "2026-10-22", "Plenair", "Initiatiefwetsvoorstel euthanasie", "[2]", 1, "[]"),
                ("nl", "p2", "2026-10-23", "Plenair", "Begroting Infrastructuur", "[]", None, "[]"),
                ("nl", "p3", "2026-11-05", "Plenair", "Te laat", "[2]", 1, "[]"),
                ("nl", "p4", "2026-10-21", "Commissie", "Gewatcht punt", "[]", None, '["36123"]'))
        for cc, iid, date, body, title, areas, tier, watch in rows:
            self.conn.execute("INSERT INTO country_agenda (cc, item_id, date, body, title, areas, tier, "
                              "watch_keys, url) VALUES (?,?,?,?,?,?,?,?,?)",
                              (cc, iid, date, body, title, areas, tier, watch, "https://example.nl/" + iid))
        country_live.write_feed({"cc": "nl", "date": "2026-10-20", "documents": 3, "published": True,
                                 "debates": [{"title": "Debat", "speakers": 6, "areas": [2]}],
                                 "key": {"title": "Debat", "speakers": 6, "areas": [2]}}, self.feeds)

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.tmp)

    def test_feed_for_a_same_day_country(self):
        packs = [(None, {"date": "2026-10-19", "slug": "nl-2026-10-19-x", "title": "X", "place": "Tweede Kamer",
                         "speakers": 5, "blank": 0, "yes": 2, "parts": ["Pack"]}),
                 (None, {"date": "2026-09-01", "slug": "nl-2026-09-01-y", "title": "Y", "place": "Tweede Kamer",
                         "speakers": 5, "blank": 0, "yes": 2, "parts": ["Pack"]})]
        feed = country_pages.debate_today(self.conn, "nl", TODAY, packs, self.feeds)
        self.assertEqual(feed["built"], "2026-10-20")
        self.assertEqual([e["title"] for e in feed["events"]],
                         ["Gewatcht punt", "Initiatiefwetsvoorstel euthanasie"])
        self.assertEqual(feed["events"][1]["dates"], ["2026-10-22"])
        self.assertTrue(feed["events"][0]["watched"])
        self.assertEqual([p["slug"] for p in feed["packs"]], ["nl-2026-10-19-x"])
        self.assertEqual(feed["live"]["key"]["title"], "Debat")
        self.assertIsNone(feed["note"])
        json.dumps(feed)

    def test_stale_read_left_out(self):
        later = TODAY + datetime.timedelta(days=5)
        feed = country_pages.debate_today(self.conn, "nl", later, [], self.feeds)
        self.assertIsNone(feed["live"])
        self.assertIn("No same-day read", feed["note"])

    def test_no_feed_without_a_same_day_source(self):
        self.assertIsNone(country_pages.debate_today(self.conn, "pl", TODAY, [], self.feeds))

    def test_the_build_writes_it_and_clear_removes_it(self):
        site = os.path.join(self.tmp, "site")
        with _on("nl"):
            country_site.use_site(site)
            try:
                res = country_pages.build(site, self.conn, "nl", TODAY, _labels(), [], [],
                                          os.path.join(self.tmp, "none"), os.path.join(self.tmp, "none"),
                                          os.path.join(self.tmp, "none"), feed_dir=self.feeds)
            finally:
                country_site.use_site(SITE)
        path = os.path.join(site, "nl", "debate-today.json")
        self.assertIn(path, res["files"])
        self.assertEqual(res["pages"]["debate today"], 1)
        with open(path, encoding="utf-8") as h:
            self.assertEqual(json.load(h)["live"]["date"], "2026-10-20")
        country_pages.clear(site, "nl")
        self.assertFalse(os.path.exists(path))


if __name__ == "__main__":
    unittest.main()
