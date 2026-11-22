"""The House of Commons from openparliament.ca (tools/ca_openparliament.py). No network.

22 October 2026: Chris, openparliament.ca fallback while the House refuses us.

The fixtures in tests/fixtures/ca_openparliament/ are api.openparliament.ca's
v1 JSON shapes CONSTRUCTED from its published source (michaelmulley/
openparliament: CurrentMPView, Politician.to_api_dict, VoteQuestion.to_api_dict,
MemberVote.to_api_dict, Document.to_api_dict, Statement.to_api_dict and the
APIPaginator), not captured: api.openparliament.ca/robots.txt disallowed
every agent on 22 October 2026, so no request was made to the API. Names and
numbers are invented.
"""

import importlib.util
import json
import os
import sys
import tempfile
import unittest
from unittest import mock
from urllib.parse import parse_qsl, urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import ca_store, db, robots_guard  # noqa: E402
from src.http import DEFAULT_CONTACT, BREAKER_ENV, FetchError, RobotsRefused  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "ca_openparliament")
TODAY = "2026-10-22"


def _load():
    spec = importlib.util.spec_from_file_location(
        "ca_openparliament", os.path.join(ROOT, "tools", "ca_openparliament.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


op = _load()


def fixture(name):
    with open(os.path.join(FIX, name + ".json"), encoding="utf-8") as fh:
        return json.load(fh)


ROUTES = {
    ("/politicians/", (("limit", "500"),)): "politicians",
    ("/politicians/cy-cole/", ()): "politician-cy-cole",
    ("/politicians/dee-dunn/", ()): "politician-dee-dunn",
    ("/votes/", (("limit", "500"), ("number__gt", "178"), ("session", "45-1"))): "votes-p1",
    ("/votes/", (("limit", "1"), ("number__gt", "178"), ("offset", "1"), ("session", "45-1"))): "votes-p2",
    ("/votes/ballots/", (("limit", "500"), ("vote", "/votes/45-1/179/"))): "ballots-179",
    ("/debates/", (("date__gt", "2026-10-09"), ("limit", "100"), ("session", "45-1"))): "debates",
    ("/speeches/", (("document", "/debates/2026/10/20/"), ("limit", "500"))): "speeches-150",
    ("/speeches/", (("document", "/debates/2026/10/21/"), ("limit", "500"))): "speeches-151",
}


class FakeClient:
    """Answers only api.openparliament.ca, from the fixtures; fails the test on
    any other host (the House above all) and on a missing version=v1."""

    def __init__(self, test):
        self.test, self.urls = test, []

    def get_json(self, url, feed, slug, archive=True):
        self.urls.append(url)
        parts = urlsplit(url)
        self.test.assertEqual(parts.netloc, "api.openparliament.ca", url)
        self.test.assertFalse(parts.path.startswith("/search"), url)
        query = dict(parse_qsl(parts.query))
        self.test.assertEqual(query.pop("version", None), "v1", url)
        self.test.assertEqual(feed, op.FEED)
        key = (parts.path, tuple(sorted(query.items())))
        self.test.assertIn(key, ROUTES, url)
        return fixture(ROUTES[key])


def store():
    conn = ca_store.ensure_schema(db.init_db(db.connect(":memory:")))
    conn.row_factory = None         # plain tuples for the assertions
    conn.executemany(
        "INSERT INTO ca_members (person_id, name, party, constituency, province, as_of, sitting) "
        "VALUES (?,?,?,?,?,?,1)",
        [("1001", "Ana Ames", "Conservative", "Edmonton—North", "Alberta", "2025-04-28"),
         ("1002", "Bea Bell", "Bloc Québécois", "Montmorency—Charlevoix", "Quebec", "2025-04-28")])
    conn.execute("INSERT INTO ca_divisions (division_key, chamber, parliament, session, number, date, "
                 "positions_fetched) VALUES ('commons-45-1-178','commons',45,1,178,'2026-10-08T15:15:00',1)")
    conn.execute("INSERT INTO ca_sittings (sitting_key, parliament, session, number, date) "
                 "VALUES ('45-1-149',45,1,149,'2026-10-09')")
    conn.commit()
    return conn


class ApiTermsTests(unittest.TestCase):

    def test_every_url_asks_for_version_v1_on_the_api_host(self):
        url = op.api_url("/votes/", {"session": "45-1", "limit": 500})
        self.assertTrue(url.startswith("https://api.openparliament.ca/votes/?"))
        self.assertIn("version=v1", url)
        self.assertIn("version=v1", op.api_url("/votes/?offset=20&session=45-1"))

    def test_search_and_other_hosts_are_refused(self):
        with self.assertRaises(ValueError):
            op.api_url("/search/", {"q": "MAID"})
        with self.assertRaises(ValueError):
            op.api_url("https://www.ourcommons.ca/members/en/search/xml")

    def test_the_shared_client_paced_and_guarded(self):
        with tempfile.TemporaryDirectory() as tmp:
            client = op.make_client(raw_dir=tmp, log=lambda *_: None)
        self.assertIsInstance(client, robots_guard.GuardedClient)
        # The shared User-Agent, as it is: the project's contact (Chris, 22 October 2026).
        self.assertIn(DEFAULT_CONTACT, client.user_agent)
        self.assertEqual(client._ua_for("https://api.openparliament.ca/votes/"), client.user_agent)
        self.assertGreaterEqual(client.host_throttle("api.openparliament.ca"), 1.0)
        # A documented API by Chris's decision (22 October 2026); the main
        # site, whose robots.txt disallows /search, is not.
        self.assertTrue(robots_guard.is_documented_api("https://api.openparliament.ca/votes/"))
        self.assertFalse(robots_guard.is_documented_api("https://openparliament.ca/search/?q=x"))

    def test_pagination_follows_next_url(self):
        fake = FakeClient(self)
        rows = op.paged(fake, "/votes/", {"session": "45-1", "number__gt": 178, "limit": 500}, "v")
        self.assertEqual([r["number"] for r in rows], [180, 179])
        self.assertEqual(len(fake.urls), 2)


class TriggerTests(unittest.TestCase):

    def test_a_house_refusal_today_triggers(self):
        conn = store()
        db.record_gaps(conn, "ca-rollcalls", [
            "division list 45-1: fetch failed after 1 attempt(s) for ca-rollcalls/divisions-45-1: "
            "https://www.ourcommons.ca/members/en/votes/xml?parlSession=45-1 (HTTP Error 403: Forbidden)"],
            edition=TODAY)
        self.assertTrue(op.house_refused(conn, TODAY, ("ca-rollcalls",)))
        self.assertFalse(op.house_refused(conn, TODAY, ("ca-hansard",)))
        self.assertFalse(op.house_refused(conn, "2026-10-29", ("ca-rollcalls",)))

    def test_a_closed_host_counts_by_the_refusals_that_closed_it(self):
        # A request never sent is not stored as a gap (db.deferred, #803,
        # 22 November 2026); the refusals that closed the host still are.
        conn = store()
        db.record_gaps(conn, "ca-hansard", ["45-1-150: www.ourcommons.ca not asked: refused 3 "
                                            "request(s) in a row (HTTP 403)"], edition=TODAY)
        self.assertFalse(op.house_refused(conn, TODAY, ("ca-hansard",)))
        db.record_gaps(conn, "ca-hansard", [
            "45-1-149: fetch failed after 1 attempt(s) for ca-hansard/45-1-149: "
            "https://www.ourcommons.ca/Content/House/451/Debates/149/HAN149-E.XML (HTTP Error 403: Forbidden)"],
            edition=TODAY)
        self.assertTrue(op.house_refused(conn, TODAY, ("ca-hansard",)))

    def test_an_ordinary_gap_does_not(self):
        conn = store()
        db.record_gaps(conn, "ca-hansard", ["45-1-150: unparseable (mismatched tag)"], edition=TODAY)
        self.assertFalse(op.house_refused(conn, TODAY, ("ca-hansard",)))

    def test_the_jobs_breaker_file_triggers(self):
        conn = store()
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "breaker.json")
            with open(path, "w") as fh:
                json.dump({"www.ourcommons.ca": {"reason": "refused 3 request(s) in a row (HTTP 403)"}}, fh)
            with mock.patch.dict(os.environ, {BREAKER_ENV: path}):
                self.assertTrue(op.house_refused(conn, TODAY, ("ca-hansard",)))

    def test_if_refused_reads_nothing_when_the_house_answered(self):
        conn = store()
        fake = FakeClient(self)
        gaps = op.run(conn, fake, TODAY, if_refused=True, log=lambda *_: None)
        self.assertEqual((gaps, fake.urls), (0, []))


class RobotsRefusalTests(unittest.TestCase):

    def test_a_refused_api_is_one_gap_and_nothing_stored(self):
        conn = store()

        class Refused:
            calls = 0

            def get_json(self, url, feed, slug, archive=True):
                Refused.calls += 1
                raise RobotsRefused(url, feed, slug, "robots.txt disallows " + url)

        gaps = op.run(conn, Refused(), TODAY, log=lambda *_: None)
        self.assertEqual((gaps, Refused.calls), (1, 1))
        rows = conn.execute("SELECT feed, detail FROM gaps").fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], op.FEED)
        self.assertIn("robots.txt disallows", rows[0][1])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM ca_openparl_politicians").fetchone()[0], 0)


class RosterTests(unittest.TestCase):

    def setUp(self):
        self.conn = store()
        self.fake = FakeClient(self)
        with mock.patch.object(op, "MIN_ROSTER", 2):
            self.report = op.pull_roster(self.conn, self.fake, TODAY, log=lambda *_: None)

    def member(self, pid):
        return self.conn.execute("SELECT name, party, constituency, province, sitting, source FROM "
                                 "ca_members WHERE person_id=?", (pid,)).fetchone()

    def test_a_sitting_mp_matches_on_name_and_riding_and_keeps_the_houses_row(self):
        self.assertEqual(self.member("1001"), ("Ana Ames", "Conservative", "Edmonton—North",
                                               "Alberta", 1, None))
        self.assertEqual(self.report["matched"], 1)

    def test_a_by_election_winner_gets_the_houses_person_id(self):
        # Same riding as the departed member, a different name: read in detail,
        # keyed by other_info.parl_mp_id, never by the riding alone.
        self.assertEqual(self.member("999001"), ("Cy Cole", "Bloc Québécois", "Montmorency—Charlevoix",
                                                 "Quebec", 1, "openparliament"))
        self.assertEqual(self.report["added"], [("Cy Cole", "Montmorency—Charlevoix", "999001")])
        self.assertIn("https://api.openparliament.ca/politicians/cy-cole/?version=v1", self.fake.urls)

    def test_a_member_no_longer_listed_is_marked_departed(self):
        self.assertEqual(self.member("1002")[4], 0)
        self.assertEqual(self.report["departed"], [("Bea Bell", "Montmorency—Charlevoix", "1002")])

    def test_a_short_list_marks_nobody_departed(self):
        conn = store()
        op.pull_roster(conn, FakeClient(self), TODAY, log=lambda *_: None)   # MIN_ROSTER 300
        self.assertEqual(conn.execute("SELECT sitting FROM ca_members WHERE person_id='1002'").fetchone()[0], 1)

    def test_a_known_slug_is_not_read_again(self):
        fake = FakeClient(self)
        op.pull_roster(self.conn, fake, TODAY, log=lambda *_: None)
        self.assertEqual(len(fake.urls), 1)


class DivisionTests(unittest.TestCase):

    def setUp(self):
        self.conn = store()
        self.fake = FakeClient(self)
        op.pull_roster(self.conn, self.fake, TODAY, log=lambda *_: None)
        # The fixture holds 3 ballots of a 186-137 division, so the tally
        # check (#380) is set aside here; TallyTests below exercise it.
        with mock.patch.object(op, "tally_short", lambda conn, key, people: ""):
            self.result = op.pull_divisions(self.conn, self.fake, TODAY, log=lambda *_: None)

    def test_new_divisions_after_the_last_stored_with_the_houses_words(self):
        rows = self.conn.execute("SELECT division_key, date, result, yeas, nays, paired, bill_number, "
                                 "source, positions_fetched FROM ca_divisions WHERE number > 178 "
                                 "ORDER BY number").fetchall()
        self.assertEqual(rows, [
            ("commons-45-1-179", "2026-10-21", "Agreed To", 186, 137, 2, "C-9", "openparliament", 1),
            ("commons-45-1-180", "2026-10-21", "Negatived", 140, 170, 0, "C-266", "openparliament", 0)])
        self.assertEqual(self.result[:3], (2, 1, 1))

    def test_ballots_on_our_ground_only_with_party_at_the_vote(self):
        votes = dict(((p, (pos, party)) for p, pos, party in self.conn.execute(
            "SELECT person_id, position, party FROM ca_votes WHERE division_key='commons-45-1-179'")))
        self.assertEqual(votes, {
            "1001": ("Nay", "Conservative"),
            "999001": ("Yea", "Bloc Québécois"),
            # Not on the current list, no parl_mp_id: a slug key, never a guess;
            # the party of the membership the ballot was cast in.
            "openparliament:dee-dunn": ("Paired", "Liberal")})
        self.assertFalse(any("ballots" in u and "180" in u for u in self.fake.urls))

    def test_an_existing_members_name_is_not_overwritten(self):
        self.assertEqual(self.conn.execute("SELECT name, constituency FROM ca_members WHERE "
                                           "person_id='1001'").fetchone(),
                         ("Ana Ames", "Edmonton—North"))


class TallyTests(unittest.TestCase):
    """Ballots are stored only when they make up the House's own tally
    (#380, 23 October 2026): a division read with half its members would
    count as read for ever."""

    def setUp(self):
        self.conn = store()
        self.fake = FakeClient(self)
        op.pull_roster(self.conn, self.fake, TODAY, log=lambda *_: None)
        self.result = op.pull_divisions(self.conn, self.fake, TODAY, log=lambda *_: None)

    def test_ballots_short_of_the_tally_are_left_pending_with_a_gap(self):
        self.assertEqual(self.conn.execute("SELECT positions_fetched FROM ca_divisions WHERE "
                                           "division_key='commons-45-1-179'").fetchone(), (0,))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM ca_votes WHERE "
                                           "division_key='commons-45-1-179'").fetchone(), (0,))
        self.assertEqual(self.result[3], 1)

    def test_tally_short_names_what_is_missing(self):
        people = [{"position": "Yea"}, {"position": "Nay"}, {"position": "Paired"}]
        self.assertEqual(op.tally_short(self.conn, "commons-45-1-179", people),
                         "Yea 1 of 186, Nay 1 of 137")
        self.conn.execute("UPDATE ca_divisions SET yeas=1, nays=1 WHERE division_key='commons-45-1-179'")
        self.assertEqual(op.tally_short(self.conn, "commons-45-1-179", people), "")


class SpeechTests(unittest.TestCase):

    def setUp(self):
        self.conn = store()
        self.fake = FakeClient(self)
        op.pull_roster(self.conn, self.fake, TODAY, log=lambda *_: None)
        self.result = op.pull_speeches(self.conn, self.fake, TODAY, log=lambda *_: None)

    def test_the_sittings_after_the_last_read_through_the_house_collector(self):
        self.assertEqual(self.conn.execute("SELECT sitting_key, date, interventions, chair, stored, source "
                                           "FROM ca_sittings WHERE number=150").fetchone(),
                         ("45-1-150", "2026-10-20", 3, 1, 1, "openparliament"))
        # 151 has no speeches yet: a gap, read again next run, and not marked read.
        self.assertIsNone(self.conn.execute("SELECT 1 FROM ca_sittings WHERE number=151").fetchone())
        self.assertEqual(self.result, (1, 1, 1))

    def test_the_speech_is_the_houses_intervention_with_its_person(self):
        row = self.conn.execute("SELECT speech_id, sitting_key, time, rubric, subject, person_id, speaker, "
                                "party, text, source FROM ca_speeches").fetchone()
        self.assertEqual(row[:8], ("13650001", "45-1-150", "10:05", "Routine Proceedings",
                                   "Petitions — Medical Assistance in Dying", "1001",
                                   "Ana Ames (Edmonton—North, CPC)", "Conservative"))
        self.assertEqual(row[8].split("\n")[0],
                         "Mr. Speaker, I rise to present a petition on medical assistance in dying.")
        self.assertEqual(row[9], "openparliament")


class CreditTests(unittest.TestCase):

    def test_the_edition_credits_openparliament(self):
        from src.editions import ca as ed_ca
        conn = store()
        conn.row_factory = __import__("sqlite3").Row      # as the edition reads it
        conn.execute("INSERT INTO ca_divisions (division_key, chamber, parliament, session, number, date, "
                     "subject, result, yeas, nays, paired, bill_number, areas, matched_terms, tier, "
                     "positions_fetched, source) VALUES ('commons-45-1-179','commons',45,1,179,"
                     "'2026-10-21','3rd reading and adoption of Bill C-9','Agreed To',186,137,0,'C-9',"
                     "'[8]','[\"hate\"]',1,0,'openparliament')")
        items = ed_ca._votes(conn, "2026-10-15", "2026-10-22", {})
        self.assertEqual(len(items), 1)
        self.assertIn("Source: openparliament.ca (republishing House of Commons data).", items[0]["lines"])

    def test_from_openparliament(self):
        self.assertTrue(ca_store.from_openparliament({"source": "openparliament"}))
        self.assertFalse(ca_store.from_openparliament({"source": None}))
        self.assertFalse(ca_store.from_openparliament({}))


if __name__ == "__main__":
    unittest.main()
