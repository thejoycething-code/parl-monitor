"""Italy's Constituencies page (29 October 2026): the collegi boundaries
(tools/fetch_boundaries.py --it), the results puller (tools/
pull_it_seat_results.py, src/it_seat_results.py) and the pages
(src/it_constituencies.py). Fixtures: tests/fixtures/it_seat_results/, small
extracts of the Ministero dell'Interno's 2022 zips (the Camera's Piemonte 1 -
U03, Molise and Valle d'Aosta collegi; the Senato's Molise and Bolzano
collegi; the birth date, birthplace and sex columns blanked). No live calls."""

import datetime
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
import pull_it_seat_results as pr  # noqa: E402
from src import db, it_constituencies as ic, it_parties, it_seat_results as isr, it_store  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "it_seat_results")


def fixture(chamber):
    with open(os.path.join(FIX, "{0}-20220925.zip".format(chamber)), "rb") as handle:
        return handle.read()


def read(chamber):
    return isr.results(2022, chamber, isr.aggregate(fixture(chamber), chamber), "2026-10-29T12:00:00+00:00")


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


class FakeClient:
    """Serves the Camera's fixture; the Senato's zip is refused."""

    def __init__(self):
        self.asked = []

    def get_bytes(self, url, feed, slug, timeout=None, archive=True):
        self.asked.append((url, archive))
        if url == isr.URLS[("camera", 2022)]:
            return fixture("camera")
        from src.http import FetchError
        raise FetchError(url, feed, slug, 403, "refused in the test")


def store_conn():
    return it_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))


class AggregateTests(unittest.TestCase):
    def test_a_collegio_sums_its_comuni_and_the_most_voted_is_elected(self):
        res, _lists = read("camera")
        col = sorted((r for r in res if r["collegio"] == "piemonte-1-u03"), key=lambda r: r["position"])
        self.assertEqual(len(col), 8)
        self.assertEqual((col[0]["candidate"], col[0]["votes"], col[0]["elected"]), ("ELENA MACCANTI", 77315, 1))
        self.assertEqual(col[0]["coalition"], it_parties.CDX)
        self.assertEqual(len(isr.json.loads(col[0]["lists"])), 4)          # FdI, Lega, FI, Noi Moderati
        self.assertEqual([r["elected"] for r in col[1:]], [0] * 7)
        self.assertEqual((col[0]["electors"], col[0]["voters"]), (298759, 202096))
        self.assertAlmostEqual(sum(r["share"] for r in col), 100.0, delta=0.1)

    def test_valle_d_aosta_and_bolzano_are_read_from_their_own_files(self):
        res, _l = read("camera")
        vda = next(r for r in res if r["collegio"] == "valle-d-aosta-u01" and r["elected"])
        self.assertEqual((vda["candidate"], vda["coalition"]), ("FRANCO MANES", "Valdostan autonomists"))
        self.assertEqual(vda["electors"], 98187)                                 # the Scrutini file
        sres, _l = read("senato")
        bz = next(r for r in sres if r["collegio"] == "trentino-alto-adige-u04" and r["elected"])
        self.assertEqual((bz["candidate"], bz["coalition"], bz["pluri"]), ("LUIGI SPAGNOLLI", it_parties.CSX, None))

    def test_list_seats_come_from_the_elected_list_candidates(self):
        _res, lists = read("camera")
        p01 = {r["list"]: r["seats"] for r in lists if r["level"] == "P" and r["area"] == "piemonte-1-p01" and r["seats"]}
        self.assertEqual(sum(p01.values()), 6)
        self.assertEqual(p01["PARTITO DEMOCRATICO - ITALIA DEMOCRATICA E PROGRESSISTA"], 2)

    def test_a_long_name_cut_in_the_file_is_still_read(self):
        self.assertEqual(isr.collegio("PIEMONTE 1 - U02 (TORINO: CIRCOSCRIZIONE 3 - SAN PAOLO - BORGATA"),
                         ("PIEMONTE 1", 2, "TORINO: CIRCOSCRIZIONE 3 - SAN PAOLO - BORGATA"))
        self.assertEqual(isr.key("camera", "TRENTINO-ALTO ADIGE/SUDTIROL", 1), "trentino-alto-adige-u01")
        self.assertEqual(isr.key("", "Valle d'aosta/Vallée d'Aoste", 1), isr.key("", "VALLE D'AOSTA", 1))

    def test_no_personal_data_is_kept(self):
        res, _l = read("senato")
        for col in ("DATANASCITA", "LUOGONASCITA", "SESSO", "birth"):
            self.assertNotIn(col, res[0])


class StoreTests(unittest.TestCase):
    def test_a_run_reads_once_and_a_refusal_is_a_gap(self):
        conn, client, logs = store_conn(), FakeClient(), []
        gaps = pr.run(conn, client, "2026-10-29T12:00:00+00:00", log=logs.append)
        self.assertTrue(any(g.startswith("senato 2022's results unreadable") for g in gaps))
        self.assertTrue(any("3 collegi uninominali in the files (147 expected)" in g for g in gaps))
        self.assertTrue(all(archive is False for _u, archive in client.asked))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM it_seat_results WHERE elected = 1").fetchone()[0], 3)
        self.assertFalse(isr.due(conn, 2022, "camera"))                         # read once
        self.assertTrue(isr.due(conn, 2022, "senato"))                          # asked again next run
        asked = len(client.asked)
        pr.run(conn, client, "2026-11-05T12:00:00+00:00", chambers=("camera",), log=logs.append)
        self.assertEqual(len(client.asked), asked)                              # nothing fetched again
        self.assertEqual(conn.execute("SELECT last_seen FROM it_seat_events WHERE chamber = 'camera'").fetchone()[0],
                         "2026-11-05T12:00:00+00:00")                            # but re-stamped for Data health


class BoundaryTests(unittest.TestCase):
    def test_utm_32n_goes_back_to_degrees(self):
        lon, lat = fb.utm_inverse(500000.0, 4649776.0)
        self.assertAlmostEqual(lon, 9.0, places=6)
        self.assertAlmostEqual(lat, 42.0, places=4)

    def test_istat_layer_becomes_keyed_features(self):
        sq = [(390000, 5000000), (390000, 5010000), (400000, 5010000), (400000, 5000000), (390000, 5000000)]
        shp = shapefile([[sq]])
        table = dbf([["Piemonte 1 - U03"]], [("CU20_DEN", 40)])
        feats = fb.it_features(table, shp, "CU20_DEN")
        self.assertEqual(feats[0]["properties"]["cd"], "piemonte-1-u03")
        self.assertTrue(7.5 < feats[0]["properties"]["x"] < 7.8)


class PageTests(unittest.TestCase):
    def test_pages_are_written_for_italy_only(self):
        conn = store_conn()
        for ch in ("camera", "senato"):
            res, lists = read(ch)
            isr.store(conn, 2022, ch, res, lists, "2026-10-29T12:00:00+00:00")
        with tempfile.TemporaryDirectory() as site:
            self.assertEqual(ic.write(site, "de", conn), [])
            out = ic.write(site, "it", conn, datetime.date(2026, 10, 29))
            pages = [p for p in out if p.endswith(".html")]
            self.assertEqual(len(pages), 1 + 5)                                  # the index and five collegi
            with open(os.path.join(site, "it", "constituencies.html"), encoding="utf-8") as handle:
                index = handle.read()
            self.assertIn("Rosatellum", index)
            self.assertIn("the only election held on them", index)
            with open(os.path.join(site, "it", "constituencies", "camera-piemonte-1-u03.html"), encoding="utf-8") as handle:
                page = handle.read()
            self.assertIn("Elena Maccanti", page)
            self.assertIn("Its collegio plurinominale, by list", page)
            self.assertIn("ISTAT", page)

    def test_title_case_and_regions(self):
        self.assertEqual(ic.title_case("BOLZANO/BOZEN"), "Bolzano/Bozen")
        self.assertEqual(ic.title_case("GIANLUCA D'ALESSANDRO"), "Gianluca D'Alessandro")
        self.assertEqual(ic.region("LOMBARDIA 1"), "Lombardia")
        self.assertEqual(ic.region("TRENTINO-ALTO ADIGE/SUDTIROL"), "Trentino-Alto Adige")
        self.assertEqual(ic.REGION_AREA[ic.region("SICILIA 2")], "Isole")


if __name__ == "__main__":
    unittest.main()
