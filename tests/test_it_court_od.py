"""Italy's Corte costituzionale from its open data (15 December 2026). No network."""

import io
import json
import os
import sqlite3
import sys
import unittest
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import it_court_od as od  # noqa: E402
from src import db  # noqa: E402

P = {"numero_pronuncia": "1", "anno_pronuncia": "2015", "data_decisione": "12/01/2015",
     "tipologia_pronuncia": "S", "ecli": "ECLI:IT:COST:2015:1",
     "epigrafe": "ha pronunciato la seguente&#13;SENTENZA nel giudizio di legittimità costituzionale "
                 "dell'art. 6 della legge 22 maggio 1978, n. 194 (interruzione volontaria della gravidanza)",
     "dispositivo": "per questi motivi\r\n LA CORTE COSTITUZIONALE dichiara inammissibile"}


def dump(pronunce):
    inner = io.BytesIO()
    with zipfile.ZipFile(inner, "w") as z:
        z.writestr("Cc_Opendata_Pronunce_2015.json",
                   json.dumps({"elenco_pronunce": pronunce}, ensure_ascii=False).encode("cp1252"))
    outer = io.BytesIO()
    with zipfile.ZipFile(outer, "w") as z:
        z.writestr("Cc_Opendata_Pronunce_2015_json.zip", inner.getvalue())
        z.writestr("Cc_Opendata_Pronunce_2016_json.zip", b"not read")
    return outer.getvalue()


class Client:
    def get_bytes(self, url, feed, slug, archive=True, timeout=None):
        return dump([P, dict(P, numero_pronuncia="2", data_decisione="12/01/2009")])


class ItCourtOdTests(unittest.TestCase):
    def test_a_pronuncia_becomes_the_gazzetta_readers_row(self):
        row = od.row_of(P)
        self.assertEqual((row["ruling_key"], row["case_no"], row["date"]),
                         ("it:1/2015", "Sentenza n. 1/2015", "2015-01-12"))
        self.assertTrue(row["summary"].startswith("nel giudizio"))
        self.assertTrue(row["url"].endswith("/scheda-pronuncia/2015/1"))
        self.assertIsNone(od.row_of({"numero_pronuncia": "x"}))

    def test_a_run_stores_the_window_only(self):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        db.init_db(conn)
        read, _ours, gaps = od.run(conn, Client(), "2010-01-01", "2015-12-31", "2026-12-15",
                                   log=lambda *a: None)
        self.assertEqual((read, gaps), (1, []))
        row = conn.execute("SELECT * FROM it_rulings").fetchone()
        self.assertEqual((row["ruling_key"], row["source"]), ("it:1/2015", od.SOURCE))


if __name__ == "__main__":
    unittest.main()
