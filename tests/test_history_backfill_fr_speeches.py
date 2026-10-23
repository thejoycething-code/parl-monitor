"""France's comptes rendus of earlier legislatures (23 October 2026: Chris,
"backfill everyone back to 2010"). No network."""

import os
import sqlite3
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import fr_chamber as fc  # noqa: E402


class FranceSpeechesTests(unittest.TestCase):
    def test_ids_carry_the_legislature(self):
        self.assertEqual(fc.uid("S2018O1", 100, 15), "CRSANR5L15S2018O1N100")
        self.assertEqual(fc.uid("S2027O1", 3), "CRSANR5L{0}S2027O1N003".format(fc.LEG))

    def test_fetch_asks_the_terms_compte_rendu(self):
        client = mock.Mock()
        client.get_bytes.return_value = b"<x/>"
        run = mock.Mock(term="15", client=client)
        fc.fetch(run, "S2018O1", 100)
        self.assertTrue(client.get_bytes.call_args[0][0].endswith("CRSANR5L15S2018O1N100.xml"))

    def test_the_walk_cap_is_said(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE fr_record_reads (doc_id TEXT, status TEXT)")
        logs = []
        run = mock.Mock(term="15", since="2018-01-01", until="2018-01-31", today="2026-10-23",
                        conn=conn, dry_run=True, log=logs.append)
        run.out_of_time.return_value = False
        with mock.patch.object(fc, "groups", return_value={}), \
                mock.patch.object(fc, "first_after", return_value=1), \
                mock.patch.object(fc, "fetch", return_value=b"<x/>"), \
                mock.patch.object(fc, "parse_sitting", return_value=("2018-01-10", [])):
            fc.speeches(run)
        self.assertTrue(any("the rest next run" in l for l in logs))


if __name__ == "__main__":
    unittest.main()
