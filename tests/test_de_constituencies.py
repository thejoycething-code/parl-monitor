"""Germany's Constituencies page (29 October 2026): the Wahlkreis boundaries
(tools/fetch_boundaries.py --de), the results puller (tools/
pull_de_seat_results.py, src/de_seat_results.py) and the pages
(src/de_constituencies.py). Fixtures: tests/fixtures/de_seat_results/, small
extracts of the Bundeswahlleiterin's files (btw_kerg.zip with every election's
file cut to Wahlkreise 1, 14, 92 and 93; the 2025 kerg2.csv likewise; nine
members of gewaehlte_02.xml with the postcode, residence, birthplace, birth
year, occupation and sex blanked). No live calls."""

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
import pull_de_seat_results as pr  # noqa: E402
from src import country_site, db, de_constituencies as dc, de_parties, de_seat_results as ds  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "de_seat_results")
STAMP = "2026-10-29T12:00:00+00:00"


def raw(name):
    with open(os.path.join(FIX, name), "rb") as handle:
        data = handle.read()
    return gzip.decompress(data) if name.endswith(".gz") else data


FILES = {ds.KERG_ZIP: "btw_kerg.zip", ds.KERG2_2025: "kerg2-2025.csv.gz", ds.ELECTED_2025: "gewaehlte-2025.xml.gz"}


class FakeClient:
    """Serves the fixtures by URL; refuse= names URLs it refuses."""

    def __init__(self, refuse=()):
        self.asked, self.refuse = [], refuse

    def get_bytes(self, url, feed, slug, timeout=None, archive=True):
        self.asked.append((url, archive))
        if url in self.refuse or url not in FILES:
            from src.http import FetchError
            raise FetchError(url, feed, slug, 403, "refused in the test")
        return raw(FILES[url])


def store_conn():
    conn = db.init_db(sqlite3.connect(":memory:"))
    conn.row_factory = None
    return conn


def pulled():
    conn = store_conn()
    pr.run(conn, FakeClient(), STAMP, log=lambda *_: None)
    return conn


def shapefile(shapes):
    """A polygon .shp from [[ring, ...], ...], as tests/test_br_constituencies.py."""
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
    def test_every_election_since_1949_is_read_from_the_zip(self):
        years = ds.read_zip(raw("btw_kerg.zip"))
        self.assertEqual(sorted(years), sorted(y for y in ds.ELECTIONS if y != 2025))
        self.assertEqual(years[1994][1]["name"], "Flensburg - Schleswig")
        self.assertEqual(years[1994][1]["land"], "SH")
        self.assertEqual(years[2002][1]["land"], "SH")                    # the file's 901
        self.assertEqual(years[2013][1]["land"], "SH")                    # the file's 1

    def test_1949_had_one_vote_and_the_vorperiode_columns_are_skipped(self):
        years = ds.read_zip(raw("btw_kerg.zip"))
        a, r, _l = ds.rows_for(1949, years[1949])
        self.assertTrue(all(x["zweit"] is None for x in r))
        self.assertIsNone(a[0]["valid_zweit"])
        a13, r13, _ = ds.rows_for(2013, years[2013])
        wk1 = [x for x in r13 if x["wkr"] == 1]
        self.assertAlmostEqual(sum(x["erst_pct"] for x in wk1 if x["erst_pct"]), 100.0, delta=1.0)
        self.assertTrue(all(x["erst_prev"] is None for x in wk1))         # no Vorperiode before 2025

    def test_the_1980s_spaced_and_spelled_out_labels_are_the_parties(self):
        years = ds.read_zip(raw("btw_kerg.zip"))
        _a, r, _l = ds.rows_for(1983, years[1983])
        parties = {x["party"] for x in r}
        self.assertIn("CDU", parties)
        self.assertNotIn("C D U", parties)
        self.assertIn("GRÜNE", parties)
        self.assertEqual(de_parties.canonical("PDS"), "Die Linke")
        self.assertEqual(de_parties.canonical("F.D.P."), "FDP")

    def test_2025_says_who_won_and_whether_the_seat_was_taken(self):
        areas = ds.long(ds.decode(raw("kerg2-2025.csv.gz")))
        members = ds.elected(raw("gewaehlte-2025.xml.gz"))
        a, r, l = ds.rows_for(2025, areas, members)
        by = {x["wkr"]: x for x in a}
        self.assertEqual((by[1]["winner_party"], by[1]["covered"], by[1]["elected"]), ("CDU", 0, None))   # Flensburg: no seat
        self.assertEqual((by[14]["winner_party"], by[14]["covered"]), ("AfD", 0))
        self.assertEqual((by[92]["winner_party"], by[92]["covered"], by[92]["elected"]), ("SPD", 1, "Sanae Abdi"))
        self.assertEqual(by[92]["margin"], 456)
        spd = next(x for x in r if x["wkr"] == 92 and x["party"] == "SPD")
        self.assertIsNotNone(spd["erst_prev_pct"])                        # 2021 recalculated onto 2025's lines
        self.assertEqual({x["name"] for x in l if x["wkr"] == 92}, {"Serap Güler", "Fabian Jacobi"})

    def test_no_personal_data_is_kept(self):
        members = ds.elected(raw("gewaehlte-2025.xml.gz"))
        for row in members["list"]:
            self.assertEqual(set(row), {"wkr", "name", "land", "party", "place"})
        self.assertTrue(all(isinstance(v, str) for v in members["direct"].values()))

    def test_names_fold_across_spellings(self):
        self.assertEqual(ds.fold("Flensburg - Schleswig"), ds.fold("FLENSBURG – SCHLESWIG"))
        self.assertEqual(ds.tidy("FLENSBURG – SCHLESWIG"), "Flensburg – Schleswig")
        self.assertEqual(ds.tidy("HAMBURG-NORD II"), "Hamburg-Nord II")


class StoreTests(unittest.TestCase):
    def test_a_run_reads_each_election_once_and_never_archives(self):
        conn = store_conn()
        client, logs = FakeClient(), []
        gaps = pr.run(conn, client, STAMP, log=logs.append)
        self.assertTrue(all(archive is False for _u, archive in client.asked))
        self.assertEqual(len(client.asked), 3)
        self.assertTrue(any("only 4 Wahlkreise" in g for g in gaps))          # the fixture is four Wahlkreise
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM de_seat_events WHERE read_at IS NOT NULL").fetchone()[0], 21)
        again = FakeClient()
        pr.run(conn, again, "2026-11-05T12:00:00+00:00", log=logs.append)
        self.assertEqual(again.asked, [])                                     # all read: nothing asked

    def test_a_refusal_is_a_gap_and_the_stored_rows_stand(self):
        conn = pulled()
        before = conn.execute("SELECT COUNT(*) FROM de_seat_results").fetchone()[0]
        gaps = pr.run(conn, FakeClient(refuse=(ds.KERG2_2025,)), STAMP, force=True, log=lambda *_: None)
        self.assertTrue(any(g.startswith("2025's results unreadable") for g in gaps))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM de_seat_results").fetchone()[0], before)
        self.assertTrue(conn.execute("SELECT COUNT(*) FROM gaps WHERE feed = ?", (ds.FEED,)).fetchone()[0])


class BoundaryTests(unittest.TestCase):
    def test_wahlkreise_from_a_shapefile_in_degrees(self):
        west = [(9.0, 54.0), (9.0, 54.5), (9.5, 54.5), (9.5, 54.0), (9.0, 54.0)]
        east = [(9.5, 54.0), (9.5, 54.5), (10.0, 54.5), (10.0, 54.0), (9.5, 54.0)]
        feats = fb.de_features(dbf([("2", "Nordfriesland", "01"), ("1", "Flensburg – Schleswig", "01")],
                                   (("WKR_NR", 3), ("WKR_NAME", 40), ("LAND_NR", 2))),
                               shapefile([[west], [east]]), tol=50.0, min_area=1.0)
        self.assertEqual([f["properties"]["cd"] for f in feats], ["001", "002"])
        self.assertEqual(feats[0]["properties"]["ld"], "SH")
        self.assertAlmostEqual(feats[0]["properties"]["x"], 9.75, places=1)

    def test_the_committed_file_has_the_299_wahlkreise(self):
        feats = dc.features()
        self.assertEqual(len(feats), 299)
        self.assertEqual(len({f["properties"]["ld"] for f in feats}), 16)


class PageTests(unittest.TestCase):
    FEATS = [{"type": "Feature", "properties": {"cd": "{0:03d}".format(n), "n": nm, "ld": ld, "x": 9.5, "y": 54.5},
              "geometry": {"type": "Polygon", "coordinates": [[[9, 54], [9, 55], [10, 55], [10, 54], [9, 54]]]}}
             for n, nm, ld in ((1, "Flensburg – Schleswig", "SH"), (14, "Rostock – Landkreis Rostock II", "MV"),
                               (92, "Köln I", "NW"), (93, "Köln II", "NW"))]

    def store(self):
        conn = pulled()
        conn.execute("INSERT INTO de_mdb (mdb_id, nachname, vorname, partei, captured_at) VALUES ('1', 'Börnsen', 'Wolfgang', 'CDU', '')")
        conn.execute("INSERT INTO de_mdb_terms (mdb_id, wp, von, mandatsart, wkr_nummer, wkr_name) "
                     "VALUES ('1', 13, '10.11.1994', 'Direktwahl', '1', 'Flensburg - Schleswig')")
        conn.execute("INSERT INTO de_mdb (mdb_id, nachname, vorname, partei, captured_at) VALUES ('2', 'Wrong', 'Person', 'SPD', '')")
        conn.execute("INSERT INTO de_mdb_terms (mdb_id, wp, von, mandatsart, wkr_nummer) VALUES ('2', 1, '07.09.1949', 'Direktwahl', '1')")
        conn.execute("INSERT INTO de_members (person_id, name, party, constituency, mandate_won, sitting, first_seen, last_seen) VALUES "
                     "('68376', 'Sanae Abdi', 'SPD', '92 - Köln I (Bundestag 2025 - 2029)', 'constituency', 1, '', ''),"
                     "('68565', 'Serap Güler', 'CDU/CSU', '92 - Köln I (Bundestag 2025 - 2029)', 'list', 1, '', ''),"
                     "('1', 'Old Member', 'SPD', '92 - Köln I (Bundestag 2021 - 2025)', 'constituency', 1, '', '')")
        return conn

    def test_the_history_is_linked_by_name_whatever_the_number(self):
        conn = self.store()
        ar = dc.areas(conn)
        self.assertEqual(dc.chain(ar, 1, "Flensburg – Schleswig")[-1], 1976)      # 'Flensburg' until 1972
        # Köln I was 93 until 2021 and is 92 since 2025: linked by name (Chris, 29 October 2026).
        self.assertEqual(dc.linked(ar, 92, "Köln I"), [(2025, 92), (2021, 93), (2017, 93), (2013, 93)])
        self.assertEqual(dc.renumbered(ar, 92, "Köln I")[0], (2021, 93))
        # Today's 93 is Köln II: it never takes the old 93's (Köln I's) results.
        self.assertEqual(dc.chain(ar, 93, "Köln II"), [2025])

    def test_winners_are_named_from_the_register_except_1949(self):
        conn = self.store()
        ar = dc.areas(conn)
        held, held_as = dc.holders(conn)
        self.assertEqual(dc.winner_name(1994, ar[1994][1], held, held_as), "Wolfgang Börnsen")
        self.assertIsNone(dc.winner_name(1949, ar[1949][1], held, held_as))   # the Länder's own numbers: never joined

    def test_sitting_members_by_wahlkreis_with_profiles(self):
        conn = self.store()
        with tempfile.TemporaryDirectory() as prof:
            os.makedirs(os.path.join(prof, "de"))
            open(os.path.join(prof, "de", "sanae-abdi-68376.md"), "w").close()
            got = dc.sitting(conn, prof)[92]
        self.assertEqual([m[0] for m in got], ["Sanae Abdi", "Serap Güler"])     # this term's only, the direct member first
        self.assertEqual(got[0][2], "/de/members/sanae-abdi-68376.html")
        self.assertIsNone(got[1][2])

    def test_write_builds_the_index_and_a_page_per_wahlkreis(self):
        conn = self.store()
        old = dc.features
        dc.features = lambda: self.FEATS
        try:
            with tempfile.TemporaryDirectory() as site:
                self.assertEqual(dc.write(site, "fr", conn), [])
                files = dc.write(site, "de", conn)
                self.assertIn(os.path.join(site, "de", "constituencies.html"), files)
                page = open(os.path.join(site, "de", "constituencies", "001-flensburg-schleswig.html"), encoding="utf-8").read()
                self.assertIn("Zweitstimmendeckung", page)
                self.assertIn("no seat", page)
                self.assertIn("Wolfgang Börnsen", page)
                self.assertIn("Datenlizenz Deutschland", page)
                self.assertIn("/geo/de-wk.geojson", page)
                koeln = open(os.path.join(site, "de", "constituencies", "092-koln-i.html"), encoding="utf-8").read()
                self.assertIn("Sanae Abdi", koeln)
                self.assertIn("93 in 2013, 2017, 2021: linked by name", koeln)      # the earlier numbers, named
                self.assertIn("(then Wahlkreis 93)", koeln)                         # and on each older result
                self.assertIn("4 elections since 2013 under this name", koeln)
                index = open(os.path.join(site, "de", "constituencies.html"), encoding="utf-8").read()
                self.assertIn("Erststimme", index)
                self.assertIn("Geobasis-DE", index)
        finally:
            dc.features = old

    def test_nothing_is_written_before_results_are_pulled(self):
        with tempfile.TemporaryDirectory() as site:
            self.assertEqual(dc.write(site, "de", store_conn()), [])

    def test_the_seat_chart_is_the_uk_one(self):
        js = dc.seat_js()
        self.assertIn("sp-chart", js)
        self.assertNotIn("westminster", js)
        self.assertIn("de-wk.geojson", js)

    def test_the_sidebar_links_the_page_where_it_exists(self):
        with tempfile.TemporaryDirectory() as site:
            os.makedirs(os.path.join(site, "de"))
            old = country_site.SITE_DIR
            country_site.use_site(site)
            try:
                open(os.path.join(site, "de", "constituencies.html"), "w").close()
                ed = country_site.edition("de")
                self.assertIn("Constituencies", [t[1] for t in ed["tools"]])
                self.assertEqual(country_site.country_active(ed, "constituencies/001-flensburg-schleswig.html"),
                                 "/de/constituencies.html")
            finally:
                country_site.use_site(old)


if __name__ == "__main__":
    unittest.main()
