"""Diputados roll calls from the Wayback Machine's copies of the Chamber's vote
pages (tools/ar_wayback_votes.py, 6 December 2026). Fixtures fetched from
web.archive.org on the Air (tests/fixtures/ar_wayback/)."""

import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import ar_argdatos as AD  # noqa: E402
import ar_hcdn_actas as A  # noqa: E402
import ar_rollcalls as arr  # noqa: E402
import ar_votaciones_ds as VDS  # noqa: E402
import ar_wayback_votes as W  # noqa: E402
from src import ar_store, db  # noqa: E402
from src.http import FetchError  # noqa: E402

FX = os.path.join(ROOT, "tests", "fixtures", "ar_wayback")


def page(vid):
    with open(os.path.join(FX, "votacion-{0}.html".format(vid)), encoding="utf-8", errors="replace") as f:
        return f.read()


class ParseTests(unittest.TestCase):
    def test_a_vote_page_gives_its_facts_and_every_deputy(self):
        h, rows = W.parse_page(page(3906))
        self.assertEqual((h["date"], h["time"], h["result"], h["meeting"]), ("2019-09-12", "15:07", "AFIRMATIVO", "137/6/1"))
        self.assertEqual(h["counts"], {"ayes": 222, "noes": 0, "abstentions": 1, "absent": 33})
        self.assertTrue(h["title"].startswith("Expediente 4259-D-2019"))
        self.assertEqual(h["record"], "https://votaciones.hcdn.gob.ar/137OE06_01_R06.pdf")
        self.assertEqual(sum(r["tipoVoto"] == "AFIRMATIVO" for r in rows), 222)
        self.assertEqual(rows[0], {"diputado": "POLLEDO, Carmen", "bloque": "PRO", "distrito": "C.A.B.A.",
                                   "tipoVoto": "AFIRMATIVO"})

    def test_empty_seats_are_not_deputies(self):
        h, rows = W.parse_page(page(3957))
        self.assertEqual(h["counts"]["noes"], 93)
        self.assertFalse(any("INCORPORADO" in r["diputado"].upper() for r in rows))
        self.assertEqual(sum(r["tipoVoto"] == "NEGATIVO" for r in rows), 93)

    def test_the_listing_gives_every_capture_of_each_vote_newest_first(self):
        with open(os.path.join(FX, "cdx-votacion.txt")) as f:
            listing = W.parse_cdx(f.read())
        self.assertIn("3906", listing)
        self.assertGreaterEqual(sum(1 for k in listing if 3892 <= int(k) <= 4030), 100)
        caps = listing["3906"]
        self.assertEqual(caps, sorted(caps, reverse=True))

    def test_only_the_archive_is_asked(self):
        self.assertTrue(W.CDX.startswith("https://web.archive.org/"))
        self.assertTrue(W.RAW.startswith("https://web.archive.org/"))


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.conn = ar_store.ensure_schema(db.init_db(db.connect(":memory:")))
        _, rows = W.parse_page(page(3906))
        for i, r in enumerate(rows):
            self.conn.execute("INSERT INTO ar_members (member_key, chamber, name) VALUES (?,?,?)",
                              ("dip/HCDN{0}".format(i), "diputados", r["diputado"].upper()))

    def store(self, held=None):
        return W.store_page(self.conn, "3906", "20191017234402", page(3906), A.roster_index(self.conn),
                            AD.terms_index(self.conn), held or {}, "2026-12-06", arr.load_terms(),
                            arr.empty_watchlist())

    def test_a_vote_is_stored_under_its_votaciones_id(self):
        status, votes, dropped = self.store()
        self.assertEqual(status, "ok")
        self.assertGreaterEqual(votes, 250)
        d = self.conn.execute("SELECT date, time, ayes, noes, abstentions, absent, source_url FROM ar_divisions "
                              "WHERE division_key='dip-vot-3906'").fetchone()
        self.assertEqual(tuple(d), ("2019-09-12", "15:07", 222, 0, 1, 33,
                                    "https://votaciones.hcdn.gob.ar/137OE06_01_R06.pdf"))
        self.assertIn("3906", W.held_ids(self.conn))

    def test_a_vote_another_route_holds_is_not_doubled(self):
        held = {"2019-09-12": [VDS._minutes("2019-09-12", "15:08")]}
        self.assertEqual(self.store(held)[0], "held")
        self.assertIsNone(self.conn.execute("SELECT 1 FROM ar_divisions WHERE division_key='dip-vot-3906'").fetchone())

    def test_a_twin_id_of_a_stored_vote_is_not_doubled(self):
        self.assertEqual(self.store()[0], "ok")
        held = W.held_times(self.conn)
        again = W.store_page(self.conn, "3907", "x", page(3906), A.roster_index(self.conn), {}, held,
                             "2026-12-06", arr.load_terms(), arr.empty_watchlist())
        self.assertEqual(again[0], "held")

    def test_former_deputies_are_added_and_a_lossy_read_is_read_again(self):
        self.conn.execute("DELETE FROM ar_members WHERE name='POLLEDO, CARMEN'")
        self.assertEqual(self.store()[0], "ok")
        W.note(self.conn, "3906", "2026-12-06", {"status": "ok", "votes": 200, "dropped": 56})
        self.assertIn("3906", W.reread_ids(self.conn))
        self.assertNotIn("3906", W.held_ids(self.conn))
        deputies = ",legislador_id,id_hcdn,legislador\n0,1,9001,\"POLLEDO, Carmen\"\n"
        status, votes, _ = W.store_page(self.conn, "3906", "x", page(3906), A.roster_index(self.conn),
                                        AD.terms_index(self.conn), W.held_times(self.conn), "2026-12-06",
                                        arr.load_terms(), arr.empty_watchlist(), deputies, again=True)
        self.assertEqual(status, "ok")
        self.assertEqual(self.conn.execute("SELECT position FROM ar_votes WHERE division_key='dip-vot-3906' "
                                           "AND member_key='dip/VOT9001'").fetchone()[0], "AFIRMATIVO")
        W.note(self.conn, "3906", "2026-12-06", {"status": "ok", "votes": 256, "dropped": 0, "roster": W.ROSTER})
        self.assertIn("3906", W.held_ids(self.conn))

    def test_a_former_deputy_sharing_a_surname_is_added_unless_it_may_be_the_same_person(self):
        self.conn.execute("INSERT INTO ar_members (member_key, chamber, name) VALUES ('dip/X1', 'diputados', 'AYALA, SUSANA')")
        self.conn.execute("INSERT INTO ar_members (member_key, chamber, name) VALUES ('dip/X2', 'diputados', 'AGUIRRE, HILDA')")
        roster = A.roster_index(self.conn)
        text = (",legislador_id,id_hcdn,legislador\n0,1,7001,\"AYALA, Juan Carlos\"\n"
                "1,2,7002,\"AGUIRRE DE SORIA, Hilda Clelia\"\n")
        got = W.add_former_kin(self.conn, text, roster, "2026-12-08",
                               {"AYALA, JUAN CARLOS", "AGUIRRE DE SORIA, HILDA CLELIA"})
        self.assertEqual(got, ["AYALA, Juan Carlos"])
        self.assertEqual(roster["AYALA, JUAN CARLOS"], ["dip/VOT7001"])

    def test_an_older_capture_serves_when_the_newest_is_missing(self):
        class Client:
            asked = []

            def get_text(self, url, feed, slug, archive=True):
                self.asked.append(url)
                if "/2022" in url:
                    raise FetchError(url, feed, slug, 3, "HTTP 404")
                return page(3906)

        caps = [("20220101000000", "https://votaciones.hcdn.gob.ar/votacion/3906"),
                ("20191017234402", "https://votaciones.hcdn.gob.ar/votacion/3906")]
        ts, _ = W.fetch(Client(), "3906", caps)
        self.assertEqual(ts, "20191017234402")
        self.assertTrue(all(re.match(r"^https://web\.archive\.org/", u) for u in Client.asked))


class ChamberListTests(unittest.TestCase):
    """15 Dec 2026: ids the Chamber's own 2020 list skips are not gaps."""

    def test_the_2020_list_is_read_from_received_txt(self):
        listed = W.chamber_list()
        self.assertIn("3996", listed)
        self.assertIn("4083", listed)
        self.assertNotIn("4042", listed)

    def test_a_skipped_id_inside_the_list_is_not_a_gap(self):
        listed = {"4041", "4043", "4070", "4077"}
        self.assertTrue(W.not_in_chamber_list("4042", listed))
        self.assertTrue(W.not_in_chamber_list("4071", listed))
        self.assertFalse(W.not_in_chamber_list("4043", listed))
        self.assertFalse(W.not_in_chamber_list("3221", listed))
        self.assertFalse(W.not_in_chamber_list("4090", listed))
        self.assertFalse(W.not_in_chamber_list("4042", set()))


if __name__ == "__main__":
    unittest.main()


class LiveTests(unittest.TestCase):
    """--live (18 December 2026): the Chamber's own site, on the Mini."""

    def setUp(self):
        self.conn = ar_store.ensure_schema(db.init_db(db.connect(":memory:")))
        _, rows = W.parse_page(page(3906))
        for i, r in enumerate(rows):
            self.conn.execute("INSERT INTO ar_members (member_key, chamber, name) VALUES (?,?,?)",
                              ("dip/HCDN{0}".format(i), "diputados", r["diputado"].upper()))
        self.conn.execute("INSERT INTO ar_divisions (division_key, chamber, date, title) VALUES "
                          "('dip-vot-3900', 'diputados', '2019-06-01', 'x')")

    def client(self, pages, refuse=None):
        asked = []

        class Gone:
            code = 404

        class Refused:
            code = 403

        class Client:
            def get_text(self, url, feed, slug, *a, **k):
                asked.append(url)
                if url == VDS.LEGISLADORES:
                    return ""
                vid = url.rsplit("/", 1)[-1]
                if refuse and vid == refuse:
                    raise FetchError(url, feed, slug, 1, Refused())
                if vid in pages:
                    return pages[vid]
                raise FetchError(url, feed, slug, 1, Gone())
        return Client(), asked

    def run_live(self, client, hold=False):
        class Budget:
            def exhausted(self):
                return False
        return W.run_live(self.conn, client, "2026-12-18", Budget(), 1000, log=lambda *_: None, hold=hold)

    def test_ahead_until_misses_then_the_unheld_ids_behind(self):
        client, asked = self.client({"3901": page(3906), "3895": "<html>sin tabla</html>"})
        stats = self.run_live(client)
        self.assertEqual(stats["stored"], 1)
        self.assertEqual(stats["ahead"], 1)
        live = [u for u in asked if u.startswith("https://votaciones.hcdn.gob.ar/votacion/")]
        self.assertEqual(live[0], "https://votaciones.hcdn.gob.ar/votacion/3901")
        self.assertEqual(len(live), 1 + W.LIVE_MISSES + 8)          # 3892-3899 behind
        self.assertEqual(stats["gaps"], 0)
        self.assertIsNotNone(self.conn.execute("SELECT 1 FROM ar_divisions WHERE division_key='dip-vot-3901'").fetchone())
        kinds = dict(self.conn.execute("SELECT read_key, payload FROM ar_reads").fetchall())
        self.assertIn('"no-table"', kinds["wayback-votacion/3895"])
        # a second run asks only what is new
        client2, asked2 = self.client({})
        self.run_live(client2)
        self.assertEqual(asked2[1], "https://votaciones.hcdn.gob.ar/votacion/3902")
        self.assertNotIn("https://votaciones.hcdn.gob.ar/votacion/3895", asked2)

    def test_a_refusal_stops_the_run_as_one_gap(self):
        client, asked = self.client({}, refuse="3901")
        stats = self.run_live(client)
        self.assertEqual(stats["gaps"], 1)
        self.assertEqual(len([u for u in asked if "votacion/" in u]), 1)

    def test_the_hold_asks_nothing(self):
        client, asked = self.client({})
        self.run_live(client, hold=True)
        self.assertEqual(asked, [])


LIVE_FX = os.path.join(ROOT, "tests", "fixtures", "ar_votaciones_live")


def live_page(vid):
    with open(os.path.join(LIVE_FX, "votacion-{0}.html".format(vid)), encoding="utf-8") as f:
        return f.read()


class LivePageTests(unittest.TestCase):
    """The live site's layout (18 December 2026): table id="tabla-votos",
    the name in <th scope="row">, the acta at /pdf/acta/<id>."""

    def test_live_page_parses(self):
        h, rows = W.parse_page(live_page(5854))
        self.assertEqual((h["id"], h["date"], h["time"], h["result"], h["meeting"]),
                         ("5853", "2026-02-20", "00:29", "AFIRMATIVO", "143/22/2"))
        self.assertEqual(h["counts"], {"ayes": 135, "noes": 115, "abstentions": 0, "absent": 6})
        self.assertEqual(h["record"], "https://votaciones.hcdn.gob.ar/pdf/acta/5853")
        self.assertTrue(h["title"].startswith("O.D. 6 - LEY DE MODERNIZACIÓN LABORAL"))
        self.assertEqual(sum(r["tipoVoto"] == "AFIRMATIVO" for r in rows), 135)
        self.assertEqual(rows[0]["diputado"], "AGUERO, GUILLERMO CESAR")

    def test_an_id_serving_another_vote_is_an_alias(self):
        conn = ar_store.ensure_schema(db.init_db(db.connect(":memory:")))
        conn.execute("INSERT INTO ar_divisions (division_key, chamber, date, title) VALUES "
                     "('dip-acta-5855', 'diputados', '2026-02-20', 'x')")

        class Client:
            def get_text(self, url, feed, slug, *a, **k):
                if url.endswith("/5854"):
                    return live_page(5854)
                if url == VDS.LEGISLADORES:
                    return ""
                raise FetchError(url, feed, slug, 1, type("G", (), {"code": 404})())

        class Budget:
            def exhausted(self):
                return False
        old = W.LIVE_FROM
        W.LIVE_FROM = 5853
        try:
            stats = W.run_live(conn, Client(), "2026-12-18", Budget(), 100, log=lambda *_: None, hold=False)
        finally:
            W.LIVE_FROM = old
        self.assertEqual(stats["stored"], 0)
        payload = conn.execute("SELECT payload FROM ar_reads WHERE read_key='wayback-votacion/5854'").fetchone()[0]
        self.assertIn('"alias"', payload)
        self.assertIsNone(conn.execute("SELECT 1 FROM ar_divisions WHERE division_key='dip-vot-5854'").fetchone())
