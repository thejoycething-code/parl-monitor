import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_bills_page as cbp  # noqa: E402

TODAY = "2026-10-28"
LIVE = {"key": "10/31", "title": "Projekt ustawy o ochronie życia", "url": "https://www.sejm.gov.pl/x", "areas": [1],
        "introduced": "2026-03-23", "stage": "I czytanie w komisjach", "stage_date": "2026-09-01", "last": "2026-10-21",
        "upcoming": [["2026-11-04", "Komisja Zdrowia: pierwsze czytanie"]],
        "events": [["2026-03-23", "introduced", "Introduced", None],
                   ["2026-09-01", "stage", "I czytanie w komisjach", None],
                   ["2026-09-10", "vote", "poprawka 9. Za 30, Przeciw 408, abstentions 0", "/pl-votes.html#v=1"],
                   ["2026-09-10", "vote", "głosowanie nad całością projektu. Za 268, Przeciw 118", "/pl-votes.html#v=2"]]}
LAW = {"key": "C-279", "title": "An Act to amend the Criminal Code", "url": "", "areas": [3], "introduced": "2025-01-01",
       "stage": "Royal assent", "stage_date": "2025-06-01", "last": "2025-06-01", "upcoming": [],
       "events": [["2025-01-01", "introduced", "Introduced", None],
                  ["2025-03-01", "vote", "2nd reading of Bill C-279, An Act to amend the Criminal Code (amendment). Yea 111, Nay 209; Negatived", None],
                  ["2025-03-02", "vote", "2nd reading of Bill C-279, An Act to amend the Criminal Code and to make consequential amendments to other Acts. Yea 208, Nay 111; Agreed To", None],
                  ["2025-06-01", "end", "Royal Assent", None]]}
MIGRATION = {"key": "X", "title": "Visas", "areas": [11], "events": []}


class Shape(unittest.TestCase):
    def test_live_bill_track_and_amendments(self):
        b = cbp.shape("pl", "Poland", LIVE, {1: "Abortion"}, TODAY)
        self.assertTrue(b["live"])
        self.assertEqual(b["track"], [("c", "done"), ("c", "done"), ("c", "done"), ("c", "now")])
        self.assertEqual([ev[2][:9] for ev in b["amends"]], ["poprawka "])
        self.assertEqual(b["upcoming"], [("2026-11-04", "Komisja Zdrowia: pierwsze czytanie")])
        self.assertEqual(b["areas"], ["Abortion"])

    def test_law_and_bill_titles_are_not_amendments(self):
        b = cbp.shape("ca", "Canada", LAW, {}, TODAY)
        self.assertTrue(b["law"])
        self.assertFalse(b["live"])
        self.assertEqual(len(b["amends"]), 1)              # only the "(amendment)" vote
        self.assertEqual(cbp._outcome(b["amends"][0][2]), ("neg", "Rejected"))
        self.assertFalse(cbp.is_amendment("Senate division: Online Safety (Transitional Provisions and Consequential Amendments) Bill 2021; Second Reading"))
        self.assertFalse(cbp.is_amendment("Marriage Equality Amendment Bill 2013; Second Reading"))
        self.assertTrue(cbp.is_amendment("House vote: On Agreeing to the Amendment (H R 140). 207 yea, 223 nay; failed"))
        self.assertEqual(cbp._outcome("On Agreeing to the Amendment (H R 140). 207 yea, 223 nay; failed")[0], "neg")
        self.assertTrue(cbp._law("Act 9 of 2026"))
        self.assertTrue(cbp._law("Assent: Social Security (Administration) Amendment Bill"))

    def test_withdrawn_unvoted_keeps_an_empty_vote_step(self):
        b = cbp.shape("pl", "Poland", dict(LIVE, events=[["2026-01-01", "introduced", "Introduced", None],
                                                         ["2026-02-01", "end", "Wycofano", None]], upcoming=[]), {}, TODAY)
        self.assertEqual(b["track"], [("c", "done"), ("c", "todo"), ("c", "todo"), ("c", "done")])
        self.assertEqual(b["end_note"], "Wycofano")


class Write(unittest.TestCase):
    def test_pages_written_and_migration_left_out(self):
        with tempfile.TemporaryDirectory() as site:
            paths = cbp.write(site, "pl", "Poland", [("pl", "Poland", [LIVE, MIGRATION]), ("ca", "Canada", [LAW])],
                              {1: "Abortion"}, TODAY, "Wed 28 Oct 2026")
            names = sorted(os.path.relpath(p, site) for p in paths)
            self.assertEqual(len(names), 3)
            self.assertIn(os.path.join("pl", "bills.html"), names)
            with open(os.path.join(site, "pl", "bills.html"), encoding="utf-8") as h:
                index = h.read()
            self.assertIn("Bills we track", index)
            self.assertIn('"many":true', index)
            self.assertNotIn("Visas", index)
            bill = [p for p in paths if "bills" + os.sep in p and "pl-10-31" in p][0]
            with open(bill, encoding="utf-8") as h:
                page = h.read()
            self.assertIn("Its journey", page)
            self.assertIn("poprawka 9", page)
            # A rebuild with no bills removes the old pages.
            self.assertEqual(cbp.write(site, "pl", "Poland", [], {}, TODAY), [])
            self.assertFalse(os.path.exists(os.path.join(site, "pl", "bills.html")))


    def test_sis_tab_from_the_store(self):
        import sqlite3
        from src import db
        conn = db.init_db(sqlite3.connect(":memory:"))
        rows = [("ca", "p2:SOR/2026-96", "Food and Drugs Regulations", "SOR", "", "https://gazette.gc.ca/x", "Gazette; REGS",
                 "Registered 2026-06-17", "2026-06-17", None, None, "[5]", "[]"),
                ("ca", "p1:y", "Proposed regulation", "Proposed regulation", "Health Canada", "https://gazette.gc.ca/y", "Gazette",
                 "Proposed; comment period closes 2026-11-20", "2026-08-15", "2026-11-20", "comment_closes", "[1]", "[]"),
                ("ca", "p2:z", "Visa rules", "SOR", "", "", "", "Registered", "2026-07-01", None, None, "[11]", "[]")]
        conn.executemany("INSERT INTO sec_leg (cc, inst_id, title, kind, body, url, procedure, status, stage_date, deadline, "
                         "deadline_kind, areas, watch_keys, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,'2026-10-01','2026-10-28')", rows)
        got = cbp.si_rows(conn, "ca", {1: "Abortion", 5: "Sex based rights"})
        self.assertEqual([r["t"] for r in got], ["Proposed regulation", "Food and Drugs Regulations"])
        self.assertEqual((got[0]["dl"], got[0]["dk"], got[0]["ar"]), ("2026-11-20", "comment closes", ["Abortion"]))
        with tempfile.TemporaryDirectory() as site:
            # Instruments alone are enough for a Bills page.
            paths = cbp.write(site, "ca", "Canada", [], {1: "Abortion"}, TODAY, conn=conn)
            with open(paths[0], encoding="utf-8") as h:
                index = h.read()
            self.assertIn('data-v="sis">SIs (2)', index)
            self.assertIn("Food and Drugs Regulations", index)
            self.assertNotIn("Visa rules", index)


if __name__ == "__main__":
    unittest.main()
