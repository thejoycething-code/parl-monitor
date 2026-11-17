"""Slovakia's speeches from Parlament SR's export function
(tools/sk_parlamentsr_export.py, 17 November 2026). No network: pages are
built in the shape the Mini read on 17 November 2026 (keys of a record as
the probe listed them)."""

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

import sk_parlamentsr_export as ex  # noqa: E402
from src import chamber_store as cs  # noqa: E402
from src import robots_guard as rg  # noqa: E402

KEY = "test-key-not-real"
ON_GROUND = ("Ďakujem za slovo. Tento návrh zákona sa týka umelého prerušenia tehotenstva. "
             "Potraty a interrupcie nie sú riešením; chránime život od počatia. ") * 6


def rec(vid, text=ON_GROUND, mp=1154, kind="Vystúpenie", day="2026-02-03"):
    return {"record_id": "r{0}".format(vid), "nrsr_speech_id": str(vid),
            "speech_date": day + "T10:03:36", "speaker_name": "Gašpar, Tibor",
            "speaker_name_raw": None, "mp_id": "6a98", "mp_name": "Gašpar, Tibor",
            "nrsr_mp_id": mp, "match_status": None, "session_number": 46,
            "official_session_number": None, "session_info": "46. schôdza NR SR - 5.deň",
            "cpt": "1077", "speech_type": kind, "speech_text": text, "source": "NRSR",
            "source_url": None, "transcript_updated_at": None,
            "video_url": "http://tv.nrsr.sk/archiv/schodza/9/46?id={0}".format(vid),
            "archived": True, "created_date": "2026-09-18T10:18:06",
            "updated_date": "2026-09-18T10:18:06"}


def page(records, cursor=None, generated="2026-11-17T19:00:00.000Z"):
    return json.dumps({"ok": True, "generated_at": generated, "query": {}, "limit": 500,
                       "total_records": len(records), "returned_records": len(records),
                       "offset": 0, "next_offset": len(records), "has_more": bool(cursor),
                       "next_cursor": cursor, "duplicates_removed": 0, "records": records})


class UrlTests(unittest.TestCase):
    def test_filters_and_cursor_but_never_the_key(self):
        q = parse_qs(urlparse(ex.export_url(500, "c1", "2023-10-25", "2026-11-17")).query)
        self.assertEqual((q["limit"], q["cursor"], q["from_date"], q["to_date"]),
                         (["500"], ["c1"], ["2023-10-25"], ["2026-11-17"]))
        self.assertNotIn("updated_since", q)
        self.assertTrue(ex.EXPORT.endswith("/functions/speechesExport"))

    def test_the_endpoint_is_under_the_owners_written_permission(self):
        hits = [p for p in rg.PERMISSIONS if p.covers(ex.export_url(1))]
        self.assertEqual(len(hits), 1)
        self.assertIn("Zgibor", hits[0].granted_by)

    def test_records_parse_like_the_speeches_function(self):
        rows, cursor = ex.parse_records(json.loads(page([rec(360923)], "c2")))
        self.assertEqual(cursor, "c2")
        r = rows[0]
        self.assertEqual((r["vid"], r["date"], r["mp_id"], r["session"], r["speaker"]),
                         ("360923", "2026-02-03", "1154", 46, "Gašpar, Tibor"))
        self.assertIn("tv.nrsr.sk", r["url"])
        self.assertEqual(ex.parse_records(json.loads(page([rec(1)], None)))[1], None)


class RunTests(unittest.TestCase):
    TODAY = "2026-11-17"

    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        cs.ensure_schema(self.conn, ("sk",))
        self.conn.execute("CREATE TABLE sk_members (mp_id INTEGER PRIMARY KEY, club TEXT)")
        self.conn.execute("INSERT INTO sk_members VALUES (1154, 'SMER - SD')")
        self.taxes = cs.load_taxonomies("sk")

    def run_on(self, pages, exhausted=lambda: False, **window):
        client = mock.Mock()
        client.get_text.side_effect = pages
        run = cs.Run("sk", self.conn, client, self.TODAY, "2023-10-25",
                     mock.Mock(exhausted=exhausted, disclose=lambda *a: ""), self.taxes,
                     log=lambda *a: None)
        return run, ex.read_export(run, KEY, **window), client

    def stored(self):
        return [r[0] for r in self.conn.execute(
            "SELECT speech_id FROM sk_speeches ORDER BY speech_id")]

    def test_follows_the_cursor_to_the_end_storing_on_ground_only(self):
        first = page([rec(1), rec(2, text="Ďakujem. Hovorím o cestách a mostoch. " * 20),
                      rec(3, kind="Vstup predsedajúceho")], "c1")
        second = page([rec(4, text=None, day="2026-02-04"), rec(5, day="2026-02-05")])
        run, got, client = self.run_on([first, second], from_date="2026-02-01")
        pages, listed, read, pending, at_end, last_day, generated = got
        self.assertEqual((pages, listed, read, pending, at_end, last_day),
                         (2, 4, 3, 1, True, "2026-02-05"))
        self.assertEqual(generated, "2026-11-17T19:00:00.000Z")
        self.assertEqual(self.stored(), ["parlamentsr/1", "parlamentsr/5"])
        self.assertIn("cursor=c1", client.get_text.call_args_list[1][0][0])
        self.assertEqual(run.gaps, 0)
        debate = self.conn.execute("SELECT debate FROM sk_speeches").fetchone()[0]
        self.assertIn("Parlament SR / Civis Actum", debate)

    def test_the_key_goes_in_a_header_only(self):
        _, _, client = self.run_on([page([rec(1)])], updated_since="2026-11-10T00:00:00Z")
        args, kwargs = client.get_text.call_args
        self.assertNotIn(KEY, args[0])
        self.assertIn("updated_since=", args[0])
        self.assertEqual(kwargs["headers"]["x-api-key"], KEY)

    def test_a_speech_another_source_holds_is_not_stored_twice(self):
        self.conn.execute("INSERT INTO sk_speeches (speech_id, date, person_id, speaker, text) "
                          "VALUES (?,?,?,?,?)", ("nrsr-steno-hf/nrsr_steno_sk_1_1", "2026-02-03",
                                                 "1154", "Gašpar, Tibor", ON_GROUND))
        self.conn.execute("INSERT INTO sk_speeches (speech_id, date, text) VALUES (?,?,?)",
                          ("46/7", "2026-02-03", ON_GROUND))
        other = ("Vážený pán predseda, k rodine a manželstvu a k ochrane nenarodeného "
                 "dieťaťa chcem povedať, že potraty treba obmedziť. ") * 5
        self.run_on([page([rec(6), rec(7), rec(8, text=other)])], from_date="2026-02-01")
        self.assertEqual([s for s in self.stored() if s.startswith("parlamentsr/")],
                         ["parlamentsr/8"])

    def test_rerun_refreshes_in_place(self):
        p = page([rec(1)])
        self.run_on([p], from_date="2026-02-01")
        self.run_on([p], from_date="2026-02-01")
        self.assertEqual(self.stored(), ["parlamentsr/1"])

    def test_a_refusal_or_failure_is_a_gap_without_the_key(self):
        from src.http import FetchError
        run, got, _ = self.run_on([json.dumps({"ok": False, "error": "bad from_date"})],
                                  from_date="x")
        self.assertEqual((run.gaps, got[4]), (1, False))
        run, got, _ = self.run_on([FetchError("u", "f", "s", 1, "timed out " + KEY)],
                                  from_date="2026-02-01")
        self.assertEqual(run.gaps, 1)
        rows = self.conn.execute("SELECT * FROM sk_gaps").fetchall() if self.conn.execute(
            "SELECT name FROM sqlite_master WHERE name='sk_gaps'").fetchone() else []
        self.assertNotIn(KEY, " ".join(str(r) for r in rows))

    def test_a_run_out_of_time_names_the_day_to_resume_from(self):
        calls = iter([False, True])
        run, got, _ = self.run_on([page([rec(1, day="2024-03-05")], "c1")],
                                  exhausted=lambda: next(calls), from_date="2023-10-25")
        self.assertFalse(got[4])
        self.assertEqual(run.gaps, 1)

    def test_the_watermark_round_trips(self):
        self.assertIsNone(ex.watermark(self.conn))
        ex.set_watermark(self.conn, self.TODAY, "2026-11-17T19:00:00.000Z")
        self.assertEqual(ex.watermark(self.conn), "2026-11-17T19:00:00.000Z")


class MainTests(unittest.TestCase):
    def test_no_key_asks_nothing(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"SK_PARLAMENTSR_KEY": ""}), \
                mock.patch("src.http.HttpClient._fetch", side_effect=AssertionError("asked")):
            self.assertEqual(ex.main(["--db", os.path.join(d, "t.db"),
                                      "--raw-dir", os.path.join(d, "raw")]), 3)


if __name__ == "__main__":
    unittest.main()
