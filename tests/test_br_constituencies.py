"""Brazil's Constituencies page (29 October 2026): the state boundaries
(tools/fetch_boundaries.py --br), the results puller (tools/
pull_br_seat_results.py, src/br_seat_results.py) and the pages
(src/br_constituencies.py). Fixtures: tests/fixtures/br_seat_results/, small
extracts of the TSE's 2026 zips (Acre and the presidential candidacies,
four municipalities' votes; the CPF, title, birth date, e-mail and the other
personal columns blanked). No live calls."""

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
import pull_br_seat_results as pr  # noqa: E402
from src import br_constituencies as bc, br_seat_results as bs, br_store, br_tse, country_site, db  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "br_seat_results")


def fixture(kind):
    with open(os.path.join(FIX, "{0}_2026.zip".format(kind)), "rb") as handle:
        return handle.read()


def read_2026():
    outcome = bs.outcomes(br_tse.rows(fixture("consulta_cand"), "consulta_cand", 2026))
    votes = bs.candidate_votes(br_tse.rows(fixture("votacao_candidato_munzona"), "votacao_candidato_munzona", 2026))
    pvotes = bs.party_votes(br_tse.rows(fixture("votacao_partido_munzona"), "votacao_partido_munzona", 2026))
    res = bs.results(2026, outcome, votes)
    return res, bs.parties(2026, pvotes, res)


def shapefile(shapes):
    """A polygon .shp from [[ring, ...], ...] (rings of (x, y)), as tests/test_ca_constituencies.py."""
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


class FakeClient:
    """Serves the fixtures for 2026 by URL; any other year is refused."""

    def __init__(self):
        self.asked = []

    def get_bytes(self, url, feed, slug, timeout=None, archive=True):
        self.asked.append((url, archive))
        for kind in br_tse.KINDS:
            if url == br_tse.url(kind, 2026):
                return fixture(kind)
        from src.http import FetchError
        raise FetchError(url, feed, slug, 1, "refused in the test")


def store_conn():
    conn = sqlite3.connect(":memory:")
    br_store.ensure_schema(conn)
    return conn


class AggregateTests(unittest.TestCase):
    def test_acre_elects_eight_deputies_with_their_votes_summed(self):
        res, par = read_2026()
        deps = [r for r in res if r["office"] == "federal_deputy"]
        self.assertEqual(len(deps), 8)                       # Acre: 8 seats
        self.assertTrue(all(r["elected"] == 1 for r in deps))
        top = max(deps, key=lambda r: r["votes"])
        self.assertEqual((top["name"], top["party"]), ("SOCORRO NERI", "PP"))
        self.assertEqual(top["votes"], 21312)                # four municipalities' zones summed
        self.assertEqual(sum(p["seats"] for p in par), 8)
        self.assertEqual({p["party"]: p["seats"] for p in par if p["seats"]},
                         {"MDB": 1, "PCDOB": 1, "PL": 1, "PP": 2, "REPUBLICANOS": 1, "UNIÃO": 2})

    def test_party_votes_are_nominal_plus_list_and_shares_add_up(self):
        _res, par = read_2026()
        mdb = next(p for p in par if p["party"] == "MDB")
        self.assertEqual(mdb["votes"], mdb["nominal"] + mdb["list_votes"])
        self.assertAlmostEqual(sum(p["share"] for p in par if p["share"]), 100.0, delta=0.1)

    def test_majority_races_keep_every_candidate_and_both_rounds(self):
        res, _par = read_2026()
        gov1 = sorted((r for r in res if r["office"] == "governor" and r["round"] == 1), key=lambda r: r["position"])
        self.assertEqual([r["elected"] for r in gov1[:3]], [2, 2, 0])     # into the second round
        pres = {r["round"] for r in res if r["office"] == "president" and r["uf"] == "AC"}
        self.assertEqual(pres, {1, 2})
        self.assertFalse([r for r in res if r["uf"] == "BR"])           # no national row: the state's count only

    def test_no_personal_data_is_kept(self):
        outcome = bs.outcomes(br_tse.rows(fixture("consulta_cand"), "consulta_cand", 2026))
        some = next(iter(outcome.values()))
        for key in ("cpf", "NR_CPF_CANDIDATO", "DS_EMAIL", "DT_NASCIMENTO", "NR_TITULO_ELEITORAL_CANDIDATO", "DS_GENERO"):
            self.assertNotIn(key, some)

    def test_the_2018_vote_column_is_read(self):
        self.assertEqual(br_tse.votes({"QT_VOTOS_NOMINAIS": "12"}), 12)
        self.assertEqual(br_tse.votes({"QT_VOTOS_NOMINAIS": "12", "QT_VOTOS_NOMINAIS_VALIDOS": "10"}), 10)


class StoreTests(unittest.TestCase):
    def test_store_replaces_the_year_and_due_follows_settle(self):
        conn = store_conn()
        res, par = read_2026()
        bs.store(conn, 2026, res, par, "2026-10-29", "2026-10-29T12:00:00+00:00")
        bs.store(conn, 2026, res, par, "2026-10-29", "2026-11-05T12:00:00+00:00")
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM br_seat_results WHERE office = 'federal_deputy'").fetchone()[0], 8)
        self.assertEqual(conn.execute("SELECT deputies FROM br_seat_events WHERE year = 2026").fetchone()[0], 8)
        self.assertTrue(bs.due(conn, 2026, "2026-11-05"))              # not settled yet: read again
        self.assertFalse(bs.due(conn, 2026, "2027-01-05"))             # settled: read once
        self.assertTrue(bs.due(conn, 2022, "2026-11-05"))              # never read
        bs.store(conn, 2022, [], [], "", "2026-11-05T12:00:00+00:00")
        self.assertFalse(bs.due(conn, 2022, "2026-11-12"))             # a past year is read once

    def test_a_run_reads_what_is_due_and_a_refusal_is_a_gap(self):
        conn = br_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))
        client, logs = FakeClient(), []
        gaps = pr.run(conn, client, "2026-10-29T12:00:00+00:00", years=(2026, 2022), log=logs.append)
        self.assertTrue(any(g.startswith("2022's results unreadable") for g in gaps))
        self.assertTrue(any("only 8 federal deputies" in g for g in gaps))   # an Acre-only file is not all of Brazil
        self.assertTrue(all(archive is False for _u, archive in client.asked))   # never archived
        self.assertTrue(any(line.startswith("br-seat-results: 2026") for line in logs))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM br_seat_parties WHERE seats > 0").fetchone()[0], 6)
        self.assertIsNone(conn.execute("SELECT read_at FROM br_seat_events WHERE year = 2022").fetchone())


class BoundaryTests(unittest.TestCase):
    def test_states_from_a_shapefile_in_degrees(self):
        west = [(-50.0, -10.0), (-50.0, -9.0), (-49.0, -9.0), (-49.0, -10.0), (-50.0, -10.0)]
        east = [(-49.0, -10.0), (-49.0, -9.0), (-48.0, -9.0), (-48.0, -10.0), (-49.0, -10.0)]
        feats = fb.br_features(dbf([("17", "Tocantins", "TO"), ("29", "Bahia", "BA")],
                                   (("CD_UF", 2), ("NM_UF", 30), ("SIGLA_UF", 2))),
                               shapefile([[west], [east]]), tol=100.0, min_area=1.0)
        self.assertEqual([f["properties"]["cd"] for f in feats], ["BA", "TO"])
        to = next(f for f in feats if f["properties"]["cd"] == "TO")["properties"]
        self.assertEqual(to["n"], "Tocantins")
        self.assertAlmostEqual(to["x"], -49.5, places=1)
        self.assertAlmostEqual(to["y"], -9.5, places=1)

    def test_the_committed_file_has_the_27_states(self):
        feats = bc.features()
        self.assertEqual(len(feats), 27)
        self.assertEqual({f["properties"]["cd"] for f in feats}, set(br_tse.UF_NAMES))


class PageTests(unittest.TestCase):
    FEATS = [{"type": "Feature", "properties": {"cd": "AC", "n": "Acre", "x": -70.5, "y": -9.2},
              "geometry": {"type": "Polygon", "coordinates": [[[-73, -11], [-73, -7], [-66, -7], [-66, -11], [-73, -11]]]}}]

    def store(self):
        conn = store_conn()
        res, par = read_2026()
        bs.store(conn, 2026, res, par, "2026-10-29", "2026-10-29T12:00:00+00:00")
        conn.execute("INSERT INTO br_members (member_key, chamber, source_id, name, party, uf, in_office) VALUES "
                     "('camara-1', 'camara', '1', 'Socorro Neri', 'PP', 'AC', 1)")
        return conn

    def test_state_data_counts_seats_and_names_the_winners(self):
        s = bc.state_data(self.store(), self.FEATS)["AC"]
        self.assertEqual(s["seats"], 8)
        self.assertEqual(s["rg"], "Norte")
        self.assertIn(s["pt"], ("PP", "UNIÃO"))
        self.assertTrue(s["tie"])                                  # PP and União, two each
        self.assertEqual(s["top"][0][0], "Socorro Neri")
        self.assertIsNotNone(s["gov"])                             # the second round's winner
        self.assertEqual(s["pres_round"], 2)

    def test_a_deputy_links_to_the_profile_only_on_a_unique_name_and_state(self):
        conn = self.store()
        with tempfile.TemporaryDirectory() as prof:
            os.makedirs(os.path.join(prof, "br"))
            open(os.path.join(prof, "br", "socorro-neri-camara-1.md"), "w").close()
            from src import country_pages
            old = country_pages.profiles_on
            country_pages.profiles_on = lambda cc: True
            try:
                links = bc.profile_links(conn, prof)
                self.assertEqual(links[("socorro neri", "AC")], "/br/members/socorro-neri-camara-1.html")
                conn.execute("INSERT INTO br_members (member_key, chamber, source_id, name, uf, in_office) VALUES "
                             "('camara-2', 'camara', '2', 'Socorro Néri', 'AC', 1)")
                self.assertNotIn(("socorro neri", "AC"), bc.profile_links(conn, prof))   # two share it: not linked
            finally:
                country_pages.profiles_on = old

    def test_write_builds_the_index_and_a_page_per_state(self):
        conn = self.store()
        old = bc.features
        bc.features = lambda: self.FEATS
        try:
            with tempfile.TemporaryDirectory() as site:
                self.assertEqual(bc.write(site, "ca", conn), [])
                files = bc.write(site, "br", conn)
                self.assertIn(os.path.join(site, "br", "constituencies.html"), files)
                page = open(os.path.join(site, "br", "constituencies", "ac.html"), encoding="utf-8").read()
                self.assertIn("open-list proportional representation", page)
                self.assertIn("Socorro Neri", page)
                self.assertIn("Tribunal Superior Eleitoral", page)
                self.assertIn("/geo/br-uf.geojson", page)
                index = open(os.path.join(site, "br", "constituencies.html"), encoding="utf-8").read()
                self.assertIn("the whole state is one constituency", index)
                self.assertIn("IBGE", index)
        finally:
            bc.features = old

    def test_nothing_is_written_before_results_are_pulled(self):
        with tempfile.TemporaryDirectory() as site:
            self.assertEqual(bc.write(site, "br", store_conn()), [])

    def test_the_seat_chart_is_the_uk_one(self):
        js = bc.seat_js()
        self.assertIn("sp-chart", js)
        self.assertNotIn("westminster", js)
        self.assertIn("br-uf.geojson", js)

    def test_the_sidebar_links_the_page_where_it_exists(self):
        with tempfile.TemporaryDirectory() as site:
            os.makedirs(os.path.join(site, "br"))
            old = country_site.SITE_DIR
            country_site.use_site(site)
            try:
                self.assertNotIn("Constituencies", [t[1] for t in country_site.edition("br")["tools"]])
                open(os.path.join(site, "br", "constituencies.html"), "w").close()
                ed = country_site.edition("br")
                self.assertIn("Constituencies", [t[1] for t in ed["tools"]])
                self.assertEqual(country_site.country_active(ed, "constituencies/sp.html"), "/br/constituencies.html")
            finally:
                country_site.use_site(old)


if __name__ == "__main__":
    unittest.main()
