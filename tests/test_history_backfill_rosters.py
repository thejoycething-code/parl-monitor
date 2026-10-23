"""Rosters for the history backfill (23 October 2026: Chris, "backfill
everyone back to 2010"). No network."""

import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import nl_rollcalls as nl  # noqa: E402
from src import history_plans, nl_store  # noqa: E402


class Client:
    def __init__(self, pages):
        self.pages, self.urls = list(pages), []

    def get_json(self, url, feed, slug, timeout=None):
        self.urls.append(url)
        return self.pages.pop(0)


def seat(pid, name, fr):
    return {"Persoon_Id": pid, "Functie": "Lid", "Van": "2012-09-20T00:00:00+02:00",
            "Persoon": {"Id": pid, "Roepnaam": name, "Achternaam": name},
            "FractieZetel": {"Fractie": {"Afkorting": fr}}}


class NetherlandsPastMembersTests(unittest.TestCase):
    def test_past_members_fill_only_the_unknown(self):
        conn = sqlite3.connect(":memory:")
        nl_store.ensure_schema(conn)
        conn.execute("INSERT INTO nl_members (persoon_id, name, fractie) VALUES ('a', 'Sitting', 'VVD')")
        client = Client([{"value": [seat("a", "Old", "PvdA")], "@odata.nextLink": "next"},
                         {"value": [seat("b", "Gone", "SP")]}])
        self.assertEqual(nl.pull_past_members(conn, client, "2026-10-23", "2010-01-01"), 1)
        self.assertIn("TotEnMet%20ge%202010-01-01T00:00:00Z", client.urls[0])
        rows = dict(conn.execute("SELECT persoon_id, fractie FROM nl_members").fetchall())
        self.assertEqual(rows, {"a": "VVD", "b": "SP"})

    def test_roster_plans(self):
        plans = history_plans.all_plans()
        self.assertEqual(plans[("nl", "members")].status, "ready")
        for cc in ("uk", "at", "ca", "cl", "gt"):
            self.assertNotEqual(plans[(cc, "members")].status, "needs-code", cc)


if __name__ == "__main__":
    unittest.main()
