"""Portugal's questions and speeches from earlier legislatures (23 October
2026: Chris, "backfill everyone back to 2010"). No network."""

import os
import sqlite3
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import pt_chamber  # noqa: E402
from src import history_plans  # noqa: E402


class PortugalTests(unittest.TestCase):
    def test_questions_of_an_earlier_legislature_between_since_and_until(self):
        recs = [{"Legislatura": "XII", "Sessao": "1", "Nr": "5", "DataEnvio": "2012-03-01",
                 "Assunto": "aborto"},
                {"Legislatura": "XII", "Sessao": "4", "Nr": "9", "DataEnvio": "2015-12-01",
                 "Assunto": "aborto"}]
        run = mock.Mock(term="xii", since="2011-06-20", until="2015-10-22", today="2026-10-23",
                        conn=sqlite3.connect(":memory:"), dry_run=False, taxes=[])
        with mock.patch.object(pt_chamber.pt, "fetch_dataset", return_value=recs) as fd, \
                mock.patch.object(pt_chamber.cs, "classify_question", return_value=True):
            pt_chamber.questions(run)
        self.assertEqual(fd.call_args[0][2], "XII")
        self.assertEqual(run.question.call_count, 1)

    def test_every_session_of_an_earlier_legislature(self):
        leg_page = ('<a href="/catalogo/r3/dar/01/12/01">1</a><a href="/catalogo/r3/dar/01/12/02">2</a>'
                    '<a href="/catalogo/r3/dar/01/12/03">3</a>')
        ses = lambda n: '<a href="/catalogo/r3/dar/01/12/{0:02d}/001/2012-0{0}-01">x</a>'.format(n)  # noqa: E731
        client = mock.Mock()
        client.get_text.side_effect = [leg_page, ses(1), ses(2), ses(3)]
        run = mock.Mock(term="XII", client=client)
        got = pt_chamber.issues(run)
        self.assertEqual(len(got), 3)
        self.assertIn("/dar/01/12", client.get_text.call_args_list[0][0][0])

    def test_the_plan_keeps_the_crawl_delay(self):
        p = history_plans.all_plans()[("pt", "speeches")]
        self.assertGreaterEqual(p.interval(), 20.0)


if __name__ == "__main__":
    unittest.main()
