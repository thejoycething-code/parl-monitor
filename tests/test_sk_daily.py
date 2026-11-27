"""Slovakia daily (26 November 2026, Chris: "Daily in sitting weeks"): the
same-day vote reader over the Národná rada's open data
(src/vote_brief_sources.SK) and the sweep's Slovak agenda
(src/day_sweep_sources.SK.AGENDA). No network: payloads built here in the
open data's shapes (General/Meetings, Voting/Votings)."""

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

from src import country_vote_brief as cvb  # noqa: E402
from src import day_sweep_sources as sources  # noqa: E402
from src import db  # noqa: E402
from src import vote_brief_sources as vs  # noqa: E402
from src.http import FetchError  # noqa: E402

QUIET = dict(log=lambda *a: None)

MEETINGS = [{"meetingNr": 61, "description": "61. schôdza", "beginDate": "2026-09-15T00:00:00",
             "endDate": "2026-11-11T00:00:00"},
            {"meetingNr": 66, "description": "66. schôdza", "beginDate": "2026-11-24T00:00:00",
             "endDate": "2026-11-25T00:00:00"}]


def voting(vid, date, name, bill, agreed=90, abstained=60, state="Návrh prešiel"):
    return {"id": vid, "termNr": 9, "meetingNr": 66, "votingNr": vid - 58600, "date": date,
            "name": name, "billNr": bill, "typeName": "štandardné hlasovanie",
            "isSecretVoting": False, "isConstitutionalLaw": False, "stateName": state,
            "countPresent": 150, "countAgreed": agreed, "countDisagreed": 0,
            "countAbstained": abstained, "countNotVoting": 0, "countNotPresent": 0}


VOTINGS = [
    voting(58530, "2026-11-11T11:19:04", "Vládny návrh zákona, ktorým sa mení a dopĺňa zákon "
           "č. 301/2005 Z. z. Trestný poriadok (tlač 1439) - prvé čítanie.", "1439"),
    voting(58640, "2026-11-25T11:00:00", "Vládny návrh zákona, ktorým sa mení a dopĺňa zákon "
           "č. 301/2005 Z. z. Trestný poriadok (tlač 1439) - druhé čítanie. Hlasovanie o "
           "pozmeňujúcich návrhoch zo spoločnej správy výborov.", "1439"),
    voting(58641, "2026-11-25T11:05:00", "Vládny návrh zákona o Slovenskej lesníckej komore "
           "(tlač 1469) - druhé čítanie.", "1469"),
]


class FakeClient:
    def __init__(self, meetings=MEETINGS, votings=VOTINGS):
        self.answers = {"General/Meetings": meetings, "Voting/Votings": votings}
        self.calls = []

    def get_json(self, url, feed, slug, timeout=None, archive=True):
        self.calls.append((url, archive))
        for needle, answer in self.answers.items():
            if needle in url:
                return answer
        raise FetchError(url, feed, slug, 1, "HTTP Error 404: Not Found")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def scratch(self):
        conn = db.init_db(db.connect(os.path.join(self.tmp, "scratch.db")))
        return conn


class SlovakVoteReaderTests(Base):
    def test_wired_in_and_not_held_for_positions(self):
        self.assertIn("sk", vs.DAILY)
        self.assertIs(vs.READERS["sk"], vs.SK)
        self.assertNotIn("sk", cvb.POSITIONS_LATER)
        self.assertTrue(sources.READERS["sk"].AGENDA)

    def test_only_the_window_and_only_the_open_data(self):
        conn = self.scratch()
        client = FakeClient()
        n = vs.SK.collect(conn, client, "2026-11-24", "2026-11-26", parents_dir=self.tmp, **QUIET)
        self.assertEqual(n, 2)
        ids = [r[0] for r in conn.execute("SELECT voting_id FROM sk_divisions ORDER BY voting_id")]
        self.assertEqual(ids, [58640, 58641])
        for url, archive in client.calls:
            self.assertTrue(url.startswith("https://www.nrsr.sk/opendata/"), url)
            self.assertFalse(archive)

    def test_the_watched_print_lends_its_areas_without_a_parents_file(self):
        conn = self.scratch()
        vs.SK.collect(conn, FakeClient(), "2026-11-24", "2026-11-26", parents_dir=self.tmp, **QUIET)
        areas = json.loads(conn.execute("SELECT areas FROM sk_divisions WHERE voting_id=58640")
                           .fetchone()[0])
        self.assertIn(10, areas)
        self.assertEqual(json.loads(conn.execute(
            "SELECT areas FROM sk_divisions WHERE voting_id=58641").fetchone()[0]), [])

    def test_the_parents_file_seeds_document_areas(self):
        with open(os.path.join(self.tmp, "sk-parents.json"), "w", encoding="utf-8") as fh:
            json.dump({"bills": [{"bill_key": "9/1469", "term": 9, "tlac": "1469",
                                  "type_name": "Návrh zákona", "title": "lesnícka komora",
                                  "delivered": "2026-09-01", "areas": "[2]",
                                  "matched_terms": "[]", "tier": 2}]}, fh)
        conn = self.scratch()
        vs.SK.collect(conn, FakeClient(), "2026-11-24", "2026-11-26", parents_dir=self.tmp, **QUIET)
        self.assertEqual(json.loads(conn.execute(
            "SELECT areas FROM sk_divisions WHERE voting_id=58641").fetchone()[0]), [2])

    def test_no_sitting_in_the_window_reads_no_vote_list(self):
        conn = self.scratch()
        client = FakeClient(meetings=[MEETINGS[0]])
        n = vs.SK.collect(conn, client, "2026-11-24", "2026-11-26", parents_dir=self.tmp, **QUIET)
        self.assertEqual(n, 0)
        self.assertFalse(any("Voting/Votings" in u for u, _a in client.calls))

    def test_export_keeps_ground_and_watched_prints(self):
        conn = self.scratch()
        for key, areas in (("9/1439", "[]"), ("9/1500", "[9]"), ("9/1501", "[]"), ("9/1502", "[11]")):
            conn.execute("INSERT INTO sk_bills (bill_key, term, tlac, areas) VALUES (?, 9, ?, ?)",
                         (key, key.split("/")[1], areas))
        conn.row_factory = sqlite3.Row
        got = sorted(b["bill_key"] for b in vs.SK.export(conn)["bills"])
        self.assertEqual(got, ["9/1439", "9/1500"])

    def test_the_watched_vote_is_a_candidate_and_briefed_at_once(self):
        conn = self.scratch()
        vs.SK.collect(conn, FakeClient(), "2026-11-24", "2026-11-26", parents_dir=self.tmp, **QUIET)
        conn.row_factory = sqlite3.Row
        got = [it for it, _why in cvb.candidates(conn, "sk", "2026-11-24", "2026-11-26")]
        keys = [it["key"] for it in got]
        self.assertEqual(keys, ["9/1439"])          # the watched print's vote; 1469 is not ours
        self.assertFalse(any(cvb.awaiting_positions(it) for it in got))
        self.assertEqual(vs.SK.positions(conn, FakeClient(), "2026-11-26"), 0)


if __name__ == "__main__":
    unittest.main()
