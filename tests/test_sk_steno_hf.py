"""Slovakia's December 2024 to January 2026 speeches from the Hugging Face
dataset PiotrSty/nrsr-steno-slovak (tools/sk_steno_hf.py, 16 November 2026).
No network and no pyarrow: the reader's logic takes plain dicts shaped like
the dataset's columns as the Mac Mini read its card on 16 November 2026."""

import os
import sqlite3
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import sk_steno_hf as hf  # noqa: E402
from src import chamber_store as cs  # noqa: E402

ON_GROUND = ("Ďakujem za slovo. Tento návrh zákona sa týka umelého prerušenia tehotenstva. "
             "Potraty a interrupcie nie sú riešením; chránime život od počatia. ") * 6


def rec(i, text=ON_GROUND, day="2025-03-04", author="Gašpar, Tibor, poslanec NR SR", doc=249492):
    return {"id": "nrsr_steno_sk_{0}_{1}".format(doc, i), "text": text, "created": day,
            "author": author}


ATT = hf.load_attribution([
    '{"id": "nrsr_steno_sk_249492_1", "term": 9, "meeting": 31, "date": "2025-03-04", '
    '"source_url": "https://www.nrsr.sk/dl/Browser/Document?documentId=249492"}', "", "not json"])


class ParseTests(unittest.TestCase):
    def test_author_splits_name_and_office(self):
        self.assertEqual(hf.split_author("Muránsky, Peter, poslanec NR SR"),
                         ("Muránsky, Peter", "poslanec NR SR"))
        self.assertEqual(hf.split_author("Fico, Robert, predseda vlády SR"),
                         ("Fico, Robert", "predseda vlády SR"))
        self.assertEqual(hf.split_author("J. Novák"), ("J. Novák", None))

    def test_row_carries_attribution(self):
        row = hf.row_of(rec(1), ATT)
        self.assertEqual((row["doc"], row["date"], row["meeting"]), ("249492", "2025-03-04", 31))
        self.assertIn("documentId=249492", row["url"])
        self.assertIsNone(hf.row_of({"id": "x", "created": "2025-01-01"}, ATT))

    def test_dataset_attribution_shape(self):
        """The keys the published attribution.jsonl carries (read on the Mini, 16 Nov 2026)."""
        att = hf.load_attribution([
            '{"date": "2025-03-05", "document_id": 249500, "id": "nrsr_steno_sk_249500_2", '
            '"license": "LicenseRef-PD-Official", "meeting_nr": 32, "speaker": "x", "term": 9, '
            '"text_sha256": "ab", "url": "https://www.nrsr.sk/dl/Browser/Document?documentId=249500"}',
            '{"date": "2025-03-06", "document_id": 249501, "id": "nrsr_steno_sk_249501_1", '
            '"meeting_nr": null, "term": 9, "url": "https://www.nrsr.sk/dl/x"}'])
        row = hf.row_of(rec(2, doc=249500, day="2025-03-05"), att)
        self.assertEqual((row["meeting"], row["term"]), (32, 9))
        self.assertIn("documentId=249500", row["url"])
        self.assertTrue(hf.record(row, None, [])["debate"].startswith("32. schôdza NR SR"))
        bare = hf.row_of(rec(1, doc=249501, day="2025-03-06"), att)
        self.assertIsNone(bare["meeting"])
        self.assertTrue(hf.record(bare, None, [])["debate"].startswith(
            "Schôdza NR SR 2025-03-06 (9. volebné obdobie)"))


class RunTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        cs.ensure_schema(self.conn, ("sk",))
        self.conn.execute("CREATE TABLE sk_members (mp_id INTEGER PRIMARY KEY, name TEXT, club TEXT)")
        self.conn.execute("INSERT INTO sk_members VALUES (1154, 'Gašpar, Tibor', 'SMER - SD')")
        self.taxes = cs.load_taxonomies("sk")

    def run_on(self, records, since=hf.DEFAULT_SINCE, until=None):
        run = cs.Run("sk", self.conn, None, "2026-11-16", since,
                     mock.Mock(exhausted=lambda: False), self.taxes, log=lambda *a: None)
        return hf.read_rows(run, records, ATT, since, until)

    def stored(self):
        return self.conn.execute("SELECT speech_id, person_id, party, debate, url FROM sk_speeches "
                                 "ORDER BY speech_id").fetchall()

    def test_stores_on_ground_in_window_with_member_and_credit(self):
        got = self.run_on([rec(1), rec(2, text="Ďakujem. " * 80), rec(3, day="2024-11-20"),
                           rec(4, day="2026-01-20", author="Neznámy, Človek, poslanec NR SR")])
        seen, window, stored, held = got
        self.assertEqual((seen, window, stored, held), (4, 3, 2, 0))
        rows = self.stored()
        self.assertEqual(rows[0][0], "nrsr-steno-hf/nrsr_steno_sk_249492_1")
        self.assertEqual(rows[0][1:3], ("1154", "SMER - SD"))
        self.assertIn(hf.CREDIT, rows[0][3])
        self.assertIn("documentId=249492", rows[0][4])
        self.assertIsNone(rows[1][1])                  # unknown speaker keeps no id
        self.assertEqual(rows[1][4], hf.DATASET_URL)   # no attribution: the dataset

    def test_until_bounds_the_window(self):
        self.assertEqual(self.run_on([rec(1), rec(2, day="2025-06-01")], until="2025-05-01")[1], 1)

    def test_a_speech_another_source_holds_is_not_stored_again(self):
        self.conn.execute("INSERT INTO sk_speeches (speech_id, date, person_id, text) "
                          "VALUES ('31/400001', '2025-03-04', '1154', 'x')")
        got = self.run_on([rec(1)])
        self.assertEqual(got[3], 1)
        self.assertEqual([r[0] for r in self.stored()], ["31/400001"])

    def test_rerun_refreshes_in_place(self):
        self.run_on([rec(1)])
        self.run_on([rec(1)])
        self.assertEqual(len(self.stored()), 1)


if __name__ == "__main__":
    unittest.main()
