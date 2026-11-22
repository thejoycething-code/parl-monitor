"""The House of Commons refuses the Mini (16 November 2026): the division
list's new address, and the daily Canada reader's openparliament.ca fallback."""

import json
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest
from urllib.parse import parse_qsl, urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import country_vote_brief as cvb  # noqa: E402
from src import db  # noqa: E402
from src import vote_brief_sources as vs  # noqa: E402
from src.http import FetchError  # noqa: E402
import ca_rollcalls as car  # noqa: E402

TODAY = "2026-11-17"
MAID = "3rd reading of Bill C-218, An Act to amend the Criminal Code (medical assistance in dying)"


def api_vote(number, date, subject, bill=None, yeas=2, nays=1):
    return {"number": number, "session": "45-1", "date": date,
            "description": {"en": subject, "fr": "x"}, "result": "Passed",
            "yea_total": yeas, "nay_total": nays, "paired_total": 0,
            "bill_url": "/bills/45-1/{0}/".format(bill) if bill else None}


def ballot(slug, vote, ship):
    return {"ballot": vote, "politician_url": "/politicians/{0}/".format(slug),
            "politician_membership_url": "/politicians/memberships/{0}/".format(ship)}


class Refusing:
    """The House answers 403; openparliament.ca's API answers from `routes`."""

    def __init__(self, routes):
        self.routes, self.urls = routes, []

    def get_text(self, url, feed, slug, **kw):
        self.urls.append(url)
        raise FetchError(url, feed, slug, 1, Exception("HTTP Error 403: Forbidden"))

    def get_json(self, url, feed, slug, archive=True):
        self.urls.append(url)
        parts = urlsplit(url)
        assert parts.netloc == "api.openparliament.ca", url
        q = dict(parse_qsl(parts.query))
        assert q.pop("version") == "v1"
        return self.routes[(parts.path, q.get("vote") or q.get("date__gte"))]


class DivisionsUrl(unittest.TestCase):
    def test_current_session_reads_the_bare_export(self):
        self.assertEqual(car.divisions_url(car.CURRENT_SESSION),
                         "https://www.ourcommons.ca/Members/en/votes/xml")
        self.assertNotIn("parlSession", car.divisions_url(car.CURRENT_SESSION))

    def test_an_earlier_session_keeps_its_query(self):
        self.assertTrue(car.divisions_url("44-1").endswith("?parlSession=44-1"))


class DailyFallback(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.conn = db.init_db(db.connect(os.path.join(self.dir, "scratch.db")))
        self.conn.row_factory = None
        self.parents = os.path.join(self.dir, "ledger")
        os.makedirs(self.parents)
        with open(os.path.join(self.parents, "ca-parents.json"), "w") as fh:
            json.dump({"politicians": {
                "ann-a": ["101", "Liberal", {"/politicians/memberships/1/": "Liberal"}],
                "bob-b": ["102", "Conservative", {}],
                "cy-c": ["103", "Conservative", {"/politicians/memberships/3/": "Bloc Québécois"}]}},
                fh)

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_a_refused_house_is_read_from_openparliament(self):
        client = Refusing({
            ("/votes/", "2026-11-14"): {"objects": [
                api_vote(201, "2026-11-16", MAID, "C-218"),
                api_vote(200, "2026-11-13", "Opposition motion (diesel)")],
                "pagination": {"next_url": None}},
            ("/votes/ballots/", "/votes/45-1/201/"): {"objects": [
                ballot("ann-a", "Yes", 1), ballot("bob-b", "Yes", 2), ballot("cy-c", "No", 3),
                {"ballot": "Didn't vote", "politician_url": "/politicians/dee-d/"}],
                "pagination": {"next_url": None}},
        })
        n = vs.CA.collect(self.conn, client, "2026-11-14", TODAY, log=lambda *a: None,
                          parents_dir=self.parents)
        self.assertEqual(n, 1)                                  # the 13 November one is older
        self.assertTrue(client.urls[0].startswith("https://www.ourcommons.ca/"))
        row = self.conn.execute("SELECT division_key, source, yeas FROM ca_divisions").fetchall()
        self.assertEqual(row, [("commons-45-1-201", "openparliament", 2)])
        self.conn.row_factory = sqlite3.Row
        want = {it["key"] for it, _r in cvb.candidates(self.conn, "ca", "2026-11-14", TODAY)
                if cvb.awaiting_positions(it)}
        self.conn.row_factory = None
        self.assertEqual(want, {"commons-45-1-201"})
        self.assertEqual(vs.CA.positions(self.conn, client, TODAY, log=lambda *a: None, keys=want), 1)
        votes = dict(((pid, (pos, party)) for pid, pos, party in self.conn.execute(
            "SELECT person_id, position, party FROM ca_votes")))
        self.assertEqual(votes, {"101": ("Yea", "Liberal"), "102": ("Yea", "Conservative"),
                                 "103": ("Nay", "Bloc Québécois")})   # party at the vote
        self.assertFalse(any("/politicians/" in u and "ballots" not in u for u in client.urls))
        self.assertEqual(sum("ourcommons" in u for u in client.urls), 1)   # never asked again

    def test_without_the_weeklys_map_positions_wait(self):
        os.remove(os.path.join(self.parents, "ca-parents.json"))
        client = Refusing({("/votes/", "2026-11-14"): {"objects": [
            api_vote(201, "2026-11-16", MAID, "C-218")], "pagination": {}}})
        self.assertEqual(vs.CA.collect(self.conn, client, "2026-11-14", TODAY, log=lambda *a: None,
                                       parents_dir=self.parents), 1)
        self.assertEqual(vs.CA.positions(self.conn, client, TODAY, log=lambda *a: None,
                                         keys={"commons-45-1-201"}), 0)
        self.assertFalse(any("ballots" in u or "/politicians/" in u for u in client.urls))

    def test_any_other_failure_is_not_worked_around(self):
        class Down(Refusing):
            def get_text(self, url, feed, slug, **kw):
                raise FetchError(url, feed, slug, 3, Exception("HTTP Error 500: Internal Server Error"))
        with self.assertRaises(FetchError):
            vs.CA.collect(self.conn, Down({}), "2026-11-14", TODAY, log=lambda *a: None,
                          parents_dir=self.parents)

    def test_the_weekly_exports_the_politicians_the_daily_seeds(self):
        self.conn.execute("INSERT INTO ca_openparl_politicians (slug, person_id, party, memberships) "
                          "VALUES ('ann-a', '101', 'Liberal', '{\"/m/1/\": \"Liberal\"}')")
        self.conn.execute("INSERT INTO ca_openparl_politicians (slug, person_id) VALUES ('x', NULL)")
        got = vs.CA.export(self.conn)
        self.assertEqual(got, {"politicians": {"ann-a": ["101", "Liberal", {"/m/1/": "Liberal"}]}})
        other = db.init_db(db.connect(os.path.join(self.dir, "other.db")))
        self.assertEqual(vs.CA.seed(other, got, TODAY), 1)
        self.assertEqual([tuple(r) for r in other.execute("SELECT person_id, party FROM ca_openparl_politicians")],
                         [("101", "Liberal")])
        other.close()


if __name__ == "__main__":
    unittest.main()
