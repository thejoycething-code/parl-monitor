"""src/mp_brief.py: one-page briefings and live bills' target lists (Chris, 22 November 2026)."""
import datetime
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import mcp_profiles, mp_brief  # noqa: E402

TODAY = datetime.date(2026, 11, 22)
D = datetime.date.fromisoformat


def vote(day, bill, verdict, areas, reb=False, word="Aye"):
    return {"d": day, "bill": bill, "stage": "Second Reading", "word": word, "party": "Lab", "v": verdict,
            "auto": False, "reb": reb, "u": "https://votes/" + day, "a": areas}


def said(day, stance, kind="debate", line="Spoke on the Terminally Ill Adults Bill", ref=None):
    return (D(day), stance, {"date": day, "kind": kind, "ref": ref or "hansard:" + day, "line": line,
                             "stance": stance, "platform": "X" if kind == "post" else None})


SWING = {  # speaks with us on assisted dying, votes against; rebelled once
    "key": "101", "name": "Sam Swing", "party": "Labour", "seat": "Northtown",
    "votes": [vote("2025-06-20", "Terminally Ill Adults (End of Life) Bill", "bad", [2], reb=True),
              vote("2024-11-29", "Terminally Ill Adults (End of Life) Bill", "bad", [2])],
    "words": {2: [said("2026-10-01", 2, "post", "Palliative care first", "https://x.com/s/status/1"),
                  said("2025-05-01", 2)]},
    "chips": [["Assisted dying", "0"]], "said": [], "on_record": [], "ads": None,
}
ALLY = {"key": "102", "name": "Alex Ally", "party": "Conservative", "seat": "Southtown",
        "votes": [vote("2025-06-20", "Terminally Ill Adults (End of Life) Bill", "good", [2], word="No"),
                  vote("2024-11-29", "Terminally Ill Adults (End of Life) Bill", "good", [2], word="No")],
        "words": {}, "chips": [], "said": [], "on_record": [], "ads": None}
FIRM = {"key": "103", "name": "Fran Firm", "party": "Green", "seat": "Westtown",
        "votes": [vote("2025-06-20", "Terminally Ill Adults (End of Life) Bill", "bad", [2])],
        "words": {}, "chips": [], "said": [], "on_record": [], "ads": None}
CHAMBER = {"slug": "mps", "label": "MPs", "title": "Member of Parliament", "people": [SWING, ALLY, FIRM]}


class OpeningTests(unittest.TestCase):
    def test_words_against_votes_and_a_rebellion_are_openings(self):
        kinds = [k for _w, k, _s in mp_brief.openings(SWING, today=TODAY)]
        self.assertEqual(kinds[0], "said-with")
        self.assertIn("rebel", kinds)
        self.assertIn("recent", kinds)              # posted within 90 days

    def test_a_firm_opponent_and_a_firm_ally_have_none(self):
        self.assertEqual(mp_brief.openings(FIRM, today=TODAY), [])
        self.assertEqual(mp_brief.openings(ALLY, today=TODAY), [])
        self.assertTrue(mp_brief.ally(ALLY))
        self.assertFalse(mp_brief.ally(SWING))

    def test_a_mixed_record(self):
        p = dict(FIRM, votes=FIRM["votes"] + [vote("2024-11-29", "Terminally Ill Adults (End of Life) Bill", "good", [2])])
        self.assertEqual(mp_brief.openings(p, today=TODAY)[0][1], "mixed")


class BriefTests(unittest.TestCase):
    def test_one_page_with_the_record_and_the_draft_note(self):
        md = mp_brief.brief(SWING, CHAMBER, TODAY)
        self.assertTrue(md.startswith("# Sam Swing\n"))
        self.assertIn("Member of Parliament, Labour, Northtown.", md)
        self.assertIn("5CA: Assisted dying 0 (draft).", md)
        self.assertIn("Against us on Assisted dying (0 of 2 votes with us).", md)
        self.assertIn("| Assisted dying | 0 | 2 | 2 | 0 |", md)
        self.assertIn("## Openings", md)
        self.assertIn("## Recent posts on our issues", md)
        self.assertIn("https://x.com/s/status/1", md)
        self.assertIn("never a charge", md)
        self.assertNotIn("—", md)              # no em dashes
        self.assertLess(len(md.splitlines()), 70)

    def test_an_empty_record_still_briefs(self):
        md = mp_brief.brief({"key": "9", "name": "New Member", "votes": [], "words": {}}, CHAMBER, TODAY)
        self.assertIn("Nothing on our ground recorded yet.", md)


class TargetTests(unittest.TestCase):
    def store(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE bills_board (bill_id INTEGER, title TEXT, house TEXT, stage TEXT, "
                     "next_key_date TEXT, areas TEXT, status TEXT)")
        conn.executemany("INSERT INTO bills_board VALUES (?, ?, ?, ?, ?, ?, ?)", [
            (4157, "Terminally Ill Adults (End of Life) Bill", "Commons", "2nd reading", "2026-12-05", "2", "live"),
            (4254, "Immigration and Asylum Bill", "Commons", "Report stage", None, "11", "live"),   # hidden area
            (4000, "Old Bill", "Commons", "Royal Assent", None, "2", "closed")])
        return conn

    def test_live_bills_with_scored_issues_only(self):
        self.assertEqual([b["bill_id"] for b in mp_brief.live_bills(self.store())], [4157])
        self.assertEqual(mp_brief.bill_areas("[6, 9]"), [6, 9])

    def test_a_target_list_ranks_the_persuadable_and_lists_allies(self):
        lists = mp_brief.target_lists(self.store(), [CHAMBER], TODAY)
        title, md = lists[4157]
        self.assertIn("## Persuadable (1)", md)
        self.assertIn("| 1 | Sam Swing | Labour | Northtown |  | 0 / 2 |", md)
        self.assertIn("Aye at Second Reading (2025-06-20, against us)", md)
        self.assertIn("## Allies to mobilise (1)", md)
        self.assertIn("| Alex Ally |", md)
        self.assertNotIn("Fran Firm", md)
        self.assertIn("next on 2026-12-05", md)


class WriteTests(unittest.TestCase):
    def test_briefings_and_targets_sit_beside_the_profiles(self):
        out = tempfile.mkdtemp()
        conn = TargetTests().store()
        orig_g, orig_a = mcp_profiles.gather, mp_brief.attach
        mcp_profiles.gather = lambda conn, today, site: {"uk": [(CHAMBER, CHAMBER["people"])]}
        mp_brief.attach = lambda conn, chambers: None
        try:
            mcp_profiles.write(out, conn, TODAY, None, log=lambda *_: None)
        finally:
            mcp_profiles.gather, mp_brief.attach = orig_g, orig_a
        self.assertEqual(sorted(os.listdir(os.path.join(out, "uk-brief"))),
                         ["mps-101.md", "mps-102.md", "mps-103.md"])
        self.assertEqual(sorted(os.listdir(os.path.join(out, "uk-targets"))), ["bill-4157.md", "outcomes.md"])
        self.assertIn("mps-101.md", os.listdir(os.path.join(out, "uk")))


if __name__ == "__main__":
    unittest.main()
