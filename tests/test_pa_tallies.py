"""Panama's plenary tallies from Legispan's actas (tools/pa_tallies.py,
20 October 2026). Fixture: one record of Legispan's plenary search as
answered live, the acta of 19 August 2026 with its transcript cut to three
tallies (tests/fixtures/pa_tallies/plenary-p1.json); and one committee acta
(13 November 2026), the Education committee's of 21 October 2026, rebuilt
from the passages a GitHub-runner probe printed of the live record: the
count lines, questions and titles are the acta's own words, the rest cut
(tests/fixtures/pa_tallies/commission-p1.json). No network."""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, latam, pa_store  # noqa: E402
import pa_tallies as pt  # noqa: E402

with open(os.path.join(ROOT, "tests", "fixtures", "pa_tallies", "plenary-p1.json"), encoding="utf-8") as fh:
    PAGE = json.load(fh)
with open(os.path.join(ROOT, "tests", "fixtures", "pa_tallies", "commission-p1.json"), encoding="utf-8") as fh:
    COMMITTEE = json.load(fh)


class Client:
    def __init__(self):
        self.asked = []

    def get_json(self, url, feed, slug, **kw):
        self.asked.append(url)
        if "page=1&" not in url:
            return {"data": []}
        return COMMITTEE if "type=COMMISSION" in url else PAGE


class ParseTests(unittest.TestCase):
    def test_tallies(self):
        got = pt.tallies(PAGE["data"][0]["original"]["content"])
        self.assertEqual([(t["favor"], t["contra"], t["proyecto"], t["stage"]) for t in got],
                         [(37, 0, 553, "tercer"), (40, 0, 561, "tercer"), (41, 0, 373, "tercer")])

    def test_records(self):
        (rid, title, date, pdf, content, body), = pt.records(PAGE)
        self.assertIsNone(body)
        self.assertEqual((title, date), ("2026_8_19_A_PLENO", "2026-08-19"))
        self.assertTrue(pdf.endswith("2026_8_19_A_PLENO.pdf"))


class PullTests(unittest.TestCase):
    def test_pull_store_and_edition(self):
        conn = db.init_db(db.connect(":memory:"))
        pa_store.ensure_schema(conn)
        conn.execute("INSERT INTO pa_bills (ficha, term, proyecto, title, areas, tier) VALUES "
                     "(9001, '2024-2029', 553, 'Que protege a la familia', '[7]', 1)")
        conn.commit()
        read, stored, gaps = pt.pull(conn, Client(), "2026-10-20", log=lambda *a: None)
        self.assertEqual((read, stored, gaps), (2, 6, 0))
        row = conn.execute("SELECT favor, contra, proyecto, ficha FROM pa_tallies WHERE seq=1 "
                           "AND body IS NULL").fetchone()
        self.assertEqual(tuple(row), (37, 0, 553, 9001))
        items = [i for i in latam.items_pa_tallies(conn, "2026-08-01", "2026-08-31", set())]
        self.assertEqual(len(items), 1)
        self.assertTrue(items[0]["title"].startswith("Proyecto de Ley 553 (tercer debate)"))
        # A second run re-reads the month under the newest acta, idempotently.
        pt.pull(conn, Client(), "2026-10-27", log=lambda *a: None)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM pa_tallies").fetchone()[0], 6)


class CommitteeTests(unittest.TestCase):
    def content(self):
        return COMMITTEE["data"][0]["original"]["content"]

    def test_committee_tallies_keep_bill_level_motions_only(self):
        got = pt.committee_tallies(self.content())
        self.assertEqual([(t["motion"], t["anteproyecto"], t["proyecto"], t["favor"], t["contra"],
                           t["abstencion"]) for t in got],
                         [("prohijamiento", 189, None, 7, 0, 0),
                          ("prohijamiento", 202, None, 7, 0, 0),
                          ("primer debate", None, 704, 7, 0, 0)])
        self.assertTrue(got[0]["bill_title"].startswith("Que reconoce el Festival Internacional"))
        self.assertTrue(got[2]["bill_title"].startswith("Que modifica y adiciona"))
        self.assertEqual(got[2]["stage"], "primer")

    def test_article_and_procedural_votes_are_left_out(self):
        self.assertIsNone(pt.motion_of("Artículo 1 modificado"))
        self.assertIsNone(pt.motion_of("Aprueban los diputados comisionados la asignación de la "
                                       "Subcomisión, para que se analice el Proyecto de Ley 726"))
        self.assertEqual(pt.motion_of("Quieren los señores comisionados que este Proyecto de Ley "
                                      "tenga segundo debate"), "segundo debate")

    def test_ocr_letter_o_reads_as_zero(self):
        got = pt.committee_tallies("¿Quieren los comisionados que el Anteproyecto de Ley 5 sea prohijado? "
                                   "—SECRETARIA Con 6 votos a favor, O en contra y 1 abstención.")
        self.assertEqual((got[0]["contra"], got[0]["abstencion"]), (0, 1))

    def test_the_other_ways_a_count_is_read_aloud(self):
        ask = "¿Quieren los comisionados que el Anteproyecto de Ley 5 sea prohijado? —SECRETARIO "
        for said, want in (("Tenemos 12 votos a favor, cero en contra, cero abstenciones.", (12, 0, 0)),
                           ("Cinco votos a favor, uno en contra.", (5, 1, None)),
                           ("8 votos a favor, señor Presidente.", (8, None, None))):
            got, = pt.committee_tallies(ask + said)
            self.assertEqual((got["favor"], got["contra"], got["abstencion"]), want)
        # a second count after the same question answers something else
        self.assertEqual(len(pt.committee_tallies(
            ask + "Cinco votos a favor. Pasamos al receso. Siete votos a favor.")), 1)
        self.assertEqual(pt.committee_tallies(ask + "Le doy el voto a favor."), [])

    def test_a_restart_reads_the_committees_from_the_first_page(self):
        conn = db.init_db(db.connect(":memory:"))
        pa_store.ensure_schema(conn)
        pt.mark_read(conn, "COMMISSION", 174, None, "2026-12-14", ended=True)
        pt.mark_read(conn, "COMMISSION", 1, None, "2026-12-14")
        self.assertEqual(pt.history_start(conn, "COMMISSION"), 1)

    def test_records_name_the_committee(self):
        (rid, title, date, pdf, content, body), = pt.records(COMMITTEE, "COMMISSION")
        self.assertEqual((date, body), ("2026-10-21", "EDUCACION, CULTURA Y DEPORTES"))
        self.assertEqual(pt.records(COMMITTEE, "PLENARY"), [])

    def test_store_joins_anteproyecto_to_its_ficha(self):
        conn = db.init_db(db.connect(":memory:"))
        pa_store.ensure_schema(conn)
        conn.execute("INSERT INTO pa_bills (ficha, term, proyecto, anteproyecto, title) VALUES "
                     "(8700, '2024-2029', NULL, 189, 'FESTIVAL')")
        pt.store(conn, pt.records(COMMITTEE, "COMMISSION")[0], "2026-11-13")
        row = conn.execute("SELECT body, motion, anteproyecto, ficha FROM pa_tallies WHERE seq=1").fetchone()
        self.assertEqual(tuple(row), ("EDUCACION, CULTURA Y DEPORTES", "prohijamiento", 189, 8700))

    def test_committee_item_in_the_edition(self):
        conn = db.init_db(db.connect(":memory:"))
        pa_store.ensure_schema(conn)
        conn.execute("INSERT INTO pa_bills (ficha, term, proyecto, title, areas, tier) VALUES "
                     "(8650, '2024-2029', 704, 'COMEDORES ESCOLARES', '[5]', 2)")
        pt.store(conn, pt.records(COMMITTEE, "COMMISSION")[0], "2026-11-13")
        items = latam.items_pa_tallies(conn, "2026-10-01", "2026-10-31", set())
        self.assertEqual(len(items), 1)
        self.assertTrue(items[0]["title"].startswith(
            "Proyecto de Ley 704 (primer debate, committee Educacion, Cultura Y Deportes)"))

    def test_old_store_gains_the_new_columns(self):
        import sqlite3
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE pa_tallies (acta_id TEXT NOT NULL, seq INTEGER NOT NULL, acta TEXT, "
                     "date TEXT, favor INTEGER, contra INTEGER, abstencion INTEGER, proyecto INTEGER, "
                     "stage TEXT, ficha INTEGER, snippet TEXT, url TEXT, first_seen TEXT, last_seen TEXT, "
                     "PRIMARY KEY (acta_id, seq))")
        pa_store.ensure_schema(conn)
        cols = {r[1] for r in conn.execute("PRAGMA table_info(pa_tallies)")}
        self.assertTrue({"body", "anteproyecto", "motion", "bill_title"} <= cols)


class HistoryTests(unittest.TestCase):
    def test_term_of(self):
        self.assertEqual(pt.term_of("2026-08-19"), "2024-2029")
        self.assertEqual(pt.term_of("2024-06-30"), "2019-2024")
        self.assertEqual(pt.term_of("2024-07-01"), "2024-2029")
        self.assertEqual(pt.term_of("2012-03-01"), "2009-2014")

    def test_older_term_never_joins_a_current_bill(self):
        conn = db.init_db(db.connect(":memory:"))
        pa_store.ensure_schema(conn)
        conn.execute("INSERT INTO pa_bills (ficha, term, proyecto, title, areas, tier) VALUES "
                     "(9001, '2024-2029', 553, 'Que protege a la familia', '[7]', 1)")
        rec = list(pt.records(PAGE)[0])
        rec[0], rec[2] = "old-acta", "2018-08-19"
        pt.store(conn, tuple(rec), "2026-12-11")
        row = conn.execute("SELECT proyecto, ficha FROM pa_tallies WHERE acta_id='old-acta' AND seq=1").fetchone()
        self.assertEqual(tuple(row), (553, None))

    def test_history_resumes_under_stored_actas_and_reads_to_back_to(self):
        conn = db.init_db(db.connect(":memory:"))
        pa_store.ensure_schema(conn)
        for i in range(45):
            conn.execute("INSERT INTO pa_tallies (acta_id, seq, date, favor) VALUES (?, 1, '2026-01-01', 1)",
                         ("a{0}".format(i),))
        self.assertEqual(pt.history_start(conn, "PLENARY"), 2)
        self.assertEqual(pt.history_start(conn, "COMMISSION"), 1)
        client = Client()
        read, stored, gaps = pt.pull_kind(conn, client, "2026-12-11", "PLENARY", log=lambda *a: None,
                                          back_to="2010-01-01", max_pages=3)
        self.assertIn("page=2&", client.asked[0])
        self.assertEqual(len(client.asked), 1)  # page 2 empty: the list ended
        self.assertEqual(gaps, 0)

    def test_history_resumes_where_the_last_run_stopped(self):
        # 11 December 2026: the second run re-read the same 150 committee pages,
        # because most committee actas hold no tally to count.
        conn = db.init_db(db.connect(":memory:"))
        pa_store.ensure_schema(conn)

        class Always(Client):
            def get_json(self, url, feed, slug, **kw):
                self.asked.append(url)
                return COMMITTEE if "type=COMMISSION" in url else PAGE
        first = Always()
        pt.pull_kind(conn, first, "2026-12-11", "COMMISSION", log=lambda *a: None,
                     back_to="2010-01-01", max_pages=3)
        self.assertEqual(pt.history_start(conn, "COMMISSION"), 2)
        second = Always()
        pt.pull_kind(conn, second, "2026-12-11", "COMMISSION", log=lambda *a: None,
                     back_to="2010-01-01", max_pages=3)
        self.assertIn("page=2&", second.asked[0])
        self.assertEqual(pt.history_start(conn, "COMMISSION"), 3)

    def test_history_page_cap_is_a_gap(self):
        conn = db.init_db(db.connect(":memory:"))
        pa_store.ensure_schema(conn)

        class Always(Client):
            def get_json(self, url, feed, slug, **kw):
                self.asked.append(url)
                return PAGE
        read, stored, gaps = pt.pull_kind(conn, Always(), "2026-12-11", "PLENARY", log=lambda *a: None,
                                          back_to="2010-01-01", max_pages=2)
        self.assertEqual(gaps, 1)


if __name__ == "__main__":
    unittest.main()
