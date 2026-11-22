import os
import sqlite3
import sys
import tempfile
import unittest
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_sittings_page as csp, db, sittings_page as sp  # noqa: E402

TODAY = date(2026, 10, 28)


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    conn.execute("INSERT INTO country_agenda_runs (cc, run_date, items, on_ground, horizon, next_sitting, note) "
                 "VALUES ('pl', '2026-10-26', 3, 0, '2026-11-20', NULL, '')")
    rows = [("pl", "a", "2026-11-04", "Plenary, sitting 44 (3 days, to 6 Nov)", "plenary", "2026-10-26"),
            ("pl", "b", "2026-11-10", "Komisja Zdrowia", "committee", "2026-10-26"),
            ("pl", "c", "2026-11-18", "Plenary, sitting 45", "plenary", "2026-10-19"),    # dropped since: not in the latest run
            ("pl", "d", "2026-10-20", "Plenary, sitting 43", "plenary", "2026-10-19")]    # past, read at the time
    for cc, key, day, body, kind, seen in rows:
        conn.execute("INSERT INTO country_agenda (cc, item_id, date, body, kind, title, first_seen, last_seen) "
                     "VALUES (?,?,?,?,?,'x',?,?)", (cc, key, day, body, kind, seen, seen))
    conn.commit()
    return conn


class Calendar(unittest.TestCase):
    def test_confirmed_days_and_horizon(self):
        d = csp.calendar_data(store(), "pl", TODAY)
        self.assertEqual(len(d["legs"]), 1)
        leg = d["legs"][0]
        self.assertEqual((leg["pattern"], leg["listed"], leg["upto"]), ([], True, "2026-11-20"))
        days = [r[2] for r in d["rows"]]
        self.assertEqual(days, ["2026-10-20", "2026-11-04", "2026-11-05", "2026-11-06"])
        k = leg["k"]
        self.assertEqual(sp.status(d, k, "2026-11-05")["s"], "sit")
        self.assertEqual(sp.status(d, k, "2026-11-10")["s"], "off")       # committees only: not a sitting
        self.assertEqual(sp.status(d, k, "2026-11-18")["s"], "off")       # dropped from the agenda
        self.assertEqual(sp.status(d, k, "2026-11-25")["s"], "unknown")   # beyond the published agenda

    def test_page_written_only_with_sittings(self):
        with tempfile.TemporaryDirectory() as site:
            paths = csp.write(site, "pl", "Poland", store(), TODAY)
            with open(paths[0], encoding="utf-8") as h:
                page = h.read()
            self.assertIn("Sitting calendar · Poland", page)
            self.assertNotIn("Expected to sit", page)
            self.assertEqual(csp.write(site, "pl", "Poland", db.init_db(sqlite3.connect(":memory:")), TODAY), [])
            self.assertFalse(os.path.exists(os.path.join(site, "pl", "sittings.html")))


class HouseCalendar(unittest.TestCase):
    def test_canada_house_expected_days_and_recesses(self):
        from src import ca_calendar, ca_store
        conn = ca_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))
        conn.execute("INSERT INTO country_agenda_runs (cc, run_date, items, on_ground, horizon, next_sitting, note) "
                     "VALUES ('ca', '2026-10-26', 1, 0, '2026-10-30', NULL, '')")
        conn.execute("INSERT INTO country_agenda (cc, item_id, date, body, kind, title, first_seen, last_seen) "
                     "VALUES ('ca', 'a', '2026-10-28', 'House', 'plenary', 'x', '2026-10-26', '2026-10-26')")
        days = ["2026-10-26", "2026-10-27", "2026-10-28", "2026-10-29", "2026-10-30", "2026-11-02", "2026-11-03",
                "2026-11-16", "2026-11-17", "2026-11-19"]
        ca_calendar.store(conn, 2026, days, "2026-10-29T18:00:00+00:00")
        d = csp.calendar_data(conn, "ca", TODAY)
        house = next(x for x in d["legs"] if x["k"] == "House")
        self.assertEqual((house["pattern"], house["until"]), ([1, 2, 3, 4, 5], "2026-11-19"))
        st = lambda day: sp.status(d, "House", day)["s"]          # noqa: E731
        self.assertEqual(st("2026-10-28"), "sit")                  # on the agenda
        self.assertEqual(st("2026-10-29"), "off")                  # within the agenda, not listed
        self.assertEqual(st("2026-11-02"), "exp")                  # beyond the agenda, on the calendar
        self.assertEqual(st("2026-11-09"), "recess")
        self.assertEqual(st("2026-11-18"), "nonsit")
        self.assertEqual(st("2026-11-20"), "unknown")              # past the calendar read
        with tempfile.TemporaryDirectory() as site:
            with open(csp.write(site, "ca", "Canada", conn, TODAY)[0], encoding="utf-8") as h:
                page = h.read()
            self.assertIn("The House of Commons' calendar", page)
            self.assertIn("Expected to sit", page)
        # Elsewhere nothing changes: Poland keeps the confirmed-only key.
        self.assertNotIn("until", csp.calendar_data(store(), "pl", TODAY)["legs"][0])


if __name__ == "__main__":
    unittest.main()
