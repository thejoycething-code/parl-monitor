"""The tracker app (Christopher, 18 October 2026: "build it")."""

import datetime
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, tracker_app  # noqa: E402
from src.ingest import sis  # noqa: E402

TODAY = datetime.date(2026, 10, 18)
LABELS = {2: "Assisted dying", 6: "Parental rights and education", 11: "Migration", 13: "Organ donation"}


def _read(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return handle.read()


def _steps():
    with open(os.path.join(ROOT, "tests", "fixtures", "si", "bi-draft-affirmative.json"), encoding="utf-8") as h:
        return sis.summarise_steps(json.load(h))


def _conn():
    conn = db.init_db(sqlite3.connect(":memory:"))
    conn.row_factory = sqlite3.Row
    snap = json.dumps({"current": {"stage": "Committee stage", "status": "live"},
                       "previous": {"stage": "2nd reading", "status": "live"}})
    conn.execute("INSERT INTO bills_board (bill_id, title, sponsor, house, stage, next_key_date, what_next, areas, status, board_snapshot) "
                 "VALUES (4157, 'Terminally Ill Adults (End of Life) Bill', 'Kim Leadbeater', 'Commons', 'Committee stage', "
                 "'2026-10-21', 'Committee sitting', '2', 'live', ?)", (snap,))
    conn.execute("INSERT INTO bills_board (bill_id, title, house, stage, next_key_date, areas, status) "
                 "VALUES (4254, 'Immigration and Asylum Bill', 'Commons', 'Committee stage', 'TBA', '11', 'live')")
    conn.execute("INSERT INTO bills_board (bill_id, title, house, stage, next_key_date, areas, status) "
                 "VALUES (4144, 'Complications from Abortions (Annual Report) Bill [HL]', 'Lords', '2nd reading', 'TBA', '1', 'live')")
    s = _steps()
    extra = {"procedure": "Draft affirmative", "act": "Children's Wellbeing and Schools Act 2026", "laid": "2026-05-20",
             "made": s["made"], "text_link": "https://www.legislation.gov.uk/ukdsi/2026/9780348283426",
             "status": sis.status_from_steps("Draft affirmative", s, TODAY.isoformat()),
             "steps": s["steps"], "deadline": s["deadline"], "in_force": s["in_force"], "approved": s["approved"],
             "concluded": s["concluded"], "committees": s["committees"],
             "division": {"result": "369 to 102", "date": "2026-07-08", "url": "https://votes.parliament.uk/Votes/Commons/Division/2402"}}
    rows = [
        ("si:G6pPGK1m", "si", "si", "CWSA 2026 (Establishment of Schools) Regulations 2026", "2026-05-20", None, "[6]", 2, "NOTE",
         "The Act's first implementing regulations.", json.dumps(extra)),
        ("amendment:1", "amendment", "amendment", "Terminally Ill Adults (End of Life) Bill: NC1", "2026-10-11", None, "[2]", 2, None,
         "Would add a safeguard.", json.dumps({"bill_id": 4157, "bill": "Terminally Ill Adults (End of Life) Bill", "label": "NC1",
                                                "decision_word": "tabled, not yet reached", "stage": "Committee stage"})),
        ("amendment:2", "amendment", "amendment", "Immigration and Asylum Bill: NC5", "2026-10-11", None, "[11]", 2, None,
         "Migration only.", json.dumps({"bill_id": 4254})),
        ("consultation:/x", "consultation", "consultation", "Consultation: Phone-free schools", None, "2026-11-19", "[6]", 3, "ACT",
         "Open consultation.", None),
        ("pq:1", "pq", "question", "PQ old", "2025-01-01", None, "[2]", 2, None, "Too old.", None),
        ("pq:2", "pq", "question", "PQ low", "2026-10-01", None, "[2]", 1, None, "Not in the edition.", None),
        ("whatson:2026-10-22:1", "whatson", "event", "after other business, Lords Short debate", "2026-10-22", None, "[3, 11]", 2, None,
         "Lords debate.", json.dumps({"description": "Lords Short debate: puberty blockers", "house": "Lords", "type": "Main Chamber"})),
    ]
    conn.executemany("INSERT INTO items (id, captured_at, source_feed, item_type, title, url, event_date, deadline, issue_areas, "
                     "triage_score, priority_tag, why_it_matters, extra) VALUES (?, '2026-10-11', ?, ?, ?, 'https://example.org', ?, ?, ?, ?, ?, ?, ?)",
                     rows)
    for pid, sig, first, closes, areas in ((1, 2375, "2026-09-01", "2027-02-21", "[13]"), (2, 17, "2026-09-01", "2027-01-01", "[6]"),
                                            (3, 5000, "2026-09-01", "2026-09-01", "[6]"), (4, 20000, "2026-09-01", "2027-01-01", "[11]")):
        conn.execute("INSERT INTO petitions (id, action, url, state, signatures, areas, closing_date, first_seen, last_seen) "
                     "VALUES (?, ?, 'https://petition.parliament.uk/petitions/' || ?, 'open', ?, ?, ?, ?, '2026-10-11')",
                     (pid, "Petition {0}".format(pid), pid, sig, areas, closes, first))
        conn.execute("INSERT INTO petition_snapshots (petition_id, captured_at, signatures) VALUES (?, '2026-10-04', ?)",
                     (pid, sig - 350 if pid == 1 else sig))
    return conn


class Collect(unittest.TestCase):
    def setUp(self):
        self.items = tracker_app.collect(_conn(), TODAY, LABELS, excluded_petitions=set())
        self.by = {i["id"]: i for i in self.items}

    def test_migration_shown_as_the_edition_shows_it(self):
        # Christopher, 18 October 2026: match the weekly edition, which carries
        # migration bills and amendments; petitions follow the petitions page.
        self.assertIn("bill-4254", self.by)
        self.assertEqual(self.by["bill-4254"]["areas"], ["Migration"])
        self.assertIn("amendment-2", self.by)
        self.assertNotIn("pet-4", self.by)
        self.assertEqual(self.by["whatson-2026-10-22-1"]["areas"], ["3", "Migration"])

    def test_edition_floor_and_window(self):
        self.assertNotIn("pq-1", self.by)                         # older than six months
        self.assertNotIn("pq-2", self.by)                         # judged 1

    def test_si_reads_the_procedure_record(self):
        si = self.by["si-G6pPGK1m"]
        self.assertEqual(si["stage"], "Approved by both Houses; made 2026-07-16")
        self.assertEqual(si["next_label"], "Concluded")
        self.assertTrue(any(c["text"].startswith("Not drawn") for c in si["callouts"]))
        self.assertTrue(si["events"] and all("text" in e for e in si["events"]))
        self.assertTrue(any(s["label"] == "Instrument made" for s in si["timeline"]))

    def test_bill_timeline_and_movement(self):
        b = self.by["bill-4157"]
        states = {s["label"]: s["state"] for s in b["timeline"]}
        self.assertEqual(states["Commons 2nd reading"], "d")
        self.assertEqual(states["Commons Committee"], "n")
        self.assertEqual(states["Royal Assent"], "")
        self.assertEqual(b["moved"], "moved")

    def test_hl_bill_starts_in_the_lords(self):
        labels = [s["label"] for s in self.by["bill-4144"]["timeline"]]
        self.assertEqual(labels[0], "Lords 1st reading")
        self.assertEqual(labels[5], "Commons 1st reading")

    def test_amendment_linked_to_its_bill(self):
        self.assertIn("bill-4157", self.by["amendment-1"]["related"])
        self.assertIn("amendment-1", self.by["bill-4157"]["related"])

    def test_petitions_floor_closed_and_movement(self):
        self.assertIn("pet-1", self.by)
        self.assertNotIn("pet-2", self.by)                        # 17 signatures, not moving
        self.assertNotIn("pet-3", self.by)                        # closed
        self.assertEqual(self.by["pet-1"]["gain"], 350)
        self.assertEqual(self.by["pet-1"]["target"], 10000)

    def test_titles_cleaned(self):
        self.assertEqual(self.by["consultation-x"]["title"], "Phone-free schools")
        self.assertEqual(self.by["whatson-2026-10-22-1"]["title"], "Lords Short debate: puberty blockers")


class Changes(unittest.TestCase):
    def test_against_previous_snapshot(self):
        items = tracker_app.collect(_conn(), TODAY, LABELS, excluded_petitions=set())
        prev = tracker_app.snapshot(items)
        prev["bill-4157"]["stage"] = "2nd reading"
        prev["pet-1"]["signatures"] = 2000
        del prev["consultation-x"]
        prev["bill-9999"] = {"type": "bill", "title": "Gone Bill", "stage": "3rd reading"}
        got = {(c["id"], c["kind"]) for c in tracker_app.changes(items, prev)}
        self.assertIn(("bill-4157", "stage"), got)
        self.assertIn(("pet-1", "signatures"), got)
        self.assertIn(("consultation-x", "new"), got)
        self.assertIn(("bill-9999", "gone"), got)

    def test_first_build_uses_movement_markers(self):
        items = tracker_app.collect(_conn(), TODAY, LABELS, excluded_petitions=set())
        got = {c["id"] for c in tracker_app.changes(items, {})}
        self.assertIn("bill-4157", got)


class Build(unittest.TestCase):
    def setUp(self):
        self.site = tempfile.mkdtemp()
        self.snaps = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.site)
        shutil.rmtree(self.snaps)

    def test_files_and_embedded_data(self):
        conn = _conn()
        path, n, _ = tracker_app.build(self.site, conn, TODAY, LABELS, snap_dir=self.snaps, excluded_petitions=set())
        out = os.path.join(self.site, "tracker")
        self.assertEqual(sorted(os.listdir(out)), ["calendar.ics", "feed.xml", "index.html", "items.csv"])
        page = _read(path)
        self.assertNotIn("/*TRACKER_DATA*/null", page)
        data = json.loads(re.search(r"const DATA = (.*?);\nconst ITEMS", page, re.S).group(1))
        self.assertEqual(len(data["items"]), n)
        self.assertIn("Migration", data["meta"]["areas"])
        self.assertTrue(os.path.exists(os.path.join(self.snaps, "items-2026-10-18.json")))

    def test_no_em_dashes_and_no_script_breakout(self):
        conn = _conn()
        conn.execute("UPDATE items SET why_it_matters = 'Ends </script><script>alert(1)</script>' WHERE id = 'pq:2'")
        conn.execute("UPDATE items SET triage_score = 2, event_date = '2026-10-01' WHERE id = 'pq:2'")
        path, _, _ = tracker_app.build(self.site, conn, TODAY, LABELS, snap_dir=self.snaps, excluded_petitions=set())
        page = _read(path)
        self.assertNotIn("—", page)
        self.assertNotIn("</script><script>alert", page)

    def test_ics_has_future_dates_only(self):
        tracker_app.build(self.site, _conn(), TODAY, LABELS, snap_dir=self.snaps, excluded_petitions=set())
        ics = _read(os.path.join(self.site, "tracker", "calendar.ics"))
        self.assertIn("DTSTART;VALUE=DATE:20261119", ics)
        self.assertIn("DTSTART;VALUE=DATE:20261021", ics)
        self.assertTrue(ics.startswith("BEGIN:VCALENDAR\r\n") and ics.endswith("END:VCALENDAR\r\n"))
        for d in re.findall(r"DTSTART;VALUE=DATE:(\d{8})", ics):
            self.assertGreaterEqual(d, "20261018")

    def test_second_build_reports_changes_in_rss(self):
        conn = _conn()
        tracker_app.build(self.site, conn, datetime.date(2026, 10, 11), LABELS, snap_dir=self.snaps, excluded_petitions=set())
        conn.execute("UPDATE bills_board SET stage = 'Report stage' WHERE bill_id = 4157")
        _, _, changed = tracker_app.build(self.site, conn, TODAY, LABELS, snap_dir=self.snaps, excluded_petitions=set())
        self.assertGreater(changed, 0)
        rss = _read(os.path.join(self.site, "tracker", "feed.xml"))
        self.assertIn("Terminally Ill Adults (End of Life) Bill", rss)
        self.assertIn("Report stage", rss)


class CountrySidecar(unittest.TestCase):
    def test_round_trip_and_hidden_areas(self):
        path = os.path.join(tempfile.mkdtemp(), "c.json")
        bills = [{"key": "XXVIII/I/525", "title": "Sterbeverfuegungsgesetz-Novelle 2026", "url": "https://www.parlament.gv.at",
                  "areas": [2], "stage": "Introduced", "introduced": "2026-06-10", "last": "2026-07-15",
                  "events": [["2026-07-07", "vote", "Third reading; carried", None], ["2026-11-11", "agenda", "Plenary", None]]},
                 {"key": "M1", "title": "Migration bill", "areas": [11], "events": [["2026-07-07", "vote", "x", None]]}]
        tracker_app.write_country_sidecar([("at", "Austria", bills)], "2026-10-18", path)
        items = tracker_app.country_items(tracker_app.load_country_sidecar(path), TODAY, LABELS)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["next"], "2026-11-11")
        self.assertEqual(items[0]["cc"], "at")
        self.assertEqual(tracker_app.flag("at"), "\U0001F1E6\U0001F1F9")


if __name__ == "__main__":
    unittest.main()


class CalendarRoundTwo(unittest.TestCase):
    """Christopher, 25 October 2026: the calendar picks (C2 chips, W1 week by hour, 7A with why)."""

    def test_recess_reasons(self):
        from src import tracker_app as ta
        self.assertEqual(ta.recess_name("2026-11-05", "Recess - Commons", "Commons"), "November recess")
        self.assertEqual(ta.recess_name("2026-12-18", "Recess - Lords", "Lords"), "Christmas recess")
        self.assertEqual(ta.recess_name("2026-09-17", "Recess - Commons", "Commons"), "Conference recess")
        self.assertEqual(ta.recess_name("2026-10-30", "Non-sitting Friday - Commons", "Commons"), "Non-sitting Friday")
        self.assertEqual(ta.recess_name("2026-10-24", "Halloween 2026", "NI Assembly"), "Halloween recess")
        self.assertEqual(ta.recess_name("2026-10-10", "S7M-00153", "Holyrood"), "October recess")

    def test_template_has_the_views_and_no_watch_list(self):
        import os
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "templates", "tracker_app.html"), encoding="utf-8") as h:
            t = h.read()
        for s in ("['weeks','Weeks'],['hours','Week by hour'],['agenda','Agenda'],['month','Month']", "['westminster','Westminster']",
                  "cv-ad", "This view as a calendar file", "Prep sheet →"):
            self.assertIn(s, t)
        self.assertNotIn('href="#watch"', t)
        self.assertIn("let view = ['home', 'tracker', 'item', 'calendar'].includes(parts[0]) ? parts[0] : 'home';", t)
