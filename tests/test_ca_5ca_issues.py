"""Canada's 5CA By issue page (src/ca_5ca_issues.py) and the Canadian wording
pass of 22 October 2026: the UK template reused, every chamber on one page,
the toolbar and sidebar that reach it, and Canada's own words."""

import csv
import datetime
import os
import re
import sqlite3
import tempfile
import unittest
from unittest import mock

from src import ca_5ca_issues as ci
from src import country_countdown, country_site, country_votes
from src import member_profiles as mp

LABELS = {1: "Abortion", 2: "Assisted dying", 11: "Migration"}
HEADER = ["Decision-Maker", "++", "+", "0", "-", "--", "Target (Y/N)", "Based on", "Confidence",
          "Evidence items", "Profile", "Comments"]


def sheet(directory, name, extra, rows):
    with open(os.path.join(directory, name), "w", encoding="utf-8", newline="") as handle:
        w = csv.writer(handle)
        w.writerow(HEADER + extra)
        for who, col, ev, conf, more in rows:
            cells = ["1" if c == col else "" for c in ci.COLS]
            w.writerow([who] + cells + ["", "", conf, ev, "", ""] + more)


class Fixture(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        # The repo's own profiles/ca-prov is written by the Provinces weekly
        # (tools/prov_profiles.py, first on the Mini 11 November 2026): read
        # this fixture's folder instead, so a machine that has built them
        # sees the same pages as one that has not.
        real = ci._prov_pages
        patcher = mock.patch.object(ci, "_prov_pages",
                                    lambda conn, profiles_dir=None: real(conn, profiles_dir or self.dir))
        patcher.start()
        self.addCleanup(patcher.stop)
        sheet(self.dir, "ca-5ca-commons-abortion.csv", ["Party", "Province"], [
            ("Garnett Genuis (Conservative) - Sherwood Park—Fort Saskatchewan", "++", 67,
             "strong (recorded vote, human-confirmed reading)", ["Conservative", "Alberta"]),
            ("Sima Acan (Liberal) - Oakville West", "0", 0, "", ["Liberal", "Ontario"]),
            ("Wayne Stetski (NDP) - Kootenay—Columbia [FORMER]", "--", 1, "strong", ["NDP", "British Columbia"]),
            ("Totals - 2 sitting decision-makers", None, "", "", ["", ""])])
        sheet(self.dir, "ca-5ca-senate-assisted-dying.csv", ["Party", "Province"], [
            ("Simons, Paula (ISG) - Alberta", "--", 6, "weak (automatic verdict, not signed)", ["ISG", "Alberta"])])
        sheet(self.dir, "prov-5ca-on-abortion.csv", ["Party", "Riding"], [
            ("Robert Bailey (PC) - Sarnia—Lambton", "--", 4, "strong", ["PC", "Sarnia—Lambton"])])
        sheet(self.dir, "ca-5ca-commons-migration.csv", ["Party", "Province"], [
            ("Hidden Area (Liberal) - Somewhere", "++", 3, "strong", ["Liberal", "Ontario"])])
        sheet(self.dir, "ca-5ca-commons-abortion-2026-08-04.csv", ["Party", "Province"], [
            ("Dated Copy (Liberal) - Somewhere", "++", 3, "strong", ["Liberal", "Ontario"])])

    def data(self):
        return ci.build_data(LABELS, None, self.dir, self.dir, "2026-10-22")


class Data(Fixture):
    def test_chambers_in_order_with_their_own_names_and_titles(self):
        d = self.data()
        self.assertEqual([c["key"] for c in d["chambers"]], ["commons", "senate", "on"])
        on = d["chambers"][2]
        self.assertEqual((on["name"], on["who"], on["seat_word"]), ("Legislative Assembly of Ontario", "MPPs", "riding"))
        self.assertTrue(on["prov"])
        self.assertEqual(d["chambers"][0]["seat_word"], "constituency")     # the House's own word
        self.assertEqual(d["chambers"][1]["name"], "Senate of Canada")

    def test_sitting_members_only_hidden_area_and_dated_copies_left_out(self):
        d = self.data()
        commons = d["chambers"][0]
        self.assertEqual([a["key"] for a in commons["areas"]], [1])          # no migration (area 11)
        a = commons["areas"][0]
        self.assertEqual(a["total"], 2)                                        # no FORMER, no Totals, no dated copy
        self.assertEqual(a["counts"]["++"], 1)
        self.assertEqual(a["with_evidence"], 1)
        names = {p[0] for p in d["people"].values()}
        self.assertNotIn("Wayne Stetski", names)
        self.assertNotIn("Dated Copy", names)

    def test_member_fields_parties_seats_and_links(self):
        d = self.data()
        people = {p[0]: p for p in d["people"].values()}
        g = people["Garnett Genuis"]
        self.assertEqual(g[1], "Conservative Party of Canada")               # registered name
        self.assertEqual((g[2], g[3]), ("Sherwood Park—Fort Saskatchewan", "Alberta"))
        self.assertEqual(g[5], "/ca-votes.html#m=Garnett Genuis")            # the federal card, by name
        s = people["Paula Simons"]                                             # 'Simons, Paula' as printed
        self.assertEqual(s[1], "Independent Senators Group")
        self.assertEqual((s[2], s[3]), ("", "Alberta"))                       # a senator sits for a province
        b = people["Robert Bailey"]
        self.assertEqual(b[1], "Progressive Conservative Party of Ontario")
        self.assertEqual(b[3], "Ontario")
        self.assertIsNone(b[5])                                                # no store: no legislature page
        self.assertIn("Independent Senators Group", d["party"])
        sort = {d["people"][k][0]: v for k, v in d["sort"].items()}
        self.assertEqual(sort["Paula Simons"], "simons paula")
        self.assertEqual(sort["Garnett Genuis"], "genuis garnett")

    def test_a_written_provincial_profile_is_where_the_name_links(self):
        d = os.path.join(self.dir, "ca-prov", "on")
        os.makedirs(d)
        with open(os.path.join(d, "robert-bailey-robert-bailey.md"), "w", encoding="utf-8") as h:
            h.write("# Robert Bailey\n")
        people = {p[0]: p for p in self.data()["people"].values()}
        self.assertEqual(people["Robert Bailey"][5], "/ca/members/on/robert-bailey-robert-bailey.html")

    def test_confidence_grades(self):
        d = self.data()
        senate = d["chambers"][1]["areas"][0]
        self.assertEqual(senate["confidence"], {"thin": 1})
        commons = d["chambers"][0]["areas"][0]
        self.assertEqual(commons["confidence"], {"strong": 1})

    def test_no_sheet_no_page(self):
        empty = tempfile.mkdtemp()
        self.assertIsNone(ci.build_data(LABELS, None, empty, empty))
        self.assertEqual(ci.page(LABELS, None, empty, datetime.date(2026, 10, 22), empty), {})

    def test_senator_photo_only_when_on_the_site(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE ca_senators (person_id TEXT, name TEXT)")
        conn.execute("INSERT INTO ca_senators VALUES ('senator-1', 'Simons, Paula')")
        manifest = os.path.join(self.dir, "ca.json")
        with open(manifest, "w") as handle:
            handle.write('{"members": {"senator-1": {"file": "abc.jpg"}}}')
        self.assertEqual(ci._photos(conn, self.dir, manifest), {})
        os.makedirs(os.path.join(self.dir, "portraits", "ca"))
        open(os.path.join(self.dir, "portraits", "ca", "abc.jpg"), "wb").close()
        self.assertEqual(ci._photos(conn, self.dir, manifest), {ci.fold("Paula Simons"): "/portraits/ca/abc.jpg"})


class SittingCount(Fixture):
    """The chamber selector's count is the header's "of N sitting", per chamber
    (22 October 2026: Quebec's selector said 140 while its sheets said 125,
    because a row's [AUTOMATIC] tag made one MNA two people)."""

    def setUp(self):
        super().setUp()
        sheet(self.dir, "prov-5ca-qc-abortion.csv", ["Party", "Riding"], [
            ("Ruba Ghazal (QS) - Mercier", "--", 3, "strong", ["QS", "Mercier"]),
            ("Mathieu Lévesque (CAQ) - Chapleau", "0", 0, "", ["CAQ", "Chapleau"]),
            ("Old Member (PLQ) - Somewhere [FORMER]", "--", 1, "strong", ["PLQ", "Somewhere"])])
        sheet(self.dir, "prov-5ca-qc-assisted-dying.csv", ["Party", "Riding"], [
            ("Ruba Ghazal (QS) - Mercier [AUTOMATIC]", "--", 1, "weak (automatic verdict, not signed)",
             ["QS", "Mercier"]),
            ("Mathieu Lévesque (CAQ) - Chapleau [SPEECH READING]", "+", 1, "", ["CAQ", "Chapleau"])])
        sheet(self.dir, "prov-5ca-on-assisted-dying.csv", ["Party", "Riding"], [
            ("Robert Bailey (PC) - Sarnia—Lambton [AUTOMATIC]", "--", 1, "weak", ["PC", "Sarnia—Lambton"])])

    def test_selector_count_equals_each_sheets_sitting_count(self):
        d = self.data()
        for c in d["chambers"]:
            for a in c["areas"]:
                self.assertEqual(c["members"], a["total"], (c["key"], a["name"]))
        qc = next(c for c in d["chambers"] if c["key"] == "qc")
        self.assertEqual(qc["members"], 2)

    def test_a_tagged_row_is_the_same_person(self):
        d = self.data()
        qc = next(c for c in d["chambers"] if c["key"] == "qc")
        ids = {m[0] for a in qc["areas"] for col in a["columns"].values() for m in col}
        self.assertEqual(len(ids), 2)
        self.assertEqual(sorted(d["people"][i][0] for i in ids), ["Mathieu Lévesque", "Ruba Ghazal"])

    def test_rendered_selector_and_stats_use_the_sitting_count(self):
        out = ci.render(self.data(), "2026-10-22", "2026-10-22")
        self.assertIn("<span><b>2</b> MNAs · Assemblée nationale du Québec</span>", out)


class Page(Fixture):
    def page(self):
        return ci.page(LABELS, None, self.dir, datetime.date(2026, 10, 22), self.dir)["5ca.html"]

    def test_every_swap_is_in_the_uk_template(self):
        with open(ci.TEMPLATE, encoding="utf-8") as handle:
            uk = handle.read()
        for old, _new in ci.SWAPS:
            self.assertIn(old, uk)

    def test_the_uk_page_drawn_with_canadian_words(self):
        page = self.page()
        self.assertIn('id="five"', page)                                     # the UK's five columns
        self.assertIn("function caGroups()", page)
        self.assertIn("useChamber(chamber);", page)
        for uk in ("/5ca-peers.html", '"Labour","Conservative"', "devolved-seat", "a free vote or a vote corroborated",
                   "sitting MPs carry", "__DATA__", "__WEEK__", "/*__CA_JS__*/"):
            self.assertNotIn(uk, page)
        self.assertIn("most recorded divisions of the Legislative Assembly of Prince Edward Island", page)
        self.assertNotIn("Nunavut (", page)                                   # collected since 10 November 2026
        self.assertIn("<title>5CA · Canada · Parliamentary Monitor</title>", page)
        for sort in ('["name", "Name"]', '["party", "Party"]', '["seat", "Province / riding"]', '["place", "Placement"]'):
            self.assertIn(sort, page)

    def test_written_by_the_country_pages(self):
        from src import country_pages
        site = tempfile.mkdtemp()
        with mock.patch.object(ci, "FIVECA_DIR", self.dir):
            got = ci.page(LABELS, None, site, datetime.date(2026, 10, 22))
        self.assertIn("5ca.html", got)
        self.assertIn('"5ca.html"', open(country_pages.__file__, encoding="utf-8").read())


class Toolbar(unittest.TestCase):
    def setUp(self):
        self.site = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.site, "ca"))
        for name in ("5ca.html", "5ca-sheets-commons.html", "5ca-sheets-senate.html"):
            open(os.path.join(self.site, "ca", name), "w").close()
        self.old = country_site.SITE_DIR
        country_site.use_site(self.site)
        self.env = mock.patch.dict(os.environ, {country_site.SWITCH: "ca"})
        self.env.start()

    def tearDown(self):
        country_site.use_site(self.old)
        self.env.stop()

    def test_by_issue_page_gets_the_toolbar_without_a_chamber_segment(self):
        page = country_site.fca_bar('<div class="cgo-main">x', "ca/5ca.html")
        self.assertIn('href="/ca/5ca.html" class="on">▥ By issue', page)
        self.assertIn('href="/ca/5ca-matrix-commons.html"', page)
        self.assertNotIn('class="seg"', page)

    def test_matrix_by_issue_tab_opens_the_one_page_on_that_chamber(self):
        page = country_site.fca_bar('<div class="cgo-main">x', "ca/5ca-matrix-senate.html")
        self.assertIn('href="/ca/5ca.html?chamber=senate"', page)
        self.assertIn('class="seg"', page)

    def test_sidebar_has_the_uks_one_5ca_entry(self):
        ed = country_site.edition("ca")
        tools = {t[1]: t[2] for t in ed["tools"]}
        self.assertEqual(tools.get("5CA"), "/ca/5ca.html")
        self.assertNotIn("5CA sheets and matrix", tools)
        self.assertEqual(country_site.country_active(ed, "5ca.html"), "/ca/5ca.html")
        self.assertEqual(country_site.country_active(ed, "5ca-matrix-senate.html"), "/ca/5ca.html")


class VotePage(unittest.TestCase):
    def test_member_by_name_and_enter_selects(self):
        with open(country_votes.TEMPLATE, encoding="utf-8") as handle:
            t = handle.read()
        self.assertIn("function memberAt(v)", t)
        self.assertIn('addEventListener("keydown"', t)
        self.assertIn('e.key !== "Enter"', t)
        self.assertIn('${CA ? "Yea and Nay" : "Yes and No"}', t)
        self.assertIn(country_votes.TOPNAV_UK, t)

    def test_top_links_open_the_countrys_own_edition(self):
        self.assertIn('href="/ca/edition.html">This week\'s edition', country_votes.topnav("ca"))
        self.assertIn('href="/latam/"', country_votes.topnav("co"))
        self.assertEqual(country_votes.topnav(None), country_votes.TOPNAV_UK)
        self.assertNotIn("Partner edition", country_votes.topnav("ca"))


class Wording(unittest.TestCase):
    def test_senate_groups_spelled_out(self):
        conn = sqlite3.connect(":memory:")
        got = [conn.execute("SELECT " + mp._ca_group(":x"), {"x": x}).fetchone()[0]
               for x in ("ISG", "CSG", "PSG", "C", "GRO", "Non-affiliated", "Liberal")]
        self.assertEqual(got, ["Independent Senators Group", "Canadian Senators Group", "Progressive Senate Group",
                               "Conservative Party of Canada", "Government Representative Office",
                               "Non-affiliated", "Liberal"])

    def test_profiles_say_yea_nay_and_constituency(self):
        self.assertEqual(mp.local_words("ca", "members who voted Yes or No took"), "members who voted Yea or Nay took")
        self.assertEqual(mp.local_words("pl", "voted Yes or No"), "voted Yes or No")
        self.assertEqual(mp.region_label("ca", "Senate"), "Province")
        self.assertEqual(mp.region_label("ca", "House of Commons"), "Constituency (province)")
        self.assertEqual(mp.region_label("de", "Bundestag"), "Constituency or region")

    def test_provincial_legislature_tags(self):
        self.assertEqual(country_countdown.region_tag("ca", "ON", ""), "ONTARIO LEGISLATURE")
        self.assertEqual(country_countdown.region_tag("ca", "qc", ""), "ASSEMBLÉE NATIONALE")
        self.assertEqual(country_countdown.region_tag("us", "TX", ""), "LEGISLATURE TX")

    def test_no_uk_words_in_the_canadian_page_tables(self):
        for key, parties in ci.PARTY_NAMES.items():
            for full, _short, _colour in parties.values():
                self.assertFalse(re.search(r"\b(MP|peer|Lords)\b", full))


if __name__ == "__main__":
    unittest.main()
