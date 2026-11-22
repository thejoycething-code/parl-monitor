"""The campaigns calendar (src/moments.py; Chris, 22 November 2026: "build 5")."""
import datetime
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, moments, uk_civic_store  # noqa: E402

TODAY = datetime.date(2026, 11, 22)


def store():
    conn = sqlite3.connect(":memory:")
    conn.executescript(db.SCHEMA)
    uk_civic_store.ensure_schema(conn)
    conn.executemany("INSERT INTO bills_board (bill_id, title, house, stage, next_key_date, areas, status) "
                     "VALUES (?, ?, 'Commons', '2nd reading', ?, ?, 'live')",
                     [(4157, "Hospice Funding Bill", "2026-11-27", "2"),
                      (9, "Off Topic Bill", "2026-11-28", ""),
                      (10, "Migration Bill", "2026-11-29", "11")])
    conn.execute("INSERT INTO uk_bill_stages (id, bill_id, description, house, sittings, seen) VALUES "
                 "(1, 4157, '2nd reading', 'Commons', '[\"2026-11-27\", \"2027-01-14\", \"2025-01-01\"]', 'x')")
    conn.execute("INSERT INTO govuk_docs (base_path, title, doc_type, closing_date, url, areas, first_seen, last_seen) "
                 "VALUES ('/c', 'Hospice care, consultation', 'open_consultation', '2026-12-15', 'https://gov.uk/c', "
                 "'[2]', 'x', 'x')")
    conn.execute("INSERT INTO committee_business (id, title, evidence_periods, kept, url, first_seen, last_seen) VALUES "
                 "(7, 'Children''s social care', '[{\"end\": \"2027-01-09\"}]', 1, 'https://c/7', 'x', 'x')")
    conn.execute("INSERT INTO committee_sessions (activity_id, business_id, start, activity_type) "
                 "VALUES (70, 7, '2026-12-02T09:30:00', 'Oral evidence')")
    conn.execute("INSERT INTO items (id, captured_at, source_feed, item_type, title, event_date, tier) VALUES "
                 "('whatson:1', 'x', 'whatson', 'event', 'Westminster Hall: hospices', '2026-12-03', 1), "
                 "('whatson:2', 'x', 'whatson', 'event', 'Loose match', '2026-12-03', 2)")
    return conn


class MomentsTests(unittest.TestCase):
    def setUp(self):
        self.yaml = os.path.join(tempfile.mkdtemp(), "m.yaml")
        with open(self.yaml, "w") as fh:
            fh.write('anniversaries:\n  - date: "10-27"\n    title: "Abortion Act 1967"\n'
                     '  - date: "02-30"\n    title: "never"\n')
        self.got = moments.gather(store(), TODAY, config=self.yaml)

    def test_every_source_lands_once_in_date_order_within_the_horizon(self):
        self.assertEqual([(m["date"], m["kind"]) for m in self.got], [
            ("2026-11-27", "bill"), ("2026-12-02", "hearing"), ("2026-12-03", "whatson"),
            ("2026-12-15", "consultation"), ("2027-01-09", "evidence"), ("2027-01-14", "sitting")])

    def test_bill_moments_link_the_page_and_the_target_list(self):
        bill = self.got[0]
        self.assertEqual(bill["url"], moments.SITE + "/bills/hospice-funding-bill.html")
        self.assertIn("get_bill_targets 4157", bill["note"])

    def test_anniversaries_repeat_inside_the_horizon(self):
        got = moments.gather(store(), datetime.date(2026, 10, 1), config=self.yaml)
        self.assertIn(("2026-10-27", "Abortion Act 1967"), [(m["date"], m["title"]) for m in got])

    def test_the_feed_is_valid_and_stable(self):
        a = moments.ics(self.got, "20261122T000000Z")
        b = moments.ics(moments.gather(store(), TODAY, config=self.yaml), "20261123T000000Z")
        uids = lambda t: [l for l in t.split("\r\n") if l.startswith("UID:")]      # noqa: E731
        self.assertEqual(uids(a), uids(b))
        self.assertEqual(len(set(uids(a))), len(self.got))
        self.assertTrue(a.startswith("BEGIN:VCALENDAR\r\n") and a.endswith("END:VCALENDAR\r\n"))
        self.assertIn("DTSTART;VALUE=DATE:20261127\r\nDTEND;VALUE=DATE:20261128", a)
        self.assertTrue(all(len(l.encode()) <= 75 for l in a.split("\r\n")))
        self.assertIn("Children's social care", a.replace("\r\n ", ""))

    def test_the_page_and_feed_are_written_with_british_text_and_no_em_dashes(self):
        site = tempfile.mkdtemp()
        n = moments.write(site, store(), TODAY)
        self.assertGreater(n, 0)
        page = open(os.path.join(site, "calendar.html")).read()
        self.assertIn("Campaigns calendar", page)
        self.assertNotIn("—", page)
        self.assertTrue(os.path.exists(os.path.join(site, "calendar.ics")))


if __name__ == "__main__":
    unittest.main()
