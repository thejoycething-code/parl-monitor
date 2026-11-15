"""Slovakia's current-term speeches from Parlament SR (tools/sk_parlamentsr.py,
15 November 2026). No network: the fixture is two speech records of the
site's MPSpeech list as the MacBook Air read them on 15 November 2026, cut
to the fields the reader asks for."""

import json
import os
import sqlite3
import sys
import unittest
from unittest import mock
from urllib.parse import parse_qs, urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import sk_parlamentsr as ps  # noqa: E402
from src import chamber_store as cs  # noqa: E402
from src import robots_guard as rg  # noqa: E402

FIXTURE = os.path.join(ROOT, "tests", "fixtures", "sk_parlamentsr", "page.json")
ON_GROUND = ("Ďakujem za slovo. Tento návrh zákona sa týka umelého prerušenia tehotenstva. "
             "Potraty a interrupcie nie sú riešením; chránime život od počatia. ") * 6


def payload():
    with open(FIXTURE, encoding="utf-8") as f:
        return json.load(f)


def item(vid, text, mp=1154, kind="Vystúpenie", day="2026-11-11"):
    return {"mp_name": "Gašpar, Tibor", "nrsr_mp_id": mp, "speech_date": day + "T10:00:00",
            "session_number": 61, "speech_type": kind, "speech_text": text,
            "video_url": "https://tv.nrsr.sk/archiv/schodza/9/61?id={0}".format(vid),
            "nrsr_speech_id": str(vid)}


class ParseTests(unittest.TestCase):
    def test_fixture_rows(self):
        rows, cursor = ps.parse_items(payload())
        self.assertIsNone(cursor)
        self.assertEqual([r["vid"] for r in rows], ["379580", "379579"])
        self.assertEqual(rows[0]["mp_id"], "1135")
        self.assertEqual(rows[0]["date"], "2026-11-11")

    def test_cursor_only_while_has_more(self):
        self.assertEqual(ps.parse_items({"items": [], "next_cursor": "c1", "has_more": True})[1],
                         "c1")
        self.assertIsNone(ps.parse_items({"items": [], "next_cursor": "c1",
                                          "has_more": False})[1])

    def test_list_url_asks_the_window_sorted_with_its_fields(self):
        qs = parse_qs(urlparse(ps.list_url("2026-10-16", "cur")).query)
        self.assertEqual(json.loads(qs["q"][0]), {"speech_date": {"$gte": "2026-10-16"}})
        self.assertEqual(qs["sort"], ["speech_date"])
        self.assertEqual(qs["cursor"], ["cur"])
        self.assertIn("nrsr_mp_id", qs["fields"][0])

    def test_chair_is_left_out(self):
        self.assertTrue(ps.is_chair({"type": "Vstup predsedajúceho"}))
        self.assertTrue(ps.is_chair({"type": ""}))
        self.assertFalse(ps.is_chair({"type": "Vystúpenie"}))

    def test_never_nrsr(self):
        self.assertNotIn("nrsr.sk", urlparse(ps.LIST).netloc)
        self.assertIsNone(rg.scope_refusal(ps.list_url("2026-10-16")))


class RunTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        cs.ensure_schema(self.conn, ("sk",))
        self.conn.execute("CREATE TABLE sk_members (mp_id INTEGER PRIMARY KEY, club TEXT)")
        self.conn.execute("INSERT INTO sk_members VALUES (1154, 'SMER - SD')")
        self.taxes = cs.load_taxonomies("sk")

    def run_on(self, pages):
        client = mock.Mock()
        client.get_json.side_effect = pages
        run = cs.Run("sk", self.conn, client, "2026-11-15", "2026-10-16",
                     mock.Mock(exhausted=lambda: False), self.taxes, log=lambda *a: None)
        return run, ps.run_window(run, "2026-10-16"), client

    def stored(self):
        return self.conn.execute("SELECT speech_id, person_id, party, debate, url FROM "
                                 "sk_speeches ORDER BY speech_id").fetchall()

    def test_stores_only_on_ground_with_member_and_credit(self):
        page = payload()
        page["items"].append(item(400001, ON_GROUND))
        page["items"].append(item(400002, "", day="2026-11-12"))          # text not yet
        page["items"].append(item(400003, ON_GROUND, kind="Vstup predsedajúceho"))
        run, got, _ = self.run_on([page])
        pages, listed, read, pending, at_end = got
        self.assertEqual((pages, listed, read, pending, at_end), (1, 4, 3, 1, True))
        rows = self.stored()
        self.assertEqual(len(rows), 1)
        sid, person, party, debate, url = rows[0]
        self.assertEqual(sid, "parlamentsr/400001")
        self.assertEqual(person, "1154")
        self.assertEqual(party, "SMER - SD")
        self.assertIn(ps.CREDIT, debate)
        self.assertIn("tv.nrsr.sk", url)
        self.assertEqual(run.gaps, 0)

    def test_follows_the_cursor(self):
        first = {"items": [item(400001, ON_GROUND)], "next_cursor": "c1", "has_more": True}
        second = {"items": [item(400004, ON_GROUND)], "next_cursor": None, "has_more": False}
        run, got, client = self.run_on([first, second])
        self.assertEqual(got[0], 2)
        self.assertIn("cursor=c1", client.get_json.call_args_list[1][0][0])
        self.assertEqual(len(self.stored()), 2)

    def test_a_speech_the_record_already_holds_is_not_stored_twice(self):
        self.conn.execute("INSERT INTO sk_speeches (speech_id, date, text) VALUES (?,?,?)",
                          ("61/400001", "2026-11-11", ON_GROUND))
        self.run_on([{"items": [item(400001, ON_GROUND)], "has_more": False}])
        self.assertEqual([r[0] for r in self.stored()], ["61/400001"])

    def test_an_unknown_member_keeps_no_id(self):
        self.run_on([{"items": [item(400001, ON_GROUND, mp=9999)], "has_more": False}])
        self.assertIsNone(self.stored()[0][1])

    def test_a_failed_page_is_a_gap(self):
        from src.http import FetchError
        run, got, _ = self.run_on([FetchError("u", "f", "s", 1, "timed out")])
        self.assertEqual(run.gaps, 1)
        self.assertFalse(got[4])

    def test_rerun_refreshes_in_place(self):
        page = {"items": [item(400001, ON_GROUND)], "has_more": False}
        self.run_on([page])
        self.run_on([page])
        self.assertEqual(len(self.stored()), 1)


class HistoryTests(RunTests):
    def test_first_run_starts_at_the_term(self):
        self.assertEqual(ps.history_since(self.conn), ps.TERM_START)

    def test_a_cut_run_resumes_from_the_last_day_and_a_whole_run_is_done(self):
        first = {"items": [item(400001, ON_GROUND, day="2025-03-04")], "next_cursor": "c1",
                 "has_more": True}
        client = mock.Mock()
        client.get_json.side_effect = [first]
        run = cs.Run("sk", self.conn, client, "2026-11-15", ps.TERM_START,
                     mock.Mock(exhausted=lambda: False), self.taxes, log=lambda *a: None)
        ps.run_window(run, ps.TERM_START, max_pages=1, history=True)
        self.assertEqual(ps.history_since(self.conn), "2025-03-04")
        client.get_json.side_effect = [{"items": [item(400002, ON_GROUND)], "has_more": False}]
        ps.run_window(run, "2025-03-04", history=True)
        self.assertIsNone(ps.history_since(self.conn))

    def test_a_failed_history_page_is_not_done(self):
        from src.http import FetchError
        client = mock.Mock()
        client.get_json.side_effect = [FetchError("u", "f", "s", 1, "timed out")]
        run = cs.Run("sk", self.conn, client, "2026-11-15", ps.TERM_START,
                     mock.Mock(exhausted=lambda: False), self.taxes, log=lambda *a: None)
        ps.run_window(run, ps.TERM_START, history=True)
        self.assertEqual(ps.history_since(self.conn), ps.TERM_START)


if __name__ == "__main__":
    unittest.main()
