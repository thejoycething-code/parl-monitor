"""EU, Spain and Australia taught earlier terms for the history backfill (23
October 2026: Chris, "backfill everyone back to 2010"). No network."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import au_rollcalls as au  # noqa: E402
import es_rollcalls as es  # noqa: E402
import eu_rollcalls as eu  # noqa: E402


class Client:
    def __init__(self, reply):
        self.reply, self.urls = reply, []

    def get_json(self, url, feed, slug, archive=True):
        self.urls.append(url)
        return self.reply


class EuTests(unittest.TestCase):
    def test_the_sitting_year_has_a_period(self):
        from src import history_plans as hp
        plan = [p for p in hp.VOTES if p.cc == "eu" and p.kind == "votes"][0]
        labels = {p.label: p for p in plan.periods}
        this_year = hp.TODAY[:4]
        self.assertIn(this_year, labels)
        self.assertEqual(labels[this_year].end, "")
        self.assertIn(str(int(this_year) - 1), labels)

    def test_a_years_term_and_roster(self):
        self.assertEqual((eu.term_of(2019), eu.term_of(2023), eu.term_of(2024), eu.term_of(2026)),
                         (9, 9, 10, 10))
        c = Client({"data": []})
        import sqlite3
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE eu_meps (person_id TEXT PRIMARY KEY, name TEXT, "
                     "first_seen TEXT, last_seen TEXT)")
        eu.refresh_roster(conn, c, "2026-10-23", term=9)
        self.assertIn("parliamentary-term=9&", c.urls[0])

    def test_a_years_sittings_to_today(self):
        c = Client({"data": [{"activity_id": "b", "activity_date": "2021-03-10"},
                             {"activity_id": "a", "activity_date": "2021-01-18"},
                             {"activity_id": "c", "activity_date": None}]})
        self.assertEqual(eu.year_sittings(c, 2021, "2026-10-23"),
                         [("a", "2021-01-18"), ("b", "2021-03-10")])
        self.assertIn("year=2021", c.urls[0])


class SpainTests(unittest.TestCase):
    def test_numerals_from_the_ix(self):
        self.assertEqual([es.roman(n) for n in (9, 10, 13, 15)], ["IX", "X", "XIII", "XV"])


class AustraliaTests(unittest.TestCase):
    def test_parliaments_back_to_2008(self):
        self.assertEqual([au.parliament_of(d) for d in ("2010-01-15", "2011-03-01", "2014-06-01",
                                                         "2018-02-01", "2020-02-01")],
                         [42, 43, 44, 45, 46])
        self.assertIsNone(au.parliament_of("2010-08-15"))   # the 2010 election gap


if __name__ == "__main__":
    unittest.main()


class HungaryTests(unittest.TestCase):
    def test_a_terms_days_stay_inside_it(self):
        import sqlite3
        import hu_rollcalls as hu
        from src import hu_store
        self.assertEqual(hu.term_span(39), ("2010-05-14", "2014-05-05"))
        self.assertEqual(hu.term_span(43), (hu.TERM_START, None))
        conn = sqlite3.connect(":memory:")
        hu_store.ensure_schema(conn)
        sittings = [{"date": d} for d in ("2010-05-10", "2010-05-14", "2013-06-01", "2014-05-06")]
        start, end = hu.term_span(39)
        self.assertEqual(hu.days_to_read(conn, "2026-10-23", None, sittings, start, end),
                         ["2010-05-14", "2013-06-01"])


class BelgiumTests(unittest.TestCase):
    def test_an_earlier_legislatures_list(self):
        import be_rollcalls as be
        self.assertEqual(be.cri_list(be.CURRENT_LEGISLATURE), be.CRI_LIST)
        self.assertTrue(be.cri_list(53).endswith("&legislat=53"))
