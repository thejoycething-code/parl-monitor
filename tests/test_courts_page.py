"""The courts page (src/courts_page.py) and its Supreme Court collector
(tools/pull_judgments.py), 26 October 2026: canned pages, an in-memory store."""

import datetime
import json
import os
import re
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, ROOT)

import pull_judgments as pj  # noqa: E402
from src import courts_page, db, filter as filt, home_page  # noqa: E402

TODAY = datetime.date(2026, 10, 26)

CASE_PENDING = """<html><body><nav>Home</nav><ol><li>Home</li><li>Cases</li><li>UKSC/2026/0101</li></ol>
<span>•</span><span>HUMAN RIGHTS</span><h1>R (on the application of Smith) (Appellant) v Secretary of State for Health (Respondent)</h1>
<span>Awaiting judgment</span><h2>Contents</h2><p>REPORTING RESTRICTIONS apply as to the identification of the Appellant.</p>
<h3>Case ID</h3><p>UKSC/2026/0101</p><h3>Issue</h3><p>Is the ban on <b>assisted suicide</b> in section 2 of the Suicide Act 1961 compatible with Article 8?</p>
<h3>Facts</h3><p>The appellant is terminally ill.</p><h3>Date of issue</h3><p>3 March 2026</p><h3>Case origin</h3><p>PTA</p>
<h3>Judgment appealed</h3><h4>Judgment appealed</h4><a>[2025] EWCA Civ 900</a>
<h3>Hearing dates</h3><h4>Full hearing</h4><dt>Start date</dt><dd>4 November 2026</dd><dt>End date</dt><dd>5 November 2026</dd>
<h3>Permission to Appeal decision date</h3><p>1 June 2026</p><h3>Permission to Appeal decision</h3><p>Granted</p></body></html>"""

CASE_DECIDED = """<html><body><ol><li>Home</li><li>Cases</li><li>UKSC/2024/0042</li></ol><span>•</span><span>EQUALITY</span>
<h1>For Women Scotland Ltd (Appellant) v The Scottish Ministers (Respondent)</h1><span>Judgment given</span><h2>Contents</h2>
<h3>Issue</h3><p>What does "sex" mean in the Equality Act 2010?</p><h3>Date of issue</h3><p>1 May 2024</p>
<h3>Judgment details</h3><dt>Judgment date</dt><dd>16 April 2025</dd><dt>Neutral citation</dt><dd>[2025] UKSC 16</dd></body></html>"""

CASE_OFF_GROUND = """<html><body><ol><li>Home</li><li>Cases</li><li>UKSC/2025/0028</li></ol><span>•</span><span>TAX</span>
<h1>HMRC (Respondent) v BlueCrest Capital Management (UK) LLP (Appellant)</h1><span>Permission to Appeal refused</span><h2>Contents</h2>
<h3>Issue</h3><p>Are certain members of an LLP to be treated as employees for tax purposes?</p><h3>Date of issue</h3><p>14 February 2025</p></body></html>"""

FUTURE = """<main><p>The following judgments will be handed down</p><h3>Wednesday 28 October 2026 at 9:45 am in Courtroom 1</h3>
<p>For Women Scotland Ltd (Appellant) v The Scottish Ministers (Respondent)</p><p>Lord Reed, Lord Hodge</p><a>Back to top</a>
<h4>Also in this section</h4><a href="/cases/uksc-2024-0042"><span>UKSC/2024/0042</span><span>For Women Scotland Ltd (Appellant) v The Scottish Ministers (Respondent)</span></a></main>"""

SITTINGS = """<table><tr><td>04-Nov-2026</td><td>05-Nov-2026</td><td>1</td><td>UKSC/2026/0101 </td><td>R (Smith) v SSH</td></tr>
<tr><td>05-Oct-2026</td><td>05-Oct-2026</td><td>3</td><td>JCPC/2025/0070</td><td>EGALLYS</td></tr></table>"""

PTA_CSV = ('Name,Panel,Decision,Decision Date,Reasons\n'
           '"UKSC/2026/0101\nR (on the application of Smith) (Appellant)\n[2025] EWCA Civ 900","Lord Sales\nLady Simler",Granted,"June 1, 2026",\n'
           '"UKSC/2026/0066\nAlom (Appellant) v FCA (Respondent)","Lord Sales",Refused,"July 30, 2026",The application does not raise an arguable point of law\n')


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    items = [
        ("judgment:[2026]EWHC2437(Admin)", "High Court (Administrative Court): Neil Cox v Director of Public Prosecutions [2026] EWHC 2437 (Admin)",
         "https://caselaw.nationalarchives.gov.uk/ewhc/admin/2026/2437", "2026-09-23", "[1, 7]",
         {"court": "High Court (Administrative Court)", "ncn": "[2026] EWHC 2437 (Admin)", "excerpt": "a safe access zone outside the clinic"}),
        ("judgment:[2026]EWCACiv1310", "Court of Appeal (Civil): SSHD v Hossain [2026] EWCA Civ 1310",
         "https://caselaw.nationalarchives.gov.uk/ewca/civ/2026/1310", "2026-10-15", "[11]",
         {"court": "Court of Appeal (Civil)", "ncn": "[2026] EWCA Civ 1310", "excerpt": "leave to remain"}),
        ("judgment:[2025]UKSC16", "Supreme Court: For Women Scotland Ltd v The Scottish Ministers [2025] UKSC 16",
         "https://caselaw.nationalarchives.gov.uk/uksc/2025/16", "2025-04-16", "[5]",
         {"court": "Supreme Court", "ncn": "[2025] UKSC 16", "excerpt": "biological sex"}),
    ]
    for iid, title, url, day, areas, extra in items:
        conn.execute("INSERT INTO items (id, captured_at, source_feed, item_type, title, url, event_date, issue_areas, extra) "
                     "VALUES (?, '2026-10-20', 'judgment', 'judgment', ?, ?, ?, ?, ?)", (iid, title, url, day, areas, json.dumps(extra)))
    pending = pj.parse_case(CASE_PENDING)
    pj.store(conn, pending, filt.FilterResult(matched_terms=["assisted suicide"], issue_areas=[2], tier=1), "2026-10-26",
             {"due": None})
    decided = pj.parse_case(CASE_DECIDED)
    pj.store(conn, decided, filt.FilterResult(matched_terms=["Equality Act 2010"], issue_areas=[5], tier=1), "2026-10-26")
    pj.store(conn, pj.parse_case(CASE_OFF_GROUND), None, "2026-10-26")
    refused = dict(pj.parse_case(CASE_OFF_GROUND), case_id="UKSC/2026/0066", title="X v Y (refused, on our ground)")
    pj.store(conn, refused, filt.FilterResult(matched_terms=["abortion"], issue_areas=[1], tier=1), "2026-10-26",
             {"decision": "Refused", "date": "2026-07-30", "reasons": "The application does not raise an arguable point of law"})
    conn.commit()
    return conn


class Parsers(unittest.TestCase):
    def test_case_page_fields(self):
        c = pj.parse_case(CASE_PENDING)
        self.assertEqual(c["case_id"], "UKSC/2026/0101")
        self.assertEqual(c["status"], "Awaiting judgment")
        self.assertEqual(c["area_of_law"], "Human rights")
        self.assertIn("assisted suicide", c["issue"])
        self.assertNotIn("terminally ill", c["issue"])          # Facts are not the Issue
        self.assertEqual((c["hearing_start"], c["hearing_end"]), ("2026-11-04", "2026-11-05"))
        self.assertEqual((c["pta_decision"], c["pta_date"]), ("Granted", "2026-06-01"))
        self.assertEqual(c["appealed"], "[2025] EWCA Civ 900")
        self.assertEqual(c["restrictions"], 1)
        d = pj.parse_case(CASE_DECIDED)
        self.assertEqual((d["judgment_date"], d["ncn"]), ("2025-04-16", "[2025] UKSC 16"))
        self.assertIsNone(pj.parse_case("<html><body>Not found</body></html>"))
        bare = pj.parse_case(CASE_OFF_GROUND.replace("<span>Permission to Appeal refused</span>", ""))
        self.assertEqual((bare["case_id"], bare["status"]), ("UKSC/2025/0028", None))   # a few pages show no status
        new = pj.parse_case(CASE_OFF_GROUND.replace("<span>•</span><span>TAX</span>", ""))
        self.assertEqual((new["title"][:4], new["area_of_law"], new["status"]), ("HMRC", None, "Permission to Appeal refused"))

    def test_listings(self):
        self.assertEqual(pj.parse_future(FUTURE), {"UKSC/2024/0042": "2026-10-28"})
        self.assertEqual(pj.parse_sittings(SITTINGS), {"UKSC/2026/0101": ("2026-11-04", "2026-11-05")})
        self.assertEqual(pj.case_ids(SITTINGS), ["UKSC/2026/0101"])            # the Privy Council is not a UK court
        self.assertEqual(pj.case_ids('<a href="/cases/uksc-2025-0031">x</a>'), ["UKSC/2025/0031"])
        rows = pj.parse_pta_csv(PTA_CSV)
        self.assertEqual([r["case_id"] for r in rows], ["UKSC/2026/0101", "UKSC/2026/0066"])
        self.assertEqual(rows[1]["date"], "2026-07-30")
        self.assertIn("arguable point of law", rows[1]["reasons"])
        self.assertEqual(pj.pta_slugs(TODAY, 2), ["permission-to-appeal-september-2026", "permission-to-appeal-august-2026"])
        self.assertEqual(pj.pta_slugs(datetime.date(2026, 1, 5), 1), ["permission-to-appeal-december-2025"])

    def test_decided_cases_are_not_read_again(self):
        self.assertTrue(pj.settled({"status": "Judgment given", "judgment_date": "2025-04-16"}))
        self.assertTrue(pj.settled({"status": "Permission to Appeal refused", "judgment_date": None}))
        self.assertFalse(pj.settled({"status": "Awaiting judgment", "judgment_date": None}))

    def test_court_groups(self):
        g = courts_page.court_group
        self.assertEqual(g("Supreme Court", "[2025] UKSC 16"), "uksc")
        self.assertEqual(g("Court of Appeal (Criminal)", "[2026] EWCA Crim 1"), "ca")
        self.assertEqual(g("High Court (Family Division)", "[2026] EWHC 2486 (Fam)"), "hc")
        self.assertEqual(g("Upper Tribunal", "[2026] UKUT 12 (IAC)"), "trib")
        self.assertEqual(g("Court of Session", "[2026] CSOH 4"), "scot")
        self.assertEqual(g("", "[2026] NICA 3"), "ni")


class Page(unittest.TestCase):
    def build(self, conn=None):
        conn = conn or store()
        with tempfile.TemporaryDirectory() as site:
            path = courts_page.build(site, conn, {1: "Life", 2: "Assisted dying", 5: "Sex and gender", 7: "Free speech", 11: "Migration"},
                                     today=TODAY)
            self.assertTrue(path.endswith("courts.html"))
            with open(path, encoding="utf-8") as handle:
                return handle.read()

    def data(self, page):
        return json.loads(re.search(r"window\.CT = (\{.*?\});\n", page, re.S).group(1))["rows"]

    def test_rows_newest_first_migration_left_out_twins_merged(self):
        rows = self.data(self.build())
        self.assertEqual([r["d"] for r in rows], sorted((r["d"] for r in rows), reverse=True))
        self.assertFalse([r for r in rows if "Hossain" in r["t"]])                # migration only
        self.assertFalse([r for r in rows if "BlueCrest" in r["t"]])             # off our ground
        fws = [r for r in rows if r["n"] == "[2025] UKSC 16"]
        self.assertEqual(len(fws), 1)                                            # the sweep's row and the Court's, one row
        self.assertEqual(fws[0]["u"], "https://caselaw.nationalarchives.gov.uk/uksc/2025/16")
        self.assertEqual(fws[0]["u2"], "https://www.supremecourt.uk/cases/uksc-2024-0042")
        self.assertIn('"sex" mean', fws[0]["s"])                                 # the Court's Issue, verbatim
        cox = next(r for r in rows if r["n"] == "[2026] EWHC 2437 (Admin)")
        self.assertEqual((cox["k"], cox["c"], cox["t"]), ("judgment", "hc", "Neil Cox v Director of Public Prosecutions"))
        self.assertEqual(cox["ar"], "Life, Free speech")

    def test_linked_cases_decided_in_one_judgment_are_one_row(self):
        conn = store()
        twin = dict(pj.parse_case(CASE_DECIDED), case_id="UKSC/2024/0043", title="A linked appeal")
        pj.store(conn, twin, filt.FilterResult(matched_terms=["Equality Act 2010"], issue_areas=[5], tier=1), "2026-10-26")
        rows = [r for r in self.data(self.build(conn)) if r["n"] == "[2025] UKSC 16"]
        self.assertEqual(len(rows), 1)
        self.assertIn("A linked appeal", rows[0]["t"])

    def test_pending_and_permission(self):
        rows = self.data(self.build())
        smith = next(r for r in rows if r.get("id") == "UKSC/2026/0101")
        self.assertEqual((smith["k"], smith["d"], smith["st"]), ("pending", "2026-11-04", "Awaiting judgment"))
        self.assertTrue(smith["x"])
        refused = next(r for r in rows if r.get("id") == "UKSC/2026/0066")
        self.assertEqual((refused["k"], refused["d"]), ("pta", "2026-07-30"))
        self.assertIn("arguable point of law", refused["rs"])

    def test_page_furniture(self):
        page = self.build()
        for words in ("Courts and judgments", "Open Justice Licence v2.0", "Open Government Licence v3.0", "Find Case Law",
                      "Coming up in the Supreme Court", 'id="ct-area"', 'id="ct-year"', 'id="ct-q"', "Reporting restrictions"):
            self.assertIn(words, page)
        for label in ("Supreme Court", "Court of Appeal", "High Court", "Tribunals", "Scottish courts", "Northern Ireland courts"):
            self.assertIn(">{0}</button>".format(label), page)
        self.assertIn("4 Nov", page)                                             # the hearing in the side panel

    def test_empty_store_says_so(self):
        page = self.build(db.init_db(sqlite3.connect(":memory:")))
        self.assertEqual(self.data(page), [])
        self.assertIn("No court case on our issues is stored yet.", page)
        self.assertIn("No Supreme Court hearing or hand-down on our issues is listed.", page)


class HomeLink(unittest.TestCase):
    def test_courts_card_links_to_the_page(self):
        doc = home_page.parse("# Week of 26 October 2026\n\n## Courts\n\nA judgment.\n")
        page = home_page.render(doc)
        self.assertIn('Courts <a href="/courts.html">All →</a></h2>', page)


if __name__ == "__main__":
    unittest.main()
