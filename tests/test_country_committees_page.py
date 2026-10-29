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


def ca_store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    conn.executemany("INSERT INTO ca_committee_meetings (meeting_key, committee, parliament, session, number, date, evidence_url, chamber) "
                     "VALUES (?,?,?,?,?,?,?,?)", [
                         ("45-1-JUST-20", "JUST", 45, 1, 20, "2026-03-02", "https://example/just20", None),
                         ("45-1-JUST-21", "JUST", 45, 1, 21, "2026-03-04", "https://example/just21", None),
                         ("45-1-FEWO-30", "FEWO", 45, 1, 30, "2026-10-20", "https://example/fewo30", None),
                         ("42-1-HESA-5", "HESA", 42, 1, 5, "2016-02-01", "", None)])
    conn.executemany("INSERT INTO ca_testimony (testimony_id, meeting_key, committee, date, subject, witness, affiliation, areas, chamber) "
                     "VALUES (?,?,?,?,?,?,?,?,?)", [
        ("t1", "45-1-JUST-20", "JUST", "2026-03-02", "Bill C-9, An Act to amend the Criminal Code (hate propaganda)", "Ann Smith", "Professor, As an Individual", "[7, 8]", None),
        ("t2", "45-1-JUST-20", "JUST", "2026-03-02", "Bill C-9, An Act to amend the Criminal Code (hate propaganda)", "Ann Smith", "Professor, As an Individual", "[7]", None),
        ("t3", "45-1-JUST-21", "JUST", "2026-03-04", "Bill C-9, Combatting Hate Act; Committee Business", "Bob Lee", "Canadian Bar Association", "[8]", None),
        ("t4", "45-1-FEWO-30", "FEWO", "2026-10-20", "Women's Shelters; Coercive Behaviour", "Cara Roy", "", "[12]", None),
        ("t5", "45-1-FEWO-30", "FEWO", "2026-10-20", "Border Management", "Dan Poe", "", "[11]", None),
        ("t6", "42-1-HESA-5", "HESA", "2016-02-01", "Old study", "Eve Old", "", "[2]", None)])
    conn.executemany("INSERT INTO ca_committee_reports (report_key, chamber, committee, parliament, session, number, title, study, "
                     "date, url, recommendations, areas, response_url, response_date) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", [
        ("commons-45-1-JUST-3", "commons", "JUST", 45, 1, 3, "", "Bill C-9, An Act to amend the Criminal Code", "2026-03-13",
         "https://example/r3", None, "[]", "https://example/resp3", "2026-07-01"),
        ("commons-45-1-FEWO-2", "commons", "FEWO", 45, 1, 2, "Shelters", "Women's Shelters", "2026-10-25",
         "https://example/r2", 9, "[12]", None, None),
        ("senate-45-1-SOCI-1", "senate", "SOCI", 45, 1, 12, "Bill S-209 report", "Bill S-209", "2026-04-01",
         "https://example/s1", None, "[7]", None, None)])
    conn.commit()
    return conn


class CanadaInquiries(unittest.TestCase):
    def test_studies_with_witnesses_reports_and_responses(self):
        got, order = ccp.legs(ca_store(), "ca", {7: "Free speech", 8: "Religion", 12: "Family", 2: "Assisted dying"}, TODAY)
        self.assertEqual([l for _s, l in order], ["House", "Senate"])
        house = {c["t"]: c for c in got["house"]["cards"]}
        # Bill C-9's long and short titles are one study; the old Parliament is left out.
        self.assertNotIn("Old study", house)
        c9 = house["Bill C-9, An Act to amend the Criminal Code (hate propaganda)"]
        self.assertEqual((c9["c"], c9["ty"], c9["st"]), ("House committee: Justice and Human Rights (JUST)", "Bill", "closed"))
        self.assertEqual([[w["n"] for w in s["w"]] for s in c9["s"]], [["Ann Smith"], ["Bob Lee"]])
        self.assertEqual(c9["s"][0]["tr"], "https://example/just20")
        # A report off our ground still joins its study; its response is listed.
        self.assertEqual([(p["ty"], p["ans"]) for p in c9["p"]], [("Government Response", False), ("Report", True)])
        # Two studies at one meeting: the session is under each, both named; migration alone shows nothing.
        self.assertEqual(house["Women's Shelters"]["s"][0]["b"], "Meeting on: Women's Shelters; Coercive Behaviour")
        self.assertIn("Coercive Behaviour", house)
        self.assertNotIn("Border Management", house)
        # A report with recommendations closes the study and awaits a response; a bill's report is not counted.
        self.assertEqual(house["Women's Shelters"]["st"], "closed")
        self.assertEqual([(p["ty"], p["ans"]) for p in house["Women's Shelters"]["p"]], [("Report", False)])
        self.assertEqual(house["Coercive Behaviour"]["st"], "open")
        # A report on our ground with no evidence held is a card of its own.
        self.assertEqual([c["t"] for c in got["senate"]["cards"]], ["Bill S-209"])
        self.assertIn("since the 44th Parliament", got["house"]["about"])

    def test_page_counts_unanswered_reports(self):
        with tempfile.TemporaryDirectory() as site:
            paths = ccp.write(site, "ca", "Canada", ca_store(), {"7": "Free speech"}, TODAY)
            with open(paths[0], encoding="utf-8") as h:
                page = h.read()
            self.assertIn("reports with recommendations and no government response listed", page)
            self.assertIn("Ann Smith", page)


if __name__ == "__main__":
    unittest.main()
