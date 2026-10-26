"""The ministers and departments page (src/ministers_page.py) and its collector
(tools/pull_ministers.py), 26 October 2026: canned API payloads, an in-memory store."""

import datetime
import json
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, ministers_page as mp  # noqa: E402
import pull_ministers as pm  # noqa: E402

TODAY = datetime.date(2026, 10, 26)
STAMP = "2026-10-26T09:00:00+00:00"


def holder(mid, name, house, start, party="Labour"):
    return {"member": {"value": {"id": mid, "nameDisplayAs": name, "latestParty": {"name": party},
                                 "latestHouseMembership": {"house": house}}},
            "startDate": start + "T00:00:00", "endDate": None, "isPaid": True}


DEPARTMENTS = [{"id": 118, "name": "Department of Health and Social Care", "url": "https://www.gov.uk/dhsc"},
               {"id": 51, "name": "Home Office", "url": None},
               {"id": 105, "name": "Whips Office (Commons)", "url": None}]
POSTS = {
    118: [{"value": {"id": 1210, "name": "Secretary of State for Health and Social Care", "hansardName": "SoS",
                     "postHolders": [holder(420, "Yvette Cooper", 1, "2026-07-20")]}},
          {"value": {"id": 1211, "name": "Minister of State (Department of Health and Social Care)",
                     "postHolders": [holder(4083, "Alison McGovern", 1, "2026-07-22")]}},
          {"value": {"id": 1212, "name": "Parliamentary Under-Secretary (Department of Health and Social Care)",
                     "postHolders": [holder(4100, "Baroness Merron", 2, "2024-07-09")]}}],
    51: [{"value": {"id": 74, "name": "Home Secretary", "postHolders": [holder(4038, "Shabana Mahmood", 1, "2025-09-05")]}}],
    105: [{"value": {"id": 523, "name": "Parliamentary Secretary to the Treasury (Chief Whip)",
                     "postHolders": [holder(5000, "A Whip", 1, "2026-07-20")]}}],
}


def role(cid, title, body, current=True):
    return {"details": {"current": current, "started_on": "2026-07-22T00:00:00+01:00"},
            "links": {"role": [{"content_id": cid, "title": title, "document_type": "ministerial_role",
                                "web_url": "https://www.gov.uk/government/ministers/" + cid, "details": {"body": body}}]}}


GOVUK = {"links": {"ordered_ministerial_departments": [{
    "title": "Department of Health and Social Care",
    "links": {"ordered_roles": [{"content_id": "r1"}, {"content_id": "r2"}],
              "ordered_ministers": [
                  {"title": "The Rt Hon Alison McGovern MP", "links": {"role_appointments": [
                      role("r1", "Minister of State (Minister for Care)", "<p>Responsibilities include:</p><ul><li>adult social care</li><li>end of life</li></ul>"),
                      role("rx", "Minister for Something Else", "<p>Elsewhere</p>"),
                      role("r1", "An old role", "<p>Old</p>", current=False)]}},
                  {"title": "Baroness Merron", "links": {"role_appointments": [
                      role("r2", "Parliamentary Under-Secretary of State (Lords Minister)", "<p>Lords business</p>")]}},
                  {"title": "Jane Nobody MP", "links": {"role_appointments": [
                      role("r2", "Parliamentary Under-Secretary of State", "<p>Unmatched</p>")]}}]}}]}}


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    deps = pm.parse_departments(DEPARTMENTS)
    rows = [r for did, _n, _u in deps for r in pm.parse_posts(POSTS[did], did)]
    pm.store_posts(conn, deps, rows, True, STAMP)
    pm.store_responsibilities(conn, pm.match_members(conn, pm.parse_govuk(GOVUK)), STAMP)
    conn.execute("INSERT INTO members (id, name, party, house, current_mp, current_peer) VALUES (4083, 'Alison McGovern', 'Labour', 'Commons', 1, 0)")
    qs = [("pq:1", "[2]", "Department of Health and Social Care", 4083, "Alison McGovern", "Commons"),
          ("pq:2", "[2]", "Department of Health and Social Care", 4083, "Alison McGovern", "Commons"),
          ("pq:3", "[2]", "Ministry of Justice", 4500, "Sarah Sackman", "Commons"),
          ("pq:4", "[3]", "Department of Health and Social Care", 4100, "Baroness Merron", "Lords"),
          ("pq:5", "[11]", "Home Office", 4038, "Shabana Mahmood", "Commons")]     # migration only: left out
    for qid, areas, body, mid, name, house in qs:
        conn.execute("INSERT INTO items (id, captured_at, source_feed, item_type, event_date, issue_areas, triage_score, extra) "
                     "VALUES (?, ?, 'pq', 'pq', '2026-10-15', ?, 3, ?)", (qid, STAMP, areas, json.dumps({"department": body})))
        conn.execute("INSERT INTO pq_answerer VALUES (?,?,?,?,?,?,?,?,?)", (qid, mid, name, "Labour", house, 1, body, "2026-10-15", "2026-10-26"))
    conn.execute("INSERT INTO items (id, captured_at, source_feed, item_type, event_date, issue_areas, triage_score, extra) "
                 "VALUES ('pq:6', ?, 'pq', 'pq', '2026-10-16', '[9]', 3, ?)", (STAMP, json.dumps({"department": "Home Office"})))
    conn.execute("INSERT INTO member_post VALUES (999, 'government', 'Minister of State (Home Office)', '2025-09-06', '2026-07-21')")
    conn.execute("INSERT INTO members (id, name, party, house, current_mp, current_peer) VALUES (999, 'Old Minister', 'Labour', 'Commons', 1, 0)")
    conn.execute("INSERT INTO dv_post VALUES ('scotland', '2098', 'government', 'First Minister', '2026-05-19', NULL, ?, ?)", (STAMP, STAMP))
    conn.execute("INSERT INTO dv_post VALUES ('scotland', '1735', 'government', 'Cabinet Secretary for Health and Care', '2026-05-20', NULL, ?, ?)", (STAMP, STAMP))
    conn.execute("INSERT INTO dv_post VALUES ('scotland', '4966', 'government', 'Cabinet Secretary for Finance and the Constitution', '2016-05-18', NULL, ?, ?)", (STAMP, STAMP))
    conn.execute("INSERT INTO dv_post VALUES ('scotland', '5591', 'government', 'Parliamentary Liaison Officer to the Office of the First Minister', '2026-06-14', NULL, ?, ?)", (STAMP, STAMP))
    conn.execute("INSERT INTO dv_post VALUES ('ni', '5808', 'government', 'Minister -- Department of Health', NULL, NULL, ?, ?)", (STAMP, STAMP))
    for pid, name in (("2098", "Swinney, John"), ("1735", "Constance, Angela"), ("4966", "Mackay, Derek")):
        conn.execute("INSERT INTO sp_members (person_id, name, is_current, party, first_seen, last_seen) VALUES (?, ?, ?, 'Scottish National Party', ?, ?)",
                     (pid, name, 0 if pid == "4966" else 1, STAMP, STAMP))
    conn.execute("INSERT INTO ni_members (person_id, name, display_name, party, first_seen, last_seen) VALUES ('5808', 'Butler, Robbie', 'Mr Robbie Butler', 'Ulster Unionist Party', ?, ?)", (STAMP, STAMP))
    conn.commit()
    return conn


AREAS = {2: "Assisted dying", 3: "Gender medicine children", 9: "Marriage family", 11: "Migration", 13: "Organ donation"}


class Collector(unittest.TestCase):
    def test_names_and_departments_normalise(self):
        self.assertEqual(pm.norm_name("The Rt Hon Dan Jarvis MBE MP"), "dan jarvis")
        self.assertEqual(pm.norm_name("The Rt Hon the Baroness Smith of Basildon PC"), "baroness smith of basildon")
        self.assertEqual(pm.norm_name("Mr Douglas Alexander"), "douglas alexander")
        self.assertEqual(pm.dept_key("Treasury"), pm.dept_key("HM Treasury"))
        self.assertEqual(pm.dept_key("Foreign, Commonwealth & Development Office"),
                         pm.dept_key("Foreign, Commonwealth and Development Office"))

    def test_posts_parse_one_row_per_holder(self):
        rows = pm.parse_posts(POSTS[118], 118)
        self.assertEqual([r["member_id"] for r in rows], [420, 4083, 4100])
        self.assertEqual(rows[2]["house"], "Lords")
        self.assertEqual(rows[0]["started"], "2026-07-20")

    def test_govuk_keeps_current_roles_of_the_department_and_matches_by_name(self):
        conn = store()
        got = conn.execute("SELECT person, member_id, role, body FROM gov_responsibilities ORDER BY role").fetchall()
        roles = [r[2] for r in got]
        self.assertIn("Minister of State (Minister for Care)", roles)
        self.assertNotIn("Minister for Something Else", roles)     # not one of the department's roles
        self.assertNotIn("An old role", roles)                      # not current
        by = {r[0]: r for r in got}
        self.assertEqual(by["The Rt Hon Alison McGovern MP"][1], 4083)
        self.assertEqual(by["Baroness Merron"][1], 4100)
        self.assertIsNone(by["Jane Nobody MP"][1])                  # never a guess
        self.assertIn("• adult social care", by["The Rt Hon Alison McGovern MP"][3])

    def test_forename_prefix_match_within_department(self):
        conn = store()
        rows = pm.match_members(conn, [{"department": "Department of Health and Social Care", "person": "Alison McGovern MP"},
                                       {"department": "Home Office", "person": "Ali McGovern"}])
        self.assertEqual(rows[0]["member_id"], 4083)
        self.assertIsNone(rows[1]["member_id"])                     # another department: no

    def test_complete_pull_marks_the_missing_gone_and_a_partial_one_does_not(self):
        conn = store()
        deps = pm.parse_departments(DEPARTMENTS)
        rows = [r for r in pm.parse_posts(POSTS[118], 118) if r["member_id"] != 4100]
        self.assertEqual(pm.store_posts(conn, deps, rows, False, "2026-11-02T09:00:00+00:00"), 0)
        self.assertEqual(pm.store_posts(conn, deps, rows, True, "2026-11-02T09:00:00+00:00"), 3)   # Merron, Mahmood, the whip
        gone = conn.execute("SELECT gone_seen FROM gov_posts WHERE member_id = 4100").fetchone()[0]
        self.assertEqual(gone, "2026-11-02")

    def test_answer_parse_and_to_ask(self):
        a = pm.parse_answer({"value": {"answeringMemberId": 4147, "answeringBodyId": 29, "answeringBodyName": "DWP ",
                                       "dateAnswered": "2026-08-11T00:00:00"}})
        self.assertEqual(a, {"answering_member_id": 4147, "answering_body_id": 29, "answering_body": "DWP", "date_answered": "2026-08-11"})
        self.assertEqual(pm.to_ask(store(), TODAY), ["pq:6"])        # the only one not yet asked

    def test_plain_text(self):
        self.assertEqual(pm.plain("<p>A &amp; B</p><ul><li>one</li><li>two</li></ul>"), "A & B\n• one\n• two")


class Page(unittest.TestCase):
    def build(self, over=None):
        with tempfile.TemporaryDirectory() as tmp:
            path = over and os.path.join(tmp, "o.yaml")
            if over:
                with open(path, "w") as handle:
                    handle.write(over)
            out = mp.build(tmp, store(), AREAS, today=TODAY, override_path=path or os.path.join(tmp, "none.yaml"))
            with open(out, encoding="utf-8") as handle:
                return handle.read()

    def test_issue_leads_from_the_data(self):
        conn = store()
        got = {a["area"]: a for a in mp.by_issue(mp.questions(conn, TODAY), AREAS, {})}
        self.assertEqual(got[2]["depts"][0], ("Department of Health and Social Care", 2))
        self.assertEqual(got[2]["lead"], ["Department of Health and Social Care", "Ministry of Justice"])   # half as many counts
        self.assertEqual(got[2]["ministers"][0], (4083, 2))
        self.assertNotIn(11, got)
        self.assertEqual(got[13]["n"], 0)
        self.assertEqual(got[9]["depts"], [("Home Office", 1)])     # no answerer yet: the item's own department

    def test_override_puts_a_department_first(self):
        got = {a["area"]: a for a in mp.by_issue(mp.questions(store(), TODAY), AREAS, {13: ["Department of Health and Social Care"]})}
        self.assertEqual(got[13]["lead"], ["Department of Health and Social Care"])
        self.assertTrue(got[13]["set"])
        page = self.build("issues:\n  13: Department of Health and Social Care\n")
        self.assertIn("set in config/issue_departments.yaml", page)

    def test_page(self):
        page = self.build()
        self.assertIn("Ministers and departments", page)
        self.assertIn('href="/politicians/mps/4083.html"', page)
        self.assertIn('href="/politicians/peers/4100.html"', page)
        self.assertIn("https://members-api.parliament.uk/api/Members/4083/Thumbnail", page)
        self.assertIn("Lords minister", page)
        self.assertIn("adult social care", page)
        self.assertIn("Answered most: <b>Alison McGovern</b> (2)", page)
        self.assertIn("Jane Nobody MP", page)                        # GOV.UK lists them; shown unmatched
        self.assertNotIn("A Whip", page.split("data-t=\"recent\"")[0])   # whips' office left out of the teams
        self.assertIn("Old Minister", page)                          # departure from member_post
        self.assertIn("Left", page)
        self.assertIn("Angela Constance", page)
        self.assertNotIn("Derek Mackay", page)                       # stale row of an earlier administration
        self.assertNotIn("Parliamentary Liaison Officer", page)
        self.assertIn("Mr Robbie Butler", page)
        self.assertIn('/politicians/mlas/5808.html', page)
        self.assertIn("Welsh Government", page)

    def test_empty_store_still_builds(self):
        with tempfile.TemporaryDirectory() as tmp:
            conn = db.init_db(sqlite3.connect(":memory:"))
            out = mp.build(tmp, conn, AREAS, today=TODAY, override_path=os.path.join(tmp, "none.yaml"))
            with open(out, encoding="utf-8") as handle:
                page = handle.read()
        self.assertIn("No ministerial posts collected yet", page)


if __name__ == "__main__":
    unittest.main()
