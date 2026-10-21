"""Secondary legislation and government publications where the adapters ran
empty (the parity audit's package 3, 21 October 2026): the editions' block
shows the instruments still live, not only those that moved this week
(src/secondary_leg.board_rows, src/country_countdown.secondary_leg_block);
the gazette readers catch up the gov docs window once (src/gov_docs.py
CATCH-UP); a mirror that kept nothing says what its readers listed; the
French consultations site's maintenance page is named as such."""

import os
import sys
import types
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_countdown as ccd, db, gov_docs as G, secondary_leg as SL  # noqa: E402
from src.gov_doc_sources import es as es_docs, fr as fr_docs  # noqa: E402

TODAY = "2026-10-21"
QUIET = dict(log=lambda *a: None)


def store():
    return db.init_db(db.connect(":memory:"))


def inst(n, steps, areas=(9,), title=None):
    return SL.instrument("gd", "x:{0}".format(n), title or "Decree {0} on families".format(n), "regulation",
                         steps, body="Ministry", url="https://example.org/{0}".format(n), areas=list(areas))


class BoardRowsTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        SL.store(self.conn, "hu", [
            inst(1, [SL.step("registered", "2026-10-19")]),                                   # moved
            inst(2, [SL.step("proposed", "2026-10-01"), SL.step("comment_closes", "2026-11-03")]),  # deadline
            inst(3, [SL.step("registered", "2026-09-01")]),                                   # recent
            inst(4, [SL.step("registered", "2026-05-01")]),                                   # too old
            inst(5, [SL.step("registered", "2026-10-18")], areas=()),                         # off our ground
            inst(6, [SL.step("registered", "2026-10-02")], areas=(11,)),                      # migration only
        ], TODAY)

    def test_moved_then_deadline_then_recent(self):
        got = SL.board_rows(self.conn, "hu", "2026-10-14", TODAY)
        self.assertEqual([(r["inst_id"], r["live"]) for r in got],
                         [("gd:x:1", "moved"), ("gd:x:2", "deadline"), ("gd:x:3", "recent")])
        self.assertTrue(got[0]["in_window"])
        self.assertFalse(got[1]["in_window"])

    def test_the_block_renders_live_instruments_when_nothing_moved(self):
        country = types.SimpleNamespace(cc="hu")
        text = ccd.render_secondary_leg(self.conn, country, "2026-10-20", TODAY)
        self.assertIn("## Secondary legislation", text)
        self.assertIn("| Instrument | Procedure | Status | Issue |", text)
        self.assertIn("none moved in this edition's window", text)
        self.assertIn("Decree 2 on families", text)
        self.assertNotIn("Decree 4 on families", text)
        self.assertNotIn("Decree 5 on families", text)
        self.assertNotIn("Moved since the last edition", text)

    def test_a_moved_instrument_is_marked(self):
        text = ccd.render_secondary_leg(self.conn, types.SimpleNamespace(cc="hu"), "2026-10-14", TODAY)
        self.assertIn("1 moved in this edition's window", text)
        self.assertIn("**Moved since the last edition.** Registered 2026-10-19", text)

    def test_no_block_without_rows(self):
        self.assertIsNone(ccd.render_secondary_leg(self.conn, types.SimpleNamespace(cc="fr"),
                                                   "2026-10-14", TODAY))

    def test_several_countries_get_a_country_column(self):
        SL.store(self.conn, "co", [inst(9, [SL.step("proposed", "2026-10-16"),
                                            SL.step("comment_closes", "2026-10-31")])], TODAY)
        text = ccd.secondary_leg_block(self.conn, ["hu", "co"], "2026-10-14", TODAY,
                                       names={"hu": "Hungary", "co": "Colombia"})
        self.assertIn("| Country | Instrument | Procedure | Status | Issue |", text)
        self.assertIn("| Colombia | [Decree 9 on families]", text)

    def test_a_pipe_in_a_title_does_not_break_the_table(self):
        SL.store(self.conn, "pt", [inst(7, [SL.step("registered", "2026-10-19")], title="A | B decree")], TODAY)
        text = ccd.render_secondary_leg(self.conn, types.SimpleNamespace(cc="pt"), "2026-10-14", TODAY)
        self.assertIn("A / B decree", text)


class MirrorNoteTests(unittest.TestCase):
    def test_a_mirror_that_kept_nothing_says_what_was_read(self):
        conn = store()
        G.record_run(conn, "fr", "jorf", TODAY, True, 474, 0, "23 JORF increment(s) read")
        G.record_run(conn, "fr", "dd", TODAY, False, 0, 0, "maintenance")
        mod = types.SimpleNamespace(SOURCES=(SL.gov_docs_source("fr", "Journal officiel (mirrored)"),))
        SL.collect(conn, "fr", None, TODAY, mod=mod, **QUIET)
        line = SL.coverage_lines(conn, "fr")[0]
        self.assertIn("0 on our ground (gov docs last read 2026-10-21: dd 0 listed, 0 on our ground "
                      "(with gaps); jorf 474 listed, 0 on our ground)", line)


class CatchUpTests(unittest.TestCase):
    def test_needs_catch_up_until_one_ran(self):
        conn = store()
        self.assertTrue(G.needs_catch_up(conn, "fr", "jorf", TODAY))
        G.record_run(conn, "fr", "jorf", "2026-10-16", True, 400, 0, "21 increments")
        self.assertTrue(G.needs_catch_up(conn, "fr", "jorf", TODAY))
        G.record_run(conn, "fr", "jorf", "2026-10-18", True, 2000, 4, "x; catch-up run: read back 92 days")
        self.assertFalse(G.needs_catch_up(conn, "fr", "jorf", TODAY))

    def test_an_old_enough_run_covered_the_window(self):
        conn = store()
        G.record_run(conn, "es", "boe", "2026-07-01", True, 100, 0, None)
        self.assertFalse(G.needs_catch_up(conn, "es", "boe", TODAY))

    def test_a_failed_catch_up_is_tried_again(self):
        conn = store()
        G.record_run(conn, "fr", "jorf", "2026-10-18", False, 0, 0, "catch-up run: read back 92 days")
        self.assertTrue(G.needs_catch_up(conn, "fr", "jorf", TODAY))

    def test_collect_reads_back_the_window_once(self):
        conn = store()
        seen = []

        def fetch(client, today, log):
            seen.append(G.catch_up_days(21))
            return G.fetched([], answered=True, note="read")
        mod = types.SimpleNamespace(CC="fr", TAXONOMIES=(("taxonomy-fr.yaml", "fr"),),
                                    SOURCES=(G.Source(code="jorf", name="J", fetch=fetch, catch_up=True),
                                             G.Source(code="other", name="O", fetch=fetch)))
        G.collect(conn, "fr", None, TODAY, mod=mod, read_text=False, **QUIET)
        self.assertEqual(seen, [92, 21])
        note = conn.execute("SELECT note FROM gov_doc_runs WHERE source='jorf'").fetchone()[0]
        self.assertIn("catch-up run: read back 92 days", note)
        G.collect(conn, "fr", None, "2026-10-28", mod=mod, read_text=False, **QUIET)
        self.assertEqual(seen, [92, 21, 21, 21])
        self.assertIsNone(G.CATCH_UP_DAYS)

    def test_readers_use_the_catch_up_lookback(self):
        index = "\n".join('<a href="JORF_2026{0}-003000.tar.gz">x</a> 2026-01-01 00:30  120K'.format(md)
                          for md in ("0801", "0928", "1020"))
        self.assertEqual([d for _n, d in fr_docs.parse_index(index, TODAY)], ["2026-10-20"])
        G.CATCH_UP_DAYS = 92
        try:
            self.assertEqual([d for _n, d in fr_docs.parse_index(index, TODAY)],
                             ["2026-08-01", "2026-09-28", "2026-10-20"])
            self.assertEqual(len(list(es_docs.boe_days(TODAY))), 79)     # 92 days less 13 Sundays
        finally:
            G.CATCH_UP_DAYS = None
        self.assertEqual(len(list(es_docs.boe_days(TODAY))), 27)


class FrenchMaintenanceTests(unittest.TestCase):
    def test_the_maintenance_page_is_named(self):
        page = "<html><body><h1>Maintenance en cours</h1><p>Ce service est en cours de mise à jour.</p></body></html>"
        client = types.SimpleNamespace(get_text=lambda *a, **k: page)
        got = fr_docs.fetch_dd(client, TODAY, print)
        self.assertEqual(got.entries, [])
        self.assertIn("maintenance page", got.gaps[0])


if __name__ == "__main__":
    unittest.main()
