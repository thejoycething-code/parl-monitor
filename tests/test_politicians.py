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


def full(person, ch):
    """A profile page as the browser shows it: the chamber's vote list filled in."""
    vdb = {}
    return politicians.expand(politicians.profile_page(person, ch, vdb), vdb)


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
        page = full(PERSON, CH)
        self.assertEqual(re.findall(r'data-tab="(\w+)"', page), ["overview", "timeline", "votes", "debate", "pq", "edm", "bio"])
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


class RestoredDetail(unittest.TestCase):
    """Christopher, 24 October 2026: profiles were "missing quite a bit of the
    detail that was there before such as a contact number and more"."""

    def test_the_card_carries_role_result_full_date_groups_and_debates(self):
        person = dict(PERSON, facts=dict(PERSON["facts"], maj=[5131, "2024", "DUP Hold"], since="6 May 2010",
                                         grp=["Officer, APPG Dying Well"]))
        o = politicians.card_input(person, CH)
        self.assertEqual(o["post"], "Backbencher")                     # no government or opposition post
        self.assertEqual(o["since"], "MP since 6 May 2010")
        self.assertIn("· DUP Hold", o["lines"][0])
        self.assertEqual(o["groups"], ["Officer, APPG Dying Well"])
        self.assertEqual(o["spoke"], [1, "14 Oct 2026"])
        self.assertEqual(politicians.card_input(dict(person, facts=dict(person["facts"], post="Minister")), CH)["post"], "Minister")

    def test_votes_show_margin_tally_whip_context_and_outcome(self):
        v = dict(PERSON["votes"][0], res="Rejected", y=270, n=286, whip="Free vote", ctx="The vote on the principle.",
                 status="DEFEATED at Second Reading.")
        page = full(dict(PERSON, votes=[v]), CH)
        self.assertIn("Rejected by 16 · 270 to 286 · Free vote", page)
        self.assertIn("The vote on the principle.", page)
        self.assertIn('<p class="pp-out">DEFEATED at Second Reading.</p>', page)

    def test_tracker_notes_key_by_house_and_source(self):
        notes = politicians.tracker_notes()
        self.assertEqual(set(notes["c2428"]), {"whip", "ctx", "status"})
        self.assertIn("c1877", notes)
        self.assertTrue(any(k.startswith("h") for k in notes))


class HouseTallies(unittest.TestCase):
    def test_the_raw_archive_gives_the_houses_own_counts(self):
        import gzip
        import json as _json
        import tempfile
        from src import uk_vote_pages
        with tempfile.TemporaryDirectory() as raw:
            day = os.path.join(raw, "2026-09-11")
            os.makedirs(day)
            for name, payload in (("division_cdetail-2428.json.gz", {"DivisionId": 2428, "AyeCount": 270, "NoCount": 286}),
                                  ("division_ldetail-981.json.gz", {"divisionId": 981, "authoritativeContentCount": 148,
                                                                    "authoritativeNotContentCount": 100}),
                                  ("hansard-division_hdetail-20438.json.gz", {"Id": 20438, "AyesCount": 211, "NoesCount": 288})):
                with gzip.open(os.path.join(day, name), "wb") as handle:
                    handle.write(_json.dumps(payload).encode())
            self.assertEqual(uk_vote_pages.uk_tallies(raw), {"c2428": (270, 286), "l981": (148, 100), "h20438": (211, 288)})


class RestoredDetailRoundTwo(unittest.TestCase):
    """Christopher, 24 October 2026: tellers, turnout, service and party
    history, quotes under each Bill, and contact for the devolved members."""

    def test_turnout_office_and_history(self):
        f = dict(PERSON["facts"], turn=[38909, 74525], served=[["2010-05-06", "2015-03-30", "Strangford"], ["2015-05-07", None, "Strangford"]],
                 parties=[["Democratic Unionist Party", "2010-05-06", None]])
        o = politicians.card_input(dict(PERSON, facts=f), CH)
        self.assertIn("Turnout 38,909 of 74,525 (52%)", o["lines"])
        page = politicians.profile_page(dict(PERSON, facts=f), CH)
        self.assertIn("In Parliament", page)
        self.assertIn("7 May 2015 to now · Strangford", page)
        self.assertIn("Democratic Unionist Party · 6 May 2010 to now", page)
        mla = politicians.card_input(dict(PERSON, slug="mlas", facts={"office": "81 Main Street, Dungiven"}), dict(CH, slug="mlas"))
        self.assertIn("Office: 81 Main Street, Dungiven", mla["lines"])

    def test_quotes_sit_under_their_bill(self):
        page = full(PERSON, CH)
        votes = page.split('data-pane="votes"')[1]
        self.assertIn('<div class="pp-bq">“A quote.”', votes)

    def test_devolved_facts(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE dv_contact (nation, person_id, kind, value)")
        conn.execute("CREATE TABLE dv_post (nation, person_id, kind, name, started, ended)")
        conn.executemany("INSERT INTO dv_contact VALUES (?,?,?,?)", [("ni", "10076", "email", "a@mla.test"),
                                                                    ("ni", "10076", "office", "TBC, Parliament Buildings"),
                                                                    ("ni", "10076", "office", "1 Main Street")])
        conn.executemany("INSERT INTO dv_post VALUES (?,?,?,?,NULL,NULL)", [
            ("ni", "10076", "committee", "Committee Member -- Committee for Education"),
            ("ni", "10076", "committee", "Committee Deputy Chair -- Public Accounts Committee"),
            ("ni", "10076", "other", "Assembly Party Group Treasurer -- All-Party Group on Rare Disease"),
            ("ni", "10076", "government", "Minister -- Department for the Economy"),
            ("scotland", "16175", "committee", "Convener"),
            ("scotland", "16175", "government", "Minister for Business")])
        f = politicians.devolved_facts(conn)
        self.assertEqual(f[("mlas", "10076")]["ct"], {"email": "a@mla.test"})
        self.assertEqual(f[("mlas", "10076")]["office"], "1 Main Street")             # a TBC office is skipped
        self.assertEqual(f[("mlas", "10076")]["com"], ["Deputy Chair, Public Accounts Committee", "Committee for Education"])
        self.assertEqual(f[("mlas", "10076")]["grp"], ["Treasurer, APG on Rare Disease"])
        self.assertEqual(f[("mlas", "10076")]["post"], "Minister, Department for the Economy")
        self.assertEqual(f[("msps", "16175")], {"post": "Minister for Business"})      # no nameless committee roles


class Tellers(unittest.TestCase):
    def test_tellers_come_from_the_raw_archive(self):
        import gzip
        import json as _json
        import tempfile
        from src import uk_vote_pages
        with tempfile.TemporaryDirectory() as raw:
            os.makedirs(os.path.join(raw, "2026-09-11"))
            with gzip.open(os.path.join(raw, "2026-09-11", "division_cdetail-2428.json.gz"), "wb") as handle:
                handle.write(_json.dumps({"DivisionId": 2428, "AyeTellers": [{"MemberId": 4456}],
                                          "NoTellers": [{"MemberId": 5309}]}).encode())
            self.assertEqual(uk_vote_pages.uk_tellers(raw), {"c2428": {"4456": "Aye", "5309": "No"}})


class RoundThree(unittest.TestCase):
    """Christopher, 25 October 2026: W1, R1 and T1, I1, K1, C1, P1, S1."""

    def test_whip_verdicts(self):
        base = dict(PERSON, party="Labour")
        page = politicians.profile_page(dict(base, whip={"n": 38, "defied": [("2026-09-08", "Health Bill: Report Stage: New Clause 142", "Labour")]}), CH)
        self.assertIn("Evidence of willingness to defy the whip", page)
        self.assertIn("Voted against Labour&#x27;s line 1 time in 38 whipped votes", page)
        self.assertIn("Unlikely to defy the whip", politicians.profile_page(dict(base, whip={"n": 57, "defied": []}), CH))
        self.assertIn("No evidence either way yet", politicians.profile_page(dict(base, whip={"n": 17, "defied": []}), CH))

    def test_party_lines_skip_free_votes_and_small_splits(self):
        data = {"words": ["Aye", "No"], "groups": ["Labour"], "divisions": [
            {"k": "c1", "p": [[i, 0, 0] for i in range(10)]},                       # all Labour Aye: whipped
            {"k": "c2", "p": [[i, i % 2, 0] for i in range(10)]},                   # split: not whipped
            {"k": "c3", "p": [[i, 0, 0] for i in range(10)]}]}                      # a declared free vote
        self.assertEqual(politicians.party_lines(data, {"c3": {"whip": "Free vote"}}), {"c1": {"Labour": "aye"}})

    def test_timeline_and_recent_activity(self):
        page = politicians.profile_page(PERSON, CH)
        self.assertIn('data-pane="timeline"', page)
        self.assertIn('data-go="timeline">Full timeline →', page)
        self.assertIn("Spoke: a debate", page)


class Constituencies(unittest.TestCase):
    def test_index_and_seat_pages(self):
        import tempfile
        from src import constituencies
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE members (id, name, party, seat, house, current_mp, since, list_as, current_peer)")
        conn.execute("CREATE TABLE member_seat (member_id, constituency_id, majority, electorate, turnout, result, election_date, synopsis)")
        conn.execute("INSERT INTO members VALUES (4131, 'Jim Shannon', 'Democratic Unionist Party', 'Strangford', 'Commons', 1, NULL, NULL, 0)")
        conn.execute("INSERT INTO member_seat VALUES (4131, 1, 5131, 74525, 38909, 'DUP Hold', '2024-07-04', '')")
        conn.execute("CREATE TABLE ni_members (person_id, name, display_name, party, constituency, first_seen, last_seen)")
        conn.execute("INSERT INTO ni_members VALUES (1, 'Nesbitt, Mike', 'Mr Mike Nesbitt', 'Ulster Unionist Party', 'Strangford', '', '')")
        with tempfile.TemporaryDirectory() as site:
            path, n = constituencies.write(site, conn)
            self.assertEqual(n, 1)
            with open(os.path.join(site, "constituencies", "strangford.html"), encoding="utf-8") as h:
                seat = h.read()
            with open(path, encoding="utf-8") as h:
                index = h.read()
        self.assertIn("5,131", seat)
        self.assertIn("Mr Mike Nesbitt", seat)                       # the Assembly seat it grew from
        self.assertIn("Seat, council, member or postcode", index)
        self.assertIn("api.postcodes.io", index)
        self.assertIn("leaflet", index)                              # the map
        self.assertNotIn("On our issues", seat)                       # an MP's 5CA lines live on the profile
        self.assertIn('id="cs-sug"', index)                          # search suggestions
        self.assertIn('id="cs-tot"', index)                         # party totals (T3 chamber)
        self.assertIn("'/geo/' + k + '.geojson'", index)          # shapes served from /geo/

    def test_seat_story_and_names(self):
        from src import constituencies as c
        self.assertEqual(c.norm("Montgomeryshire and Glyndŵr"), c.norm("Montgomeryshire and Glyndwr"))
        self.assertEqual(c.ni_key("East Belfast"), c.ni_key("Belfast East"))
        self.assertEqual(c.ni_key("Belfast South and Mid Down"), c.ni_key("South Belfast"))
        self.assertEqual(c.family("Social Democratic & Labour Party"), "SDLP")
        self.assertEqual(c.family("Labour (Co-op)"), "Labour")
        self.assertLess(c.order_key("2024"), c.order_key("May 2025 by-election"))
        self.assertLess(c.order_key("Feb 1974"), c.order_key("Oct 1974"))
        self.assertFalse(c.is_general("May 2025 by-election"))
        row = lambda cand, p, v, won: {"cand": cand, "p": p, "v": v, "s": None, "ch": None, "pos": 1 if won else 2, "won": won,
                                       "el": 1000, "to": 900, "mj": 100 if won else None, "src": "wikipedia", "url": ""}
        by = {"1945": [row("A", "Labour", 500, 1), row("B", "Conservative", 450, 1)],          # two-member borough
              "1955": [row("C", "Labour", 500, 1), row("D", "Conservative", 400, 0)],
              "1959": [row("C", "Labour", 520, 1), row("D", "Conservative", 380, 0)],
              "2024": [row("E", "Independent", 300, 1), row("F", "Labour", 290, 0)]}
        ladder = {"1945": 0, "1950": 1, "1951": 2, "1955": 3, "1959": 4, "1964": 5, "2024": 6}
        story = c.seat_story(by, ladder)
        # 1959 -> 2024 skips 1964, an election we hold, so the unbroken run is 2024 alone
        self.assertEqual(story["chart"]["el"], ["2024"])
        self.assertEqual(story["runs"], [["Independent", "2024", "2024", "Independent"]])
        story = c.seat_story(by, {})
        self.assertEqual(story["chart"]["el"], ["1955", "1959", "2024"])           # stops at the two-member 1945
        self.assertEqual(story["runs"][0], ["Independent", "2024", "2024", "Independent"])
        self.assertEqual(story["runs"][1], ["Labour", "1955", "1959", "Labour"])


class OneVoteListPerChamber(unittest.TestCase):
    """Chris, 10 November 2026: "Go ahead with A and C". The staff site had
    reached 2.5 GB, 1.8 GB of it Politician Profiles that printed every vote's
    title twice on every member's page; now a chamber has one vote list
    (votes.js) and a page carries only how its member voted."""

    VOTES = [
        dict(PERSON["votes"][0], res="Rejected", y=270, n=286, whip="Free vote", ctx="The vote on the <principle> & more.",
             status="DEFEATED at Second Reading.", u="https://votes.test/1?a=1&b=2"),
        dict(PERSON["votes"][0], stage="Report Stage: Amendment 3", word="Aye", v="bad", reb=True, auto=True, d="2026-09-11"),
        dict(PERSON["votes"][1], word="No (teller)", party="", d=None),
        dict(PERSON["votes"][1], bill="O'Brien's \"Bill\"", stage="Second Reading", word="Content", v="good", d="2025-01-31",
             res="Agreed", y=10, n=2, whip=None),
    ]

    def test_the_browser_draws_what_python_draws(self):
        import json
        import shutil
        import subprocess
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")
        person = dict(PERSON, votes=self.VOTES)
        vdb = {}
        page = politicians.profile_page(person, CH, vdb)
        me = json.loads(re.search(r"window\.PP_ME = (.*?);</script>", page, re.S).group(1))
        want = list(politicians.render(me, vdb))
        fn = politicians.PAGE_JS[politicians.PAGE_JS.index("function ppRender"):politicians.PAGE_JS.index("(function(){ var me")]
        script = fn + "\nprocess.stdout.write(JSON.stringify(ppRender(" + json.dumps(me) + ", " + json.dumps(vdb) + ")));"
        got = json.loads(subprocess.run([node, "-e", script], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(got, want)
        self.assertIn("Rejected by 16 · 270 to 286 · Free vote", want[0])
        self.assertIn("The vote on the &lt;principle&gt; &amp; more.", want[0])
        self.assertIn('class="pp-v bad">Aye · against us*', want[0])
        self.assertIn("against their group&#x27;s majority", politicians.e(politicians.REBEL))
        self.assertIn("O&#x27;Brien&#x27;s &quot;Bill&quot;", want[0])
        self.assertIn('<div class="pp-tlm" data-m>Undated</div>', want[1])
        self.assertLess(want[1].index("September 2026"), want[1].index("January 2025"))

    def test_the_page_carries_no_vote_titles_and_the_list_is_shared(self):
        a = dict(PERSON, key="1", votes=self.VOTES)
        b = dict(PERSON, key="2", votes=self.VOTES[:2])
        vdb = {}
        pa, pb = politicians.profile_page(a, CH, vdb), politicians.profile_page(b, CH, vdb)
        self.assertEqual(len(vdb), 4)                                   # one entry a vote, however many members cast it
        data = pa[pa.index("window.PP_ME"):]
        self.assertNotIn("Report Stage: Amendment 3", data)
        self.assertIn('<script src="votes.js"></script>', pa)
        self.assertIn(politicians.VOTES_SLOT, pa)
        self.assertIn(politicians.TIMELINE_SLOT, pb)
        self.assertTrue(politicians.votes_script(vdb).startswith("/* The chamber's votes"))

    def test_the_timeline_matches_the_old_one(self):
        person = dict(PERSON, votes=self.VOTES)
        page = full(person, CH)
        rows = re.findall(r'<div class="pp-tl" data-k="(\w+)"><span class="d">([^<]*)</span>',
                          page.split('data-pane="timeline"')[1].split("</section>")[0])
        old = [(k, politicians.e(politicians._day(d))) for d, k, *_r in politicians.timeline(person, CH)]
        self.assertEqual(rows, old)


class SharedAssets(unittest.TestCase):
    def test_shared_blocks_move_to_assets_and_a_pages_own_stay(self):
        import tempfile
        from tools import wrap_site
        site = tempfile.mkdtemp()
        self.addCleanup(__import__("shutil").rmtree, site, True)
        folder = os.path.join(site, "pl", "politicians", "sejm")
        os.makedirs(folder)
        css, js = "body{color:red}" + " " * 500, "console.log(1);" + " " * 500
        for i in range(25):
            with open(os.path.join(folder, "{0}.html".format(i)), "w", encoding="utf-8") as handle:
                handle.write("<html><head><style>{0}</style></head><body><script>window.PP_ME = {1};{2}</script>"
                             "<script>{3}</script></body></html>".format(css, i, " " * 500, js))
        with open(os.path.join(site, "other.html"), "w", encoding="utf-8") as handle:
            handle.write("<style>{0}</style>".format(css))
        self.assertEqual(wrap_site.externalise(site), (25, 2))
        page = open(os.path.join(folder, "3.html"), encoding="utf-8").read()
        self.assertNotIn(css, page)
        self.assertNotIn(js, page)
        self.assertIn("window.PP_ME = 3;", page)                        # the page's own data stays
        self.assertLess(page.index('<link rel="stylesheet" href="/assets/'), page.index('<script src="/assets/'))
        self.assertEqual(sorted(os.listdir(os.path.join(site, "assets"))),
                         sorted([wrap_site._digest(css) + ".css", wrap_site._digest(js) + ".js"]))
        self.assertIn(css, open(os.path.join(site, "other.html"), encoding="utf-8").read())   # other pages untouched
        self.assertEqual(wrap_site.externalise(site), (0, 0))           # a second run changes nothing

    def test_the_whole_site_shares_but_committed_pages_keep_theirs(self):
        import subprocess
        import tempfile
        from tools import wrap_site
        top = tempfile.mkdtemp()
        self.addCleanup(__import__("shutil").rmtree, top, True)
        site = os.path.join(top, "partner_site")
        css = "body{color:red}" + " " * 500
        for folder in ("us/state-legislators", "ca/members", "committed"):
            os.makedirs(os.path.join(site, folder))
            for i in range(12):
                with open(os.path.join(site, folder, "{0}.html".format(i)), "w", encoding="utf-8") as handle:
                    handle.write("<html><head><style>{0}</style></head><body>{1}</body></html>".format(css, i))
        subprocess.run(["git", "init", "-q", top], check=True)
        subprocess.run(["git", "-C", top, "add", "partner_site/committed"], check=True)
        keep = wrap_site.tracked(site)
        self.assertEqual(len(keep), 12)
        self.assertEqual(wrap_site.externalise(site, keep_inline=keep), (24, 1))
        self.assertNotIn(css, open(os.path.join(site, "us", "state-legislators", "3.html"), encoding="utf-8").read())
        self.assertIn(css, open(os.path.join(site, "committed", "3.html"), encoding="utf-8").read())
        self.assertIsNone(wrap_site.tracked(tempfile.gettempdir() + "/no-such-folder"))

    def test_committed_pages_share_in_the_deploys_copy_and_come_back_byte_for_byte(self):
        import subprocess
        import tempfile
        from src import partner
        from tools import wrap_site
        top = tempfile.mkdtemp()
        self.addCleanup(__import__("shutil").rmtree, top, True)
        site = os.path.join(top, "partner_site")
        css = "body{color:red}" + " " * 500
        os.makedirs(os.path.join(site, "committed"))
        os.makedirs(os.path.join(site, "fr"))
        for i in range(25):
            with open(os.path.join(site, "committed", "{0}.html".format(i)), "w", encoding="utf-8") as handle:
                handle.write("<html><head><style>{0}</style></head><body>{1}</body></html>".format(css, i))
        for i in range(6):
            with open(os.path.join(site, "fr", "k{0}.html".format(i)), "w", encoding="utf-8") as handle:
                handle.write(partner.to_html("# Kept {0}\n\ntext".format(i), "x"))
        # A committed archive page that already links a shared file stays exactly so.
        old = '<html><head><link rel="stylesheet" href="/assets/0123456789ab.css" data-cgo-ext></head></html>'
        with open(os.path.join(site, "committed", "archive.html"), "w", encoding="utf-8") as handle:
            handle.write(old)
        subprocess.run(["git", "init", "-q", top], check=True)
        subprocess.run(["git", "-C", top, "add", "partner_site"], check=True)
        wrap_site.wrap_site(site)
        keep = wrap_site.tracked(site)
        wrap_site.externalise(site, keep_inline=keep)
        built = {}
        for base, _d, names in os.walk(site):
            for n in names:
                if n.endswith(".html"):
                    built[os.path.join(base, n)] = open(os.path.join(base, n), "rb").read()
        stash = os.path.join(top, "stash")
        changed, assets, navs = wrap_site.share_committed(site, keep, stash)
        self.assertEqual(changed, 32)                       # 25 styles; 6 menus and the archive page's
        self.assertGreaterEqual(assets, 1)
        # One menu, or two when a test before this one changed the menu the
        # generated pages carry; either way every menu page is shared.
        self.assertIn(navs, (1, 2))
        page = open(os.path.join(site, "committed", "3.html"), encoding="utf-8").read()
        self.assertNotIn(css, page)
        self.assertIn("data-cgo-ext", page)
        self.assertIn("data-cgo-nav", open(os.path.join(site, "fr", "k2.html"), encoding="utf-8").read())
        self.assertEqual(wrap_site.restore_committed(site, stash), 32)
        for path, raw in built.items():
            self.assertEqual(open(path, "rb").read(), raw, path)
        self.assertIn(old[len("<html><head>"):-len("</head></html>")],
                      open(os.path.join(site, "committed", "archive.html"), encoding="utf-8").read())

    def test_the_cli_shares_the_committed_pages_only_when_asked(self):
        import subprocess
        import tempfile
        from tools import wrap_site
        top = tempfile.mkdtemp()
        self.addCleanup(__import__("shutil").rmtree, top, True)
        site = os.path.join(top, "partner_site")
        os.makedirs(os.path.join(site, "committed"))
        css = "body{color:red}" + " " * 500
        for i in range(25):
            with open(os.path.join(site, "committed", "{0}.html".format(i)), "w", encoding="utf-8") as handle:
                handle.write("<html><head><style>{0}</style></head><body>{1}</body></html>".format(css, i))
        subprocess.run(["git", "init", "-q", top], check=True)
        subprocess.run(["git", "-C", top, "add", "partner_site"], check=True)
        page = os.path.join(site, "committed", "3.html")
        self.assertEqual(wrap_site.main([site]), 0)
        self.assertIn(css, open(page, encoding="utf-8").read())         # not asked: stays inline
        built = open(page, "rb").read()
        stash = os.path.join(top, "stash")
        self.assertEqual(wrap_site.main([site, "--share-committed", stash]), 0)
        self.assertNotIn(css, open(page, encoding="utf-8").read())
        self.assertEqual(wrap_site.main(["--restore-committed", site, stash]), 0)
        self.assertEqual(open(page, "rb").read(), built)

    def test_the_deploy_shares_committed_pages_and_puts_them_back(self):
        src = open(os.path.join(ROOT, "jobs", "deploy-tracker.sh"), encoding="utf-8").read()
        share = src.index('wrap_site.py partner_site --share-committed "$WORK/committed-pages"')
        put_back = src.index('t python3 tools/wrap_site.py --restore-committed partner_site "$WORK/committed-pages"')
        self.assertLess(share, src.index("archive_deploy\n"))
        self.assertLess(src.index("esac\n", share), put_back)            # after the upload
        self.assertLess(put_back, src.index("t python3 tools/wrap_site.py --inline-data partner_site"))
        self.assertLess(put_back, src.index('rm -rf "$WORK/committed-pages"'))
        restore = src[src.index("restore() {"):src.index("trap restore EXIT")]
        self.assertIn("put_committed_back", restore)
        back = src[src.index("put_committed_back() {"):]
        back = back[:back.index("\n}\n")]
        self.assertIn("--restore-committed", back)
        self.assertIn("--inline-data", back)

    def test_the_sidebar_menu_is_shared_and_comes_back_for_the_next_wrap(self):
        import subprocess
        import tempfile
        from src import home_page, partner
        from tools import wrap_site
        top = tempfile.mkdtemp()
        self.addCleanup(__import__("shutil").rmtree, top, True)
        site = os.path.join(top, "partner_site")
        os.makedirs(os.path.join(site, "fr"))
        for i in range(6):
            with open(os.path.join(site, "fr", "p{0}.html".format(i)), "w", encoding="utf-8") as handle:
                handle.write(partner.to_html("# Page {0}\n\ntext".format(i), "x"))
        with open(os.path.join(site, "fr", "kept.html"), "w", encoding="utf-8") as handle:
            handle.write(partner.to_html("# Kept\n\ntext", "x"))
        subprocess.run(["git", "init", "-q", top], check=True)
        subprocess.run(["git", "-C", top, "add", "partner_site/fr/kept.html"], check=True)
        wrap_site.wrap_site(site)
        keep = wrap_site.tracked(site)
        wrap_site.externalise(site, keep_inline=keep)
        before = open(os.path.join(site, "fr", "p2.html"), encoding="utf-8").read()
        nav = home_page._NAV.search(before).group(0)
        self.assertEqual(wrap_site.share_nav(site, keep), (6, 1))
        page = open(os.path.join(site, "fr", "p2.html"), encoding="utf-8").read()
        self.assertIsNone(home_page._NAV.search(page))
        self.assertIn("data-cgo-nav", page)
        self.assertIsNotNone(home_page._NAV.search(open(os.path.join(site, "fr", "kept.html"), encoding="utf-8").read()))
        self.assertEqual(wrap_site.expand_nav(page, site), before)          # the file writes the same <nav>
        wrap_site.wrap_site(site)                                           # the next deploy's wrap
        again = open(os.path.join(site, "fr", "p2.html"), encoding="utf-8").read()
        self.assertEqual(again.count('id="side"'), 1)                       # back inline, once, not doubled
        self.assertNotIn("data-cgo-nav", again)
        self.assertEqual(again.count('class="cgo-app"'), 1)
        self.assertGreater(len(nav), 1000)

    def test_a_vote_pages_data_moves_out_and_comes_back_whole(self):
        import tempfile
        from tools import wrap_site
        site = tempfile.mkdtemp()
        self.addCleanup(__import__("shutil").rmtree, site, True)
        data = "const DATA = {" + '"x":"' + "y" * 300000 + '"};render();'
        page = "<html><body><script>var small=1;</script><script>" + data + "</script></body></html>"
        with open(os.path.join(site, "us-votes.html"), "w", encoding="utf-8") as h:
            h.write(page)
        self.assertEqual(wrap_site.share_data(site)[0], 1)
        out = open(os.path.join(site, "us-votes.html"), encoding="utf-8").read()
        self.assertLess(len(out), 1000)
        self.assertIn("<script>var small=1;</script>", out)
        self.assertIn("data-cgo-data", out)
        self.assertEqual(wrap_site.inline_data(site), 1)
        self.assertEqual(open(os.path.join(site, "us-votes.html"), encoding="utf-8").read(), page)

    def test_no_committed_page_loads_its_data_from_assets(self):
        # /assets/ is gitignored, so a committed page whose data moved there is
        # empty in a fresh clone. The 23 November 2026 Monday publish committed
        # 66 such pages (run_monday.py now puts the data back). The deploy's
        # gate runs on a copy of the tree taken before its own wrap.
        import subprocess
        try:
            got = subprocess.run(["git", "grep", "-l", "data-cgo-data", "--", "partner_site"],
                                 cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        except OSError:
            self.skipTest("no git")
        if got.returncode not in (0, 1):
            self.skipTest("not a git checkout")
        self.assertEqual(got.stdout.decode("utf-8", "replace").split(), [])

    def test_monday_publish_puts_the_data_back_after_the_wrap(self):
        with open(os.path.join(ROOT, "run_monday.py"), encoding="utf-8") as h:
            text = h.read()
        wrap = text.index('"wrap_site.py"),\n')
        self.assertIn('"--inline-data"', text[wrap:wrap + 2000])


def test_vote_entry_is_built_once_and_matches_a_fresh_build():
    # 29 November 2026: one entry per vote, keyed on the fields it reads.
    from src import politicians as pol
    v = {"d": "2026-11-03", "stage": "Second reading", "bill": "Bill A", "y": 300, "n": 200, "res": "Passed",
         "whip": "Free vote", "u": "https://example.org/v", "ctx": "On the amendment", "status": "Law", "v": "good"}
    first = pol.vote_entry(v)
    assert first == pol._vote_entry(v)
    assert pol.vote_entry(dict(v, v="bad", party="X")) is first          # the member's own fields are not part of it
    assert pol.vote_entry(dict(v, y=300.0)) == pol._vote_entry(dict(v, y=300.0)) != first
    assert pol.vote_entry(dict(v, stage="Third reading"))[0] != first[0]
    no_whip = dict(v); del no_whip["whip"]
    assert pol.vote_entry(no_whip) == pol._vote_entry(no_whip)
    assert pol.vote_entry(dict(v, ctx=["a"])) == pol._vote_entry(dict(v, ctx=["a"]))   # unhashable: built as before
