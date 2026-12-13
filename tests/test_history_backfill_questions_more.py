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


    def test_months_cover_the_period(self):
        self.assertEqual(it_chamber.month_windows("2022-01-01", "2022-03-10"),
                         [("2022-01-01", "2022-01-31"), ("2022-02-01", "2022-02-28"),
                          ("2022-03-01", "2022-03-10")])

    def test_a_failed_month_is_a_gap_and_the_others_are_kept(self):
        # 8 December 2026: one failed query for 2022 lost the whole year.
        from src.http import FetchError
        asked = []

        def sparql(run, query, slug):
            asked.append(slug)
            if slug.endswith("2022-02-28"):
                raise FetchError("u", "it-chamber", slug, 4, "HTTP Error 503")
            return []
        run = mock.Mock(term="18", since="2022-01-01", until="2022-03-31")
        with mock.patch.object(it_chamber, "sparql", side_effect=sparql):
            it_chamber.questions(run)
        self.assertEqual(len(asked), 3)
        self.assertEqual(run.gap.call_count, 1)
        self.assertIn("2022-02-01", run.gap.call_args[0][0])
        run.read.assert_called_once()

    def test_an_endpoint_down_for_maintenance_is_asked_twice_not_twelve_times(self):
        from src.http import FetchError
        asked = []

        def sparql(run, query, slug):
            asked.append(slug)
            raise FetchError("u", "it-chamber", slug, 4, "HTTP Error 503: Service Unavailable")
        run = mock.Mock(term="18", since="2021-01-01", until="2021-12-31")
        with mock.patch.object(it_chamber, "sparql", side_effect=sparql):
            it_chamber.questions(run)
        self.assertEqual((len(asked), run.gap.call_count), (2, 2))
        self.assertIn("[source down]", run.log.call_args[0][0])
        run.read.assert_not_called()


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
