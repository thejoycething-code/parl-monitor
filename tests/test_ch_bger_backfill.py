"""Swiss Federal Court judgments from entscheidsuche.ch (16 December 2026). No network."""

import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import ch_bger_backfill as bger  # noqa: E402
from src import db  # noqa: E402

INDEX = ('<a href="CH_BGer_001_1C-2-2026_2026-01-08.json">x</a>'
         '<a href="CH_BGer_001_1C-2-2026_2026-01-08.html">x</a>'
         '<a href="CH_BGer_006_6B-691-2025_2026-04-13.html">x</a>'
         '<a href="CH_BGer_005_5A-1-2024_2024-02-01.html">x</a>')
PAGE = ("<html><body><p>Bundesgericht</p><p>Gegenstand</p><p>Schwangerschaftsabbruch, "
        "Recht auf Leben,</p><p>Beschwerde gegen den Entscheid vom 1. Mai 2025.</p>"
        "<p>Sachverhalt: A. ...</p></body></html>")
FR = "<p>Objet</p><p>Arbitraire; liberté d'expression</p><p>recours contre le jugement</p>"


class Client:
    def __init__(self):
        self.urls = []

    def get_bytes(self, url, feed, slug, archive=True):
        self.urls.append(url)
        if url == bger.BASE:
            return INDEX.encode()
        return (PAGE if "1C-2" in url else FR).encode()


class BgerTests(unittest.TestCase):
    def test_listing_keeps_the_window_and_reads_the_docket_from_the_name(self):
        self.assertEqual(bger.listing(INDEX, "2025-05-26", "2026-06-15"),
                         [("CH_BGer_006_6B-691-2025_2026-04-13.html", "6B_691/2025", "2026-04-13"),
                          ("CH_BGer_001_1C-2-2026_2026-01-08.html", "1C_2/2026", "2026-01-08")])

    def test_subject_line_in_german_and_french(self):
        self.assertEqual(bger.subject(PAGE), "Schwangerschaftsabbruch, Recht auf Leben")
        self.assertEqual(bger.subject(FR), "Arbitraire; liberté d'expression")
        self.assertIsNone(bger.subject("<p>no subject</p>"))

    def test_a_run_skips_held_dockets_and_stores_the_rest(self):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        db.init_db(conn)
        conn.execute("INSERT INTO ch_rulings (ruling_key, court, kind, case_no, date, title, url, source, "
                     "first_seen) VALUES ('ch:6B_691/2025', 'Bundesgericht', 'ruling', '6B_691/2025', "
                     "'2026-04-13', 't', 'u', 's', '2026-04-14')")
        client = Client()
        read, stored, _ours, gaps = bger.run(conn, client, "2025-05-26", "2026-06-15", "2026-12-16",
                                             log=lambda *a: None, sleep=lambda s: None)
        self.assertEqual((read, stored, gaps), (1, 1, []))
        row = conn.execute("SELECT * FROM ch_rulings WHERE ruling_key = 'ch:1C_2/2026'").fetchone()
        self.assertEqual((row["source"], row["summary"]), (bger.SOURCE, "Schwangerschaftsabbruch, Recht auf Leben"))
        self.assertFalse(any("6B-691" in u for u in client.urls))


if __name__ == "__main__":
    unittest.main()
