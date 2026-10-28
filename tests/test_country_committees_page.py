import os
import sqlite3
import sys
import tempfile
import unittest
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_committees_page as ccp, db  # noqa: E402

TODAY = date(2026, 10, 28)


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    rows = [("pl", "a", "2026-11-04", "10:00", "Komisja Zdrowia", "Projekt ustawy o ochronie życia", "committee", "[1]"),
            ("pl", "b", "2026-10-20", "11:00", "Komisja Zdrowia", "Projekt ustawy o ochronie życia", "committee", "[1]"),
            ("pl", "c", "2026-11-05", "", "Komisja Spraw Wewnętrznych", "Cudzoziemcy", "committee", "[11]"),
            ("pl", "d", "2026-11-06", "", "Sejm", "Posiedzenie", "plenary", "[1]")]
    for cc, key, day, at, body, title, kind, areas in rows:
        conn.execute("INSERT INTO country_agenda (cc, item_id, date, time, body, title, kind, areas, first_seen, last_seen) "
                     "VALUES (?,?,?,?,?,?,?,?,'2026-10-26','2026-10-26')", (cc, key, day, at, body, title, kind, areas))
    conn.commit()
    return conn


class Committees(unittest.TestCase):
    def test_one_card_per_subject_on_our_issues(self):
        got, order = ccp.legs(store(), "pl", {1: "Abortion"}, TODAY)
        self.assertEqual(len(order), 1)
        leg = got[order[0][0]]
        self.assertEqual([c["t"] for c in leg["cards"]], ["Projekt ustawy o ochronie życia"])
        card = leg["cards"][0]
        self.assertEqual((card["st"], len(card["s"]), card["ar"]), ("open", 2, ["Abortion"]))
        # The panel lists every committee with a meeting ahead, as the UK's does.
        self.assertEqual(leg["committees"], [["Komisja Spraw Wewnętrznych", "2026-11-05"], ["Komisja Zdrowia", "2026-11-04"]])

    def test_page_hides_the_house_filter(self):
        with tempfile.TemporaryDirectory() as site:
            paths = ccp.write(site, "pl", "Poland", store(), {"1": "Abortion"}, TODAY)
            with open(paths[0], encoding="utf-8") as h:
                page = h.read()
            self.assertIn("Committees · Poland", page)
            self.assertIn("document.getElementById('cm-house').style.display = 'none';", page)
            self.assertNotIn("cur = 'westminster'", page)
            self.assertEqual(ccp.write(site, "pl", "Poland", db.init_db(sqlite3.connect(":memory:")), {}, TODAY), [])


if __name__ == "__main__":
    unittest.main()
