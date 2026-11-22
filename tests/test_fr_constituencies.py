"""France's Constituencies page (29 October 2026): the results puller
(tools/pull_fr_seat_results.py, src/fr_seat_results.py), the boundary
builder (tools/fetch_boundaries.py --fr) and the pages
(src/fr_constituencies.py). Fixtures: tests/fixtures/fr_seat_results/, pages
of data.gouv.fr's tabular API for the Ain (the 2024 circonscription file's
first five rows, the sex columns blanked; the aggregated table's sums for
the Ain's five seats in 2022). No live calls."""

import gzip
import json
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, ROOT)

import fetch_boundaries as fb  # noqa: E402
import pull_fr_seat_results as pr  # noqa: E402
from src import country_site, db, fr_constituencies as fc, fr_seat_results as fs, fr_store  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "fr_seat_results")
STAMP = "2026-10-29T12:00:00+00:00"


def fixture(name):
    with gzip.open(os.path.join(FIX, name + ".json.gz"), "rt", encoding="utf-8") as handle:
        return json.load(handle)


def official(rnd):
    return fs.official_seats(fixture("official-2024-t{0}".format(rnd))["data"])


def aggregated(rnd):
    return fs.aggregated_seats(fixture("agg-2022-t{0}-general".format(rnd))["data"],
                               fixture("agg-2022-t{0}-candidates".format(rnd))["data"], rnd)


class FakeClient:
    """Serves the fixtures for 2024 and 2022 by URL, the candidates in two pages; 2017 is refused."""

    def __init__(self):
        self.asked = []

    def get_bytes(self, url, feed, slug, timeout=None, archive=True):
        self.asked.append((url, archive))
        for year, rnd, kind, name in ((2024, 1, "official", "official-2024-t1"), (2024, 2, "official", "official-2024-t2"),
                                      (2022, 1, "general", "agg-2022-t1-general"), (2022, 2, "general", "agg-2022-t2-general"),
                                      (2022, 2, "candidates", "agg-2022-t2-candidates")):
            if url == fs.query(year, rnd, kind):
                return json.dumps(dict(fixture(name), links={"next": None})).encode()
        if url == fs.query(2022, 1, "candidates"):        # two pages, the second overlapping the first by one row
            rows = fixture("agg-2022-t1-candidates")["data"]
            return json.dumps({"data": rows[:20], "links": {"next": fs.API + "page2"}}).encode()
        if url == fs.API + "page2":
            rows = fixture("agg-2022-t1-candidates")["data"]
            return json.dumps({"data": rows[19:], "links": {"next": None}}).encode()
        from src.http import FetchError
        raise FetchError(url, feed, slug, 1, "refused in the test")


def store_conn():
    return fr_store.ensure_schema(sqlite3.connect(":memory:"))


class CodeTests(unittest.TestCase):
    def test_seat_keys_from_every_coding(self):
        self.assertEqual(fs.seat_key("9", "901"), "09-01")           # 2024 writes Ariège '9'
        self.assertEqual(fs.seat_key("01", "0104"), "01-04")
        self.assertEqual(fs.seat_key("ZA", "02"), "971-02")          # the aggregated table's overseas codes
        self.assertEqual(fs.seat_key("ZZ", "ZZ11"), "ZZ-11")
        self.assertEqual(fs.seat_key("2A", "2A01"), "2A-01")

    def test_names_read_as_names(self):
        self.assertEqual(fc.display("Charles DE LA VERPILLIÈRE"), "Charles de La Verpillière")
        self.assertEqual(fc.display("Marine LE PEN"), "Marine Le Pen")
        self.assertEqual(fc.display("Valéry GISCARD D'ESTAING"), "Valéry Giscard d'Estaing")


class AssembleTests(unittest.TestCase):
    def test_the_2024_file_gives_both_rounds_and_the_ministrys_elected(self):
        t1, t2 = official(1), official(2)
        self.assertEqual([s["circ"] for s in t1], ["01-01", "01-02", "01-03", "01-04", "01-05"])
        won = fs.elected({1: t1, 2: t2})
        self.assertEqual(len(won), 5)
        self.assertEqual(won["01-01"]["name"], "Xavier BRETON")
        self.assertEqual(won["01-01"]["nuance"], "LR")
        top = t1[0]["cands"][0]
        self.assertEqual(top["position"], 1)
        self.assertAlmostEqual(sum(c["share"] for c in t1[0]["cands"]), 100.0, delta=0.1)
        for c in t1[0]["cands"]:
            self.assertEqual(set(c), {"panel", "name", "nuance", "votes", "elected", "position", "share"})   # no sex

    def test_the_aggregated_table_is_put_in_seats_by_first_polling_station(self):
        seats, problems = aggregated(1)
        self.assertEqual(problems, [])
        self.assertEqual(len(seats), 5)
        s = next(x for x in seats if x["circ"] == "01-01")
        self.assertEqual(sum(c["votes"] for c in s["cands"]), s["expressed"])
        self.assertIn("Xavier BRETON", [c["name"] for c in s["cands"]])
        self.assertFalse(any(c["elected"] for x in seats for c in x["cands"]))    # nobody over half in the Ain's first round
        t2, problems = aggregated(2)
        self.assertEqual(problems, [])
        won = fs.elected({1: seats, 2: t2})
        self.assertEqual(won["01-01"]["name"], "Xavier BRETON")
        self.assertEqual(len(won), 5)

    def test_the_first_round_rule(self):
        g = [{"code_departement": "ZZ", "libelle_departement": "Français établis hors de France", "code_circonscription": "05",
              "libelle_circonscription": "5ème circonscription", "id_brut_miom__min": "ZZ1", "inscrits__sum": 1000,
              "votants__sum": 400, "exprimes__sum": 300, "blancs__sum": 50, "nuls__sum": 50}]
        cands = [{"code_departement": "ZZ", "no_panneau": 1, "nom": "A", "prenom": "Anne", "nuance": "ENS", "voix__sum": 200,
                  "id_brut_miom__min": "ZZ1"},
                 {"code_departement": "ZZ", "no_panneau": 2, "nom": "B", "prenom": "Bob", "nuance": "UG", "voix__sum": 100,
                  "id_brut_miom__min": "ZZ1"}]
        seats, _ = fs.aggregated_seats(g, cands, 1)
        self.assertEqual([c["elected"] for c in seats[0]["cands"]], [0, 0])     # 200 is under a quarter of 1,000 registered
        g[0]["inscrits__sum"] = 800
        seats, _ = fs.aggregated_seats(g, cands, 1)
        self.assertEqual([c["elected"] for c in seats[0]["cands"]], [1, 0])
        cands[1]["voix__sum"] = 200
        _seats, problems = fs.aggregated_seats(g, cands, 2)
        self.assertTrue(any("tie" in p for p in problems))
        cands[1]["id_brut_miom__min"] = "ZZ9"
        _seats, problems = fs.aggregated_seats(g, cands, 2)
        self.assertTrue(any("no seat starts" in p for p in problems))


class RunTests(unittest.TestCase):
    def test_a_run_reads_what_is_due_through_the_api_and_a_refusal_is_a_gap(self):
        conn = fr_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))
        client, logs = FakeClient(), []
        gaps = pr.run(conn, client, STAMP, log=logs.append)
        self.assertTrue(any(g.startswith("2017's results unreadable") for g in gaps))
        self.assertTrue(any("5 circonscriptions" in g for g in gaps))              # an Ain-only answer is not France
        self.assertTrue(all(archive is False for _u, archive in client.asked))      # never archived
        self.assertTrue(all(u.startswith(fs.API) for u, _a in client.asked))        # the tabular API only
        n = lambda sql: conn.execute(sql).fetchone()[0]  # noqa: E731
        self.assertEqual(n("SELECT COUNT(*) FROM fr_seat_events WHERE read_at IS NOT NULL"), 2)
        one = n("SELECT COUNT(*) FROM fr_seat_results WHERE year = 2022 AND round = 1")
        self.assertEqual(one, len(fixture("agg-2022-t1-candidates")["data"]))       # the overlapping row once
        self.assertFalse(fs.due(conn, 2024))
        self.assertTrue(fs.due(conn, 2017))
        asked = len(client.asked)
        pr.run(conn, client, STAMP, years=(2024, 2022), log=logs.append)
        self.assertEqual(len(client.asked), asked)                                  # read once
        self.assertEqual(conn.execute("SELECT last_seen FROM fr_seat_events WHERE year = 2024").fetchone()[0], STAMP)


class BoundaryTests(unittest.TestCase):
    def test_circonscriptions_from_the_geojson(self):
        west = [[4.0, 46.0], [5.0, 46.0], [5.0, 47.0], [4.0, 47.0], [4.0, 46.0]]      # anticlockwise, as GeoJSON
        east = [[5.0, 46.0], [6.0, 46.0], [6.0, 47.0], [5.0, 47.0], [5.0, 46.0]]
        geo = {"features": [
            {"properties": {"codeDepartement": "01", "nomDepartement": "Ain", "codeCirconscription": "0101",
                            "nomCirconscription": "1ère circonscription"}, "geometry": {"type": "Polygon", "coordinates": [west]}},
            {"properties": {"codeDepartement": "ZA", "nomDepartement": "Guadeloupe", "codeCirconscription": "ZA02",
                            "nomCirconscription": "2ème circonscription"}, "geometry": {"type": "MultiPolygon", "coordinates": [[east]]}}]}
        feats = fb.fr_features(geo, tol=100.0, min_area=1.0)
        self.assertEqual([f["properties"]["cd"] for f in feats], ["01-01", "971-02"])
        p = feats[0]["properties"]
        self.assertEqual(p["n"], "Ain · 1ère circonscription")
        self.assertAlmostEqual(p["x"], 4.5, places=1)
        self.assertAlmostEqual(p["y"], 46.5, places=1)

    def test_the_file_is_never_fetched_by_a_robot(self):
        self.assertEqual(fb.main_fr(None), 3)


class PageTests(unittest.TestCase):
    FEATS = [{"type": "Feature", "properties": {"cd": "01-01", "n": "Ain · 1ère circonscription", "d": "01", "x": 5.2, "y": 46.3},
              "geometry": {"type": "Polygon", "coordinates": [[[5, 46], [5.5, 46], [5.5, 46.5], [5, 46.5], [5, 46]]]}}]

    def store(self):
        conn = store_conn()
        fs.store(conn, 2024, {1: official(1), 2: official(2)}, STAMP)
        fs.store(conn, 2022, {1: aggregated(1)[0], 2: aggregated(2)[0]}, STAMP)
        conn.execute("INSERT INTO fr_groups (organe_ref, chamber, abbr, label) VALUES ('PO1', 'an', 'DR', 'Droite Républicaine')")
        conn.execute("INSERT INTO fr_members (acteur_ref, chamber, name, group_ref, department, constituency, current) VALUES "
                     "('PA1', 'an', 'Xavier Breton', 'PO1', 'Ain', '1', 1)")
        return conn

    def test_seats_join_the_sitting_deputy_by_department_and_number(self):
        seats = fc.seats_data(self.store(), self.FEATS, links={"PA1": "/fr/members/xavier-breton-pa1.html"})
        s = seats["01-01"]
        self.assertEqual((s["mp"], s["grp"], s["won"], s["wn"]), ("Xavier Breton", "DR", "Xavier Breton", "LR"))
        self.assertTrue(s["same"])
        self.assertEqual(s["prof"], "/fr/members/xavier-breton-pa1.html")
        self.assertEqual(s["rg"], "Auvergne-Rhône-Alpes")
        self.assertEqual([x[0] for x in s["strip"]], ["2022", "2024"])
        self.assertTrue(s["map"])
        self.assertFalse(seats["01-02"]["map"])
        self.assertIsNone(seats["01-02"]["mp"])

    def test_department_names_fold_to_codes(self):
        got = fc.join_members([("PA2", "X", "Réunion", "3", "SOC"), ("PA3", "Y", "Saint-Barthélemy et Saint-Martin", "1", "EPR"),
                               ("PA4", "Z", "Ain", "2", "RN"), ("PA5", "W", "Ain", "2", "RN")],
                              {"la reunion": "974", "ain": "01"})
        self.assertEqual(sorted(got), ["974-03", "ZX-01"])                          # two in the Ain's 2nd: neither joined

    def test_write_builds_the_index_and_a_page_per_seat(self):
        conn = self.store()
        old = fc.features
        try:
            fc.features = lambda: self.FEATS
            with tempfile.TemporaryDirectory() as site:
                self.assertEqual(fc.write(site, "de", conn), [])
                files = fc.write(site, "fr", conn)
                self.assertEqual(len([f for f in files if "/constituencies/" in f]), 5)
                page = open(os.path.join(site, "fr", "constituencies", "01-01.html"), encoding="utf-8").read()
                self.assertIn("Xavier Breton", page)
                self.assertIn("2010 redistricting", page)
                self.assertIn("second round", page)
                self.assertIn("Licence Ouverte", page)
                index = open(os.path.join(site, "fr", "constituencies.html"), encoding="utf-8").read()
                self.assertIn("/geo/fr-circ.geojson", index)
                self.assertIn('"hasMap":true', index)
            fc.features = lambda: []
            with tempfile.TemporaryDirectory() as site:
                fc.write(site, "fr", conn)
                index = open(os.path.join(site, "fr", "constituencies.html"), encoding="utf-8").read()
                self.assertIn('"hasMap":false', index)
                self.assertIn("robots.txt disallows", index)
        finally:
            fc.features = old

    def test_nothing_is_written_before_results_are_pulled(self):
        with tempfile.TemporaryDirectory() as site:
            self.assertEqual(fc.write(site, "fr", store_conn()), [])

    def test_the_seat_chart_is_the_uk_one_by_bloc(self):
        js = fc.seat_js()
        self.assertIn("sp-chart", js)
        self.assertNotIn("westminster", js)
        self.assertIn("fr-circ.geojson", js)
        conn = self.store()
        res, _tot = fc.history(conn)
        chart = fc.story(res["01-01"])
        self.assertEqual(chart["el"], ["2022", "2024"])
        self.assertEqual(chart["win"]["2024"], "Right")

    def test_the_sidebar_links_the_page_where_it_exists(self):
        with tempfile.TemporaryDirectory() as site:
            os.makedirs(os.path.join(site, "fr"))
            old = country_site.SITE_DIR
            country_site.use_site(site)
            try:
                self.assertNotIn("Constituencies", [t[1] for t in country_site.edition("fr")["tools"]])
                open(os.path.join(site, "fr", "constituencies.html"), "w").close()
                ed = country_site.edition("fr")
                self.assertIn("Constituencies", [t[1] for t in ed["tools"]])
                self.assertEqual(country_site.country_active(ed, "constituencies/01-01.html"), "/fr/constituencies.html")
            finally:
                country_site.use_site(old)


if __name__ == "__main__":
    unittest.main()
