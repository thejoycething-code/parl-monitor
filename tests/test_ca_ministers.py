"""Canada's Ministers page (28 October 2026): src/ca_ministers.py (parse, match,
store), tools/pull_ca_ministers.py (gaps keep rows) and
src/country_ministers_page.py, on the House's and the PMO's own pages as
read on 28 October 2026 (tests/fixtures/ca_ministers/). No network."""

import datetime
import gzip
import os
import re
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import ca_ministers as cm, ca_store, country_ministers_page as cmp, country_site, db  # noqa: E402
from src.http import FetchError  # noqa: E402
import pull_ca_ministers as pull  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "ca_ministers")
STAMP = "2026-10-28T11:00:00+00:00"
TODAY = datetime.date(2026, 10, 28)


def fixture(name):
    with gzip.open(os.path.join(FIX, name + ".gz"), "rt", encoding="utf-8") as fh:
        return fh.read()


PAGES = {cm.MINISTRY_URL: "ministries.xml", cm.PS_URL: "parliamentary-secretaries.xml",
         cm.PM_BASE + "/en/cabinet": "pm-cabinet.html",
         cm.PM_BASE + "/en/secretaries-state": "pm-secretaries-state.html",
         cm.PM_BASE + "/en/parliamentary-secretaries": "pm-parliamentary-secretaries.html",
         cm.SHADOW_URL: "cpc-shadow-cabinet.html"}


class Client:
    """Canned answers; `refuse` URLs raise as a 403 would, `swap` replaces a body."""

    def __init__(self, refuse=(), swap=None):
        self.refuse, self.swap, self.asked = set(refuse), dict(swap or {}), []

    def get_text(self, url, feed, slug, **_kw):
        self.asked.append(url)
        if url in self.refuse:
            raise FetchError(url, feed, slug, 1, "HTTP Error 403: Forbidden")
        if url in self.swap:
            return self.swap[url]
        return fixture(PAGES[url])


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    ca_store.ensure_schema(conn)
    rows = [("28286", "Mark Carney", "Liberal", "Nepean", "Ontario"),
            ("58858", "Robert Oliphant", "Liberal", "Don Valley West", "Ontario"),
            ("9486", "David McGuinty", "Liberal", "Ottawa South", "Ontario"),
            ("88994", "Julie Dabrusin", "Liberal", "Toronto—Danforth", "Ontario"),
            ("110538", "Rechie Valdez", "Liberal", "Mississauga—Streetsville", "Ontario"),
            ("999", "Jane Newcomer", "Liberal", "Somewhere", "Ontario"),
            # The shadow cabinet's: the party prints 'Wellington Halton Hills-Nord' and 'Kildonan St. Paul'.
            ("25488", "Michael Chong", "Conservative", "Wellington—Halton Hills North", "Ontario"),
            ("89095", "Raquel Dancho", "Conservative", "Kildonan—St. Paul", "Manitoba"),
            ("25524", "Pierre Poilievre", "Conservative", "Battle River—Crowfoot", "Alberta"),
            # Two sitting members of one name, neither in the party's riding: no match, never a guess.
            ("500", "Arpan Khanna", "Conservative", "Elsewhere", "Ontario"),
            ("501", "Arpan Khanna", "Conservative", "Further", "Ontario")]
    for r in rows:
        conn.execute("INSERT INTO ca_members (person_id, name, party, constituency, province, sitting) "
                     "VALUES (?,?,?,?,?,1)", r)
    return conn


def quiet(*_a, **_k):
    pass


class ParseTests(unittest.TestCase):
    def test_the_ministry_list(self):
        rows = cm.parse_ministry(fixture("ministries.xml"))
        self.assertEqual(len(rows), 38)
        pm = rows[0]
        self.assertEqual((pm["person_id"], pm["title"], pm["precedence"], pm["started"], pm["ended"]),
                         ("28286", "Prime Minister", 1, "2025-03-14", None))
        self.assertEqual(sum(r["title"].startswith("Secretary of State") for r in rows), 11)

    def test_the_parliamentary_secretaries(self):
        rows = cm.parse_secretaries(fixture("parliamentary-secretaries.xml"))
        self.assertEqual(len(rows), 39)
        church = next(r for r in rows if r["person_id"] == "119705")
        self.assertNotIn("\n", church["title"])          # the House's title has a stray newline
        self.assertEqual(church["caucus"], "Liberal")
        self.assertIsNone(church["started"])

    def test_the_pm_pages(self):
        cab = cm.parse_pm_page(fixture("pm-cabinet.html"))
        self.assertEqual(len(cab), 28)
        self.assertEqual(cab[0], ("Mark Carney", "Prime Minister of Canada"))
        self.assertIn(("Rechie Valdez", "Minister of Women and Gender Equality and Secretary of State "
                                        "(Small Business and Tourism)"), cab)
        self.assertEqual(len(cm.parse_pm_page(fixture("pm-secretaries-state.html"))), 10)
        self.assertEqual(len(cm.parse_pm_page(fixture("pm-parliamentary-secretaries.html"))), 39)

    def test_a_challenge_page_is_unreadable_not_empty(self):
        page = "<html><title>Just a moment...</title></html>"
        for parse in (cm.parse_ministry, cm.parse_secretaries, cm.parse_pm_page):
            with self.assertRaises(cm.Unreadable):
                parse(page)
        with self.assertRaises(cm.Unreadable):
            cm.parse_ministry("<ArrayOfMinister></ArrayOfMinister>")


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()

    def run_pull(self, stamp=STAMP, shadow=False, **kw):
        return pull.run(self.conn, Client(**kw), stamp, shadow=shadow, log=quiet)

    def test_a_full_read_stores_both_lists_and_matches_the_pmo(self):
        self.assertEqual(self.run_pull(), [])
        n = lambda sql: self.conn.execute(sql).fetchone()[0]  # noqa: E731
        self.assertEqual(n("SELECT COUNT(*) FROM ca_gov_posts WHERE kind = 'ministry'"), 38)
        self.assertEqual(n("SELECT COUNT(*) FROM ca_gov_posts WHERE kind = 'parliamentary_secretary'"), 39)
        pid = dict(self.conn.execute("SELECT name, person_id FROM ca_gov_pm_roles"))
        # A shortened forename, a middle name or initial: same surname and initial among the holders.
        self.assertEqual(pid["Rob Oliphant"], "58858")
        self.assertEqual(pid["Julie Aviva Dabrusin"], "88994")
        self.assertEqual(pid["David J. McGuinty"], "9486")
        self.assertEqual(n("SELECT COUNT(*) FROM ca_gov_pm_roles WHERE person_id IS NULL"), 0)

    def test_a_refused_list_is_a_gap_that_keeps_its_rows(self):
        self.run_pull()
        gaps = self.run_pull("2026-11-04T11:00:00+00:00", refuse={cm.MINISTRY_URL, cm.PS_URL})
        self.assertEqual(len(gaps), 2)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM ca_gov_posts WHERE gone_seen IS NULL").fetchone()[0], 77)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM gaps WHERE feed = 'ca-ministers'").fetchone()[0], 2)

    def test_a_challenge_is_a_gap_too(self):
        self.run_pull()
        gaps = self.run_pull("2026-11-04T11:00:00+00:00", swap={cm.MINISTRY_URL: "<title>Just a moment...</title>"})
        self.assertEqual(len(gaps), 1)
        self.assertIn("challenge", gaps[0])
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM ca_gov_posts WHERE kind = 'ministry' "
                                           "AND gone_seen IS NULL").fetchone()[0], 38)

    def test_a_departure_is_dated_by_the_read_that_noticed(self):
        self.run_pull()
        xml = fixture("parliamentary-secretaries.xml")
        cut = re.sub(r"<ParliamentarySecretary><PersonId>123214</PersonId>.*?</ParliamentarySecretary>", "", xml, count=1, flags=re.S)
        self.run_pull("2026-11-04T11:00:00+00:00", swap={cm.PS_URL: cut})
        gone = self.conn.execute("SELECT person_id, gone_seen FROM ca_gov_posts WHERE gone_seen IS NOT NULL").fetchall()
        self.assertEqual(gone, [("123214", "2026-11-04")])

    def test_a_list_cut_short_marks_nobody_gone(self):
        self.run_pull()
        xml = fixture("ministries.xml")
        short = re.sub(r"(</Minister>).*(</ArrayOfMinister>)", r"\1\2", xml, count=1, flags=re.S)  # one minister left
        gaps = self.run_pull("2026-11-04T11:00:00+00:00", swap={cm.MINISTRY_URL: short})
        self.assertEqual(len(gaps), 1)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM ca_gov_posts WHERE gone_seen IS NOT NULL").fetchone()[0], 0)

    def test_supports(self):
        self.assertTrue(cm.supports("Parliamentary Secretary to the Minister of Industry", ["Minister of Industry"]))
        both = "Parliamentary Secretary to the Minister of International Trade and to the Secretary of State (International Development)"
        self.assertTrue(cm.supports(both, ["Secretary of State (International Development)"]))
        self.assertTrue(cm.supports(both, ["Minister of International Trade"]))
        self.assertFalse(cm.supports(both, ["Secretary of State (Sport)"]))
        self.assertTrue(cm.supports("Parliamentary Secretary to the Prime Minister", ["Prime Minister"]))


class ShadowTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()

    def test_the_page_parses_with_its_riding_in_the_comment(self):
        cards = cm.parse_shadow(fixture("cpc-shadow-cabinet.html"))
        self.assertEqual(len(cards), 86)
        self.assertEqual(cards[0], {"name": "Pierre Poilievre", "riding": "Battle River—Crowfoot",
                                    "roles": ["Leader of the Official Opposition"], "position": 1})
        chong = next(c for c in cards if c["name"] == "Michael Chong")
        self.assertEqual((chong["riding"], chong["roles"]), ("Wellington Halton Hills-Nord", ["Shadow Minister for Finance"]))
        # The page's text is UTF-8 encoded twice; undone.
        self.assertIn("Regina—Qu'Appelle", [c["riding"] for c in cards])
        self.assertTrue(all("â€" not in (c["riding"] or "") + c["name"] for c in cards))

    def test_matched_by_riding_and_name_unique_or_nothing(self):
        gaps = pull.run(self.conn, Client(), STAMP, pm=False, log=quiet)
        got = dict(self.conn.execute("SELECT person_id, role FROM ca_shadow_posts"))
        self.assertEqual(got, {"25524": "Leader of the Official Opposition", "25488": "Shadow Minister for Finance",
                               "89095": "Shadow Minister for Health"})
        self.assertTrue(any("Arpan Khanna" in g and "not stored" in g for g in gaps))
        self.assertEqual(sum("fits no single sitting member" in g for g in gaps), 83)

    def test_a_departure_and_a_refusal(self):
        pull.run(self.conn, Client(), STAMP, pm=False, log=quiet)
        page = fixture("cpc-shadow-cabinet.html")
        cut = page.replace("Chong", "Chung")         # the card no longer fits Michael Chong
        pull.run(self.conn, Client(swap={cm.SHADOW_URL: cut}), "2026-11-04T11:00:00+00:00", pm=False, log=quiet)
        self.assertEqual(self.conn.execute("SELECT person_id, gone_seen FROM ca_shadow_posts WHERE gone_seen IS NOT NULL").fetchall(),
                         [("25488", "2026-11-04")])
        gaps = pull.run(self.conn, Client(refuse={cm.SHADOW_URL}), "2026-11-11T11:00:00+00:00", pm=False, log=quiet)
        self.assertTrue(any(g.startswith("the shadow cabinet") for g in gaps))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM ca_shadow_posts WHERE gone_seen IS NULL").fetchone()[0], 2)


class PageTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        pull.run(self.conn, Client(), STAMP, log=quiet)
        self.site = tempfile.mkdtemp()

    def page(self, today=TODAY):
        paths = cmp.write(self.site, "ca", "Canada", self.conn, {}, today)
        self.assertEqual(len(paths), 1)
        with open(paths[0], encoding="utf-8") as fh:
            return fh.read()

    def test_tabs_and_teams(self):
        html = self.page()
        for tab in ("Cabinet", "Secretaries of State", "Parliamentary secretaries", "Recent changes", "Official Opposition"):
            self.assertIn(">{0}</button>".format(tab), html)
        self.assertIn("Government of Canada · as of 28 Oct 2026", html)
        self.assertIn("pm.gc.ca", html)
        self.assertIn(cm.MANDATE_LETTER, html)
        # Valdez sits in Cabinet on the PMO's page, though the House titles her a Secretary of State.
        cab = html.split('data-t="cabinet"')[1].split('data-t="sos"')[0]
        self.assertIn("Rechie Valdez", cab)
        self.assertIn("Minister of Women and Gender Equality", cab)
        self.assertIn("28 ministers", cab)
        sos = html.split('data-t="sos"')[1].split('data-t="ps"')[0]
        self.assertEqual(sos.count('class="mn-p"'), 10)
        # A minister's parliamentary secretaries sit under them.
        self.assertRegex(cab, r"Minister of Industry[^<]*<em[^>]*>House: Minister of Industry</em>.*?Parliamentary secretaries: <a[^>]*>Karim Bardeesy</a>, <a[^>]*>Carlos Leitão</a>")
        opp = html.split('data-t="opposition"')[1]
        self.assertIn("shadow cabinet", opp)
        self.assertIn("Shadow Minister for Finance", opp)
        self.assertIn(cm.SHADOW_URL, opp)
        self.assertIn("Conservative Party of Canada", opp)

    def test_recent_changes_skip_the_baseline_and_date_what_the_house_dates(self):
        html = self.page()
        rec = html.split('data-t="recent"')[1].split('data-t="opposition"')[0]
        self.assertNotIn("First listed", rec)               # the first read is the baseline
        self.assertNotIn("Appointed", rec)                  # nobody since 30 June 2026
        later = "2026-11-04T11:00:00+00:00"
        pull.run(self.conn, Client(swap={cm.PS_URL: re.sub(
            r"<ParliamentarySecretary><PersonId>123214</PersonId>.*?</ParliamentarySecretary>", "",
            fixture("parliamentary-secretaries.xml"), count=1, flags=re.S)}), later, log=quiet)
        rec = self.page(datetime.date(2026, 11, 4)).split('data-t="recent"')[1]
        self.assertIn("No longer listed", rec)
        self.assertIn("Karim Bardeesy", rec)
        self.assertIn("the House gives no date", rec)

    def test_a_holder_only_the_pmo_lists(self):
        self.conn.execute("INSERT INTO ca_gov_pm_roles (page, name, role, position, person_id, first_seen, last_seen) "
                          "VALUES ('cabinet', 'Jane Newcomer', 'Minister of Newness', 29, '999', ?, ?)", (STAMP, STAMP))
        cab = self.page().split('data-t="cabinet"')[1].split('data-t="sos"')[0]
        self.assertIn("Jane Newcomer", cab)
        self.assertIn("listed by the Prime Minister's Office", cab)

    def test_no_store_rows_no_page(self):
        conn = store()
        self.assertEqual(cmp.write(self.site, "ca", "Canada", conn, {}, TODAY), [])
        self.assertEqual(cmp.write(self.site, "us", "United States", self.conn, {}, TODAY), [])

    def test_the_sidebar_links_it_beside_the_uk_neighbours(self):
        self.page()
        old = country_site.SITE_DIR
        try:
            country_site.use_site(self.site)
            ed = country_site.edition("ca")
        finally:
            country_site.use_site(old)
        labels = [t[1] for t in ed["government"]]
        self.assertIn("Ministers & departments", labels)
        self.assertEqual(country_site.country_active(ed, "ministers.html"), "/ca/ministers.html")


if __name__ == "__main__":
    unittest.main()
