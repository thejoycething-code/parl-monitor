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
            '<span>Citación</span></a><a href="/?cco_documento=61119966-b919-4360-8867-5c07e5fa6db8"><span>Acta</span></a>')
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
                         [("12a2a61a-0331-460d-a830-12c8ef7bb5ef", "SO-008-ACTA-30-11-2026."),
                          ("61119966-b919-4360-8867-5c07e5fa6db8", "Acta")])

    def test_a_date_from_the_label(self):
        self.assertEqual([pe.label_date(x) for x in ("Sexta Ord_2026-10-06-ACTA-SO-006-ZL", "SO-008-ACTA-30-11-2026.",
                                                     "Acta de la Tercera Sesion Ordinaria CCRYRREE 08092026",
                                                     "Acta de la Quinta Sesion Ordinaria CCRYRREE 290926", "Acta")],
                         ["2026-10-06", "2026-11-30", "2026-09-08", "2026-09-29", None])

    def test_the_other_committees_form(self):
        text = ("En Lima, siendo las once horas con catorce minutos del jueves veintinueve de\noctubre de 2026, se reunió la comisión.\n\n"
                "El senador Muñante Barrios señaló que había un error material en la conclusión número uno.\n\n"
                "Participó la senadora Karla Schaefer Cuculiza quien señaló aún con los constantes decretos supremos\nno se avanza.\n\n"
                "La presidenta sometió a consideración de los senadores presentes el acta.\n")
        date, _, turns = pe.acta_parts(text)
        self.assertEqual(date, "2026-10-29")
        self.assertEqual([(t[0], t[1]) for t in turns], [("Muñante Barrios", None), ("Karla Schaefer Cuculiza", None)])
        self.assertEqual(pe.label_date("Acta Segunda Sesión Ordinaria Comisión 01sept26"), "2026-09-01")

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
        # the acta is listed twice under two ids: both are read once, and stored once
        self.assertEqual(text.call_count, 2)
        rows = conn.execute("SELECT speech_id, date, chamber, speaker, party, role FROM pe_speeches").fetchall()
        self.assertEqual(rows, [("senado/comision/constitucion-reglamento-relaciones-exteriores/2026-11-24#1",
                                 "2026-11-24", "Senado", "Alcorta Suero", "RP", "member")])


    def test_a_copy_the_first_reader_kept_is_not_stored_again(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        pe.cs.ensure_schema(conn, "pe")
        pe.cs.mark_read(conn, "pe", "senado/comision/12a2a61a-0331-460d-a830-12c8ef7bb5ef", "committees",
                        "2026-11-24", "pe-k1", 2, 1, 300, "2026-12-19")
        client = mock.Mock()
        client.get_bytes.side_effect = lambda url, *a, **k: (
            LISTING if url.endswith("/comisiones/2026/") else SITTINGS if url.endswith("/sesiones/") else "%PDF").encode()
        run = pe.cs.Run("pe", conn, client, "2026-12-19", "2026-07-26", drain.Budget(600),
                        pe.cs.load_taxonomies("pe"), log=lambda *a: None)
        with mock.patch.object(pe, "pdf_text", return_value=ACTA) as text:
            pe.committees(run)
        self.assertEqual(text.call_count, 1)                  # the other copy, read and found the same
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM pe_speeches").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
