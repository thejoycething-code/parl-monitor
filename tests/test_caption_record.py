"""src/caption_record.py on slices of Yukon's 25 November and Portugal's 10 December 2026 sitting captions."""
import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import caption_record as cr, chamber_store as cs  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "caption_record")


def words(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as fh:
        return [tuple(w) for w in json.load(fh)]


YT = [("kl", "Member A", "Kluane"), ("mv", "Member B", "Mountain View"), ("rs", "Member C", "Riverdale South"),
      ("wc", "Member D", "Whitehorse Centre")]
PT = [("1", "André Ventura", None), ("2", "José Luís Carneiro", None), ("3", "Mariana Leitão", None)]


class TurnsTest(unittest.TestCase):
    def test_yukon_by_riding(self):
        w = words("ca-yt-2026-11-25-alghbQyJwf4-slice.json")
        got = cr.member_turns("ca-yt", w, YT)
        keys = [k for _a, _b, k, _n in got]
        self.assertIn("mv", keys)
        self.assertIn("kl", keys)
        mv = [t for t in got if t[2] == "mv"][0]
        self.assertIn("16 days of activism", cr.text_between(w, mv[0], mv[1]))

    def test_portugal_by_name(self):
        w = words("pt-2026-12-10-L6VNisGaFqs-slice.json")
        got = cr.member_turns("pt", w, PT)
        self.assertEqual(got[0][3], "André Ventura")
        self.assertNotIn(">>", cr.text_between(w, got[0][0], got[0][1]))


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        cr.ensure_schema(self.conn)

    def test_store_short_turns_dropped_and_first_seen_kept(self):
        w = [(float(i), "palavra%d" % i) for i in range(200)]
        turns = [(0.0, 5.0, "1", "A"), (10.0, 120.0, "2", "B")]
        hit = lambda text: cs.Match(["1"], ["x"], 1, "ex")
        self.assertEqual(cr.store(self.conn, "pt", "v", "2026-12-10", turns, w, hit, "2026-12-13"), (1, 1))
        cr.store(self.conn, "pt", "v", "2026-12-10", turns, w, lambda t: None, "2026-12-14")
        self.assertEqual(self.conn.execute("SELECT member_key, first_seen, areas FROM caption_record").fetchall(),
                         [("2", "2026-12-13", None)])

    def test_written_days_and_edition(self):
        self.conn.execute("CREATE TABLE pt_speeches (speech_id TEXT, date TEXT)")
        self.conn.execute("INSERT INTO pt_speeches VALUES ('int:1', '2026-12-10'), ('dar:2', '2026-12-09')")
        self.assertEqual(cr.written_days(self.conn, "pt", "2026-12-01"), {"2026-12-09"})
        for day in ("2026-12-09", "2026-12-10"):
            self.conn.execute("INSERT INTO caption_record (cc, video, seq, date, kind, at_s, member_key, speaker, "
                              "text, areas, tier, excerpt) VALUES ('pt', 'v', ?, ?, 'speech', 12, '1', "
                              "'André Ventura', 't', '[\"1\"]', 1, 'aborto ...')", (int(day[-2:]), day))
        self.conn.row_factory = sqlite3.Row
        got = cr.edition_items(self.conn, "pt", "2026-12-01", "2026-12-12")
        self.assertEqual([it["date"] for it in got], ["2026-12-10"])
        self.assertTrue(any("Provisional" in ln for ln in got[0]["lines"]))
        self.assertEqual(cr.edition_items(self.conn, "nl", "2026-12-01", "2026-12-12"), [])


class ToolTest(unittest.TestCase):
    def test_sittings_filter_and_dates(self):
        import datetime
        import caption_record as tool
        listed = [("a", "2026 12 10 - Reunião Plenária"), ("b", "2026 12 10 - Audição da Ministra da Saúde"),
                  ("c", "2026 12 09 - Reunião Plenária")]
        got = tool.sittings("pt", listed, datetime.date(2026, 12, 10), datetime.date(2026, 12, 12))
        self.assertEqual(got, [(datetime.date(2026, 12, 10), "a")])


if __name__ == "__main__":
    unittest.main()
