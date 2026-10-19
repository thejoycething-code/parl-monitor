"""The country editions' why-lines (src/country_whylines.py,
tools/country_whylines.py; 19 October 2026): the strict reading of a filled
queue, the rules a line must pass, and the editions showing a line when
present and nothing when absent. Small stores built here; no network, no
model call."""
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


if __name__ == "__main__":
    unittest.main()
