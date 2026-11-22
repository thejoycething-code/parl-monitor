"""tools/eu_meps_enrich.py: a group-less MEP is checked, not chased (22 November 2026).

533 MEPs of an earlier term joined eu_meps on 14 November; with no current
group they were re-fetched every week, ~25 minutes, and the EU weekly passed
its 75-minute limit two Saturdays running.
"""

import datetime
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, ROOT)

import eu_meps_enrich as enr  # noqa: E402


class FakeClient:
    """Former MEPs (no current group) and one sitting MEP, 'sit'."""

    def __init__(self):
        self.asked = []

    def get_json(self, url, feed, slug, archive=False):
        self.asked.append(slug)
        if slug == "ORG1":
            return {"data": [{"prefLabel": {"en": "Group One"}}]}
        if slug == "sit":
            return {"data": [{"citizenship": "x/IRL", "hasEmail": "mailto:a@b",
                              "hasMembership": [{"membershipClassification": "x/EU_POLITICAL_GROUP",
                                                 "organization": "org/ORG1", "memberDuring": {}}]}]}
        return {"data": [{"citizenship": "x/FRA", "hasMembership": []}]}


class EnrichTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("CREATE TABLE eu_meps (person_id TEXT PRIMARY KEY, name TEXT, "
                          "first_seen TEXT NOT NULL, last_seen TEXT NOT NULL)")
        for pid in ["sit"] + ["old{0:03d}".format(i) for i in range(150)]:
            self.conn.execute("INSERT INTO eu_meps VALUES (?, ?, '2026-11-14', '2026-11-16')",
                              (pid, pid))

    def run_once(self, today, limit=enr.RUN_CAP):
        client = FakeClient()
        enr.enrich(self.conn, client, throttle=0, log=lambda *_: None, limit=limit, today=today)
        return [s for s in client.asked if s != "ORG1"]

    def test_one_run_is_capped(self):
        self.assertEqual(len(self.run_once("2026-11-28")), enr.RUN_CAP)

    def test_a_checked_former_mep_is_not_asked_again_within_the_interval(self):
        first = self.run_once("2026-11-28", limit=None)
        self.assertEqual(len(first), 151)
        self.assertEqual(self.run_once("2026-12-05", limit=None), [])
        self.assertEqual(self.conn.execute(
            "SELECT group_label FROM eu_meps WHERE person_id='sit'").fetchone()[0], "Group One")

    def test_never_checked_come_first_then_the_oldest_check(self):
        self.run_once("2026-11-28", limit=None)
        self.conn.execute("INSERT INTO eu_meps (person_id, name, first_seen, last_seen) "
                          "VALUES ('new', 'new', '2026-12-30', '2026-12-30')")
        stale = (datetime.date(2026, 12, 30) - datetime.timedelta(days=enr.RECHECK_DAYS + 1)).isoformat()
        self.conn.execute("UPDATE eu_meps SET enriched_on=? WHERE person_id='old149'", (stale,))
        asked = self.run_once("2026-12-30", limit=2)
        self.assertEqual(asked, ["new", "old149"])

    def test_a_group_less_mep_is_asked_again_after_the_interval(self):
        self.run_once("2026-11-28", limit=None)
        later = (datetime.date(2026, 11, 28) + datetime.timedelta(days=enr.RECHECK_DAYS)).isoformat()
        self.assertEqual(len(self.run_once(later, limit=None)), 150)


if __name__ == "__main__":
    unittest.main()
