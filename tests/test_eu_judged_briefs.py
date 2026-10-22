"""EU vote briefs after the weekly review (22 October 2026, branch
eu-briefs-judged; Chris: "Yes, brief them after the weekly judge"):
src/country_vote_brief.run_judged briefs the roll calls the EU judge
(tools/eu_triage.py) scored 3 that the same-day rule left out, once, capped,
from the store; tools/country_vote_briefs.py --after-review; the step in
jobs/europe-session-judge.sh. A scratch store; nothing is sent."""

import os
import shutil
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import country_vote_brief as cvb  # noqa: E402
from src import db  # noqa: E402
import country_vote_briefs as tool  # noqa: E402
import eu_triage  # noqa: E402

QUIET = lambda *a, **k: None  # noqa: E731
TODAY, SINCE = "2026-10-19", "2026-09-21"
MB = "The need for an EU strategy to counter Islamist entryism and the influence of the Muslim Brotherhood network"
YOUTH = "Impact of social media and the online environment on young people"
CHINA = "Recommendation on EU-China political relations"
WHY = "EU-wide resolution engaging religious freedom"


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.conn = db.init_db(db.connect(os.path.join(self.tmp, "store.db")))
        eu_triage.ensure_columns(self.conn)
        self.ledger = os.path.join(self.tmp, "ledger")
        self.out = os.path.join(self.tmp, "briefs")
        cvb.save(dict(cvb.load("eu", self.ledger), seeded="2026-10-01"), TODAY, self.ledger)
        self.sent = []

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.tmp)

    def vote(self, n, date, subject, decision, score, tier=2, areas="[8]", why=None):
        self.conn.execute(
            "INSERT INTO eu_divisions (vote_id, sitting_id, date, label, favor, against, abstention, "
            "outcome, areas, matched_terms, tier, triage_score, why_it_matters, first_seen, last_seen) "
            "VALUES (?,?,?,?,?,?,?,?,?,'[]',?,?,?,?,?)",
            ("MTG-PL-{0}-DEC-{1}".format(date, n), "MTG-PL-" + date, date,
             "{0} — {1}".format(subject, decision), 381, 167, 15, "ADOPTED", areas, tier, score,
             why, TODAY, TODAY))
        self.conn.commit()

    def run_judged(self, cap=cvb.JUDGED_MAX, dm=True):
        self.conn.row_factory = sqlite3.Row
        return cvb.run_judged(self.conn, "eu", SINCE, TODAY, today=TODAY, out_dir=self.out, dm=dm,
                              secrets={}, sender=lambda s, t: self.sent.append((s, t)) or {"ok": True},
                              directory=self.ledger, log=QUIET, cap=cap)

    def briefs(self):
        return sorted(os.listdir(self.out)) if os.path.isdir(self.out) else []


class JudgedTests(Base):
    def test_a_tier_2_vote_the_judge_scored_3_is_briefed_after_the_review(self):
        self.vote(1, "2026-10-08", MB, "B10-0424/2026 - Motion for a resolution (as a whole)", 3, why=WHY)
        self.vote(2, "2026-10-08", MB, "§ 3 - Am 32/1", None)
        # The same-day rule leaves it out: tier 2, not watched.
        self.conn.row_factory = sqlite3.Row
        self.assertEqual(cvb.candidates(self.conn, "eu", SINCE, TODAY), [])
        self.assertEqual(self.run_judged(), 1)
        (name,) = self.briefs()
        self.assertTrue(name.startswith("eu-votes-2026-10-08-"))
        with open(os.path.join(self.out, name), encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("**Briefed after the weekly review; vote held 8 October 2026. The EU judge's "
                      "reading: " + WHY + ".**", text)
        self.assertIn("**Why it is here:** judge 3/3 after the weekly review.", text)
        self.assertIn("2 recorded votes on our ground", text)       # the unscored amendment too
        self.assertLess(text.index("Decisive vote"), text.index("Vote 2"))
        # One DM, to Chris alone, marked.
        (secrets, dm), = self.sent
        self.assertEqual(secrets["slack_dm_user_id"], cvb.CHRIS)
        self.assertIn("after the weekly review", dm)
        self.assertIn("vote held 8 October 2026", dm)
        # Recorded: never briefed again.
        self.assertEqual(len(cvb.load("eu", self.ledger)["sent"]), 2)
        self.assertEqual(self.run_judged(), 0)
        self.assertEqual((len(self.briefs()), len(self.sent)), (1, 1))

    def test_a_score_of_2_or_none_is_not_briefed(self):
        self.vote(1, "2026-10-07", CHINA, "Motion for a resolution", 2)
        self.vote(2, "2026-10-07", YOUTH, "Motion for a resolution", None)
        self.assertEqual(self.run_judged(), 0)
        self.assertEqual((self.briefs(), self.sent), ([], []))

    def test_an_item_briefed_the_same_day_is_never_briefed_again(self):
        self.vote(1, "2026-10-08", MB, "Motion for a resolution (as a whole)", 3, tier=1)
        self.vote(2, "2026-10-08", MB, "§ 3 - Am 32/1", 3)
        self.conn.row_factory = sqlite3.Row
        first = cvb.candidates(self.conn, "eu", SINCE, TODAY)[0][0]
        ledger = cvb.load("eu", self.ledger)
        ledger["sent"][cvb.vote_id(first)] = "2026-10-08"       # the daily job briefed one
        cvb.save(ledger, TODAY, self.ledger)
        self.assertEqual(self.run_judged(), 0)
        self.assertEqual(self.briefs(), [])

    def test_the_cap_newest_first_and_the_rest_next_run(self):
        self.vote(1, "2026-09-23", YOUTH, "Motion for a resolution (as a whole)", 3)
        self.vote(2, "2026-10-07", CHINA, "Motion for a resolution", 3)
        self.vote(3, "2026-10-08", MB, "Motion for a resolution (as a whole)", 3)
        self.assertEqual(self.run_judged(cap=2), 2)
        self.assertEqual([b[9:19] for b in self.briefs()], ["2026-10-07", "2026-10-08"])
        self.assertEqual(self.run_judged(cap=2), 1)
        self.assertIn("eu-votes-2026-09-23", " ".join(self.briefs()))

    def test_outside_the_window_or_off_our_ground(self):
        self.vote(1, "2026-07-08", YOUTH, "Motion for a resolution", 3)           # before SINCE
        self.vote(2, "2026-10-08", MB, "Motion for a resolution", 3, areas="[]")  # not on our ground
        self.assertEqual(self.run_judged(), 0)

    def test_without_send_nothing_is_recorded(self):
        self.vote(1, "2026-10-08", MB, "Motion for a resolution (as a whole)", 3)
        self.assertEqual(self.run_judged(dm=False), 1)
        self.assertEqual((self.sent, cvb.load("eu", self.ledger)["sent"]), ([], {}))

    def test_only_the_eu(self):
        with self.assertRaises(ValueError):
            cvb.run_judged(self.conn, "fr", SINCE, TODAY, dm=False)


class WiringTests(unittest.TestCase):
    def test_cli(self):
        with self.assertRaises(SystemExit):
            tool.main(["--country", "fr", "--after-review"])
        with self.assertRaises(SystemExit):
            tool.main(["--daily", "--after-review"])

    def test_the_step_follows_the_eu_judge_and_precedes_the_publish(self):
        with open(os.path.join(ROOT, "jobs", "europe-session-judge.sh"), encoding="utf-8") as fh:
            job = fh.read()
        step = "python3 tools/country_vote_briefs.py --country eu --after-review --send"
        self.assertIn(step, job)
        order = [job.index(s) for s in ("bash tools/session_judge.sh tools/eu_triage.py",
                                        "bash tools/session_judge.sh tools/de_stance.py", step,
                                        "render_edition", "python3 tools/db_state.py --push")]
        self.assertEqual(order, sorted(order))
        self.assertIn("[gap] post-review vote briefs failed for eu", job)
        self.assertNotIn("db_state.py --pull", job)


if __name__ == "__main__":
    unittest.main()
