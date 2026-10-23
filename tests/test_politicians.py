"""Politician Profiles (src/politicians.py, 23 October 2026)."""

import os
import re
import sqlite3
import unittest

from src import home_page, politicians

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PERSON = {
    "key": "4131", "slug": "mps", "name": "Jim Shannon", "party": "Democratic Unionist Party", "seat": "Strangford",
    "colour": "#D46A4C", "own": 85, "took": 2, "good": 1, "bad": 0, "rebels": 0, "auto": False,
    "votes": [
        {"d": "2026-09-11", "bill": "Terminally Ill Adults (End of Life) Bill", "stage": "Second Reading", "word": "No",
         "party": "Democratic Unionist Party", "v": "good", "auto": False, "reb": False, "u": None, "a": [2],
         "res": None, "y": None, "n": None},
        {"d": "2026-10-13", "bill": "Courts and Tribunals Bill", "stage": "Third Reading", "word": "No",
         "party": "Democratic Unionist Party", "v": None, "auto": False, "reb": False, "u": None, "a": [6],
         "res": None, "y": None, "n": None}],
    "facts": {"ct": {"email": "a@parliament.uk", "phone": "020 0000 0000", "web": "https://x.test"},
              "com": ["A Bill Committee"], "maj": [5131, "2024"], "int": [3, "https://members.parliament.uk/member/4131/registeredinterests"],
              "since": "2010", "x": "https://twitter.com/example"},
    "chips": [["Abortion", "++"]], "photo": "https://members-api.parliament.uk/api/Members/4131/Thumbnail",
    "events": {"debate": [("2026-10-14", "Spoke: a debate", "https://hansard.parliament.uk/Commons/2026-10-14/debates/X/")],
               "pq": [("2026-10-13", "Surrogacy: Reform", None)], "edm": []},
    "said": [("A quote.", "2026-09-11", "Terminally Ill Adults (End of Life) Bill", "2026-09-11-tia", "https://h/#c")],
}
CH = {"slug": "mps", "label": "MPs", "code": "uk", "chamber": "Commons", "title": "Member of Parliament",
      "parliament": "House of Commons", "people": [PERSON], "live": [("2026-11-27", "Hospice Funding Bill", "Second Reading", None, ["Assisted dying"])]}


class Profiles(unittest.TestCase):
    def test_a_stage_is_never_a_bill_of_its_own(self):
        self.assertEqual(politicians.bill_and_stage("Courts and Tribunals Bill Report Stage: Amendment 18"),
                         ("Courts and Tribunals Bill", "Report Stage: Amendment 18"))
        self.assertEqual(politicians.bill_and_stage("Health Bill [HL] Committee: Amendment 4"), ("Health Bill [HL]", "Committee: Amendment 4"))
        self.assertEqual(politicians.bill_and_stage("A motion"), ("A motion", "Division"))

    def test_the_card_is_todays_vote_card_with_contact_details(self):
        o = politicians.card_input(PERSON, CH)
        self.assertEqual(o["contact"]["email"], "a@parliament.uk")
        self.assertEqual(o["since"], "MP since 2010")
        self.assertEqual(o["took"], [2, 85])
        self.assertIn("Majority <b>5,131</b> at the 2024 general election", o["lines"])
        page = politicians.profile_page(PERSON, CH)
        self.assertIn("<!--__MEMBER_CARD__-->", page)                 # the shared card (src/member_cards.py)
        self.assertNotIn("+22", page)

    def test_tabs_and_the_votes_tab_keeps_the_old_structure(self):
        page = politicians.profile_page(PERSON, CH)
        self.assertEqual(re.findall(r'data-tab="(\w+)"', page), ["overview", "votes", "debate", "pq", "edm", "bio"])
        self.assertLess(page.index("Live now"), page.index("The record"))
        self.assertIn("<b>Terminally Ill Adults (End of Life) Bill</b>", page)
        self.assertIn('class="pp-v good">No · with us', page)

    def test_peers_and_devolved_members_have_no_edm_tab(self):
        peer = dict(PERSON, slug="peers", events={"debate": [], "pq": [], "edm": []})
        page = politicians.profile_page(peer, dict(CH, slug="peers", parliament="House of Lords"))
        self.assertNotIn('data-tab="edm"', page)
        msp = dict(PERSON, slug="msps", events=None, facts={}, chips=[], said=[])
        page = politicians.profile_page(msp, dict(CH, slug="msps", code="sp", parliament="Scottish Parliament"))
        self.assertIn("Not collected for this parliament yet", page)

    def test_the_index_has_a_tab_per_chamber(self):
        chambers = [dict(CH, slug=s, label=l, code=c, people=[]) for s, l, c in
                    (("mps", "MPs", "uk"), ("peers", "Peers", "uk"), ("msps", "MSPs", "sp"), ("ms", "MSs", "sd"), ("mlas", "MLAs", "ni"))]
        page = politicians.index_page(chambers, "/nonexistent")
        self.assertEqual(re.findall(r'data-c="(\w+)"', page), ["mps", "peers", "msps", "ms", "mlas"])
        self.assertIn("Politician Profiles", page)

    def test_sidebar_link_and_deploy_and_never_committed(self):
        self.assertIn(("✓", "Politician Profiles", "/politicians.html", None, False), home_page.TOOLS)
        self.assertEqual(home_page.active_for("politicians/mps/4131.html"), "/politicians.html")
        self.assertEqual(home_page.active_for("uk-votes.html"), "/politicians.html")
        with open(os.path.join(ROOT, "jobs", "deploy-tracker.sh"), encoding="utf-8") as handle:
            job = handle.read()
        self.assertLess(job.index("tools/make_politicians.py"), job.index("tools/wrap_site.py"))
        with open(os.path.join(ROOT, ".gitignore"), encoding="utf-8") as handle:
            self.assertIn("partner_site/politicians/", handle.read())


class ScottishNames(unittest.TestCase):
    def test_an_msp_is_named_in_full(self):
        from src import uk_vote_pages
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE sp_members (person_id, name, preferred_name, is_current, first_seen, last_seen, party, constituency)")
        conn.execute("INSERT INTO sp_members VALUES (16175, 'Dunbar, Jackie', 'Jackie', 1, '', '', 'Scottish National Party', 'Aberdeen Donside')")
        conn.row_factory = sqlite3.Row
        members = uk_vote_pages._devolved_members(conn, "sp")
        self.assertEqual(members[0].name, "Jackie Dunbar")


if __name__ == "__main__":
    unittest.main()


class BiographyAndLinks(unittest.TestCase):
    """Christopher, 23 October 2026: "start on the Biography tab and links from
    the 5CA and packs"."""

    def test_biography_credits_wikipedia_and_wikidata(self):
        bio = {"qid": "Q478702", "born": "1955-03-25", "place": "Banbridge", "edu": [], "jobs": ["farmer"],
               "wiki": "https://en.wikipedia.org/wiki/Jim_Shannon",
               "summary": {"text": "Jim Shannon is a DUP politician.", "title": "Jim Shannon", "url": "https://en.wikipedia.org/wiki/Jim_Shannon"}}
        page = politicians.profile_page(dict(PERSON, bio=bio), CH)
        self.assertIn('data-tab="bio"', page)
        self.assertIn("Jim Shannon is a DUP politician.", page)
        self.assertIn("CC BY-SA 4.0", page)
        self.assertIn("https://www.wikidata.org/wiki/Q478702", page)
        self.assertIn("25 Mar 1955", page)
        self.assertIn("Farmer", page)
        self.assertIn("No Wikidata entry is matched", politicians.profile_page(dict(PERSON, bio=None), CH))

    def test_5ca_and_packs_link_to_profiles_by_id(self):
        from src import debate_packs
        self.assertEqual(debate_packs.profile_link("Ann", "4131", "Commons"), '<a class="plink" href="/politicians/mps/4131.html">Ann</a>')
        self.assertEqual(debate_packs.profile_link("Lord X", "497", "Lords"), '<a class="plink" href="/politicians/peers/497.html">Lord X</a>')
        self.assertEqual(debate_packs.profile_link("The Chair", "The Chair", "Commons"), "The Chair")
        for rel in ("templates/fca_page.html", "templates/fca_matrix.html", "tools/make_5ca_matrix.py", "tools/make_5ca_web.py", "tools/make_5ca.py"):
            with open(os.path.join(ROOT, rel), encoding="utf-8") as handle:
                text = handle.read()
            self.assertNotIn("uk-votes.html#m=", text, rel)
            if rel.startswith("tools/") or rel.endswith("fca_page.html"):     # the matrix template gets its prefix at build
                self.assertIn("politicians/", text, rel)


class EverySittingMember(unittest.TestCase):
    """Christopher, 23 October 2026: "What about the missing politicians. Fill
    the gaps." A member no tracked division names still gets a profile."""

    def test_the_roster_fills_what_the_vote_records_miss(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE members (id, name, party, seat, house, current_mp, since, list_as, current_peer)")
        conn.execute("INSERT INTO members VALUES (4245, 'Paul Maskey', 'Sinn Féin', 'Belfast West', 'Commons', 1, NULL, NULL, 0)")
        conn.execute("INSERT INTO members VALUES (1, 'Baroness Hale of Richmond', 'Crossbench', NULL, 'Lords', 0, NULL, NULL, 1)")
        self.assertEqual(politicians.roster(conn, "mps"), [("4245", "Paul Maskey", "Sinn Féin", "Belfast West")])
        self.assertEqual([r[1] for r in politicians.roster(conn, "peers")], ["Baroness Hale of Richmond"])
        self.assertEqual(politicians.roster(conn, "msps"), [])                    # no table: no rows, no crash

    def test_an_abstentionist_mp_is_told_apart(self):
        sf = dict(PERSON, party="Sinn Féin", votes=[], took=0, good=0, bad=0)
        self.assertIn("never vote there", politicians.profile_page(sf, CH))
        self.assertIn("No recorded vote", politicians.profile_page(dict(PERSON, votes=[], took=0), CH))


class IndexLinkTests(unittest.TestCase):
    """23 October 2026: the index linked each card with encodeURIComponent(key),
    but profile files are written with the key sanitised, so every MS
    (uk.org.publicwhip/person/...) link was broken. Both sides now sanitise
    the same way."""

    def test_index_links_use_the_written_file_name(self):
        import inspect
        from src import politicians
        src = inspect.getsource(politicians)
        self.assertIn("p[0].replace(/[^A-Za-z0-9_-]/g, '-') + '.html\"", src)
        self.assertIn('re.sub(r"[^A-Za-z0-9_-]", "-", person["key"])', src)
        self.assertNotIn("encodeURIComponent(p[0]) + '.html", src)
