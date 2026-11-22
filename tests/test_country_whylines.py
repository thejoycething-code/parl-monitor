"""The country editions' why-lines (src/country_whylines.py,
tools/country_whylines.py; 19 October 2026): the strict reading of a filled
queue, the rules a line must pass, and the editions showing a line when
present and nothing when absent. Small stores built here; no network, no
model call."""
import json
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tests"))

from src import country_whylines as cw  # noqa: E402
from src import countdown as cd  # noqa: E402
from src import edition_judge as ej  # noqa: E402

import test_country_countdown as tcc  # noqa: E402
import country_whylines as tool  # noqa: E402

SOURCE = "Stemmingen over de Wet abortus is zorg, 2026-10-20, Tweede Kamer, 36390"


class CheckLine(unittest.TestCase):
    def ok(self, kind, line, source=SOURCE):
        self.assertIsNone(cw.check_line(kind, line, source), line)

    def refused(self, kind, line, why, source=SOURCE):
        got = cw.check_line(kind, line, source)
        self.assertIsNotNone(got, line)
        self.assertIn(why, got)

    def test_a_plain_row_line_passes(self):
        self.ok("row", "Tweede Kamer votes on the bill making abortion part of ordinary health care, "
                       "the final step in the lower house.")

    def test_sentence_counts(self):
        self.refused("row", "The Kamer votes on it. It matters.", "sentence")
        self.refused("question", "Asked the minister about abortion care.", "sentence")
        self.ok("question", "Dr. Bikker asked the minister about abortion care; no answer is recorded. "
                            "It tests how the bill would be applied.")
        self.ok("question", "D.T. Boomsma asked the state secretary about teaching material; no answer "
                            "is recorded. It concerns what primary school pupils are taught.")

    def test_house_style(self):
        self.refused("row", "The Kamer votes — finally — on the bill.", "em dash")
        self.refused("row", "The Kamer votes on *the* bill.", "markdown")
        self.refused("row", "The Kamer votes on the bill we oppose.", "first person")
        self.refused("row", "The Kamer votes on the bill CitizenGO opposes.", "first person")
        self.refused("row", "The Kamer votes on a shocking bill.", "advocacy")
        self.refused("row", "The Kamer votes on the so-called care bill.", "advocacy")
        self.refused("row", "The Kamer votes on the bill to legalize abortion care.", "American")
        self.refused("row", "De Kamer stemt over de wet.", "not English")
        self.refused("row", "The Kamer votes on the bill", "full stop")
        self.ok("speech", "A Radical deputy argued the bill goes beyond the US model.")
        self.refused("speech", "A radical deputy argued for the bill.", "advocacy")

    def test_australian_records_british_lines(self):
        src = "Australia, Senate. The Minister for Communications on the digital duty of care program."
        self.ok("speech", "Bell asked why Labor will not change the online safety programme.", src)
        self.refused("speech", "Bell asked about the labor market rules.", "American", src)
        self.refused("speech", "Bell asked about the colour of the bill's program.", "American",
                     "Australia, Senate. The digital duty of care bill.")
        self.ok("speech", "Bell asked about the digital duty of care program.", src)   # the record's own word

    def test_never_a_number_the_record_does_not_hold(self):
        self.ok("row", "The Kamer votes on bill 36390 on 20 October 2026.")
        self.refused("row", "The Kamer votes on a bill 120 doctors oppose.", "120")
        self.refused("row", "The Kamer votes on the bill first tabled in 2019.", "2019")
        self.ok("row", "The Kamer votes on the bill in two parts.")      # one-digit words and numbers pass

    def test_limits(self):
        self.refused("speech", " ".join(["word"] * 31) + ".", "words")
        self.refused("row", ("x" * 301) + ".", "characters")


class Queue(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, "queue.md")

    def items(self):
        f = [("title", SOURCE)]
        return [tool.Candidate(id="nl:agenda:p1", cc="nl", kind="row", section="week", date="2026-10-20",
                               facts=f, sha="a"),
                tool.Candidate(id="nl:agenda:p2", cc="nl", kind="row", section="week", date="2026-10-21",
                               facts=f, sha="b"),
                tool.Candidate(id="nl:speech:s1", cc="nl", kind="speech", section="speech",
                               date="2026-10-14", facts=f, sha="c")]

    def fill(self, mapping, extra=""):
        text = cw.queue_text("2026-10-19", self.items())
        out, cur = [], None
        for ln in text.split("\n"):
            if ln.startswith("### item: "):
                cur = ln.split(": ", 1)[1]
            if ln.startswith("LINE:") and cur in mapping:
                ln = "LINE: " + mapping[cur]
            out.append(ln)
        with open(self.path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(out) + extra)

    def test_strict_item_by_item(self):
        self.fill({"nl:agenda:p1": "The Kamer votes on the abortion care bill.",
                   "nl:speech:s1": "UNCLEAR"},
                  extra="\n### item: nl:agenda:p1\nLINE: Again.\n### item: nl:agenda:zz\nLINE: Stray item.\n")
        answers, refused, blank = cw.read_queue(self.path)
        self.assertIn(("nl:agenda:p1", "the id appears twice"), refused)
        self.assertEqual(blank, ["nl:agenda:p2"])
        pending = {c.id: c for c in self.items()}
        good, more = cw.vet(answers, pending)
        self.assertEqual([g[0] for g in good], ["nl:speech:s1"])
        self.assertEqual(good[0][3], "")                     # UNCLEAR stores an empty line
        self.assertIn(("nl:agenda:zz", "not a pending country why-line item"), more)

    def test_a_file_without_the_marker_is_refused_whole(self):
        with open(self.path, "w") as fh:
            fh.write("# something else\n### item: nl:agenda:p1\nLINE: The Kamer votes.\n")
        self.assertIsNone(cw.read_queue(self.path))

    def test_the_header_names_no_paid_route(self):
        text = cw.queue_text("2026-10-19", self.items())
        self.assertIn(cw.QUEUE_MARKER, text.split("\n")[:5])
        self.assertEqual(text.count("\n### item: "), 3)
        for word in ("ANTHROPIC_API_KEY", "paid_ai"):
            self.assertNotIn(word, text)
        self.assertNotIn("paid_ai", open(tool.__file__).read().split('"""', 2)[2])


class Store(unittest.TestCase):
    def test_absent_table_reads_as_nothing(self):
        conn = sqlite3.connect(":memory:")
        self.assertEqual(cw.load(conn), {})
        self.assertEqual(cw.stored(conn), {})
        self.assertEqual(cw.written_on(conn, "2026-10-19"), set())

    def test_save_load_unclear_and_question_line(self):
        conn = sqlite3.connect(":memory:")
        cw.save(conn, [("nl:agenda:p1", "nl", "row", "A line.", "s1"),
                       ("nl:agenda:p2", "nl", "row", "", "s2"),
                       ("nl:question:Q1", "nl", "question", "Asked. Matters.", "s3"),
                       ("nl:pq:Q2", "nl", "pq", "Asked and answered. Matters.", "s4")], "2026-10-19")
        self.assertEqual(cw.load(conn, "nl"), {"nl:agenda:p1": "A line.", "nl:question:Q1": "Asked. Matters.",
                                               "nl:pq:Q2": "Asked and answered. Matters."})
        self.assertEqual(cw.stored(conn)["nl:agenda:p2"], "s2")
        self.assertEqual(cw.written_on(conn, "2026-10-19"), {"nl"})
        lines = cw.load(conn, "nl")
        self.assertEqual(cw.question_line(lines, "nl", ["Q1"]), "Asked. Matters.")
        self.assertEqual(cw.question_line(lines, "nl", ["Q1", "Q2"]), "Asked and answered. Matters.")
        self.assertIsNone(cw.question_line(lines, "nl", ["Q9"]))


class Editions(tcc.Base):
    """The countdown edition shows a line when present and nothing when absent."""

    def write(self, item, kind, line):
        cw.save(self.conn, [(item, "nl", kind, line, "x")], tcc.TODAY)

    def test_absent_the_edition_is_unchanged(self):
        before = self.render()
        cw.ensure(self.conn)                                     # an empty table changes nothing
        self.assertEqual(self.render(), before)

    def test_a_row_line_replaces_the_judges_and_the_watch_note(self):
        tcc.score(self.conn, "p2", 2, "Scoring judge's line.")
        self.write("nl:agenda:p2", "row", "The Kamer debates euthanasia for psychiatric suffering.")
        self.write("nl:agenda:p3", "row", "A committee considers the surrogacy bill.")
        text = self.render().split("## Reference")[0]
        self.assertIn("*The Kamer debates euthanasia for psychiatric suffering.*", text)
        self.assertNotIn("Scoring judge's line", text)
        self.assertIn("*A committee considers the surrogacy bill.*", text)
        self.assertNotIn("*Watched: Wet kind", text)

    def test_an_unclear_line_shows_nothing(self):
        self.write("nl:agenda:p3", "row", "")
        self.assertIn("*Watched: Wet kind", self.render())

    def test_low_scored_rows_still_show_no_line(self):
        tcc.score(self.conn, "p5", 1)
        self.write("nl:agenda:p5", "row", "A round table on youth gender care.")
        self.assertNotIn("A round table on youth gender care", self.render())

    def test_big_date_why_it_matters_and_vote_context_both_show(self):
        tcc.score(self.conn, "p2", 3, "Scoring judge's line.")
        tcc.score(self.conn, "p3", 3)
        self.write("nl:agenda:p2", "row", "The Kamer debates euthanasia for psychiatric suffering.")
        self.write("nl:agenda:p3", "row", "A committee considers the surrogacy bill.")
        big = self.render().split("## Big dates")[1].split("## This week")[0]
        self.assertIn("> *Why it matters:* The Kamer debates euthanasia for psychiatric suffering.", big)
        self.assertNotIn("*Context:* The Kamer", big)            # a why-line is never a Context
        self.assertIn("*Context:* the last recorded vote on this was on 30 September", big)
        self.assertIn("> *Why it matters:* A committee considers the surrogacy bill.", big)

    def test_key_question_line(self):
        self.conn.execute("INSERT INTO nl_questions (question_id, kind, date, title, asker, addressee, areas, "
                          "tier) VALUES ('Q1','written','2026-10-12','Vragen over abortuszorg','Bikker',"
                          "'minister van VWS','[1]',1)")
        before = self.render().split("## Key questions")[1].split("## Reference")[0]
        self.assertIn("to minister van VWS", before)
        self.write("nl:question:Q1", "question", "Bikker asked the health minister about abortion care. "
                                                 "It tests how the new law is applied.")
        kq = self.render().split("## Key questions")[1].split("## Reference")[0]
        self.assertIn("| Bikker asked the health minister about abortion care. It tests how the new law "
                      "is applied. |", kq)

    def test_the_uk_big_dates_render_as_before(self):
        row = cd.Row(date="2026-10-22", where="LORDS", title="A debate", big=True, context="the last vote.")
        self.assertNotIn("Why it matters", cd.render_big_dates([row]))


class Candidates(tcc.Base):
    def test_rows_offered_once_and_again_when_the_text_changes(self):
        from src import country_edition as ce
        orig = ce.adapter
        ce.adapter = lambda cc: tcc.country()
        try:
            got = tool.country_rows(self.conn, "nl", tcc.TODAY, None)
        finally:
            ce.adapter = orig
        ids = [c.id for c in got]
        self.assertIn("nl:agenda:p1", ids)
        self.assertNotIn("nl:agenda:p8", ids)                   # not on our ground: no row
        c = next(c for c in got if c.id == "nl:agenda:p1")
        self.assertEqual(c.kind, "row")
        self.assertIn("Stemmingen over de Wet abortus is zorg", " ".join(v for _l, v in c.facts if v))
        cw.save(self.conn, [(c.id, "nl", "row", "A line.", c.sha)], tcc.TODAY)
        self.assertEqual(cw.stored(self.conn)[c.id], c.sha)
        self.assertEqual(ej.item_id({"cc": "nl", "kind": "agenda", "key": "p1"}), c.id)


# --- Australia (20 October 2026) -------------------------------------------------

class Australia(unittest.TestCase):
    """Australia's rows, speeches and (no) key questions in the queue, and its
    lines in the tracker's debates, the edition's Debate section and the
    countdown rows: shown when present, nothing when absent."""

    def setUp(self):
        import test_au_eu_ground as gr
        self.gr = gr
        self.conn = gr.au_store()

    def au_point(self, item_id, date, title, kind="disallowance", areas=(5,)):
        self.conn.execute(
            "INSERT INTO country_agenda (cc, item_id, date, body, kind, title, refs, bill_keys, url, status, "
            "own_areas, areas, matched_terms, tier, watch_keys, first_seen, last_seen) "
            "VALUES ('au',?,?,'Senate',?,?,'[]','[]',?,NULL,?,?,'[]',1,'[]',?,?)",
            (item_id, date, kind, title, "https://www.legislation.gov.au/" + item_id,
             json.dumps(list(areas)), json.dumps(list(areas)), "2026-10-19", "2026-10-19"))
        self.conn.execute("INSERT OR REPLACE INTO country_agenda_runs (cc, run_date, items, on_ground) "
                          "VALUES ('au', '2026-10-19', 1, 1)")
        self.conn.commit()

    def test_australia_is_a_country_of_the_queue(self):
        self.assertIn("au", tool.COUNTRIES)

    def test_speeches_on_our_ground_offered_keyed_by_speech_key(self):
        got = tool.country_speeches(self.conn, "au", "2026-10-20")
        ids = [c.id for c in got]
        self.assertEqual(sorted(ids), ["au:speech:house/2026-10-14.1.1", "au:speech:house/2026-10-15.2.1",
                                       "au:speech:senate/2026-10-13.3.1", "au:speech:senate/2026-10-14.3.1"])
        c = next(c for c in got if c.id == "au:speech:senate/2026-10-13.3.1")
        self.assertEqual((c.kind, c.section, c.cc), ("speech", "speech", "au"))
        facts = dict(c.facts)
        self.assertEqual(facts["country"], "Australia, Senate")
        self.assertIn("Malcolm Roberts", facts["member"])
        self.assertIn("moving a motion", facts["member"])
        self.assertIn("QUESTIONS WITHOUT NOTICE / Cybersafety", facts["debate (verbatim)"])
        self.assertIn("The words the speaker said", facts["excerpt (verbatim, in the source's language)"])
        bill = next(c for c in got if c.id == "au:speech:house/2026-10-14.1.1")
        self.assertIn("(bill r7553)", dict(bill.facts)["debate (verbatim)"])
        # Older than SPEECH_DAYS: not offered.
        self.assertEqual(tool.country_speeches(self.conn, "au", "2026-11-20"), [])

    def test_no_key_questions(self):
        self.assertEqual(tool.country_questions(self.conn, "au", "2026-10-20"), [])

    def test_a_line_is_stored_and_not_offered_again(self):
        c = next(c for c in tool.candidates(self.conn, "2026-10-20", ("au",), log=lambda *_: None)
                 if c.id == "au:speech:house/2026-10-15.2.1")
        path = os.path.join(tempfile.mkdtemp(), "q.md")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(cw.queue_text("2026-10-20", [c]).replace(
                "### item: {0}\n".format(c.id), "### item: {0}\n".format(c.id), 1).replace(
                "LINE: ", "LINE: Steggall argued the online safety bill should place a duty of care on platforms."))
        got = tool.queue_in(self.conn, path, "2026-10-20", ("au",), log=lambda *_: None)
        self.assertEqual(got, (1, 0, 0))
        self.assertEqual(cw.written_on(self.conn, "2026-10-20"), {"au"})
        self.assertNotIn(c.id, [p.id for p in tool.pending(self.conn, "2026-10-20", ("au",),
                                                            log=lambda *_: None)])

    def test_the_tracker_debates_carry_the_line_when_present(self):
        from src.editions import au as au_edition
        before = au_edition.debates(self.conn, "2026-10-12", "2026-10-16", {})
        cw.save(self.conn, [("au:speech:house/2026-10-14.1.1", "au", "speech",
                             "Wells argued the bill makes platforms responsible for the safety of children.", "x"),
                            ("au:speech:house/2026-10-15.2.1", "au", "speech", "", "y")], "2026-10-20")
        after = au_edition.debates(self.conn, "2026-10-12", "2026-10-16", {})
        bill_b = next(i for i in before if i["refs"] == ["r7553"])["lines"]
        bill_a = next(i for i in after if i["refs"] == ["r7553"])["lines"]
        self.assertEqual(bill_a[0], "Anika Wells (Australian Labor Party), House, 14 Oct: Wells argued the bill "
                                    "makes platforms responsible for the safety of children (“The words the "
                                    "speaker said about the matter.”)")
        self.assertEqual(bill_a[1], bill_b[1])                  # UNCLEAR: the line as before
        self.assertEqual([i["lines"] for i in before if i["refs"] != ["r7553"]],
                         [i["lines"] for i in after if i["refs"] != ["r7553"]])

    def test_the_edition_debate_section_carries_the_line_when_present(self):
        am = self.gr._load("au_monitor")
        names = self.gr.labels()
        before = "\n".join(am.render_debate(self.conn, "2026-10-16", "2026-10-09", "2026-09-16", names))
        self.assertNotIn("Argued", before)
        cw.save(self.conn, [("au:speech:senate/2026-10-13.3.1", "au", "speech",
                             "Roberts moved that the Senate note concerns about online safety for children.",
                             "x")], "2026-10-20")
        after = "\n".join(am.render_debate(self.conn, "2026-10-16", "2026-10-09", "2026-09-16", names))
        self.assertIn("\n  - *Argued:* Roberts moved that the Senate note concerns about online safety for "
                      "children.", after)
        self.assertIn("Under a speech, the Argued line says in one sentence what the member argued", after)
        self.assertEqual(after.count("*Argued:*"), 1)

    def test_a_countdown_row_is_offered_and_shows_its_line(self):
        am = self.gr._load("au_monitor")
        self.au_point("disallow-F2026L01234", "2026-10-28",
                      "Last day to disallow: Sex Discrimination Amendment Rules 2026")
        rows = tool.country_rows(self.conn, "au", "2026-10-20", None)
        ids = [c.id for c in rows]
        self.assertEqual(len(ids), 1, ids)
        before = am.render_edition(self.conn, "2026-10-20")
        self.assertNotIn("Senate may disallow", before)
        cw.save(self.conn, [(ids[0], "au", "row", "The last day the Senate may disallow rules amending "
                                                  "the sex discrimination framework.", rows[0].sha)], "2026-10-20")
        after = am.render_edition(self.conn, "2026-10-20")
        self.assertIn("The last day the Senate may disallow rules amending the sex discrimination framework",
                      after.split("## Reference")[0])
        self.assertNotIn(ids[0], [c.id for c in tool.pending(self.conn, "2026-10-20", ("au",),
                                                                 log=lambda *_: None)])

    def test_the_job_rewrites_the_australian_edition_after_its_lines(self):
        # Australia and (20 October 2026) Canada: one loop over both monitors.
        text = open(os.path.join(ROOT, "jobs", "editions-session-judge.sh"), encoding="utf-8").read()
        lines = text.index("tools/country_whylines.py \"${COUNTRY_WHYLINES_MAX:-200}\"")
        self.assertIn("for cc in au ca; do", text)
        wrote = text.index("python3 tools/country_whylines.py --wrote \"$cc\"")
        rewrite = text.index("python3 tools/${cc}_monitor.py --edition --date \"$LATEST\"")
        self.assertLess(lines, wrote)
        self.assertLess(wrote, rewrite)
        self.assertLess(rewrite, text.index("tools/db_state.py --push"))
        self.assertNotIn("--dm", text[wrote:rewrite + 80])

    def test_wrote_flag(self):
        path = os.path.join(tempfile.mkdtemp(), "s.db")
        conn = sqlite3.connect(path)
        cw.save(conn, [("au:speech:k", "au", "speech", "A line.", "x")], "2026-10-20")
        conn.close()
        self.assertEqual(tool.main(["--db", path, "--date", "2026-10-20", "--wrote", "au"]), 0)
        self.assertEqual(tool.main(["--db", path, "--date", "2026-10-20", "--wrote", "es"]), 1)
        self.assertEqual(tool.main(["--db", path, "--date", "2026-10-21", "--wrote", "au"]), 1)


if __name__ == "__main__":
    unittest.main()
