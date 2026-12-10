"""France's comptes rendus of earlier legislatures (23 October 2026: Chris,
"backfill everyone back to 2010"). No network."""

import os
import sqlite3
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import fr_chamber as fc  # noqa: E402
from src import fr_cri14  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "fr_cri14")


def fixture(name):
    with open(os.path.join(FIX, name), "rb") as fh:
        return fh.read()


class FranceSpeechesTests(unittest.TestCase):
    def test_ids_carry_the_legislature(self):
        self.assertEqual(fc.uid("S2018O1", 100, 15), "CRSANR5L15S2018O1N100")
        self.assertEqual(fc.uid("S2027O1", 3), "CRSANR5L{0}S2027O1N003".format(fc.LEG))

    def test_fetch_asks_the_terms_compte_rendu(self):
        client = mock.Mock()
        client.get_bytes.return_value = b"<x/>"
        run = mock.Mock(term="15", client=client)
        fc.fetch(run, "S2018O1", 100)
        self.assertTrue(client.get_bytes.call_args[0][0].endswith("CRSANR5L15S2018O1N100.xml"))

    def test_the_walk_cap_is_said(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE fr_record_reads (doc_id TEXT, status TEXT)")
        logs = []
        run = mock.Mock(term="15", since="2018-01-01", until="2018-01-31", today="2026-10-23",
                        conn=conn, dry_run=True, log=logs.append)
        run.out_of_time.return_value = False
        with mock.patch.object(fc, "groups", return_value={}), \
                mock.patch.object(fc, "first_after", return_value=1), \
                mock.patch.object(fc, "fetch", return_value=b"<x/>"), \
                mock.patch.object(fc, "parse_sitting", return_value=("2018-01-10", [])):
            fc.speeches(run)
        self.assertTrue(any("the rest next run" in l for l in logs))


class FourteenthTests(unittest.TestCase):
    """The 14th's sitting pages (10 December 2026), two real pages cropped."""

    def test_a_sitting_where_only_the_chair_spoke(self):
        raw = fixture("20170071.asp")                   # 6 December 2016: a new government
        self.assertEqual(fr_cri14.parse(raw), ("2016-12-06", []))
        self.assertTrue(fr_cri14.chair_only(raw))
        self.assertFalse(fr_cri14.chair_only(b"<html><body>Erreur 404</body></html>"))

    def test_the_2012_layout(self):
        date, items = fr_cri14.parse(fixture("20130100-cropped.asp"))
        self.assertEqual(date, "2012-12-18")
        self.assertEqual(len(items), 8)                 # the chair's turns left out
        debate, actor, name, quality, text = items[0]
        self.assertEqual((debate, actor, name, quality),
                         ("Questions au Gouvernement: Droit de mourir dans la dignité", "PA609816",
                          "Mme Véronique Massonneau", ""))
        self.assertTrue(text.startswith("Monsieur le Premier ministre, le professeur Didier Sicard"))
        self.assertIn("Si le rapport Sicard", text)     # the paragraphs after the first, joined
        self.assertNotIn("Applaudissements", text.split("\n")[-1][:20])
        self.assertEqual(items[1][2:4], ("Mme Marisol Touraine", "ministre des affaires sociales et de la santé"))
        self.assertFalse(any(fc.CHAIR.match(i[2]) for i in items))

    def test_the_2017_layout(self):
        date, items = fr_cri14.parse(fixture("20170100-cropped.asp"))
        self.assertEqual(date, "2017-01-18")
        self.assertEqual([i[1] for i in items], ["PA607553", "PA588886", "PA605922"])
        self.assertEqual(items[0][0], "Lutte contre l’accaparement des terres agricoles et "
                                      "développement du biocontrôle")
        self.assertEqual(items[0][3], "rapporteur de la commission des affaires économiques")
        self.assertEqual(items[2][4], "Très bien !")

    def test_term_14_reads_the_sitting_pages_once(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE fr_record_reads (doc_id TEXT, status TEXT)")
        conn.execute("INSERT INTO fr_record_reads VALUES ('CRI14-2012-2013-20130099', 'read')")
        index = b'<a href="20130099.asp">x</a><a href="20130100.asp#P1">y</a><a href="20130100.asp">z</a>'
        client = mock.Mock()
        client.get_bytes.side_effect = lambda url, *a, **k: (
            index if url.endswith("/2012-2013/") else fixture("20130100-cropped.asp"))
        run = mock.Mock(term="14", since="2012-12-01", until="2012-12-31", today="2026-12-10",
                        conn=conn, dry_run=True, client=client, log=lambda *_: None)
        run.out_of_time.return_value = False
        stored = []
        run.speech.side_effect = lambda sp, m: stored.append(sp)
        with mock.patch.object(fc, "groups", return_value={}), \
                mock.patch.object(fc.cs, "classify_title", return_value=mock.Mock(areas=[])), \
                mock.patch.object(fc.cs, "classify_speech", return_value=mock.Mock()):
            fc.speeches(run)
        pages = [c[0][0] for c in client.get_bytes.call_args_list if c[0][0].endswith(".asp")]
        self.assertEqual(pages, ["https://www.assemblee-nationale.fr/14/cri/2012-2013/20130100.asp"])
        self.assertEqual(len(stored), 8)
        self.assertEqual(stored[0]["speech_id"], "CRI14-2012-2013-20130100#0")
        self.assertEqual(stored[0]["person_id"], "PA609816")
        run.read.assert_called_once()


if __name__ == "__main__":
    unittest.main()
