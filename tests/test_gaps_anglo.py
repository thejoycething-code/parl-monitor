"""Legitimate routes around the remaining gaps in Australia, Ireland, Canada and
the US (20 October 2026, branch gaps-anglo). No network: small pages built
in the sources' own shapes, as measured live that day.

  * Australia: HouseLive (src/agendas/au.py) and amendments moved on another
    day joined by bill ID (src/amendtext_au.py);
  * Ireland: the Dáil order paper app (tools/ie_schedule.py) and amendment
    votes told apart by the record's own amendment numbers (src/amendtext_ie.py);
  * Canada: the Scrutiny of Regulations committee's minutes
    (src/secondary_leg_sources/ca.py) and senators' disclosure summaries
    with the family rule (src/member_registers.py);
  * US: the Majority Leader's day headings, the Clerk's next sitting and the
    Congressional Record's next Senate meeting (tools/us_schedule.py).
"""

import importlib.util
import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import amendtext_au, amendtext_ie, member_registers as mr  # noqa: E402
from src import au_houselive as au_agenda  # noqa: E402
from src.agendas import au as au_map  # noqa: E402
from src.http import FetchError  # noqa: E402
from src.secondary_leg_sources import ca as ca_secleg  # noqa: E402


def _load(name):
    spec = importlib.util.spec_from_file_location(name + "_t", os.path.join(ROOT, "tools", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ies = _load("ie_schedule")
uss = _load("us_schedule")


def next_page(html_fragment, extra=""):
    """A Next.js page whose payload carries `html_fragment` as an escaped string."""
    return ("<html><body><script>self.__next_f.push([1,{0}])</script>"
            "<script>self.__next_f.push([1,{1}])</script></body></html>").format(
        json.dumps("21:T16db," + html_fragment), json.dumps(extra))


class FakeClient:
    def __init__(self, pages):
        self.pages = pages
        self.asked = []

    def _get(self, url):
        self.asked.append(url)
        if url not in self.pages:
            raise FetchError(url, "t", "t", 1, "404")
        return self.pages[url]

    def get_text(self, url, feed=None, slug=None, *a, **k):
        return self._get(url)

    def get_bytes(self, url, feed=None, slug=None, *a, **k):
        page = self._get(url)
        return page if isinstance(page, bytes) else page.encode("utf-8")

    def get_json(self, url, feed=None, slug=None, *a, **k):
        return self._get(url)

    def set_host_throttle(self, *a):
        pass


# --- Australia: HouseLive ---------------------------------------------------------

DP = ('<div class="dp-heading">Thursday, 15 October 2026</div><div class="dp-heading">9 am</div>'
      '<div class="dp-heading">Government business</div><div class="dp-subheading">Notices</div>'
      '<div class="dp-item">No. 3 — <a href="http://parlinfo.aph.gov.au/parlInfo/search/display/'
      'display.w3p;query=BillId%3Ar7553">Online Safety Amendment (Digital Duty of Care) Bill 2026</a>'
      ' — Ms Wells (Minister for Communications) to present a bill.</div>'
      '<div class="dp-item">Debate to be adjourned.</div>'
      '<div class="dp-heading">At 2 pm</div><div class="dp-heading">Questions without notice</div>'
      '<div class="dp-item">(The next sitting of the House is expected to commence at 10 am on Monday, '
      '26 October 2026.)</div>')
NP = ('<div class="np-item">*3Domestic Gas Reservation Bill 2026 (Minister for Resources): Second reading'
      '—Resumption of debate <a href="x?query=BillId%3Ar7559">bill</a></div>'
      '<div class="np-item">5Mr Burke: To move—That sessional order 65A be omitted.</div>')
CAL = '{"year":2026,"sittingDates":["2026-10-14","2026-10-15","2026-10-26","2026-10-27"],"mutedDates":[]}'


class HouseLiveTests(unittest.TestCase):
    def test_sitting_dates_come_from_the_page_data(self):
        page = next_page("", CAL)
        self.assertEqual(au_agenda.sitting_dates(page), ["2026-10-14", "2026-10-15", "2026-10-26", "2026-10-27"])

    def test_daily_program_points_carry_time_rubric_and_bill_id(self):
        points, nxt = au_agenda.parse_daily_program(next_page(DP), "2026-10-15")
        self.assertEqual(nxt, "2026-10-26")
        self.assertEqual(len(points), 1)            # "Debate to be adjourned." is procedure
        p = points[0]
        self.assertEqual((p["time"], p["bills"], p["source"]), ("09:00", ["r7553"], "program"))
        self.assertEqual(p["status"], "Government business - Notices")
        self.assertNotIn("—", p["text"])

    def test_notice_paper_keeps_only_items_that_link_a_bill(self):
        points = au_agenda.parse_notice_paper(next_page(NP), "2026-10-15")
        self.assertEqual([p["bills"] for p in points], [["r7559"]])
        self.assertIn("may be called", points[0]["status"])

    def test_a_soft_404_is_not_published(self):
        self.assertFalse(au_agenda._published("<p>404: This page could not be found.</p>"))
        self.assertFalse(au_agenda._published("Nothing is published for it yet."))
        self.assertTrue(au_agenda._published(next_page(DP)))

    def test_fetch_reads_published_days_and_names_the_next_sitting(self):
        pages = {au_agenda.CALENDAR: next_page("", CAL),
                 au_agenda.DAILY_PROGRAM.format("2026-10-15"): next_page(DP),
                 au_agenda.NOTICE_PAPER.format("2026-10-15"): next_page(NP),
                 au_agenda.DAILY_PROGRAM.format("2026-10-26"): "<p>This page could not be found.</p>"}
        days, items, nxt, read, gaps = au_agenda.fetch(FakeClient(pages), "2026-10-15", log=lambda *a: None)
        self.assertEqual((nxt, read), ("2026-10-26", 1))
        self.assertEqual(days, ["2026-10-15", "2026-10-26", "2026-10-27"])
        self.assertEqual(sorted(i["source"] for i in items), ["notice paper", "program"])
        self.assertTrue(any("HouseLive Daily Program 2026-10-27" in g for g in gaps))

    def test_the_notice_paper_is_read_before_the_daily_program_is_up(self):
        # The Friday weekly never sees the next sitting's Daily Program
        # (13 November 2026 audit: au_house_business had never held a row).
        pages = {au_agenda.CALENDAR: next_page("", CAL),
                 au_agenda.DAILY_PROGRAM.format("2026-10-26"): "<p>This page could not be found.</p>",
                 au_agenda.NOTICE_PAPER.format("2026-10-26"): next_page(NP)}
        days, items, nxt, read, gaps = au_agenda.fetch(FakeClient(pages), "2026-10-23", log=lambda *a: None)
        self.assertEqual(read, 0)
        self.assertEqual([i["source"] for i in items], ["notice paper"])
        self.assertFalse(any("Notice Paper" in g for g in gaps))

    def test_the_agenda_maps_the_houses_business_and_calendar(self):
        aus = _load("au_schedule")
        from src import db
        conn = db.init_db(sqlite3.connect(":memory:"))
        pages = {au_agenda.CALENDAR: next_page("", CAL),
                 au_agenda.DAILY_PROGRAM.format("2026-10-15"): next_page(DP),
                 au_agenda.NOTICE_PAPER.format("2026-10-15"): next_page(NP)}
        days, lines, gaps = aus.house_agenda(conn, FakeClient(pages), "2026-10-15", log=lambda *a: None)
        self.assertEqual((days, lines), (3, 2))
        got = au_map.read_store(conn, "2026-10-15", 63, log=lambda *a: None)
        ids = sorted(p["item_id"] for p in got.points)
        self.assertIn("sitting-house-2026-10-26", ids)
        self.assertIn("house-dp/2026-10-15/1", ids)
        self.assertEqual(got.next_sitting, "2026-10-15")
        conn.execute("INSERT INTO au_bills (bill_id, title, areas, tier) VALUES ('r7553', 'Online Safety', '[7]', 2)")
        from src import agenda
        self.assertEqual(list(agenda.bill_rows(conn, au_map.BILLS, ["r7553", "F2026L00001"])), ["r7553"])


# --- Australia: amendments moved on another day -----------------------------------

EARLIER = """<debates>
<minor-heading>Aged Care Bill 2026; Second Reading</minor-heading>
<bills><bill id="r7600">Aged Care Bill 2026</bill></bills>
<speech speakerid="uk.org.publicwhip/lords/1" speakername="Jane Minister"><p>I move: That this bill be now read a second time.</p></speech>
<speech speakerid="uk.org.publicwhip/lords/2" speakername="Matthew Canavan"><p>I move: At the end of the motion, add ", but the Senate calls on the Government to protect conscientious objection to euthanasia".</p></speech>
<speech speakerid="uk.org.publicwhip/lords/3" speakername="Larissa Waters"><p>I move: At the end of the motion, add ", but the Senate notes the bill".</p></speech>
<minor-heading>Other Bill 2026; Second Reading</minor-heading>
<bills><bill id="r7601">Other Bill 2026</bill></bills>
<speech speakerid="uk.org.publicwhip/lords/4" speakername="Pat Canavan"><p>I move: At the end of the motion, add "x".</p></speech>
</debates>"""
TODAY_FILE = """<debates>
<minor-heading>Aged Care Bill 2026; Second Reading</minor-heading>
<bills><bill id="r7600">Aged Care Bill 2026</bill></bills>
<speech speakername="PRESIDENT"><p>The question is that the second reading amendment moved by Senator Canavan be agreed to.</p></speech>
<division divnumber="3"><divisioncount ayes="10" noes="30"/></division>
<minor-heading>Aged Care Bill 2026; Second Reading</minor-heading>
<bills><bill id="r7600">Aged Care Bill 2026</bill></bills>
<speech speakername="PRESIDENT"><p>The question is that the second reading amendment be agreed to.</p></speech>
<division divnumber="5"><divisioncount ayes="10" noes="30"/></division>
<minor-heading>Pensions; Motion</minor-heading>
<speech speakername="PRESIDENT"><p>The question is that the motion moved by Senator Rice be agreed to.</p></speech>
<division divnumber="4"><divisioncount ayes="10" noes="30"/></division>
</debates>"""
LISTING = '<a href="2026-09-01.xml">x</a><a href="2026-09-02.xml">y</a><a href="2026-09-03.xml">z</a>'


class MovedEarlierTests(unittest.TestCase):
    def reader(self):
        day = amendtext_au.DAY.format("senate", "{0}")
        pages = {amendtext_au.LISTING.format("senate"): LISTING,
                 day.format("2026-09-01"): EARLIER, day.format("2026-09-02"): "<debates/>",
                 day.format("2026-09-03"): TODAY_FILE}
        r = amendtext_au.AustraliaReader(FakeClient(pages))
        r._conn = sqlite3.connect(":memory:")
        return r

    def row(self, number, question):
        return {"key": "senate-2026-09-03-{0}".format(number), "chamber": "senate", "date": "2026-09-03",
                "number": number, "minor": "", "question": question, "motion": None, "areas": "[]"}

    def test_the_named_mover_of_the_same_bill_and_stage_is_found(self):
        r = self.reader()
        row = self.row(3, "The question is that the second reading amendment moved by Senator Canavan be agreed to.")
        lk = r.fetch(row, r.refs(row))
        self.assertEqual(lk.status, "ok")
        self.assertIn("conscientious objection", lk.texts[0]["text"])
        self.assertEqual(lk.texts[0]["label"], "amendment moved on 2026-09-01")

    def test_two_candidates_and_no_name_is_a_gap(self):
        r = self.reader()
        row = self.row(5, "The question is that the second reading amendment be agreed to.")
        lk = r.fetch(row, ["senate/2026-09-03", "5"])
        self.assertEqual(lk.status, "unreadable")
        self.assertIn("2 candidate(s)", lk.reason)

    def test_a_motion_with_no_bill_is_never_joined_on_its_heading(self):
        r = self.reader()
        row = self.row(4, "The question is that the motion moved by Senator Rice be agreed to.")
        lk = r.fetch(row, ["senate/2026-09-03", "4"])
        self.assertEqual(lk.status, "unreadable")
        self.assertIn("names no bill", lk.reason)

    def test_stand_as_printed_needs_the_schedule_and_every_item(self):
        q = "The question is that items 4 and 20 on schedule 5 stand as printed."
        self.assertTrue(amendtext_au._names_items(q, "(3) Schedule 5, item 4, page 7 ... (4) Schedule 5, item 20"))
        self.assertFalse(amendtext_au._names_items(q, "(3) Schedule 5, item 4, page 7"))
        self.assertFalse(amendtext_au._names_items("The question is that the bill stand as printed.",
                                                   "(1) Schedule 1, item 1"))

    def test_named_mover(self):
        self.assertEqual(amendtext_au.named_mover("the amendment moved by the honourable member for "
                                                  "Curtin be agreed to"), ("member", "Curtin"))
        self.assertEqual(amendtext_au.named_mover("moved by Senator David Pocock be agreed to"),
                         ("senator", "David Pocock"))


# --- Ireland: the Dáil order paper app ---------------------------------------------

ORDER_PAPER = {
    "dailSchedule": [
        {"dailScheduleDay": {"scheduleDayDate": "2026-10-21T00:00:00.0000000Z", "isSittingDay": True},
         "bcrReportFileUrl": "https://proceduralsystem.blob.core.windows.net/x/BCR.pdf",
         "dailScheduleSections": [
             {"businessDaySectionTitleEng": "Private Members' Business",
              "businessDaySectionStartTime": "2026-10-21T10:00:00.0000000Z",
              "dailScheduleWorkItems": [{"workItemTitleEng":
                                         "Non-Binary and Intersex Recognition Bill 2026  - Bill 92 of 26 - Second Stage"}]}],
         "upcomingThursdayBusiness": [
             {"date": "2026-11-05T00:00:00.0000000Z", "workItemTitleEng":
              "Harassment, Harmful Communications and Related Offences (Amendment) (No. 2) Bill 2026 - Second Stage"}]},
        {"dailScheduleDay": {"scheduleDayDate": "2026-10-23T00:00:00.0000000Z", "isSittingDay": False},
         "dailScheduleSections": []}]}


class OrderPaperTests(unittest.TestCase):
    def test_the_dails_own_bill_number_is_the_key_and_the_time_is_irish(self):
        days, upcoming, report = ies.parse_order_paper(ORDER_PAPER)
        it = days["2026-10-21"]["items"][0]
        self.assertEqual((it["bill_keys"], it["time"]), (["2026/92"], "11:00"))
        self.assertTrue(report.endswith("BCR.pdf"))
        self.assertFalse(days["2026-10-23"]["sitting"])
        when, slot = upcoming[0]
        self.assertEqual(when, "2026-11-05")
        self.assertEqual(slot["bill_keys"], [])      # a title only: a name, never a key
        self.assertEqual(slot["bill_named"],
                         ["Harassment, Harmful Communications and Related Offences (Amendment) (No. 2) Bill 2026"])

    def test_the_page_wins_and_the_gaps_are_filled(self):
        days, upcoming, _ = ies.parse_order_paper(ORDER_PAPER)
        parsed = {"dail": {"2026-10-21": {"items": [{"text": "from the page"}], "note": None},
                           "2026-10-28": {"items": [], "note": "Dáil Éireann resumes on Tuesday, 20 October 2026"}}}
        used_days, used_slots = ies.merge_order_paper(parsed, days, upcoming,
                                                      "Dáil Éireann resumes on Tuesday, 3 November 2026",
                                                      today="2026-10-20")
        self.assertEqual(parsed["dail"]["2026-10-21"]["items"], [{"text": "from the page"}])
        self.assertEqual((used_days, used_slots), (0, 1))
        self.assertEqual(len(parsed["dail"]["2026-11-05"]["items"]), 1)
        self.assertIn("3 November", parsed["dail"]["2026-10-28"]["note"])     # a past resumption is stale

    def test_the_business_committee_report_names_the_resumption(self):
        self.assertEqual(ies.resumes_note("b.     the Dáil on its rising shall adjourn until 2 p.m. on Tuesday, "
                                          "3rd November\n2026\nThursday"),
                         "Dáil Éireann resumes on Tuesday, 3 November 2026")


# --- Ireland: amendment votes told apart by number ------------------------------------

def items(*seq):
    out, speech = [], 0
    for kind, text in seq:
        if kind == "p":
            speech += 1
        out.append((kind, ("", speech if kind == "p" else None), text))
    return out


class AmendmentNumberTests(unittest.TestCase):
    def test_each_nested_division_takes_the_amendment_standing_before_it(self):
        sect = items(("p", "I move amendment No. 2: In page 5, ..."), ("p", "I support it."),
                     ("division", "Amendment put:"),
                     ("summary", "Amendments Nos. 3 to 6, inclusive, not moved."),
                     ("p", "I move amendment No. 7:"), ("summary", "Amendment put and declared lost."),
                     ("p", "I move amendment No. 9:"), ("division", "Amendment put:"),
                     ("division", "Question again put:"))
        marks, end = amendtext_ie.put_numbers(sect)
        self.assertEqual([m[0] for m in marks], [("2", False), ("9", False), None])
        self.assertIsNone(end)

    def test_irish_and_reprinted_moves(self):
        sect = items(("summary", "Debate resumed on amendment No. 15:"), ("division", "Amendment put:"),
                     ("p", "Tairgim leasú Uimh. 3:"), ("summary", "Aontaíodh an leasú."),
                     ("p", "Tairgim leasú Uimh 5:"), ("division", "Amendment put:"))
        marks, _ = amendtext_ie.put_numbers(sect)
        self.assertEqual([m[0] for m in marks], [("15", False), ("5", False)])

    def test_an_amendment_to_an_amendment_is_marked(self):
        sect = items(("p", "I move amendment No. 1 to amendment No. 47:"), ("division", "Amendment put:"))
        self.assertEqual(amendtext_ie.put_numbers(sect)[0][0][0], ("1", True))

    def test_the_numbered_list(self):
        text = ("Amendments\n1. In page 5, between lines 32 and 33, to insert the following:\n"
                "“(3) A grant shall not be made.”.\n—Richard Boyd Barrett.\n"
                "[No. 42 of 2026] [29 September, 2026]\n"
                "2. In page 9, to delete lines 9 to 11.\n—Sinéad Gibney.\n")
        got = amendtext_ie.parse_numbered_list(text)
        self.assertEqual(sorted(got), ["1", "2"])
        self.assertIn("A grant shall not be made", got["1"])
        self.assertNotIn("No. 42 of 2026", got["1"])


# --- Canada: the Scrutiny of Regulations committee ---------------------------------------

MEETINGS = ('<div class="meeting-number">Meeting 5</div> <div class="the-time"> '
            '<time datetime="2026-04-13T11:00:00"> 11:00 AM </time>')
MINUTES = ("<p>In the matter of SOR/2021-90, Order Amending the Qalipu Mi’kmaq First Nation Band Order, it "
           "was agreed that the file and SOR/2018-139, Order Amending the Band Order be closed.</p>"
           "<p>The committee considered the following statutory instruments without comment: SI/2022-31, "
           "Order Transferring ...</p><p>At 1:00 p.m., the committee adjourned.</p>")


class RegsTests(unittest.TestCase):
    def test_minutes_name_each_file_with_its_decision(self):
        got = dict(ca_secleg.parse_regs_minutes(MINUTES))
        self.assertEqual(sorted(got), ["SI/2022-31", "SOR/2018-139", "SOR/2021-90"])
        self.assertTrue(got["SOR/2021-90"].startswith("agreed that the file"))
        self.assertEqual(got["SI/2022-31"], "considered without comment")
        self.assertEqual(ca_secleg.parse_regs_meetings(MEETINGS), [(5, "2026-04-13")])

    def test_a_committee_step_joins_the_registered_instrument_by_number(self):
        rows = [{"item_key": "g1", "part": 2, "date": "2021-05-12", "section": "Regulations",
                 "department": "Indigenous Services", "title": "Order Amending the Qalipu Band Order",
                 "url": "u", "registration": "SOR/2021-90", "comment_days": None, "comment_until": None,
                 "areas": "[1]", "matched_terms": "[]", "tier": 1}]
        regs = {"SOR/2021-90": [("2026-04-13", "agreed that the file be closed", "m")],
                "SOR/1999-1": [("2026-04-13", "closed", "m")]}
        insts = ca_secleg.build(rows, regs)
        steps = insts["p2:SOR/2021-90"]["steps"]
        self.assertEqual([s["step"] for s in steps], ["registered", "committee"])
        self.assertEqual(len(insts), 1)              # a file the mirror does not hold is not stored


# --- Canada: senators' disclosure summaries ------------------------------------------------

SUMMARY = """As of – En date du: October 3, 2024
Name of Senator – Nom du sénateur: Jane Doe
PART A – OUTSIDE ACTIVITIES PARTIE A – ACTIVITÉS EXTERNES
1. Any employment, profession or
1. L’emploi qu’occupe le sénateur
- Adjunct Professor at Carleton
University.
2.  Positions that the Senator holds as
- None
PART B – DISCLOSABLE INCOME PARTIE B – REVENUS
- Pension, Public Service.
PART C – CONTRACTS AND OTHER
3. Contracts or other business
- Contract of my spouse with Health Canada
PART D – DISCLOSABLE ASSETS AND
1.  ASSETS 1.  ÉLÉMENTS D’ACTIF
- RRSP with Royal Bank composed of mutual funds;
- Joint account with my wife at TD.
2.  LIABILITIES  2.  ÉLÉMENTS DE PASSIF
- Aucun
PART G – DECLARATIONS OF A
- Something after Part G
"""


class SenatorSummaryTests(unittest.TestCase):
    def test_own_items_only_and_the_family_section_skipped(self):
        got = mr.parse_seo_summary(SUMMARY)
        texts = [t for _c, t in got]
        self.assertIn("Adjunct Professor at Carleton University.", texts)
        self.assertIn("Pension, Public Service.", texts)
        self.assertFalse(any("Health Canada" in t for t in texts))     # Part C 3: family members
        self.assertFalse(any("Part G" in t for t in texts))
        self.assertFalse(any(t.lower() in ("none", "aucun") for t in texts))
        rows = mr.seo_rows("Doe, Jane", "2024-2025", "u", got, mr.seo_as_of(SUMMARY))
        self.assertFalse(any("wife" in r["text"] for r in rows))      # an item naming a relative: dropped
        self.assertEqual(rows[0]["declared"], "2024-10-03")

    def test_french_dates_and_family_words(self):
        self.assertEqual(mr.seo_as_of("As of - En date du: 15 septembre 2024 \nName"), "2024-09-15")
        for t in ("Hypothèque avec mon conjoint", "Prêt à ma fille", "Compte avec mon épouse"):
            self.assertTrue(mr.family_entry(t), t)
        self.assertFalse(mr.family_entry("Actions de Binette Carignan Inc."))

    def test_the_list_gives_each_senators_latest_summary(self):
        page = ('<a href="/reports/2023-2024/Doe, Jane_1_Public Disclosure Summary - R&#xE9;sum&#xE9; public.pdf">'
                '<a href="/reports/2024-2025/Doe, Jane_1_Public Disclosure Summary - R&#xE9;sum&#xE9; public.pdf">'
                '<a href="/reports/2024-2025/Roe, Ann_2_Statement of Sponsored Travel.pdf">')
        got = mr.parse_seo_list(page)
        self.assertEqual(list(got), ["Doe, Jane"])
        self.assertEqual(got["Doe, Jane"][0], "2024-2025")
        self.assertIn("%C3%A9", got["Doe, Jane"][1])

    def test_a_summary_already_held_is_kept_on_a_plain_connection(self):
        # 22 October 2026: the second run's "dictionary update sequence element
        # #0 has length 23; 2 is required". tools/member_intel.py opens the
        # store with plain sqlite3.connect, so a held summary's row is a tuple.
        from src import member_intel as mi
        page = '<a href="/reports/2024-2025/Doe, Jane_1_Public Disclosure Summary - R&#xE9;sum&#xE9; public.pdf">'
        url = mr.parse_seo_list(page)["Doe, Jane"][1]
        conn = mi.ensure(sqlite3.connect(":memory:"))
        self.assertIsNot(conn.row_factory, sqlite3.Row)
        cols = ("cc", "source", "name", "member_ref", "category", "text", "last_seen", "declared", "url")
        conn.execute("INSERT INTO mi_interests ({0}) VALUES ({1})".format(
            ", ".join(cols), ", ".join("?" * len(cols))),
            ("ca", mr.CA_SEO_SOURCE, "Doe, Jane", "Doe, Jane", "Pension", "Pension, Public Service.",
             "2026-10-20", "2024-10-03", url))

        class Client:
            user_agent, throttle, raw_dir = "t", 0.0, "/nonexistent"

            def __init__(self):
                self.fetched = []

            def get_text(self, u, *a, **k):
                if u.endswith("/robots.txt"):
                    return ""
                self.fetched.append(u)
                return page

            def get_bytes(self, u, *a, **k):
                raise AssertionError("a held summary is not read again")

        client = Client()
        got = mr.fetch_ca_senators(conn, client, "2026-10-22", log=lambda *a: None)
        _groups, rows, complete, _note = got[mr.CA_SEO_SOURCE]
        self.assertTrue(complete)
        self.assertEqual([(r["name"], r["text"]) for r in rows], [("Doe, Jane", "Pension, Public Service.")])
        self.assertEqual(client.fetched, [mr.CA_SEO_LIST])


class IrishScheduledMotionTests(unittest.TestCase):
    def test_each_affirmative_motion_on_a_line_is_a_motion_step_and_eu_ones_are_not(self):
        from src.secondary_leg_sources import ie as ie_secleg
        rows = [{"date": "2026-10-20", "url": "u", "own_areas": "[]", "matched_terms": "[]", "text":
                 "Motion(s) without debate - Motion re Referral to Joint Committee of Proposed approval by "
                 "Dáil Éireann of the Protection of Young Persons (Employment) Regulations 2026 - Motion re "
                 "Referral to Joint Committee of proposed approval by Dáil Éireann of Horse and Greyhound "
                 "Racing Fund Regulations 2026"},
                {"date": "2026-10-21", "url": "u", "own_areas": "[]", "matched_terms": "[]", "text":
                 "Motion re Proposed approval by Dáil Éireann amending Regulation (EU) 2018/1727 as regards x"}]
        got = ie_secleg.build_scheduled(rows, {})
        self.assertEqual(sorted(i["title"] for i in got.values()),
                         ["Horse and Greyhound Racing Fund Regulations 2026",
                          "Protection of Young Persons (Employment) Regulations 2026"])
        step = next(iter(got.values()))["steps"][0]
        self.assertEqual((step["step"], step["house"]), ("motion", "Dáil"))


# --- US: the day a floor item comes up ---------------------------------------------------

ML = ('<div class="telerik_paste_container" style="position:absolute;width:1px;height:1px">MONDAY, MARCH 26<br>'
      'H.R. 1 – Stale</div><span class="middlecopy">WEEK OF SEPTEMBER 14<br>MONDAY, SEPTEMBER 14<br>'
      'Legislation Considered Under Suspension of the Rules:<br>H.R. 309 – Remembrance Act (Sponsored by Rep. Nehls)<br>'
      'TUESDAY, SEPTEMBER 15 AND THE BALANCE OF THE WEEK<br>S. 283 – Red Snapper Act<br>'
      'H.R. 309 – Remembrance Act, postponed<br>Senate Amendments to H.R. 5334 – Sanctions Act<br></span>')


class UsDayTests(unittest.TestCase):
    def test_day_headings_and_year(self):
        days = uss.parse_ml_weekly(ML, "2026-10-20", congress=119)
        self.assertEqual([(d["date"], d["balance"]) for d in days], [("2026-09-14", False), ("2026-09-15", True)])
        self.assertEqual(days[0]["bills"], ["119/hr/309"])
        self.assertEqual(days[1]["bills"], ["119/s/283", "119/hr/309", "119/hr/5334"])

    def test_a_single_day_wins_over_the_balance_of_the_week(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE us_schedule (sched_key TEXT, bill_key TEXT, chamber TEXT, kind TEXT, "
                     "week_of TEXT, date TEXT, day_note TEXT)")
        for k in ("119/hr/309", "119/s/283"):
            conn.execute("INSERT INTO us_schedule VALUES (?,?,?,?,?,?,?)",
                         ("house-floor-2026-09-14/" + k, k, "house", "floor", "2026-09-14", None, None))
        uss.date_house_floor(conn, uss.parse_ml_weekly(ML, "2026-10-20", congress=119), "2026-10-20")
        got = dict(conn.execute("SELECT bill_key, date FROM us_schedule"))
        self.assertEqual(got, {"119/hr/309": "2026-09-14", "119/s/283": "2026-09-15"})

    def test_the_edition_shows_the_day(self):
        from src import db
        from src.editions import us as us_edition
        conn = db.init_db(sqlite3.connect(":memory:"))
        conn.execute("INSERT INTO us_bills (bill_key, congress, bill_type, number, title, areas, tier) VALUES ('119/hr/7834', 119, 'hr', 7834, 'Safe Cloud', '[6]', 2)")
        conn.execute("INSERT INTO us_schedule (sched_key, bill_key, chamber, kind, week_of, date, day_note, "
                     "status, own_areas) VALUES ('house-floor-2026-09-14/119/hr/7834', '119/hr/7834', 'house', "
                     "'floor', '2026-09-14', '2026-09-15', 'TUESDAY, SEPTEMBER 15 AND THE BALANCE OF THE WEEK', "
                     "'listed', '[]')")
        conn.row_factory = sqlite3.Row
        rows = us_edition.floor_rows(conn, "2026-09-14", "2026-09-20", set())
        self.assertEqual(rows[0]["running_label"], "From Tue 15 Sep")

    def test_clerk_and_record(self):
        self.assertEqual(uss.parse_clerk_next(b'<legislative_day_finished next-legislative-day-convenes='
                                              b'"20261022T15:00">Yes</legislative_day_finished>'),
                         "2026-10-22T15:00")
        self.assertEqual(uss.latest_crec("CREC-2026-10-13 CREC-2026-10-15 CREC-2026-10-09"), "CREC-2026-10-15")
        mods = ('<relatedItem type="constituent" ID="id-CREC-2026-09-16-pt1-PgD911-2" xlink:href="x">'
                '<titleInfo><title>Daily Digest/Next Meeting of the SENATE + Next Meeting of the HOUSE</title>')
        self.assertEqual(uss.next_meeting_url(mods), "https://www.govinfo.gov/content/pkg/CREC-2026-09-16/"
                                                     "html/CREC-2026-09-16-pt1-PgD911-2.htm")
        page = ("<pre>   Next Meeting of the SENATE\n   10 a.m., Thursday, September 17\n  Senate Chamber\n"
                "Program for Thursday: Senate will continue consideration of the motion\nto proceed to S. 4668, "
                "Protect College Sports Act.\n   Next Meeting of the HOUSE OF REPRESENTATIVES\n</pre>")
        got = uss.parse_next_meeting(page, "2026-09-16", congress=119)
        self.assertEqual((got["date"], got["time"], got["bills"]), ("2026-09-17", "10 a.m.", ["119/s/4668"]))


if __name__ == "__main__":
    unittest.main()
