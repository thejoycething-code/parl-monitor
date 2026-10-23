"""Italian and Slovak questions from earlier terms for the history backfill
(23 October 2026: Chris, "backfill everyone back to 2010"). No network."""

import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import it_chamber  # noqa: E402
from src import pq_answers_sk  # noqa: E402


class ItalyTests(unittest.TestCase):
    def test_a_past_legislatures_year(self):
        q = it_chamber.q_questions("2014-01-01", 17, "2014-12-31")
        self.assertIn("repubblica_17>", q)
        self.assertNotIn("repubblica_19>", q)
        self.assertIn('FILTER(?date <= "2014123199")', q)
        self.assertEqual(it_chamber.q_questions("2026-01-01"),
                         it_chamber.q_questions("2026-01-01", it_chamber.LEG))
        self.assertNotIn("?date <=", it_chamber.q_questions("2026-01-01"))


class SlovakiaTests(unittest.TestCase):
    def test_records_are_read_for_the_rows_own_term(self):
        client = mock.Mock()
        client.get_json.return_value = [{"id": 7, "questionerPersonKey": "k"}]
        reader = pq_answers_sk.make_reader(client)
        self.assertEqual(list(reader.records(6)), [7])
        self.assertIn("termNr=6", client.get_json.call_args[0][0])
        reader.records(6)
        self.assertEqual(client.get_json.call_count, 1)        # cached per term


if __name__ == "__main__":
    unittest.main()
