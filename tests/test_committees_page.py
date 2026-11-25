"""The Committees page (src/committees_page.py) and its collector
(tools/pull_committees.py), 26 October 2026: canned Committees API payloads
and an in-memory store."""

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

from src import committees_page, db  # noqa: E402
from tools import pull_committees as pc  # noqa: E402

TODAY = datetime.date(2026, 10, 26)

LIST_ITEM = {
    "id": 9955, "title": "The Online Safety Act: implementation and impact",
    "type": {"id": 1, "name": "Inquiry"}, "openDate": "2026-07-27T00:00:00", "closeDate": None,
    "openSubmissionPeriods": [{"startDate": "2026-10-01T10:00:00", "endDate": "2026-11-20T16:00:00",
                               "submissionType": "WrittenEvidence"}],
    "closedSubmissionPeriods": [{"startDate": "2026-07-27T10:00:00", "endDate": "2026-09-21T16:00:00",
                                 "submissionType": "WrittenEvidence"}]}
EVENTS = [{
    "id": 22621, "startDate": "2026-11-03T14:00:00", "endDate": "2026-11-03T16:30:00", "cancelledDate": None,
    "location": "Room 4, Palace of Westminster", "eventType": {"name": "Formal meeting (oral evidence session)"},
    "activities": [
        {"id": 30244, "startDate": "2026-11-03T14:30:00", "endDate": "2026-11-03T16:00:00", "isPrivate": False,
         "activityType": "Oral evidence", "attendees": [
             {"displayOrder": 2, "name": "Jane Roe", "organisations": [{"name": "Ofcom", "role": "Director"}], "memberInfo": None},
             {"displayOrder": 1, "name": "Feryal Clark MP", "organisations": [
                 {"name": "Department for Science, Innovation and Technology", "role": "Minister"}],
              "memberInfo": {"mnisId": 4822, "house": "Commons"}},
             {"displayOrder": 3, "name": "The Baroness Gustafsson CBE", "organisations": [],
              "memberInfo": {"mnisId": 5373, "house": "Lords"}}]},
        {"id": 30245, "startDate": "2026-11-03T16:00:00", "isPrivate": True, "activityType": "Private discussion",
         "attendees": []}]},
    {"id": 22000, "startDate": "2026-09-01T10:00:00", "cancelledDate": "2026-08-30T10:00:00", "activities": [
        {"id": 29000, "isPrivate": False, "activityType": "Oral evidence", "attendees": []}]}]
PUBS = [
    {"id": 46476, "type": {"name": "Report"}, "description": "2nd Report - Online safety: next steps",
     "publicationStartDate": "2026-10-01T00:01:00", "responseToPublicationId": None,
     "respondingDepartment": {"name": "Department for Science, Innovation and Technology"},
     "additionalContentUrl": "https://publications.parliament.uk/pa/ld5901/ldselect/ldcomm/71/7102.htm"},
    {"id": 47415, "type": {"name": "Government Response"}, "description": "Government response to the report",
     "publicationStartDate": "2026-10-20T15:45:00", "responseToPublicationId": 46476, "respondingDepartment": None,
     "additionalContentUrl": None}]


def mem():
    conn = db.init_db(sqlite3.connect(":memory:"))
    conn.row_factory = sqlite3.Row
    return conn


class Collector(unittest.TestCase):
    def test_scope_is_plain_text(self):
        self.assertEqual(pc.plain("<p>This inquiry will&nbsp;examine.</p>\r\n<ul><li>One</li><li>Two</li></ul>"),
                         "This inquiry will examine.\n\n- One\n- Two")

    def test_periods_keep_open_and_closed(self):
        got = pc.periods(LIST_ITEM)
        self.assertEqual([(p["end"], p["open"]) for p in got],
                         [("2026-09-21T16:00", False), ("2026-11-20T16:00", True)])

    def test_sessions_skip_private_and_cancelled_and_link_members(self):
        sess, wit = pc.sessions_of(EVENTS, 9955, {"30244": "https://committees.parliament.uk/oralevidence/1/html/"})
        self.assertEqual([s[0] for s in sess], [30244])
        self.assertEqual(sess[0][8], "https://committees.parliament.uk/oralevidence/1/html/")
        self.assertEqual([(w[1], w[2], w[4], w[5]) for w in wit],
                         [(1, "Feryal Clark MP", 4822, "Commons"), (2, "Jane Roe", None, None),
                          (3, "The Baroness Gustafsson CBE", 5373, "Lords")])

    def test_a_bill_committee_is_named_from_its_sessions(self):
        class Fake:
            def get_json(self, url, feed, slug):
                if "/Committees?" in url:
                    return {"items": [], "totalResults": 0}
                if "Events/Activities" in url:
                    ev = dict(EVENTS[0], committees=[{"id": 818, "name": "Terminally Ill Adults (End of Life) Bill Committee",
                                                      "house": "Lords"}])
                    return {"items": [ev], "totalResults": 1}
                return {"items": [], "totalResults": 0}

        committee, sess, wit, pubs = pc.read_business(Fake(), 9376, True)
        self.assertEqual(committee, (818, "Terminally Ill Adults (End of Life) Bill Committee", "Lords"))
        self.assertEqual(len(sess), 1)

    def test_publication_link_falls_back_to_parliaments_url(self):
        rows = pc.publications_of(PUBS, 9955)
        self.assertEqual(rows[0][7], PUBS[0]["additionalContentUrl"])
        self.assertEqual(rows[1][7], "https://committees.parliament.uk/publications/47415/")
        self.assertEqual(rows[1][5], 46476)

    def test_list_halves_a_failed_page_and_carries_on(self):
        from src.http import FetchError

        class Fake:
            def get_json(self, url, feed, slug):
                skip = int(re.search(r"Skip=(\d+)", url).group(1))
                take = int(re.search(r"Take=(\d+)", url).group(1))
                if skip == 50 and take == 50:
                    raise FetchError(url, feed, slug, 2, "HTTP 500")
                if skip == 75:
                    raise FetchError(url, feed, slug, 2, "HTTP 500")
                return {"items": [{"id": skip + i} for i in range(min(take, 120 - skip))], "totalResults": 120}

        got, missed = pc.list_business(Fake(), log=lambda *_: None)
        self.assertEqual(missed, 1)
        self.assertEqual(len(got), 50 + 25 + 20)

    def test_store_replaces_a_business_sessions_and_publications(self):
        conn = mem()
        pc.store_business(conn, {"id": 9955, "title": "T", "type": "Inquiry", "open_date": "2026-07-27", "close_date": None,
                                 "scope": "S", "evidence_periods": "[]", "areas": "[7]", "matched_terms": "[]", "tier": 1,
                                 "kept": 1, "detail_read": "2026-10-26", "url": pc.WORK.format(9955), "today": "2026-10-26"})
        sess, wit = pc.sessions_of(EVENTS, 9955, {})
        for _ in range(2):
            pc.store_full(conn, 9955, (170, "Communications and Digital Committee", "Lords"), sess, wit,
                          pc.publications_of(PUBS, 9955), "2026-10-26")
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM committee_witnesses").fetchone()[0], 3)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM committee_publications").fetchone()[0], 2)
        self.assertEqual(tuple(conn.execute("SELECT committee, house, fetched FROM committee_business").fetchone()),
                         ("Communications and Digital Committee", "Lords", "2026-10-26"))
        # a second store of the business without its scope keeps the scope read before
        pc.store_business(conn, {"id": 9955, "title": "T", "type": "Inquiry", "open_date": "2026-07-27", "close_date": None,
                                 "scope": None, "evidence_periods": "[]", "areas": "[7]", "matched_terms": "[]", "tier": 1,
                                 "kept": 1, "detail_read": None, "url": pc.WORK.format(9955), "today": "2026-10-27"})
        self.assertEqual(tuple(conn.execute("SELECT scope, detail_read FROM committee_business").fetchone()), ("S", "2026-10-26"))


def filled():
    conn = mem()
    pc.store_business(conn, {"id": 9955, "title": LIST_ITEM["title"], "type": "Inquiry", "open_date": "2026-07-27",
                             "close_date": None, "scope": "This inquiry will examine the Act.\n\nSecond paragraph.",
                             "evidence_periods": json.dumps(pc.periods(LIST_ITEM)), "areas": "[7]",
                             "matched_terms": '["Online Safety Act"]', "tier": 1, "kept": 1, "detail_read": "2026-10-26",
                             "url": pc.WORK.format(9955), "today": "2026-10-26"})
    sess, wit = pc.sessions_of(EVENTS, 9955, {})
    pc.store_full(conn, 9955, (170, "Communications and Digital Committee", "Lords"), sess, wit,
                  pc.publications_of(PUBS, 9955), "2026-10-26")
    # migration only: never shown; not kept: never shown
    for bid, areas, kept in ((9927, "[11]", 1), (9000, "[]", 0)):
        pc.store_business(conn, {"id": bid, "title": "B{0}".format(bid), "type": "Inquiry", "open_date": "2025-01-01",
                                 "close_date": None, "scope": None, "evidence_periods": "[]", "areas": areas,
                                 "matched_terms": "[]", "tier": 1, "kept": kept, "detail_read": None,
                                 "url": pc.WORK.format(bid), "today": "2026-10-26"})
    conn.executemany(
        "INSERT INTO ni_agenda (event_id, item_order, item_id, committee, business, item_type, session, dated, areas, "
        "matched_terms, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        [("1", 1, "x", "Committee for Finance", "Marriage and Civil Partnership Bill - Oral Briefing – NI Humanists",
          "Primary Legislation - Committee Stage", "Public, 1:02 PM - 1:30 PM", "2026-09-23", "[9]", "[]", "d", "d"),
         ("2", 1, "x", "Committee for Finance", "Marriage and Civil Partnership Bill - Committee deliberations",
          "Primary Legislation - Committee Stage", "Public, 2:00 PM", "2026-11-04", "[9]", "[]", "d", "d"),
         ("3", 1, "y", "Committee for Finance", "Budget", "Briefing", "Public", "2026-11-04", "[]", "[]", "d", "d")])
    conn.execute("INSERT INTO sd_committees (committee_id, name, next_meeting, areas, matched_terms, first_seen, last_seen) "
                 "VALUES ('985', 'Health and Social Care Committee', '2026-11-12', '[]', '[]', 'd', 'd')")
    conn.execute("INSERT INTO sd_agenda (key, dated, body, business, areas, matched_terms, first_seen, last_seen) "
                 "VALUES ('sd:1:1', '2026-11-12', 'Health and Social Care Committee', 'Papers to note', '[]', '[]', 'd', 'd')")
    return conn


class Page(unittest.TestCase):
    def build(self, conn=None):
        with tempfile.TemporaryDirectory() as site:
            path = committees_page.build(site, conn or filled(), {7: "Free speech", 9: "Marriage", 11: "Migration"}, today=TODAY)
            self.assertTrue(path.endswith("committees.html"))
            with open(path, encoding="utf-8") as handle:
                return handle.read()

    def data(self, page):
        return json.loads(re.search(r"window\.CM = (\{.*?\});\n", page, re.S).group(1))

    def test_a_tab_per_legislature(self):
        page = self.build()
        self.assertEqual(re.findall(r'<button data-v="(\w+)"', page.split('id="cm-leg"')[1].split("</div>")[0]),
                         ["westminster", "holyrood", "senedd", "stormont"])
        legs = self.data(page)["legs"]
        for slug in ("holyrood", "senedd", "stormont"):
            self.assertIn("Not collected", legs[slug]["about"])

    def test_westminster_card_has_sessions_witnesses_and_publications(self):
        legs = self.data(self.build())["legs"]
        cards = legs["westminster"]["cards"]
        self.assertEqual([c["i"] for c in cards], ["w9955"])     # migration-only and not-kept left out
        c = cards[0]
        self.assertEqual((c["c"], c["h"], c["st"], c["ar"]), ("Communications and Digital Committee", "Lords", "open", ["Free speech"]))
        self.assertEqual(len(c["s"]), 1)
        self.assertEqual([(w["n"], w["m"]) for w in c["s"][0]["w"]],
                         [("Feryal Clark MP", "/politicians/mps/4822.html"), ("Jane Roe", ""),
                          ("The Baroness Gustafsson CBE", "/politicians/peers/5373.html")])
        rep = [p for p in c["p"] if p["ty"] == "Report"][0]
        self.assertTrue(rep["ans"])
        self.assertEqual([p["o"] for p in c["ev"]], [False, True])
        self.assertIn("This inquiry will examine the Act.", c["sc"])

    def test_stormont_cards_group_agenda_slots_by_subject(self):
        legs = self.data(self.build())["legs"]
        ni = legs["stormont"]["cards"]
        self.assertEqual([(c["t"], len(c["s"]), c["st"]) for c in ni], [("Marriage and Civil Partnership Bill", 2, "open")])
        self.assertEqual(legs["senedd"]["cards"], [])
        self.assertEqual(legs["senedd"]["committees"], [["Health and Social Care Committee", "2026-11-12"]])

    def test_coming_up_and_consultations_link_are_in_the_page(self):
        page = self.build()
        self.assertIn('id="cm-up"', page)
        self.assertIn("new Date()", page)                          # today is the reader's, not the build's
        self.assertIn('href="/consultations.html"', page)

    def test_empty_store_says_westminster_is_not_collected(self):
        legs = self.data(self.build(mem()))["legs"]
        self.assertIn("Not collected yet", legs["westminster"]["note"])
        self.assertEqual(legs["stormont"]["cards"], [])

    def test_summary_cuts_at_a_paragraph(self):
        text, cut = committees_page.summary("A" * 50 + "\n\n" + "B" * 60, limit=80)
        self.assertEqual((text, cut), ("A" * 50, True))



class WrittenEvidence(unittest.TestCase):
    """G3 (Chris, 22 November 2026): who submitted written evidence, the other side first."""

    def test_rows_stored_and_shown_with_the_other_side_flagged(self):
        from src import committees_page as cp
        items = [{"id": 101, "internalReference": "TIA0001", "publicationDate": "2026-11-01T00:00:00",
                  "witnesses": [{"name": "Jane Doe", "organisations": [{"name": "Humanists UK"}]}]},
                 {"id": 102, "publicationDate": "2026-11-02T00:00:00", "witnesses": [{"name": "John Roe", "organisations": []}]},
                 {"internalReference": "no id"}]
        rows = pc.written_of(items, 9955)
        self.assertEqual([r[0] for r in rows], [101, 102])
        self.assertEqual(rows[0][6], "https://committees.parliament.uk/writtenevidence/101/html/")
        conn = filled()
        pc.store_full(conn, 9955, None, [], [], [], "2026-11-03", rows)
        got = cp.written_rows(conn, 9955, cp.opposition_names())
        self.assertEqual([(w["n"], w["opp"]) for w in got], [("Humanists UK", "Humanists UK"), ("John Roe", "")])
        # not read this time: what is stored stands
        pc.store_full(conn, 9955, None, [], [], [], "2026-11-04", None)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM committee_written_evidence").fetchone()[0], 2)

if __name__ == "__main__":
    unittest.main()
