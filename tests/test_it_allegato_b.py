"""The Camera's questions from the Allegato B (src/it_allegato_b.py,
tools/it_allegato_b.py, and the weekly's fallback in tools/it_chamber.py),
against pages cut from documenti.camera.it on 13 December 2026."""

import re
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import it_allegato_b as tool  # noqa: E402
import it_chamber as ic  # noqa: E402
from src import chamber_store as cs, db, it_allegato_b as ab  # noqa: E402
from src.http import FetchError  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "it_allegato_b")


def page(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as fh:
        return fh.read()


class Reading(unittest.TestCase):
    def test_a_page_of_today(self):
        date, questions, answered = ab.read(page("leg19-sed0740.htm"))
        self.assertEqual((date, answered), ("2026-11-06", []))
        q = {x["number"]: x for x in questions}
        self.assertEqual(set(q), {"2-00979", "4-09554", "4-09575"})
        self.assertEqual((q["4-09554"]["kind"], q["4-09554"]["asker"]), ("written", "ASCARI STEFANIA and 1 other(s)"))
        self.assertTrue(q["4-09554"]["text"].startswith("Per sapere – premesso che: Autistici/Inventati"))
        self.assertTrue(q["4-09554"]["addressee"].startswith("Presidente del Consiglio dei ministri"))
        self.assertEqual(q["4-09575"]["asker"], "COLUCCI ALFONSO")

    def test_an_interpellation_is_signed_after_its_text(self):
        q = next(x for x in ab.read(page("leg19-sed0740.htm"))[1] if x["number"] == "2-00979")
        self.assertEqual((q["kind"], q["label"]), ("interpellation", "Interpellanza"))
        self.assertEqual(q["asker"], "BONELLI ANGELO and 9 other(s)")
        self.assertNotIn("Fratoianni", q["text"])

    def test_the_layout_before_mid_2012(self):
        date, questions, _ = ab.read(page("leg16-sed0300.htm"))
        self.assertEqual(date, "2010-03-17")
        q = {x["number"]: x for x in questions}
        self.assertEqual(q["4-06551"]["asker"], "BELTRANDI and 5 other(s)")
        self.assertEqual(q["5-02670"]["label"], "Interrogazione a risposta in commissione")

    def test_answers_are_not_questions(self):
        date, questions, answered = ab.read(page("leg19-sed0755.htm"))
        self.assertEqual((date, answered), ("2026-12-01", ["4-04749"]))
        self.assertEqual([x["label"] for x in questions], ["Interrogazione a risposta immediata"])

    def test_a_weekday_glued_to_the_day(self):
        self.assertEqual(ab.sitting_date("<div>Seduta di mercoled&igrave;8 maggio 2008</div>"), "2008-05-08")


class Client:
    """Serves `pages`; 404 for the rest, or `refuse`."""

    def __init__(self, pages, refuse=None):
        self.pages, self.refuse, self.asked = pages, refuse, []

    def get_text(self, url, feed, slug, **_kw):
        n = int(url.split("/sed")[1][:4])
        self.asked.append(n)
        if self.refuse or n not in self.pages:
            raise FetchError(url, feed, slug, 1, "HTTP Error {0}".format(self.refuse or 404))
        return self.pages[n]


class Budget:
    def exhausted(self):
        return False


class Walking(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(sqlite3.connect(":memory:"))
        self.addCleanup(self.conn.close)
        everything = cs.Match()
        everything.areas, everything.terms, everything.tier = [1], ["x"], 1
        keep = cs.classify_question
        cs.classify_question = lambda *_a: everything
        self.addCleanup(setattr, cs, "classify_question", keep)

    def walk(self, client, leg=19, **kw):
        return tool.walk(self.conn, client, None, leg, "2026-12-13", Budget(), log=lambda *_a: None, **kw)

    def test_a_question_has_the_weeklys_key_and_a_run_resumes(self):
        pages = {740: page("leg19-sed0740.htm"), 741: page("leg19-sed0755.htm")}
        n = self.walk(Client(pages), first=740)
        self.assertEqual((n["read"], n["new"], n["gaps"], n["left"]), (2, 4, 0, 0))
        self.assertEqual(tuple(self.conn.execute(
            "SELECT kind, date, substr(title, 1, 43) FROM it_questions WHERE question_id='19/4/09554'").fetchone()),
            ("written", "2026-11-06", "Interrogazione a risposta scritta 4-09554: "))
        again = Client(pages)
        self.assertEqual(self.walk(again, first=740)["read"], 0)
        self.assertEqual(again.asked, [742, 743, 744])

    def test_a_stored_question_keeps_its_row_and_gains_its_answer(self):
        self.conn.execute("INSERT INTO it_questions (question_id, kind, date, title, party, first_seen, last_seen) "
                          "VALUES ('19/4/04749','written','2025-01-01','kept','LEGA','2026-01-01','2026-01-01')")
        self.assertEqual(self.walk(Client({755: page("leg19-sed0755.htm")}), first=755)["answers"], 1)
        self.assertEqual(tuple(self.conn.execute("SELECT title, party, answered FROM it_questions WHERE "
                                                 "question_id='19/4/04749'").fetchone()),
                         ("kept", "LEGA", "2026-12-01"))

    def test_a_heading_with_no_date_takes_the_sittings_record(self):
        undated = re.sub(r"(?i)(luned|marted|mercoled|gioved|venerd|sabato|domenica)\S*\s+\d{1,2}\s+\w+\s+\d{4}",
                         "", page("leg16-sed0300.htm"))
        self.assertIsNone(ab.read(undated)[0])
        self.assertEqual(self.walk(Client({300: undated}), leg=16, first=300, last=300)["gaps"], 1)
        self.conn.execute("DELETE FROM it_record_reads WHERE feed='allegato-b'")
        self.conn.execute("INSERT INTO it_record_reads (feed, doc_id, date, status) VALUES "
                          "('speeches', '16/0300', '2010-04-21', 'read')")
        n = self.walk(Client({300: undated}), leg=16, first=300, last=300)
        self.assertEqual((n["read"], n["gaps"]), (1, 0))

    def test_a_past_legislature_marks_its_absent_pages_once(self):
        client = Client({300: page("leg16-sed0300.htm")})
        n = self.walk(client, leg=16, first=299, last=302)
        self.assertEqual((n["read"], n["missing"]), (1, 3))
        again = Client({})
        self.walk(again, leg=16, first=299, last=302)
        self.assertEqual(again.asked, [])

    def test_a_refusal_ends_the_run(self):
        client = Client({}, refuse=403)
        n = self.walk(client, first=740)
        self.assertEqual((client.asked, n["gaps"], n["left"]), ([740], 1, 1))

    def test_a_site_that_is_down_ends_the_run(self):
        client = Client({}, refuse=500)
        n = self.walk(client, first=740)
        self.assertEqual((len(client.asked), n["left"]), (tool.ERROR_STOP, 1))

    def test_the_weekly_reads_here_when_the_endpoint_is_down(self):
        def down(*_a, **_k):
            raise FetchError("u", "f", "s", 1, "HTTP Error 503")
        keep = ic.sparql
        ic.sparql = down
        self.addCleanup(setattr, ic, "sparql", keep)
        cs.mark_read(self.conn, "it", "19/0780", "speeches", "2026-12-01", None, 1, 0, 1, "2026-12-01")
        client = Client({740: page("leg19-sed0740.htm")})
        run = cs.Run("it", self.conn, client, "2026-12-13", "2026-11-22", Budget(), None, log=lambda *_a: None)
        ic.questions(run)
        self.assertEqual((client.asked[0], run.docs, run.questions, run.gaps), (740, 1, 3, 0))


if __name__ == "__main__":
    unittest.main()
