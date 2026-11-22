"""Australia's committees (src/au_committees.py, tools/au_committees.py), the
Committees page's Australian tabs (src/country_committees_page.py) and the
agenda's reporting dates and notices (src/agendas/au.py). No network: the
Parliamentary Handbook's answers of 29 October 2026 (five current
committees; CS116's and CH105's members, trimmed) and OpenAustralia's Senate
day files of 14 and 15 October 2026, trimmed to their COMMITTEES and
NOTICES sections."""

import datetime
import gzip
import importlib.util
import json
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
FIX = os.path.join(ROOT, "tests", "fixtures", "au")

from src import au_committees as C  # noqa: E402
from src import country_committees_page as ccp, db  # noqa: E402
from src.agendas import au as au_agenda  # noqa: E402
from src.http import FetchError  # noqa: E402


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


auc = _load("au_committees")


def gz(name):
    with gzip.open(os.path.join(FIX, name), "rb") as fh:
        return fh.read()


def js(name):
    return json.loads(gz(name).decode("utf-8"))


OCT15 = gz("senate_committees_2026-10-15.xml.gz")
OCT14 = gz("senate_committees_2026-10-14.xml.gz")
LISTING = '<a href="{0}.xml">{0}.xml</a>          {1}  553K\n'


class FakeClient:
    def __init__(self, days=None, json_by_url=None):
        self.days = days or {}
        self.json_by_url = json_by_url or {}
        self.fetched = []

    def get_text(self, url, feed, slug, archive=True, **kw):
        folder = "representatives" if "representatives_debates" in url else "senate"
        rows = "".join(LISTING.format(d, "2026-10-16 09:05") for (f, d) in self.days if f == folder)
        return "<pre>" + (rows or LISTING.format("2024-01-01", "2024-01-02 09:05")) + "</pre>"

    def get_bytes(self, url, feed, slug, archive=True, **kw):
        self.fetched.append(url)
        for (folder, date), raw in self.days.items():
            if url.endswith("{0}_debates/{1}.xml".format(folder, date)):
                return raw
        raise FetchError(url, feed, slug, 1, None)

    def get_json(self, url, feed, slug, archive=True, **kw):
        self.fetched.append(url)
        if url in self.json_by_url:
            return self.json_by_url[url]
        raise FetchError(url, feed, slug, 1, None)


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    conn.execute("INSERT INTO au_bills (bill_id, parliament, title, areas) VALUES "
                 "('r7601', 48, 'Online Safety Amendment (Digital Duty of Care) Bill 2026', '[7]')")
    for phid, name, party, current in (("316555", "Ellie Whiteaker", "Australian Labor Party", 1),
                                       ("298839", "Penny Allman-Payne", "Australian Greens", 1),
                                       ("243273", "Anne Ruston", "Liberal Party", 1),
                                       ("F49", "Carol Brown", "Australian Labor Party", 0)):
        conn.execute("INSERT INTO au_members (person_id, name, party, phid, current) VALUES (?,?,?,?,?)",
                     ("p" + phid, name, party, phid, current))
    conn.commit()
    return conn


class HandbookTests(unittest.TestCase):
    def test_committees_and_the_stale_one(self):
        got = {c["cid"]: c for c in C.parse_committees(js("handbook_committees_current.json.gz"))}
        self.assertEqual(got["CS116"]["chamber"], "Senate")
        self.assertIsNone(C.committee_stale(got["CS116"]))
        # CH105 is marked current but sat only in the 47th Parliament.
        self.assertIn("47th", C.committee_stale(got["CH105"]))

    def test_members_seats_and_stale_services(self):
        cs116 = {"cid": "CS116", "chamber": "Senate", "ended": "", "parliaments": [47, 48]}
        rows = C.parse_members(js("handbook_committeemembers_CS116.json.gz"))
        open_ = [m for m in rows if not m["ended"]]
        self.assertEqual(len(open_), 7)
        self.assertTrue(C.is_seat("Chair, Member"))
        self.assertTrue(C.is_seat("Deputy Chair"))
        self.assertFalse(C.is_seat("Substitute member"))
        self.assertIsNone(C.member_stale(open_[0], cs116))
        house = {"cid": "CH80", "chamber": "House", "ended": "", "parliaments": [47, 48]}
        old = {"phid": "X", "started": "2022-07-28", "ended": ""}
        self.assertIn("ends with the House", C.member_stale(old, house))
        self.assertIsNone(C.member_stale(dict(old, started="2025-07-23"), house))
        self.assertIn("no longer in Parliament", C.member_stale(dict(old, started="2025-07-23"), house, left=True))
        self.assertEqual(C.display_name("WHITEAKER, Ellie"), "Ellie Whiteaker")

    def test_the_tool_reads_committees_then_members_and_the_panel_counts_only_seats(self):
        conn = store()
        client = FakeClient(json_by_url={
            C.COMMITTEES_URL: js("handbook_committees_current.json.gz"),
            C.MEMBERS_URL.format("CS116"): js("handbook_committeemembers_CS116.json.gz"),
            C.MEMBERS_URL.format("CH105"): js("handbook_committeemembers_CH105.json.gz")})
        n, read, gaps = auc.handbook(conn, client, "2026-10-29", log=lambda *a: None)
        self.assertEqual((n, read, gaps), (5, 2, 3))            # three member lists not in the fake
        stale = conn.execute("SELECT stale FROM au_committee_members WHERE cid='CH105' AND ended IS NULL").fetchall()
        self.assertTrue(stale and all(s[0] for s in stale))
        # Carol Brown has left Parliament (au_members.current = 0): no seat.
        brown = conn.execute("SELECT stale FROM au_committee_members WHERE phid='F49' AND ended IS NULL").fetchone()
        self.assertIn("no longer in Parliament", brown[0])
        p = C.panel(conn)
        senate = [x[0] for x in p["Senate"]]
        line = [x for x in senate if x.startswith("Community Affairs: Legislation")][0]
        # Seven open services: Brown left, Steele-John a substitute: five seats.
        self.assertIn(": 5 seats", line)
        self.assertIn("chair Ellie Whiteaker", line)
        self.assertNotIn("Agriculture", " ".join(x[0] for x in p.get("House", [])))
        self.assertTrue(any("members not read yet" in x for x in senate))


class HansardTests(unittest.TestCase):
    def test_selection_of_bills_referrals_with_their_dates(self):
        ev = C.parse_committee_business(OCT15, "senate", "2026-10-15")
        refs = [e for e in ev if e["kind"] == "referral"]
        self.assertEqual(len(refs), 3)
        self.assertEqual(refs[0]["committee"], "Economics Legislation Committee")
        self.assertEqual(refs[0]["report_by"], "2026-11-11")
        self.assertEqual(refs[0]["bill_titles"][2], "Domestic Gas Reservation (Consequential Amendments) Bill 2026")
        self.assertEqual(refs[1]["bill_titles"], ["Online Safety Amendment (Digital Duty of Care) Bill 2026"])
        self.assertEqual(refs[1]["via"], "Selection of Bills Committee report No. 13 of 2026")
        self.assertEqual(refs[1]["outcome"], "agreed")

    def test_reports_responses_and_a_negatived_reference(self):
        ev = C.parse_committee_business(OCT15, "senate", "2026-10-15")
        rep = [e for e in ev if e["kind"] == "report"][0]
        self.assertEqual(rep["subject"], "financial support for state and territory infrastructure projects")
        resp = [e for e in ev if e["kind"] == "response"][0]
        self.assertIn("Offshore Petroleum", resp["subject"])
        ev = C.parse_committee_business(OCT14, "senate", "2026-10-14")
        ref = [e for e in ev if e["kind"] == "reference"][0]
        self.assertEqual((ref["report_by"], ref["outcome"]), ("2026-11-24", "negatived"))     # 28-32

    def test_a_reference_takes_its_matter_not_the_procedure_before_it(self):
        raw = ('<publicwhip><major-heading>COMMITTEES </major-heading><minor-heading>Education and Employment '
               'References Committee; Reference </minor-heading><speech id="uk.org.publicwhip/lords/2026-03-12.40.2" '
               'speakerid="uk.org.publicwhip/lord/1" speakername="A Senator" talktype="speech"><p>I seek leave to amend '
               'the motion before moving it.</p><p>Leave granted.</p><p>I move the motion as amended in the terms '
               'circulated in the chamber:</p><p>That the following matter be referred to the Education and Employment '
               'References Committee for inquiry and report by 20 November 2026: The rise in the number of Australian '
               'university graduates who struggle to find work.</p></speech><speech talktype="speech" '
               'speakerid="uk.org.publicwhip/lord/2" speakername="The President"><p>Question agreed to.</p></speech>'
               '</publicwhip>').encode()
        e = C.parse_committee_business(raw, "senate", "2026-03-12")[0]
        self.assertEqual(e["kind"], "reference")
        self.assertTrue(e["subject"].startswith("The rise in the number of Australian university graduates"))
        self.assertEqual((e["report_by"], e["outcome"]), ("2026-11-20", "agreed"))

    def test_bill_titles(self):
        self.assertEqual(C.bill_titles("the provisions of the Treasury Laws Amendment (Tax Reform No. 3) Bill 2026 "
                                       "and Income Tax Rates Amendment (Minimum Tax on Discretionary Trusts) Bill 2026"),
                         ["Treasury Laws Amendment (Tax Reform No. 3) Bill 2026",
                          "Income Tax Rates Amendment (Minimum Tax on Discretionary Trusts) Bill 2026"])
        self.assertEqual(C.bill_titles("the Sex Discrimination and Fair Work Amendment (Equality in Treatment in "
                                       "Religious Schools) Bill 2026 be"),
                         ["Sex Discrimination and Fair Work Amendment (Equality in Treatment in Religious Schools) "
                          "Bill 2026"])

    def pull(self, conn, client, raw_dir=None, today="2026-10-20"):
        return auc.hansard(conn, client, today, raw_dir=raw_dir, log=lambda *a: None)

    def test_the_tool_reads_each_day_once_and_joins_bills_by_title(self):
        conn = store()
        client = FakeClient({("senate", "2026-10-15"): OCT15, ("senate", "2026-10-14"): OCT14})
        s = self.pull(conn, client)
        self.assertEqual((s["days"], s["fetched"], s["gaps"]), (2, 2, 0))
        row = conn.execute("SELECT bills, areas, areas_from FROM au_committee_events WHERE kind='referral' AND "
                           "committee LIKE 'Environment%'").fetchone()
        self.assertEqual(json.loads(row[0]), ["r7601"])
        self.assertIn(7, json.loads(row[1]))
        self.assertEqual(row[2], "bill")
        self.assertEqual(self.pull(conn, client)["days"], 0)

    def test_a_day_archived_today_is_not_fetched_again(self):
        conn = store()
        with tempfile.TemporaryDirectory() as raw_dir:
            os.makedirs(os.path.join(raw_dir, "2026-10-20"))
            with gzip.open(os.path.join(raw_dir, "2026-10-20", "au-rollcalls_senate-2026-10-15.json.gz"), "wb") as fh:
                fh.write(OCT15)
            client = FakeClient({("senate", "2026-10-15"): None})
            s = self.pull(conn, client, raw_dir)
        self.assertEqual((s["days"], s["from_archive"], s["fetched"]), (1, 1, 0))
        self.assertEqual(client.fetched, [])


class PageAndAgendaTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        auc.hansard(self.conn, FakeClient({("senate", "2026-10-15"): OCT15, ("senate", "2026-10-14"): OCT14}),
                    "2026-10-20", log=lambda *a: None)

    def test_inquiry_cards_on_our_issues(self):
        cards = C.inquiries(self.conn, {7: "Free speech"}, datetime.date(2026, 10, 20))
        senate = cards["Senate"]
        online = [c for c in senate if "Online Safety" in c["t"]]
        self.assertEqual(len(online), 1)                 # the negatived reference and the referral: one card
        c = online[0]
        self.assertEqual(c["st"], "open")
        self.assertEqual(c["ar"], ["Free speech"])
        kinds = [s["ty"] for s in c["s"]]
        self.assertIn("Referral moved (negatived)", kinds)
        self.assertIn("Referred to the committee (agreed)", kinds)
        self.assertIn("Reporting date", kinds)            # 20 November 2026, still ahead
        self.assertEqual(c["sh"], "In the Hansard")

    def test_the_committees_page_has_the_australian_tabs_and_says_what_is_missing(self):
        legs, order = ccp.legs(self.conn, "au", {7: "Free speech"}, datetime.date(2026, 10, 20))
        self.assertIn("senate", legs)
        self.assertIn("aph.gov.au, which refuses our collectors", legs["senate"]["about"])
        self.assertIn("Not collected: public hearings, witnesses, submissions", legs["senate"]["about"])

    def test_agenda_reporting_dates_the_latest_set_and_never_a_negatived_one(self):
        points = au_agenda.committee_dates(self.conn, "2026-10-20", "2026-12-31")
        online = [p for p in points if "Online Safety" in p["title"]]
        self.assertEqual(len(online), 1)
        self.assertEqual(online[0]["date"], "2026-11-20")          # not the negatived 24 November
        self.assertEqual(online[0]["kind"], "committee")
        self.assertEqual(online[0]["refs"], ["r7601"])
        self.assertTrue(online[0]["body"].startswith("Senate committee: "))
        self.assertTrue(online[0]["item_id"].startswith("cmte-"))
        self.assertFalse(any("Fuel Tax" in p["title"] for p in points))   # negatived

    def test_agenda_notice_dated_to_the_next_known_sitting_day(self):
        conn = self.conn
        conn.execute("INSERT INTO au_speeches (speech_key, chamber, date, kind, name, excerpt, bill_ids, url) VALUES "
                     "('senate/2026-10-15.25.3', 'senate', '2026-10-15', 'notice', 'Sarah Hanson-Young', "
                     "'I give notice that, on the next day of sitting, I shall move: That the following bill be "
                     "introduced: a Bill for an Act to ban the livestreaming of capital punishment.', '[]', 'u')")
        conn.execute("INSERT INTO au_sitting_days (chamber, date, last_seen) VALUES ('senate', '2026-10-27', '2026-10-20')")
        got = au_agenda.notices(conn, "2026-10-20", "2026-12-31")
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0]["date"], "2026-10-27")
        self.assertTrue(got[0]["title"].startswith("That the following bill be introduced"))
        conn.execute("DELETE FROM au_sitting_days")
        self.assertEqual(au_agenda.notices(conn, "2026-10-20", "2026-12-31"), [])    # never guessed


if __name__ == "__main__":
    unittest.main()
