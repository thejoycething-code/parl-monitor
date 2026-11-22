"""The Netherlands' bills a year at a time (23 October 2026: Chris,
"backfill everyone back to 2010"). No network."""

import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import nl_rollcalls as nl  # noqa: E402
from src import nl_store  # noqa: E402


class Client:
    def __init__(self, pages):
        self.pages, self.urls = list(pages), []

    def get_json(self, url, feed, slug):
        self.urls.append(url)
        return self.pages.pop(0)


class NetherlandsBillsTests(unittest.TestCase):
    def test_a_year_of_bills_is_stored_in_nl_zaken(self):
        conn = sqlite3.connect(":memory:")
        nl_store.ensure_schema(conn)
        client = Client([{"value": [{"Nummer": "2012Z00001", "Id": "a", "Soort": "Wetgeving",
                                     "Titel": "Wijziging van de Wet afbreking zwangerschap",
                                     "GestartOp": "2012-02-01T00:00:00+01:00",
                                     "Kamerstukdossier": [{"Nummer": 33000, "Titel": "Abortus"}]}],
                          "@odata.nextLink": "next"},
                         {"value": [{"Nummer": "2012Z00002", "Id": "b", "Soort": "Wetgeving",
                                     "Titel": "Wegenwet", "GestartOp": "2012-03-01T00:00:00+01:00"}]}])
        tax = nl.load_taxonomy(log=lambda *a: None)
        read, ours, gaps = nl.pull_bills(conn, client, "2026-10-23", 2012, tax)
        self.assertEqual((read, gaps), (2, 0))
        self.assertIn("Soort%20eq%20'Wetgeving'", client.urls[0])
        self.assertIn("GestartOp%20le%202012-12-31T23:59:59Z", client.urls[0])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM nl_zaken").fetchone()[0], 2)


if __name__ == "__main__":
    unittest.main()
