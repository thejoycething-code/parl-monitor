"""backfill_wrans_twfy.fill_from_wikidata: Parliament ids for MPs parlparse leaves without one."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import backfill_wrans_twfy as bw  # noqa: E402

PEOPLE = {
    "persons": [
        {"id": "p/1", "identifiers": [{"scheme": "datadotparl_id", "identifier": "7"}]},
        {"id": "p/2", "identifiers": [{"scheme": "wikidata", "identifier": "Q773876"}]},
        {"id": "p/3", "identifiers": [{"scheme": "wikidata", "identifier": "Q9"}]},
        {"id": "p/4", "identifiers": [{"scheme": "wikidata", "identifier": "Q5"}]},
    ],
    "memberships": [
        {"id": "m/1", "person_id": "p/1", "start_date": "2005-05-05", "end_date": "2015-03-30"},
        {"id": "m/2", "person_id": "p/2", "start_date": "2005-05-05", "end_date": "2010-04-12"},
        {"id": "m/3", "person_id": "p/3", "start_date": "1997-05-01", "end_date": "2001-05-14"},
        {"id": "m/4", "person_id": "p/4", "start_date": "2005-05-05", "end_date": "2010-04-12"},
    ],
}


class FakeClient:
    def __init__(self):
        self.urls = []

    def get_json(self, url, feed, slug, timeout=None, archive=True):
        self.urls.append(url)
        claim = lambda v: {"mainsnak": {"datavalue": {"value": v}}}  # noqa: E731
        return {"entities": {"Q773876": {"claims": {"P10428": [claim("96")]}},
                             "Q5": {"claims": {"P10428": [claim("1"), claim("2")]}}}}


class WikidataFillTests(unittest.TestCase):
    def test_fills_only_people_who_sat_and_lack_an_id(self):
        ids = bw.people_map(PEOPLE)
        self.assertEqual(bw.missing_wikidata(PEOPLE, ids, "2010-01-01", "2013-12-31"),
                         {"p/2": "Q773876", "p/4": "Q5"})

    def test_fill(self):
        ids, client = bw.people_map(PEOPLE), FakeClient()
        self.assertEqual(bw.fill_from_wikidata(client, PEOPLE, ids, "2010-01-01", "2013-12-31"), [])
        self.assertEqual(ids["m/2"], 96)
        self.assertEqual(ids["p/2"], 96)
        self.assertNotIn("m/4", ids)  # two values: a gap, never a guess
        self.assertNotIn("m/3", ids)
        self.assertEqual(len(client.urls), 1)


if __name__ == "__main__":
    unittest.main()
