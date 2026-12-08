"""Ireland phase 2: questions (tools/ie_questions.py), debate speeches
(tools/ie_debates.py), the week ahead (tools/ie_schedule.py), and their
place in the edition and the judge's queue. No network.

The fixtures in tests/fixtures/ie are real, saved on 9 October 2026:
questions.json.gz holds six API question records with their answers (an
abortion question the Minister for Health referred to the HSE, an
Islamophobia question with a deferred reply, an oral question to the
Minister for Justice, Home Affairs and Migration, a junior Minister's
answer, a consular question to the Taoiseach and an extreme pornography
question); debates.json.gz the Dáil's record of 30 September 2026 cut to six
sections and the Joint Committee on Health's of the same day (the Three Day
Wait Bill hearing); detailed-schedule.html.gz the Oireachtas's detailed
schedule page as read that morning, cut to a few days a tab.
"""

import copy
import gzip
import importlib.util
import json
import os
import sqlite3
import sys
import unittest
from urllib.parse import parse_qs, urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, filter as filt  # noqa: E402

FX = os.path.join(ROOT, "tests", "fixtures", "ie")


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ieq = _load("ie_questions")
ied = _load("ie_debates")
ies = _load("ie_schedule")
iem = _load("ie_monitor")
iet = _load("ie_triage")
TAX = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
WL = ied.roll.empty_watchlist()
TODAY = "2026-10-09"


def fixture(name):
    with gzip.open(os.path.join(FX, name), "rt", encoding="utf-8") as fh:
        return fh.read() if name.endswith(".html.gz") else json.load(fh)


QUESTIONS = fixture("questions.json.gz")
DEBATES = fixture("debates.json.gz")
SCHEDULE = fixture("detailed-schedule.html.gz")


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    conn.row_factory = sqlite3.Row
    return conn


def q_rec(key):
    return next(r for r in QUESTIONS["results"] if r["question"]["uri"].endswith(key))


class FakeClient:
    """Answers /questions and /debates from the fixtures, whatever the week."""

    def __init__(self, debates=None):
        self.urls = []
        self.debates = debates or DEBATES

    def get_json(self, url, feed, slug, archive=True):
        self.urls.append(url)
        query = parse_qs(urlsplit(url).query)
        skip = int(query.get("skip", ["0"])[0])
        if "/questions?" in url:
            return {"results": QUESTIONS["results"] if skip == 0 else []}
        kind = query["chamber_type"][0]
        recs = [r for r in self.debates["results"]
                if (r["debateRecord"]["house"].get("chamberType") == "committee") == (kind == "committee")]
        return {"results": recs if skip == 0 else []}


# --- questions ------------------------------------------------------------------

class QuestionTests(unittest.TestCase):
    def test_a_question_parses_its_key_office_and_reference(self):
        q = ieq.parse_question(q_rec("2026-10-01/pq_413"))
        self.assertEqual(q["key"], "2026-10-01/pq_413")
        self.assertEqual(q["ref"], "69420/26")
        self.assertEqual(q["minister"], "Minister for Health")
        self.assertTrue(q["question"].startswith("the Minister for Health the reason"))
        self.assertEqual(q["url"], "https://www.oireachtas.ie/en/debates/question/2026-10-01/413/")

    def test_the_answer_is_one_sentence_never_the_answer(self):
        q = ieq.parse_question(q_rec("2026-10-01/pq_413"))
        self.assertEqual(q["answer_by"], "Minister for Health")    # a bare office label
        self.assertEqual(q["answer_shape"], "referred for direct reply")
        self.assertTrue(q["answer_takeaway"].startswith("As this is an operational matter"))
        oral = ieq.parse_question(q_rec("2026-10-07/pq_1"))
        self.assertLessEqual(len(oral["answer_takeaway"]), ieq.TAKEAWAY_CHARS)
        # The exchange is long; the store keeps one sentence of the Minister's turn.
        self.assertGreater(len(q_rec("2026-10-07/pq_1")["question"]["answerText"]), 2000)
        self.assertIn("(Deputy Jim O'Callaghan)", oral["answer_by"])

    def test_a_junior_minister_and_a_grouped_answer(self):
        q = ieq.parse_question(q_rec("2026-09-29/pq_554"))
        self.assertEqual(q["answer_by"],
                         "Minister of State at the Department of Justice, Home Affairs and Migration")
        # "I propose to take Questions Nos. 554 and 581 together." is passed over.
        self.assertTrue(q["answer_takeaway"].startswith("Government considers"))

    def test_a_deferred_reply_says_so(self):
        q = ieq.parse_question(q_rec("2026-10-01/pq_381"))
        self.assertEqual(q["answer_shape"], "deferred")

    def test_the_justice_ministers_title_files_nothing_under_migration(self):
        q = ieq.parse_question(q_rec("2026-10-07/pq_1"))
        self.assertIn("Migration", q["question"])
        self.assertNotIn(11, ieq.classify(TAX, WL, q).issue_areas or [])

    def test_the_takeaway_shapes(self):
        self.assertEqual(ieq.takeaway("I thank the Deputy. The data is not held centrally.")[1],
                         "The data is not held centrally.")
        # Devolution's 'not our remit' is not an Irish shape.
        shape, line = ieq.takeaway("Ensuring integrity is a shared responsibility of myself as "
                                   "Minister and my Department.")
        self.assertEqual(shape, "")
        self.assertLessEqual(len(ieq.takeaway("word " * 200)[1]), ieq.TAKEAWAY_CHARS)

    def test_pull_stores_only_our_ground_and_measures_the_week(self):
        conn = store()
        client = FakeClient()
        weeks, total, ours, gaps = ieq.pull(conn, client, TODAY, since="2026-10-05", tax=TAX, log=lambda *a: None)
        self.assertEqual((weeks, total, gaps), (1, 6, 0))
        keys = {r[0] for r in conn.execute("SELECT question_key FROM ie_questions")}
        self.assertIn("2026-10-01/pq_413", keys)              # abortion
        self.assertNotIn("2026-10-06/pq_1", keys)             # the Taoiseach, consular
        self.assertNotIn("2026-10-07/pq_1", keys)             # protected disclosures
        w = conn.execute("SELECT * FROM ie_windows WHERE feed='questions'").fetchone()
        self.assertEqual((w["week_of"], w["status"], w["records"], w["ours"]),
                         ("2026-10-05", "read", 6, ours))
        self.assertEqual(sum(json.loads(w["by_area"]).values()) >= ours, True)
        # Paged with answers, a week at a time, never to the count.
        self.assertIn("show_answers=true", client.urls[0])
        self.assertIn("date_end=2026-10-11", client.urls[0])
        # No column holds the answer itself.
        cols = {r[1] for r in conn.execute("PRAGMA table_info(ie_questions)")}
        self.assertNotIn("answer", cols)
        self.assertNotIn("answer_text", cols)

    def test_weeks_due_newest_first_and_recent_ones_again(self):
        conn = store()
        from src import ie_store
        self.assertEqual(ie_store.due_weeks(conn, "questions", "2026-09-14", TODAY, 14)[:2],
                         ["2026-10-05", "2026-09-28"])
        for w in ("2026-09-14", "2026-09-21", "2026-09-28", "2026-10-05"):
            ie_store.record_week(conn, "questions", w, "read", 1, 1, 0, {}, TODAY)
        # Read weeks drop out, except those ending within the re-read window
        # (the week of 21 September ends on the 27th, twelve days back).
        self.assertEqual(ie_store.due_weeks(conn, "questions", "2026-09-14", TODAY, 14),
                         ["2026-10-05", "2026-09-28", "2026-09-21"])
        ie_store.record_week(conn, "questions", "2026-09-14", "partial", 1, 1, 0, {}, TODAY)
        self.assertIn("2026-09-14", ie_store.due_weeks(conn, "questions", "2026-09-14", TODAY, 14))


# --- debates --------------------------------------------------------------------

class DebateTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        self.bills = ied.Bills(self.conn, TAX, WL, watch={"2026/76": ([7], "SLAPP")})

    def speeches(self):
        return [sp for rec in DEBATES["results"] for sp in ied.speeches_in(rec)]

    def test_labels_are_struck_and_offices_kept_as_role(self):
        sp = {(s["section"], s["speaker"]): s for s in self.speeches()}
        taoiseach = sp[("dbsect_11", "Micheál Martin")]
        self.assertEqual(taoiseach["role"], "The Taoiseach")
        self.assertFalse(taoiseach["text"].startswith("The Taoiseach"))
        brophy = sp[("dbsect_12", "Colm Brophy")]
        self.assertIn("(Deputy Colm Brophy)", brophy["role"])
        self.assertFalse(brophy["text"].startswith("Minister of State"))
        sheehan = sp[("dbsect_11", "Conor Sheehan")]
        self.assertIsNone(sheehan["role"])
        self.assertFalse(sheehan["text"].startswith("Deputy"))

    def test_one_row_per_member_per_section_and_members_only(self):
        rows = self.speeches()
        keys = [(s["record_uri"], s["section"], s["member_code"]) for s in rows]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertTrue(all(s["member_code"] for s in rows))
        cmte = [s for s in rows if s["chamber"] == "committee"]
        self.assertTrue(cmte and all(s["committee"] == "Joint Committee on Health" for s in cmte))

    def test_oral_pq_sections_are_skipped(self):
        rec = copy.deepcopy(DEBATES["results"][0])
        for s in rec["debateRecord"]["debateSections"]:
            s["debateSection"]["debateType"] = "question"
        self.assertEqual(list(ied.speeches_in(rec)), [])

    def test_own_words_match_and_migration_alone_is_not_stored(self):
        conn, client = self.conn, FakeClient()
        weeks, total, ours, gaps = ied.pull(conn, client, TODAY, since="2026-10-05", tax=TAX,
                                            log=lambda *a: None)
        self.assertEqual(gaps, 0)
        rows = conn.execute("SELECT * FROM ie_speeches").fetchall()
        self.assertEqual(len(rows), ours)
        self.assertTrue(all(r["areas_from"] == "own" for r in rows))
        sections = {r["section_title"] for r in rows}
        self.assertNotIn("Migration and Citizenship: Statements", sections)
        nolan = next(r for r in rows if r["speaker"] == "Carol Nolan")
        self.assertEqual(json.loads(nolan["areas"]), [1])
        self.assertLessEqual(len(nolan["excerpt"]), ied.EXCERPT)
        self.assertEqual(nolan["url"],
                         "https://www.oireachtas.ie/en/debates/debate/joint_committee_on_health/2026-09-30/2/")
        w = {r["feed"]: r for r in conn.execute("SELECT * FROM ie_windows")}
        self.assertEqual(set(w), {"debates-house", "debates-committee", "testimony-committee"})
        self.assertEqual(w["debates-house"]["items"] + w["debates-committee"]["items"], total)

    def _sp(self, text, words=None, bill_key=None, title="Some Bill 2026: Second Stage"):
        return {"text": text, "words": words if words is not None else len(text.split()),
                "bill_key": bill_key, "title": title}

    def test_a_bill_lends_only_its_short_title_and_only_to_a_long_speech(self):
        self.conn.execute("INSERT INTO ie_bills (bill_key, year, number, title, long_title) VALUES "
                          "('2026/47', 2026, 47, 'Health (Abolition of Three Day Wait Rule) "
                          "(Amendment) Bill 2026 abortion', 'An Act')")
        self.conn.execute("INSERT INTO ie_bills (bill_key, year, number, title, long_title) VALUES "
                          "('2024/66', 2024, 66, 'Mental Health Bill 2024', "
                          "'to provide for parental consent')")
        long_ = "We must fund the services properly and on time. " * 20
        own, areas, source, *_ = ied.classify_speech(TAX, WL, self._sp(long_, bill_key="2026/47"),
                                                     self.bills)
        self.assertEqual((own, source), ([], "bill"))
        self.assertIn(1, areas)
        # Too short to stand on the bill.
        self.assertEqual(ied.classify_speech(TAX, WL, self._sp("Is that agreed?", bill_key="2026/47"),
                                             self.bills)[2], None)
        # The long title never lends: the Mental Health Bill lesson.
        self.assertEqual(ied.classify_speech(TAX, WL, self._sp(long_, bill_key="2024/66"),
                                             self.bills)[2], None)

    def test_the_watchlist_lends_by_key_and_a_motion_by_its_heading(self):
        long_ = "We must fund the services properly and on time. " * 20
        cls = ied.classify_speech(TAX, WL, self._sp(long_, bill_key="2026/76"), self.bills)
        self.assertEqual((cls[1], cls[2]), ([7], "watch"))
        cls = ied.classify_speech(TAX, WL, self._sp(long_, title="Abortion Services: Motion"),
                                  self.bills)
        self.assertEqual(cls[2], "heading")
        self.assertIn(1, cls[1])

    def test_a_long_excerpt_is_cut_around_the_term(self):
        text = "word " * 200 + "the abortion law matters " + "more " * 200
        e = ied.around(text, ["abortion"])
        self.assertIn("abortion", e)
        self.assertLessEqual(len(e), ied.EXCERPT)

    def test_own_words_win_over_anything_lent(self):
        cls = ied.classify_speech(TAX, WL, self._sp("The abortion figures are rising.",
                                                    bill_key="2026/76"), self.bills)
        self.assertEqual((cls[0], cls[2]), ([1], "own"))

    def test_the_section_bill_joins_by_id(self):
        self.conn.execute("INSERT INTO ie_bill_debates (debate_uri, debate_section, bill_key) "
                          "VALUES ('u', 'dbsect_3', '2026/10')")
        self.assertEqual(self.bills.key("u", "dbsect_3", None), "2026/10")
        self.assertEqual(self.bills.key("u", "dbsect_4", "2026/34"), "2026/34")
        self.assertIsNone(self.bills.key("u", "dbsect_5", None))
        self.assertEqual(ied.bill_key_from_uri("https://data.oireachtas.ie/ie/oireachtas/bill/2026/34"),
                         "2026/34")


# --- committee witnesses (internal only, 28 October 2026) -----------------------

class WitnessTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()

    def witnesses(self):
        return [w for rec in DEBATES["results"] for w in ied.testimony_in(rec)]

    def test_witnesses_are_the_unnamed_speakers_of_a_committee_only(self):
        rows = self.witnesses()
        self.assertEqual({w["witness"] for w in rows},
                         {"Dr. Andrew O'Regan", "Dr. Kirsten Fuller", "Mr. Simon Fahey",
                          "Ms Denise McCarthy"})
        self.assertTrue(all(w["committee"] == "Joint Committee on Health" for w in rows))
        oregan = next(w for w in rows if w["witness"] == "Dr. Andrew O'Regan")
        self.assertFalse(oregan["text"].startswith("Dr."))     # the label is struck
        self.assertGreater(oregan["turns"], 10)                 # one row per witness per section
        # The Dáil's record has no witnesses.
        house = [r for r in DEBATES["results"] if r["debateRecord"]["house"].get("chamberType") != "committee"]
        self.assertEqual([w for r in house for w in ied.testimony_in(r)], [])

    def test_the_clerk_and_collective_labels_are_not_witnesses(self):
        for label in ("Clerk to the Committee", "An Cathaoirleach", "Members", "A Member",
                      "Interpreter"):
            self.assertTrue(ied.NOT_A_WITNESS.match(label), label)
        self.assertIsNone(ied.NOT_A_WITNESS.match("Dr. Andrew O'Regan"))
        self.assertIsNone(ied.NOT_A_WITNESS.match("Ms Membership Smith"))

    def test_pull_stores_witnesses_on_our_ground_and_never_as_members(self):
        conn = self.conn
        ied.pull(conn, FakeClient(), TODAY, since="2026-10-05", tax=TAX, log=lambda *a: None)
        rows = conn.execute("SELECT * FROM ie_testimony").fetchall()
        self.assertEqual({r["witness"] for r in rows}, {"Dr. Andrew O'Regan", "Dr. Kirsten Fuller"})
        for r in rows:
            self.assertEqual(json.loads(r["areas"]), [1])
            self.assertEqual(r["areas_from"], "own")
            self.assertLessEqual(len(r["excerpt"]), ied.EXCERPT)
            self.assertEqual(r["url"], "https://www.oireachtas.ie/en/debates/debate/"
                                       "joint_committee_on_health/2026-09-30/2/")
        speakers = {r["speaker"] for r in conn.execute("SELECT speaker FROM ie_speeches")}
        self.assertFalse(speakers & {"Dr. Andrew O'Regan", "Dr. Kirsten Fuller"})
        self.assertFalse(conn.execute("SELECT COUNT(*) FROM ie_speeches WHERE member_code IS NULL").fetchone()[0])
        w = conn.execute("SELECT * FROM ie_windows WHERE feed='testimony-committee'").fetchone()
        self.assertEqual((w["status"], w["items"], w["ours"]), ("read", 4, 2))
        # Read again: stored once.
        ied.pull(conn, FakeClient(), TODAY, since="2026-10-05", tax=TAX, log=lambda *a: None)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM ie_testimony").fetchone()[0], 2)

    def test_committee_weeks_read_before_witnesses_are_read_again_for_them(self):
        conn = self.conn
        ie_store = ied.ie_store
        for week in ("2026-09-21", "2026-09-28"):
            for feed, _kind in ied.KINDS:     # not the witnesses' feed
                ie_store.record_week(conn, feed, week, "read", 1, 1, 0, {}, "2026-10-01")
        today = "2026-10-30"     # both weeks beyond the re-read fortnight
        # Read for the members' speeches, so not due for them alone ...
        self.assertNotIn("2026-09-21", ie_store.due_weeks(conn, "debates-committee", "2026-09-21",
                                                          today, ied.REREAD_DAYS))
        # ... but due for the witnesses, and one read serves both.
        due = ied.due_weeks(conn, "debates-committee", "committee", "2026-09-21", today)
        self.assertIn("2026-09-21", due)
        self.assertIn("2026-09-28", due)
        self.assertEqual(due, sorted(due, reverse=True))
        self.assertNotIn("2026-09-21", ied.due_weeks(conn, "debates-house", "house", "2026-09-21", today))
        self.assertNotIn("2026-09-21", ied.due_weeks(conn, "debates-committee", "committee",
                                                     "2026-09-21", today, testimony=False))

    def test_witnesses_stay_internal_off_the_edition_and_the_judge(self):
        conn = self.conn
        ied.pull(conn, FakeClient(), TODAY, since="2026-10-05", tax=TAX, log=lambda *a: None)
        conn.execute("UPDATE ie_speeches SET date='2026-10-07'")
        conn.execute("UPDATE ie_testimony SET date='2026-10-07'")
        text = iem.render_edition(conn, TODAY) + iem.render_classic(conn, TODAY) + iem.dm_summary(conn, TODAY)
        self.assertIn("Joint Committee on Health", text)
        self.assertIn("collected for internal use only", text)
        # The witnesses' names and words never appear (a member may name one).
        self.assertNotIn("Kirsten Fuller", text)
        for r in conn.execute("SELECT excerpt FROM ie_testimony"):
            self.assertNotIn(r["excerpt"][:60], text)
        self.assertFalse(any("Regan" in i.id or "Fuller" in i.id or i.id.startswith("ie_testimony")
                             for i in iet.pending(conn)))

    def test_reclassify_reaches_lent_testimony(self):
        conn = self.conn
        conn.execute("INSERT INTO ie_testimony (testimony_key, witness, bill_key, areas, areas_from) "
                     "VALUES ('k', 'Dr. X', '2026/99', '[1]', 'bill')")
        ied.reclassify(conn, tax=TAX, log=lambda *a: None)
        r = conn.execute("SELECT areas, areas_from FROM ie_testimony WHERE testimony_key='k'").fetchone()
        self.assertEqual((r["areas"], r["areas_from"]), ("[]", None))    # no such bill: nothing lent


# --- the week ahead -------------------------------------------------------------

class OldRecordTests(unittest.TestCase):
    """Before 2021 the API lists sections with no utterances inline: the AKN XML fills them."""

    def setUp(self):
        self.old = fixture("debates-2015-03-06-no-text.json.gz")
        with gzip.open(os.path.join(FX, "akn-dail-2015-03-06.xml.gz"), "rb") as fh:
            self.akn = fh.read()

    def client(self):
        akn, fake = self.akn, FakeClient(self.old)
        fake.fetched = []

        def get_bytes(url, feed, slug, archive=True, **kw):
            fake.fetched.append(url)
            assert url.endswith("/2015-03-06/debate/mul@/main.xml"), url
            return akn
        fake.get_bytes = get_bytes
        return fake

    def test_a_record_with_no_text_is_read_from_its_xml(self):
        rec = json.loads(json.dumps(self.old["results"][0]))
        self.assertEqual(list(ied.speeches_in(rec)), [])
        self.assertTrue(ied.fill_texts(self.client(), rec))
        sps = list(ied.speeches_in(rec))
        self.assertEqual(len(sps), 23)
        first = sps[0]
        self.assertEqual((first["member_code"], first["section"], first["house_key"]),
                         ("Seán-Crowe.D.2002-06-06", "dbsect_3", "dail/31"))
        self.assertNotIn("Deputy Seán Crowe", first["text"][:40])
        # A record that already carries its text is left alone.
        self.assertFalse(ied.fill_texts(self.client(), DEBATES["results"][0]))

    def test_weeks_read_empty_before_the_fix_are_due_once_more(self):
        conn = store()
        rs = ied.ie_store.record_week
        rs(conn, "debates-house", "2015-03-02", "read", 7, 0, 0, {}, "2026-11-27")    # empty
        rs(conn, "debates-house", "2015-03-09", "read", 0, 0, 0, {}, "2026-11-27")    # no sitting
        rs(conn, "debates-house", "2015-03-16", "read", 6, 40, 1, {}, "2026-11-27")   # read fine
        today = "2015-04-30"
        due = ied.due_weeks(conn, "debates-house", "house", "2015-03-02", today)
        self.assertIn("2015-03-02", due)
        self.assertNotIn("2015-03-09", due)
        self.assertNotIn("2015-03-16", due)
        client = self.client()
        weeks, total, ours, gaps = ied.pull(conn, client, today, since="2015-03-02",
                                            committees=False, tax=TAX, log=lambda *a: None)
        self.assertGreater(total, 0)
        self.assertEqual(gaps, 0)
        self.assertTrue(client.fetched)
        row = conn.execute("SELECT items, read_at FROM ie_windows WHERE feed='debates-house' "
                           "AND week_of='2015-03-02'").fetchone()
        self.assertEqual(tuple(row), (23, today))
        self.assertNotIn("2015-03-02", ied.due_weeks(conn, "debates-house", "house", "2015-03-02",
                                                     today))


class ScheduleTests(unittest.TestCase):
    def setUp(self):
        self.parsed = ies.parse_page(SCHEDULE)

    def test_days_and_the_recess_note(self):
        dail = self.parsed["dail"]
        self.assertEqual(len(dail["2026-09-29"]["items"]), 10)
        self.assertEqual(dail["2026-10-14"]["items"], [])
        self.assertEqual(dail["2026-10-14"]["note"], "Dáil Éireann resumes on Tuesday, 13 October 2026")

    def test_a_linked_bill_is_keyed_and_a_named_one_stays_text(self):
        seanad = self.parsed["seanad"]["2026-10-14"]["items"]
        media = next(i for i in seanad if "Media Regulation" in i["text"])
        self.assertEqual((media["time"], media["bill_keys"]), ("13:00", ["2026/19"]))
        dail = self.parsed["dail"]["2026-09-29"]["items"]
        ai = next(i for i in dail if "Artificial Intelligence Companion" in i["text"])
        self.assertEqual(ai["bill_keys"], [])
        self.assertEqual(ai["bill_named"],
                         ["Artificial Intelligence Companion Services (Protection of Children) Bill 2026"])

    def test_committee_meetings_carry_their_committee_and_agenda(self):
        cmte = self.parsed["committee"]["2026-10-13"]["items"]
        slapp = next(i for i in cmte if i["bill_keys"] == ["2026/76"])
        self.assertEqual(slapp["committee"], "Select Committee on Justice, Home Affairs and Migration")
        self.assertIn("Committee Stage Consideration", slapp["text"])
        self.assertNotIn("Contact Details", slapp["text"])

    def test_store_replaces_a_days_lines_and_strikes_the_office(self):
        conn = store()
        ies.store(conn, self.parsed, TODAY, tax=TAX)
        row = conn.execute("SELECT * FROM ie_schedule WHERE bill_key='2026/76' AND "
                           "chamber='committee'").fetchone()
        # 'Minister for Justice, Home Affairs and Migration, Department of Justice, ...'
        self.assertNotIn(11, json.loads(row["own_areas"]))
        n = conn.execute("SELECT COUNT(*) FROM ie_schedule").fetchone()[0]
        ies.store(conn, self.parsed, TODAY, tax=TAX)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM ie_schedule").fetchone()[0], n)
        changed = copy.deepcopy(self.parsed)
        changed["seanad"]["2026-10-14"]["items"] = changed["seanad"]["2026-10-14"]["items"][:2]
        ies.store(conn, changed, TODAY, tax=TAX)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM ie_schedule WHERE chamber='seanad' "
                                      "AND date='2026-10-14'").fetchone()[0], 2)
        day = conn.execute("SELECT * FROM ie_schedule_days WHERE chamber='dail' AND "
                           "date='2026-10-14'").fetchone()
        self.assertEqual((day["status"], day["items"]), ("none", 0))


# --- the edition and the judge --------------------------------------------------

def _bill(conn, key, title, areas):
    year, number = key.split("/")
    conn.execute("INSERT INTO ie_bills (bill_key, year, number, title, areas, alive, status) "
                 "VALUES (?,?,?,?,?,1,'Current')", (key, int(year), int(number), title,
                                                     json.dumps(areas)))


class EditionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        conn = store()
        _bill(conn, "2026/19", "Media Regulation Bill 2026", [7])
        _bill(conn, "2026/76", "Strategic Lawsuits against Public Participation Bill 2026", [7])
        ieq.pull(conn, FakeClient(), TODAY, since="2026-10-05", tax=TAX, log=lambda *a: None)
        ied.pull(conn, FakeClient(), TODAY, since="2026-10-05", tax=TAX, log=lambda *a: None)
        # Questions and speeches dated inside the edition's week.
        conn.execute("UPDATE ie_questions SET date='2026-10-06'")
        conn.execute("UPDATE ie_speeches SET date='2026-10-07'")
        ies.store(conn, ies.parse_page(SCHEDULE), TODAY, tax=TAX)
        cls.template = conn

    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.template.backup(self.conn)
        self.conn.row_factory = sqlite3.Row

    def test_questions_show_the_takeaway_and_link_never_the_answer(self):
        text = iem.render_edition(self.conn, TODAY)
        self.assertIn("## Key questions · Questions this week (", text)   # promoted (19 October 2026)
        self.assertIn("of 6 asked", text)
        self.assertIn("https://www.oireachtas.ie/en/debates/question/2026-10-01/413/", text)
        self.assertIn("I have asked the HSE to respond", text)
        self.assertIn("2026-10-06/461/", text)     # extreme pornography: 2,545 characters answered
        full = " ".join(q_rec("2026-10-06/pq_461")["question"]["answerText"].split())
        self.assertGreater(len(full), 2000)
        for start in range(300, 2000, 300):
            self.assertNotIn(full[start:start + 80], text)

    def test_debate_groups_by_section_with_excerpts(self):
        text = iem.render_edition(self.conn, TODAY)
        self.assertIn("## Debate this week (", text)
        self.assertIn("Joint Committee on Health", text)
        self.assertIn("matched on own words", text)
        self.assertIn("**Debate:**", text)

    # The classic Coming up (19 October 2026: the countdown edition drops it
    # for its tables; render_classic keeps it, and the DM keeps its line).
    def test_coming_up_keys_bills_and_says_the_dail_is_not_posted(self):
        text = iem.render_classic(self.conn, TODAY)
        self.assertIn("## Coming up: 2026-10-10 to 2026-10-19", text)
        self.assertIn("No business posted yet for the coming days; it resumes on 2026-10-13", text)
        self.assertIn("[Media Regulation Bill 2026](https://www.oireachtas.ie/en/bills/bill/2026/19/)", text)
        self.assertIn("Select Committee on Justice, Home Affairs and Migration", text)

    def test_a_long_recess_says_so(self):
        self.conn.execute("DELETE FROM ie_schedule")
        self.conn.execute("UPDATE ie_schedule_days SET status='none', note=NULL")
        self.conn.execute("UPDATE ie_schedule_days SET note='Dáil Éireann resumes on Tuesday, "
                          "13 January 2027' WHERE chamber='dail'")
        text = iem.render_classic(self.conn, TODAY)
        self.assertIn("**Dáil.** In recess: it resumes on 2027-01-13.", text)
        self.assertIn("Dáil: in recess to 2027-01-13", iem.dm_summary(self.conn, TODAY))

    def test_no_schedule_says_it_was_not_collected(self):
        conn = store()
        self.assertIn("The week ahead was not collected", iem.render_classic(conn, TODAY))

    def test_no_em_dashes_and_the_dm_carries_the_new_lines(self):
        text = iem.render_edition(self.conn, TODAY)
        self.assertNotIn("—", text)
        dm = iem.dm_summary(self.conn, TODAY)
        self.assertIn("Questions:", dm)
        self.assertIn("*Coming up:*", dm)
        self.assertIn("Media Regulation Bill 2026", dm)

    def test_the_judge_queues_questions_and_own_word_speeches_only(self):
        self.conn.execute("UPDATE ie_speeches SET areas_from='bill' WHERE speaker='Carol Nolan'")
        ids = [i.id for i in iet.pending(self.conn)]
        self.assertIn("ie_questions:2026-10-01/pq_413", ids)
        self.assertTrue(any(i.startswith("ie_speeches:") for i in ids))
        self.assertFalse(any(i.startswith("ie_speeches:") and "Carol-Nolan" in i for i in ids))
        n = iet.apply(self.conn, [type("R", (), {"id": "ie_questions:2026-10-01/pq_413", "score": 2,
                                                  "why_it_matters": "Abortion data."})()])
        self.assertEqual(n, 1)
        self.assertNotIn("ie_questions:2026-10-01/pq_413", [i.id for i in iet.pending(self.conn)])
        self.assertIn("PARLIAMENTARY QUESTION", iet.SYSTEM_PROMPT_IE)


if __name__ == "__main__":
    unittest.main()
