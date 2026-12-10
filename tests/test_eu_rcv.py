"""EU 9th-term roll calls from the minutes' RCV annex (tools/eu_rcv.py).

Fixtures: the annex record of 5 July 2022 and its English XML cut to its
first two roll calls (the Digital Services Act provisional agreement, Am 564,
which matches area 7, and the next vote)."""

import gzip
import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, filter as filt  # noqa: E402
from src.http import FetchError  # noqa: E402
import eu_rcv  # noqa: E402

FX = os.path.join(ROOT, "tests", "fixtures", "eu")
TAX = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
WL = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))


def fx(name):
    with gzip.open(os.path.join(FX, name), "rb") as fh:
        return fh.read()


RECORD = json.loads(fx("rcv-record-2022-07-05.json.gz"))
XML = fx("rcv-2022-07-05-en.xml.gz")


class Client:
    def __init__(self, missing=()):
        self.asked, self.missing = [], set(missing)

    def get_json(self, url, feed, slug, **kw):
        self.asked.append(url)
        if any(d in url for d in self.missing):
            raise FetchError(url, feed, slug, 1, "HTTP Error 404: Not Found")
        return RECORD

    def get_bytes(self, url, feed, slug, **kw):
        self.asked.append(url)
        assert "www.europarl" not in url, "the doceo host is never asked"
        return XML


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    return conn


class ParseTests(unittest.TestCase):
    def test_the_english_xml_is_found_on_the_open_data_host(self):
        url = eu_rcv.english_xml(RECORD)
        self.assertTrue(url.startswith("https://data.europarl.europa.eu/distribution/"), url)
        self.assertTrue(url.endswith("_en.xml"), url)

    def test_each_roll_call_has_its_label_tallies_and_members(self):
        votes = eu_rcv.parse_rcv(XML)
        self.assertEqual(len(votes), 2)
        dsa = votes[0]
        self.assertEqual(dsa["identifier"], "146649")
        self.assertTrue(dsa["label"].startswith("Digital Services Act - A9-0356/2021"))
        self.assertEqual(dsa["counts"], {"favor": 539, "against": 54, "abstention": 30})
        for pos, n in dsa["counts"].items():
            self.assertEqual(len(dsa["members"][pos]), n, pos)
        self.assertIn("197478", dsa["members"]["favor"])       # Berg (ECR), by PersId


class PullTests(unittest.TestCase):
    def test_only_our_ground_is_stored_with_every_position(self):
        conn = store()
        read, seen, stored, positions, gaps, done = eu_rcv.pull(
            conn, Client(), ["2022-07-05"], "2026-12-10", tax=TAX, wl=WL, log=lambda *a: None)
        self.assertEqual((read, seen, gaps, done), (1, 2, 0, True))
        rows = conn.execute("SELECT vote_id, sitting_id, favor, against, abstention, outcome "
                            "FROM eu_divisions").fetchall()
        self.assertIn(("RCV-9-2022-07-05-146649", "MTG-PL-2022-07-05", 539, 54, 30, None), rows)
        self.assertEqual(len(rows), stored)
        n = conn.execute("SELECT COUNT(*) FROM eu_votes WHERE vote_id='RCV-9-2022-07-05-146649'"
                         ).fetchone()[0]
        self.assertEqual(n, 623)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM eu_votes").fetchone()[0], positions)

    def test_a_sitting_with_no_annex_and_a_sitting_already_held_are_skipped(self):
        conn = store()
        conn.execute("INSERT INTO eu_divisions (vote_id, sitting_id, date, first_seen, last_seen) "
                     "VALUES ('MTG-PL-2024-01-16-DEC-1', 'MTG-PL-2024-01-16', '2024-01-16', 'x', 'x')")
        client = Client(missing={"2019-07-03"})
        read, seen, stored, positions, gaps, done = eu_rcv.pull(
            conn, client, ["2019-07-03", "2024-01-16"], "2026-12-10", tax=TAX, wl=WL,
            log=lambda *a: None)
        self.assertEqual((read, gaps, done), (0, 0, True))
        self.assertFalse(any("2024-01-16" in u for u in client.asked))


if __name__ == "__main__":
    unittest.main()
