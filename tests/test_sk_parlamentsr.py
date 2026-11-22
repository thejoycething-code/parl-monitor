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

    def test_api_url_carries_limit_and_cursor_but_never_the_key(self):
        url = ps.api_url(50, "cur")
        qs = parse_qs(urlparse(url).query)
        self.assertEqual(qs, {"limit": ["50"], "cursor": ["cur"]})
        self.assertTrue(url.startswith(ps.API + "?"))
        self.assertNotIn("key", url)

    def test_chair_is_left_out(self):
        self.assertTrue(ps.is_chair({"type": "Vstup predsedajúceho"}))
        self.assertTrue(ps.is_chair({"type": ""}))
        self.assertFalse(ps.is_chair({"type": "Vystúpenie"}))

    def test_never_nrsr(self):
        self.assertNotIn("nrsr.sk", urlparse(ps.API).netloc)
        self.assertIsNone(rg.scope_refusal(ps.api_url(2)))

    def test_the_endpoint_is_under_the_owners_written_permission(self):
        self.assertIsNotNone(rg.permission_for(ps.api_url(2)))


KEY = "speeches_test_key"


def page(items, cursor=None):
    return json.dumps({"count": len(items), "items": items, "next_cursor": cursor,
                       "has_more": bool(cursor), "limit": len(items)})


class RunTests(unittest.TestCase):
    TODAY = "2026-11-15"

    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        cs.ensure_schema(self.conn, ("sk",))
        self.conn.execute("CREATE TABLE sk_members (mp_id INTEGER PRIMARY KEY, club TEXT)")
        self.conn.execute("INSERT INTO sk_members VALUES (1154, 'SMER - SD')")
        self.taxes = cs.load_taxonomies("sk")

    def run_on(self, pages, since="2026-10-16"):
        client = mock.Mock()
        client.get_text.side_effect = pages
        run = cs.Run("sk", self.conn, client, self.TODAY, since,
                     mock.Mock(exhausted=lambda: False), self.taxes, log=lambda *a: None)
        return run, ps.run_window(run, since, KEY), client

    def stored(self):
        return self.conn.execute("SELECT speech_id, person_id, party, debate, url FROM "
                                 "sk_speeches ORDER BY speech_id").fetchall()

    def test_stores_only_on_ground_with_member_and_credit(self):
        p = payload()
        p["items"].append(item(400001, ON_GROUND))
        p["items"].append(item(400002, "", day="2026-11-12"))          # text not yet
        p["items"].append(item(400003, ON_GROUND, kind="Vstup predsedajúceho"))
        run, got, _ = self.run_on([json.dumps(p)])
        pages, listed, read, pending, at_end, frontier = got
        self.assertEqual((pages, listed, read, pending, at_end), (1, 4, 3, 1, True))
        self.assertEqual(frontier, "2026-11-11")
        rows = self.stored()
        self.assertEqual(len(rows), 1)
        sid, person, party, debate, url = rows[0]
        self.assertEqual(sid, "parlamentsr/400001")
        self.assertEqual(person, "1154")
        self.assertEqual(party, "SMER - SD")
        self.assertIn(ps.CREDIT, debate)
        self.assertIn("tv.nrsr.sk", url)
        self.assertEqual(run.gaps, 0)

    def test_the_key_goes_in_a_header_only(self):
        _, _, client = self.run_on([page([item(400001, ON_GROUND)])])
        args, kwargs = client.get_text.call_args
        self.assertNotIn(KEY, args[0])
        self.assertEqual(kwargs["headers"]["x-api-key"], KEY)

    def test_follows_the_cursor_newest_first_until_since(self):
        first = page([item(400005, ON_GROUND, day="2026-11-12")], "c1")
        second = page([item(400004, ON_GROUND, day="2026-11-01"),
                       item(400003, ON_GROUND, day="2026-10-10")], "c2")   # older than since
        run, got, client = self.run_on([first, second])
        self.assertEqual(got[0], 2)
        self.assertTrue(got[4])
        self.assertIn("cursor=c1", client.get_text.call_args_list[1][0][0])
        self.assertEqual([r[0] for r in self.stored()], ["parlamentsr/400004", "parlamentsr/400005"])
        self.assertEqual(client.get_text.call_count, 2)

    def test_every_record_returned_is_counted_against_the_week(self):
        self.run_on([page([item(400001, ON_GROUND), item(400002, ON_GROUND)])])
        self.assertEqual(ps.used_this_week(self.conn, self.TODAY), 2)
        # a record from eight days ago no longer counts
        self.assertEqual(ps.used_this_week(self.conn, "2026-11-22"), 0)

    def test_pages_never_ask_past_the_allowance_and_a_spent_week_is_a_gap(self):
        ps.spend(self.conn, "2026-11-12", ps.WEEKLY_CAP - 3)
        run, got, client = self.run_on([page([item(400001, ON_GROUND)] * 3, "c1")])
        self.assertIn("limit=3", client.get_text.call_args_list[0][0][0])
        self.assertEqual(client.get_text.call_count, 1)
        self.assertEqual(run.gaps, 1)
        self.assertFalse(got[4])

    def test_nothing_is_asked_when_the_week_is_already_spent(self):
        ps.spend(self.conn, self.TODAY, ps.WEEKLY_CAP)
        run, got, client = self.run_on([])
        self.assertEqual(client.get_text.call_count, 0)
        self.assertEqual(run.gaps, 1)

    def test_default_since_follows_the_text_frontier(self):
        self.assertEqual(ps.default_since(self.conn, self.TODAY), "2026-10-25")
        self.run_on([page([item(400001, ON_GROUND, day="2026-11-11")])])
        self.assertEqual(ps.default_since(self.conn, self.TODAY), "2026-11-08")

    def test_a_speech_the_record_already_holds_is_not_stored_twice(self):
        self.conn.execute("INSERT INTO sk_speeches (speech_id, date, text) VALUES (?,?,?)",
                          ("61/400001", "2026-11-11", ON_GROUND))
        self.run_on([page([item(400001, ON_GROUND)])])
        self.assertEqual([r[0] for r in self.stored()], ["61/400001"])

    def test_an_unknown_member_keeps_no_id(self):
        self.run_on([page([item(400001, ON_GROUND, mp=9999)])])
        self.assertIsNone(self.stored()[0][1])

    def test_a_failed_page_is_a_gap_without_the_key(self):
        from src.http import FetchError
        run, got, _ = self.run_on([FetchError("u", "f", "s", 1, "timed out " + KEY)])
        self.assertEqual(run.gaps, 1)
        self.assertFalse(got[4])
        details = " ".join(str(r) for r in self.conn.execute("SELECT * FROM sk_gaps").fetchall()) \
            if self.conn.execute("SELECT name FROM sqlite_master WHERE name='sk_gaps'").fetchone() else ""
        self.assertNotIn(KEY, details)

    def test_rerun_refreshes_in_place(self):
        p = page([item(400001, ON_GROUND)])
        self.run_on([p])
        self.run_on([p])
        self.assertEqual(len(self.stored()), 1)


class MainTests(unittest.TestCase):
    def test_no_key_asks_nothing(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {ps.KEY_ENV: ""}), \
                mock.patch("src.http.HttpClient._fetch", side_effect=AssertionError("asked")):
            self.assertEqual(ps.main(["--db", os.path.join(d, "t.db"),
                                      "--raw-dir", os.path.join(d, "raw")]), 3)


if __name__ == "__main__":
    unittest.main()
