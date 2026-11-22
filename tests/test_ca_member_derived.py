"""Canadian member cards while the House of Commons refuses us
(src/ca_member_derived.py, 22 October 2026): the store-derived "in our
records since" and committee seats, the Senate's own list, committee pages
and contact list, and how member_service, member_intel and the member card
read them. Inline fixtures modelled on the real markup; no network."""
import datetime
import gzip
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import ca_member_derived as cd  # noqa: E402
from src import member_cards as mc  # noqa: E402
from src import member_intel as mi  # noqa: E402
from src import member_service as ms  # noqa: E402

TODAY = "2026-10-22"

SENATORS_LIST = """
<table id="senator-list-view-table"><thead><tr><th>Name</th><th>Affiliation</th>
<th>Province (Designation)</th><th>Date of nomination</th><th>Date of retirement</th>
<th>Appointed on the advice of</th></tr></thead><tbody>
<tr>
  <td data-order="Adler, Charles S."><a href="/en/senators/adler-charles/">Adler, Charles S.</a></td>
  <td data-search="aff-CSG-">CSG</td>
  <td data-search="province-MB" data-order="Manitoba">Manitoba </td>
  <td data-search="gender-man" data-order="2024-08-16-1">2024-08-16</td>
  <td data-order="2029-08-25">2029-08-25</td>
  <td>Trudeau, Justin (Lib.)</td>
</tr>
<tr>
  <td data-order="Harder, Peter, P.C."><a href="/en/senators/harder-peter-pc/">Harder, Peter, P.C.</a></td>
  <td data-search="aff-PSG-">PSG</td>
  <td data-search="province-ON" data-order="Ontario">Ontario </td>
  <td data-search="gender-man" data-order="2016-03-23-1">2016-03-23</td>
  <td data-order="2027-10-25">2027-10-25</td>
  <td>Trudeau, Justin (Lib.)</td>
</tr>
</tbody></table>"""

CONTACTS = """
<table id="senator-contact-information-table" class="sc-table"><thead><tr><th>Hon. Senator</th>
<th>Staff</th><th>Phone</th><th>Fax</th><th>Email</th></tr></thead><tbody>
<tr>
  <td><a href="/en/senators/adler-charles/">Adler, Charles S.</a></td>
  <td><ul class="list-unstyled"><li>McCavour, Cindy</li><li>Delaney, Michael</li></ul></td>
  <td>613-943-4619</td><td></td>
  <td><a href="mailto:charles.adler@sen.parl.gc.ca">charles.adler@sen.parl.gc.ca</a></td>
</tr>
</tbody></table>"""

COMMITTEE_LIST = """
<a class="dropdown-item" href="/en/committees/aefa/45-1">
  <span class="sc-committee-list-item-acronym">AEFA</span>
  <span class="sc-committee-list-item-name d-none d-xl-inline">Foreign Affairs and International Trade</span>
  <span class="sc-committee-list-item-name d-inline d-xl-none">Foreign Affairs</span></a>
<a class="dropdown-item" href="/en/committees/amad/45-1">
  <span class="sc-committee-list-item-acronym">AMAD</span>
  <span class="sc-committee-list-item-name d-none d-xl-inline">Medical Assistance in Dying</span></a>"""

COMMITTEE_PAGE = """<html><head><title>Standing Senate Committee on Foreign Affairs and International Trade
(45th Parliament, 1st Session)</title></head><body>
<div data-ajaxpartial-controller="CommitteesAjax" data-ajaxpartial-action="GetCommitteeMembership"
 data-ajaxpartial-data="{&quot;CommitteeId&quot;:1008,&quot;SessionId&quot;:32}"></div></body></html>"""

MEMBERSHIP = """
<div class="row sc-committee-members">
 <div class="col-md-8 col-9"><h3 class="h5">Chair</h3>
  <p><a href="/en/senators/harder-peter-pc/">Peter Harder</a><br />PSG - (Ontario)</p></div>
 <div class="col-md-8 col-9"><h3 class="h5">Member</h3>
  <p><a href="/en/senators/adler-charles/">Charles S. Adler</a><br />CSG - (Manitoba)</p></div>
 <p>The following are ex officio members of all committees except ...</p>
 <h3>Committee membership changes</h3>
 <h3 class="h5">Member</h3><a href="/en/senators/someone-else/">Someone Else</a>
</div>"""

EVIDENCE = """﻿<?xml version="1.0" encoding="UTF-8"?>
<Hansard xml:lang="EN" id="1"><ExtractedInformation>
<ExtractedItem Name="InstitutionDebate">Standing Committee on Justice and Human Rights</ExtractedItem>
</ExtractedInformation><HansardBody>
<Intervention id="1"><PersonSpeaking><Affiliation Type="35" DbId="1">The Chair (Iqra Khalid (Mississauga—Erin Mills, Lib.))</Affiliation></PersonSpeaking><Content><ParaText>Order.</ParaText></Content></Intervention>
<Intervention id="2"><PersonSpeaking><Affiliation Type="40" DbId="2">Arpan Khanna (Oxford, CPC)</Affiliation></PersonSpeaking><Content><ParaText>x</ParaText></Content></Intervention>
<Intervention id="3"><PersonSpeaking><Affiliation Type="47" DbId="3">Roman Baber (North York, CPC)</Affiliation></PersonSpeaking><Content><ParaText>x</ParaText></Content></Intervention>
<Intervention id="4"><PersonSpeaking><Affiliation Type="47" DbId="3">Roman Baber</Affiliation></PersonSpeaking><Content><ParaText>x</ParaText></Content></Intervention>
<Intervention id="5"><PersonSpeaking><Affiliation Type="2" DbId="5">Blaine Calkins (Ponoka—Didsbury, CPC)</Affiliation></PersonSpeaking><Content><ParaText>x</ParaText></Content></Intervention>
<Intervention id="6"><PersonSpeaking><Affiliation Type="28" DbId="6">Rob Stewart (Deputy Minister, Financial Crimes Agency Creation)</Affiliation></PersonSpeaking><Content><ParaText>x</ParaText></Content></Intervention>
<Intervention id="7"><PersonSpeaking><Affiliation Type="47" DbId="7">Hon. Stan Kutcher (Senator, Nova Scotia, ISG)</Affiliation></PersonSpeaking><Content><ParaText>x</ParaText></Content></Intervention>
<Intervention id="8"><PersonSpeaking><Affiliation Type="47" DbId="8">Jane Wrong (Oxford, CPC)</Affiliation></PersonSpeaking><Content><ParaText>x</ParaText></Content></Intervention>
</HansardBody></Hansard>"""

MEETINGS = """<div class="meeting-number"> Meeting 5 </div> <div class="the-time"> <time datetime="2026-05-11T11:00">
<div class="meeting-number"> Meeting 6 </div> <div class="the-time"> <time datetime="2026-05-25T11:00">"""

MINUTES = """<p>the Standing Joint Committee for the Scrutiny of Regulations met this day, the joint
chairs, The Honourable Yuen Pau Woo and Scot Davidson, presiding.</p><p>Representing the Senate:
The Honourable Senator Woo (1).</p><p>Representing the House of Commons: Sima Acan, the Honourable
Kody Blois, Scot Davidson and Nobody Known (4)</p>"""


def _store():
    conn = sqlite3.connect(":memory:")
    conn.executescript("""
        CREATE TABLE ca_members (person_id TEXT PRIMARY KEY, name TEXT, party TEXT,
            constituency TEXT, province TEXT, first_seen TEXT, last_seen TEXT, sitting INTEGER,
            as_of TEXT);
        CREATE TABLE ca_senators (person_id TEXT PRIMARY KEY, name TEXT, affiliation TEXT,
            province TEXT, first_seen TEXT, last_seen TEXT);
        CREATE TABLE ca_divisions (division_key TEXT PRIMARY KEY, chamber TEXT, date TEXT);
        CREATE TABLE ca_votes (division_key TEXT, person_id TEXT, position TEXT, party TEXT);
        CREATE TABLE ca_speeches (speech_id TEXT, person_id TEXT, date TEXT);
        CREATE TABLE ca_committee_meetings (meeting_key TEXT, committee TEXT, parliament INTEGER,
            session INTEGER, number INTEGER, date TEXT, status TEXT, chamber TEXT);
    """)
    conn.executemany("INSERT INTO ca_members VALUES (?,?,?,?,?,?,?,?,?)", [
        ("1", "Iqra Khalid", "Liberal", "Mississauga—Erin Mills", "Ontario", None, None, 1, None),
        ("2", "Arpan Khanna", "Conservative", "Oxford", "Ontario", None, None, 1, None),
        ("3", "Roman Baber", "Conservative", "North York", "Ontario", None, None, 1, None),
        ("4", "Blaine Calkins", "Conservative", "Ponoka—Didsbury", "Alberta", None, None, 1, None),
        ("5", "Sima Acan", "Liberal", "Oakville West", "Ontario", None, None, 1, None),
        ("6", "Kody Blois", "Liberal", "Kings—Hants", "Nova Scotia", None, None, 1, None),
        ("7", "Scot Davidson", "Conservative", "York—South Simcoe", "Ontario", None, None, 1, None),
        ("8", "Old Member", "Liberal", "Oxford", "Ontario", None, None, 0, None)])
    conn.executemany("INSERT INTO ca_senators VALUES (?,?,?,?,?,?)", [
        ("senator-235185", "Adler, Charles S.", "CSG", "Manitoba", None, None),
        ("senator-206019", "Harder, Peter", "PSG", "Ontario", None, None)])
    conn.executemany("INSERT INTO ca_divisions VALUES (?,?,?)", [
        ("commons-41-1-1", "commons", "2011-06-08T18:30:00"),
        ("commons-45-1-9", "commons", "2026-10-08T15:15:00"),
        ("senate-45-1-3", "senate", "2025-06-04")])
    conn.executemany("INSERT INTO ca_votes VALUES (?,?,?,?)", [
        ("commons-41-1-1", "3", "Yea", "CPC"), ("commons-45-1-9", "3", "Nay", "CPC"),
        ("commons-45-1-9", "2", "Yea", "CPC"), ("senate-45-1-3", "senator-206019", "Yea", "PSG")])
    conn.executemany("INSERT INTO ca_speeches VALUES (?,?,?)", [
        ("a", "2", "2025-06-01"), ("b", "senator-206019", "2016-05-01"), ("c", None, "2010-01-01")])
    conn.executemany("INSERT INTO ca_committee_meetings VALUES (?,?,?,?,?,?,?,?)", [
        ("45-1-JUST-37", "JUST", 45, 1, 37, "2026-10-01", "read", None),
        ("45-1-JUST-38", "JUST", 45, 1, 38, "2026-10-05", "read", None),
        ("45-1-JUST-39", "JUST", 45, 1, 39, "2026-10-07", "in_camera", None),
        ("45-1-SOCI-9", "SOCI", 45, 1, 9, "2026-10-07", "read", "senate")])
    conn.commit()
    return conn


class FakeClient:
    def __init__(self, pages):
        self.pages, self.asked = pages, []

    def get_text(self, url, feed, slug, *a, **k):
        self.asked.append(url)
        if url not in self.pages:
            from src.http import FetchError
            raise FetchError(url, feed, slug, 1, "HTTP 404")
        return self.pages[url]


def _senate_pages():
    return {cd.SENATE_LIST: SENATORS_LIST, cd.SENATE_CONTACTS: CONTACTS,
            cd.SENATE_COMMITTEES: COMMITTEE_LIST,
            cd.SENATE_COMMITTEE.format("aefa"): COMMITTEE_PAGE,
            cd.SENATE_MEMBERSHIP.format("1008", "32"): MEMBERSHIP,
            cd.SENATOR_PAGE.format("harder-peter-pc"):
                '<div data-ajaxpartial-data="{&quot;senatorId&quot;:206019}"></div>'}


def _no_guard():
    return mock.patch("src.robots_guard.guard", lambda c, feed, **kw: c)


class SenatePages(unittest.TestCase):
    def test_senators_list_reads_the_nomination_date_never_the_retirement(self):
        got = cd.parse_senators_list(SENATORS_LIST)
        self.assertEqual([(s["slug"], s["name"], s["appointed"]) for s in got],
                         [("adler-charles", "Adler, Charles S.", "2024-08-16"),
                          ("harder-peter-pc", "Harder, Peter, P.C.", "2016-03-23")])
        self.assertNotIn("2029-08-25", repr(got))      # the 75th birthday is never read

    def test_contacts_skip_the_staff_column(self):
        got = cd.parse_senator_contacts(CONTACTS)
        self.assertEqual(got, [{"slug": "adler-charles", "name": "Adler, Charles S.",
                                "phone": "613-943-4619", "fax": None,
                                "email": "charles.adler@sen.parl.gc.ca"}])
        self.assertNotIn("McCavour", repr(got))

    def test_committee_list_ids_title_and_membership(self):
        self.assertEqual(cd.parse_committee_list(COMMITTEE_LIST),
                         [("AEFA", "Foreign Affairs and International Trade"),
                          ("AMAD", "Medical Assistance in Dying")])
        self.assertEqual(cd.committee_ids(COMMITTEE_PAGE), ("1008", "32"))
        self.assertEqual(cd.committee_title(COMMITTEE_PAGE),
                         "Standing Senate Committee on Foreign Affairs and International Trade")
        self.assertEqual(cd.parse_membership(MEMBERSHIP),
                         [("harder-peter-pc", "Peter Harder", "Chair"),
                          ("adler-charles", "Charles S. Adler", "Member")])

    def test_slugs_resolve_by_exact_printed_name_else_the_senators_own_page(self):
        conn = _store()
        client = FakeClient(_senate_pages())
        keys = cd.SenateKeys(conn, cd.parse_senators_list(SENATORS_LIST), client, log=lambda *a: None)
        self.assertEqual(keys.key("adler-charles"), "senator-235185")      # 'Adler, Charles S.' exact
        self.assertEqual(client.asked, [])
        # 'Harder, Peter, P.C.' is not character for character 'Harder, Peter': the page's id.
        self.assertEqual(keys.key("harder-peter-pc"), "senator-206019")
        self.assertEqual(client.asked, [cd.SENATOR_PAGE.format("harder-peter-pc")])
        self.assertIsNone(keys.key("nobody-at-all"))                      # 404: nothing guessed

    def test_senate_service_committees_and_contacts(self):
        conn = _store()
        client = FakeClient(_senate_pages())
        with _no_guard():
            periods, spells, meta = cd.senate_service(conn, client, TODAY, log=lambda *a: None)
            got = cd.senate_intel(conn, client, TODAY, log=lambda *a: None)
        self.assertEqual([(p["member_key"], p["start"], p["end"], p["precision"], p["chamber"])
                          for p in periods],
                         [("senator-235185", "2024-08-16", None, "day", "Senate"),
                          ("senator-206019", "2016-03-23", None, "day", "Senate")])
        seats = got[cd.SENATE_GROUPS][0]
        self.assertEqual([(g["member_key"], g["role"], g["group_key"]) for g in seats],
                         [("senator-206019", "Chair", "AEFA"), ("senator-235185", "Member", "AEFA")])
        self.assertEqual(seats[0]["group_name"],
                         "Standing Senate Committee on Foreign Affairs and International Trade")
        contacts = got[cd.SENATE_CONTACT][4]
        self.assertEqual(contacts[0]["email"], "charles.adler@sen.parl.gc.ca")
        self.assertEqual(contacts[0]["web"], "https://sencanada.ca/en/senators/adler-charles/")
        # The joint committees' pages redirect to www.parl.ca, which refuses us: never asked.
        self.assertFalse([u for u in client.asked if "/amad" in u])

    def test_a_contact_list_failure_keeps_the_committee_seats(self):
        conn = _store()
        pages = _senate_pages()
        del pages[cd.SENATE_CONTACTS]
        logs = []
        with _no_guard():
            got = cd.senate_intel(conn, FakeClient(pages), TODAY, log=logs.append)
        self.assertIn(cd.SENATE_GROUPS, got)
        self.assertNotIn(cd.SENATE_CONTACT, got)
        self.assertTrue(any("[gap]" in x for x in logs))


class DerivedFromTheStore(unittest.TestCase):
    def test_first_and_last_record_over_divisions_and_speeches(self):
        got = cd.first_records(_store())
        self.assertEqual(got["3"], ("2011-06-08", "2026-10-08", "House of Commons"))
        self.assertEqual(got["2"], ("2025-06-01", "2026-10-08", "House of Commons"))
        self.assertEqual(got["senator-206019"], ("2016-05-01", "2025-06-04", "Senate"))
        periods, _s, meta = cd.service_from_store(_store(), TODAY, log=lambda *a: None)
        self.assertEqual({p["precision"] for p in periods}, {"derived"})
        self.assertIn("DERIVED", meta["covers"])

    def test_evidence_members_are_the_marked_ones_with_a_riding(self):
        title, members = cd.evidence_members(EVIDENCE)
        self.assertEqual(title, "Standing Committee on Justice and Human Rights")
        self.assertEqual(sorted(members), sorted([
            ("Iqra Khalid", "Mississauga—Erin Mills", "Chair"),
            ("Arpan Khanna", "Oxford", "Vice-Chair"),
            ("Roman Baber", "North York", "Member"),
            ("Jane Wrong", "Oxford", "Member")]))
        # Type 2 (an MP not marked a member), 28 (a witness) and a senator are left out.
        self.assertFalse([m for m in members if m[0] in ("Blaine Calkins", "Rob Stewart",
                                                         "Stan Kutcher")])

    def test_a_riding_matches_one_sitting_member_and_the_surname_must_agree(self):
        s = cd.Sitting(_store())
        self.assertEqual(s.by_label("Arpan Khanna", "Oxford"), "2")       # 'Old Member' is not sitting
        self.assertIsNone(s.by_label("Jane Wrong", "Oxford"))             # surname disagrees
        self.assertEqual(s.by_label("Iqra Khalid", "Mississauga-Erin Mills"), "1")
        self.assertEqual(s.by_full_name("Sima Acan"), "5")
        self.assertIsNone(s.by_full_name("Acan"))

    def test_minutes_list_the_house_members_present(self):
        self.assertEqual(cd.minutes_members(MINUTES),
                         [("Sima Acan", "Member"), ("Kody Blois", "Member"),
                          ("Scot Davidson", "Joint Chair"), ("Nobody Known", "Member")])

    def test_committees_from_records_reads_the_latest_archived_meeting(self):
        tmp = tempfile.mkdtemp()
        try:
            day = os.path.join(tmp, "2026-10-20")
            os.makedirs(day)
            for slug, text in (("ca-committees_xml-45-1-just-38", EVIDENCE),
                               ("ca-committees_xml-45-1-just-37", EVIDENCE.replace("Arpan", "X")),
                               ("ca-secleg-regs_regs-meetings-45-1", MEETINGS),
                               ("ca-secleg-regs_regs-minutes-6", MINUTES)):
                with gzip.open(os.path.join(day, slug + ".json.gz"), "wb") as fh:
                    fh.write(text.encode("utf-8"))
            rows = cd.committees_from_records(_store(), tmp, log=lambda *a: None)
        finally:
            shutil.rmtree(tmp)
        just = sorted((r["member_key"], r["role"].split(",")[0]) for r in rows if r["group_key"] == "JUST")
        self.assertEqual(just, [("1", "Chair"), ("2", "Vice-Chair"), ("3", "Member")])
        self.assertTrue(all("meeting 38 (5 October 2026); derived from the evidence" in r["role"]
                            for r in rows if r["group_key"] == "JUST"))
        self.assertTrue(all("derived" in r["group_type"] for r in rows))
        regs = sorted((r["member_key"], r["role"].split(",")[0]) for r in rows if r["group_key"] == "REGS")
        self.assertEqual(regs, [("5", "Member"), ("6", "Member"), ("7", "Joint Chair")])
        self.assertTrue(all("meeting 6 (25 May 2026)" in r["role"] for r in rows if r["group_key"] == "REGS"))


class ServiceWords(unittest.TestCase):
    def _svc(self, *periods):
        s = ms.Service()
        s.periods = list(periods)
        s.sources = {p["source"] for p in periods}
        return s

    def _p(self, source, start, end, precision, chamber="House of Commons"):
        p = ms.period("3", "3", "Roman Baber", chamber, None, start, end, precision)
        p["source"] = source
        return p

    def test_derived_alone_says_in_our_records_since_never_serving_since(self):
        s = self._svc(self._p(cd.RECORDS, "2011-06-08", "2026-10-08", "derived"))
        covers = {cd.RECORDS: {"covers": cd.RECORDS_COVERS, "covers_from": "2010-03-04"}}
        self.assertEqual(ms.short("ca", s, covers, TODAY, True),
                         "in our records since 8 June 2011 (derived)")
        self.assertEqual(ms.short("ca", s, covers, TODAY, False),
                         "in our records 8 June 2011 to 8 October 2026 (derived)")
        text = "\n".join(ms.lines("ca", s, covers, TODAY, True))
        self.assertIn("**In our records since:** 8 June 2011", text)
        self.assertIn("DERIVED", text)
        self.assertNotIn("Serving since", text)
        # A roster that cannot say (a senator), last record over a year old: the range.
        old = self._svc(self._p(cd.RECORDS, "2011-06-08", "2024-06-01", "derived", "Senate"))
        self.assertIn(" to ", ms.short("ca", old, covers, TODAY, None))

    def test_a_day_precision_row_wins_over_the_derived_one(self):
        s = self._svc(self._p(cd.SENATE_SERVICE, "2016-03-23", None, "day", "Senate"),
                      self._p(cd.RECORDS, "2016-05-01", "2025-06-04", "derived", "Senate"))
        self.assertEqual(ms.short("ca", s, {}, TODAY, None), "serving since 23 March 2016")
        self.assertIsNone(ms.summary("ca", s, {}, TODAY)["recorded"])
        # A derived row never says the member sat on a day.
        self.assertIsNone(ms.sat_on([self._p(cd.RECORDS, "2011-06-08", None, "derived")],
                                    "2020-01-01"))


class FetchCa(unittest.TestCase):
    def test_store_records_and_senate_without_asking_the_house(self):
        conn = ms.ensure(_store())
        client = FakeClient(_senate_pages())
        with _no_guard(), mock.patch.dict(os.environ, {"CA_COMMONS_ROLES": "0"}):
            done = ms.collect(conn, client, "ca", TODAY, log=lambda *a: None)
        self.assertEqual(sorted(done), [cd.SENATE_SERVICE, cd.RECORDS])
        self.assertFalse([u for u in client.asked if "ourcommons" in u])
        svc = ms.load(conn, "ca")
        self.assertIn("3", svc["by_key"])
        # Every senator in the fixture list is on it; one who is not has left.
        conn.execute("INSERT INTO ca_votes VALUES ('senate-45-1-3', 'senator-9', 'Yea', 'C')")
        conn.execute("INSERT INTO ca_senators VALUES ('senator-9', 'Gone, Long', 'C', 'Ontario', NULL, NULL)")
        with _no_guard(), mock.patch.dict(os.environ, {"CA_COMMONS_ROLES": "0"}):
            ms.collect(conn, FakeClient(_senate_pages()), "ca", TODAY, log=lambda *a: None)
        svc = ms.load(conn, "ca")
        self.assertEqual(ms.short("ca", svc["by_key"]["senator-9"], svc["covers"], TODAY, None),
                         "in our records 4 June 2025 to 4 June 2025 (derived)")
        self.assertEqual(ms.short("ca", svc["by_key"]["senator-206019"], svc["covers"], TODAY, None),
                         "serving since 23 March 2016")

    def test_a_failing_source_is_a_gap_after_the_others_are_stored(self):
        conn = ms.ensure(_store())
        with _no_guard(), mock.patch.dict(os.environ, {"CA_COMMONS_ROLES": "0"}):
            with self.assertRaises(ValueError) as got:
                ms.collect(conn, FakeClient({}), "ca", TODAY, log=lambda *a: None)
        self.assertIn("ca-senate-list", str(got.exception))
        n = conn.execute("SELECT COUNT(*) FROM ms_periods WHERE source=?", (cd.RECORDS,)).fetchone()[0]
        self.assertGreater(n, 0)

    def test_the_house_roles_keep_their_four_weekly_cadence(self):
        conn = ms.ensure(_store())
        ms.replace(conn, "ca", "ca-commons-roles", "2026-10-15", [], [], None, None, "337 of 337 read")
        self.assertFalse(ms._source_due(conn, "ca", "ca-commons-roles", TODAY, ms.CA_COMMONS_DAYS))
        self.assertTrue(ms._source_due(conn, "ca", "ca-commons-roles", "2026-11-12",
                                       ms.CA_COMMONS_DAYS))
        self.assertEqual(ms.STALE_DAYS["ca"], 7)


class IntelAndCard(unittest.TestCase):
    def test_contacts_are_stored_beside_the_groups_and_reach_the_card(self):
        conn = mi.ensure(_store())
        rows = [{"member_key": "senator-235185", "member_ref": "adler-charles", "name": "Adler",
                 "email": "charles.adler@sen.parl.gc.ca", "phone": "613-943-4619", "fax": None,
                 "web": "https://sencanada.ca/en/senators/adler-charles/"}]
        mi.replace(conn, "ca", cd.SENATE_CONTACT, TODAY, [], [], full=True, contacts=rows)
        mi.replace(conn, "ca", cd.DERIVED_GROUPS, TODAY, [mi.group(
            member_key="3", kind="committee", group_key="JUST",
            group_name="Standing Committee on Justice and Human Rights", role="Member")], [])
        mi.replace(conn, "ca", cd.SENATE_GROUPS, TODAY, [mi.group(
            member_key="senator-235185", kind="committee", group_key="AEFA",
            group_name="Standing Senate Committee on Foreign Affairs", role="Member")], [])
        cards = mc.fields(conn, "ca", [("senator-235185", "Adler, Charles S."), ("3", "Roman Baber")],
                          TODAY, photo_fn=False, profiles_dir=tempfile.gettempdir())
        self.assertEqual(cards["senator-235185"]["ct"],
                         {"email": "charles.adler@sen.parl.gc.ca", "phone": "613-943-4619",
                          "web": "https://sencanada.ca/en/senators/adler-charles/"})
        self.assertEqual(cards["senator-235185"]["com"], ["Standing Senate Committee on Foreign Affairs"])
        self.assertEqual(cards["3"]["com"], ["Standing Committee on Justice and Human Rights (derived)"])
        # A second run with no contacts for the source leaves them; one with [] empties them.
        mi.replace(conn, "ca", cd.SENATE_CONTACT, TODAY, [], [], contacts=None)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM mi_contacts").fetchone()[0], 1)
        mi.replace(conn, "ca", cd.SENATE_CONTACT, TODAY, [], [], contacts=[])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM mi_contacts").fetchone()[0], 0)

    def test_collect_takes_a_fifth_element_for_contacts(self):
        conn = mi.ensure(_store())
        fake = {"ca": lambda *a, **k: {cd.SENATE_CONTACT: ([], [], True, "n", [
            {"member_key": "senator-1", "email": "a@sen.parl.gc.ca"}])}}
        with mock.patch.dict(mi.FETCHERS, fake):
            mi.collect(conn, None, "ca", TODAY)
        self.assertEqual(conn.execute("SELECT email FROM mi_contacts").fetchall(),
                         [("a@sen.parl.gc.ca",)])

    def test_the_vote_page_passes_the_contact_box_and_names_derived_service(self):
        with open(os.path.join(ROOT, "templates", "country-votes.html"), encoding="utf-8") as fh:
            self.assertIn("contact: c.ct", fh.read())
        from src import country_votes as cv
        spec = type("S", (), {"basis": "recorded"})()
        note = cv._service_note({"runs": [{"source": cd.RECORDS, "covers": cd.RECORDS_COVERS},
                                          {"source": cd.SENATE_SERVICE, "covers": cd.SENATE_COVERS}]},
                                spec)
        self.assertIn("'In our records since' (derived)", note)
        self.assertIn("DERIVED from the store's own records", note)
        self.assertIn("the Senate of Canada's list", note.split("'In our records")[0])


if __name__ == "__main__":
    unittest.main()
