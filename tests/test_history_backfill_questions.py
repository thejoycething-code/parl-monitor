"""Question collectors taught earlier terms for the history backfill (23
October 2026: Chris, "backfill everyone back to 2010"). No network."""

import os
import sqlite3
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import pl_chamber  # noqa: E402
from src import pq_answers_pl  # noqa: E402


class Client:
    def __init__(self, pages):
        self.pages, self.urls = list(pages), []

    def get_json(self, url, feed, slug, timeout=None, archive=True):
        self.urls.append(url)
        return self.pages.pop(0) if self.pages else []


class PolandTests(unittest.TestCase):
    def test_an_earlier_term_is_listed_and_keyed_by_its_number(self):
        recs = [{"num": 5, "receiptDate": "2019-01-10", "title": "aborcja", "from": ["1"],
                 "to": ["minister"], "replies": [], "links": []},
                {"num": 4, "receiptDate": "2015-11-10", "title": "x"}]
        client = Client([recs, []])
        run = mock.Mock(term="8", since="2015-11-11", today="2026-10-23", client=client,
                        taxes=[], conn=sqlite3.connect(":memory:"))
        run.out_of_time.return_value = False
        with mock.patch.object(pl_chamber.cs, "classify_question", return_value=True):
            pl_chamber.questions(run)
        self.assertIn("/term8/interpellations?", client.urls[0])
        q = run.question.call_args_list[0][0][0]
        self.assertEqual(q["question_id"], "I 8/5")
        self.assertEqual(run.question.call_count, 1)          # the 2015-11-10 one is before
        self.assertTrue(run.read.call_args_list[0][0][0].startswith("interpellations:t8:"))

    def test_the_answer_reader_reads_terms_7_to_10(self):
        reader = pq_answers_pl.make_reader(mock.Mock())
        got = reader.fetch({"key": "I 6/12", "date": "2010-01-01", "title": "t", "url": None})
        self.assertEqual(got.status, "unreadable")
        self.assertIn("terms 7-10", got.reason)
        client = mock.Mock()
        client.get_json.return_value = {}
        reader = pq_answers_pl.make_reader(client)
        reader.fetch({"key": "Z 8/77", "date": "2017-01-01", "title": "t", "url": None})
        self.assertIn("/term8/writtenQuestions/77", client.get_json.call_args[0][0])


class EuQuestionsTests(unittest.TestCase):
    def test_a_past_year_is_listed(self):
        import eu_pqs
        client = Client([{"data": []}])
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE eu_pqs (identifier TEXT PRIMARY KEY)")
        with mock.patch.object(eu_pqs.filt, "load_taxonomy"), \
                mock.patch.object(eu_pqs.filt, "load_watchlist"):
            self.assertEqual(eu_pqs.pull(conn, client, "2026-10-23", year=2021), (0, 0, 0))
        self.assertIn("year=2021", client.urls[0])


if __name__ == "__main__":
    unittest.main()
