"""Canada's Politician Profiles on the UK's design (src/country_politicians.py,
8 November 2026). No network: a store built in memory."""

import datetime
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_politicians as cpol  # noqa: E402
from src import politicians as pol  # noqa: E402
from src import country_site, db  # noqa: E402

TODAY = datetime.date(2026, 11, 8)


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as handle:
        return handle.read()


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    conn.row_factory = sqlite3.Row
    for pid, name, party, riding, sitting in (
            ("105774", "Tamara Jansen", "Conservative", "Cloverdale - Langley City", 1),
            ("30552", "Kevin Lamoureux", "Liberal", "Winnipeg North", 1),
            ("1", "Gone Member", "Liberal", "Somewhere", 0)):
        conn.execute("INSERT INTO ca_members (person_id, name, party, constituency, province, sitting) "
                     "VALUES (?, ?, ?, ?, 'British Columbia', ?)", (pid, name, party, riding, sitting))
    conn.execute("INSERT INTO ca_senators (person_id, name, affiliation, province) "
                 "VALUES ('senator-2813', 'Martin, Yonah', 'Conservative Party of Canada', 'British Columbia')")
    conn.execute("INSERT INTO ca_divisions (division_key, chamber, parliament, session, number, date, subject, "
                 "result, yeas, nays, bill_number, areas, tier, positions_fetched) VALUES "
                 "('commons-45-1-177', 'commons', 45, 1, 177, '2026-10-07', "
                 "'2nd reading of Bill C-218, An Act to amend the Criminal Code (medical assistance in dying)', "
                 "'Negatived', 141, 187, 'C-218', '[2]', 1, 1)")
    conn.execute("INSERT INTO ca_divisions (division_key, chamber, parliament, session, number, date, subject, "
                 "result, yeas, nays, bill_number, areas, tier, positions_fetched) VALUES "
                 "('senate-45-1-50', 'senate', 45, 1, 50, '2026-10-20', 'Combatting Hate Act - C-9 - Third Reading', "
                 "'Adopted', 50, 30, 'C-9', '[6]', 1, 1)")
    for key, pid, pos, party in (("commons-45-1-177", "105774", "Yea", "Conservative"),
                                 ("commons-45-1-177", "30552", "Nay", "Liberal"),
                                 ("senate-45-1-50", "senator-2813", "Nay", "Conservative Party of Canada")):
        conn.execute("INSERT INTO ca_votes (division_key, person_id, position, party) VALUES (?, ?, ?, ?)",
                     (key, pid, pos, party))
    conn.execute("INSERT INTO ca_gov_posts (kind, person_id, title, name) VALUES "
                 "('parliamentary_secretary', '30552', 'Parliamentary Secretary to the Leader of the Government', 'Kevin Lamoureux')")
    return conn


class Titles(unittest.TestCase):
    def test_a_division_is_grouped_under_its_bill(self):
        self.assertEqual(cpol.bill_and_stage({"t": "2nd reading of Bill C-218, An Act to amend the Criminal Code (medical assistance in dying)",
                                              "g": "An Act to amend the Criminal Code (medical assistance in dying)"}),
                         ("Bill C-218, An Act to amend the Criminal Code (medical assistance in dying)", "2nd reading"))
        self.assertEqual(cpol.bill_and_stage({"t": "Combatting Hate Act - C-9 - Third Reading - Amendment (Sen. Martin)", "g": "An Act"}),
                         ("Bill C-9, An Act", "Third Reading - Amendment (Sen. Martin)"))
        self.assertEqual(cpol.bill_and_stage({"t": "Motion respecting Senate amendments to Bill C-9, An Act", "g": "An Act"}),
                         ("Bill C-9, An Act", "Motion respecting Senate amendments"))
        self.assertEqual(cpol.bill_and_stage({"t": "Opposition motion", "g": None}), ("Opposition motion", "Division"))
        # No bill row: the record's own words name it.
        self.assertEqual(cpol.bill_and_stage({"t": "2nd reading of Bill C-218, An Act to amend the Criminal Code", "g": None}),
                         ("Bill C-218, An Act to amend the Criminal Code", "2nd reading"))


class Pages(unittest.TestCase):
    def setUp(self):
        self.site = tempfile.mkdtemp()
        self.conn = store()

    def tearDown(self):
        shutil.rmtree(self.site, ignore_errors=True)
        country_site.use_site(os.path.join(ROOT, "partner_site"))

    def test_canada_gets_the_uk_design(self):
        done = cpol.write(self.site, self.conn, TODAY, only=("ca",))
        self.assertEqual(done, {"ca/mps": 2, "ca/senators": 1})          # sitting members only
        index = read(self.site, "ca", "politicians.html")
        self.assertEqual(re.findall(r'data-c="(\w+)"', index), ["mps", "senators"])
        self.assertIn('window.PI_BASE = "/ca/politicians/"', index)
        self.assertNotIn("Constituencies →", index)                     # this site has no Canada constituencies page
        page = pol.read_page(os.path.join(self.site, "ca", "politicians", "mps", "105774.html"))
        self.assertEqual(re.findall(r'data-tab="(\w+)"', page), ["overview", "timeline", "votes", "debate", "bio"])
        self.assertIn("<b>Bill C-218, An Act to amend the Criminal Code (medical assistance in dying)</b>", page)
        self.assertIn("/ca-votes.html", page)
        self.assertIn("Loyalty and the whip", page)
        self.assertIn('"back": "/ca/politicians.html#mps"', page)
        lam = read(self.site, "ca", "politicians", "mps", "30552.html")
        self.assertIn("Parliamentary Secretary to the Leader of the Government", lam)
        sen = pol.read_page(os.path.join(self.site, "ca", "politicians", "senators", "senator-2813.html"))
        self.assertIn("Yonah Martin", sen)
        self.assertIn("Third Reading", sen)
        self.assertFalse(os.path.exists(os.path.join(self.site, "ca", "politicians", "mps", "1.html")))

    def test_the_sidebar_links_the_new_profiles(self):
        os.makedirs(os.path.join(self.site, "ca", "members"))
        open(os.path.join(self.site, "ca", "members", "index.html"), "w").close()
        country_site.use_site(self.site)
        tools = country_site.edition("ca")["tools"]
        self.assertIn(("☺", "Member profiles", "/ca/members/index.html", None, False), tools)
        open(os.path.join(self.site, "ca", "politicians.html"), "w").close()
        tools = country_site.edition("ca")["tools"]
        self.assertIn(("☺", "Politician Profiles", "/ca/politicians.html", None, False), tools)
        self.assertNotIn("Member profiles", [t[1] for t in tools])
        ed = country_site.edition("ca")
        self.assertEqual(country_site.country_active(ed, "politicians/mps/105774.html"), "/ca/politicians.html")


class EveryCountry(unittest.TestCase):
    """Chris, 8 November 2026: "Add all countries to the new builder not just Canada"."""

    def test_every_shared_vote_page_country_is_built(self):
        from src import country_votes as cv
        self.assertEqual(cpol.countries()[:len(cv.COUNTRIES)], tuple(cv.COUNTRIES))
        # Chris, 9 November 2026: "Do 3" (Germany, Uruguay, Australia, Ireland, the US).
        for cc in ("de", "uy", "au", "ie", "us"):
            self.assertIn(cc, cpol.countries())
        self.assertIn("pl", cpol.countries())
        self.assertEqual(cpol.edition_of("cl"), "latam")
        self.assertEqual(cpol.edition_of("pl"), "pl")

    def test_a_division_without_a_bill_title_is_its_own(self):
        self.assertEqual(cpol.generic_bill_and_stage({"t": "Projekt ustawy", "g": "Projekt ustawy"}), ("Projekt ustawy", "Division"))
        self.assertEqual(cpol.generic_bill_and_stage({"t": "Glosowanie nad poprawka 3", "g": "Projekt ustawy"}),
                         ("Projekt ustawy", "Glosowanie nad poprawka 3"))

    def test_sitting_falls_back_to_the_latest_division(self):
        from src import member_profiles as mp
        roster = [mp.Member("a", "A", chamber="Senate"), mp.Member("b", "B", chamber="Senate"),
                  mp.Member("c", "C", chamber="House", current=True), mp.Member("d", "D", chamber="House", current=False)]
        data = {"_keys": ["a", "b"], "divisions": [{"c": "Senate", "p": [[0, 0, 0, 0]]}, {"c": "Senate", "p": [[1, 0, 0, 0]]}]}
        self.assertEqual(cpol._sitting(data, roster, "House"), {"c"})
        self.assertEqual(cpol._sitting(data, roster, "Senate"), {"a"})


class Poland(unittest.TestCase):
    """A country on the generic path, from test_country_votes' store."""

    def test_poland_gets_the_uk_design(self):
        from tests.test_country_votes import pl_conn
        site = tempfile.mkdtemp()
        try:
            done = cpol.write(site, pl_conn(), TODAY, only=("pl",))
            self.assertTrue(done and all(n > 0 for n in done.values()), done)
            index = read(site, "pl", "politicians.html")
            self.assertIn('window.PI_BASE = "/pl/politicians/"', index)
            self.assertIn("/pl-votes.html", index)
            slug = next(iter(done)).split("/", 1)[1]
            pages = sorted(n for n in os.listdir(os.path.join(site, "pl", "politicians", slug)) if n.endswith(".html"))
            page = pol.read_page(os.path.join(site, "pl", "politicians", slug, pages[0]))
            self.assertEqual(re.findall(r'data-tab="(\w+)"', page), ["overview", "timeline", "votes", "bio"])
            self.assertIn("Projekt ustawy", page)
        finally:
            shutil.rmtree(site, ignore_errors=True)


class OlderPages(unittest.TestCase):
    """Germany, the US, Ireland and Australia (src/older_vote_pages.py) and
    Uruguay (a roster, no roll calls) on the UK design (9 November 2026)."""

    def build(self, cc, conn):
        site = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, site, True)
        done = cpol.write(site, conn, TODAY, only=(cc,))
        self.assertTrue(done and all(n > 0 for n in done.values()), done)
        return site, done

    def test_australia_ireland_us_germany(self):
        from tests import test_au_votes as tau, test_de_votes as tde, test_ie_votes as tie, test_us_votes as tus
        from src import country_votes as cv, older_vote_pages as ovp
        want = {"au": ({"au/mps", "au/senators"}, tau.store), "ie": ({"ie/tds", "ie/senators"}, tie.store),
                "us": ({"us/representatives", "us/senators"}, tus.store), "de": ({"de/mdbs"}, tde._db)}
        for cc, (chambers, store) in want.items():
            site, done = self.build(cc, store())
            self.assertEqual(set(done), chambers, cc)       # Ireland's committee divisions sit under the Dáil
            index = read(site, cc, "politicians.html")
            self.assertIn("/{0}-votes.html".format(cc), index)
            # The vote page's cards open these profiles.
            data = ovp.build(store(), cc, TODAY.isoformat())
            urls = {c.get("pf") for c in data["cards"].values()} - {None}
            self.assertTrue(urls, cc)
            for u in urls:
                self.assertTrue(os.path.exists(os.path.join(site, u.lstrip("/"))), u)
            self.assertIn("profile: c.pf", cv.render_page(data))

    def test_ireland_votes_count_for_the_whip(self):
        self.assertEqual(cpol.OWN_SIDE["Tá"], "aye")
        self.assertEqual(cpol.OWN_SIDE["Nein"], "no")

    def test_uruguay_from_its_roster(self):
        from tests import test_uy_rollcalls as tuy
        conn = tuy.store()
        conn.execute("INSERT INTO uy_members (chamber, name, party, departamento, first_seen, last_seen) VALUES "
                     "('Cámara de Representantes', 'Ana Pérez', 'Frente Amplio', 'Montevideo', '2025-02-15', '2026-11-01')")
        site, done = self.build("uy", conn)
        self.assertEqual(set(done), {"uy/uy-camara-de-representantes"})
        page = read(site, "latam", "politicians", "uy-camara-de-representantes", cpol.page_name("Ana Pérez") + ".html")
        self.assertIn("publishes no member-level votes", page)
        self.assertNotIn("/uy-votes.html", page)


class CardLinks(unittest.TestCase):
    """Chris, 9 November 2026: the vote page's member card opens the new profile."""

    def test_the_vote_page_card_links_the_politician_profile(self):
        from tests.test_country_votes import pl_conn
        from src import country_votes as cv
        data = cv.build(pl_conn(), "pl", TODAY.isoformat())
        urls = {c.get("pf") for c in data["cards"].values()}
        self.assertTrue(urls and all(u and u.startswith("/pl/politicians/") for u in urls), urls)
        site = tempfile.mkdtemp()
        try:
            cpol.write(site, pl_conn(), TODAY, only=("pl",))
            for u in urls:
                self.assertTrue(os.path.exists(os.path.join(site, u.lstrip("/"))), u)
        finally:
            shutil.rmtree(site, ignore_errors=True)
        self.assertEqual(cpol.profile_url("cl", "Cámara de Diputados", "7"), "/latam/politicians/cl-camara-de-diputados/7.html")


class Biography(unittest.TestCase):
    """Chris, 9 November 2026: "Add a Wikidata pull for other countries"
    (data/bios-countries.json, src/country_bios.py) fills the Biography tab."""

    def test_the_biography_tab_shows_the_countrys_bio(self):
        from tests.test_country_votes import pl_conn
        from src import country_bios
        keys = [str(k) for k in __import__("src.country_votes", fromlist=["build"]).build(
            pl_conn(), "pl", TODAY.isoformat())["_keys"]]
        bio = {"qid": "Q99", "born": "1970-01-02", "place": "Kraków", "edu": ["Jagiellonian University"],
               "jobs": ["lawyer"], "wiki": "https://pl.wikipedia.org/wiki/X",
               "summary": {"text": "X jest polskim politykiem.", "title": "X", "url": "https://pl.wikipedia.org/wiki/X"}}
        load = country_bios.load
        country_bios.load = lambda path=None: {"pl:" + keys[0]: bio}
        site = tempfile.mkdtemp()
        try:
            cpol.write(site, pl_conn(), TODAY, only=("pl",))
            found = [os.path.join(dp, f) for dp, _d, fs in os.walk(os.path.join(site, "pl", "politicians"))
                     for f in fs if f == cpol.page_name(keys[0]) + ".html"]
            self.assertTrue(found)
            page = open(found[0], encoding="utf-8").read()
            self.assertIn("X jest polskim politykiem.", page)
            self.assertIn("Wikidata (Q99)", page)
            self.assertIn("Jagiellonian University", page)
        finally:
            country_bios.load = load
            shutil.rmtree(site, ignore_errors=True)


class WhipAndTabs(unittest.TestCase):
    def test_a_countrys_own_vote_words_count_for_the_whip(self):
        from src import politicians
        data = {"words": ["YES", "NO"], "groups": ["PiS"],
                "divisions": [{"k": "d1", "d": "2026-06-01", "t": "x", "p": [[i, 0 if i else 1, 0, 0] for i in range(12)]}]}
        self.assertEqual(politicians.party_lines(data, {}), {})                  # English words only: nothing found
        side = {"YES": "aye", "NO": "no"}.get
        self.assertEqual(politicians.party_lines(data, {}, side), {"d1": {"PiS": "aye"}})
        rows = [(data["divisions"][0], data["divisions"][0]["p"][0])]
        rec = politicians.whip_record(0, rows, politicians.party_lines(data, {}, side), data["words"], data["groups"], side)
        self.assertEqual((rec["n"], len(rec["defied"])), (1, 1))

    def test_an_index_without_mps_opens_its_first_tab(self):
        from src import politicians
        self.assertIn("D.mps ? 'mps' : tabs[0].dataset.c", politicians.INDEX_JS)


class ScriptSafety(unittest.TestCase):
    def test_a_name_cannot_close_the_inline_script(self):
        import json
        from src import politicians
        out = politicians.js({"n": "a</script><!--b"})
        self.assertNotIn("</", out)
        self.assertNotIn("<!--", out)
        self.assertEqual(json.loads(out), {"n": "a</script><!--b"})


class NeverCommitted(unittest.TestCase):
    def test_gitignored_and_built_in_the_deploy(self):
        with open(os.path.join(ROOT, ".gitignore"), encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn("partner_site/*/politicians/", text)
        self.assertIn("partner_site/*/politicians.html", text)
        with open(os.path.join(ROOT, "tools", "make_politicians.py"), encoding="utf-8") as handle:
            self.assertIn("country_politicians", handle.read())


if __name__ == "__main__":
    unittest.main()


class ShadowChamberTests(unittest.TestCase):
    """The same house under its code and its name was built twice (13
    November 2026: Brazil camara/camara-deputados-dos, 455 orphan pages)."""

    def test_a_subset_chamber_is_dropped(self):
        from src import country_politicians as cpol

        def ch(slug, keys):
            return {"slug": slug, "code": "br", "people": [{"key": k} for k in keys]}

        got = cpol.drop_shadow_chambers([ch("camara-deputados-dos", ["a", "b", "c"]), ch("camara", ["a", "b"]),
                                         ch("senado", ["s1", "s2"])])
        self.assertEqual([c["slug"] for c in got], ["camara-deputados-dos", "senado"])

    def test_identical_sets_keep_the_first(self):
        from src import country_politicians as cpol
        got = cpol.drop_shadow_chambers([{"slug": "x", "code": "es", "people": [{"key": "a"}]},
                                         {"slug": "y", "code": "es", "people": [{"key": "a"}]}])
        self.assertEqual([c["slug"] for c in got], ["x"])
