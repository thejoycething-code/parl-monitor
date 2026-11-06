"""The Senate same-day brief read from the Congressional Record
(tools/us_division_brief.py --chamber senate --source record). No network."""

import json
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import us_division_brief as udb  # noqa: E402
import us_record as rec  # noqa: E402
from tests.test_us_senate_record import PID, SENATORS, TAX, WL, day_client, store  # noqa: E402

QUIET = dict(log=lambda *a: None)


class RecordBriefTests(unittest.TestCase):
    def votes(self, conn, client):
        with mock.patch.object(rec, "list_days_sitemap",
                               return_value=[{"packageId": PID, "dateIssued": "2026-09-30"}]):
            return udb.record_votes(client, "2026-09-28", "2026-10-01", TAX, WL, conn, **QUIET)

    def test_a_day_becomes_briefs_keyed_as_senate_gov_would(self):
        conn = store()
        got = {v["key"]: v for v in self.votes(conn, day_client())}
        # Votes 254 and 256 are not in the fixtures (see test_us_senate_record).
        self.assertEqual(sorted(got), ["senate-119-2-253", "senate-119-2-255"])
        v = got["senate-119-2-253"]
        self.assertEqual(v["house"], "US Senate, roll call 253")
        self.assertEqual(v["date"], "2026-09-30")
        self.assertTrue(v["tally"].startswith("Yea 53, Nay 47"))
        self.assertEqual(sum(sum(c.values()) for _p, c in v["parties"]), 100)
        self.assertIn(("the day's Congressional Record",
                       "https://www.govinfo.gov/app/details/" + PID), v["links"])
        self.assertTrue(any("Congressional Record" in n for n in v["notes"]))

    def test_nothing_is_written_to_the_store(self):
        conn = store()
        before = conn.total_changes
        self.votes(conn, day_client())
        self.assertEqual(conn.total_changes, before)

    def test_a_senator_nobody_answers_to_is_named_not_guessed(self):
        conn = store()
        conn.execute("DELETE FROM us_votes WHERE bioguide IN "
                     "(SELECT bioguide FROM us_members WHERE name='Tim Scott')")
        conn.execute("DELETE FROM us_members WHERE name='Tim Scott'")
        v = {x["key"]: x for x in self.votes(conn, day_client())}["senate-119-2-253"]
        self.assertTrue(any("left out" in n and "Scott" in n for n in v["notes"]))

    def test_the_roster_from_legislators_current(self):
        people = [{"id": {"bioguide": "X{0:06d}".format(i), "lis": "S{0:03d}".format(i)},
                   "name": {"official_full": name},
                   "terms": [{"type": "sen", "state": state,
                              "party": {"R": "Republican", "D": "Democrat",
                                        "I": "Independent"}[party]}]}
                  for i, (name, state, party) in enumerate(SENATORS)]
        people.append({"id": {"bioguide": "H000001"}, "name": {"official_full": "A Rep"},
                       "terms": [{"type": "rep", "state": "CA", "party": "Democrat"}]})
        conn = udb.roster_conn(json.dumps(people).encode("utf-8"))
        got = {v["key"]: v for v in self.votes(conn, day_client())}
        self.assertEqual(sorted(got), ["senate-119-2-253", "senate-119-2-255"])
        self.assertEqual(sum(sum(c.values()) for _p, c in got["senate-119-2-253"]["parties"]),
                         100)
        self.assertFalse(any("left out" in n for n in got["senate-119-2-253"]["notes"]))

    def test_a_short_roster_is_refused(self):
        with self.assertRaises(ValueError):
            udb.roster_conn(b"[]")


if __name__ == "__main__":
    unittest.main()
