"""Canada's Constituencies page (28 October 2026): the boundary reader
(tools/fetch_boundaries.py --ca), the results puller (tools/
pull_ca_seat_results.py) and the pages (src/ca_constituencies.py). Small
fixtures only: a two-district shapefile built here, a few CSV lines."""

import os
import sqlite3
import struct
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, ROOT)

import fetch_boundaries as fb  # noqa: E402
import pull_ca_seat_results as pr  # noqa: E402
from src import ca_constituencies as cc  # noqa: E402
from src import ca_store, country_site  # noqa: E402

PRJ = ('PROJCS["NAD_1983_Statistics_Canada_Lambert",GEOGCS["GCS_North_American_1983",DATUM["D_North_American_1983",'
       'SPHEROID["GRS_1980",6378137.0,298.257222101]]],PROJECTION["Lambert_Conformal_Conic"],PARAMETER["False_Easting",6200000.0],'
       'PARAMETER["False_Northing",3000000.0],PARAMETER["Central_Meridian",-91.8666666666667],PARAMETER["Standard_Parallel_1",49.0],'
       'PARAMETER["Standard_Parallel_2",77.0],PARAMETER["Latitude_Of_Origin",63.390675],UNIT["Meter",1.0]]')


def shapefile(shapes):
    """A polygon .shp from [[ring, ...], ...] (rings of (x, y))."""
    recs = b""
    for i, rings in enumerate(shapes, 1):
        pts = [p for r in rings for p in r]
        parts, at = [], 0
        for r in rings:
            parts.append(at)
            at += len(r)
        body = struct.pack("<i4d2i", 5, 0, 0, 0, 0, len(rings), len(pts)) + struct.pack("<%di" % len(parts), *parts) + \
            b"".join(struct.pack("<2d", x, y) for x, y in pts)
        recs += struct.pack(">2i", i, len(body) // 2) + body
    head = struct.pack(">7i", 9994, 0, 0, 0, 0, 0, (100 + len(recs)) // 2) + struct.pack("<2i", 1000, 5) + struct.pack("<8d", *([0.0] * 8))
    return head + recs


def dbf(rows, fields=(("ED_CF_NUM", 5), ("ED_NAMEE", 30), ("CF_NOMF", 30))):
    hlen = 32 + 32 * len(fields) + 1
    rlen = 1 + sum(n for _f, n in fields)
    out = struct.pack("<BBBBIHH20x", 3, 126, 10, 28, len(rows), hlen, rlen)
    for name, n in fields:
        out += name.encode().ljust(11, b"\0") + b"C" + b"\0" * 4 + bytes([n]) + b"\0" * 15
    out += b"\r"
    for r in rows:
        out += b" " + b"".join(r[i].encode("utf-8").ljust(n)[:n] for i, (_f, n) in enumerate(fields))
    return out + b"\x1a"


def zigzag(x0, y0, x1, y1, n=20, amp=30.0):
    """A wiggly edge from (x0, y0) to (x1, y1): points DP may drop."""
    return [(x0 + (x1 - x0) * k / n + (amp if k % 2 else 0), y0 + (y1 - y0) * k / n) for k in range(n + 1)]


class BoundaryTests(unittest.TestCase):
    # two squares 10 km wide sharing a wiggly border x = 7,000,000; clockwise rings (shapefile outers)
    X0, X1, X2, Y0, Y1 = 6990000.0, 7000000.0, 7010000.0, 1500000.0, 1510000.0

    def shapes(self):
        border = zigzag(self.X1, self.Y0, self.X1, self.Y1)              # south to north
        west = [(self.X0, self.Y0), (self.X0, self.Y1), (self.X1, self.Y1)] + border[::-1][1:] + [(self.X0, self.Y0)]
        east = border + [(self.X2, self.Y1), (self.X2, self.Y0), (self.X1, self.Y0)]
        return [[west], [east]]

    def test_a_shared_border_is_simplified_the_same_on_both_sides(self):
        west, east = fb.topo_simplify(self.shapes(), 100.0)
        w = {p for p in west[0] if p[0] == self.X1 or abs(p[0] - self.X1) <= 30}
        e = {p for p in east[0] if p[0] == self.X1 or abs(p[0] - self.X1) <= 30}
        self.assertEqual(w, e)
        self.assertLess(len(w), 21, "the wiggles within tolerance went")

    def test_winding_is_kept_for_rings_without_nodes(self):
        island = [(0.0, 0.0), (0.0, 5000.0), (5000.0, 5000.0), (5000.0, 0.0), (0.0, 0.0)]       # clockwise
        out = fb.topo_simplify([[island]], 10.0)[0][0]
        self.assertLess(fb.signed_area(out), 0)

    def test_features_from_a_shapefile(self):
        feats = fb.ca_features(dbf([("12006", "Halifax,Halifax", "Halifax,Halifax"), ("12007", "Halifax West", "Halifax-Ouest")]),
                               shapefile(self.shapes()), PRJ, tol=100.0, min_area=1.0)
        self.assertEqual([f["properties"]["cd"] for f in feats], ["12006", "12007"])
        p = feats[0]["properties"]
        self.assertEqual(p["n"], "Halifax")
        self.assertTrue(-120 < p["x"] < -60 and 40 < p["y"] < 85, p)
        ring = feats[0]["geometry"]["coordinates"][0]
        self.assertEqual(ring[0], ring[-1])

    def test_projection_parameters_come_from_the_prj(self):
        got = fb.prj_params(PRJ)
        self.assertEqual((got["lat1"], got["lat2"], got["fe"]), (49.0, 77.0, 6200000.0))
        lon, lat = fb.lcc_inverse(got)(got["fe"], got["fn"])
        self.assertAlmostEqual(lon, -91.8666666666667, 6)
        self.assertAlmostEqual(lat, 63.390675, 6)


HEAD12 = ("Province,Electoral District Name/Nom de circonscription,Electoral District Number/Numéro de circonscription,Candidate/Candidat,"
          "Candidate Residence/Résidence du candidat,Candidate Occupation/Profession du candidat,Votes Obtained/Votes obtenus,"
          "Percentage of Votes Obtained /Pourcentage des votes obtenus,Majority/Majorité,Majority Percentage/Pourcentage de majorité\n")
GE25 = HEAD12 + (
    '"Nova Scotia/Nouvelle-Écosse","Halifax","12006","Shannon Miedema Liberal/Libéral","Halifax","x",32886,63,     22947,  44\n'
    '"Nova Scotia/Nouvelle-Écosse","Halifax","12006","Mark Boudreau Conservative/Conservateur","Halifax","x",9939,19.1,,\n'
    '"Ontario","York Centre","35121","Roman Baber Conservative/Conservateur","Toronto","x",25000,50,  1000, 2\n'
    '"Ontario","York Centre","35121","Ya\'ara Saks ** Liberal/Libéral","Toronto","x",24000,48,,\n')
GE21 = HEAD12 + (
    '"Nova Scotia/Nouvelle-Écosse","Halifax","12006","Andy Fillmore ** Liberal/Libéral","Halifax","x",21905,42.7,1558,3\n'
    '"Nova Scotia/Nouvelle-Écosse","Halifax","12006","Lisa Roberts NDP-New Democratic Party/NPD-Nouveau Parti démocratique","Halifax","x",20347,39.7,,\n'
    '"Ontario","Gone--Away","35999","Someone Liberal/Libéral","x","x",100,100,100,100\n')
TRANSPO = ("PROV_ID,PROV_NAME,FED_NUM,FED_FR,FED_EN,Liberal Party of Canada/Parti libéral du Canada,"
           "New Democratic Party/Nouveau Parti démocratique,Conservative Party of Canada/Parti conservateur du Canada,"
           "Rejected_Ballots,Transposed_Votes,Registered_Electors,Estimated_Turnout\n"
           "12,NS,12006,Halifax,Halifax,20087,19160,6062,250,45559,72199,63%\n")
INDEX = ('<h2>April 13, 2026, By-elections</h2><p><a href="/res/rep/off/ovr_2026/home.html">Results</a></p>'
         '<h2>45th General Election</h2><a href="/res/rep/off/ovrGE45/home.html">x</a>'
         '<h3>October 24, 2016 By-elections</h3><a href="https://www.elections.ca/res/rep/off/ovr_2016/home.html">x</a>')


class ResultsTests(unittest.TestCase):
    def test_the_candidate_cell_gives_name_party_and_the_sitting_mark(self):
        self.assertEqual(pr.split_candidate("Sylvie Bérubé ** Bloc Québécois/Bloc Québécois"), ("Sylvie Bérubé", "Bloc Québécois", True))
        self.assertEqual(pr.split_candidate("Judy Vanta NDP-New Democratic Party/NPD-Nouveau Parti démocratique")[1], "NDP")
        self.assertEqual(pr.split_candidate("Pamela Geiger People's Party - PPC/Parti populaire - PPC")[:2], ("Pamela Geiger", "People's Party"))
        unknown = set()
        self.assertEqual(pr.split_candidate("A B New Thing/Truc Nouveau", unknown)[:2], ("A B", "New Thing"))
        self.assertEqual(unknown, {"New Thing/Truc Nouveau"})

    def test_names_fold_across_the_files_spellings(self):
        self.assertEqual(pr.fold("Halifax West--Bedford"), pr.fold("Halifax West—Bedford"))
        self.assertEqual(pr.fold("Nunavut/Nunavut"), "nunavut")
        self.assertEqual(pr.fold("Abitibi—Témiscamingue"), "abitibi temiscamingue")

    def test_by_elections_are_dated_by_their_heading(self):
        self.assertEqual(pr.parse_index(INDEX), [("ovr_2026", "2026-04-13"), ("ovr_2016", "2016-10-24")])
        self.assertEqual(pr.bye_label("2026-04-13"), "Apr 2026 by-election")

    def build(self):
        ge = {"2025": pr.parse_table12(GE25), "2021": pr.parse_table12(GE21)}
        names = pr.current_names(ge["2025"], [{"properties": {"cd": "35121", "n": "North York", "nf": "North York"}}])
        return pr.build(ge, {}, pr.parse_transposition(TRANSPO), [], names)

    def test_linking_is_by_number_then_same_name_never_guessed(self):
        rows, unlinked = self.build()
        hal = {(r["election"], r["position"]): r for r in rows if r["current"] == "12006"}
        self.assertEqual(hal[("2025", 1)]["link"], "code")
        self.assertEqual(hal[("2021", 1)]["link"], "same name")
        self.assertEqual(hal[("2021 notional", 1)]["candidate"], "Liberal")
        self.assertEqual(hal[("2021 notional", 1)]["majority"], 927)
        self.assertEqual(unlinked, ["2021: Gone—Away (35999)"])
        # the renamed riding keeps its 2025 name's results under its number
        self.assertTrue(any(r["current"] == "35121" and r["candidate"] == "Roman Baber" for r in rows))

    def test_change_is_on_the_notional_result_for_2025(self):
        rows, _u = self.build()
        lib = next(r for r in rows if r["current"] == "12006" and r["election"] == "2025" and r["party"] == "Liberal")
        self.assertEqual(lib["change"], round(63.0 - round(100.0 * 20087 / 45309, 1), 1))
        self.assertEqual(lib["majority"], 22947)

    def test_store_replaces_only_official_rows(self):
        conn = sqlite3.connect(":memory:")
        ca_store.ensure_schema(conn)
        conn.execute("INSERT INTO ca_seat_results (current, election, candidate, position, source) VALUES ('12006', '1878', 'X', 1, 'wikipedia')")
        rows, _u = self.build()
        pr.store(conn, rows, "2026-10-28")
        pr.store(conn, rows, "2026-10-28")
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM ca_seat_results WHERE source = 'elections-canada'").fetchone()[0], len(rows))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM ca_seat_results WHERE source = 'wikipedia'").fetchone()[0], 1)


class PageTests(unittest.TestCase):
    def store(self):
        conn = sqlite3.connect(":memory:")
        ca_store.ensure_schema(conn)
        conn.execute("ALTER TABLE ca_members ADD COLUMN sitting INTEGER") if "sitting" not in {
            r[1] for r in conn.execute("PRAGMA table_info(ca_members)")} else None
        conn.execute("INSERT INTO ca_members (person_id, name, party, constituency, province, sitting) VALUES "
                     "('1', 'Shannon Miedema', 'Liberal', 'Halifax', 'Nova Scotia', 1)")
        conn.execute("INSERT INTO ca_members (person_id, name, party, constituency, province, sitting, first_seen, last_seen) VALUES "
                     "('2', 'Andy Fillmore', 'Liberal', 'Halifax', 'Nova Scotia', 0, '2015-12-03', '2025-03-20')")
        rows, _u = ResultsTests().build()
        pr.store(conn, rows, "2026-10-28")
        return conn

    FEATS = [{"type": "Feature", "properties": {"cd": "12006", "n": "Halifax", "nf": "Halifax", "x": -63.6, "y": 44.6},
              "geometry": {"type": "Polygon", "coordinates": [[[-63.7, 44.6], [-63.5, 44.6], [-63.5, 44.7], [-63.7, 44.6]]]}},
             {"type": "Feature", "properties": {"cd": "35121", "n": "North York", "nf": "North York", "x": -79.4, "y": 43.7},
              "geometry": {"type": "Polygon", "coordinates": [[[-79.5, 43.7], [-79.4, 43.7], [-79.4, 43.8], [-79.5, 43.7]]]}}]

    def test_seats_join_the_sitting_mp_and_mark_a_vacancy(self):
        seats = cc.seats_data(self.store(), self.FEATS, None, {"1": "/ca/members/shannon-miedema-1.html"})
        self.assertEqual(seats["12006"]["mp"], "Shannon Miedema")
        self.assertEqual(seats["12006"]["prof"], "/ca/members/shannon-miedema-1.html")
        self.assertEqual(seats["12006"]["gain"], None)
        self.assertEqual(seats["35121"]["pt"], "Vacant")
        self.assertEqual(seats["35121"]["won"], "Roman Baber")
        self.assertEqual(seats["35121"]["s"], "north-york-35121")

    def test_write_builds_the_index_and_a_page_per_riding(self):
        conn = self.store()
        old = cc.features
        cc.features = lambda: self.FEATS
        try:
            with tempfile.TemporaryDirectory() as site:
                self.assertEqual(cc.write(site, "uk", conn), [])
                files = cc.write(site, "ca", conn, prof={})
                self.assertIn(os.path.join(site, "ca", "constituencies.html"), files)
                page = open(os.path.join(site, "ca", "constituencies", "halifax-12006.html"), encoding="utf-8").read()
                self.assertIn("Open Government Licence", page)
                self.assertIn("2021 notional", page)
                self.assertIn("Andy Fillmore", page)         # an earlier MP, from the results and the roster
                self.assertIn("/geo/ca-fed.geojson", page)
                index = open(os.path.join(site, "ca", "constituencies.html"), encoding="utf-8").read()
                self.assertIn("Open Government Licence", index)
        finally:
            cc.features = old

    def test_the_seat_chart_is_the_uk_one(self):
        js = cc.seat_js()
        self.assertIn("sp-chart", js)
        self.assertNotIn("westminster", js)

    def test_the_sidebar_links_the_page_where_it_exists(self):
        with tempfile.TemporaryDirectory() as site:
            os.makedirs(os.path.join(site, "ca"))
            old = country_site.SITE_DIR
            country_site.use_site(site)
            try:
                self.assertNotIn("Constituencies", [t[1] for t in country_site.edition("ca")["tools"]])
                open(os.path.join(site, "ca", "constituencies.html"), "w").close()
                ed = country_site.edition("ca")
                self.assertIn("Constituencies", [t[1] for t in ed["tools"]])
                self.assertEqual(country_site.country_active(ed, "constituencies/halifax-12006.html"), "/ca/constituencies.html")
                open(os.path.join(site, "ca", "elections.html"), "w").close()
                labels = [t[1] for t in country_site.edition("ca")["tools"]]
                self.assertEqual(labels.index("Elections"), labels.index("Constituencies") + 1)     # the UK's order
            finally:
                country_site.use_site(old)


if __name__ == "__main__":
    unittest.main()


import pull_ca_wiki_history as wk  # noqa: E402

ARTICLE = """{{Infobox Canada electoral district
| name = Halifax
| province = Nova Scotia
}}
==Election results==
===Halifax===
====2019====
{{2019 Canadian federal election/Halifax}}
====1997====
{{Canadian election result/top|CA|1997|percent=yes|change=yes}}
{{CANelec|CA|NDP|[[Alexa McDonough]]|21,837|49.02|+36.80}}
{{CANelec|CA|PC|[[Terry Donahoe]]|10,361|23.26|+1.63}}
{{Canadian election result/total|Total valid votes|44,544|99.44}}
{{CANelec/total|Eligible voters|65,061}}
{{end}}
{{1962 Canadian federal election/Halifax}}
{{Canadian election result/top|CA|19 June 1950|percent=yes|by=yes}}
{{CANelec|CA|Liberal|[[Samuel Rosborough Balcom]]|24,665|57.07|-0.04|elected=yes}}
{{CANelec|CA|PC|Lloyd Allen|13,696|31.69|-0.85|&nbsp;}}
{{end}}
{{CANelec/top|CA|October 27, 1911|Halifax (federal electoral district)|Halifax|elected=yes|by=yes}}
{{CANelec|CA|Conservative (historical)|[[Robert Borden]]|acclaimed|elected=yes}}
{{end}}
===Halifax East===
{{Canadian election result/top|CA|1980}}
{{CANelec|CA|Liberal|Someone Else|9|90}}
{{end}}
== Student vote results ==
== 2019 ==
{{Canadian election result/top|CA|2019|percent=yes}}
{{CANelec|CA|NDP|Kid Vote|500|60}}
{{Canadian election result/source|Source: Student Vote Canada}}
{{end}}
"""
TWO_MEMBER = """{{Canadian election result/top|CA|1962|Halifax (federal electoral district)|Halifax|percent=yes}}
{{CANelec|CA|PC|[[Robert McCleave]]|40,000|27}}
{{CANelec|CA|PC|[[Edmund Morris]]|39,000|26}}
{{CANelec|CA|Liberal|A Liberal|35,000|24}}
{{CANelec|CA|Liberal|B Liberal|34,000|23}}
{{end}}"""


class WikipediaTests(unittest.TestCase):
    def test_a_predecessor_section_and_a_student_vote_are_not_the_ridings(self):
        mine = wk.own_text(ARTICLE, "Halifax")
        got = {r["label"]: r for r in wk.results(mine, "Halifax")}
        self.assertEqual(sorted(got), ["1997", "Jun 1950 by-election", "Oct 1911 by-election"])
        self.assertEqual(wk.TRANSCLUDED.findall(mine), ["2019 Canadian federal election/Halifax", "1962 Canadian federal election/Halifax"])
        self.assertEqual(got["1997"]["electorate"], 65061)
        self.assertTrue(got["Oct 1911 by-election"]["rows"][0]["acclaimed"])

    def test_a_template_naming_another_riding_is_left_out(self):
        self.assertEqual(wk.results(TWO_MEMBER, "Dartmouth"), [])
        self.assertEqual(len(wk.results(TWO_MEMBER, "Halifax")), 1)

    def test_rows_before_2004_with_winners_and_two_member_ridings(self):
        got = [(r, "u", 1) for r in wk.results(wk.own_text(ARTICLE, "Halifax"), "Halifax") + wk.results(TWO_MEMBER, "Halifax")]
        got.append(({"label": "2019", "day": None, "by": False, "rows": [{"candidate": "X", "party": "Liberal", "votes": 1, "share": 1,
                                                                          "change": None, "elected": False, "acclaimed": False}],
                     "valid": None, "electorate": None}, "u", 1))
        rows = wk.rows_for("12006", "Halifax", got)
        self.assertNotIn("2019", {r["election"] for r in rows})
        y97 = [r for r in rows if r["election"] == "1997"]
        self.assertEqual((y97[0]["candidate"], y97[0]["elected"], y97[0]["majority"]), ("Alexa McDonough", 1, 11476))
        y62 = [r for r in rows if r["election"] == "1962"]
        self.assertEqual([r["candidate"] for r in y62 if r["elected"]], ["Robert McCleave", "Edmund Morris"])
        self.assertTrue(all(r["source"] == "wikipedia" and r["rev"] == "1" for r in rows))

    def test_an_official_row_is_never_overwritten_and_a_disagreement_is_a_gap(self):
        conn = sqlite3.connect(":memory:")
        ca_store.ensure_schema(conn)
        rows, _u = ResultsTests().build()
        pr.store(conn, rows, "2026-10-28")
        clash = dict(rows[0], source="wikipedia", candidate="Someone Else")
        wk.store(conn, rows[0]["current"], [clash], "2026-10-28")
        self.assertEqual(conn.execute("SELECT candidate, source FROM ca_seat_results WHERE current = ? AND election = ? AND position = 1",
                                      (rows[0]["current"], rows[0]["election"])).fetchone(), (rows[0]["candidate"], "elections-canada"))
        res = {"label": "2025", "rows": [{"candidate": "Shannon Miedema", "votes": 30000}]}
        gaps = wk.disagreements(conn, "12006", [(res, "u", 1)])
        self.assertEqual(len(gaps), 1)
        res["rows"][0]["votes"] = 32886
        self.assertEqual(wk.disagreements(conn, "12006", [(res, "u", 1)]), [])

    def test_the_page_credits_wikipedia_only_where_it_is_used(self):
        by = {"1997": [{"cand": "Alexa McDonough", "p": "NDP", "v": 21837, "s": 49.0, "ch": None, "pos": 1, "won": 1, "inc": 0,
                        "el": None, "to": 44544, "mj": 11476, "src": "wikipedia", "url": "https://en.wikipedia.org/x", "day": None,
                        "seat": "Halifax", "link": "same name"}]}
        s = {"n": "Halifax", "nf": "", "pv": "Nova Scotia", "top": [], "lab": "1997", "c": "#ccc", "pt": "Vacant"}
        page = cc.seat_page("12006", s, by, [], "28 October 2026")
        self.assertIn("Results before 2004: Wikipedia, CC BY-SA 4.0.", page)
        self.assertNotIn("CC BY-SA", cc.seat_page("12006", s, {}, [], "28 October 2026"))

    def test_party_families_take_in_the_old_parties(self):
        self.assertEqual(cc.family("Progressive Conservative"), "Conservative")
        self.assertEqual(cc.family("CCF"), "NDP")
        self.assertEqual(cc.family("Canadian Alliance"), "Reform / Alliance")
        self.assertEqual(cc.family("Social Credit"), "Social Credit")


class TwoMemberRuleTests(unittest.TestCase):
    def test_two_independents_do_not_make_a_two_member_riding(self):
        res = {"label": "1993", "rows": [{"party": p, "votes": v, "elected": False, "acclaimed": False}
                                         for p, v in (("Liberal", 5), ("PC", 4), ("Independent", 2), ("Independent", 1))]}
        wk.winners(res)
        self.assertEqual([r["elected"] for r in res["rows"]], [True, False, False, False])


class HoleTests(unittest.TestCase):
    def test_a_run_never_crosses_the_elections_not_yet_held(self):
        def won(p):
            return [{"cand": "A", "p": p, "v": 10, "s": 60.0, "ch": None, "pos": 1, "won": 1, "to": 15, "mj": 5},
                    {"cand": "B", "p": "NDP", "v": 5, "s": 30.0, "ch": None, "pos": 2, "won": 0, "to": 15, "mj": None}]
        by = {k: won("Liberal") for k in ("1993", "1997", "2000", "2015", "2019", "2021", "2025")}
        lad = {k: i for i, k in enumerate(("1993", "1997", "2000", "2015", "2019", "2021", "2025"))}
        st = cc.story(by, lad)
        self.assertEqual(st["chart"]["el"][0], "1993")
        self.assertTrue(st["hole"])
        self.assertEqual(st["runs"][0][1], "2015")


T12_2004 = ("Province,Electoral District/Circonscription,Candidate/Candidat,Candidate Residence/Résidence du candidat,"
            "Candidate Occupation/Profession du candidat,Votes Obtained/Votes obtenus,Percentage of Votes Obtained /Pourcentage des votes obtenus,"
            "Majority/Majorité,Majority Percentage/Pourcentage de majorité\n"
            'Newfoundland and Labrador/Terre-Neuve-et-Labrador,Avalon,R. John Efford ** Liberal/Libéral,"Bareneed",x,18335,58.34,9124,29\n'
            'Newfoundland and Labrador/Terre-Neuve-et-Labrador,Avalon,Rick Dalton Conservative/conservateur,"Harbour Main",x,9211,29.31,,\n'
            'Newfoundland and Labrador/Terre-Neuve-et-Labrador,Bonavista--Exploits,Scott Simms Liberal/Libéral,x,x,15000,50,1000,3\n'
            'Newfoundland and Labrador/Terre-Neuve-et-Labrador,Bonavista--Exploits,A Tory Conservative/conservateur,x,x,14000,47,,\n'
            'Nova Scotia/Nouvelle-Écosse,Halifax,Alexa McDonough ** N.D.P./N.P.D.,x,x,20000,47,5000,12\n')
T11_2004 = ("Province,Electoral District/Circonscription,Population,Electors/Électeurs,Polling Stations/Bureaux de scrutin,"
            "Valid Ballots/Bulletins valides\n"
            "Newfoundland and Labrador/Terre-Neuve-et-Labrador,Avalon,79548,63745,264,31426\n")
T12_2011 = HEAD12 + (
    '"Newfoundland and Labrador/Terre-Neuve-et-Labrador","Avalon","10001","Scott Andrews ** Liberal/Libéral","x","x",16008,44,1259,3.5\n'
    '"Newfoundland and Labrador/Terre-Neuve-et-Labrador","Bonavista--Gander--Grand Falls--Windsor","10002","Scott Simms ** Liberal/Libéral","x","x",17000,57,9000,30\n'
    '"Nova Scotia/Nouvelle-Écosse","Halifax","12006","Megan Leslie ** NDP-New Democratic Party/NPD-Nouveau Parti démocratique","x","x",23746,51.7,8000,17\n')
SYNOPSIS = """<table><caption>Table 5. List of candidates and individual results</caption><tbody>
<tr><th id="cr1">Electoral district</th><th id="cc1">Candidate and affiliation</th><th id="cc2">Place</th><th id="cc3">Occupation</th>
<th id="cc4">Votes obtained</th><th id="cc5">Percentage</th></tr>
<tr><th rowspan="2" id="cr2" headers="cr1">London North Centre</th><th headers="cr1 cr2 cc1" id="cr3">Glen Pearson (Liberal)</th>
<td>London</td><td>Firefighter</td><td><div>13,285</div></td><td><div>34.87</div></td></tr>
<tr><th headers="cr1 cr2 cc1" id="cr4">Megan Walker (N.D.P.)</th><td>London</td><td>x</td><td><div>5,365</div></td><td><div>14.08</div></td></tr>
</tbody></table>"""
POLL = """<title>June 30, 2014, By-elections &ndash; Poll-by-poll results</title><div>June 30, 2014, By-elections</div>
<div>Poll-by-poll results</div><div>Ontario</div><div>Scarborough&mdash;Agincourt</div>
<table><tr><th>Electors on lists</th></tr><tr><td>Arnold Chan</td><td>Liberal</td><td>Trevor Ellis</td><td>Conservative</td></tr>
<tr><td>Totals</td><td>12,868</td><td>6,344</td><td>121</td><td>19,333</td><td>74,062</td></tr></table>
<p>Difference between the valid votes received by the first and second candidates (majority): 6,524 (30.1%)</p>"""


class OlderResultsTests(unittest.TestCase):
    def test_a_file_without_numbers_is_numbered_by_name_then_by_place(self):
        by = pr.parse_table12(T12_2004)
        self.assertIn("p:10:avalon", by)
        ref = pr.parse_table12(T12_2011)
        got = pr.resolve_numbers(by, ref, "2004")
        self.assertEqual(got["10001"][0]["candidate"], "R. John Efford")
        self.assertEqual(got["10002"][0]["seat"], "Bonavista—Exploits")        # renamed in 2004: numbered by its place
        self.assertEqual(got["12006"][0]["party"], "NDP")
        self.assertEqual(pr.parse_table11(T11_2004)["p:10:avalon"], (63745, 31426))

    def test_a_by_election_candidates_table(self):
        got = pr.parse_candidates_table(SYNOPSIS)
        self.assertEqual([(r["candidate"], r["party"], r["votes"]) for r in got["London North Centre"]],
                         [("Glen Pearson", "Liberal", 13285), ("Megan Walker", "NDP", 5365)])

    def test_a_poll_by_poll_page_totals(self):
        district, rows, electors, majority = pr.parse_poll_page(POLL)
        self.assertEqual(district, "Scarborough—Agincourt")
        self.assertEqual([(r["candidate"], r["party"], r["votes"]) for r in rows], [("Arnold Chan", "Liberal", 12868),
                                                                                    ("Trevor Ellis", "Conservative", 6344)])
        self.assertEqual((electors, majority), (74062, 6524))

    def test_change_stays_within_one_representation_order(self):
        ge = {"2025": pr.parse_table12(GE25), "2021": pr.parse_table12(GE21), "2011": pr.parse_table12(T12_2011)}
        names = pr.current_names(ge["2025"], [])
        rows, _u = pr.build(ge, {}, {}, [], names)
        hal21 = next(r for r in rows if r["current"] == "12006" and r["election"] == "2021" and r["position"] == 1)
        self.assertIsNone(hal21.get("change"))          # 2011 was on the 2003 boundaries
        self.assertTrue(any(r["current"] == "12006" and r["election"] == "2011" for r in rows))


class OlderByElectionVariantsTests(unittest.TestCase):
    def test_the_2007_table_has_the_district_in_its_first_cell(self):
        page = ('<caption>Table 5. List of candidates and individual results</caption><tr><th>Electoral district</th>'
                '<th>Candidate and affiliation</th><th>P</th><th>O</th><th>V</th><th>%</th></tr>'
                '<tr><td><span class="bold">Outremont</span></td><td>Thomas Mulcair<br />(New Democratic Party)</td>'
                '<td>B</td><td>L</td><td>11,374</td><td>47.50</td></tr>'
                '<tr><td>&nbsp;</td><td>Jocelyn Coulon<br />(Liberal Party of Canada)</td><td>M</td><td>P</td><td>6,933</td><td>28.95</td></tr></table>')
        got = pr.parse_candidates_table(page)["Outremont"]
        self.assertEqual([(r["candidate"], r["party"], r["votes"]) for r in got],
                         [("Thomas Mulcair", "NDP", 11374), ("Jocelyn Coulon", "Liberal", 6933)])

    def test_the_2012_poll_page_puts_the_party_in_brackets(self):
        page = ('<div>Poll-by-poll results</div><div>Ontario</div><div>Durham</div><th>Number of</th><th>ballots for</th>'
                '<th>Grant Humes</th><th>(Liberal)</th><th>ballots for</th><th>Erin O\'Toole</th><th>(Conservative)</th>'
                '<td>Totals</td><td>5,887</td><td>17,280</td><td>115</td><td>34,183</td><td>95,710</td><p>(majority): 11,393 (33.6%)</p>')
        district, rows, electors, majority = pr.parse_poll_page(page)
        self.assertEqual((district, rows[0]["candidate"], rows[0]["party"], rows[0]["votes"], electors, majority),
                         ("Durham", "Erin O'Toole", "Conservative", 17280, 95710, 11393))

    def test_the_november_2014_poll_page_and_its_twice_escaped_names(self):
        page = ('<div>Poll-by-poll results</div><div>ONTARIO</div><div>Whitby&amp;ndash;Oshawa</div>'
                '<td>Totals</td><td>&nbsp;</td><td>Number of</td><td>ballots for</td><td>Celina Caesar-Chavannes</td><td>Liberal</td>'
                '<td>Number of</td><td>ballots for</td><td>Pat Perkins</td><td>Conservative</td><td>Rejected ballots</td><td>Total votes</td>'
                '<td>Electors on lists</td><td>Totals</td><td>14,083</td><td>17,082</td><td>102</td><td>31,267</td><td>109,327</td>'
                '<p>(majority): 2,999 (8.7%)</p>')
        district, rows, electors, majority = pr.parse_poll_page(page)
        self.assertEqual((district, rows[0]["candidate"], rows[0]["votes"], electors, majority),
                         ("Whitby–Oshawa", "Pat Perkins", 17082, 109327, 2999))
