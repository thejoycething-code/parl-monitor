"""Canada federal items in the free session judge, and Canada's stance pass
on speeches and written questions (22 October 2026, branch ca-judge-stance).
No network, no claude: a store built in memory, queues filled in by hand."""

import importlib.util
import json
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, edition_judge as ej  # noqa: E402
from src.editions import ca as ed_ca  # noqa: E402

import ca_stance  # noqa: E402


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cam = _load("ca_monitor")
tej = _load("edition_judge")
TODAY = "2026-10-11"
MAID = ("Medical assistance in dying for mental illness alone must never come into force; "
        "the safeguards in this bill protect the vulnerable. ") * 3


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    conn.row_factory = sqlite3.Row
    return conn


def speech(conn, sid, date, speaker, subject, bill=None, pid="1", chamber=None, forum="floor",
           areas=(2,), text=MAID):
    conn.execute("INSERT INTO ca_speeches (speech_id, sitting_key, date, time, subject, bill_number, "
                 "person_id, speaker, party, text, areas, matched_terms, excerpt, chamber, forum) "
                 "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                 (sid, "45-1-150", date, "10:00", subject, bill, pid, speaker, "Conservative", text,
                  json.dumps(list(areas)), json.dumps(["medical assistance in dying"]), text[:200],
                  chamber, forum))


def question(conn, qid, date, areas=(2,)):
    conn.execute("INSERT INTO ca_questions (question_id, kind, date, title, text, asker, url, areas, "
                 "matched_terms, tier) VALUES (?,?,?,?,?,?,?,?,?,?)",
                 (qid, "written", date, "With regard to medical assistance in dying",
                  "With regard to medical assistance in dying since 2021: (a) how many...",
                  "Tamara Jansen", "https://www.ourcommons.ca/written-questions/" + qid,
                  json.dumps(list(areas)), json.dumps(["medical assistance in dying"]), 1))


class JudgeItemsTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        speech(self.conn, "s1", "2026-10-07", "Tamara Jansen (Abbotsford, CPC)",
               "Criminal Code — Bill C-218", bill="C-218")
        speech(self.conn, "s2", "2026-10-07", "Kevin Lamoureux", "Criminal Code — Bill C-218",
               bill="C-218", pid="2")
        speech(self.conn, "s3", "2026-10-07", "Some Senator", "Inquiry — MAID", chamber="senate",
               pid="3")
        speech(self.conn, "s4", "2026-10-07", "A member", "Committee", forum="committee", pid="4")
        question(self.conn, "45-1/q-1500", "2026-10-06")
        question(self.conn, "45-1/q-1501", "2026-10-06", areas=(11,))

    def test_one_item_per_debate_and_day_and_each_question(self):
        got = ed_ca.judge_items(self.conn, "2026-10-04", TODAY, {})
        ids = sorted(ej.item_id(it) for it in got)
        self.assertEqual(ids, ["ca:question:45-1/q-1500", "ca:speech:commons/2026-10-07/C-218",
                               "ca:speech:senate/2026-10-07/Inquiry_—_MAID"])
        deb = [it for it in got if it["kind"] == "speech" and "C-218" in it["key"]][0]
        self.assertIn("2 speech(es) by Tamara Jansen, Kevin Lamoureux", deb["lines"][0])
        self.assertEqual(deb["tier"], 2)

    def test_the_sunday_judge_offers_them(self):
        with tempfile.TemporaryDirectory() as tmp:
            open(os.path.join(tmp, "ca-monitor-2026-10-09.md"), "w").close()
            items = tej.country_items(self.conn, "ca", TODAY, directory=tmp)
            self.assertEqual(tej.monitor_since(ed_ca.COUNTRY, TODAY, tmp), "2026-10-02")
        self.assertIn("ca:speech:commons/2026-10-07/C-218", {ej.item_id(i) for i in items})
        text = tej.item_text([i for i in items if i["kind"] == "speech"][0])
        self.assertIn("Country: Canada", text)

    def test_the_edition_shows_the_score_and_holds_back_a_zero(self):
        ej.write(self.conn, "ca", "ca:speech:commons/2026-10-07/C-218", 3,
                 "C-218 would stop MAID for mental illness.", TODAY)
        ej.write(self.conn, "ca", "ca:speech:senate/2026-10-07/Inquiry_—_MAID", 0, "Procedural.", TODAY)
        ej.write(self.conn, "ca", "ca:question:45-1/q-1500", 2, "Asks for MAID data.", TODAY)
        cam._JUDGE.clear()
        names = cam.area_names()
        deb = "\n".join(cam.debate_section(self.conn, "2026-10-04", TODAY, names))
        self.assertIn("*Judge 3/3: C-218 would stop MAID for mental illness.*", deb)
        self.assertIn("1 debate(s) held back: scored 0 by the judge", deb)
        self.assertNotIn("Inquiry", deb)
        qs = "\n".join(cam.question_section(self.conn, "2026-10-04", TODAY, names))
        self.assertIn("*Judge 2/3: Asks for MAID data.*", qs)

    def test_scored_today_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "s.db")
            disk = db.init_db(sqlite3.connect(path))
            ej.write(disk, "ca", "ca:question:45-1/q-1500", 2, "x", TODAY)
            disk.commit()
            disk.close()
            self.assertEqual(tej.main(["--db", path, "--date", TODAY, "--scored-today", "ca"]), 0)
            self.assertEqual(tej.main(["--db", path, "--date", TODAY, "--scored-today", "fr"]), 1)


class StanceTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        speech(self.conn, "s1", "2026-10-07", "Tamara Jansen (Abbotsford, CPC)", "Criminal Code")
        speech(self.conn, "s0", "2026-09-20", "Old Speaker", "Criminal Code")
        speech(self.conn, "s9", "2026-10-08", "A witness", "Committee", pid=None)   # no member
        speech(self.conn, "s8", "2026-10-08", "Migrant", "Immigration", areas=(11,))
        question(self.conn, "45-1/q-1500", "2026-10-06")

    def test_evidence_newest_first_members_only(self):
        refs = [e.ref for e in ca_stance.evidence(self.conn)]
        self.assertEqual(refs, ["ca-speech:s1", "ca-question:45-1/q-1500", "ca-speech:s0"])

    def test_queue_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            q = os.path.join(tmp, "queue.md")
            self.assertEqual(ca_stance.queue_out(self.conn, q, TODAY, 2, log=lambda *a: None), 2)
            text = open(q, encoding="utf-8").read()
            self.assertIn(ca_stance.QUEUE_MARKER, text)
            self.assertIn("CANADIAN parliamentary", text)
            text = text.replace("### item: ca-speech:s1\n", "### item: ca-speech:s1\n", 1)
            filled = []
            cur = None
            for line in text.splitlines():
                if line.startswith("### item: "):
                    cur = line.split(": ", 1)[1]
                if line == "STANCE: ":
                    line = "STANCE: 2" if cur == "ca-speech:s1" else "STANCE: 0"
                if line == "WHY: ":
                    line = "WHY: Argues against MAID expansion."
                filled.append(line)
            open(q, "w", encoding="utf-8").write("\n".join(filled))
            self.assertEqual(ca_stance.queue_in(self.conn, q, TODAY, log=lambda *a: None), 2)
        got = ca_stance.readings(self.conn)
        self.assertEqual(got["ca-speech:s1"][0], 2)
        self.assertEqual(ca_stance.tag(got["ca-speech:s1"]),
                         "stance pass +2: Argues against MAID expansion.")
        self.assertEqual([e.ref for e in ca_stance.evidence(self.conn)], ["ca-speech:s0"])

    def _rows(self, tmp, rows, table=True):
        path = os.path.join(tmp, "rows.db")
        c = sqlite3.connect(path)
        if table:
            c.execute("CREATE TABLE stance (ref TEXT PRIMARY KEY, stance INTEGER, why TEXT, "
                      "model TEXT, scored_at TEXT)")
            c.executemany("INSERT INTO stance VALUES (?,?,?,?,?)", rows)
        c.commit()
        c.close()
        return path

    def test_import_rows_takes_only_what_is_still_unread(self):
        """11 November 2026: readings scored on the Air against a copy are
        merged into the Mini's store; the Mini's own readings stand."""
        from src import stance as st
        st.store_scores(self.conn, [type("R", (), {"ref": "ca-speech:s0", "stance": -1,
                                                   "why": "the Mini's"})()], TODAY, model="mini")
        with tempfile.TemporaryDirectory() as tmp:
            path = self._rows(tmp, [
                ("ca-speech:s1", 2, "Against MAID expansion.", "claude-code-session", "2026-11-11"),
                ("ca-speech:s0", 2, "the Air's", "claude-code-session", "2026-11-11"),
                ("ca-question:45-1/q-1500", 7, "out of range", "claude-code-session", "2026-11-11"),
                ("pq:123", 1, "not Canadian", "x", "2026-11-11"),
                ("ca-speech:nope", 1, "no such speech", "x", "2026-11-11"),
            ])
            self.assertEqual(ca_stance.import_rows(self.conn, path, log=lambda *a: None), 1)
            self.assertEqual(ca_stance.import_rows(self.conn, path, log=lambda *a: None), 0)
        got = ca_stance.readings(self.conn)
        self.assertEqual(got["ca-speech:s1"][0], 2)
        self.assertEqual(got["ca-speech:s0"][0], -1)
        self.assertNotIn("ca-question:45-1/q-1500", got)
        row = self.conn.execute("SELECT model, scored_at FROM stance WHERE ref='ca-speech:s1'").fetchone()
        self.assertEqual(tuple(row), ("claude-code-session", "2026-11-11"))

    def test_import_rows_refuses_a_file_without_a_stance_table(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._rows(tmp, [], table=False)
            self.assertIsNone(ca_stance.import_rows(self.conn, path, log=lambda *a: None))

    def test_another_judges_file_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            q = os.path.join(tmp, "queue.md")
            open(q, "w").write("# x\n<!-- de-stance-session-queue v1 -->\n")
            self.assertIsNone(ca_stance.queue_in(self.conn, q, TODAY, log=lambda *a: None))


class OnlyTests(unittest.TestCase):
    """--only (7 November 2026): sitting members' items on the named areas, per chamber."""

    def setUp(self):
        self.conn = store()
        c = self.conn
        for pid, name, sitting in (("1", "Tamara Jansen", 1), ("2", "Gone Member", 0)):
            c.execute("INSERT INTO ca_members (person_id, name, sitting) VALUES (?,?,?)", (pid, name, sitting))
        c.execute("INSERT INTO ca_divisions (division_key, chamber, parliament, session, date, number, "
                  "positions_fetched) VALUES ('senate-45-1-9', 'senate', 45, 1, '2026-06-18', 9, 1)")
        c.execute("INSERT INTO ca_votes (division_key, person_id, position) VALUES "
                  "('senate-45-1-9', 'senator-5', 'Yea')")
        speech(c, "h3", "2026-10-07", "Tamara Jansen", "Gender", areas=(3, 2))   # sitting, area 3
        speech(c, "h2", "2026-10-07", "Tamara Jansen", "MAID", areas=(2,))       # area not asked for
        speech(c, "g3", "2026-10-06", "Gone Member", "Gender", pid="2", areas=(3,))   # not sitting
        speech(c, "s1", "2026-10-05", "Hon. A Senator", "Abortion", pid="senator-5",
               chamber="senate", areas=(1,))
        speech(c, "s3", "2026-10-05", "Hon. A Senator", "Gender", pid="senator-5",
               chamber="senate", areas=(3,))                                   # senate not asked for 3
        speech(c, "x1", "2026-10-05", "Hon. Former", "Abortion", pid="senator-6",
               chamber="senate", areas=(1,))                                   # not seated
        question(c, "45-1/q-1", "2026-10-04", areas=(9,))
        question(c, "45-1/q-2", "2026-10-04", areas=(2,))

    def test_parse(self):
        self.assertEqual(ca_stance.parse_only("commons:3,9;senate:1"), {"commons": {3, 9}, "senate": {1}})
        with self.assertRaises(ValueError):
            ca_stance.parse_only("lords:1")

    def test_only_sitting_members_on_the_named_areas(self):
        only = ca_stance.parse_only("commons:3,9;senate:1")
        got = {e.ref: e.areas for e in ca_stance.evidence(self.conn, only=only)}
        # 9 November 2026: an item on two areas is read per area, and --only
        # keeps only the asked-for area's reading of it.
        self.assertEqual(sorted(got), ["ca-question:45-1/q-1", "ca-speech:h3@3", "ca-speech:s1"])
        self.assertEqual(got["ca-speech:h3@3"], [3])

    def test_without_only_every_area_of_every_item(self):
        refs = [e.ref for e in ca_stance.evidence(self.conn)]
        self.assertEqual(len(refs), 9)                    # h3 twice: @2 and @3
        self.assertIn("ca-speech:h3@2", refs)

    def test_sitting_first(self):
        refs = [e.ref for e in ca_stance.evidence(self.conn, sitting_first=True)]
        self.assertGreater(refs.index("ca-speech:g3"), refs.index("ca-speech:s3"))
        self.assertGreater(refs.index("ca-speech:x1"), refs.index("ca-speech:h2"))


class PerAreaTests(unittest.TestCase):
    """9 November 2026: Kelly Block's speech for the Sex-Selective Abortion Act,
    tagged abortion (1) and surrogacy and embryology (10), was read once and
    placed her on both sheets. Each area now has its own reading."""

    def setUp(self):
        self.conn = store()
        self.conn.execute("INSERT INTO ca_members (person_id, name, sitting) VALUES ('1', 'Kelly Block', 1)")
        speech(self.conn, "kb", "2021-05-28", "Kelly Block", "Sex-Selective Abortion Act", areas=(1, 10))

    def test_one_queue_item_per_area_each_told_its_area(self):
        evs = ca_stance.evidence(self.conn)
        self.assertEqual(sorted(e.ref for e in evs), ["ca-speech:kb@1", "ca-speech:kb@10"])
        ten = next(e for e in evs if e.ref.endswith("@10"))
        self.assertEqual(ten.areas, [10])
        self.assertIn("JUDGE IT ON AREA 10 ONLY", ten.line)

    def test_the_old_whole_item_reading_places_nobody_on_either_area(self):
        read = {"ca-speech:kb": (2, "pro-life"), "ca-speech:kb@1": (2, "pro-life")}
        self.assertEqual(ca_stance.reading_for(read, "ca-speech:kb", 1, "[1, 10]"), (2, "pro-life"))
        self.assertIsNone(ca_stance.reading_for(read, "ca-speech:kb", 10, "[1, 10]"))
        # A single-area item keeps its plain reading.
        self.assertEqual(ca_stance.reading_for({"ca-speech:z": (1, "")}, "ca-speech:z", 4, "[4]"), (1, ""))

    def test_an_area_read_leaves_only_the_other(self):
        self.conn.execute("CREATE TABLE IF NOT EXISTS stance (ref TEXT PRIMARY KEY, stance INTEGER, "
                          "why TEXT, model TEXT, scored_at TEXT)")
        self.conn.execute("INSERT INTO stance VALUES ('ca-speech:kb@1', 2, 'x', 'm', '2026-11-09')")
        self.assertEqual([e.ref for e in ca_stance.evidence(self.conn)], ["ca-speech:kb@10"])

    def test_the_sheet_says_signed_off(self):
        cf = _load("ca_5ca")
        self.assertIn("signed off automatically", cf.READ_LABEL["speech"])
        self.assertNotIn("not signed off", cf.READ_LABEL["speech"] + cf.READ_NOTE + cf.READ_LINE)


class JobTests(unittest.TestCase):
    def test_the_nightly_backfill_reads_everything_sitting_first_within_its_budget(self):
        text = open(os.path.join(ROOT, "jobs", "ca-stance-backfill.sh"), encoding="utf-8").read()
        self.assertIn("PICK=(--sitting-first)", text)
        self.assertIn("tools/collector_budget.sh", text)
        self.assertLess(text.index("session_judge.sh"), text.index("tools/ca_5ca.py --all"))
        self.assertLess(text.index("tools/ca_5ca.py --all"), text.index("db_state.py --push"))
        # A merge from another machine comes first, then the usual reading.
        self.assertLess(text.index('--import-rows "$CA_SB_IMPORT"'), text.index("bash tools/session_judge.sh"))
        import plistlib
        with open(os.path.join(ROOT, "ops", "launchd",
                               "net.citizengo.parlmonitor.ca-stance-backfill.plist"), "rb") as fh:
            p = plistlib.load(fh)
        self.assertEqual(p["ProgramArguments"][-1], "ca-stance-backfill")
        self.assertEqual(int(p["EnvironmentVariables"]["JOB_TIMEOUT"]), 5400)


    def test_the_nightly_backfill_gives_canadas_spare_time_to_the_other_editions(self):
        # 13 November 2026: the twenty editions' stance pass had 9,393 items at 100 a
        # week; the nightly job reads them after Canada's, before the sheets and publish.
        text = open(os.path.join(ROOT, "jobs", "ca-stance-backfill.sh"), encoding="utf-8").read()
        sp = text.index("tools/session_judge.sh tools/stance_pass.py")
        self.assertLess(text.index("tools/session_judge.sh tools/ca_stance.py"), sp)
        self.assertLess(sp, text.rindex("python3 tools/ca_5ca.py --all"))
        self.assertIn('STANCE_SB:-1', text)
        self.assertIn('STANCE_SB_MAX', text)   # a capped one-off pass (14 November 2026)
        self.assertIn("tools/mini_yield.py", text)
        self.assertIn("total queueable", text)

    def test_sunday_job_runs_the_stance_pass_on_the_whylines_budget(self):
        text = open(os.path.join(ROOT, "jobs", "editions-session-judge.sh"), encoding="utf-8").read()
        self.assertIn("tools/ca_stance.py", text)
        self.assertIn("CA_STANCE_MAX:-40", text)
        self.assertIn("wleft=", text)
        self.assertIn("edition_judge.py --scored-today ca", text)


if __name__ == "__main__":
    unittest.main()
