"""Switzerland's Constituencies page (29 October 2026): the canton boundaries
(tools/fetch_boundaries.py --ch), the results puller (tools/
pull_ch_seat_results.py, src/ch_seat_results.py) and the pages
(src/ch_constituencies.py). Fixtures: tests/fixtures/ch_seat_results/, small
extracts of the BFS's files (Genève, Appenzell Innerrhoden, Obwalden and the
country, 2015-2023; Genève's candidates and two of Zürich's, the birth date,
sex, residence and profession blanked). No live calls."""

import gzip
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
import pull_ch_seat_results as pr  # noqa: E402
from src import ch_constituencies as cc, ch_seat_results as cs, ch_store, country_site, db  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "ch_seat_results")
NAMES = {"nr-parties": "nr-parties.csv.gz", "nr-elected-2023": "nr-elected-2023.csv.gz", "sr-2023-1": "sr-2023-1.json.gz",
         "sr-2023-2": "sr-2023-2.json.gz", "party-names": "party-names.json.gz"}


def fixture(kind):
    with gzip.open(os.path.join(FIX, NAMES[kind]), "rb") as handle:
        return handle.read()


class FakeClient:
    """Serves the fixtures by URL; `refuse` names files refused."""

    def __init__(self, refuse=()):
        self.asked, self.refuse = [], refuse

    def get_bytes(self, url, feed, slug, timeout=None, archive=True):
        self.asked.append((url, archive))
        for kind in NAMES:
            if url == cs.url(kind) and kind not in self.refuse:
                return fixture(kind)
        from src.http import FetchError
        raise FetchError(url, feed, slug, 1, "refused in the test")


def store_conn():
    return ch_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))


def loaded():
    conn = store_conn()
    pr.run(conn, FakeClient(), "2026-10-29T12:00:00+00:00", log=lambda *_: None)
    return conn


def shapefile(shapes):
    """A polygon .shp from [[ring, ...], ...] (rings of (x, y)), as tests/test_br_constituencies.py."""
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


def dbf(rows, fields):
    hlen = 32 + 32 * len(fields) + 1
    rlen = 1 + sum(n for _f, n in fields)
    out = struct.pack("<BBBBIHH20x", 3, 126, 10, 28, len(rows), hlen, rlen)
    for name, n in fields:
        out += name.encode().ljust(11, b"\0") + b"C" + b"\0" * 4 + bytes([n]) + b"\0" * 15
    out += b"\r"
    for r in rows:
        out += b" " + b"".join(r[i].encode("utf-8").ljust(n)[:n] for i, (_f, n) in enumerate(fields))
    return out + b"\x1a"


class ParseTests(unittest.TestCase):
    def test_the_time_series_has_seats_and_shares_by_canton(self):
        rows = cs.party_rows(fixture("nr-parties"))
        ge23 = {r["party"]: r for r in rows if r["canton"] == "GE" and r["year"] == 2023}
        self.assertEqual(sum(r["seats"] for r in ge23.values()), 12)
        self.assertEqual((ge23["SP"]["seats"], ge23["SP"]["share"]), (3, 18.35))
        ch23 = [r for r in rows if r["canton"] == "CH" and r["year"] == 2023]
        self.assertEqual(sum(r["seats"] for r in ch23), 200)
        self.assertEqual({r["canton"] for r in rows}, {"CH", "GE", "AI", "OW"})

    def test_only_the_elected_canton_rows_and_no_personal_data(self):
        rows = cs.nr_elected(fixture("nr-elected-2023"))
        self.assertEqual(len([r for r in rows if r["canton"] == "GE"]), 12)       # the six not elected and the communes left out
        self.assertEqual(rows[0]["name"], "Simone De Montmollin")
        heer = next(r for r in rows if r["last_name"] == "Heer")
        self.assertEqual((heer["name"], heer["canton"], heer["votes"]), ("Alfred Heer", "ZH", 131951))  # "'Alfred 'Fredi''"
        for key in ("geburtsdatum", "beruf", "wohnort", "geschlecht", "birth"):
            self.assertNotIn(key, rows[0])

    def test_the_standerat_rounds_keep_every_candidate(self):
        names = cs.party_names(fixture("party-names"))
        self.assertEqual((names[4], names[34], names[35]), ("SVP", "Mitte", "Übrige"))
        r1, stamp = cs.sr_round(fixture("sr-2023-1"), names)
        r2, _ = cs.sr_round(fixture("sr-2023-2"), names)
        self.assertTrue(stamp.startswith("2023-11"))
        self.assertFalse([r for r in r1 if r["canton"] == "GE" and r["elected"]])    # no one in the first round
        self.assertEqual(sorted(r["name"] for r in r2 if r["elected"]), ["Carlo Sommaruga", "Mauro Poggia"])
        ai = [r for r in r1 if r["canton"] == "AI"]
        self.assertEqual((len(ai), ai[0]["votes"], ai[0]["elected"]), (1, None, 1))   # the Landsgemeinde: no count
        self.assertEqual({r["list_name"] for r in r1 if r["canton"] == "OW"}, {"tacit"})

    def test_unreadable_files_raise(self):
        with self.assertRaises(cs.Unreadable):
            cs.party_rows(b"<html>no</html>")
        with self.assertRaises(cs.Unreadable):
            cs.sr_round(b'{"wahl_jahr": 2023}', {})


class RunTests(unittest.TestCase):
    def test_a_run_reads_each_file_once_never_archived(self):
        conn, client = store_conn(), FakeClient()
        logs = []
        gaps = pr.run(conn, client, "2026-10-29T12:00:00+00:00", log=logs.append)
        self.assertTrue(any("14 Nationalrat members elected" in g for g in gaps))   # a Genève-and-two file is not all 200
        self.assertTrue(all(archive is False for _u, archive in client.asked))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM ch_seat_results WHERE council = 'SR' AND elected = 1").fetchone()[0], 4)
        asked = len(client.asked)
        pr.run(conn, client, "2026-11-05T12:00:00+00:00", log=logs.append)
        self.assertEqual(len(client.asked), asked)                     # read once: nothing asked again
        self.assertEqual(conn.execute("SELECT last_seen FROM ch_seat_events WHERE kind = 'sr-2023-1'").fetchone()[0],
                         "2026-11-05T12:00:00+00:00")                  # but re-stamped for Data health

    def test_a_refusal_is_a_gap_and_asked_again(self):
        conn = store_conn()
        gaps = pr.run(conn, FakeClient(refuse=("sr-2023-2",)), "2026-10-29T12:00:00+00:00", log=lambda *_: None)
        self.assertTrue(any(g.startswith("sr-2023-2 unreadable") for g in gaps))
        self.assertTrue(cs.due(conn, "sr-2023-2"))
        self.assertFalse(cs.due(conn, "sr-2023-1"))
        self.assertTrue(conn.execute("SELECT COUNT(*) FROM gaps WHERE feed = 'ch-seat-results'").fetchone()[0])


class BoundaryTests(unittest.TestCase):
    def test_lv95_to_wgs84_matches_swisstopos_worked_example(self):
        lon, lat = fb.lv95_to_wgs84(2700000.0, 1100000.0)       # swisstopo's example: 8°43'49.79", 46°02'38.87"
        self.assertAlmostEqual(lon, 8 + 43 / 60 + 49.79 / 3600, places=4)
        self.assertAlmostEqual(lat, 46 + 2 / 60 + 38.87 / 3600, places=4)

    def test_cantons_from_a_shapefile_in_lv95(self):
        west = [(2600000.0, 1200000.0), (2600000.0, 1210000.0), (2610000.0, 1210000.0), (2610000.0, 1200000.0), (2600000.0, 1200000.0)]
        east = [(2610000.0, 1200000.0), (2610000.0, 1210000.0), (2620000.0, 1210000.0), (2620000.0, 1200000.0), (2610000.0, 1200000.0)]
        feats = fb.ch_features(dbf([("2", "Bern"), ("11", "Solothurn")], (("KANTONSNUM", 2), ("NAME", 30))),
                               shapefile([[west], [east]]), tol=100.0, min_area=1.0)
        self.assertEqual([f["properties"]["cd"] for f in feats], ["BE", "SO"])
        be = feats[0]["properties"]
        self.assertEqual(be["n"], "Bern")
        self.assertAlmostEqual(be["x"], 7.51, places=1)
        self.assertAlmostEqual(be["y"], 46.99, places=1)

    def test_the_committed_file_has_the_26_cantons(self):
        feats = cc.features()
        self.assertEqual(len(feats), 26)
        self.assertEqual({f["properties"]["cd"] for f in feats}, set(cs.CANTONS))


class PageTests(unittest.TestCase):
    FEATS = [{"type": "Feature", "properties": {"cd": "GE", "n": "Genève", "x": 6.13, "y": 46.22},
              "geometry": {"type": "Polygon", "coordinates": [[[5.95, 46.13], [5.95, 46.37], [6.31, 46.37], [6.31, 46.13], [5.95, 46.13]]]}}]

    def store(self):
        conn = loaded()
        conn.execute("INSERT INTO ch_members (person_number, first_name, last_name, council, canton, active) VALUES "
                     "(4100, 'Mauro', 'Poggia', 'SR', 'GE', 1)")
        return conn

    def test_canton_data_counts_seats_and_names_the_winners(self):
        conn = self.store()
        pbc = {k: v for k, v in cc.parties_by_canton(conn).items() if k != "CH"}
        s = cc.canton_data(conn, self.FEATS, pbc)["GE"]
        self.assertEqual(s["seats"], 12)
        self.assertEqual(s["pt"], "SP")
        self.assertEqual(s["rg"], "French-speaking")
        self.assertEqual(s["st"][0], "SP")
        self.assertEqual(sorted(x[0] for x in s["sr"]), ["Carlo Sommaruga", "Mauro Poggia"])
        self.assertEqual(s["top"][0][0], "Simone De Montmollin")
        self.assertEqual([x[0] for x in s["strip"]], ["2015", "2019", "2023"])

    def test_a_member_links_to_the_profile_only_on_a_unique_surname_canton_and_first_name(self):
        conn = self.store()
        with tempfile.TemporaryDirectory() as prof:
            os.makedirs(os.path.join(prof, "ch"))
            open(os.path.join(prof, "ch", "mauro-poggia-4100.md"), "w").close()
            from src import country_pages
            old = country_pages.profiles_on
            country_pages.profiles_on = lambda code: True
            try:
                links = cc.profile_links(conn, prof)
                row = {"name": "Mauro Poggia", "last_name": "Poggia", "canton": "GE"}
                self.assertEqual(cc.link_of(links, row), "/ch/members/mauro-poggia-4100.html")
                self.assertIsNone(cc.link_of(links, dict(row, name="Marco Poggia")))      # first names disagree
                conn.execute("INSERT INTO ch_members (person_number, first_name, last_name, council, canton, active) VALUES "
                             "(4101, 'Ana', 'Poggia', 'NR', 'GE', 1)")
                self.assertEqual(cc.link_of(cc.profile_links(conn, prof), row), "/ch/members/mauro-poggia-4100.html")  # told apart
                conn.execute("INSERT INTO ch_members (person_number, first_name, last_name, council, canton, active) VALUES "
                             "(4102, 'Mauro A.', 'Poggia', 'NR', 'GE', 1)")
                self.assertIsNone(cc.link_of(cc.profile_links(conn, prof), row))           # two share it: not linked
            finally:
                country_pages.profiles_on = old

    def test_write_builds_the_index_and_a_page_per_canton(self):
        conn = self.store()
        old = cc.features
        cc.features = lambda: self.FEATS
        try:
            with tempfile.TemporaryDirectory() as site:
                self.assertEqual(cc.write(site, "de", conn), [])
                files = cc.write(site, "ch", conn)
                self.assertIn(os.path.join(site, "ch", "constituencies.html"), files)
                self.assertEqual(sorted(os.listdir(os.path.join(site, "ch", "constituencies"))), ["ai.html", "ge.html", "ow.html"])
                page = open(os.path.join(site, "ch", "constituencies", "ge.html"), encoding="utf-8").read()
                self.assertIn("list proportional representation", page)
                self.assertIn("Carlo Sommaruga", page)
                self.assertIn("Federal Statistical Office (BFS)", page)
                self.assertIn("/geo/ch-cantons.geojson", page)
                ai = open(os.path.join(site, "ch", "constituencies", "ai.html"), encoding="utf-8").read()
                self.assertIn("Landsgemeinde, in April, by show of hands", ai)
                ow = open(os.path.join(site, "ch", "constituencies", "ow.html"), encoding="utf-8").read()
                self.assertIn("Tacit election", ow)
                index = open(os.path.join(site, "ch", "constituencies.html"), encoding="utf-8").read()
                self.assertIn("The canton is the constituency", index)
                self.assertIn("swisstopo", index)
        finally:
            cc.features = old

    def test_nothing_is_written_before_results_are_pulled(self):
        with tempfile.TemporaryDirectory() as site:
            self.assertEqual(cc.write(site, "ch", store_conn()), [])

    def test_the_seat_chart_is_the_uk_one(self):
        js = cc.seat_js()
        self.assertIn("sp-chart", js)
        self.assertNotIn("westminster", js)
        self.assertIn("ch-cantons.geojson", js)

    def test_the_sidebar_links_the_page_where_it_exists(self):
        with tempfile.TemporaryDirectory() as site:
            os.makedirs(os.path.join(site, "ch"))
            old = country_site.SITE_DIR
            country_site.use_site(site)
            try:
                self.assertNotIn("Constituencies", [t[1] for t in country_site.edition("ch")["tools"]])
                open(os.path.join(site, "ch", "constituencies.html"), "w").close()
                ed = country_site.edition("ch")
                self.assertIn("Constituencies", [t[1] for t in ed["tools"]])
                self.assertEqual(country_site.country_active(ed, "constituencies/ge.html"), "/ch/constituencies.html")
            finally:
                country_site.use_site(old)


if __name__ == "__main__":
    unittest.main()
