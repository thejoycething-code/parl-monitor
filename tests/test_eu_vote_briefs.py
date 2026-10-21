"""Same-day vote briefs for the European Parliament (22 October 2026, UK-parity
package 11): the daily reader (src/vote_brief_sources.EU over
tools/eu_rollcalls.pull), the reader adapter's positions and grouping
(src/editions/eu.py) and the brief's EU 5CA line (config/eu_divisions.yaml).
A fake client stands in for the Parliament's Open Data API; nothing is sent."""

import json
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import country_edition as ce  # noqa: E402
from src import country_vote_brief as cvb  # noqa: E402
from src import db  # noqa: E402
from src import vote_brief_sources as vs  # noqa: E402
from src.editions import eu as eu_edition  # noqa: E402
import eu_rollcalls as eur  # noqa: E402

QUIET = lambda *a, **k: None  # noqa: E731
TODAY, SINCE = "2026-07-10", "2026-07-07"
SID = "MTG-PL-2026-07-09"
NIGERIA = "Ongoing persecution of Christians in Nigeria, notably the Kawel village massacre"
RAIL = "Connecting Europe through high-speed rail"
MEPS = {"1": ["Anna ONE", "Group of the European People's Party (Christian Democrats)"],
        "2": ["Bert TWO", "Group of the European People's Party (Christian Democrats)"],
        "3": ["Cara THREE", "Group of the European People's Party (Christian Democrats)"],
        "4": ["Dan FOUR", "Renew Europe Group"],
        "5": ["Eva FIVE", "Non-attached Members"]}


def decision(n, label, favor, against, outcome="ADOPTED"):
    return {"data": [{
        "activity_label": {"en": label},
        "number_of_votes_favor": len(favor), "number_of_votes_against": len(against),
        "number_of_votes_abstention": 0, "decision_outcome": "def/ep-statuses/" + outcome,
        "had_voter_favor": ["person/" + p for p in favor],
        "had_voter_against": ["person/" + p for p in against]}]}


class FakeClient:
    def __init__(self):
        self.asked = []
        self.pages = {
            eur.MEETINGS.format(2026): {"data": [
                {"activity_id": "MTG-PL-2026-07-07", "activity_date": "2026-07-07"},
                {"activity_id": SID, "activity_date": "2026-07-09"},
                {"activity_id": "MTG-PL-2026-09-15", "activity_date": "2026-09-15"}]},
            eur.RESULTS.format(SID): {"data": [
                {"had_activity_type": "def/ep-activities/PLENARY_VOTE_RESULTS",
                 "activity_id": "ITM-1", "activity_label": {"en": NIGERIA},
                 "consists_of": ["eli/dl/event/{0}-DEC-1".format(SID), "eli/dl/event/{0}-DEC-2".format(SID),
                                 "eli/dl/event/{0}-DEC-3".format(SID)]},
                {"had_activity_type": "def/ep-activities/PLENARY_VOTE_RESULTS",
                 "activity_id": "ITM-2", "activity_label": {"en": RAIL},
                 "consists_of": ["eli/dl/event/{0}-DEC-9".format(SID)]}]},
            eur.EVENT.format(SID + "-DEC-1"): decision(
                1, "RC-B10-0345/2026/REV1 - Motion for a resolution (as a whole)",
                ["1", "2", "4", "5"], ["3"]),
            eur.EVENT.format(SID + "-DEC-2"): decision(2, "§ 1 - Am 2", ["3"], ["1", "2", "4"], "REJECTED"),
            eur.EVENT.format(SID + "-DEC-3"): decision(3, "Recital E", ["1"], ["2"]),
            eur.EVENT.format(SID + "-DEC-9"): decision(9, "Single vote", ["1"], []),
        }

    def get_json(self, url, feed, slug, timeout=None, archive=True):
        self.asked.append(url)
        if url not in self.pages:
            raise ValueError("no page")
        return json.loads(json.dumps(self.pages[url]))

    def set_host_throttle(self, host, seconds):
        pass


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.conn = db.init_db(db.connect(os.path.join(self.tmp, "scratch.db")))
        self.ledger = os.path.join(self.tmp, "ledger")
        os.makedirs(self.ledger)
        with open(os.path.join(self.ledger, vs.EU.PARENTS), "w", encoding="utf-8") as fh:
            json.dump({"meps": MEPS, "texts": []}, fh)

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.tmp)

    def collect(self, client=None, **kw):
        client = client or FakeClient()
        n = vs.EU.collect(self.conn, client, SINCE, TODAY, log=QUIET, parents_dir=self.ledger,
                          ledger_dir=self.ledger, **kw)
        self.conn.row_factory = sqlite3.Row
        return n, client


class ReaderTests(Base):
    def test_only_the_votes_the_brief_could_send_are_fetched(self):
        n, client = self.collect()
        self.assertEqual(n, 3)
        events = [u for u in client.asked if "/events/" in u]
        self.assertEqual(len(events), 3)                       # Nigeria's three, not the rail vote
        self.assertFalse(any("DEC-9" in u for u in events))
        # The sitting on the window's first (exclusive) day is not read.
        self.assertFalse(any("2026-07-07/vote-results" in u for u in client.asked))
        (votes,) = self.conn.execute("SELECT COUNT(*) FROM eu_votes").fetchone()
        self.assertEqual(votes, 5 + 4 + 2)

    def test_briefed_decisions_are_never_fetched_again(self):
        cvb.save({"cc": "eu", "seeded": "x", "held": {},
                  "sent": {"eu|{0}-DEC-2|2026-07-09|abc".format(SID): TODAY}}, TODAY, self.ledger)
        n, client = self.collect()
        self.assertEqual(n, 2)
        self.assertFalse(any("DEC-2" in u for u in client.asked))

    def test_the_cap(self):
        old = vs.EU_EVENTS
        vs.EU_EVENTS = 2
        try:
            n, _ = self.collect()
        finally:
            vs.EU_EVENTS = old
        self.assertEqual(n, 2)

    def test_no_sitting_costs_one_request(self):
        client = FakeClient()
        n = vs.EU.collect(self.conn, client, "2026-08-01", "2026-08-04", log=QUIET,
                          parents_dir=self.ledger, ledger_dir=self.ledger)
        self.assertEqual((n, len(client.asked)), (0, 1))

    def test_export_round_trip(self):
        self.collect()
        got = vs.EU.export(self.conn)
        self.assertEqual(got["meps"]["4"], ["Dan FOUR", "Renew Europe Group"])
        self.assertIn("eu", vs.READERS)
        self.assertIn("eu", vs.DAILY)


class AdapterAndBriefTests(Base):
    def test_one_brief_per_report_decisive_vote_first(self):
        self.collect()
        got = cvb.candidates(self.conn, "eu", SINCE, TODAY)
        self.assertEqual(len(got), 3)
        its = {it["key"].rsplit("-", 1)[-1]: it for it, _why in got}
        final = its["1"]
        self.assertTrue(final["final"])
        self.assertFalse(its["2"]["final"])
        self.assertEqual({it["group"] for it in its.values()}, {NIGERIA})
        self.assertIn("result as recorded: “adopted”", final["lines"][0])
        # Bert and Anna with the EPP majority, Cara against it; the
        # non-attached member has no line to break.
        self.assertEqual(final["rebels"], ["Cara THREE (EPP)"])
        self.assertIn("roster stands now", final["rebels_note"])
        self.assertIn(("Eva FIVE", "NI", "favor"), final["positions"])
        self.assertFalse(cvb.awaiting_positions(final))
        out = os.path.join(self.tmp, "briefs")
        ledger = os.path.join(self.tmp, "ledger2")
        cvb.save(dict(cvb.load("eu", ledger), seeded="sample"), TODAY, ledger)
        n = cvb.run(self.conn, ["eu"], SINCE, TODAY, today=TODAY, out_dir=out, dm=False,
                    directory=ledger, sample=True, log=QUIET)
        files = os.listdir(out)
        self.assertEqual(len(files), 1)
        with open(os.path.join(out, files[0]), encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("European Parliament vote brief: " + NIGERIA, text)
        self.assertLess(text.index("Decisive vote"), text.index("Vote 2"))
        self.assertIn("config/eu_divisions.yaml", text)
        self.assertNotIn("eu_stance", text)
        del n

    def test_a_vote_without_names(self):
        self.conn.execute("INSERT INTO eu_divisions (vote_id, sitting_id, date, label, favor, against, "
                          "abstention, outcome, areas, matched_terms, tier, first_seen, last_seen) "
                          "VALUES ('X-DEC-1', 'X', '2026-07-09', ?, 300, 200, 5, 'REJECTED', '[8]', '[]', "
                          "1, ?, ?)", (NIGERIA + " — § 7", TODAY, TODAY))
        self.conn.row_factory = sqlite3.Row
        (it,) = eu_edition.items(self.conn, SINCE, TODAY, {})
        self.assertNotIn("positions", it)
        self.assertEqual(it["rebels_note"], eu_edition.NO_NAMES)
        self.assertEqual(cvb.rebels_text(it), eu_edition.NO_NAMES)

    def test_the_eu_5ca_line_reads_the_verdict_file(self):
        self.assertEqual(cvb.stance_status("eu", "MTG-PL-2026-07-09-DEC-195749"),
                         "reading signed in config/eu_divisions.yaml.")
        self.assertIn("has no entry", cvb.stance_status("eu", "MTG-PL-1999-01-01-DEC-1"))
        self.assertEqual(cvb.country_name("eu"), "European Parliament")
        self.assertIn("eu", cvb.EDITIONS)
        self.assertNotIn("eu", cvb.POSITIONS_LATER)

    def test_weekly_steps_write_the_parents(self):
        with open(os.path.join(ROOT, "jobs", "eu-weekly.sh"), encoding="utf-8") as fh:
            self.assertIn("python3 tools/country_vote_briefs.py --country eu --send", fh.read())


if __name__ == "__main__":
    unittest.main()
