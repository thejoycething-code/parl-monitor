import datetime
import json
import os
import sqlite3
import tempfile
import unittest

from src import db, issue_orgs, meetings_page
from tools import ministers_meetings as mm, pull_ec_donations as ec

SEARCH = {"total": 3, "results": [
    {"link": "/government/publications/dcms-ministers-gifts-hospitality-travel-and-meetings-april-to-june-2026",
     "title": "DCMS: ministers' gifts, hospitality, travel and meetings, April to June 2026",
     "public_timestamp": "2026-10-30T09:00:00Z", "organisations": [{"title": "Department for Culture, Media and Sport"}]},
    {"link": "/government/publications/uk-export-finance-executive-committee-minutes-2025",
     "title": "UK Export Finance Executive Committee Minutes 2025"},
]}
CONTENT = {"details": {"attachments": [
    {"title": "Ministers' gifts", "content_type": "text/csv", "url": "https://assets.publishing.service.gov.uk/media/x/gifts.csv"},
    {"title": "Ministers' meetings", "content_type": "text/csv", "url": "https://assets.publishing.service.gov.uk/media/x/meetings.csv"},
    {"title": "Overview", "content_type": "application/pdf", "url": "https://assets.publishing.service.gov.uk/media/x/a.pdf"}]}}
CSV = ("﻿Department for Culture, Media and Sport,,,\n"
       "Minister,Date,Name of organisation or individual,Purpose of meeting\n"
       "Rt Hon Jane Doe MP,12/05/2026,Stonewall,LGBT inclusion in sport\n"
       ",14 May 2026,Christian Institute,Freedom of speech in broadcasting\n"
       ",May 2026,Arts Council England,Funding\n"
       "Joe Bloggs MP,2026-06-01,Nil return,\n")


class Client:
    def __init__(self):
        self.asked = []

    def get_json(self, url, feed, slug):
        self.asked.append(url)
        return SEARCH if "search.json" in url else CONTENT

    def get_text(self, url, feed, slug):
        self.asked.append(url)
        return CSV


def store():
    conn = sqlite3.connect(":memory:")
    conn.executescript(db.SCHEMA)
    return conn


class Parse(unittest.TestCase):
    def test_search_keeps_meetings_releases(self):
        docs, _ = mm.parse_search(SEARCH)
        self.assertEqual(len(docs), 1)
        self.assertEqual(docs[0]["department"], "Department for Culture, Media and Sport")

    def test_meeting_files(self):
        self.assertEqual(mm.meeting_files(CONTENT), ["https://assets.publishing.service.gov.uk/media/x/meetings.csv"])

    def test_csv_carries_minister_and_skips_nil(self):
        rows = mm.parse_meetings(CSV)
        self.assertEqual([r["organisation"] for r in rows], ["Stonewall", "Christian Institute", "Arts Council England"])
        self.assertEqual(rows[1]["minister"], "Rt Hon Jane Doe MP")
        self.assertEqual([r["date"] for r in rows], ["2026-05-12", "2026-05-14", "2026-05"])


class Run(unittest.TestCase):
    def test_keeps_groups_and_page(self):
        conn = store()
        gaps = mm.run(Client(), conn, datetime.date(2026, 11, 22), log=lambda *a: None)
        self.assertEqual(gaps, [])
        got = conn.execute("SELECT organisation, groups FROM ministerial_meetings ORDER BY n").fetchall()
        self.assertEqual([g[0] for g in got], ["Stonewall", "Christian Institute"])
        self.assertEqual(json.loads(got[0][1]), [["Stonewall", "other"]])
        # a second run reads nothing new
        c2 = Client()
        mm.run(c2, conn, datetime.date(2026, 11, 29), log=lambda *a: None)
        self.assertEqual(len(c2.asked), 1)
        with tempfile.TemporaryDirectory() as d:
            path, n = meetings_page.build(d, conn)
            html = open(path, encoding="utf-8").read()
        self.assertEqual(n, 2)
        self.assertIn("Other side: Stonewall", html)
        self.assertNotIn("—", html)


EC_CSV = ("﻿ECRef,RegulatedEntityName,RegulatedEntityType,Value,AcceptedDate,AccountingUnitName,DonorName,"
          "AccountingUnitsAsCentralParty,IsSponsorship,DonorStatus,RegulatedDoneeType,NatureOfDonation\n"
          "NC0123,Ms Jane Doe MP,Regulated Donee,\"£2,500.00\",2026-03-01,,Humanists UK,False,False,Company,"
          "MP - Member of Parliament,Visit\n"
          "NC0124,Mr Someone Else,Regulated Donee,£500.00,2026-03-02,,A Humanists UK supporter,False,False,Individual,"
          "MP - Member of Parliament,Cash\n")


class EcClient:
    def get_text(self, url, feed, slug):
        return EC_CSV if "Humanists" in url else EC_CSV.split("\n")[0] + "\n"


class Ec(unittest.TestCase):
    def test_donations_join_members_and_show_on_profiles(self):
        from src import politicians
        conn = store()
        conn.execute("INSERT INTO members (id, name, house) VALUES (7, 'Jane Doe', 'Commons')")
        orgs = [o for o in issue_orgs.load() if o["name"] == "Humanists UK"]
        ec.run(EcClient(), conn, datetime.date(2026, 11, 22), orgs=orgs, log=lambda *a: None)
        rows = conn.execute("SELECT ec_ref, member_id, value FROM ec_donations").fetchall()
        self.assertIn(("NC0123", 7, 2500.0), rows)
        don = politicians.donations_from_groups(conn, orgs)
        self.assertEqual(don[7][0][0], "Humanists UK")
        self.assertIn("£2,500 visit from Humanists UK", don[7][0][4])

    def test_titles_off(self):
        self.assertEqual(ec.norm_name("Rt Hon Sir Keir Starmer KCB KC MP"), "keir starmer kcb")


if __name__ == "__main__":
    unittest.main()
