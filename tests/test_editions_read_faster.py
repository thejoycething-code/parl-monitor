"""Monitor ideas board, editions that read faster (22 November 2026):
B1 fold the "no change" rows, B2 "Do this week", B4 wins and losses,
B5 short recess editions; and B3/F1/F4's marks reaching the judge evaluation."""

import datetime
import json
import os
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import board, countdown as cd, country_countdown as ccd, digest, edition_marks, evalbank, judge_check  # noqa: E402

WEEK = "2026-11-23"


def row(date, where="COMMONS", title="A debate", big=False, kind="event", areas=(2,), url=None, detail=None):
    return cd.Row(date=date, where=where, title=title, big=big, kind=kind, areas=list(areas), url=url, detail=detail)


class FoldTests(unittest.TestCase):
    def test_quiet_entries_fold_into_one_line_with_the_site_link(self):
        wl = {"10/{0}".format(n): {"why": "x", "areas": [1]} for n in range(5)}
        out = ccd.render_board(wl, [], [], cc="pl")
        self.assertNotIn("| 10/1 |", out)
        self.assertIn("5 more entries, no change", out)
        self.assertIn("https://parliamentary-monitor.vercel.app/pl/bills.html", out)

    def test_a_few_quiet_entries_stay_as_rows(self):
        wl = {"10/1": {"why": "x"}, "10/2": {"why": "y"}}
        out = ccd.render_board(wl, [], [], cc="pl")
        self.assertIn("| 10/1 |", out)
        self.assertNotIn("no change.*", out)


class DoThisWeekTests(unittest.TestCase):
    def test_big_dates_then_deadlines_at_most_three_with_owner_and_date(self):
        rows = [row("2026-11-24", title="Health Bill committee", big=True),
                row("2026-11-26", where="UK GOVT", title="RSE consultation", kind="consultation", detail="consultation closes"),
                row("2026-11-27", title="Hospice Bill", big=True),
                row("2026-11-25", title="Not big"),
                row("2026-11-28", where="UK GOVT", title="Another consultation", kind="deadline"),
                row("2026-12-09", title="Next month", big=True)]
        out = cd.render_do_this_week(rows, "2026-11-23", "2026-11-29", owners={"default": "Maria", "2": "Sam"})
        lines = [l for l in out.splitlines() if l[:2] in ("1.", "2.", "3.", "4.")]
        self.assertEqual(len(lines), 3)
        self.assertIn("Health Bill committee", lines[0])
        self.assertIn("**By:** Mon 23 Nov", lines[0])
        self.assertIn("Hospice Bill", lines[1])
        self.assertIn("**Owner:** Sam", lines[1])
        self.assertIn("Send our response", lines[2])
        self.assertNotIn("Next month", out)

    def test_nothing_to_do_means_no_box(self):
        self.assertIsNone(cd.render_do_this_week([row("2026-11-24")], "2026-11-23", "2026-11-29", owners={}))


class WinsLossesTests(unittest.TestCase):
    def test_votes_by_signed_side_bills_and_petitions(self):
        e = digest.Edition(week_commencing=WEEK, number=15, mode="normal")
        e.tracker = [
            {"id": 1, "date": "2026-11-17", "title": "NC1", "short": "New Clause 1", "ayes": 100, "noes": 300,
             "our_side": "no", "bill": "Health Bill", "url": "https://votes.parliament.uk/1"},
            {"id": 2, "date": "2026-11-18", "title": "NC2", "short": "New Clause 2", "ayes": 300, "noes": 100,
             "our_side": "no", "bill": "Health Bill", "url": "https://votes.parliament.uk/2"},
            {"id": 3, "date": "2026-11-01", "title": "old", "ayes": 1, "noes": 2, "our_side": "aye", "url": "u"}]
        e.board_rows = [board.BoardRow(9, "Old Bill", "s", "Commons", "2R", "TBA", "closed", "FALLEN",
                                       closed_date="2026-11-19")]
        e.petitions = [{"title": "P", "url": "https://p", "signatures": 12000, "response_date": "2026-11-20"}]
        wins, losses, other = cd.wins_losses(e)
        self.assertEqual(len(wins), 1)
        self.assertIn("New Clause 1", wins[0])
        self.assertIn("New Clause 2", losses[0])
        self.assertEqual(len(other), 2)
        out = cd.render_wins_losses(e)
        self.assertIn("**Went our way**", out)
        self.assertIn("Old Bill", out)


class ShortRecessTests(unittest.TestCase):
    def test_short_recess_edition_is_short(self):
        e = digest.Edition(week_commencing="2026-12-21", number=19, mode="recess")
        e.board_rows = []
        e.recess_note = "Both Houses return on Monday 5 January."
        e.short_recess = True
        e.timeline = [row("2026-12-23", where="UK GOVT", title="A consultation", kind="consultation")]
        e.gov_publications = [{"date": "2026-12-18", "title": "RSE guidance", "url": "https://gov.uk/x",
                               "organisation": "DfE", "areas": [6]}]
        out = digest.render(e)
        self.assertIn("short edition", out)
        self.assertIn("A consultation", out)
        self.assertIn("RSE guidance", out)
        self.assertNotIn("## Reference", out)
        self.assertLess(len(out.splitlines()), 20)


def verdict_store():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    evalbank.ensure_table(conn)
    conn.execute("CREATE TABLE items (id TEXT, url TEXT, matched_terms TEXT, why_it_matters TEXT, "
                 "triage_score INTEGER, captured_at TEXT)")
    conn.execute("CREATE TABLE editions (week_commencing TEXT)")
    conn.execute("INSERT INTO editions VALUES ('2026-11-16')")
    for n in range(25):
        conn.execute("INSERT INTO items VALUES (?,?,?,?,?,?)", ("pq:{0}".format(n), "https://q/{0}".format(n),
                                                                '["abortion"]', "why {0}".format(n), 2, "2026-11-10"))
        conn.execute("INSERT INTO judge_verdicts (week, item_id, feed, title, score, why, mode, captured_at) "
                     "VALUES (?,?,?,?,?,?,?,?)", ("2026-11-16", "pq:{0}".format(n), "pq", "Q {0}".format(n),
                                                  n % 4, "judge {0}".format(n), "session", "2026-11-15"))
    conn.commit()
    return conn


class MarksTests(unittest.TestCase):
    def test_site_marks_label_the_newest_verdict(self):
        conn = verdict_store()
        conn.execute("UPDATE judge_verdicts SET human_score = 3, human_source = 'sample' WHERE item_id = 'pq:2'")
        path = os.path.join(tempfile.mkdtemp(), "marks.json")
        with open(path, "w") as h:
            json.dump({"marks": [
                {"kind": "edition", "period": "2026-11-16", "key": "pq:1", "v": "down", "at": "2026-11-17T09:00:00Z"},
                {"kind": "edition", "period": "2026-11-16", "key": "pq:5", "v": "up", "at": "2026-11-17T09:00:00Z"},
                {"kind": "check", "period": "2026-11", "key": "pq:2", "v": "wrong", "at": "2026-11-18T09:00:00Z"}]}, h)
        self.assertEqual(evalbank.ingest_site_marks(conn, path), 2)
        got = {r["item_id"]: (r["human_score"], r["human_source"]) for r in conn.execute(
            "SELECT item_id, human_score, human_source FROM judge_verdicts WHERE human_source IS NOT NULL")}
        self.assertEqual(got["pq:1"], (0, "site"))
        self.assertEqual(got["pq:5"], (2, "site"))
        self.assertEqual(got["pq:2"], (3, "sample"))

    def test_edition_page_gets_items_and_one_script_tag(self):
        conn = verdict_store()
        site = tempfile.mkdtemp()
        with open(os.path.join(site, "edition.html"), "w") as h:
            h.write('<html><body><a href="https://q/3">Q</a><a href="https://other">x</a></body></html>')
        n, tagged = edition_marks.apply(site, conn)
        self.assertEqual((n, tagged), (1, True))
        self.assertEqual(edition_marks.apply(site, conn)[1], False)
        with open(os.path.join(site, "edition-items.json")) as h:
            data = json.load(h)
        self.assertEqual(data["week"], "2026-11-16")
        self.assertEqual(data["items"]["https://q/3"]["id"], "pq:3")
        self.assertEqual(data["items"]["https://q/3"]["terms"], ["abortion"])

    def test_monthly_check_is_twenty_stable_items_and_announces_once(self):
        conn = verdict_store()
        site, marks = tempfile.mkdtemp(), tempfile.mkdtemp()
        today = datetime.date(2026, 11, 23)
        a = judge_check.pick(conn, today)
        self.assertEqual(len(a), 20)
        self.assertEqual([x["id"] for x in a], [x["id"] for x in judge_check.pick(conn, today)])
        with mock.patch("src.today_feed.add") as add:
            judge_check.build(site, conn, today, os.path.join(marks, "marks.json"))
            judge_check.build(site, conn, today, os.path.join(marks, "marks.json"))
        self.assertEqual(add.call_count, 1)
        self.assertTrue(os.path.exists(os.path.join(site, "check.html")))

    def test_check_history_scores_by_month(self):
        path = os.path.join(tempfile.mkdtemp(), "marks.json")
        with open(path, "w") as h:
            json.dump({"marks": [{"kind": "check", "period": "2026-11", "key": "a", "v": "right"},
                                 {"kind": "check", "period": "2026-11", "key": "b", "v": "wrong"},
                                 {"kind": "check", "period": "2026-10", "key": "c", "v": "right"},
                                 {"kind": "edition", "period": "2026-11-16", "key": "d", "v": "up"}]}, h)
        self.assertEqual(judge_check.history(path), [("2026-10", 1, 0), ("2026-11", 1, 1)])


if __name__ == "__main__":
    unittest.main()
