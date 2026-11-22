"""The early day motions page (src/edms_page.py) and its collector
(tools/pull_edms.py), 26 October 2026, on canned API payloads."""

import json
import os
import re
import sqlite3
import sys
import tempfile
import unittest

from src import db, edms_page

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import pull_edms  # noqa: E402


def member(mid, name, party):
    return {"MnisId": mid, "Name": name, "Party": party, "Constituency": "Somewhere"}


LIST_ROW = {"Id": 66001, "Status": 0, "StatusDate": "2026-10-01T10:00:00", "MemberId": 101,
            "PrimarySponsor": member(101, "Ann Sponsor", "Conservative"), "Title": "Safeguards for assisted dying",
            "MotionText": "That this House notes the assisted dying debate.", "AmendmentToMotionId": None, "UIN": 900,
            "UINWithAmendmentSuffix": "900", "DateTabled": "2026-10-01T00:00:00",
            "PrayingAgainstNegativeStatutoryInstrumentId": None, "StatutoryInstrumentTitle": None, "SponsorsCount": 3}
DETAIL = {"Sponsors": [
    {"MemberId": 101, "Member": member(101, "Ann Sponsor", "Conservative"), "SponsoringOrder": 1,
     "CreatedWhen": "2026-10-01T09:00:00.1", "IsWithdrawn": False, "WithdrawnDate": None},
    {"MemberId": 102, "Member": member(102, "Bob Signer", "Labour"), "SponsoringOrder": 7,
     "CreatedWhen": "2026-10-20T15:30:00.5", "IsWithdrawn": False, "WithdrawnDate": None},
    {"MemberId": 103, "Member": member(103, "Cat Leaver", "Reform UK"), "SponsoringOrder": 8,
     "CreatedWhen": "2026-10-02T11:00:00", "IsWithdrawn": True, "WithdrawnDate": "2026-10-05T00:00:00"},
]}


class FakeClient:
    def __init__(self, pages, details):
        self.pages, self.details, self.urls = pages, details, []

    def get_json(self, url, feed, slug):
        self.urls.append(url)
        if "uINWithAmendmentSuffix=1" in url:
            return {"Response": [{"DateTabled": "2026-05-13T00:00:00"}]}
        if "/EarlyDayMotions/list" in url:
            skip = int(re.search(r"skip=(\d+)", url).group(1))
            rows = self.pages.get(skip, [])
            return {"PagingInfo": {"Total": sum(len(p) for p in self.pages.values())}, "Response": rows}
        return {"Response": self.details[int(url.rsplit("/", 1)[1])]}


def fresh():
    return db.init_db(sqlite3.connect(":memory:"))


class Collector(unittest.TestCase):
    def test_session_start_is_the_newest_edm_1(self):
        self.assertEqual(pull_edms.session_start(FakeClient({}, {})), "2026-05-13")

    def test_list_pages_until_the_total(self):
        client = FakeClient({0: [{"Id": i} for i in range(100)], 100: [{"Id": 500}]}, {})
        rows, whole = pull_edms.list_motions(client, "2026-05-13")
        self.assertEqual(len(rows), 101)
        self.assertTrue(whole)
        self.assertIn("statuses=Withdrawn", client.urls[0])

    def test_store_keeps_signatories_and_counts_only_live_ones(self):
        conn = fresh()
        tax = pull_edms.filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
        wl = pull_edms.filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
        result = pull_edms.match(tax, wl, LIST_ROW)
        self.assertTrue(result.matched())
        self.assertEqual(pull_edms.store(conn, LIST_ROW, DETAIL, result, "2026-05-13", "2026-10-26"), 3)
        row = conn.execute("SELECT signatures, status, prayer_si, url FROM edms WHERE id = 66001").fetchone()
        self.assertEqual(row, (2, "Published", None, "https://edm.parliament.uk/early-day-motion/66001"))
        got = conn.execute("SELECT member_id, signed, withdrawn FROM edm_signatories ORDER BY member_id").fetchall()
        self.assertEqual(got, [(101, "2026-10-01T09:00:00", 0), (102, "2026-10-20T15:30:00", 0), (103, "2026-10-02T11:00:00", 1)])

    def test_a_live_signature_beats_a_withdrawn_one_by_the_same_member(self):
        detail = {"Sponsors": [dict(DETAIL["Sponsors"][2]), dict(DETAIL["Sponsors"][2], IsWithdrawn=False, CreatedWhen="2026-10-09T00:00:00")]}
        self.assertEqual([s[6] for s in pull_edms.signatories(detail)], [0])

    def test_a_prayer_records_its_instrument(self):
        conn = fresh()
        row = dict(LIST_ROW, Id=66002, PrayingAgainstNegativeStatutoryInstrumentId=1, StatutoryInstrumentTitle="Abortion Regulations 2026")
        pull_edms.store(conn, row, {"Sponsors": []}, pull_edms.filt.FilterResult(issue_areas=[1]), "2026-05-13", "2026-10-26")
        self.assertEqual(conn.execute("SELECT prayer_si FROM edms").fetchone()[0], "Abortion Regulations 2026")


class Page(unittest.TestCase):
    def build(self):
        conn = fresh()
        pull_edms.store(conn, LIST_ROW, DETAIL, pull_edms.filt.FilterResult(issue_areas=[2], matched_terms=["assisted dying"]),
                        "2026-05-13", "2026-10-26")
        withdrawn = dict(LIST_ROW, Id=66003, Status=1, Title="A withdrawn motion", MemberId=104,
                         PrimarySponsor=member(104, "Dan Labour", "Labour"))
        pull_edms.store(conn, withdrawn, {"Sponsors": []}, pull_edms.filt.FilterResult(issue_areas=[7]), "2026-05-13", "2026-10-26")
        migration = dict(LIST_ROW, Id=66004, Title="Migration only")
        pull_edms.store(conn, migration, {"Sponsors": []}, pull_edms.filt.FilterResult(issue_areas=[11]), "2026-05-13", "2026-10-26")
        with tempfile.TemporaryDirectory() as site:
            path = edms_page.build(site, conn, {2: "Assisted dying", 7: "Free speech", 11: "Migration"})
            self.assertTrue(path.endswith("edms.html"))
            with open(path, encoding="utf-8") as handle:
                return handle.read()

    def data(self, page):
        return json.loads(re.search(r"window\.ED = (\{.*?\});\n?\(function", page, re.S).group(1))

    def test_rows_carry_sponsor_signatories_and_status_but_not_migration_only(self):
        page = self.build()
        rows = {r["i"]: r for r in self.data(page)["rows"]}
        self.assertEqual(sorted(rows), [66001, 66003])
        r = rows[66001]
        self.assertEqual(r["sp"], [101, "Ann Sponsor", "Conservative"])
        self.assertEqual(r["n"], 2)
        self.assertEqual([s[0] for s in r["s"]], [101, 102])       # withdrawn name left out, oldest first
        self.assertEqual(r["s"][1][3], "2026-10-20")
        self.assertEqual(r["url"], "https://edm.parliament.uk/early-day-motion/66001")
        self.assertEqual(rows[66003]["st"], "withdrawn")

    def test_page_has_counts_sorts_filters_and_party_tags(self):
        page = self.build()
        self.assertIn("Early day motions on our issues", page)
        self.assertIn("motions on our issues this session", page)
        for v in ("most", "new", "fast"):
            self.assertIn('data-v="{0}"'.format(v), page)
        self.assertIn('<option>Assisted dying</option>', page)
        self.assertIn('<option>Conservative</option>', page)      # sponsor's party filter
        self.assertNotIn('<option>Migration</option>', page)
        self.assertIn("/politicians/mps/", page)
        self.assertIn("const ptag", page)                          # src/parties.py injected
        self.assertNotIn("/*__PARTY_JS__*/", page)
        self.assertNotIn("/*__BRAND_CSS__*/", page)
        self.assertIn("Session from 13 May 2026".lower(), page.lower())

    def test_empty_store_says_so(self):
        with tempfile.TemporaryDirectory() as site:
            with open(edms_page.build(site, fresh(), {}), encoding="utf-8") as handle:
                self.assertIn("No early day motion on our issues collected yet.", handle.read())


if __name__ == "__main__":
    unittest.main()
