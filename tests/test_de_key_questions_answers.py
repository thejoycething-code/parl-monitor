"""Germany's Key questions carry the Federal Government's answers read from
DIP (tools/de_monitor.key_questions, src/pq_answers_de.py; 23 October 2026:
Chris, "Do whatever else is possible for parity"). In-memory store only."""

import importlib.util
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import country_countdown as ccd, db  # noqa: E402


def _load_de():
    spec = importlib.util.spec_from_file_location("de_monitor_kq", os.path.join(ROOT, "tools", "de_monitor.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


dm = _load_de()
TODAY = "2026-10-23"


def vorgang(conn, vid, typ, datum, titel, initiative="", areas="[5]", tier=1, score=None, stand="Beantwortet"):
    conn.execute("INSERT INTO de_vorgaenge (vorgang_id, wahlperiode, titel, vorgangstyp, initiative, datum, stand, "
                 "areas, matched_terms, tier, triage_score, first_seen, last_seen) "
                 "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                 (vid, "21", titel, typ, initiative, datum, stand, areas, "[]", tier, score, datum, datum))


def answer(conn, vid, answered, ministry, line, asker=None, status="answered"):
    conn.execute("INSERT INTO pq_answers (cc, question_key, status, answered, ministry, asker, key_line, "
                 "fetched_at, checked_at) VALUES ('de',?,?,?,?,?,?,?,?)",
                 (vid, status, answered, ministry, asker, line, TODAY, TODAY))


class KeyQuestionsWithAnswers(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(db.connect(":memory:"))
        c = self.conn
        # A Kleine Anfrage dated in the window, answered: the key line joins it.
        vorgang(c, "339720", "Kleine Anfrage", "2026-10-15", "Schutz von LSBTIQ*", "Fraktion BÜNDNIS 90/DIE GRÜNEN")
        answer(c, "339720", "2026-10-15", "Bundesministerium für Bildung, Familie, Senioren, Frauen und Jugend",
               "Der Bund stellt weitere 6 Mio. Euro bereit.")
        # A Schriftliche Frage asked in August and answered in the window: now a row.
        vorgang(c, "340100", "Schriftliche Frage", "2026-08-28", "Zahl der Schwangerschaftsabbrüche", "")
        answer(c, "340100", "2026-10-09", "Bundesministerium für Gesundheit",
               "Die Zahl der gemeldeten Schwangerschaftsabbrüche ist gestiegen.",
               asker="Beatrix von Storch, MdB, AfD")
        # A Schriftliche Frage answered before the window: not a key question.
        vorgang(c, "338000", "Schriftliche Frage", "2026-08-01", "Alte Frage", "")
        answer(c, "338000", "2026-08-20", "Bundesministerium der Justiz", "Alt.")
        # Migration only: collated, never shown.
        vorgang(c, "340200", "Schriftliche Frage", "2026-10-01", "Abschiebungen", "", areas="[11]")
        answer(c, "340200", "2026-10-10", "Bundesministerium des Innern", "Nein.")
        c.commit()
        self.vgs, _ = dm.split_hidden(dm.ours(c, "de_vorgaenge", "datum"))

    def test_answered_questions_join_with_their_key_line(self):
        kq = dm.key_questions(self.vgs, TODAY, conn=self.conn)
        refs = [r for c in kq for r in c["refs"]]
        self.assertEqual(sorted(refs), ["339720", "340100"])
        frage = next(c for c in kq if c["refs"] == ["340100"])
        self.assertEqual(frage["date"], "2026-10-09")          # dated by its answer
        self.assertEqual(frage["asker"], "Beatrix von Storch, MdB, AfD")
        self.assertEqual(frage["answer"]["ministry"], "Bundesministerium für Gesundheit")
        block = ccd.render_key_questions(kq)
        self.assertIn("answered 15 Oct by Bundesministerium für Bildung", block)
        self.assertIn("“Der Bund stellt weitere 6 Mio. Euro bereit.”", block)
        self.assertIn("Zahl der Schwangerschaftsabbrüche", block)
        self.assertNotIn("Abschiebungen", block)
        self.assertNotIn("Alte Frage", block)

    def test_without_the_store_the_block_is_the_anfragen_alone(self):
        kq = dm.key_questions(self.vgs, TODAY)
        self.assertEqual([c["refs"] for c in kq], [["339720"]])
        self.assertIsNone(kq[0]["answer"])


if __name__ == "__main__":
    unittest.main()
