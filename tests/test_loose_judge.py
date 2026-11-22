import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, ROOT)

import loose_judge as lj  # noqa: E402
from src import bills_page, courts_page, db, edms_page, loose, statements_page  # noqa: E402


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    conn.executemany("INSERT INTO edms (id, title, motion_text, date_tabled, areas, tier, url, seen) VALUES (?,?,?,?,?,?,?,?)", [
        (1, "Foster care tax credits", "That this House notes tax credits.", "2026-10-01", "[6]", 2, "https://edm/1", "2026-10-26"),
        (2, "Assisted dying safeguards", "That this House opposes the Bill.", "2026-10-02", "[2]", 1, "https://edm/2", "2026-10-26"),
        (3, "Visa fees", "That this House notes visas.", "2026-10-03", "[11]", 1, "https://edm/3", "2026-10-26"),
    ])
    conn.executemany("INSERT INTO statements (id, kind, house, made, title, department, excerpt, areas, tier, first_seen, last_seen) "
                     "VALUES (?,?,?,?,?,?,?,?,?,?,?)", [
                         ("wms:1", "written", "Commons", "2026-10-20", "NHS waiting lists", "DHSC", "abortion services, among others",
                          "[1]", 1, "2026-10-20", "2026-10-20"),
                         ("wms:2", "written", "Commons", "2026-10-21", "Abortion clinic buffer zones", "Home Office", "safe access zones",
                          "[1]", 1, "2026-10-21", "2026-10-21")])
    conn.execute("INSERT INTO uksc_cases (case_id, title, status, issue, judgment_date, ncn, url, areas, first_seen, seen) "
                 "VALUES ('UKSC/2026/1', 'A v B', 'Judgment given', 'Contract law', '2026-10-01', '[2026] UKSC 1', 'https://sc/1', '[3]', "
                 "'2026-10-01', '2026-10-01')")
    conn.commit()
    return conn


def answer(path, scores):
    text = open(path, encoding="utf-8").read()
    for iid, (score, why) in scores.items():
        start = text.index("### item: " + iid + "\n")
        end = text.index("WHY: ", start) + len("WHY: ")
        text = text[:start] + text[start:end].replace("SCORE: ", "SCORE: {0}".format(score)) + why + text[end:]
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


class Queue(unittest.TestCase):
    def test_round_robin_and_migration_skipped(self):
        ids = [i.id for i in lj.pending(store())]
        self.assertNotIn("edms:3", ids)                  # migration only: no page shows it
        self.assertEqual(ids[:3], ["edms:2", "statements:wms:2", "uksc_cases:UKSC/2026/1"])
        self.assertEqual(len(ids), 5)

    def test_queue_in_records_once(self):
        conn = store()
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "q.md")
            self.assertEqual(lj.queue_out(conn, path, "2026-10-27", 10, log=lambda *_: None), 5)
            answer(path, {"edms:1": (0, "A tax motion; foster care is named in passing."),
                          "statements:wms:1": (0, "Waiting lists, not abortion."),
                          "edms:2": (3, "Cross-party opposition to the Bill.")})
            self.assertEqual(lj.queue_in(conn, path, "2026-10-27", log=lambda *_: None), 3)
            again = lj.queue_in(conn, path, "2026-10-27", log=lambda *_: None)
        self.assertEqual(again, 0)                       # judged once ever
        self.assertEqual(loose.verdicts(conn)["edms:1"], (0, "A tax motion; foster care is named in passing."))
        self.assertEqual(conn.execute("SELECT judge FROM session_scores WHERE item = 'edms:2'").fetchone()[0], "uk-loose")
        self.assertEqual(len(lj.pending(conn)), 2)


class Pages(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        self.conn.executemany("INSERT INTO loose_verdicts VALUES (?,?,?,?)", [
            ("edms:1", 0, "A tax motion.", "2026-10-27"), ("edms:2", 3, "Opposes the Bill.", "2026-10-27"),
            ("statements:wms:1", 0, "Waiting lists, not abortion.", "2026-10-27"),
            ("statements:wms:2", 2, "Buffer zones widen.", "2026-10-27"),
            ("uksc_cases:UKSC/2026/1", 0, "A contract case.", "2026-10-27")])

    def test_edms_hide_a_zero(self):
        hidden = []
        rows = edms_page.motions(self.conn, {}, hidden)
        self.assertEqual([m["i"] for m in rows], [2])
        self.assertEqual(hidden, [("Foster care tax credits", "https://edm/1", "A tax motion.")])
        html = loose.hidden_html(hidden, "motion")
        self.assertIn("Show 1 motion judged off our issues", html)
        self.assertIn("A tax motion.", html)

    def test_statements_hide_and_borrow_the_why(self):
        hidden = []
        rows = statements_page.entries(self.conn, {}, hidden)
        self.assertEqual([r["t"] for r in rows], ["Abortion clinic buffer zones"])
        self.assertEqual(rows[0]["y"], "Buffer zones widen.")
        self.assertEqual(len(hidden), 1)

    def test_courts_hide_a_zero(self):
        hidden = []
        courts_page.rows(self.conn, hidden)
        self.assertEqual(hidden, [("A v B", "https://sc/1", "A contract case.")])

    def test_si_under_a_board_act_stays(self):
        rows = [{"id": "a", "name": "Term SI", "reason": "taxonomy", "areas": "[1]", "url": "u1"},
                {"id": "b", "name": "Act SI", "reason": "act", "areas": "[]", "url": "u2"}]
        found = {"uk_sis:a": (0, "Off."), "uk_sis:b": (0, "Off.")}
        hidden = []
        shown = bills_page.visible_sis(rows, {}, {}, found, hidden)
        self.assertEqual([s["t"] for s in shown], ["Act SI"])
        self.assertEqual(hidden, [("Term SI", "u1", "Off.")])

    def test_nothing_hidden_writes_nothing(self):
        self.assertEqual(loose.hidden_html([]), "")


if __name__ == "__main__":
    unittest.main()
