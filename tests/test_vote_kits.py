"""Vote-day sheets and after-the-vote kits (D2, D3; src/vote_kits.py, 22 November 2026)."""

import datetime
import json
import os
import shutil
import sqlite3
import tempfile
import unittest

from src import db, vote_kits
from src.ingest.divisions import Division, Voter

TODAY = datetime.date(2026, 11, 23)


def store():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE bills_board (bill_id INTEGER, title TEXT, house TEXT, stage TEXT, next_key_date TEXT, "
                 "areas TEXT, status TEXT)")
    conn.execute("CREATE TABLE uk_bill_stages (id INTEGER, bill_id INTEGER, description TEXT, house TEXT, sort_order INTEGER, "
                 "sittings TEXT)")
    conn.execute("CREATE TABLE members (id INTEGER PRIMARY KEY, name TEXT, party TEXT, seat TEXT, house TEXT)")
    conn.execute(db.TARGET_SNAPSHOTS_SQL)
    conn.execute("INSERT INTO bills_board VALUES (4157, 'Health Bill', 'Commons', 'Report stage', '2026-11-25', '[3]', 'live')")
    conn.execute("INSERT INTO bills_board VALUES (9, 'Dead Bill', 'Commons', 'Report stage', NULL, '[3]', 'fallen')")
    conn.executemany("INSERT INTO uk_bill_stages VALUES (?, ?, ?, ?, ?, ?)", [
        (1, 4157, "Committee stage", "Commons", 1, json.dumps(["2026-11-24"])),     # no vote on the bill
        (2, 4157, "Report stage", "Commons", 2, json.dumps(["2026-11-25", "2026-12-20"])),
        (3, 4157, "Third reading", "Commons", 3, json.dumps(["2026-11-25"])),
        (4, 9, "Report stage", "Commons", 1, json.dumps(["2026-11-24"]))])
    conn.executemany("INSERT INTO target_snapshots (bill_id, member_id, snapped_on, kind, score) VALUES (?, ?, ?, ?, ?)", [
        (4157, 1, "2026-11-16", "persuadable", 5), (4157, 2, "2026-11-16", "persuadable", 3),
        (4157, 3, "2026-11-16", "persuadable", 2),
        (4157, 10, "2026-11-16", "ally", None), (4157, 11, "2026-11-16", "ally", None),
        (4157, 12, "2026-11-16", "ally", None), (4157, 13, "2026-11-16", "ally", None)])
    conn.execute("INSERT INTO members VALUES (3, 'Absent Member', 'Lab', 'Somewhere', 'Commons')")
    return conn


def person(key, name, votes, said=()):
    return {"key": str(key), "name": name, "party": "Labour", "seat": "Seat " + str(key), "votes": votes,
            "said": list(said), "words": {}, "supporters": 120}


def vote(v, bill="Assisted Dying Bill", stage="Second Reading", d="2026-01-01"):
    return {"d": d, "bill": bill, "stage": stage, "word": "Aye", "v": v, "a": [3], "reb": False}


class UpcomingTests(unittest.TestCase):
    def test_votable_sittings_on_live_bills_only(self):
        got = vote_kits.upcoming(store(), TODAY)
        self.assertEqual([(b["bill_id"], d, st) for b, d, _h, st in got],
                         [(4157, "2026-11-25", "Report stage and third reading")])

    def test_window(self):
        self.assertEqual(vote_kits.upcoming(store(), datetime.date(2026, 11, 1)), [])


class SheetTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        self.people = [
            person(1, "Swing Member", [vote("good"), vote("bad", d="2026-02-01"), vote("good", d="2026-03-01"),
                                      vote("bad", d="2026-04-01")],
                   said=[("We must get the Health Bill right for patients.", "2026-10-01", "Health Bill", "x",
                          "https://hansard.parliament.uk/x")]),
            person(10, "Ally Member", [vote("good"), vote("good", d="2026-02-01")]),
            person(20, "Nobody", [])]
        self.site = tempfile.mkdtemp()
        self.marks = tempfile.mkdtemp()
        self.feed = tempfile.mkdtemp()

    def tearDown(self):
        for d in (self.site, self.marks, self.feed):
            shutil.rmtree(d, ignore_errors=True)

    def test_sheet_lists_persuadable_words_and_allies(self):
        bill, when, house, stage = vote_kits.upcoming(self.conn, TODAY)[0]
        page = vote_kits.sheet(bill, self.people, when, stage, TODAY, asks={1: "ask approved"})
        self.assertIn("Vote day · Wednesday 25 November 2026", page)
        self.assertIn("Swing Member", page)
        self.assertIn("We must get the Health Bill right", page)
        self.assertIn("ask approved", page)
        self.assertIn("/politicians/mps/10.html", page)          # the ally, linked
        self.assertNotIn("Nobody", page)
        self.assertNotIn("—", page)

    def test_build_writes_pages_and_one_today_line(self):
        from src import today_feed
        old = today_feed.FEED_DIR
        today_feed.FEED_DIR = self.feed
        os.environ["TODAY_PAGE"] = "1"
        try:
            chambers = [{"slug": "mps", "people": self.people}]
            paths = vote_kits.build(self.site, self.conn, chambers, TODAY, marker_dir=self.marks)
            again = vote_kits.build(self.site, self.conn, chambers, TODAY, marker_dir=self.marks)
        finally:
            today_feed.FEED_DIR = old
            os.environ.pop("TODAY_PAGE", None)
        self.assertEqual(paths, ["vote-day/2026-11-25-health-bill.html"])
        self.assertEqual(again, paths)
        self.assertTrue(os.path.exists(os.path.join(self.site, paths[0])))
        self.assertEqual(len([f for f in os.listdir(self.marks) if f.endswith(".announced")]), 1)


def division(ayes, noes, title="Health Bill: Report Stage: New Clause 1"):
    return Division(id=777, house="Commons", number=1, title=title, date=datetime.date(2026, 11, 25),
                    aye_count=ayes, no_count=noes)


class AfterVoteTests(unittest.TestCase):
    def voters(self, ally_side="no"):
        other = "aye" if ally_side == "no" else "no"
        v = [Voter(member_id=m, name="Ally {0}".format(m), party="Con", seat="", vote=ally_side) for m in (10, 11, 12)]
        v.append(Voter(member_id=13, name="Ally 13", party="Con", seat="", vote=other))
        v.append(Voter(member_id=1, name="Swing One", party="Lab", seat="", vote=ally_side))
        v.append(Voter(member_id=2, name="Swing Two", party="Lab", seat="", vote=other))
        return v

    def test_lobby_read_from_allies_and_forecast(self):
        kit = vote_kits.after_vote(store(), division(300, 200), self.voters("no"))
        self.assertIn("Our lobby, read from the allies: **No**", kit)
        self.assertIn("| Swing One | Lab | No | came our way |", kit)
        self.assertIn("| Swing Two | Lab | Aye | not this time |", kit)
        self.assertIn("| Absent Member | Lab | did not vote | no vote recorded |", kit)
        self.assertIn("| Ally 13 | Con | Aye | broke away |", kit)
        self.assertIn("Of the persuadable: 1 voted with us, 1 against, 1 did not vote.", kit)
        self.assertIn("Disappointed (use this one)", kit)        # Ayes won; we were the Noes
        self.assertIn("https://votes.parliament.uk/Votes/Commons/Division/777", kit)
        self.assertNotIn("—", kit)

    def test_won(self):
        kit = vote_kits.after_vote(store(), division(200, 300), self.voters("no"))
        self.assertIn("Thank-you (use this one)", kit)
        self.assertIn("MPs voted our way by 100", kit)

    def test_split_allies_give_lobbies_only(self):
        v = [x for x in self.voters("no") if x.member_id not in (11, 12)]
        kit = vote_kits.after_vote(store(), division(300, 200), v)
        self.assertIn("could not be read from the allies", kit)
        self.assertIn("[CHECK which lobby was ours first]", kit)

    def test_not_a_board_bill(self):
        self.assertIsNone(vote_kits.after_vote(store(), division(1, 2, "Some Other Bill: Second Reading"), []))

    def test_write_kit_once(self):
        out = tempfile.mkdtemp()
        try:
            conn = store()
            p = vote_kits.write_kit(division(300, 200), self.voters(), "c", conn=conn, out_dir=out)
            self.assertTrue(p.endswith("division-c777.md"))
            self.assertIsNone(vote_kits.write_kit(division(300, 200), self.voters(), "c", conn=conn, out_dir=out))
        finally:
            shutil.rmtree(out)


class DeskFeedTests(unittest.TestCase):
    """E2 and E4: the division JSON the desk reads, and the calendar copy."""

    def test_division_json(self):
        import sys
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
        import division_brief
        conn = store()
        out = os.path.join(tempfile.mkdtemp(), "division-c777.json")
        v = [Voter(member_id=1, name="A", party="Labour", seat="", vote="aye"),
             Voter(member_id=2, name="B", party="Conservative", seat="", vote="no")]
        got = division_brief.write_json(out, division(300, 200), v, conn=conn)
        self.assertEqual((got["bill"], got["ayes"], got["noes"], got["date"]), ("Health Bill", 300, 200, "2026-11-25"))
        self.assertEqual(got["url"], "https://votes.parliament.uk/Votes/Commons/Division/777")
        self.assertEqual(json.load(open(out))["parties"], [["Conservative", 0, 1], ["Labour", 1, 0]])

    def test_moments_rows(self):
        import sys
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
        import mcp_sync
        rows = mcp_sync.moments_rows(store(), TODAY)
        self.assertTrue(rows)
        self.assertEqual(len(rows[0]), len(mcp_sync.MOMENTS_COLS))
        self.assertEqual(len({r[0] for r in rows}), len(rows))
        self.assertIn("_moments", mcp_sync.OWN)


if __name__ == "__main__":
    unittest.main()
