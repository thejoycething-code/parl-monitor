"""EU dossier board, phase 2a: watched procedures, movement marked.

The board is CURATED (config/eu_watchlist.yaml, verified ids only) because
the procedures listing carries no titles: enumerating would cost a detail
fetch per procedure against a 500/5min limit. Movement is a change of
current_stage between runs, marked like the Westminster board's "▲ moved".
"""

import importlib.util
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
        "eu_dossiers", os.path.join(ROOT, "tools", "eu_dossiers.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


eud = _load()

WATCH = [{"process_id": "2022-0155", "label": "2022/0155(COD)",
          "title": "CSA Regulation", "areas": [7], "why": "chat control"}]


def reply(stage):
    return {"data": [{
        "process_id": "2022-0155",
        "process_title": {"en": "Laying down rules to prevent and combat "
                                "child sexual abuse"},
        "current_stage": "http://publications.europa.eu/resource/authority/"
                         "procedure-phase/" + stage}]}


class StagedClient:
    def __init__(self, stage):
        self.stage = stage

    def get_json(self, url, feed, slug, archive=True):
        return reply(self.stage)


def store():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    db.init_db(conn)
    return conn


class MovementTests(unittest.TestCase):
    def test_first_sight_is_new_then_no_change(self):
        conn = store()
        eud.track(conn, StagedClient("RDG1"), WATCH, "2026-09-01",
                  log=lambda *a: None)
        row = eud.board_rows(conn, "2026-09-01")[0]
        self.assertEqual((row["stage"], row["movement"]),
                         ("First reading", "NEW"))
        eud.track(conn, StagedClient("RDG1"), WATCH, "2026-09-08",
                  log=lambda *a: None)
        row = eud.board_rows(conn, "2026-09-08")[0]
        self.assertEqual(row["movement"], "no change")

    def test_a_stage_change_is_movement_named_both_ends(self):
        conn = store()
        eud.track(conn, StagedClient("RDG1"), WATCH, "2026-09-01",
                  log=lambda *a: None)
        moved, _ = eud.track(conn, StagedClient("RDG2"), WATCH, "2026-09-08",
                             log=lambda *a: None)
        self.assertEqual(moved, 1)
        row = eud.board_rows(conn, "2026-09-08")[0]
        self.assertEqual(row["movement"],
                         "▲ moved (First reading → Second reading)")

    def test_an_unknown_stage_code_renders_as_itself_never_guessed(self):
        conn = store()
        eud.track(conn, StagedClient("XYZZY"), WATCH, "2026-09-01",
                  log=lambda *a: None)
        self.assertEqual(eud.board_rows(conn, "2026-09-01")[0]["stage"],
                         "XYZZY")

    def test_a_dead_api_is_a_recorded_gap_and_the_board_keeps_last_state(self):
        from src.http import FetchError

        class Dead:
            def get_json(self, url, feed, slug, archive=True):
                raise FetchError(url, feed, slug, 3, "boom")

        conn = store()
        eud.track(conn, StagedClient("RDG1"), WATCH, "2026-09-01",
                  log=lambda *a: None)
        moved, gaps = eud.track(conn, Dead(), WATCH, "2026-09-08",
                                log=lambda *a: None)
        self.assertEqual((moved, gaps), (0, 1))
        self.assertEqual(eud.board_rows(conn, "2026-09-08")[0]["stage"],
                         "First reading")


PHASE = "http://publications.europa.eu/resource/authority/procedure-phase/RDG1"


def dated_reply():
    """The shape of the live 2022-0402 record (21 October 2026), trimmed."""
    r = reply("RDG1")
    r["data"][0]["consists_of"] = [
        {"activity_id": "2022-0402-ANPRO-2023-01-16", "activity_date": "2023-01-16",
         "had_activity_type": "def/ep-activities/REFERRAL", "occured_at_stage": PHASE},
        {"activity_id": "JURI-PR-749919-DEPOT-2023-06-15", "activity_date": "2023-06-15",
         "had_activity_type": "def/ep-activities/COMMITTEE_TABLING_REPORT",
         "occured_at_stage": PHASE},
        {"activity_id": "2022-0402-DEC-ADCP-FEMM-2023-09-19", "activity_date": "2023-09-19",
         "had_activity_type": "def/ep-activities/COMMITTEE_ADOPTING_OPINION",
         "occured_at_stage": PHASE},
        {"activity_id": "MTG-PL-2023-12-13-PVCRE-ITM-15", "activity_date": "2023-12-13",
         "had_activity_type": "def/ep-activities/PLENARY_DEBATE", "occured_at_stage": PHASE},
        {"activity_id": "no-date", "had_activity_type": "def/ep-activities/PLENARY_VOTE"},
    ]
    r["data"][0]["was_scheduled_in"] = [
        {"activity_id": "MTG-PL-2023-12-13-OJ-ITM-D-54", "activity_date": "2023-12-13",
         "had_activity_type": "def/ep-activities/PLENARY_DEBATE"},
        {"activity_id": "MTG-PL-2026-11-12-OJ-ITM-V-3", "activity_date": "2026-11-12",
         "had_activity_type": "def/ep-activities/PLENARY_VOTE"},
    ]
    return r


class DatedClient:
    def get_json(self, url, feed, slug, archive=True):
        return dated_reply()


class DatesTests(unittest.TestCase):
    """21 October 2026: the record's dated activities are kept
    (eu_dossier_events) and reach the bill timelines."""

    def test_activities_are_stored_once(self):
        conn = store()
        eud.track(conn, DatedClient(), WATCH, "2026-10-21", log=lambda *a: None)
        eud.track(conn, DatedClient(), WATCH, "2026-10-28", log=lambda *a: None)
        rows = conn.execute("SELECT activity_id, date, activity_type, stage, foreseen, "
                            "first_seen, last_seen FROM eu_dossier_events "
                            "ORDER BY foreseen, date").fetchall()
        self.assertEqual(len(rows), 6)                       # the undated one skipped
        self.assertEqual(tuple(rows[0])[:5], ("2022-0402-ANPRO-2023-01-16", "2023-01-16",
                                              "REFERRAL", "RDG1", 0))
        self.assertEqual((rows[0]["first_seen"], rows[0]["last_seen"]),
                         ("2026-10-21", "2026-10-28"))
        self.assertEqual(sum(r["foreseen"] for r in rows), 2)

    def test_the_timeline_shows_them_in_plain_words(self):
        from src import country_votes as cv
        conn = store()
        eud.track(conn, DatedClient(), WATCH, "2026-10-21", log=lambda *a: None)
        ev = cv.eu_events(conn)["2022-0155"]
        texts = [(e[0], e[1], e[2]) for e in ev]
        self.assertIn(("2023-01-16", "introduced",
                       "Referred to committee (announced in plenary)"), texts)
        self.assertIn(("2023-06-15", "stage", "Draft report tabled in committee (JURI)"), texts)
        self.assertIn(("2023-09-19", "stage", "Opinion adopted (FEMM)"), texts)
        self.assertIn(("2023-12-13", "stage", "Debated in plenary"), texts)
        # The booked debate was held that day: not repeated as an agenda slot;
        # the booked vote ahead is.
        self.assertNotIn(("2023-12-13", "agenda", "Plenary agenda: debate"), texts)
        self.assertIn(("2026-11-12", "agenda", "Plenary agenda: vote"), texts)

    def test_an_old_store_without_the_table_gives_nothing(self):
        from src import country_votes as cv
        conn = sqlite3.connect(":memory:")
        self.assertEqual(cv.eu_events(conn), {})

    def test_unknown_activity_named_as_itself(self):
        from src import country_votes as cv
        self.assertEqual(cv.eu_activity_text("SOMETHING_NEW", "x"),
                         ("stage", "Something new"))


class WatchlistTests(unittest.TestCase):
    def test_the_shipped_watchlist_parses_and_carries_why_lines(self):
        wl = eud.load_watchlist()
        self.assertGreaterEqual(len(wl), 2)
        for d in wl:
            self.assertTrue(d.get("process_id"))
            self.assertTrue(d.get("why"),
                            "{0} needs a why line".format(d.get("label")))


if __name__ == "__main__":
    unittest.main()
