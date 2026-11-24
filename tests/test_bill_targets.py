"""src/bill_targets.py: target lists for US bills (Chris, 24 November 2026)."""
import datetime
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import bill_targets as bt, us_store  # noqa: E402

TODAY = datetime.date(2026, 11, 24)


def store():
    conn = sqlite3.connect(":memory:")
    us_store.ensure_schema(conn)
    bills = [
        # key, type, title, areas, latest action, at, law, score
        ("119/hr/21", "hr", "Born-Alive Abortion Survivors Protection Act", "[1]",
         "Received in the Senate.", "2025-01-24", None, 3),
        ("119/hr/9", "hr", "An old core bill", "[1]", "Referred to committee.", "2025-01-02", None, 3),
        ("119/hr/10", "hr", "A recent core bill", "[5]", "Referred to committee.", "2026-10-05", None, 3),
        ("119/s/12", "s", "A scheduled Senate bill", "[2]", "Read twice.", "2025-03-01", None, 2),
        ("119/hr/11", "hr", "A law", "[1]", "Became Public Law No: 119-3.", "2026-10-01", "Public Law 119-3", 3),
        ("119/hr/12", "hr", "Off our ground", "[]", "Referred.", "2026-10-01", None, 3),
        ("118/hr/1", "hr", "Last Congress", "[1]", "Referred.", "2026-10-01", None, 3),
    ]
    for key, kind, title, areas, act, at, law, score in bills:
        c, _t, n = key.split("/")
        conn.execute("INSERT INTO us_bills (bill_key, congress, bill_type, number, title, areas, latest_action, "
                     "latest_action_at, law, triage_score, sponsor, introduced) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                     (key, int(c), kind, int(n), title, areas, act, at, law, score, "W000812", "2025-01-03"))
    conn.execute("INSERT INTO us_cosponsors VALUES ('119/hr/21', 'S000001', '2025-01-06', NULL, 1)")
    conn.execute("INSERT INTO us_cosponsors VALUES ('119/hr/21', 'S000002', '2025-01-06', '2025-04-01', 1)")
    conn.execute("INSERT INTO us_schedule (sched_key, bill_key, chamber, kind, week_of, date, status) VALUES "
                 "('senate-cmte-1/119/s/12', '119/s/12', 'senate', 'hearing', '2026-11-30', '2026-12-02', 'scheduled')")
    return conn


def vote(day, verdict, areas, bill="H.R. 21 · Born-Alive Abortion Survivors Protection Act", word="Yea", reb=False):
    return {"d": day, "bill": bill, "stage": "Division", "word": word, "party": "R", "v": verdict,
            "auto": False, "reb": reb, "u": "https://clerk/" + day, "a": areas}


SWING = {"key": "S000001", "name": "Sam Swing", "party": "Democratic", "seat": "Ohio", "sitting": True,
         "votes": [vote("2025-01-23", "bad", [1], word="Nay"), vote("2024-06-01", "bad", [1], bill="H.R. 5", word="Nay")]}
ALLY = {"key": "A000001", "name": "Alex Ally", "party": "Republican", "seat": "Texas", "sitting": True,
        "votes": [vote("2025-01-23", "good", [1]), vote("2024-06-01", "good", [1], bill="H.R. 5")]}
FIRM = {"key": "F000001", "name": "Fran Firm", "party": "Democratic", "seat": "Maine", "sitting": True,
        "votes": [vote("2025-01-23", "bad", [1], word="Nay")]}
GONE = dict(SWING, key="G000001", name="Gone Member", sitting=False)


class WhereNowTests(unittest.TestCase):
    def test_the_chamber_the_bill_is_in_now(self):
        self.assertEqual(bt.where_now("hr", "Referred to the Committee on the Judiciary."), ("House",))
        self.assertEqual(bt.where_now("hr", "Received in the Senate."), ("Senate",))
        self.assertEqual(bt.where_now("s", "Passed Senate without amendment by Unanimous Consent."), ("House",))
        self.assertEqual(bt.where_now("s", "Read twice and referred to the Committee on Finance."), ("Senate",))
        self.assertEqual(bt.where_now("hr", "Presented to President."), ("House", "Senate"))

    def test_labels_and_files(self):
        self.assertEqual(bt.bill_label("119/hjres/7"), "H.J.Res. 7")
        self.assertEqual(bt.file_name("119/hr/21"), "bill-119-hr-21.md")


class BillsTests(unittest.TestCase):
    def test_readings_schedule_and_recent_core_bills_only(self):
        got = {b["bill_id"]: b for b in bt.us_bills(store(), TODAY, read={"119/hr/21": 1})}
        self.assertEqual(set(got), {"119/hr/21", "119/hr/10", "119/s/12"})
        self.assertEqual(got["119/hr/21"]["why"], "reading")
        self.assertEqual(got["119/hr/21"]["houses"], ("Senate",))
        self.assertEqual(got["119/s/12"]["next"], "2026-12-02")
        self.assertEqual(got["119/s/12"]["next_label"], "Senate hearing")
        self.assertEqual(list(got)[0], "119/s/12")               # scheduled first

    def test_the_signed_readings_file_reads(self):
        read = bt.readings()
        self.assertEqual(read.get("119/hr/21"), 1)


class WordsTests(unittest.TestCase):
    def test_sponsoring_and_cosponsoring_a_read_bill_are_words_withdrawn_is_not(self):
        words = bt.us_words(store(), {"119/hr/21": 1})
        self.assertEqual(set(words), {"W000812", "S000001"})
        d, stance, item = words["S000001"][1][0]
        self.assertEqual((d.isoformat(), stance), ("2025-01-06", 1))
        self.assertIn("Cosponsored H.R. 21", item["line"])

    def test_on_this_bill(self):
        on = bt.on_bill(store(), "119/hr/21")
        self.assertEqual(on["W000812"], "Sponsor")
        self.assertEqual(on["S000001"], "Cosponsor since 2025-01-06")
        self.assertEqual(on["S000002"], "Withdrew cosponsorship 2025-04-01")


class VotesOnTests(unittest.TestCase):
    def test_only_this_congress_bill_of_that_number(self):
        p = {"votes": [vote("2025-01-23", "good", [1], bill="H.R. 7 · No Taxpayer Funding"),
                       vote("2017-01-24", "good", [1], bill="H.R. 7 · No Taxpayer Funding"),
                       vote("2025-02-01", "good", [1], bill="H.R. 71 · Another")]}
        self.assertEqual(bt.votes_on(p, "H.R. 7", 119), ["Yea (2025-01-23, with us)"])


class ListTests(unittest.TestCase):
    def test_the_list_ranks_the_persuadable_and_names_the_allies(self):
        conn = store()
        senate = {"slug": "senators", "people": [dict(SWING), dict(ALLY), dict(FIRM), dict(GONE)]}
        house = {"slug": "representatives", "people": []}
        files = bt.us_lists(conn, [house, senate], TODAY, read={"119/hr/21": 1})
        self.assertIn("list.md", files)
        md = files["bill-119-hr-21.md"]
        self.assertTrue(md.startswith("# Targets: H.R. 21 Born-Alive"))
        self.assertIn("The bill is with us (signed reading).", md)
        self.assertIn("## Persuadable in the Senate (1)", md)
        self.assertIn("| 1 | Sam Swing |", md)
        self.assertIn("Cosponsor since 2025-01-06; Nay (2025-01-23, against us)", md)
        self.assertIn("Has cosponsored with us on", md)
        self.assertIn("## Allies to mobilise in the Senate (1)", md)
        self.assertIn("| Alex Ally |", md)
        self.assertNotIn("Fran Firm", md)
        self.assertNotIn("Gone Member", md)                  # not sitting
        self.assertNotIn("—", md)
        self.assertIn("never a charge", md)


if __name__ == "__main__":
    unittest.main()
