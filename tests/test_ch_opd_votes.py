"""Swiss cantonal votes from OpenParlData.ch (23 October 2026: Chris, 'source
the data where we are short'): tools/ch_cantons.parse_opd_votings, the votes
step, and the Swiss edition's names and source line for those rows.

The fixture tests/fixtures/ch_cantons/opd-votings.json.gz is two votings per
body from the live /votings list read on 23 October 2026 (32 rows, sixteen
bodies: cantons with and without a vote source of their own here, Aargau,
and two communal bodies). No network."""
import gzip
import json
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db  # noqa: E402
from src.editions import ch as ch_ed  # noqa: E402
from tools import ch_cantons as C  # noqa: E402
from tests.test_ch_cantons import FakeClient  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "ch_cantons", "opd-votings.json.gz")
HAVE_TAX = all(os.path.exists(p) for p in (C.TAXONOMY_DE, C.TAXONOMY_FR, C.TAXONOMY_IT))


def page():
    with gzip.open(FIX, "rt", encoding="utf-8") as fh:
        return fh.read()


class ParseTests(unittest.TestCase):
    def setUp(self):
        self.rows = C.parse_opd_votings(json.loads(page()))
        self.by = {}
        for r in self.rows:
            self.by.setdefault(r["canton"], []).append(r)

    def test_only_the_cantons_without_a_vote_source_here(self):
        self.assertEqual(sorted(self.by), ["fr", "gl", "ju", "lu", "sz", "ti", "ur", "vs", "zh"])
        # Bern, Basel, St. Gallen and Thurgau keep their own sources; Aargau
        # stays refused; communal bodies are not cantons.
        for c in ("be", "bl", "bs", "sg", "tg", "ag", "261", "351"):
            self.assertNotIn(c, self.by)

    def test_totals_subject_and_meaning_as_published(self):
        gl = self.by["gl"][0]
        self.assertEqual((gl["yes"], gl["no"], gl["abstain"], gl["date"]), (47, 8, 3, "2026-10-21"))
        self.assertEqual(gl["subject"], "Grundsteuer: Überweisung")
        self.assertEqual(gl["result"], "Ja: Antrag Regierungsrat (ablehnen); Nein: Antrag Staub (überweisen)")
        self.assertEqual(gl["counts_from"], "OpenParlData.ch")
        self.assertTrue(gl["key"].startswith("gl/v/opd-"))
        self.assertTrue(gl["source_url"].startswith("https://api.openparldata.ch/v1/votings/"))
        self.assertIsNone(gl["act_key"])

    def test_the_cantons_language_and_word_outcomes_only(self):
        vs = self.by["vs"][0]
        self.assertTrue(vs["subject"].startswith("Pour le maintien des toilettes séparées"))
        self.assertEqual(vs["result"], "no")
        self.assertEqual(self.by["fr"][0]["result"], "Non")
        self.assertEqual(self.by["lu"][0]["result"], "Ja: Zustimmung; Nein: Ablehnung")  # not '+'
        self.assertIsNone(self.by["ti"][0]["result"])                                 # a tally string
        self.assertTrue(self.by["ti"][0]["subject"].startswith("Stanziamento di un sussidio"))


class StepTests(unittest.TestCase):
    @unittest.skipUnless(HAVE_TAX, "taxonomies not compiled")
    def test_the_step_stores_and_reads_on_from_the_newest(self):
        with tempfile.TemporaryDirectory() as d:
            conn = db.init_db(sqlite3.connect(os.path.join(d, "s.db")))
            client = FakeClient([(C.OPD_API + "votings/", page())])
            logs = []
            self.assertEqual(C.store_opd_votes(client, conn, "2026-10-23", C.Taxonomies(),
                                               log=logs.append), 0)
            self.assertIn("date_from=2026-07-23", client.urls[0])      # a quarter on the first read
            n = conn.execute("SELECT COUNT(*) FROM ch_canton_divisions WHERE counts_from=?",
                             (C.OPD_COUNTS,)).fetchone()[0]
            self.assertEqual(n, 18)
            self.assertIn("lu 2", logs[-1])
            client.urls.clear()
            C.store_opd_votes(client, conn, "2026-10-30", C.Taxonomies(), log=logs.append)
            self.assertIn("date_from=2026-10-21", client.urls[0])      # the newest stored
            conn.close()

    def test_a_refusal_is_a_gap_and_rows_stand(self):
        with tempfile.TemporaryDirectory() as d:
            conn = db.init_db(sqlite3.connect(os.path.join(d, "s.db")))
            got = C.store_opd_votes(FakeClient([]), conn, "2026-10-23", None, log=lambda *a: None)
            self.assertEqual(got, 1)
            gaps = [r[0] for r in conn.execute("SELECT detail FROM gaps WHERE feed=?", (C.FEED,))]
            self.assertTrue(gaps and gaps[0].startswith("OpenParlData.ch votes: not read"))
            conn.close()


class EditionTests(unittest.TestCase):
    def test_names_and_the_cc_by_source_line(self):
        self.assertEqual(ch_ed.CANTON_NAMES["lu"], "Kantonsrat Luzern")
        self.assertEqual(ch_ed.CANTON_NAMES["zh"], "Kantonsrat Zürich")
        line = ch_ed.source_line("lu", "https://api.openparldata.ch/v1/votings/108401")
        self.assertIn("CC BY 4.0, Source: OpenParlData.ch", line)
        for code in C.OPD_VOTE_CANTONS:
            self.assertIn(code, ch_ed.CANTON_NAMES)


if __name__ == "__main__":
    unittest.main()
