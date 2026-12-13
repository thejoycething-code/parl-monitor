"""tools/co_courts.py: rulings named by the law challenged, and challenges filed (13 December 2026)."""
import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import co_courts as cc  # noqa: E402
from src import courts  # noqa: E402

RULINGS = [{"proceso": "Demanda de inconstitucionalidad", "expediente_tipo": "D", "expediente_numero": "16825",
            "sala": "Sala Plena", "sentencia_tipo": "C", "sentencia": "C-353/26",
            "fecha_sentencia": "2026-10-29T00:00:00.000"},
           {"expediente_tipo": "D", "expediente_numero": "99999", "sentencia": "C-055/25",
            "fecha_sentencia": "2025-02-01T00:00:00.000"}]
CHALLENGES = [{"expediente_tipo": "D", "expediente_numero": "16825", "fecha": "2025-06-01T00:00:00.000",
               "asunto": "LEY 133 DE 1994"},
              {"expediente_tipo": "D", "expediente_numero": "16949", "fecha": "2025-09-19T00:00:00.000",
               "asunto": "LEY 1620 DE 2013"}]


class RulingsTest(unittest.TestCase):
    def test_join_on_case_number(self):
        rows = cc.parse_rulings(RULINGS, CHALLENGES)
        self.assertEqual([r["ruling_key"] for r in rows], ["C-353/26"])    # C-055/25 has no challenge row
        self.assertEqual(rows[0]["summary"], "LEY 133 DE 1994")
        self.assertNotIn("C-353", rows[0]["title"])
        self.assertEqual(rows[0]["url"], "https://www.corteconstitucional.gov.co/relatoria/2026/C-353-26.htm")

    def test_undecided_challenges(self):
        rows = cc.parse_challenges(CHALLENGES, {"16825"})
        self.assertEqual([(r["ruling_key"], r["kind"]) for r in rows], [("D-16949", "challenge")])

    def test_number_alone_does_not_match_the_taxonomy(self):
        tax = courts.load_taxonomy("co")
        areas, _t, _tier = courts.classify(tax, "Ruling on a challenge to Ley 1753 De 2015", "LEY 1753 DE 2015")
        self.assertFalse(courts.on_ground(json.dumps(areas)))

    def test_pull_keeps_an_exhortation(self):
        conn = sqlite3.connect(":memory:")
        for stmt in courts.schema("co"):
            conn.execute(stmt)
        conn.execute("INSERT INTO co_rulings (ruling_key, court, kind, title, source, first_seen, last_seen) "
                     "VALUES ('C-353/26', 'x', 'exhortation', 'kept', 's', 'd', 'd')")

        class Client:
            def get_json(self, url, feed, slug):
                return RULINGS if "v2k4" in url else CHALLENGES
        read, new, ours, gaps = cc.pull_rulings(conn, Client(), "2026-12-13", courts.load_taxonomy("co"),
                                                log=lambda *_: None)
        self.assertEqual(gaps, 0)
        self.assertEqual(conn.execute("SELECT kind FROM co_rulings WHERE ruling_key='C-353/26'").fetchone()[0],
                         "exhortation")
        self.assertEqual(conn.execute("SELECT kind FROM co_rulings WHERE ruling_key='D-16949'").fetchone()[0],
                         "challenge")


if __name__ == "__main__":
    unittest.main()
