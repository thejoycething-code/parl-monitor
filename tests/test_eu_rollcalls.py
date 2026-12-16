"""EU roll calls, phase 2d: collected, never judged. eu_divisions has no
our_side column BY DESIGN -- verdicts are signed off per division by
Christopher (the Lords inversion lesson), and the eventual EU 5CA builds
on this data only after that flow exists.
"""

import importlib.util
import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db


def _load():
    spec = importlib.util.spec_from_file_location(
        "eu_rollcalls", os.path.join(ROOT, "tools", "eu_rollcalls.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


eur = _load()

MEETINGS = {"data": [
    {"activity_id": "MTG-PL-2026-07-09", "activity_date": "2026-07-09"}]}
RESULTS = {"data": [
    {"activity_id": "V1", "had_activity_type": "def/ep-activities/PLENARY_VOTE_RESULTS",
     "activity_label": {"en": "Ongoing persecution of Christians in Nigeria"},
     "consists_of": ["eli/dl/event/MTG-PL-2026-07-09-DEC-195719"]},
    {"activity_id": "V2", "had_activity_type": "def/ep-activities/PLENARY_VOTE_RESULTS",
     "activity_label": {"en": "Common agricultural policy transition"},
     "consists_of": ["eli/dl/event/MTG-PL-2026-07-09-DEC-195720"]},
    {"activity_id": "R1", "had_activity_type": "def/ep-activities/REQUEST_VOTE_ROLLCALL",
     "activity_label": {"en": "noise entry the type filter must drop"}},
]}
EVENT = {"data": [{
    "number_of_votes_favor": 2, "number_of_votes_against": 1,
    "number_of_votes_abstention": 0,
    "had_voter_favor": ["person/1", "person/2"],
    "had_voter_against": ["person/3"],
    "had_voter_abstention": []}]}
MEPS = {"data": [{"id": "person/1", "identifier": "1", "label": "A MEP"}]}


class FakeClient:
    def __init__(self):
        self.event_calls = 0

    def get_json(self, url, feed, slug, archive=True):
        if "meps" in url:
            return MEPS
        if "meetings?year" in url or "year=" in url:
            return MEETINGS
        if "vote-results" in url:
            return RESULTS
        if "/events/" in url:
            self.event_calls += 1
            return EVENT
        raise AssertionError(url)


def store():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    db.init_db(conn)
    return conn


class RollCallTests(unittest.TestCase):
    def test_only_matched_votes_cost_an_event_fetch(self):
        conn = store()
        client = FakeClient()
        seen, matched, gaps = eur.pull(conn, client, "2026-09-01",
                                       log=lambda *a: None)
        self.assertEqual((seen, matched, gaps), (2, 1, 0))
        self.assertEqual(client.event_calls, 1,
                         "the CAP vote must not cost a roll-call fetch")
        row = conn.execute("SELECT * FROM eu_divisions").fetchone()
        self.assertEqual(json.loads(row["areas"]), [8])
        self.assertEqual((row["favor"], row["against"]), (2, 1))
        votes = {r["person_id"]: r["position"] for r in
                 conn.execute("SELECT * FROM eu_votes")}
        self.assertEqual(votes, {"1": "favor", "2": "favor", "3": "against"})

    def test_a_spent_clock_stops_between_sittings(self):
        from src import drain
        conn = store()
        client = FakeClient()
        eur.pull.finished = True
        spent = drain.Budget(0)
        seen, matched, gaps = eur.pull(conn, client, "2026-09-01", log=lambda *a: None,
                                       budget=spent)
        self.assertEqual((seen, matched, client.event_calls), (0, 0, 0))
        self.assertFalse(eur.pull.finished)

    def test_no_verdict_column_exists_to_be_wrongly_filled(self):
        conn = store()
        cols = [c[1] for c in conn.execute("PRAGMA table_info(eu_divisions)")]
        for banned in ("our_side", "verdict", "good", "meaning_aye"):
            self.assertNotIn(banned, cols)

    def test_roster_upserts(self):
        conn = store()
        n = eur.refresh_roster(conn, FakeClient(), "2026-09-01",
                               log=lambda *a: None)
        self.assertEqual(n, 1)
        self.assertEqual(conn.execute("SELECT name FROM eu_meps").fetchone()[0],
                         "A MEP")

    def test_the_tool_writes_eu_tables_only(self):
        src = open(os.path.join(ROOT, "tools", "eu_rollcalls.py"),
                   encoding="utf-8").read()
        self.assertNotIn("INSERT INTO items", src)
        self.assertNotIn("INTO mp_events", src)


if __name__ == "__main__":
    unittest.main()


class OutcomeTests(unittest.TestCase):
    """17 Sept 2026: the Parliament publishes its own verdict on every division
    and we stored only the tallies. A second-reading rejection needs a majority
    of COMPONENT members, so the 9 July proposal to reject the ePrivacy
    derogation drew 314 for against 276 and was REJECTED all the same. Any code
    reading "more for than against" would call that carried."""

    def test_the_status_uri_is_stored_as_a_bare_verdict(self):
        import sqlite3
        from src import db
        conn = db.init_db(sqlite3.connect(":memory:"))
        cols = {r[1] for r in conn.execute("PRAGMA table_info(eu_divisions)")}
        self.assertIn("outcome", cols)

    def test_a_rejection_that_outpolled_its_opposition_is_still_rejected(self):
        import sqlite3
        from src import db
        conn = db.init_db(sqlite3.connect(":memory:"))
        conn.execute(
            "INSERT INTO eu_divisions (vote_id, sitting_id, date, label, favor, "
            "against, abstention, outcome, areas, matched_terms, tier, "
            "first_seen, last_seen) VALUES ('V','s','2026-07-09','Proposal for "
            "rejection',314,276,17,'REJECTED','[7]','[]',1,'d','d')")
        r = conn.execute("SELECT favor, against, outcome FROM eu_divisions").fetchone()
        self.assertGreater(r[0], r[1], "a naive reading would call this carried")
        self.assertEqual(r[2], "REJECTED", "the Parliament says otherwise")

    def test_the_migration_adds_the_column_to_a_store_without_it(self):
        import sqlite3
        from src import db
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE eu_divisions (vote_id TEXT PRIMARY KEY, "
                     "sitting_id TEXT, date TEXT, label TEXT, favor INTEGER, "
                     "against INTEGER, abstention INTEGER, areas TEXT, "
                     "matched_terms TEXT, tier INTEGER, first_seen TEXT, "
                     "last_seen TEXT)")
        conn.commit()
        db.init_db(conn)
        self.assertIn("outcome", {r[1] for r in conn.execute("PRAGMA table_info(eu_divisions)")})


MUL_ONLY = {"data": [
    {"activity_id": "V1", "had_activity_type": "def/ep-activities/PLENARY_VOTE_RESULTS",
     # What the API carried at 01:08 UTC on 18 Sept 2026 for every voted
     # item of the 17th: French, and the three-language field, no "en".
     "activity_label": {
         "fr": "Persécution persistante des chrétiens au Nigeria",
         "mul": "Persécution persistante des chrétiens au Nigeria - Ongoing "
                "persecution of Christians in Nigeria - Anhaltende Verfolgung "
                "von Christen in Nigeria"},
     "consists_of": ["eli/dl/event/MTG-PL-2026-07-09-DEC-195719"]},
]}
EN_LATER = {"data": [dict(MUL_ONLY["data"][0], activity_label=dict(
    MUL_ONLY["data"][0]["activity_label"],
    en="Ongoing persecution of Christians in Nigeria (2026/2801(RSP))"))]}


class LabelFallbackTests(unittest.TestCase):
    def test_english_label_prefers_en_then_lifts_english_from_mul(self):
        self.assertEqual(eur.english_label({"en": "A", "mul": "X - A - Y"}), ("A", False))
        got, provisional = eur.english_label(MUL_ONLY["data"][0]["activity_label"])
        self.assertEqual(got, "Ongoing persecution of Christians in Nigeria")
        self.assertTrue(provisional)
        self.assertEqual(eur.english_label({"fr": "Seulement en français"}),
                         ("Seulement en français", True))
        self.assertEqual(eur.english_label({}), ("", True))
        self.assertEqual(eur.english_label(None), ("", True))

    def test_a_label_published_only_in_mul_is_still_matched_and_stored(self):
        conn = store()
        client = FakeClient()
        client.results = MUL_ONLY
        client.get_json = lambda url, feed, slug, archive=True, _c=client: (
            _c.results if "vote-results" in url else FakeClient.get_json(_c, url, feed, slug, archive))
        seen, matched, gaps = eur.pull(conn, client, "2026-09-01", log=lambda *a: None)
        self.assertEqual((seen, matched, gaps), (1, 1, 0),
                         "the 17 Sept items were skipped for want of an English key")
        row = conn.execute("SELECT label, areas FROM eu_divisions").fetchone()
        self.assertEqual(row["label"], "Ongoing persecution of Christians in Nigeria")
        self.assertEqual(json.loads(row["areas"]), [8])

    def test_the_label_heals_when_the_english_key_arrives(self):
        conn = store()
        client = FakeClient()
        client.results = MUL_ONLY
        client.get_json = lambda url, feed, slug, archive=True, _c=client: (
            _c.results if "vote-results" in url else FakeClient.get_json(_c, url, feed, slug, archive))
        eur.pull(conn, client, "2026-09-01", log=lambda *a: None)
        self.assertEqual(client.event_calls, 1)
        client.results = EN_LATER
        eur.pull(conn, client, "2026-09-02", log=lambda *a: None)
        self.assertEqual(client.event_calls, 1, "a known event must not be fetched again")
        row = conn.execute("SELECT label FROM eu_divisions").fetchone()
        self.assertEqual(row["label"],
                         "Ongoing persecution of Christians in Nigeria (2026/2801(RSP))")


GENDER = "Gender inequalities in health, specifically as regards gender-specific conditions"
GENDER_VOTE = {"data": [
    {"activity_id": "V9", "had_activity_type": "def/ep-activities/PLENARY_VOTE_RESULTS",
     "activity_label": {"en": GENDER},
     "consists_of": ["eli/dl/event/MTG-PL-2026-07-09-DEC-195790"]}]}


class InheritFromTextTests(unittest.TestCase):
    """16 Sept 2026: the gender-and-health resolution matched fourteen terms on
    its BODY as an adopted text and its 98 roll calls were never stored,
    because the label matches nothing."""

    def _client(self, results):
        client = FakeClient()
        client.results = results
        client.get_json = lambda url, feed, slug, archive=True, _c=client: (
            _c.results if "vote-results" in url else FakeClient.get_json(_c, url, feed, slug, archive))
        return client

    def test_the_label_alone_matches_nothing(self):
        conn = store()
        seen, matched, gaps = eur.pull(conn, self._client(GENDER_VOTE), "2026-09-01",
                                       log=lambda *a: None)
        self.assertEqual((seen, matched), (1, 0))
        self.assertEqual(conn.execute("SELECT count(*) FROM eu_divisions").fetchone()[0], 0)

    def test_a_body_matched_adopted_text_lends_its_areas_to_the_vote(self):
        conn = store()
        conn.execute("INSERT INTO eu_texts (identifier, date, title, areas, matched_terms, tier, "
                     "body_read, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?)",
                     ("TA-10-2026-0305", "2026-07-09", GENDER + " (2025/2074(INI))",
                      "[1, 4, 5]", json.dumps(["abortion", "SRHR"]), 1, "2026-07-10",
                      "2026-07-10", "2026-07-10"))
        logged = []
        seen, matched, gaps = eur.pull(conn, self._client(GENDER_VOTE), "2026-09-01",
                                       log=logged.append)
        self.assertEqual((seen, matched, gaps), (1, 1, 0))
        row = conn.execute("SELECT * FROM eu_divisions").fetchone()
        self.assertEqual(json.loads(row["areas"]), [1, 4, 5])
        self.assertEqual(json.loads(row["matched_terms"]), ["abortion", "SRHR"])
        self.assertEqual(row["tier"], 1)
        self.assertTrue(any("inherited from TA-10-2026-0305" in l for l in logged))

    def test_a_text_read_only_on_its_title_lends_nothing(self):
        conn = store()
        conn.execute("INSERT INTO eu_texts (identifier, date, title, areas, tier, first_seen, last_seen) "
                     "VALUES (?,?,?,?,?,?,?)",
                     ("TA-X", "2026-07-09", GENDER, "[1]", 1, "2026-07-10", "2026-07-10"))
        self.assertIsNone(eur.inherit_from_text(conn, GENDER, "2026-07-09"))

    def test_a_text_from_another_month_is_not_the_same_vote(self):
        conn = store()
        conn.execute("INSERT INTO eu_texts (identifier, date, title, areas, tier, body_read, first_seen, last_seen) "
                     "VALUES (?,?,?,?,?,?,?,?)",
                     ("TA-X", "2026-05-09", GENDER, "[1]", 1, "2026-05-10", "2026-05-10", "2026-05-10"))
        self.assertIsNone(eur.inherit_from_text(conn, GENDER, "2026-07-09"))


SPLIT_ITEM = {"activity_id": "V85", "had_activity_type": "def/ep-activities/PLENARY_VOTE_RESULTS",
              "activity_label": {"en": "Ongoing persecution of Christians in Nigeria"},
              "consists_of": ["eli/dl/event/MTG-PL-2026-07-09-DEC-900001",
                              "eli/dl/event/MTG-PL-2026-07-09-DEC-900002",
                              "eli/dl/event/MTG-PL-2026-07-09-DEC-900003"],
              "was_motivated_by": [
                  {"activity_id": "V85-SPLIT-4", "activity_label": {"en": "\u00a7 85"},
                   "created_a_realization_of": [
                       {"number": "2", "expressionContent": {"en": "those words"}},
                       {"number": "1", "expressionContent": {
                           "en": "Text as a whole without the words: \u2018and rights\u2019"}}]},
                  {"activity_id": "V85-SPLIT-1", "activity_label": {"fr": "\u00a7 63"},
                   "created_a_realization_of": [
                       {"number": "3", "expressionContent": {"en": "<p>\u2018stresses the need for a harmonised EU approach\u2019</p>"}}]},
                  {"activity_id": "V85-RCV-5", "activity_label": {"fr": "vote final"}}]}
SPLIT_EVENTS = {
    "MTG-PL-2026-07-09-DEC-900001": {"activity_label": {"en": "A10-0220/2026 \u2013 Sandro Ruotolo \u2013 \u00a7 85/2"}},
    "MTG-PL-2026-07-09-DEC-900002": {"activity_label": {"en": "\u00a7 63/3"}},
    "MTG-PL-2026-07-09-DEC-900003": {"activity_label": {"en": "\u00a7 78"}},
}


def split_client():
    client = FakeClient()

    def get_json(url, feed, slug, archive=True):
        if "vote-results" in url:
            return {"data": [SPLIT_ITEM]}
        if "/events/" in url:
            client.event_calls += 1
            eid = url.rsplit("/events/", 1)[1].split("?")[0]
            ev = dict(EVENT["data"][0]); ev.update(SPLIT_EVENTS[eid])
            return {"data": [ev]}
        return FakeClient.get_json(client, url, feed, slug, archive)
    client.get_json = get_json
    return client


class SplitTextTests(unittest.TestCase):
    """17 Sept 2026: \u00a7 85/2 was 403-146 and nobody could say on what. The vote
    item carries the answer: part 2 was the words 'and rights'."""

    def test_split_texts_resolve_the_two_idioms(self):
        got = eur.split_texts(SPLIT_ITEM)
        self.assertEqual(got["\u00a7 85"]["2"], "the words \u2018and rights\u2019")
        self.assertEqual(got["\u00a7 85"]["1"], "the text without the words \u2018and rights\u2019")
        self.assertEqual(got["\u00a7 63"]["3"], "\u2018stresses the need for a harmonised EU approach\u2019",
                         "a French-only split label still keys; markup is stripped")

    def test_annotate_touches_parts_only(self):
        splits = eur.split_texts(SPLIT_ITEM)
        self.assertEqual(eur.annotate("A10-0220/2026 \u2013 Sandro Ruotolo \u2013 \u00a7 85/2", splits),
                         "A10-0220/2026 \u2013 Sandro Ruotolo \u2013 \u00a7 85/2: the words \u2018and rights\u2019")
        self.assertEqual(eur.annotate("\u00a7 78", splits), "\u00a7 78", "a whole-paragraph vote is not a part")
        self.assertEqual(eur.annotate("\u00a7 99/1", splits), "\u00a7 99/1", "an undefined part is left alone")
        self.assertEqual(eur.annotate("\u00a7 85/2", {}), "\u00a7 85/2")

    def test_a_long_definition_is_cut_not_dropped(self):
        long = {"\u00a7 1": {"1": "x" * 400}}
        got = eur.annotate("\u00a7 1/1", long)
        self.assertTrue(got.endswith("\u2026"))
        self.assertLess(len(got), 180)

    def test_the_pull_stores_the_split_text_in_the_label(self):
        conn = store()
        eur.pull(conn, split_client(), "2026-09-01", log=lambda *a: None)
        labels = {r[0]: r[1] for r in conn.execute("SELECT vote_id, label FROM eu_divisions")}
        self.assertEqual(labels["MTG-PL-2026-07-09-DEC-900001"],
                         "Ongoing persecution of Christians in Nigeria \u2014 A10-0220/2026 \u2013 Sandro Ruotolo \u2013 "
                         "\u00a7 85/2: the words \u2018and rights\u2019")
        self.assertEqual(labels["MTG-PL-2026-07-09-DEC-900002"],
                         "Ongoing persecution of Christians in Nigeria \u2014 \u00a7 63/3: \u2018stresses the need for a harmonised EU approach\u2019")
        self.assertEqual(labels["MTG-PL-2026-07-09-DEC-900003"], "Ongoing persecution of Christians in Nigeria \u2014 \u00a7 78")

    def test_rows_stored_before_the_texts_were_read_are_annotated_without_a_fetch(self):
        conn = store()
        client = split_client()
        eur.pull(conn, client, "2026-09-01", log=lambda *a: None)
        self.assertEqual(client.event_calls, 3)
        conn.execute("UPDATE eu_divisions SET label = 'Ongoing persecution of Christians in Nigeria \u2014 \u00a7 85/2' "
                     "WHERE vote_id = 'MTG-PL-2026-07-09-DEC-900001'")
        logged = []
        eur.pull(conn, client, "2026-09-02", log=logged.append)
        self.assertEqual(client.event_calls, 3, "known events are not refetched")
        row = conn.execute("SELECT label FROM eu_divisions WHERE vote_id='MTG-PL-2026-07-09-DEC-900001'").fetchone()
        self.assertEqual(row[0], "Ongoing persecution of Christians in Nigeria \u2014 \u00a7 85/2: the words \u2018and rights\u2019")
        self.assertTrue(any("split texts added to 1" in l for l in logged))


class SplitKeyTests(unittest.TestCase):
    def test_an_amendment_split_keys_the_way_the_decision_names_it(self):
        self.assertEqual(eur._split_key("Amendment 51"), "Am 51")
        self.assertEqual(eur._split_key("A10-0199/2026 – Tomas Tobé – § 80 – Am 51"), "Am 51")
        self.assertEqual(eur._split_key("Erwägung\xa0BK"), "Erwägung BK")
        self.assertEqual(eur._split_key("Recital AD"), "Recital AD")
        self.assertEqual(eur._split_key("Amendments 1, 11;"), "Am 1 11")
        self.assertEqual(eur._split_key("B10-0333/2026 – § 9 – Am 1= 11="), "Am 1 11")


class InheritanceScoreTests(unittest.TestCase):
    def _text(self, conn, score):
        conn.execute("INSERT INTO eu_texts (identifier, date, title, areas, matched_terms, tier, body_read, "
                     "first_seen, last_seen, triage_score) VALUES (?,?,?,?,?,?,?,?,?,?)",
                     ("TA-UKR", "2026-07-09", GENDER, "[7]", '["disinformation"]', 2, "2026-07-10",
                      "2026-07-10", "2026-07-10", score))

    def test_a_text_the_judge_scored_below_the_bar_lends_nothing(self):
        for score in (0, 1):
            conn = store(); self._text(conn, score)
            self.assertIsNone(eur.inherit_from_text(conn, GENDER, "2026-07-09"),
                              "a text scored {0} brought 65 amendment votes in on 18 Sept".format(score))

    def test_a_digest_text_or_an_unjudged_one_lends_and_is_recorded(self):
        for score in (2, 3, None):
            conn = store(); self._text(conn, score)
            client = InheritFromTextTests._client(self, GENDER_VOTE)
            eur.pull(conn, client, "2026-09-01", log=lambda *a: None)
            row = conn.execute("SELECT inherited_from, areas FROM eu_divisions").fetchone()
            self.assertEqual(tuple(row), ("TA-UKR", "[7]"))

    def test_a_label_matched_vote_is_not_marked_inherited(self):
        conn = store()
        eur.pull(conn, FakeClient(), "2026-09-01", log=lambda *a: None)
        self.assertIsNone(conn.execute("SELECT inherited_from FROM eu_divisions").fetchone()[0])
