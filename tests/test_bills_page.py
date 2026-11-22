"""The Bills section (src/bills_page.py) and its two collectors
(tools/pull_bill_stages.py, tools/pull_sis.py), on canned API payloads and an
in-memory store. 26 October 2026."""

import datetime
import json
import os
import re
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import bills_page, db, home_page  # noqa: E402
import pull_bill_stages  # noqa: E402
import pull_sis  # noqa: E402

BILL = {"billId": 4124, "shortTitle": "Health Bill", "longTitle": "A Bill to make provision about health.",
        "billTypeId": 1, "currentHouse": "Lords", "originatingHouse": "Commons", "isAct": False, "isDefeated": False,
        "billWithdrawn": None, "includedSessionIds": [40], "lastUpdate": "2026-10-23T18:26:58.01",
        "currentStage": {"id": 21233, "description": "Committee stage", "house": "Lords"},
        "sponsors": [{"member": {"memberId": 4504, "name": "Wes Streeting", "party": "Labour", "house": "Commons"},
                      "organisation": {"name": "Department of Health and Social Care"}},
                     {"member": {"memberId": 347, "name": "Baroness Merron", "party": "Labour", "house": "Lords"},
                      "organisation": None}]}
STAGES = {"items": [
    {"id": 20740, "stageId": 6, "description": "1st reading", "abbreviation": "1R", "house": "Commons", "sortOrder": 1,
     "sessionId": 40, "stageSittings": [{"date": "2026-05-14T00:00:00"}]},
    {"id": 20760, "stageId": 14, "description": "Programme motion", "abbreviation": "PM", "house": "Commons", "sortOrder": 3,
     "sessionId": 40, "stageSittings": [{"date": "2026-06-01T00:00:00"}]},
    {"id": 21130, "stageId": 9, "description": "Report stage", "abbreviation": "RS", "house": "Commons", "sortOrder": 8,
     "sessionId": 40, "stageSittings": [{"date": "2026-09-08T00:00:00"}, {"date": "2026-09-07T00:00:00"}]},
    {"id": 21233, "stageId": 3, "description": "Committee stage", "abbreviation": "CS", "house": "Lords", "sortOrder": 13,
     "sessionId": 40, "stageSittings": [{"date": "2026-10-28T00:00:00"}, {"date": "2026-11-03T00:00:00"}]},
]}
EDITION = """# Parliamentary Monitor

### Bills we track, all legislatures

| Bill | Where | Stage | Next | Issue | Why we track it | Movement |
|---|---|---|---|---|---|---|
| [Health Bill](https://bills.parliament.uk/bills/4124) | Westminster | Lords, Committee stage | Wed 28 Oct | Gender medicine (children) | Puberty blockers | no change |
| Prostitution (Offences and Support) (Scotland) Bill | Holyrood | Stage 1, 3 Feb 2026 | none set | Prostitution |  | - |
"""


class FakeClient:
    """get_json by URL prefix; anything unknown raises FetchError."""

    def __init__(self, routes):
        self.routes, self.asked = routes, []

    def get_json(self, url, feed, slug, timeout=None, archive=True):
        self.asked.append(url)
        for prefix, payload in self.routes:
            if url.startswith(prefix):
                return payload
        from src.http import FetchError
        raise FetchError(url, feed, slug, 1, "no route")


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    conn.execute("INSERT INTO bills_board (bill_id, title, sponsor, house, stage, next_key_date, areas, status) VALUES "
                 "(4124, 'Health Bill', 'Wes Streeting', 'Lords', 'Committee stage', '2026-10-28', '3', 'live')")
    conn.execute("INSERT INTO bills_board (bill_id, title, sponsor, house, stage, next_key_date, areas, status, closed_note) VALUES "
                 "(3909, 'Children’s Wellbeing and Schools Act 2026', 'Bridget Phillipson', 'Unassigned', 'Royal Assent', "
                 "'TBA', '', 'closed', 'Royal Assent 2026-04-29')")
    conn.execute("INSERT INTO members (id, name, house, current_mp) VALUES (4592, 'Dr Caroline Johnson', 'Commons', 1)")
    for aid, stage_id, stage, house, num, decision, tier in (
            ("a1", 21130, "Report stage", "Commons", "NC142", "NoDecision", 1),
            ("a2", 21130, "Report stage", "Commons", "NC37", "WithdrawnBeforeDebate", 1),
            ("a3", 21130, "Report stage", "Commons", "12", "Agreed", None),
            ("a4", 21233, "Committee stage", "Lords", "", "NoDecision", 2)):
        conn.execute("INSERT INTO bill_amendments (amendment_id, bill_id, stage_id, stage, house, marshalled, kind, summary, "
                     "lines, lead, sponsors, decision, tier, first_seen, last_seen) VALUES (?,4124,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                     (aid, stage_id, stage, house, num, "AddClauseOrSchedule", "To move the following Clause— “Puberty blockers",
                      "Full text of " + aid, "Dr Caroline Johnson", json.dumps(["Dr Caroline Johnson", "Rebecca Paul"]),
                      decision, tier, "2026-10-11", "2026-10-18"))
    conn.execute("INSERT INTO items (id, captured_at, source_feed, item_type, title, url, event_date) VALUES "
                 "('division:2501', '2026-09-08', 'division', 'division', 'Division #90 (200-300): Health Bill Report Stage: "
                 "New Clause 142', 'https://votes.parliament.uk/Votes/Commons/Division/2501', '2026-09-08')")
    return conn


class CollectorTests(unittest.TestCase):
    def test_parse_bill_and_stages(self):
        b = pull_bill_stages.parse_bill(BILL)
        self.assertEqual(b["bill_type"], "Government Bill")
        self.assertEqual(b["current_stage_id"], 21233)
        self.assertEqual([s["name"] for s in b["sponsors"]], ["Wes Streeting", "Baroness Merron"])
        st = pull_bill_stages.parse_stages(STAGES)
        self.assertEqual(st[2]["sittings"], ["2026-09-07", "2026-09-08"])        # sorted
        self.assertEqual([s["sort_order"] for s in st], [1, 3, 8, 13])

    def test_pull_stores_and_keeps_old_rows_on_failure(self):
        conn = store()
        client = FakeClient([(pull_bill_stages.BILLS_API + "/Bills/4124/Stages", STAGES),
                             (pull_bill_stages.BILLS_API + "/Bills/4124", BILL)])
        stored, failed = pull_bill_stages.pull(conn, client, [4124, 9999], today="2026-10-26", log=lambda *_: None)
        self.assertEqual((stored, failed), (1, 1))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM uk_bill_stages WHERE bill_id = 4124").fetchone()[0], 4)
        stored, failed = pull_bill_stages.pull(conn, FakeClient([]), [4124], today="2026-10-27", log=lambda *_: None)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM uk_bill_stages WHERE bill_id = 4124").fetchone()[0], 4)

    def test_sis_by_taxonomy_and_by_act(self):
        conn = store()
        api = pull_sis.API
        recent = {"items": [
            {"value": {"id": "AAA", "name": "Abortion (Amendment) Regulations 2026", "commonsLayingDate": "2026-10-01T00:00:00",
                       "procedure": {"name": "Made negative"}, "paperPrefix": "SI", "paperYear": "2026", "paperNumber": 900}},
            {"value": {"id": "BBB", "name": "Marine Licensing (Fees) Regulations 2026", "commonsLayingDate": "2026-10-02T00:00:00"}},
        ]}
        old = {"items": [{"value": {"id": "OLD", "name": "Abortion Regulations 2023", "commonsLayingDate": "2023-01-01T00:00:00"}}]}
        under = {"items": [{"value": {"id": "CCC", "name": "Schools (Establishment) Regulations 2026",
                                      "commonsLayingDate": "2026-05-20T00:00:00", "procedure": {"name": "Draft affirmative"}}}]}
        detail = lambda sid, acts: {"value": {"id": sid, "name": sid, "procedure": {"name": "Made negative"},
                                              "link": "https://www.legislation.gov.uk/x", "enablingActs": [{"name": a} for a in acts]}}
        steps = [{"itemDate": "2026-10-01T00:00:00", "houses": ["Commons"], "steps": ["Laid before the House of Commons"]},
                 {"itemDate": "2026-11-20T00:00:00", "houses": [], "steps": ["Objection period ends"]}]
        client = FakeClient([
            (api + "/StatutoryInstrument?Take=500&Skip=0", recent), (api + "/StatutoryInstrument?Take=500&Skip=500", old),
            (api + "/ActOfParliament?Name=", [{"id": "ACT1", "name": "Children's Wellbeing and Schools Act 2026"}]),
            (api + "/StatutoryInstrument?ActOfParliamentId=ACT1", under),
            (api + "/StatutoryInstrument/AAA/BusinessItems", steps), (api + "/StatutoryInstrument/CCC/BusinessItems", []),
            (api + "/StatutoryInstrument/AAA", detail("AAA", ["Abortion Act 1967"])),
            (api + "/StatutoryInstrument/CCC", detail("CCC", ["Children’s Wellbeing and Schools Act 2026"])),
        ])
        from src import filter as filt
        tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
        wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
        got = pull_sis.collect(conn, client, tax, wl, today="2026-10-26", log=lambda *_: None)
        self.assertEqual((got["window"], got["stored"]), (2, 2))
        rows = {r[0]: r for r in conn.execute("SELECT id, bill_id, reason, deadline, paper FROM uk_sis")}
        self.assertEqual(set(rows), {"AAA", "CCC"})                  # the marine SI matched nothing
        self.assertEqual(rows["AAA"][2:], ("taxonomy", "2026-11-20", "SI 2026/900"))
        self.assertEqual(rows["CCC"][1:3], (3909, "act"))
        self.assertIsNone(rows["CCC"][3])                            # no recorded period end: none invented


class PageTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        pull_bill_stages.store(self.conn, pull_bill_stages.parse_bill(BILL), pull_bill_stages.parse_stages(STAGES), "2026-10-26")
        self.conn.execute("INSERT INTO uk_sis (id, name, procedure, laid, bill_id, reason, areas, deadline, deadline_kind, url, "
                          "first_seen, last_seen) VALUES ('CCC', 'Schools Regulations 2026', 'Made negative', '2026-05-20', 3909, "
                          "'act', '[]', '2026-07-10', 'objection', 'https://statutoryinstruments.parliament.uk/instrument/CCC', "
                          "'2026-10-26', '2026-10-26')")
        self.conn.execute("INSERT INTO uk_sis (id, name, procedure, laid, reason, areas, url, first_seen, last_seen) VALUES "
                          "('MIG', 'Immigration (Fees) Regulations 2026', 'Made negative', '2026-09-10', 'taxonomy', '[11]', 'u', "
                          "'2026-10-26', '2026-10-26')")
        self.site = tempfile.mkdtemp()
        self.paths = bills_page.write(self.site, self.conn, {3: "Gender medicine (children)"}, markdown=EDITION,
                                      edition_date=datetime.date(2026, 10, 26))

    def read(self, rel):
        with open(os.path.join(self.site, rel), encoding="utf-8") as handle:
            return handle.read()

    def data(self, page, name):
        return json.loads(re.search(r"window\." + name + r" = (.*?);(?:function|\n|\(function)", page, re.S).group(1))

    def test_index_and_pages_written(self):
        names = sorted(os.listdir(os.path.join(self.site, "bills")))
        self.assertEqual(names, ["childrens-wellbeing-and-schools-act-2026.html", "health-bill.html",
                                 "prostitution-offences-and-support-scotland-bill.html"])
        page = self.read("bills.html")
        self.assertIn('id="side"', page)                              # wrapped in the sidebar
        d = self.data(page, "BL")
        health = next(b for b in d["bills"] if b["s"] == "health-bill")
        self.assertIn('class="trk"', health["tr"])                    # Home's track markup
        self.assertIn(["2026-10-28", "Lords committee stage (day 1)"], health["d"])   # the browser picks the next
        self.assertEqual(health["d"], sorted(health["d"]))
        self.assertEqual(health["am"], "3 of our amendments · 1 negatived on division · 1 withdrawn · 1 no decision")
        act = next(b for b in d["bills"] if b["act"])
        self.assertEqual(act["t"], "Children’s Wellbeing and Schools Act 2026")
        self.assertEqual([s["t"] for s in d["sis"]], ["Schools Regulations 2026"])   # migration-only SI hidden
        self.assertEqual(d["sis"][0]["bs"], "childrens-wellbeing-and-schools-act-2026")

    def test_bill_page_journey_and_amendments(self):
        page = self.read("bills/health-bill.html")
        self.assertIn("Commons: Report stage", page)
        self.assertNotIn("Programme motion", page)                    # procedural motions left out
        self.assertIn("Ayes 200, Noes 300", page)                     # the vote hangs on its stage
        self.assertIn("Lords report", page)                           # steps still to come
        rows = {a["i"]: a for a in self.data(page, "BA")}
        # The Bills API says NoDecision, but the Commons divided on New Clause 142 (27 October 2026)
        self.assertEqual((rows["a1"]["oc"], rows["a1"]["tl"]), ("Negatived on division", "200–300"))
        self.assertEqual(rows["a1"]["nx"], "Lords committee")         # next chance after Commons report
        self.assertEqual(rows["a1"]["nd"], ["2026-10-28", "2026-11-03"])
        self.assertEqual(rows["a2"]["oc"], "Withdrawn")
        self.assertEqual(rows["a3"]["nx"], "In the bill")
        self.assertFalse(rows["a3"]["our"])
        self.assertEqual(rows["a4"]["nx"], "This stage, still sitting")
        self.assertIn('/politicians/mps/4592.html', rows["a1"]["ld"])
        self.assertIn('/politicians/peers/347.html', page)            # a sponsor by member id

    def test_act_page_has_regulations(self):
        page = self.read("bills/childrens-wellbeing-and-schools-act-2026.html")
        self.assertIn("Regulations made under this Act", page)
        self.assertIn("statutoryinstruments.parliament.uk/instrument/CCC", page)
        self.assertNotIn('id="am-body"', page)                       # no amendments stored: no tracker

    def test_devolved_page_says_no_history(self):
        page = self.read("bills/prostitution-offences-and-support-scotland-bill.html")
        self.assertIn("Stage history is not collected for Holyrood bills yet", page)


    def test_scoreboard_and_what_changed(self):
        """C2 and C7 (Chris, 22 November 2026)."""
        page = self.read("bills/health-bill.html")
        self.assertIn('class="am-sc"', page)
        self.assertIn('<div class="lost"><b>1</b><span>Lost</span></div>', page)
        self.assertIn('<div class="dropped"><b>1</b><span>Dropped</span></div>', page)
        self.assertIn('<div class="waiting"><b>1</b><span>Waiting</span></div>', page)
        self.assertIn('id="ch-l"', page)
        ch = json.loads(re.search(r"window\.BC = (.*?);window\.BA", page, re.S).group(1))
        self.assertEqual(ch, sorted(ch, key=lambda c: c["d"], reverse=True))
        kinds = {c["k"] for c in ch}
        self.assertIn("Vote", kinds)
        self.assertIn("Sitting", kinds)
        self.assertTrue(all(c["d"] <= datetime.date.today().isoformat() for c in ch))

    def test_changes_helper(self):
        b = {"stages": [{"description": "Report stage", "house": "Commons", "sittings": ["2026-10-27", "2099-01-01"]}],
             "votes": [], "packs": [], "briefs": [],
             "arows": [{"fs": "2026-10-20", "ds": "2026-10-28", "our": True, "n": "NC1", "h": "Clause", "sg": "Commons report",
                        "oc": "Negatived on division", "tl": "200–300"},
                       {"fs": "2026-10-20", "ds": "", "our": False, "n": "2", "h": "x", "sg": "", "oc": "No decision", "tl": ""},
                       {"fs": "2026-10-20", "ds": "", "our": False, "n": "3", "h": "y", "sg": "", "oc": "No decision", "tl": ""}]}
        ch = bills_page.changes(b, today=datetime.date(2026, 11, 1))
        self.assertEqual([c["k"] for c in ch], ["Decided", "Sitting", "Tabled", "Tabled"])
        self.assertIn("negatived on division, 200–300", ch[0]["t"])
        self.assertIn("2 other amendments", " ".join(c["t"] for c in ch))

class HelperTests(unittest.TestCase):
    def test_next_iso_rolls_the_year(self):
        ref = datetime.date(2026, 10, 26)
        self.assertEqual(bills_page.next_iso("Fri 5 Feb", ref), "2027-02-05")
        self.assertEqual(bills_page.next_iso("Tue 27 Oct", ref), "2026-10-27")
        self.assertIsNone(bills_page.next_iso("none set", ref))

    def test_track_pos(self):
        self.assertEqual(bills_page.track_pos("Commons", "Report stage"), 3)
        self.assertEqual(bills_page.track_pos("Lords", "Committee stage"), 7)
        self.assertEqual(bills_page.track_pos("Lords", "2nd reading", first="Lords"), 1)
        self.assertIsNone(bills_page.track_pos("Commons", "Programme motion"))

    def test_home_card_links_to_bill_pages(self):
        sec = home_page.parse(EDITION)["sections"][0]
        html_ = home_page._bills(sec)
        self.assertIn('href="/bills.html"', html_)
        self.assertIn('href="/bills/health-bill.html"', html_)
        self.assertNotIn("/tracker/#tracker/bill", html_)


if __name__ == "__main__":
    unittest.main()
