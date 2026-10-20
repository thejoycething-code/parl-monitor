"""Country review packs (tools/taxonomy_review_pack.py, 20 October 2026): the
words a country's edition uses, with meanings, what each found in the store,
and questions for the country lead."""

import json
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import taxonomy_review_pack as pack  # noqa: E402


def _store(path):
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE pl_divisions (division_key TEXT, title TEXT, date TEXT, url TEXT, "
                 "areas TEXT, matched_terms TEXT)")
    conn.execute("CREATE TABLE pl_processes (process_key TEXT, title TEXT, first_seen TEXT, "
                 "areas TEXT, matched_terms TEXT)")
    conn.execute("CREATE TABLE prov_speeches (speech_id TEXT, prov TEXT, date TEXT, subject TEXT, "
                 "areas TEXT, matched_terms TEXT)")
    conn.execute("CREATE TABLE country_agenda (cc TEXT, date TEXT, title TEXT, url TEXT, "
                 "matched_terms TEXT)")
    for i in range(7):
        conn.execute("INSERT INTO pl_divisions VALUES (?, ?, ?, ?, '[1]', ?)",
                     ("d%d" % i, "Glosowanie %d" % i, "2026-10-%02d" % (i + 1),
                      "https://sejm.example/%d" % i, json.dumps(["aborcj*"])))
    conn.execute("INSERT INTO pl_divisions VALUES ('dup', 'Glosowanie 6', '2026-10-07', '', '[1]', ?)",
                 (json.dumps(["aborcj*"]),))
    conn.execute("INSERT INTO pl_processes VALUES ('p1', 'Projekt', '2026-10-11', '[2]', ?)",
                 (json.dumps(["eutanazj*"]),))
    conn.execute("INSERT INTO prov_speeches VALUES ('s1', 'qc', '2026-10-01', 'Débat', '[2]', ?)",
                 (json.dumps(["aide médicale à mourir"]),))
    conn.execute("INSERT INTO prov_speeches VALUES ('s2', 'on', '2026-10-01', 'Debate', '[2]', ?)",
                 (json.dumps(["aide médicale à mourir"]),))
    conn.execute("INSERT INTO country_agenda VALUES ('pl', '2026-10-12', 'Agenda', '', ?)",
                 (json.dumps(["aborcj*"]),))
    conn.commit()
    conn.close()


class Words(unittest.TestCase):
    def test_country_only_terms_follow_the_loader(self):
        es = {w["term"] for _k, _n, ws in pack.country_words("es", ["es"]) for w in ws}
        mx = {w["term"] for _k, _n, ws in pack.country_words("mx", ["es"]) for w in ws}
        self.assertIn("Ley 4/2023", es)
        self.assertNotIn("Ley 4/2023", mx)

    def test_migration_is_left_out_and_glosses_are_read(self):
        words = pack.country_words("pl", ["pl"])
        self.assertNotIn("11_migration", [k for k, _n, _w in words])
        abortion = dict((k, ws) for k, _n, ws in words)["1_abortion"]
        self.assertTrue(any(w["term"] == "aborcj*" and w["gloss"] for w in abortion))

    def test_an_addendum_carries_its_base(self):
        at = {w["term"] for _k, _n, ws in pack.country_words("at", ["atch"]) for w in ws}
        de = {w["term"] for _k, _n, ws in pack.country_words("de", ["de"]) for w in ws}
        self.assertTrue(de <= at)
        self.assertGreater(len(at), len(de))


class Examples(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.db = os.path.join(self.tmp, "store.db")
        _store(self.db)

    def test_rows_go_to_their_country(self):
        rows = pack.store_rows(sqlite3.connect(self.db), ["pl", "qc"])
        self.assertEqual(len(rows["pl"]), 10)   # 8 divisions, a process, the agenda row
        self.assertEqual(len(rows["qc"]), 1)    # Ontario's speech is not Quebec's

    def test_pack_names_examples_newest_first_and_distinct(self):
        out = os.path.join(self.tmp, "packs")
        self.assertEqual(pack.main(["--db", self.db, "--out", out, "--cc", "pl", "--date", "2026-10-20"]), 0)
        text = open(os.path.join(out, "pl.md"), encoding="utf-8").read()
        self.assertIn("# Our words for Poland", text)
        found = text[text.index("**What the words found**"):]
        found = found[found.index('- "aborcj*"'):found.index("**Questions for you**")]
        self.assertIn("Agenda", found)
        self.assertEqual(found.count("Glosowanie 6"), 1)
        self.assertEqual(found.count("\n  - "), 5)
        self.assertIn("first seen by the monitor 11 October 2026", text)
        self.assertIn("**Questions for you**", text)
        self.assertNotIn("Migration", text)


if __name__ == "__main__":
    unittest.main()
