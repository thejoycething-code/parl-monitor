"""Diputados roll calls from ArgentinaDatos (tools/ar_argdatos.py, 27 November 2026)."""

import io
import os
import sys
import unittest
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import ar_argdatos as AD  # noqa: E402
import ar_rollcalls as arr  # noqa: E402
from src import ar_store, db  # noqa: E402

ROSTER = [
    {"id": "HCDN2825", "nombre": "Eduardo Felix", "apellido": "Valdes", "provincia": "CIUDAD DE BUENOS AIRES",
     "bloque": "UNION POR LA PATRIA", "periodoMandato": {"inicio": "2023-12-10", "fin": "2027-12-09"},
     "periodoBloque": {"inicio": "2023-12-10", "fin": None}},
    {"id": "HCDN1001", "nombre": "Pablo Raul", "apellido": "Yedlin", "provincia": "TUCUMAN",
     "bloque": "UNION POR LA PATRIA", "periodoMandato": {"inicio": "2023-12-10", "fin": "2027-12-09"},
     "periodoBloque": {"inicio": "2023-12-10"}},
    {"id": "HCDN1002", "nombre": "Maria", "apellido": "Lopez", "provincia": "SALTA", "bloque": "X",
     "periodoMandato": {}, "periodoBloque": {}},
    {"id": "HCDN1003", "nombre": "Maria", "apellido": "Lopez", "provincia": "JUJUY", "bloque": "Y",
     "periodoMandato": {}, "periodoBloque": {}},
]
ACTAS = [
    {"id": 5849, "periodo": 144, "reunion": 2, "numeroActa": 3, "fecha": "2026-02-13T02:46:00.000Z",
     "titulo": "O.D. 5 - ACUERDO MERCOSUR - UNION EUROPEA (Expte. 0012-PE-2025)", "resultado": "AFIRMATIVO",
     "votosAfirmativos": 0, "votosNegativos": 0, "abstenciones": 0, "ausentes": 0,
     "votos": [{"diputado": "Yedlin, Pablo Raul", "tipoVoto": "afirmativo"},
               {"diputado": "Valdes, Eduardo Felix", "tipoVoto": "negativo"},
               {"diputado": "Lopez, Maria", "tipoVoto": "abstencion"},
               {"diputado": "Nadie, Sin", "tipoVoto": "ausente"}]},
]


class ArgDatosTests(unittest.TestCase):
    def setUp(self):
        self.conn = ar_store.ensure_schema(db.init_db(db.connect(":memory:")))
        AD.store_roster(self.conn, ROSTER, "2026-11-27")

    def test_utc_times_become_buenos_aires_dates(self):
        self.assertEqual(AD.local_when("2026-02-13T02:46:00.000Z"), ("2026-02-12", "23:46"))
        self.assertEqual(AD.local_when("2026-02-12"), ("2026-02-12", None))

    def test_the_roster_keys_deputies_as_hcdn_does(self):
        row = tuple(self.conn.execute("SELECT name, province FROM ar_members WHERE member_key='dip/HCDN2825'").fetchone())
        self.assertEqual(row, ("VALDES, EDUARDO FELIX", "CIUDAD DE BUENOS AIRES"))

    def test_a_year_stores_votes_drops_ambiguous_and_unknown_names_and_counts_from_votes(self):
        import ar_hcdn_actas as A
        with redirect_stdout(io.StringIO()):
            stored, votes, dropped = AD.store_year(self.conn, 2026, ACTAS, A.roster_index(self.conn), "2026-11-27",
                                                   arr.load_terms(), arr.empty_watchlist())
        self.assertEqual((stored, votes, dropped), (1, 2, 2))
        d = self.conn.execute("SELECT chamber, date, time, ayes, noes, source_url, exp_keys FROM ar_divisions "
                              "WHERE division_key='dip-acta-5849'").fetchone()
        d = tuple(d)
        self.assertEqual(d[:6], ("diputados", "2026-02-12", "23:46", 1, 1,
                                 "https://votaciones.hcdn.gob.ar/pdf/acta/5849"))
        self.assertIn("dip/12-PE-2025", d[6])
        self.assertEqual(sorted(tuple(r) for r in self.conn.execute("SELECT member_key, position FROM ar_votes")),
                         [("dip/HCDN1001", "AFIRMATIVO"), ("dip/HCDN2825", "NEGATIVO")])
        read = self.conn.execute("SELECT kind, payload FROM ar_reads WHERE read_key='argdatos-year/2026'").fetchone()
        self.assertEqual(read[0], "argdatos-year")
        self.assertIn("argentinadatos.com", read[1])

    def test_finished_past_years_are_not_asked_again(self):
        self.assertEqual(AD.years_to_read(self.conn, "2026-11-27", 2023), [2026, 2025, 2024, 2023])
        done = '{"matcher": %d}' % AD.MATCHER
        self.conn.execute("INSERT INTO ar_reads VALUES ('argdatos-year/2023','argdatos-year',?,'2026-11-27')", (done,))
        self.conn.execute("INSERT INTO ar_reads VALUES ('argdatos-year/2024','argdatos-year',?,'2024-12-01')", (done,))
        self.assertEqual(AD.years_to_read(self.conn, "2026-11-27", 2023), [2026, 2025, 2024])

    def test_a_past_year_missing_from_the_source_is_noted_once(self):
        from src.http import FetchError
        err = FetchError("u", "f", "s", 1, "HTTP 404")
        self.assertTrue(AD.not_in_source(err, 2018, "2026-12-15"))
        self.assertFalse(AD.not_in_source(err, 2025, "2026-12-15"))
        self.assertFalse(AD.not_in_source(FetchError("u", "f", "s", 1, "timed out"), 2018, "2026-12-15"))
        AD.mark_not_in_source(self.conn, 2023, "2026-12-15")
        self.assertEqual(AD.years_to_read(self.conn, "2026-12-15", 2023), [2026, 2025, 2024])

    def test_a_year_read_with_an_older_matcher_is_read_again(self):
        self.conn.execute("INSERT INTO ar_reads VALUES ('argdatos-year/2023','argdatos-year','{}','2026-11-27')")
        self.assertEqual(AD.years_to_read(self.conn, "2026-11-27", 2023), [2026, 2025, 2024, 2023])

    def test_names_match_through_the_source_roster_and_given_name_prefixes(self):
        import ar_hcdn_actas as A
        self.conn.execute("INSERT INTO ar_members (member_key, chamber, name) VALUES "
                          "('dip/HCDN2000','diputados','NUEZ, JOSE'), "
                          "('dip/HCDN2001','diputados','ESTEVEZ, GABRIELA BEATRIZ')")
        src = AD.source_index([{"id": "HCDN2000", "apellido": "Nu\u00f1ez", "nombre": "Jose"}])
        roster = AD.merge_index(src, A.roster_index(self.conn))
        self.assertEqual(AD.match_name("Nu\u00f1ez, Jose", roster), "dip/HCDN2000")
        self.assertEqual(AD.match_name("Estevez, Gabriela", roster), "dip/HCDN2001")
        self.assertEqual(AD.match_name("Valdes, Eduardo", roster), "dip/HCDN2825")
        self.assertIsNone(AD.match_name("Lopez, Maria", roster))
        self.assertIsNone(AD.match_name("Lopez, Maria Ines", roster))
        self.assertIsNone(AD.match_name("Pendiente de Incorporacion", roster))

    def test_the_weekly_runs_it_on_the_mini_only(self):
        job = open(os.path.join(ROOT, "jobs", "ar-weekly.sh"), encoding="utf-8").read()
        self.assertIn("python3 tools/ar_argdatos.py", job)


if __name__ == "__main__":
    unittest.main()
