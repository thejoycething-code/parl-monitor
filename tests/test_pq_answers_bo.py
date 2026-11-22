"""Bolivia's reader of the executive's reply to a Senate petición de informe
escrito (src/pq_answers_bo.py, 20 October 2026). Page texts abridged from the
OCR layer of the Senate's answer bundles for P.I.E. 980/2025-2026 (Ministerio
de Hidrocarburos y Energías) and 985/2025-2026 (INRA via the Presidencia),
fetched 20 October 2026. No network."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db  # noqa: E402
from src import latam  # noqa: E402
from src import pq_answers as pa  # noqa: E402
from src import pq_answers_bo as bo  # noqa: E402

URL = "https://apisi.senado.gob.bo/images/a2c715e1-0e9f-415d-aed6-a419916e0508_1789759492.pdf"

SENATE_LETTER = """:\\ | M
La Paz, 13 de mayo de 2026
CITE: P.l.E. NO 980/2025-2026
Señor
Lic. Rodrigo Paz Pereira
EXCMO. PRESIDENTE CONSTITUCIONAL
Señor Presidente:
De conformidad a lo dispuesto por el numeral 17, parágrafo 1 del artículo 158 de la Constitución
Política del Estado y los artículos 141, 142 y 144 del Reglamento General de la Cámara de
Senadores, nos permitimos transcribir la Petición de Informe Escrito, presentada por la
Senadora Tomasa Yarhui Jacome, quien solicita al Ministro de Hidrocarburos y Energías,
responda el siguiente cuestionario. 1. Qué Resolución Ministerial autoriza a YPFB a pagar
reparaciones de vehículos particulares por combustible de mala calidad?"""
SENATE_LETTER_2 = """11. Remita informes de laboratorio de ANH e YPFB que prueben la mala calidad del
combustible, con fechas y parámetros fuera de norma, desde noviembre de 2025 a la fecha."""
COVER = """Señor
Sen. Diego E.
PRESIDENTE DE LA CÁMARA DE SENADORES
ASAMBLEA LEGISLATIVA PLURINACIONAL
De mi mayor consideración:
Por instrucción del Presidente Constitucional del Estado Plurinacional de Bolivia, cumplo con
remitir a fojas catorce (14) nota con CITE MHE-DGAJ-UAJ/2026-1145 del Ministerio de
Hidrocarburos y Energías, en respuesta a la Petición de Informe Escrito N° 980/2025-2026."""
REPLY = """MINISTERIO DE HIDROCARBUROS Y ENERGÍAS
RESPUESTA A PETICIÓN DE INFORME ESCRITO N' 980/2025-2026
1. Qué Resolución Ministerial, Decreto o norma autoriza a YPFB a pagar reparaciones de
vehículos particulares? Respuesta. - Yacimientos Petrolíferos Fiscales Bolivianos informa que
los pagos se realizaron en el marco del Baremo de compensación de daños aprobado por su
Directorio, sin que exista una Resolución Ministerial específica para el efecto, y que los
montos fueron cubiertos con recursos propios de la empresa estatal."""


class FakeClient:
    def __init__(self, data=b"%PDF-1.4 fake"):
        self.data, self.asked = data, []

    def get_bytes(self, url, feed, slug, **kw):
        self.asked.append(url)
        return self.data


def row(**kw):
    r = {"key": "senado/PIE 980/2025-2026", "question_key": "senado/PIE 980/2025-2026",
         "date": "2026-05-19", "summary": "Pagos de YPFB por combustible de mala calidad",
         "addressee": "Órgano Ejecutivo / Ministro de Hidrocarburos y Energías",
         "areas": "[3]", "askers": '["Tomasa Yarhui Jacome"]', "asker_keys": '["senado/90"]',
         "answered": "2026-09-14", "answer_url": URL, "doc_url": None, "url": None}
    r.update(kw)
    return r


class ParseTests(unittest.TestCase):
    def test_cite(self):
        self.assertEqual(bo.cite_of(SENATE_LETTER), (980, "2025-2026"))
        self.assertEqual(bo.cite_of("CITE: P.I.E. N° 1039/2025-2026"), (1039, "2025-2026"))
        self.assertIsNone(bo.cite_of("277/ /2 zr/(}zr'?¿r¿"))

    def test_split_at_the_cover_note(self):
        q, a = bo.split_bundle([SENATE_LETTER, SENATE_LETTER_2, COVER, REPLY])
        self.assertEqual(q, [SENATE_LETTER, SENATE_LETTER_2])
        self.assertEqual(a, [COVER, REPLY])

    def test_split_at_a_direct_reply(self):
        q, a = bo.split_bundle([SENATE_LETTER, REPLY])
        self.assertEqual(a, [REPLY])

    def test_no_reply_page_found(self):
        q, a = bo.split_bundle([SENATE_LETTER, "otra página sin encabezado"])
        self.assertEqual(q, [SENATE_LETTER])


class FetchTests(unittest.TestCase):
    def setUp(self):
        self._pages = bo.pdf_pages

    def tearDown(self):
        bo.pdf_pages = self._pages

    def reader(self, pages, data=b"%PDF-1.4 fake"):
        bo.pdf_pages = lambda data: pages
        return bo.BoliviaReader(FakeClient(data))

    def test_answered(self):
        r = self.reader([SENATE_LETTER, SENATE_LETTER_2, COVER, REPLY])
        a = r.fetch(row())
        self.assertEqual(a.status, "answered")
        self.assertEqual(a.answered, "2026-09-14")
        self.assertIn("Baremo de compensación", a.answer_text)
        self.assertTrue(a.answer_text.startswith("Señor"))
        self.assertIn("cuestionario", a.question_text)
        self.assertEqual(a.asker, "Tomasa Yarhui Jacome")
        self.assertEqual(a.asker_id, "senado/90")
        self.assertEqual(a.ministry, "Órgano Ejecutivo / Ministro de Hidrocarburos y Energías")
        self.assertIn("cite 980/2025-2026", a.refs)
        self.assertEqual(r.client.asked, [URL])

    def test_wrong_bundle_is_unreadable(self):
        a = self.reader([SENATE_LETTER.replace("980/2025", "981/2025"), COVER, REPLY]).fetch(row())
        self.assertEqual(a.status, "unreadable")
        self.assertIn("981/2025-2026", a.reason)

    def test_illegible_cite_accepted_on_the_link(self):
        a = self.reader([SENATE_LETTER.replace("CITE: P.l.E. NO 980/2025-2026", "zr/(}"), COVER,
                         REPLY]).fetch(row())
        self.assertEqual(a.status, "answered")
        self.assertIn("cite unread", a.refs)

    def test_unanswered_fetches_nothing(self):
        r = self.reader([])
        a = r.fetch(row(answer_url=None, answered=None))
        self.assertEqual(a.status, "unanswered")
        self.assertEqual(r.client.asked, [])

    def test_not_a_pdf(self):
        a = self.reader([REPLY], data=b"<html>").fetch(row())
        self.assertEqual(a.status, "unreadable")

    def test_foreign_host_refused(self):
        a = self.reader([REPLY]).fetch(row(answer_url="https://example.org/x.pdf"))
        self.assertEqual(a.status, "unreadable")


class StoreTests(unittest.TestCase):
    def test_candidates_are_senate_rows_on_our_ground(self):
        conn = db.init_db(db.connect(":memory:"))
        ins = ("INSERT INTO bo_questions (question_key, chamber, date, summary, areas, answer_url) "
               "VALUES (?,?,?,?,?,?)")
        conn.execute(ins, ("senado/PIE 980/2025-2026", "senado", "2026-05-19", "x", "[3]", URL))
        conn.execute(ins, ("senado/PIE 981/2025-2026", "senado", "2026-05-19", "y", "[]", URL))
        conn.execute(ins, ("diputados/PIE 957/2024-2025", "diputados", "2025-09-01", "z", "[3]", None))
        conn.commit()
        got = bo.BoliviaReader(None).candidates(conn)
        self.assertEqual([g["key"] for g in got], ["senado/PIE 980/2025-2026"])

    def test_the_latam_edition_shows_the_answer_line(self):
        conn = db.init_db(db.connect(":memory:"))
        conn.execute("INSERT INTO bo_questions (question_key, chamber, date, summary, addressee, "
                     "askers, areas, tier, answered) VALUES (?,?,?,?,?,?,?,?,?)",
                     ("senado/PIE 980/2025-2026", "senado", "2026-05-19", "Pagos de YPFB",
                      "Ministro de Hidrocarburos", '["Tomasa Yarhui Jacome"]', "[3]", 1, "2026-09-14"))
        pa.store(conn, "bo", "senado/PIE 980/2025-2026", pa.Answer(
            "answered", answer_text=REPLY, answered="2026-09-14", ministry="Ministro de Hidrocarburos",
            language="es"), today="2026-10-20")
        conn.execute("UPDATE pq_answers SET key_line=? WHERE cc='bo'",
                     ("los montos fueron cubiertos con recursos propios de la empresa estatal",))
        conn.commit()
        items = [i for i in latam.country_items(conn, "bo", "2026-05-01", "2026-05-31")
                 if i["kind"] == "question"]
        self.assertEqual(len(items), 1)
        self.assertTrue(any(l.startswith("Answered on") and "recursos propios" in l
                            for l in items[0]["lines"]), items[0]["lines"])


if __name__ == "__main__":
    unittest.main()
