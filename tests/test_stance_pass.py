"""The stance pass for twenty editions (23 October 2026: Chris, "Do whatever
else is possible for parity"; src/stance_pass.py, tools/stance_pass.py): who
is queued, in what order, the queue's round trip, Canada's placement rule in
every 5CA builder, the member profiles' reading of the sheets, and the
Sunday job's wiring. No network, no claude: a store built in memory, queues
filled in by hand."""

import csv
import json
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import country5ca as c5  # noqa: E402
from src import db, stance  # noqa: E402
from src import member_profiles as mp  # noqa: E402
from src import readings5ca as r5  # noqa: E402
from src import stance_pass as sp  # noqa: E402

import ie_5ca  # noqa: E402
import make_eu_5ca  # noqa: E402
import stance_pass as tool  # noqa: E402

TODAY = "2026-10-23"
WORDS = ("Ta ustawa chroni życie dziecka poczętego i wspiera rodziny; będę głosować za nią. ") * 4


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    conn.row_factory = sqlite3.Row
    return conn


def pl_member(conn, key, name, club="PiS"):
    conn.execute("INSERT INTO pl_members (mp_key, term, mp_id, name, club, active) VALUES (?,?,?,?,?,1)",
                 (key, 10, int(key.split("/")[1]), name, club))


def pl_speech(conn, sid, date, speaker, areas=(1,), role="member", person_id=None, text=WORDS):
    conn.execute("INSERT INTO pl_speeches (speech_id, doc_id, date, chamber, debate, speaker, party, role, "
                 "person_id, excerpt, text, areas) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                 (sid, "d", date, "sejm", "Pierwsze czytanie projektu ustawy", speaker, "PiS", role,
                  person_id, text[:120], text, json.dumps(list(areas))))


def us_speech(conn, key, date, bioguide, areas=(1,)):
    conn.execute("INSERT INTO us_record_speeches (speech_key, granule_id, package_id, date, chamber, title, "
                 "bioguide, name, party, excerpt, areas) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                 (key, key, "CREC-" + date, date, "house", "PROTECTING THE UNBORN", bioguide, "Chris Smith", "R",
                  "Every child deserves protection before birth.", json.dumps(list(areas))))


def ie_member(conn, code, name, house="dail"):
    conn.execute("INSERT INTO ie_members (member_code, name, house, party) VALUES (?,?,?,?)",
                 (code, name, house, "Aontu"))


def ie_question(conn, key, date, code, areas=(1,)):
    conn.execute("INSERT INTO ie_questions (question_key, date, member_code, asker, party, heading, question, "
                 "areas) VALUES (?,?,?,?,?,?,?,?)",
                 (key, date, code, "Carol Nolan", "Independent", "Abortion Services",
                  "To ask the Minister for Health the number of terminations under section 12.",
                  json.dumps(list(areas))))


def seeded():
    conn = store()
    pl_member(conn, "10/1", "Anna Nowak")
    pl_member(conn, "10/2", "Jan Kowalski", "KO")
    pl_speech(conn, "66/1#1", "2026-10-09", "Anna Nowak", person_id="10/1")
    pl_speech(conn, "66/1#2", "2026-10-08", "Jan Kowalski")                         # by name
    pl_speech(conn, "66/1#3", "2026-10-09", "Krzysztof Gawkowski",
              role="Wiceprezes Rady Ministrów, Minister Cyfryzacji")                 # government
    pl_speech(conn, "66/1#4", "2026-10-09", "Anna Nowak", areas=(11,), person_id="10/1")  # migration
    pl_speech(conn, "66/1#5", "2026-10-09", "Nobody Known")                          # off the roster
    conn.execute("INSERT INTO pl_questions (question_id, kind, date, title, text, asker, party, areas) "
                 "VALUES (?,?,?,?,?,?,?,?)", ("I 10/1957", "interpellation", "2026-10-01",
                                              "Interpelacja w sprawie aborcji", "", "Anna Nowak", "PiS",
                                              json.dumps([1])))
    conn.execute("INSERT INTO us_members (bioguide, name, party, chamber) VALUES (?,?,?,?)",
                 ("S000522", "Christopher H. Smith", "R", "house"))
    us_speech(conn, "CREC-2026-10-13-pt1-PgH1", "2026-10-13", "S000522")
    ie_member(conn, "Carol-Nolan.D.2016-10-03", "Carol Nolan")
    ie_question(conn, "2026-10-15/pq_1", "2026-10-15", "Carol-Nolan.D.2016-10-03")
    conn.commit()
    return conn


class Items(unittest.TestCase):
    def test_who_is_queued(self):
        conn = seeded()
        got = {it.ref: it for it in sp.items(conn)}
        self.assertEqual(got["pl-speech:66/1#1"].member, "10/1")
        self.assertEqual(got["pl-speech:66/1#2"].member, "10/2")          # matched by name
        self.assertEqual(got["pl-speech:66/1#3"].why_not, "government")
        self.assertIsNone(got["pl-speech:66/1#5"].member)
        self.assertNotIn("pl-speech:66/1#4", got)                         # migration only
        # whitespace in an id becomes '_': one token for the queue reader
        q = got["pl-question:I_10/1957"]
        self.assertTrue(q.title_only)
        self.assertIn("title or summary only", q.evidence.line)
        self.assertEqual(got["us-speech:CREC-2026-10-13-pt1-PgH1"].source.kind, "excerpt")
        self.assertIn("matched passage only", got["us-speech:CREC-2026-10-13-pt1-PgH1"].evidence.line)
        self.assertEqual(got["ie-question:2026-10-15/pq_1"].member, "Carol-Nolan.D.2016-10-03")
        self.assertFalse(got["ie-question:2026-10-15/pq_1"].title_only)

    def test_scored_items_leave_the_pool(self):
        conn = seeded()
        stance.store_scores(conn, [stance.StanceResult("pl-speech:66/1#1", 2, "for")], TODAY,
                            model=sp.SESSION_MODEL)
        self.assertNotIn("pl-speech:66/1#1", {it.ref for it in sp.items(conn)})

    def test_fair_order(self):
        conn = seeded()
        order = [it.ref for it in sp.queue_order(sp.items(conn))]
        self.assertEqual(order, ["pl-speech:66/1#1", "pl-speech:66/1#2",       # whole speeches
                                 "us-speech:CREC-2026-10-13-pt1-PgH1",         # then passages
                                 "ie-question:2026-10-15/pq_1",                # questions with text
                                 "pl-question:I_10/1957"])                     # then titles

    def test_round_robin_across_countries(self):
        conn = seeded()
        for n in range(3):
            pl_speech(conn, "70/1#{0}".format(n), "2026-10-2{0}".format(n), "Anna Nowak", person_id="10/1")
        conn.execute("INSERT INTO hr_members (slug, name, party, mandate) VALUES (?,?,?,?)",
                     ("ackar", "Ačkar, Krešimir", "HDZ", "Aktivan"))
        conn.execute("INSERT INTO hr_speeches (speech_id, date, chamber, speaker, party, role, person_id, "
                     "text, excerpt, areas) VALUES (?,?,?,?,?,?,?,?,?,?)",
                     ("hr1", "2026-09-01", "sabor", "Ačkar, Krešimir", "HDZ", "member", "ackar", WORDS,
                      WORDS[:50], "[1]"))
        order = [it.source.cc for it in sp.queue_order(sp.items(conn))][:3]
        self.assertEqual(sorted(order[:2]), ["hr", "pl"])                 # one each before a second

    def test_words_only_store_queued_for_a_roster_member(self):
        # Uruguay has a words-only 5CA since 25 November 2026: a question by a
        # member on the roster is queued; one by a name not on it is not.
        conn = seeded()
        conn.execute("CREATE TABLE IF NOT EXISTS uy_members (chamber TEXT, name TEXT, party TEXT, "
                     "departamento TEXT, hoja TEXT, genero TEXT, first_seen TEXT, last_seen TEXT)")
        conn.execute("INSERT INTO uy_members (chamber, name, party) VALUES "
                     "('representantes', 'SALLE LORIER, NICOLLE', 'Identidad Soberana')")
        conn.execute("INSERT INTO uy_questions (question_key, chamber, date, autores, tema, areas) "
                     "VALUES (?,?,?,?,?,?)", ("L50/1", "representantes", "2026-10-01", "Fulano", "Aborto", "[1]"))
        conn.execute("INSERT INTO uy_questions (question_key, chamber, date, autores, tema, areas) "
                     "VALUES (?,?,?,?,?,?)", ("L50/2", "representantes", "2026-10-02", "Nicolle Salle",
                                              "Aborto", "[1]"))
        got = sp.pending(conn)
        self.assertEqual(got["latam"]["uy"]["queueable"], 1)
        self.assertEqual(got["latam"]["uy"]["not_queued"], {"not on the roster": 1})
        refs = [it.ref for it in sp.queue_order(sp.items(conn))]
        self.assertIn("uy-question:L50/2", refs)
        self.assertNotIn("uy-question:L50/1", refs)

    def test_panama_bill_by_its_first_proponent_short_name(self):
        conn = seeded()
        conn.execute("CREATE TABLE IF NOT EXISTS pa_members (member_id INTEGER, name TEXT, party TEXT, "
                     "province TEXT, circuit TEXT, substitutes TEXT, slug TEXT, first_seen TEXT, "
                     "last_seen TEXT)")
        conn.execute("CREATE TABLE IF NOT EXISTS pa_bills (ficha TEXT, term TEXT, proyecto TEXT, "
                     "anteproyecto TEXT, presented TEXT, title TEXT, stage TEXT, proponent TEXT, "
                     "has_document INTEGER, doc_url TEXT, stage_seen TEXT, stages_read TEXT, areas TEXT, "
                     "matched_terms TEXT, tier INTEGER, first_seen TEXT, last_seen TEXT)")
        conn.execute("INSERT INTO pa_members (member_id, name, party) VALUES (7, 'YARELIS RODRÍGUEZ', 'X')")
        conn.execute("INSERT INTO pa_bills (ficha, term, presented, title, proponent, areas, first_seen, "
                     "last_seen) VALUES ('101', '2024-2029', '2026-09-01', 'LEY SOBRE LA FAMILIA', "
                     "'H.D YARELIS ANAYANSI RODRÍGUEZ BATISTA, H.D OTRO NOMBRE', '[9]', '2026-09-01', "
                     "'2026-09-01')")
        items = {it.ref: it for it in sp.items(conn)}
        self.assertEqual(items["pa-bill:101"].member, "7")


class WordsOnlySheets(unittest.TestCase):
    """Uruguay's sheet (src/country5ca.WORDS_ONLY): no division at all, the
    member placed by a reading of her own question, labelled a draft."""

    def test_uruguay_sheet_from_a_question_reading(self):
        from src import country5ca as c5
        conn = seeded()
        conn.execute("INSERT INTO uy_members (chamber, name, party, first_seen, last_seen) VALUES "
                     "('representantes', 'SALLE LORIER, NICOLLE', 'Identidad Soberana', '2026-11-22', "
                     "'2026-11-22')")
        conn.execute("INSERT INTO uy_questions (question_key, chamber, date, autores, tema, areas) "
                     "VALUES (?,?,?,?,?,?)", ("L50/2", "representantes", "2026-10-02", "Nicolle Salle",
                                              "Protección de la vida desde la concepción", "[1]"))
        conn.execute("INSERT INTO stance (ref, stance, why, model, scored_at) VALUES "
                     "('uy-question:L50/2', 2, 'Defends the unborn child.', 'claude-code-session', "
                     "'2026-11-25')")
        with tempfile.TemporaryDirectory() as d:
            sheets = [s for s in c5.publishable_sheets(conn, "uy", config_dir=d, today=TODAY)
                      if s["rows"]]
        self.assertEqual([(s["chamber"], s["area"]) for s in sheets], [("representantes", 1)])
        row = next(r for r in sheets[0]["rows"] if "SALLE" in r["decision_maker"].upper())
        self.assertNotEqual(row["column"], "0")
        self.assertTrue(row["speech_reading"])


class Queue(unittest.TestCase):
    def test_round_trip(self):
        conn = seeded()
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "queue.md")
            self.assertEqual(tool.queue_out(conn, path, TODAY, 2, log=lambda *a: None), 2)
            text = open(path, encoding="utf-8").read()
            self.assertIn(sp.QUEUE_MARKER, text)
            self.assertIn("parliamentary monitors outside the UK", text)
            blocks = text.split("STANCE: \nWHY: ")
            self.assertEqual(len(blocks), 3)
            text = blocks[0] + "STANCE: 2\nWHY: Backs the bill protecting the unborn child." + \
                blocks[1] + "STANCE: -3\nWHY: out of range." + blocks[2]
            text += "\n### item: pl-speech:66/1#3\n- kind: speech\nSTANCE: 1\nWHY: a minister.\n"
            open(path, "w", encoding="utf-8").write(text)
            logs = []
            self.assertEqual(tool.queue_in(conn, path, TODAY, log=logs.append), 1)
        got = conn.execute("SELECT stance, model FROM stance WHERE ref='pl-speech:66/1#1'").fetchone()
        self.assertEqual(tuple(got), (2, "claude-code-session"))
        self.assertTrue(any("66/1#3" in line and "not an unscored" in line for line in logs))
        self.assertTrue(any("1 item(s) scored" in line for line in logs))

    def test_foreign_queue_refused(self):
        conn = seeded()
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "queue.md")
            open(path, "w").write("# something else\n\n### item: pl-speech:66/1#1\nSTANCE: 2\nWHY: x\n")
            self.assertIsNone(tool.queue_in(conn, path, TODAY, log=lambda *a: None))

    def test_pending_and_judge_days(self):
        conn = seeded()
        logs = []
        total = tool.pending_report(conn, per_day=2, workers=3, log=logs.append)
        self.assertEqual(total, 5)
        self.assertTrue(any("at 2 a day: 3 judge-day(s); with 3 workers (6 a day): 1" in line
                            for line in logs))

    def test_free_only(self):
        for path in ("src/stance_pass.py", "tools/stance_pass.py"):
            body = open(os.path.join(ROOT, path), encoding="utf-8").read()
            for word in ("paid_ai", "anthropic_api_key", "classify_batch", "import anthropic"):
                self.assertNotIn(word, body, path)


def vote(s, date="2026-09-01", kind="vote"):
    return (s, date, "{0} VOTE".format(date), kind)


def read(s, date="2026-10-01", kind="speech"):
    return (s, date, "{0} SPEECH [stance pass]".format(date), kind)


W = {"vote": 5, "derived": 4, r5.AUTO_KIND: 1}


def row(scored, reads, cap=None):
    return sp.finish_row("p", ["x"], scored, W, "A Member", "P", None, True, cap_note=cap,
                         today=TODAY, read=reads)


class Placement(unittest.TestCase):
    def test_no_readings_is_unchanged(self):
        scored = [vote(2), vote(-1, "2026-08-01", r5.AUTO_KIND)]
        a = row(scored, [])
        b = r5.finish_row("p", ["x"], scored, W, "A Member", "P", None, True, today=TODAY)
        a.pop("speech_reading")
        self.assertEqual(a, b)

    def test_signed_vote_wins_and_flags(self):
        got = row([vote(-2)], [read(2)])
        self.assertEqual(got["column"], "--")
        self.assertTrue(got["conflict"])
        self.assertNotIn("SPEECH READING", got["decision_maker"])

    def test_reading_over_automatic(self):
        got = row([vote(-1, kind=r5.AUTO_KIND)], [read(2)])
        self.assertEqual(got["column"], "++")
        self.assertTrue(got["decision_maker"].endswith("[SPEECH READING]"))
        self.assertIn("automatic, not signed off", got["based_on"])
        self.assertTrue(got["conflict"])

    def test_neutral_speech(self):
        got = row([], [read(0)])
        self.assertEqual((got["column"], got["confidence"]), ("0", "neutral (spoke, no stance)"))
        self.assertTrue(got["speech_reading"])
        # ...but never over an automatic verdict, nor from a question
        self.assertFalse(row([vote(1, kind=r5.AUTO_KIND)], [read(0)])["speech_reading"])
        self.assertFalse(row([], [read(0, kind="question")])["speech_reading"])

    def test_whole_speech_outranks_passage(self):
        got = row([], [read(-1, "2026-10-01"), read(2, "2026-10-05", "excerpt")])
        self.assertEqual(got["column"], "-")
        self.assertTrue(got["conflict"])

    def test_side_needs_two_more_events(self):
        got = row([], [read(1, "2026-10-01"), read(1, "2026-10-02"), read(-2, "2026-10-03")])
        self.assertEqual(got["column"], "--")                 # the latest, two against one is not +2
        got = row([], [read(1, "2026-10-01"), read(1, "2026-10-02"), read(1, "2026-10-04"),
                       read(-2, "2026-10-03")])
        self.assertEqual(got["column"], "+")

    def test_cap(self):
        got = row([], [read(2)], cap="CAPPED at +: missed it")
        self.assertEqual((got["column"], got["capped"]), ("+", True))


class Builders(unittest.TestCase):
    def test_new_country_sheet(self):
        conn = seeded()
        stance.store_scores(conn, [stance.StanceResult("pl-speech:66/1#1", 2, "for"),
                                   stance.StanceResult("pl-speech:66/1#2", -1, "against")], TODAY,
                            model=sp.SESSION_MODEL)
        with tempfile.TemporaryDirectory() as d:
            sheets = list(c5.publishable_sheets(conn, "pl", config_dir=d, today=TODAY))
            got = [s for s in sheets if s["rows"]]
            self.assertEqual([(s["chamber"], s["area"]) for s in got], [("sejm", 1)])
            rows = {r["person_id"]: r for r in got[0]["rows"]}
            self.assertEqual(rows["10/1"]["column"], "++")
            self.assertEqual(rows["10/2"]["column"], "-")
            self.assertTrue(rows["10/1"]["decision_maker"].endswith("[SPEECH READING]"))
            written = c5.run_sheets(conn, "pl", config_dir=d, out_dir=d, today=TODAY, log=lambda *a: None)
            self.assertEqual(len(written), 1)
            body = open(written[0], encoding="utf-8").read()
            self.assertIn(sp.READ_NOTE, body)
            # the member profiles read the sheet back
            ros = mp.roster(conn, mp.SPECS["pl"])
            out, meta = mp.SPECS["pl"].placement(conn, ros, sheet_dir=d)
            self.assertEqual(meta["speech"], 2)
            area = out["10/1"]["areas"][0]
            self.assertEqual((area["column"], area["speech"], area["chamber"]), ("++", True, "Sejm"))
            lines = mp.render_placements(meta, out["10/1"])
            self.assertIn("SPEECH READING", lines[0])

    def test_no_reading_no_new_sheet(self):
        conn = seeded()
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual([s for s in c5.publishable_sheets(conn, "pl", config_dir=d) if s["rows"]], [])

    def test_ie_sheet(self):
        conn = seeded()
        stance.store_scores(conn, [stance.StanceResult("ie-question:2026-10-15/pq_1", -1, "against")],
                            TODAY, model=sp.SESSION_MODEL)
        rows, _divs, _latest = ie_5ca.build_rows(conn, 1, "dail", {}, {}, today=TODAY)
        got = {r["person_id"]: r for r in rows}["Carol-Nolan.D.2016-10-03"]
        self.assertEqual(got["column"], "-")
        self.assertIn("a question reading", got["based_on"])

    def test_eu_grid(self):
        conn = seeded()
        conn.execute("INSERT INTO eu_meps (person_id, name, first_seen, last_seen) "
                     "VALUES ('197711', 'Margarita de la Pisa', ?, ?)", (TODAY, TODAY))
        conn.execute("INSERT INTO eu_speeches (speech_id, person_id, date, debate, excerpt, areas, first_seen, "
                     "last_seen) VALUES ('s1', '197711', '2026-10-08', 'Abortion in the EU Charter (debate)', "
                     "'Every human life deserves protection.', '[1]', ?, ?)", (TODAY, TODAY))
        stance.store_scores(conn, [stance.StanceResult("eu-speech:s1", 2, "for")], TODAY,
                            model=sp.SESSION_MODEL)
        reads = sp.member_reads(conn, "eu", 1)
        rows = make_eu_5ca.placements(conn, [], [], reads)
        got = [r for r in rows if r["name"].startswith("Margarita")][0]
        self.assertEqual(got["column"], "++")
        self.assertTrue(got["name"].endswith("[SPEECH READING]"))
        self.assertTrue(got["comments"].startswith("SPEECH READING"))


class Job(unittest.TestCase):
    def test_sunday_job_runs_it_on_its_own_cap(self):
        body = open(os.path.join(ROOT, "jobs", "editions-session-judge.sh"), encoding="utf-8").read()
        self.assertIn('bash tools/session_judge.sh tools/stance_pass.py "${STANCE_PASS_MAX:-100}" 20', body)
        i = body.index("tools/stance_pass.py \"${STANCE_PASS_MAX")
        self.assertIn("uk_stance_judge as s; print(s.STANCE_PROMPT)", body[i - 300:i])
        # inside the judge branch, after Canada's pass
        self.assertGreater(i, body.index("tools/ca_stance.py"))
        self.assertLess(i, body.index('if [ -z "$gap" ]; then'))

    def test_refs_do_not_collide(self):
        prefixes = [s.prefix for s in sp.SOURCES]
        for p in prefixes:
            self.assertFalse(p.startswith(("ca-", "de-", "hansard", "pq:", "edm:", "div:")), p)
        self.assertEqual(sorted({s.edition for s in sp.SOURCES} | {"mx", "es", "it", "ar"}),
                         sorted(sp.EDITIONS))


if __name__ == "__main__":
    unittest.main()


class CoSignerTests(unittest.TestCase):
    """13 November 2026: an asker printed with co-signers matched nobody."""

    def test_the_first_named_member_is_the_asker(self):
        from src.stance_pass import _first_asker
        self.assertEqual(_first_asker("Alicja Łepkowska-Gołaś and 3 other(s)"), "Alicja Łepkowska-Gołaś")
        self.assertEqual(_first_asker("Blanco Y Otros"), "Blanco")
        self.assertEqual(_first_asker("Ana Silva e outros"), "Ana Silva")
        self.assertEqual(_first_asker("Jim and Bob"), "Jim and Bob")
        self.assertIsNone(_first_asker(None))
