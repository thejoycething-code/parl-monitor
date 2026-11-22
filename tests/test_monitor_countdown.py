"""Chris, 19 October 2026. Fixtures only, in-memory stores.

1. The shared agenda for Ireland, the US, Australia and the EU: each
   src/agendas/<cc>.py maps what the country's own schedule collector stored
   (read_store) into country_agenda points, keyed by bill ids, never titles.
2. The countdown layout for the editions their own monitors render
   (src/monitor_countdown.py): tables first, promoted sections, Reference in
   order, the classic "Coming up" dropped.
3. A rewrite never goes backwards: an edition built from a newer agenda run
   than the store holds stands (Germany, 18 October 2026).
4. Germany's agenda reads the Bundestag's Sitzungskalender: the "kommende
   Woche" PDF's HTTP 400 between sitting weeks is a note, not a gap.
5. Every weekly runs its agenda step after its schedule collector and before
   its edition.
"""

import importlib.util
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import agenda, au_store, db, ie_store, monitor_countdown as mc, us_store  # noqa: E402
from src import country_countdown as ccd  # noqa: E402
from src.http import FetchError  # noqa: E402

TODAY = "2026-10-20"


def store():
    conn = db.init_db(db.connect(":memory:"))
    conn.row_factory = sqlite3.Row
    agenda.ensure_schema(conn)
    for mod in (ie_store, us_store, au_store):
        mod.ensure_schema(conn)
    return conn


def _tool(name):
    spec = importlib.util.spec_from_file_location(name + "_t", os.path.join(ROOT, "tools", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class IrelandAgenda(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        rows = [("seanad/2026-10-21/17:00/3", "seanad", "2026-10-21", "17:00", None,
                 "Government Business: Media Regulation Bill 2026 - Committee Stage", "2026/19", None),
                ("seanad/2026-10-21/19:00/4", "seanad", "2026-10-21", "19:00", None, "Seanad adjourns", None, None),
                ("committee/2026-10-21/12:30/1", "committee", "2026-10-21", "12:30",
                 "Joint Committee on Health", "General Scheme of the Assisted Human Reproduction Bill 2026",
                 None, "Assisted Human Reproduction Bill 2026"),
                ("dail/2026-10-14/14:00/1", "dail", "2026-10-14", "14:00", None, "Leaders' Questions", None, None)]
        for key, ch, d, t, cttee, text, bill, named in rows:
            self.conn.execute("INSERT INTO ie_schedule (item_key, chamber, date, time, committee, text, bill_key, "
                              "bill_named, url, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                              (key, ch, d, t, cttee, text, bill, named, None, TODAY, TODAY))
        self.conn.execute("INSERT INTO ie_schedule_days (chamber, date, status, items, note, first_seen, last_seen) "
                          "VALUES ('dail', '2026-10-21', 'none', 0, 'Dáil Éireann resumes on Tuesday, 27 October 2026',"
                          " ?, ?)", (TODAY, TODAY))

    def test_points_keyed_by_bill_link_never_by_name(self):
        from src.agendas import ie
        got = ie.read_store(self.conn, TODAY, 63, log=lambda *a: None)
        byid = {p["item_id"]: p for p in got.points}
        self.assertNotIn("seanad/2026-10-21/19:00/4", byid)            # a stage direction
        self.assertNotIn("dail/2026-10-14/14:00/1", byid)              # past
        self.assertEqual(byid["seanad/2026-10-21/17:00/3"]["refs"], ["2026/19"])
        self.assertEqual(byid["seanad/2026-10-21/17:00/3"]["kind"], "plenary")
        cttee = byid["committee/2026-10-21/12:30/1"]
        self.assertEqual(cttee["refs"], [])                            # a name is words, not a key
        self.assertIn("Assisted Human Reproduction Bill 2026", cttee["detail"])
        self.assertEqual(cttee["body"], "Joint Committee on Health")
        self.assertIn("Dáil Éireann: no business posted yet; it resumes on 2026-10-27", got.note)

    def test_resumes_on(self):
        from src.agendas import ie
        self.assertEqual(ie.resumes_on("Seanad Éireann resumes on Tuesday, 3 November 2026"), "2026-11-03")
        self.assertIsNone(ie.resumes_on("No business is currently scheduled"))

    def test_no_schedule_read_is_a_gap(self):
        from src.agendas import ie
        conn = db.init_db(db.connect(":memory:"))
        got = ie.read_store(conn, TODAY, 63, log=lambda *a: None)
        self.assertFalse(got.points)
        self.assertTrue(got.gaps)


class UsAgenda(unittest.TestCase):
    def test_meetings_and_senate_floor_but_no_floor_list_dates(self):
        from src.agendas import us
        conn = store()
        conn.execute("INSERT INTO us_meetings (meeting_key, chamber, committee, kind, title, date, time, status, url,"
                     " bills, first_seen, last_seen) VALUES ('house-1', 'house', 'Committee on the Judiciary', "
                     "'markup', 'Markup of H.R. 4615', '2026-10-22', '10:00', 'scheduled', 'u', "
                     "'[\"119/hr/4615\"]', ?, ?)", (TODAY, TODAY))
        conn.execute("INSERT INTO us_schedule_weeks (chamber, source, week_of, status, items, note) VALUES "
                     "('senate', 'floor', '2026-10-19', 'listed', 0, '2026-10-21: Convene at 10:00 a.m.')")
        conn.execute("INSERT INTO us_schedule_weeks (chamber, source, week_of, status, items, note) VALUES "
                     "('house', 'floor', '2026-10-19', 'none', 0, NULL)")
        conn.execute("INSERT INTO us_schedule (sched_key, bill_key, chamber, kind, week_of, status) VALUES "
                     "('house-floor-2026-10-19/119/hr/1', '119/hr/1', 'house', 'floor', '2026-10-19', 'listed')")
        got = us.read_store(conn, TODAY, 63, log=lambda *a: None)
        byid = {p["item_id"]: p for p in got.points}
        self.assertEqual(byid["house-1"]["refs"], ["119/hr/4615"])
        self.assertEqual(byid["house-1"]["body"], "House Committee on the Judiciary")
        self.assertEqual(byid["senate-floor-2026-10-21"]["kind"], "plenary")
        self.assertFalse(any("119/hr/1" in p["refs"] for p in got.points))   # by week: not dated here
        self.assertIn("no floor list", got.note)
        self.assertEqual(got.next_sitting, "2026-10-21")


class AustraliaAgenda(unittest.TestCase):
    def test_sitting_days_and_disallowance_deadlines(self):
        from src.agendas import au
        conn = store()
        conn.execute("INSERT INTO au_sitting_days (chamber, date, source, instruments, first_seen, last_seen) "
                     "VALUES ('senate', '2026-11-16', 'frl-disallowance', 7, ?, ?)", (TODAY, TODAY))
        conn.execute("INSERT INTO au_instruments (title_id, name, last_day_house, last_day_senate, areas, open, "
                     "first_seen, last_seen) VALUES ('F2026L00001', 'Some Rules 2026', NULL, '2026-11-16', '[6]', 1,"
                     " ?, ?)", (TODAY, TODAY))
        got = au.read_store(conn, TODAY, 63, log=lambda *a: None)
        kinds = sorted((p["kind"], p["body"]) for p in got.points)
        self.assertEqual(kinds, [("other", "Last day to disallow (Senate)"), ("plenary", "Senate")])
        self.assertEqual(next(p for p in got.points if p["kind"] == "other")["refs"], ["F2026L00001"])
        self.assertEqual(got.next_sitting, "2026-11-16")
        self.assertEqual(ccd.chamber_tag("au", "Last day to disallow (Senate)"), "SENATE")


class EuAgenda(unittest.TestCase):
    def test_plenary_activities_with_dossier_refs(self):
        from src.agendas import eu
        conn = store()
        conn.executemany("INSERT INTO eu_agenda (activity_id, sitting_id, date, label, activity_type, areas, "
                         "first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?)",
                         [("A1", "S", "2026-10-21", "Child sexual abuse 2022/0155(COD) - vote", "PLENARY_VOTE", "[]",
                           TODAY, TODAY),
                          ("A2", "S", "2026-10-21", "PLENARY SESSION VOTES", "MEETING_PART", "[]", TODAY, TODAY)])
        got = eu.read_store(conn, TODAY, 63, log=lambda *a: None)
        self.assertEqual([p["item_id"] for p in got.points], ["A1"])
        self.assertEqual(got.points[0]["refs"], ["2022-0155"])
        self.assertEqual(ccd.chamber_tag("eu", "Plenary"), "EP PLENARY")
        self.assertEqual(ccd.chamber_tag("eu", "Committee LIBE"), "EP COMMITTEE")


class CollectReadsTheStore(unittest.TestCase):
    def test_collect_uses_read_store_without_a_client(self):
        conn = store()
        conn.execute("INSERT INTO ie_schedule (item_key, chamber, date, time, text, bill_key, first_seen, last_seen)"
                     " VALUES ('dail/2026-10-21/15:00/1', 'dail', '2026-10-21', '15:00', "
                     "'Second Stage: a bill on abortion', NULL, ?, ?)", (TODAY, TODAY))
        n, ours, gaps = agenda.collect(conn, "ie", None, TODAY, log=lambda *a: None)
        self.assertEqual((n, gaps), (1, 0))
        self.assertEqual(agenda.latest_run(conn, "ie")[0], TODAY)


CLASSIC = """# Monitor
### Week ending 2026-10-20

> how to read

## Top lines

- a line

## Dates that matter

- a date

## Coming up: 20 to 26 October

- the old week ahead

## Divisions this week (1)

- a vote

## Questions this week (2 on our ground)

- a question

## Coverage

- collected
"""


class Assemble(unittest.TestCase):
    def cdn(self, conn):
        from src.editions import ie
        return mc.build(conn, ie.COUNTRY, TODAY)

    def test_order_promote_drop(self):
        from src.editions import ie
        conn = store()
        cdn = self.cdn(conn)
        text = mc.assemble(CLASSIC, cdn, TODAY, ie.COUNTRY, promote=(("Questions", "Key questions · {0}"),),
                           reference_order=("Top lines", "Dates that matter", "Divisions"),
                           dropped=("Coming up",), note_lines=["Countdown: a note."])
        heads = [ln for ln in text.split("\n") if ln.startswith("#")]
        self.assertEqual(heads[:6], ["# Monitor", "### Week ending 2026-10-20",
                                     "## This week · Tue 20 October to Sun 1 November",
                                     "## Further afield · Mon 2 November to 27 December",
                                     "## Key questions · Questions this week (2 on our ground)", "## Reference"])
        self.assertNotIn("the old week ahead", text)
        ref = text.split("## Reference", 1)[1]
        self.assertLess(ref.index("### Top lines"), ref.index("### Divisions this week"))
        self.assertLess(ref.index("### Divisions this week"), ref.index("### Coverage"))
        self.assertIn("- Countdown: a note.\n- collected", ref)
        self.assertNotIn("\n\n\n", text)

    def test_the_eu_keeps_its_own_board(self):
        from src.editions import eu
        conn = store()
        cdn = mc.build(conn, eu.COUNTRY, TODAY)
        text = mc.assemble(CLASSIC, cdn, TODAY, eu.COUNTRY, board=False)
        self.assertNotIn("Bills we track", text)


class RewriteGuard(unittest.TestCase):
    def test_an_older_store_never_overwrites_a_newer_edition(self):
        conn = store()
        tmp = tempfile.mkdtemp()
        path = os.path.join(tmp, "de-monitor-2026-10-18.md")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("tables... agenda read Sun 18 Oct (agenda run 2026-10-18)\n")
        logs = []
        self.assertFalse(mc.write_guarded(conn, "de", path, "blank", log=logs.append))   # no run at all
        self.assertIn("[gap]", logs[0])
        conn.execute("INSERT INTO country_agenda_runs (cc, run_date, items) VALUES ('de', '2026-10-17', 3)")
        self.assertIsNotNone(mc.stale_rewrite(conn, "de", path))
        conn.execute("INSERT INTO country_agenda_runs (cc, run_date, items) VALUES ('de', '2026-10-18', 3)")
        self.assertTrue(mc.write_guarded(conn, "de", path, "rewritten", log=logs.append))
        with open(path, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), "rewritten\n")

    def test_an_edition_without_a_mark_is_rewritten(self):
        conn = store()
        tmp = tempfile.mkdtemp()
        path = os.path.join(tmp, "x.md")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("an edition from before the mark\n")
        self.assertIsNone(mc.stale_rewrite(conn, "ie", path))


CAL_INDEX = '<a href="/parlament/plenum/sitzungskalender/bt2026-1084980">2026</a>' \
            '<a href="/parlament/plenum/sitzungskalender/bt2027-1158140">2027</a>'
CAL_2026 = ("Sitzungswochen im Deutschen Bundestag 2026 Oktober 05.10. - 09.10.2026 12.10. - 16.10.2026 "
            "November 02.11. - 06.11.2026 09.11. - 13.11.2026 Dezember 14.12. - 18.12.2026")


class Client:
    """Answers the calendar; the kommende-Woche PDF 400s; the feed is empty."""

    def get_text(self, url, feed, slug):
        if url.endswith("/sitzungskalender"):
            return CAL_INDEX
        if "bt2026" in url:
            return CAL_2026
        if "bt2027" in url:
            return "Sitzungswochen im Deutschen Bundestag 2027"
        if url.endswith(".rss"):
            return "<rss><channel></channel></rss>"
        # The Bundesrat (20 October 2026, src/agendas/de.py): its calendar, and
        # no Tagesordnung published yet (404)
        if url.endswith("/to-plenum-node.html"):
            import gzip
            with gzip.open(os.path.join(ROOT, "tests", "fixtures", "gaps_europe", "br_calendar.html.gz")) as fh:
                return fh.read().decode("utf-8")
        if "/SharedDocs/TO/" in url:
            raise FetchError(url, feed, slug, 1, "HTTP Error 404: Not Found")
        raise FetchError(url, feed, slug, 1, "unexpected")

    def get_bytes(self, url, feed, slug):
        raise FetchError(url, feed, slug, 1, "HTTP Error 400: Bad Request")


class GermanCalendar(unittest.TestCase):
    def test_parse(self):
        from src.agendas import de
        self.assertEqual(de.calendar_links(CAL_INDEX)[2026], "/parlament/plenum/sitzungskalender/bt2026-1084980")
        weeks = de.sitting_weeks(CAL_2026)
        self.assertIn(("2026-11-02", "2026-11-06"), weeks)
        self.assertEqual(de.week_state(weeks, "2026-10-19"), (False, ("2026-11-02", "2026-11-06")))
        self.assertTrue(de.week_state(weeks, "2026-10-27")[0])          # the coming week sits
        self.assertTrue(de.week_state(weeks, "2026-10-13")[0])

    def test_400_between_sitting_weeks_is_a_note(self):
        from src.agendas import de
        got = de.fetch(Client(), "2026-10-19", 63, log=lambda *a: None)
        self.assertEqual(got.gaps, [])
        self.assertIn("not a sitting week", got.note)
        self.assertIn("2 to 6 November", got.note)
        self.assertEqual(got.next_sitting, "2026-11-02")

    def test_400_in_a_sitting_week_stays_a_gap(self):
        from src.agendas import de
        got = de.fetch(Client(), "2026-11-03", 63, log=lambda *a: None)
        self.assertTrue(any("plenary Tagesordnung" in g for g in got.gaps))


class Jobs(unittest.TestCase):
    def test_agenda_step_after_the_schedule_before_the_edition(self):
        steps = {"ie": "tools/ie_schedule.py", "us": "tools/us_schedule.py \"${SENATE_ARGS[@]}\"",
                 "au": "tools/au_schedule.py", "eu": "tools/eu_committees.py", "ca": "tools/ca_rollcalls.py"}
        for cc, before in steps.items():
            with open(os.path.join(ROOT, "jobs", "{0}-weekly.sh".format(cc)), encoding="utf-8") as fh:
                job = fh.read()
            step = job.find("python3 tools/country_agenda.py {0}".format(cc))
            self.assertGreater(step, 0, cc)
            self.assertGreater(step, job.find(before), cc)
            self.assertLess(step, job.rfind("tools/{0}_monitor.py --edition".format(cc)), cc)
            self.assertLess(step, job.rfind("tools/db_state.py --push"), cc)

    def test_the_tool_knows_them(self):
        tool = _tool("country_agenda")
        for cc in ("ie", "us", "au", "eu", "ca", "de"):
            self.assertIn(cc, tool.COUNTRIES)
            self.assertEqual(agenda.module(cc).CC, cc)

    def test_the_edition_judge_reads_their_rows(self):
        from src import edition_judge
        for cc in ("ca", "ie", "us", "au", "eu"):
            self.assertIn(cc, edition_judge.FORWARD_CCS)


if __name__ == "__main__":
    unittest.main()
