"""The Jefe de Gabinete's informes from the Cámara's copies (13 November 2026),
built blind: the index's links, the PREGUNTA/RESPUESTA split, the store, and
AR4 (Mac Mini only)."""

import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import ar_jgm_informes as jgm  # noqa: E402
from src import chamber_store as cs, db  # noqa: E402

INDEX_PAGE = """<html><body><table>
<tr><td>145</td><td>23/04/2025</td><td><a href="/dependencias/x/informe_145.pdf">descargar</a></td></tr>
<tr><td><a href="https://www3.hcdn.gob.ar/dependencias/secparl/dgral_info_parlamentaria/dip/informes/informe_142.pdf">Informe N° 142</a></td></tr>
<tr><td><a href="https://www3.hcdn.gob.ar/dependencias/secparl/dgral_info_parlamentaria/dip/informes/informe-32.pdf">32</a></td></tr>
<tr><td><a href="https://example.org/informe_150.pdf">elsewhere</a></td></tr>
<tr><td><a href="https://www3.hcdn.gob.ar/x/Informe-89-Senadores.pdf">Informe 89</a></td></tr>
</table></body></html>"""

INFORME = """INFORME N° 145
JEFATURA DE GABINETE DE MINISTROS
Honorable Cámara de Diputados de la Nación
23 de abril de 2025

BLOQUE UNIÓN POR LA PATRIA
PREGUNTA N° 1
Informe sobre la cantidad de prácticas de aborto realizadas en 2024.
RESPUESTA
El Ministerio de Salud informa que se registraron los datos del aborto en el sistema.

PREGUNTA N° 2
Informe sobre las obras viales en la provincia.
RESPUESTA
Las obras continúan.

BLOQUE PRO
PREGUNTA N° 3
¿Qué medidas prevé respecto de la educación sexual integral en las escuelas?
"""


class IndexTests(unittest.TestCase):
    def test_links_by_number_on_hcdn_hosts_only(self):
        links = jgm.informe_links(INDEX_PAGE)
        self.assertEqual(sorted(links), [32, 89, 142, 145])
        self.assertTrue(links[145].startswith("https://www.hcdn.gob.ar/"))
        self.assertNotIn(150, links)

    def test_due_newest_first_back_to_2010(self):
        links = {32: "a", 89: "b", 142: "c", 145: "d"}
        self.assertEqual(jgm.due(links, {}), [145, 142])
        self.assertEqual(jgm.due(links, {"145": {}}), [142, 89])
        self.assertEqual(jgm.due(links, {"145": {}, "142": {}, "89": {}}), [])


class ParseTests(unittest.TestCase):
    def test_questions_answers_and_blocs(self):
        got = jgm.questions_in(INFORME)
        self.assertEqual([g["n"] for g in got], [1, 2, 3])
        self.assertEqual(got[0]["bloc"], "UNIÓN POR LA PATRIA")
        self.assertIn("aborto", got[0]["question"])
        self.assertTrue(got[0]["answer"].startswith("El Ministerio de Salud"))
        self.assertNotIn("BLOQUE PRO", got[1]["answer"])
        self.assertEqual(got[2]["bloc"], "PRO")
        self.assertIsNone(got[2]["answer"])

    def test_date(self):
        self.assertEqual(jgm.informe_date(INFORME, "2026-11-13"), "2025-04-23")
        self.assertEqual(jgm.informe_date("no date", "2026-11-13"), "2026-11-13")


class StoreTests(unittest.TestCase):
    def test_on_ground_questions_with_answers(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        conn.row_factory = sqlite3.Row
        cs.ensure_schema(conn, ["ar"])
        items = jgm.questions_in(INFORME)
        kept = jgm.store(conn, 145, "https://www3.hcdn.gob.ar/x/informe_145.pdf", "2025-04-23",
                         items, cs.load_taxonomies("ar"), "2026-11-13", log=lambda *a: None)
        rows = {r["question_id"]: dict(r) for r in conn.execute("SELECT * FROM ar_questions")}
        self.assertIn("JGM-145-1", rows)
        self.assertNotIn("JGM-145-2", rows)                 # roads: not our ground
        self.assertEqual(kept, len(rows))
        self.assertEqual(rows["JGM-145-1"]["kind"], "jgm-informe")
        self.assertEqual(rows["JGM-145-1"]["answered"], "2025-04-23")
        self.assertEqual(rows["JGM-145-1"]["asker"], "UNIÓN POR LA PATRIA")
        ans = conn.execute("SELECT status, answer_text, reader_version FROM pq_answers "
                           "WHERE cc='ar' AND question_key='JGM-145-1'").fetchone()
        self.assertEqual(ans["status"], "answered")
        self.assertIn("Ministerio de Salud", ans["answer_text"])
        self.assertEqual(ans["reader_version"], jgm.READER)

    def test_senate_reader_skips_informe_rows(self):
        from src import pq_answers_ar
        conn = db.init_db(sqlite3.connect(":memory:"))
        cs.ensure_schema(conn, ["ar"])
        conn.execute("INSERT INTO ar_questions (question_id, kind, areas) VALUES "
                     "('JGM-1-1', 'jgm-informe', '[\"abortion\"]'), "
                     "('S-1/26', 'request', '[\"abortion\"]')")
        keys = [r["key"] for r in pq_answers_ar.ArgentinaReader(None).candidates(conn)]
        self.assertNotIn("JGM-1-1", keys)


class WiringTests(unittest.TestCase):
    def test_mini_only(self):
        job = open(os.path.join(ROOT, "jobs", "ar-weekly.sh"), encoding="utf-8").read()
        lines = [l for l in job.splitlines() if "ar_jgm_informes.py" in l and "python3" in l]
        self.assertEqual(len(lines), 1)
        before = job[:job.index(lines[0])]
        self.assertIn('if [ "${GITHUB_ACTIONS:-}" != "true" ]; then', before.rsplit("\nfi\n", 1)[-1])
        # 15 December 2026: no GitHub half any more (the Jefatura's list is not
        # an hcdn host); held weeks read it with --no-hcdn.
        half = job.split('if [ "${AR_GITHUB_HALF:-}" = "true" ]; then', 1)[1].split("\nfi\n", 1)[0]
        self.assertNotIn("ar_jgm_informes.py", half)
        self.assertIn("--no-hcdn", before.rsplit("\nfi\n", 1)[-1])
        os.environ["GITHUB_ACTIONS"] = "true"
        os.environ.pop("AR_HCDN_HALF", None)
        try:
            self.assertEqual(jgm.main(["--db", "/nonexistent/x.db"]), 0)
        finally:
            del os.environ["GITHUB_ACTIONS"]


CSV = ('"filtro-año Año","filtro-cámara Cámara","numero Número","Observaciones Observaciones","btn-Informe Informe"\n'
       '"2026","Diputados","146","","https://www.argentina.gob.ar/sites/default/files/informe_jgm_n_146.pdf"\n'
       '"2023","Diputados","137","Parte n°1","https://www.argentina.gob.ar/sites/default/files/informe_137_-_hcdn-parte_1.pdf"\n'
       '"2023","Diputados","137","Parte n°2","https://www.argentina.gob.ar/sites/default/files/informe_137_-_hcdn-_parte_2.pdf"\n'
       '"2010","Senadores","77","","https://www.argentina.gob.ar/sites/default/files/2021/12/Informe%2077%20-%20Senado.pdf"\n'
       '"2010","Senadores","76","","https://example.org/x.pdf"\n')

OLD = """INFORME DEL JEFE DE GABINETE DE MINISTROS
INFORME Nº 78
SEPTIEMBRE DE 2010
NUEVO ENCUENTRO POPULAR Y SOLIDARIO
Preguntas 1 a 2
PRO
Preguntas 3 a 3

1. ¿Cuál es la evaluación del programa de aborto no punible?
RESPUESTA: MINISTERIO DE SALUD
El protocolo se aplica.
1. Primer punto de la respuesta que no es una pregunta.
2. ¿Qué plazo se prevé para la reglamentación?
RESPUESTA: MINISTERIO DEL INTERIOR
Antes del 31 de diciembre de 2010.
3. Sírvase informar sobre la eutanasia.
RESPUESTA: MINISTERIO DE SALUD
No hay proyecto.
"""


class JefaturaTests(unittest.TestCase):
    """15 December 2026: the Jefatura's own list and the older layout."""

    def test_list_keeps_parts_years_and_its_own_host(self):
        links, years = jgm.jefatura_links(CSV)
        self.assertEqual(sorted(links), [77, 137, 146])
        self.assertEqual(len(links[137]), 2)
        self.assertEqual(years[146], 2026)

    def test_older_layout_numbers_blocs_and_cover_month(self):
        items = jgm.parse_questions(OLD)
        self.assertEqual([i["n"] for i in items], [1, 2, 3])
        self.assertEqual(items[0]["bloc"], "NUEVO ENCUENTRO POPULAR Y SOLIDARIO")
        self.assertEqual(items[2]["bloc"], "PRO")
        self.assertTrue(items[0]["answer"].startswith("MINISTERIO DE SALUD"))
        self.assertEqual(jgm.informe_date(OLD, "X", 2010), "2010-09-01")

    def test_date_without_cover_is_a_late_date_of_the_year(self):
        text = "x " * 2000 + "el 20 de julio de 2021, el 9 de octubre de 2021, hasta el 31 de diciembre de 2030"
        self.assertEqual(jgm.informe_date(text, "X", 2021), "2021-07-20")
        self.assertEqual(jgm.informe_date("nada", "X", 2021), "2021-01-01")

    def test_read_marks_round_trip(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        jgm.mark_read(conn, 100, {"reader": jgm.READER, "questions": 3}, "2026-12-15")
        self.assertIn("100", jgm.read_marks(conn))


if __name__ == "__main__":
    unittest.main()


class AnswersOnlyLayoutTest(unittest.TestCase):
    """N° 109-124 print a topic heading, 'PREGUNTA N° x' and the answer only."""

    def test_heading_is_question_body_is_answer(self):
        import ar_jgm_informes as j
        parts = []
        for n in range(1, 25):
            parts.append("\nTema numero {0}\nPREGUNTA N° {1}\nSe informa que el asunto {0} "
                         "esta en tramite.\n".format(n, 400 + n))
        items = j.parse_questions("".join(parts))
        self.assertEqual(len(items), 24)
        self.assertTrue(all(i["answer"] for i in items))
        self.assertTrue(items[0]["question"].startswith("Tema numero 1:"))
        self.assertNotIn("Tema numero 2", items[0]["answer"])


class MissingInformeTest(unittest.TestCase):
    def test_404_skips_and_goes_on(self):
        import ar_jgm_informes as j
        from src.http import FetchError
        import urllib.error

        class C:
            def allowed(self, url):
                return True

            def get_bytes(self, *a, **k):
                raise FetchError("u", "f", "s", 1, urllib.error.HTTPError("u", 404, "nf", {}, None))
        r = j.Run(None, C(), "2026-12-15", log=lambda *a: None)
        self.assertIs(r.fetch("https://www.argentina.gob.ar/x.pdf", "s", "informe N° 88"), j.MISSING)


class CleanUpTest(unittest.TestCase):
    """15 December 2026: misread rows marked replaced, wrong sheet years, date bound."""

    def test_sane_years_drops_out_of_order(self):
        self.assertEqual(jgm.sane_years({83: 2014, 84: 2017, 85: 2014}), {83: 2014, 85: 2014})

    def test_date_bound(self):
        text = "1 de mayo de 2019 y 20 de diciembre de 2019"
        self.assertEqual(jgm.latest_date_in_year(text, 2019, "2019-06-01"), "2019-05-01")

    def test_current(self):
        self.assertTrue(jgm.current("130", {"reader": jgm.READER, "questions": 2613}))
        self.assertFalse(jgm.current("110", {"reader": "jgm-2"}))
        self.assertFalse(jgm.current("130", {"reader": "jgm-1"}))

    def test_retire_marks_not_deletes(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE ar_questions (question_id TEXT PRIMARY KEY, kind TEXT, areas TEXT, "
                     "matched_terms TEXT)")
        for k in ("JGM-110-1", "JGM-110-2", "JGM-111-1"):
            conn.execute("INSERT INTO ar_questions VALUES (?, 'jgm-informe', '[\"x\"]', '[]')", (k,))
        self.assertEqual(jgm.retire(conn, 110, {"JGM-110-1"}, log=lambda *a: None), 1)
        rows = dict(conn.execute("SELECT question_id, kind FROM ar_questions").fetchall())
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows["JGM-110-2"], jgm.KIND_REPLACED)
        self.assertEqual(rows["JGM-111-1"], "jgm-informe")


class NMarkLayoutTest(unittest.TestCase):
    def test_n93_layout(self):
        parts = []
        for n in range(1, 25):
            parts.append("\nN°{0}\nBloque Avanzar San Luis\nMinisterio de Salud\nPregunta sobre {0}?\n"
                         "RESPUESTA\nSe informa {0}.\n".format(n))
        items = jgm.parse_questions("".join(parts))
        self.assertEqual(len(items), 24)
        self.assertEqual(items[0]["bloc"], "Avanzar San Luis")
        self.assertIn("Pregunta sobre 1?", items[0]["question"])
        self.assertEqual(items[0]["answer"], "Se informa 1.")

    def test_short_read_is_redone(self):
        self.assertFalse(jgm.current("93", {"reader": "jgm-2", "questions": 4}))
        self.assertTrue(jgm.current("130", {"reader": jgm.READER, "questions": 2613}))


class IndexFirstLayoutTest(unittest.TestCase):
    """N° 82-87 (2013-14): a topic index numbered 1..n, then the body from 1;
    some answers printed far from their question (N° 84)."""

    def test_index_then_body(self):
        idx = "".join("{0}. TEMA {0}\n".format(n) for n in range(1, 30))
        body = "".join("\n{0}. TEMA {0}\n¿Pregunta larga numero {0} sobre el asunto?\nRESPUESTA:\n"
                       "Se informa {0}.\n".format(n) for n in range(1, 30))
        items = jgm.parse_questions(idx + "\n\n" + body)
        self.assertEqual(len(items), 29)
        self.assertTrue(all(i["answer"] for i in items))

    def test_anchored_out_of_order(self):
        parts = []
        for n in list(range(1, 15)) + list(range(30, 40)) + list(range(15, 30)):
            parts.append("\n{0}) ¿Pregunta {0}?\nRESPUESTA:\nSe informa {0}.\n".format(n))
        got = jgm.questions_anchored("".join(parts))
        self.assertEqual(sorted(i["n"] for i in got), list(range(1, 40)))
        self.assertEqual(got[0]["answer"], "Se informa 1.")

    def test_dashed_layout(self):
        parts = ["\nPREAMBULO\n"]
        for n in list(range(1, 12)) + list(range(1, 8)) + list(range(12, 30)):
            parts.append("\n{0}- ¿Pregunta numero {0} del senador?\nRESPUESTA\n\nSe informa {0}.\n".format(n))
        items = jgm.parse_questions("".join(parts))
        self.assertEqual(len(items), 36)
        self.assertEqual(items[11]["n"], 1)
        self.assertEqual(items[0]["answer"], "Se informa 1.")

    def test_only_83_redone_from_jgm5(self):
        self.assertFalse(jgm.current("83", {"reader": "jgm-5", "questions": 43}))
        self.assertTrue(jgm.current("84", {"reader": "jgm-5", "questions": 643}))

    def test_redo_82_87(self):
        self.assertFalse(jgm.current("87", {"reader": "jgm-3", "questions": 78}))
        self.assertTrue(jgm.current("110", {"reader": jgm.READER, "questions": 377}))


class PdfDateTest(unittest.TestCase):
    def test_made_wins_in_its_year(self):
        self.assertEqual(jgm.informe_date("sin fecha", "X", 2023, None, "2023-03-28"), "2023-03-28")

    def test_remade_file_ignored(self):
        self.assertEqual(jgm.informe_date("sin fecha", "X", 2014, None, "2016-10-31"), "2014-01-01")
