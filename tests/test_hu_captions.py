"""src/hu_captions.py on a slice of the 7 December 2026 sitting's YouTube captions."""
import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import chamber_store as cs, hu_captions as hc  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "hu_captions", "2026-12-07-tIhCo7HvAEs-slice.json")
MEMBERS = [("m1", "Toroczkai László"), ("m2", "Dr. Rétvári Bence"), ("m3", "Bóka János"),
           ("m4", "Bujdosó Andrea"), ("m5", "Magyar Péter")]


def words():
    with open(FIX, encoding="utf-8") as fh:
        return [tuple(w) for w in json.load(fh)]


class SpeechesTest(unittest.TestCase):
    def setUp(self):
        self.sp = hc.speeches(words(), hc.member_index(MEMBERS))

    def test_handover_names_the_speaker_with_case_ending(self):
        # "megadom a szót Rétvári Bencének", "... Bóka János frakcióvezetőnek"
        names = [s["speaker"] for s in self.sp]
        self.assertIn("Rétvári Bence", names)
        self.assertIn("Bóka János", names)
        self.assertEqual(self.sp[0]["member_id"], "m1")          # Toroczkai Lászlónak

    def test_speech_text_is_the_speakers_turn_only(self):
        first = self.sp[0]["text"]
        self.assertTrue(first.startswith("Köszönöm a szót"))
        self.assertNotIn(">>", first)
        self.assertGreater(len(first), 1000)

    def test_unknown_name_stays_unnamed(self):
        self.assertEqual(hc.speaker_in("megadom a szót Kovács Elemérnek, parancsoljon",
                                       hc.member_index(MEMBERS)), (None, None))


class VotesTest(unittest.TestCase):
    def setUp(self):
        self.v = hc.votes(words())

    def test_totals_and_outcome(self):
        first = self.v[0]                                        # the interpellation answer
        self.assertEqual((first["yes"], first["no"], first["abstain"], first["passed"]), (112, 48, 0, 1))
        self.assertIn("interpellációra", first["text"])

    def test_spelled_numbers_and_not_upheld(self):
        hit = [v for v in self.v if v["yes"] == 7]
        self.assertEqual((hit[0]["no"], hit[0]["abstain"], hit[0]["passed"]), (128, 43, 0))

    def test_tartozkodas_nelkul_is_zero(self):
        hit = [v for v in self.v if v["yes"] == 170]
        self.assertEqual((hit[0]["no"], hit[0]["abstain"]), (6, 0))


class StoreTest(unittest.TestCase):
    def test_store_keeps_its_own_table_and_first_seen(self):
        conn = sqlite3.connect(":memory:")
        hc.ensure_schema(conn)
        items = [{"kind": "vote", "at_s": 1.0, "yes": 1, "no": 2, "abstain": 0, "passed": 0, "text": "x"},
                 {"kind": "speech", "at_s": 0.5, "speaker": "A B", "member_id": "m", "text": "y"}]
        ours = hc.store(conn, "vid", "2026-12-07", items, lambda r: cs.Match(["abortion"] if r["kind"] == "vote" else []),
                        "2026-12-13")
        self.assertEqual(ours, 1)
        hc.store(conn, "vid", "2026-12-07", items, lambda r: None, "2026-12-14")
        rows = conn.execute("SELECT seq, kind, first_seen FROM hu_caption_record ORDER BY seq").fetchall()
        self.assertEqual(rows, [(0, "speech", "2026-12-13"), (1, "vote", "2026-12-13")])

    def test_official_days_skip(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE hu_divisions (date TEXT)")
        conn.execute("INSERT INTO hu_divisions VALUES ('2026-12-07')")
        self.assertEqual(hc.official_days(conn, "2026-12-01"), {"2026-12-07"})


class ToolTest(unittest.TestCase):
    def test_plenaries_from_titles(self):
        import datetime
        import hu_captions as tool
        listed = [("a", "2026. december 16. - Az Országgyűlés ülésének élő közvetítése"),
                  ("b", "2026. december 8. - A Törvényalkotási Bizottság ülése"),
                  ("c", "2026. december 7. - Az Országgyűlés ülésének élő közvetítése")]
        got = tool.plenaries(listed, datetime.date(2026, 12, 1), datetime.date(2026, 12, 12))
        self.assertEqual(got, [(datetime.date(2026, 12, 7), "c")])


if __name__ == "__main__":
    unittest.main()


class EditionTest(unittest.TestCase):
    def test_caption_votes_only_for_days_without_official_record(self):
        from src.editions import hu as ed
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        hc.ensure_schema(conn)
        conn.execute("CREATE TABLE hu_divisions (date TEXT)")
        conn.execute("INSERT INTO hu_divisions VALUES ('2026-12-08')")
        for day, seq in (("2026-12-07", 0), ("2026-12-08", 1)):
            conn.execute("INSERT INTO hu_caption_record (video, seq, date, kind, at_s, text, yes, no, abstain, "
                         "passed, areas, matched_terms, tier) VALUES ('v', ?, ?, 'vote', 75.4, "
                         "'Kérdezem az Országgyűlést ... abortusz ...', 50, 128, 0, 0, '[\"abortion\"]', "
                         "'[\"abortusz\"]', 1)", (seq, day))
        got = ed.caption_votes(conn, "2026-12-01", "2026-12-12")
        self.assertEqual(len(got), 1)
        self.assertIn("t=75s", got[0]["url"])
        self.assertTrue(any("Provisional" in ln for ln in got[0]["lines"]))
        self.assertNotIn("—", json.dumps(got, ensure_ascii=False))


class EditionSpeechesTest(unittest.TestCase):
    def test_one_item_per_day_without_official_speeches(self):
        from src.editions import hu as ed
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        hc.ensure_schema(conn)
        conn.execute("CREATE TABLE hu_speeches (date TEXT)")
        for seq in (0, 1):
            conn.execute("INSERT INTO hu_caption_record (video, seq, date, kind, at_s, speaker, text, areas, tier, "
                         "excerpt) VALUES ('v', ?, '2026-12-07', 'speech', 18024, 'Toroczkai László', 't', "
                         "'[\"abortion\"]', 1, 'az isztambuli egyezmény ...')", (seq,))
        got = ed.caption_speeches(conn, "2026-12-01", "2026-12-12")
        self.assertEqual(len(got), 1)
        self.assertEqual(len([ln for ln in got[0]["lines"] if ln.startswith("Toroczkai")]), 2)
