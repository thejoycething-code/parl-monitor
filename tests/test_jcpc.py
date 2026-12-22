"""Privy Council cases through the Supreme Court reader (tools/pull_judgments.py
--court jcpc), 22 December 2026."""

import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import pull_judgments as pj  # noqa: E402
from src import courts_page, db  # noqa: E402

PAGE = ("<nav><a>Home</a><a>Cases</a></nav><div>JCPC/2021/0019</div><span>•</span><span>CONSTITUTION</span>"
        "<h1>Attorney General for Bermuda (Appellant) v Roderick Ferguson and others (Respondents) (Bermuda)</h1>"
        "<p>Judgment given</p><p>Contents</p><h2>Issue</h2><p>Whether the Domestic Partnership Act 2018, which "
        "revoked same-sex marriage, is unconstitutional.</p><h2>Facts</h2><p>...</p>"
        "<p>Judgment date</p><p>14 March 2022</p><p>Neutral citation</p><p>[2022] UKPC 5</p>")


class JcpcTests(unittest.TestCase):
    def test_case_urls(self):
        self.assertEqual(pj.case_url("JCPC/2024/0068"), "https://www.jcpc.uk/cases/jcpc-2024-0068")
        self.assertEqual(pj.case_url("UKSC/2025/0194"), "https://www.supremecourt.uk/cases/uksc-2025-0194")
        self.assertIsNone(pj.case_url("XYZ"))

    def test_parse_case(self):
        case = pj.parse_case(PAGE)
        self.assertEqual(case["case_id"], "JCPC/2021/0019")
        self.assertTrue(case["title"].startswith("Attorney General for Bermuda"))
        self.assertEqual((case["status"], case["judgment_date"], case["ncn"]),
                         ("Judgment given", "2022-03-14", "[2022] UKPC 5"))

    def test_walk_uses_the_prefix(self):
        asked = []
        list(pj.walk_ids(2021, {"JCPC/2021/0002"}, lambda cid: asked.append(cid) or None, "JCPC"))
        self.assertEqual(asked[:2], ["JCPC/2021/0001", "JCPC/2021/0003"])

    def test_courts_page_labels_the_privy_council(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        case = pj.parse_case(PAGE)
        conn.execute("INSERT INTO uksc_cases (case_id, title, status, issue, judgment_date, ncn, url, areas, first_seen, seen) "
                     "VALUES (?,?,?,?,?,?,?,?,?,?)", (case["case_id"], case["title"], case["status"], case["issue"],
                                                       case["judgment_date"], case["ncn"], pj.case_url(case["case_id"]),
                                                       json.dumps([9]), "2026-12-22", "2026-12-22"))
        rows = courts_page.supreme_court(conn)
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["c"], rows[0]["cn"], rows[0]["ul"]),
                         ("jcpc", "Privy Council", "The case on the Privy Council's site"))
        self.assertEqual(courts_page.court_group("Privy Council", "[2022] UKPC 5"), "jcpc")
        self.assertIn(("jcpc", "Privy Council"), courts_page.GROUPS)


if __name__ == "__main__":
    unittest.main()
