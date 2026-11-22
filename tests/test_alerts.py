"""Same-day alerts (src/alerts.py, run_alerts.py; Chris, 22 November 2026: "Build 5 and 6")."""

import datetime
import json
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import run_alerts  # noqa: E402
from src import alerts, filter as filt  # noqa: E402
from src.http import FetchError  # noqa: E402

TODAY = datetime.date(2026, 11, 23)  # a Monday


def store():
    conn = sqlite3.connect(":memory:")
    conn.executescript("""
    CREATE TABLE bills_board (bill_id INTEGER PRIMARY KEY, title TEXT, sponsor TEXT, house TEXT, stage TEXT,
      next_key_date TEXT, what_next TEXT, areas TEXT, status TEXT, closed_note TEXT, closed_edition TEXT,
      session_ids TEXT, last_update TEXT, board_snapshot TEXT);
    CREATE TABLE items (id TEXT PRIMARY KEY, item_type TEXT, title TEXT, url TEXT, deadline TEXT,
      issue_areas TEXT, tier INTEGER, captured_at TEXT, extra TEXT);
    """)
    conn.execute("INSERT INTO bills_board (bill_id, title, stage, status) VALUES "
                 "(4178, 'Hospice Funding Bill', '2nd reading', 'live')")
    conn.execute("INSERT INTO bills_board (bill_id, title, stage, status) VALUES "
                 "(3774, 'Terminally Ill Adults (End of Life) Bill', 'Committee stage', 'closed')")
    conn.execute("INSERT INTO items VALUES ('consultation:a', 'consultation', 'Consultation: Assisted dying "
                 "safeguards', 'https://www.gov.uk/government/consultations/ad-safeguards', '2026-11-30', "
                 "'[2]', 1, '2026-11-15', '{}')")
    conn.execute("INSERT INTO items VALUES ('consultation:b', 'consultation', 'Consultation: Hospice levy', "
                 "'https://www.gov.uk/government/consultations/hospice-levy', '2027-02-01', '[2]', 1, "
                 "'2026-11-15', '{}')")
    conn.commit()
    return conn


class FakeClient:
    def __init__(self, routes, fail=()):
        self.routes, self.fail, self.calls = routes, fail, []

    def get_json(self, url, feed, slug, archive=True):
        self.calls.append(url)
        for needle in self.fail:
            if needle in url:
                raise FetchError(url, feed, slug, 4, "HTTP Error 503: Service Unavailable")
        for needle, payload in self.routes.items():
            if needle in url:
                return payload
        return {}


ROUTES = {
    "/Bills/4178/Stages": {"items": [
        {"description": "2nd reading", "house": "Commons", "stageSittings": [{"date": "2026-11-27T00:00:00"}]},
        {"description": "1st reading", "house": "Commons", "stageSittings": [{"date": "2026-07-01T00:00:00"}]}]},
    "/Bills/4178": {"billId": 4178, "shortTitle": "Hospice Funding Bill", "currentHouse": "Commons",
                    "currentStage": {"description": "2nd reading"}},
    "calendar/events": [
        {"Id": 77, "StartDate": "2026-11-24T00:00:00", "House": "Commons", "Type": "Main Chamber",
         "Category": "Private Members' Bills", "Description": "Hospice Funding Bill: Second Reading",
         "BillId": None},
        {"Id": 78, "StartDate": "2026-11-25T00:00:00", "House": "Commons", "Type": "Main Chamber",
         "Description": "Something else"}],
    "gov.uk/api/search.json": {"results": [
        {"title": "Assisted dying safeguards", "link": "/government/consultations/ad-safeguards",
         "end_date": "2026-11-30", "organisations": [{"title": "DHSC"}]},
        {"title": "Puberty blockers: indefinite ban", "link": "/government/consultations/pb-ban",
         "end_date": "2027-01-10", "organisations": [{"title": "DHSC"}]},
        {"title": "Bus timetables", "link": "/government/consultations/buses", "end_date": "2027-01-10"}]},
}


def tax_wl():
    return (filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml")),
            filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml")))


class TriggerTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        self.tax, self.wl = tax_wl()

    def test_stage_within_seven_days_on_a_live_bill_only(self):
        got = alerts.stage_alerts(FakeClient(ROUTES), alerts.board_bills(self.conn), TODAY, [])
        self.assertEqual([(a["trigger"], a["ref"], a["date"]) for a in got], [("stage", 4178, "2026-11-27")])
        self.assertIn("Friday 27 November", got[0]["line"])

    def test_moved_when_current_stage_differs_from_the_board(self):
        routes = dict(ROUTES)
        routes["/Bills/4178"] = dict(ROUTES["/Bills/4178"], currentStage={"description": "Committee stage"})
        got = alerts.stage_alerts(FakeClient(routes), alerts.board_bills(self.conn), TODAY, [])
        moved = [a for a in got if a["trigger"] == "moved"]
        self.assertEqual(len(moved), 1)
        self.assertIn("now Committee stage", moved[0]["line"])
        self.assertIn("the board had 2nd reading", moved[0]["line"])

    def test_whatson_matches_the_bill_on_the_next_sitting_day(self):
        got = alerts.whatson_alerts(FakeClient(ROUTES), alerts.board_bills(self.conn), TODAY, [])
        self.assertEqual([(a["ref"], a["date"]) for a in got], [(4178, "2026-11-24")])

    def test_opened_only_new_and_on_tier_one(self):
        got = alerts.opened_alerts(FakeClient(ROUTES), self.tax, self.wl, alerts.known_urls(self.conn), TODAY, [])
        titles = [a["line"] for a in got]
        self.assertEqual(len(got), 1, titles)          # safeguards is in the store; buses never matches
        self.assertIn("Puberty blockers", titles[0])

    def test_closing_reminder_at_the_nearest_threshold(self):
        got = alerts.closing_alerts(self.conn, TODAY)  # closes in 7 days
        self.assertEqual([(a["trigger"], a["date"]) for a in got], [("closing", "7")])
        self.assertIn("in 7 days", got[0]["line"])
        self.assertEqual(alerts.closing_alerts(self.conn, datetime.date(2026, 11, 1)), [])  # 29 days out

    def test_closing_buckets(self):
        self.assertEqual([alerts.closing_bucket(d) for d in (0, 1, 2, 3, 5, 7, 10, 14, 15)],
                         [1, 1, 3, 3, 7, 7, 14, 14, None])

    def test_a_failed_fetch_is_a_gap_not_a_crash(self):
        gaps = []
        got = alerts.stage_alerts(FakeClient(ROUTES, fail=("/Bills/4178",)), alerts.board_bills(self.conn),
                                  TODAY, gaps)
        self.assertEqual(got, [])
        self.assertEqual(gaps, ["bill 4178: HTTP Error 503: Service Unavailable"])


class RunTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.ledger = os.path.join(self.tmp, "sent.json")
        self.sent = []

    def run_once(self, **kw):
        return run_alerts.main(["--date", TODAY.isoformat(), "--ledger", self.ledger,
                                "--only", "stage,whatson,opened,closing"],
                               client=FakeClient(ROUTES), conn=store(), secrets={},
                               send=lambda s, text: self.sent.append(text) or kw.get("result", {"ok": True}))

    def test_speaks_once(self):
        self.assertEqual(self.run_once(), 0)
        self.assertEqual(len(self.sent), 1)
        self.assertEqual(self.run_once(), 0)
        self.assertEqual(len(self.sent), 1, "a second run with nothing new sends nothing")
        with open(self.ledger, encoding="utf-8") as handle:
            self.assertIn("stage|4178|2026-11-27", json.load(handle))

    def test_a_failed_dm_records_nothing(self):
        self.assertEqual(self.run_once(result={"error": "boom"}), 1)
        self.assertFalse(os.path.exists(self.ledger))

    def test_message_house_style(self):
        self.run_once()
        text = self.sent[0]
        self.assertNotIn("—", text)
        self.assertIn("not yet reviewed", text)
        self.assertLess(text.index("Stages in the next 7 days"), text.index("Consultations closing"))

    def test_ledger_prunes_old_entries(self):
        kept = alerts.save_ledger(self.ledger, {"a|1|x": "2026-01-01", "b|2|y": TODAY.isoformat()}, TODAY)
        self.assertEqual(list(kept), ["b|2|y"])


if __name__ == "__main__":
    unittest.main()
