"""Swiss leading decisions (BGE) from entscheidsuche.ch (15 December 2026). No network."""

import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import ch_bge_backfill as bge  # noqa: E402
from src import db  # noqa: E402

INDEX = ('<a href="CH_BGE_001_BGE-145-I-318_2019-05-20.json">x</a>'
         '<a href="CH_BGE_001_BGE-145-I-318_2019-05-20.html">x</a>'
         '<a href="CH_BGE_012_20191210-35201-18_2019-12-10.json">x</a>'
         '<a href="CH_BGE_001_BGE-150-I-1_2025-06-01.json">x</a>')
RECORD = {"Datum": "2019-05-20", "Num": ["BGE 145 I 318", "1B_146/2019"],
          "Abstract": [{"Sprachen": ["fr"], "Text": "Regeste\n<br>Art. 8 CEDH; avortement."},
                       {"Sprachen": ["de"], "Text": "Regeste\n<br>Art. 10 Abs. 2 BV; Schwangerschaftsabbruch "
                                                    "und Recht auf Leben des Kindes."}]}


class Client:
    def __init__(self):
        self.urls = []

    def get_bytes(self, url, feed, slug, archive=True):
        self.urls.append(url)
        if url == bge.BASE:
            return INDEX.encode()
        return json.dumps(RECORD).encode()


class BgeTests(unittest.TestCase):
    def test_listing_keeps_the_window_and_leaves_out_the_echr_series(self):
        self.assertEqual(bge.listing(INDEX, "2010-01-01", "2025-05-25"),
                         [("CH_BGE_001_BGE-145-I-318_2019-05-20.json", "2019-05-20")])

    def test_a_record_becomes_a_row_under_its_docket_with_the_german_regeste(self):
        row = bge.row_of(RECORD, "CH_BGE_001_BGE-145-I-318_2019-05-20.json")
        self.assertEqual(row["ruling_key"], "ch:1B_146/2019")
        self.assertEqual(row["date"], "2019-05-20")
        self.assertTrue(row["title"].startswith("BGE 145 I 318: Art. 10 Abs. 2 BV"))
        self.assertTrue(row["summary"].startswith("Art. 10"))
        self.assertTrue(row["url"].endswith("CH_BGE_001_BGE-145-I-318_2019-05-20.html"))
        self.assertIsNone(bge.row_of({"Datum": "2019-01-01", "Num": ["x"]}, "f.json"))

    def test_a_run_stores_once_and_a_rerun_skips_what_it_holds(self):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        db.init_db(conn)
        client = Client()
        read, stored, _ours, gaps = bge.run(conn, client, "2010-01-01", "2025-05-25", "2026-12-15",
                                            log=lambda *a: None, sleep=lambda s: None)
        self.assertEqual((read, stored, gaps), (1, 1, []))
        row = conn.execute("SELECT * FROM ch_rulings").fetchone()
        self.assertEqual((row["source"], row["first_seen"]), (bge.SOURCE, "2026-12-15"))
        client.urls.clear()
        read, stored, _ours, _gaps = bge.run(conn, client, "2010-01-01", "2025-05-25", "2026-12-16",
                                             log=lambda *a: None, sleep=lambda s: None)
        self.assertEqual((read, stored, client.urls), (0, 0, [bge.BASE]))


if __name__ == "__main__":
    unittest.main()
