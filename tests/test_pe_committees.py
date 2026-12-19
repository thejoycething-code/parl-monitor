"""Peru: the Senate committees' actas (19 December 2026). No network."""
import os
import sqlite3
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import pe_chamber as pe  # noqa: E402
from src import db, drain  # noqa: E402

LISTING = ('<a href="https://senado.congreso.gob.pe/comisiones/2026/">x</a>'
           '<a href="https://senado.congreso.gob.pe/comisiones/2026/constitucion-reglamento-relaciones-exteriores/">C</a>')
# As the sittings page prints a document (cut short).
SITTINGS = ('<h3>Actas de sesiones anteriores, para su aprobación</h3><ul><li><a href="/?cco_documento='
            '12a2a61a-0331-460d-a830-12c8ef7bb5ef" target="_blank"><svg viewBox="0 0 24 24"><path d="M14 3"/></svg>'
            '<span>SO-008-ACTA-30-11-2026.</span><span class="screen-reader-text"> (PDF, se abre en una pestaña '
            'nueva)</span></a></li></ul><a href="/?cco_documento=7f03e956-b051-4d68-9b22-918f595b1758"><span>Sumilla '
            'de Documentos recibidos</span></a><a href="/?cco_documento=f00fdc68-12e6-4465-bf08-733d186c963a">'
            '<span>Citación</span></a>')
# As pdftotext gives an acta (cut short).
ACTA = """                          COMISIÓN DE CONSTITUCIÓN,
                     REGLAMENTO Y RELACIONES EXTERIORES
                        Periodo Anual de Sesiones 2026-2027
                                         ACTA
                          Lima, martes 24 de noviembre de 2026
Seguido, el señor presidente ofreció la palabra para informes de los señores senadores,
registrándose las siguientes intervenciones.
La señora senadora Alcorta Suero (RP) informó sobre la objeción de conciencia frente al
aborto de los médicos. Pág. 2 de 8
COMISIÓN DE CONSTITUCIÓN, REGLAMENTO Y RELACIONES EXTERIORES
y pidió que se trate.
El señor senador Morales Ramírez (JPP) informó que el plan de trabajo de la Liga
Perú-Cuba se aprobó.
El señor presidente sometió a votación el acta.
"""


class PartsTests(unittest.TestCase):
    def test_the_listing_and_the_actas(self):
        self.assertEqual(pe.senate_committees(LISTING), [("2026", "constitucion-reglamento-relaciones-exteriores")])
        self.assertEqual(pe.committee_actas(SITTINGS),
                         [("12a2a61a-0331-460d-a830-12c8ef7bb5ef", "SO-008-ACTA-30-11-2026.")])

    def test_an_acta(self):
        date, committee, said = pe.acta_parts(ACTA)
        self.assertEqual((date, committee), ("2026-11-24", "COMISIÓN DE CONSTITUCIÓN, REGLAMENTO Y RELACIONES EXTERIORES"))
        self.assertEqual([(n, p) for n, p, _t in said], [("Alcorta Suero", "RP"), ("Morales Ramírez", "JPP")])
        # the page's foot and running head are dropped; the chair's line is never anyone's turn
        self.assertEqual(said[0][2], "La señora senadora Alcorta Suero (RP) informó sobre la objeción de "
                                     "conciencia frente al aborto de los médicos. y pidió que se trate.")
        self.assertTrue(said[1][2].endswith("Perú-Cuba se aprobó."))


class StepTests(unittest.TestCase):
    def test_an_acta_is_read_once(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        pe.cs.ensure_schema(conn, "pe")
        client = mock.Mock()
        client.get_bytes.side_effect = lambda url, *a, **k: (
            LISTING if url.endswith("/comisiones/2026/") else SITTINGS if url.endswith("/sesiones/") else "%PDF").encode()
        run = pe.cs.Run("pe", conn, client, "2026-12-19", "2026-07-26", drain.Budget(600),
                        pe.cs.load_taxonomies("pe"), log=lambda *a: None)
        with mock.patch.object(pe, "pdf_text", return_value=ACTA) as text:
            pe.committees(run)
            pe.committees(run)
        self.assertEqual(text.call_count, 1)
        rows = conn.execute("SELECT speech_id, date, chamber, speaker, party, role FROM pe_speeches").fetchall()
        self.assertEqual(rows, [("senado/comision/12a2a61a-0331-460d-a830-12c8ef7bb5ef#1", "2026-11-24", "Senado",
                                 "Alcorta Suero", "RP", "member")])


if __name__ == "__main__":
    unittest.main()
