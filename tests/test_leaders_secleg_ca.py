"""Parity for the leaders, Canada (23 October 2026: Chris, parity for the
leaders): the Canadian edition, which renders its own document
(tools/ca_monitor.py), now carries the UK-style 'Secondary legislation'
block (src/country_countdown.secondary_leg_block, as src/digest.render_si),
and the adapter never asks www.parl.ca for the Scrutiny of Regulations
committee's minutes while the House blocks us."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, secondary_leg as SL  # noqa: E402
from src.secondary_leg_sources import ca as sl_ca  # noqa: E402
import ca_monitor  # noqa: E402

TODAY = "2026-10-23"
QUIET = lambda *a: None  # noqa: E731


def store():
    return db.init_db(db.connect(":memory:"))


def rule(cc, n, steps, areas=(5,)):
    return SL.instrument("fr" if cc == "us" else "p2", "x-{0}".format(n), "Rule {0} on schools".format(n),
                         "Rule", steps, body="Education Department", url="https://example.org/{0}".format(n),
                         areas=list(areas), procedure="the procedure")


class EditionBlockTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()

    def test_ca_block_marks_a_registration_this_week(self):
        SL.store(self.conn, "ca", [rule("ca", 2, [SL.step("registered", "2026-10-21")])], TODAY)
        (block,) = ca_monitor.secondary_leg_blocks(self.conn, TODAY)
        self.assertIn("**Moved since the last edition.** Registered 2026-10-21", block)

    def test_no_block_without_instruments_on_our_ground(self):
        SL.store(self.conn, "ca", [rule("ca", 3, [SL.step("registered", "2026-10-21")], areas=(11,))], TODAY)
        self.assertEqual(ca_monitor.secondary_leg_blocks(self.conn, TODAY), (None,))


class Refuses:
    """A client that fails the test if anything is asked of it."""

    def get_text(self, url, *a, **k):
        raise AssertionError("asked for " + url)

    get_json = get_bytes = get_text


class RegsTests(unittest.TestCase):
    def test_the_gazette_is_read_and_a_refused_parl_ca_is_a_gap(self):
        conn = store()
        conn.execute("CREATE TABLE IF NOT EXISTS ca_gazette_items (item_key TEXT PRIMARY KEY, issue_key TEXT, "
                     "part INTEGER, date TEXT, section TEXT, department TEXT, title TEXT, url TEXT, kind TEXT, "
                     "registration TEXT, comment_days INTEGER, comment_until TEXT, areas TEXT, matched_terms TEXT, "
                     "tier INTEGER, excerpt TEXT, matched_on TEXT, text TEXT, first_seen TEXT)")
        conn.execute("CREATE TABLE IF NOT EXISTS ca_gazette_issues (issue_key TEXT PRIMARY KEY, date TEXT)")
        conn.execute("INSERT INTO ca_gazette_items (item_key, issue_key, part, date, section, title, url, registration, "
                     "areas, matched_terms, tier) VALUES ('k1', 'i1', 2, '2026-10-07', 'Regulations', "
                     "'Regulations Amending the Medical Assistance in Dying Regulations', 'https://gazette.gc.ca/x', "
                     "'SOR/2026-195', '[2]', '[]', 1)")
        from src.http import FetchError

        class Forbidden:
            def get_text(self, url, feed, slug, **k):
                raise FetchError(url, feed, slug, 1, Exception("HTTP Error 403: Forbidden"))
        got = sl_ca.read(conn, Forbidden(), TODAY, QUIET)
        self.assertEqual([i["inst_id"] for i in got.instruments], ["p2:SOR/2026-195"])
        self.assertTrue(got.gaps)           # the minutes were asked, refused: a gap, never fatal
        blocked, sl_ca.REGS_BLOCKED = sl_ca.REGS_BLOCKED, "parl.ca refuses us"
        try:
            got = sl_ca.read(conn, Refuses(), TODAY, QUIET)
            self.assertEqual(got.gaps, ["parl.ca refuses us"])
        finally:
            sl_ca.REGS_BLOCKED = blocked
        self.assertIn("Statutory Instruments Act, s. 19", sl_ca.PROCEDURE)


class EarlierAnswersTests(unittest.TestCase):
    """The questions page's "Answered earlier" (src/country_pages.earlier_rows)."""

    def test_answers_older_than_six_months_are_listed_newest_first(self):
        import datetime
        from src import country_pages as cp
        conn = store()
        conn.row_factory = __import__("sqlite3").Row
        from src import ca_store
        ca_store.ensure_schema(conn)
        for n, date, answered in (("44-1/q-10", "2024-11-04", True), ("44-1/q-11", "2023-02-01", True),
                                  ("44-1/q-12", "2024-12-16", False), ("45-1/q-1416", "2026-09-17", False)):
            conn.execute("INSERT INTO ca_questions (question_id, kind, date, title, asker, addressee, url, areas, "
                         "first_seen, last_seen) VALUES (?, 'written', ?, ?, 'A Member', 'the government', "
                         "'https://openparliament.ca/x', '[2]', ?, ?)", (n, date, "Question " + n, date, date))
            if answered:
                conn.execute("INSERT INTO pq_answers (cc, question_key, status, answer_text, answered, key_line, "
                             "areas, fetched_at) VALUES ('ca', ?, 'answered', 'Return tabled.', ?, "
                             "'Return tabled.', '[2]', ?)", (n, date, date))
        today = datetime.date(2026, 10, 23)
        rows = cp.earlier_rows(conn, "ca", today)
        self.assertEqual([r["title"] for r in rows], ["Question 44-1/q-10", "Question 44-1/q-11"])
        md = cp.questions_page("ca", cp.question_rows(conn, "ca", today, []), {2: "assisted dying"}, earlier=rows)
        self.assertIn("## Answered earlier (the 2 most recent before the last six months)", md)
        self.assertIn("Question 45-1/q-1416", md)                 # the six months' table stays
        self.assertIn("“Return tabled.”", md)
        self.assertEqual(cp.earlier_rows(None, "ca", today), [])


if __name__ == "__main__":
    unittest.main()
