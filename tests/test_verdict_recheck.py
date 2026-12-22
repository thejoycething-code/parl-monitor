"""The second reading of stored YES/NO vote verdicts (src/verdict_recheck.py)."""

import os
import sqlite3
import subprocess
import tempfile
import unittest

from src import verdict_recheck as vr
from src import vote_verdicts as vv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def store():
    conn = sqlite3.connect(":memory:")
    vr.ensure_table(conn)
    rows = [("pl", "a", "yes", "judge"), ("pl", "b", "no", "judge"), ("pl", "c", None, "judge"),
            ("pl", "d", "yes", "rules"), ("hu", "e", "no", "judge")]
    for cc, key, side, basis in rows:
        conn.execute("INSERT INTO vote_verdicts (cc, division_key, with_us_side, basis, confidence, "
                     "position_area, reason, rule, positions_version, status, made_on) "
                     "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                     (cc, key, side, basis, "high" if side else None, 1 if side else None,
                      "old " + key, vv.SESSION_MODEL, "4", vv.AUTOMATIC, "2026-11-01"))
    return conn


ANSWERS = """# vote-verdict-answers v1
pl:a | YES | high | 1 | Same as stored.
pl:b | UNCLEAR | | | The record does not show the text voted on.
pl:c | YES | high | 1 | An UNCLEAR is not rechecked.
"""


class RecheckTest(unittest.TestCase):
    def test_candidates_are_judge_yes_no_only(self):
        self.assertEqual(vr.candidates(store()), {("pl", "a"), ("pl", "b"), ("hu", "e")})

    def test_first_reading_confirms_or_disputes_and_changes_no_verdict(self):
        conn = store()
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as fh:
            fh.write(ANSWERS)
        try:
            self.assertEqual(vr.record_first(conn, fh.name, "claude-haiku-5-5", "2026-12-22", log=lambda *_: None),
                             (1, 1, 1))
        finally:
            os.unlink(fh.name)
        self.assertEqual(vr.disputed(conn), {("pl", "b")})
        self.assertEqual(vr.candidates(conn), {("hu", "e")})
        self.assertEqual(conn.execute("SELECT with_us_side FROM vote_verdicts WHERE division_key='b'").fetchone()[0], "no")
        self.assertEqual(vr.counts(conn), {"confirmed": 1, "disputed": 1, "waiting": 1})

    def test_undo_puts_back_the_old_verdict(self):
        conn = store()
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as fh:
            fh.write(ANSWERS)
        vr.record_first(conn, fh.name, "haiku", "2026-12-22", log=lambda *_: None)
        os.unlink(fh.name)
        vv.write_judged(conn, "pl", "b", None, None, None, "Judge: unclear. New.", "2026-12-22", "4")
        conn.execute("UPDATE vote_verdicts_recheck SET status='refereed' WHERE division_key='b'")
        self.assertEqual(vr.undo(conn, log=lambda *_: None), 1)
        row = conn.execute("SELECT with_us_side, reason, made_on FROM vote_verdicts WHERE division_key='b'").fetchone()
        self.assertEqual(tuple(row), ("no", "old b", "2026-11-01"))

    def test_job_runs_both_passes_on_the_plan_allowance(self):
        with open(os.path.join(ROOT, "jobs", "verdict-recheck.sh")) as fh:
            text = fh.read()
        self.assertIn("# mini_run: score-outside-lock", text)
        self.assertIn("--referee --model", text)
        self.assertIn("claude-opus-5-6", text)
        self.assertNotIn("ANTHROPIC_API_KEY=", text)
        out = subprocess.run(["bash", "-n", os.path.join(ROOT, "jobs", "verdict-recheck.sh")])
        self.assertEqual(out.returncode, 0)


if __name__ == "__main__":
    unittest.main()
