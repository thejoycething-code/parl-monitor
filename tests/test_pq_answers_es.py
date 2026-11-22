"""Spain's reader of the Government's answer to a written question
(src/pq_answers_es.py; 23 October 2026: Chris, "Do whatever else is possible
for parity"). The record page is abridged from www.congreso.es's page for
XV 184/041880 and the reply from its registered PDF (núm. reg. 128484),
both read on 23 October 2026."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db  # noqa: E402
from src import pq_answers as pa  # noqa: E402
from src import pq_answers_es as es  # noqa: E402

RECORD_PAGE = """<div class="titular">Medidas previstas para mejorar la atenci&oacute;n a las v&iacute;ctimas
de violencia de g&eacute;nero en la provincia de Badajoz. (184/041880)</div>
<h3>Documentos</h3>
<ul class="documentos">
  <li><a href="/l15p/e12/e_0122517_n_000.pdf" target="_blank">Pregunta</a></li>
  <li><a href="/l15p/e12/e_0128484_n_000.pdf" target="_blank">Contestación</a></li>
</ul>
<h3>
  Autores
</h3>
<ul>
  <li><a href="/busqueda-de-diputados?codParlamentario=299">Cavacasillas Rodríguez, Antonio (GP)</a></li>
  <li><a href="/busqueda-de-diputados?codParlamentario=298">Macías Gata, Alfonso Carlos (GP)</a></li>
</ul>
<h3>Resultado tramitación </h3>
<div class="resultadoTramitacion">Tramitado por completo sin req. acuerdo o decisión</div>
<h3>Tramitación seguida por la iniciativa </h3>
<div class="iniciativaTramitacion">
  Boletín Oficial de las Cortes Generales <i>Publicación</i> desde 23/07/2026 hasta 28/07/2026
  <br>Gobierno <i>Contestación</i> desde 28/07/2026 hasta 23/09/2026 <br><i>Concluido</i> desde 23/09/2026 hasta 05/10/2026
</div>
<h3>Boletines</h3>
<ul class="boletines">
  <li>
    <div>BOCG. Congreso de los Diputados Núm. D-574 de 28/07/2026 <br />Iniciativa</div></td>
    <div><a href="/busqueda-de-publicaciones?_publicaciones_id_texto=(BOCG-15-D-574.CODI.)">texto íntegro</a> |
    <a href="/public_oficiales/L15/CONG/BOCG/D/BOCG-15-D-574.PDF" target="_blank" /><i class="fas fa-file-pdf"></i> PDF</a></div>
  </li>
  <li>
    <div>BOCG. Congreso de los Diputados Núm. D-596 de 05/10/2026 <br />Contestación del Gobierno</div></td>
    <div><a href="/busqueda-de-publicaciones?_publicaciones_id_texto=(BOCG-15-D-596.CODI.)">texto íntegro</a> |
    <a href="/public_oficiales/L15/CONG/BOCG/D/BOCG-15-D-596.PDF" target="_blank" /><i class="fas fa-file-pdf"></i> PDF</a></div>
  </li>
</ul>
<script type="text/javascript">formatListDiarios();</script>"""

UNANSWERED_PAGE = """<h3>Documentos</h3>
<ul class="documentos"><li><a href="/l15p/e13/e_0131000_n_000.pdf">Pregunta</a></li></ul>
<h3>Autores</h3><ul><li><a href="/x">Romero Vilches, María de los Reyes (GVOX)</a></li></ul>
<h3>Tramitación seguida por la iniciativa </h3>
<div>Boletín Oficial de las Cortes Generales <i>Publicación</i> desde 01/10/2026 hasta 06/10/2026
<br>Gobierno <i>Contestación</i> desde 06/10/2026</div>
<h3>Boletines</h3><ul class="boletines"><li><div>BOCG. Congreso de los Diputados Núm. D-598 de 06/10/2026 <br />Iniciativa</div>
<a href="/public_oficiales/L15/CONG/BOCG/D/BOCG-15-D-598.PDF">PDF</a></li></ul>"""

REPLY_PDF = """SECRETARIA DE ESTADO DE
RELACIONES CON LAS CORTES Y
ASUNTOS CONSTITUCIONALES
RESPUESTA DEL GOBIERNO
(184)  PREGUNTA ESCRITA CONGRESO
184/41880
14/07/2026
122517
AUTOR/A: CAVACASILLAS RODRÍGUEZ, Antonio (GP); MACÍAS GATA, Alfonso
Carlos (GP)
RESPUESTA:
En relación con la pregunta de referencia, se indica que la atención directa a las
víctimas de violencia de género corresponde, en el ámbito de sus competencias, a las
comunidades autónomas. En este marco, el Ministerio de Igualdad transfiere fondos a la
Comunidad Autónoma de Extremadura para el desarrollo de las medidas del Pacto de Estado.
Madrid, 23 de septiembre de 2026"""

QUESTION_PDF = """PREGUNTA ESCRITA AL GOBIERNO
TEXTO:
¿Qué medidas tiene previstas el Gobierno para mejorar la atención a las víctimas de
violencia de género en la provincia de Badajoz?"""

ROW = {"key": "XV/184/041880", "question_key": "XV/184/041880", "legislature": "XV",
       "expediente": "184/041880", "date": "2026-07-14",
       "title": "Medidas previstas para mejorar la atención a las víctimas de violencia de género "
                "en la provincia de Badajoz.",
       "asker": "Cavacasillas Rodríguez, Antonio (GP) <br />Macías Gata, Alfonso Carlos (GP)",
       "areas": "[5]"}


def reader_for(pages, pdfs):
    r = es.make_reader(None)
    seen = []

    def get(url, slug):
        seen.append(url)
        return pages[url]

    def pdf(url, slug):
        seen.append(url)
        return pdfs[url.rsplit("/", 1)[-1]]
    r._get, r._pdf, r.seen = get, pdf, seen
    return r


class Parse(unittest.TestCase):
    def test_record_page(self):
        rec = es.parse_record(RECORD_PAGE)
        self.assertEqual(rec["documents"], [
            ("Pregunta", "https://www.congreso.es/l15p/e12/e_0122517_n_000.pdf"),
            ("Contestación", "https://www.congreso.es/l15p/e12/e_0128484_n_000.pdf")])
        self.assertEqual([(b["number"], b["date"], b["label"]) for b in rec["bulletins"]],
                         [("D-574", "2026-07-28", "Iniciativa"),
                          ("D-596", "2026-10-05", "Contestación del Gobierno")])
        self.assertTrue(rec["bulletins"][1]["url"].endswith("/BOCG/D/BOCG-15-D-596.PDF"))
        self.assertEqual(rec["authors"], ["Cavacasillas Rodríguez, Antonio (GP)",
                                          "Macías Gata, Alfonso Carlos (GP)"])
        self.assertEqual(es.government_stage_end(rec["stages"]), "2026-09-23")
        self.assertEqual(es.parse_record("<html><body>Not found</body></html>"), {})

    def test_reply_body_and_date(self):
        self.assertTrue(es.reply_body(REPLY_PDF).startswith("En relación con la pregunta"))
        self.assertEqual(es.reply_date(REPLY_PDF), "2026-09-23")
        self.assertEqual(es.asker_key("Macías Gata, Alfonso Carlos (GP)"), "Macías Gata, Alfonso Carlos")

    def test_record_url_by_expediente(self):
        self.assertTrue(es.record_url("XV", "184/041880").endswith(
            "_iniciativas_legislatura=XV&_iniciativas_id=184%2F041880"))


class Fetch(unittest.TestCase):
    def test_answered_by_the_records_own_reply(self):
        r = reader_for({es.record_url("XV", "184/041880"): RECORD_PAGE},
                       {"e_0122517_n_000.pdf": QUESTION_PDF, "e_0128484_n_000.pdf": REPLY_PDF})
        a = r.fetch(ROW)
        self.assertEqual(a.status, "answered")
        self.assertEqual(a.answered, "2026-09-23")
        self.assertTrue(a.answer_text.startswith("En relación con la pregunta"))
        self.assertTrue(a.question_text.startswith("¿Qué medidas"))
        self.assertEqual(a.asker_id, "Cavacasillas Rodríguez, Antonio")
        self.assertEqual(a.url, "https://www.congreso.es/l15p/e12/e_0128484_n_000.pdf")
        self.assertIn("BOCG D-596 (2026-10-05): Contestación del Gobierno", a.refs)
        self.assertIn("e_0128484_n_000.pdf", a.refs)
        # Never the 2 MB Serie D issue: the record's own reply document only.
        self.assertFalse(any(u.endswith(".PDF") for u in r.seen))

    def test_unanswered(self):
        r = reader_for({es.record_url("XV", "184/045000"): UNANSWERED_PAGE},
                       {"e_0131000_n_000.pdf": QUESTION_PDF})
        a = r.fetch(dict(ROW, key="XV/184/045000", expediente="184/045000"))
        self.assertEqual(a.status, "unanswered")
        self.assertIsNone(a.answer_text)

    def test_a_reply_with_no_text_is_unreadable(self):
        r = reader_for({es.record_url("XV", "184/041880"): RECORD_PAGE},
                       {"e_0122517_n_000.pdf": QUESTION_PDF, "e_0128484_n_000.pdf": ""})
        self.assertEqual(r.fetch(ROW).status, "unreadable")

    def test_not_a_record_is_unreadable(self):
        r = reader_for({es.record_url("XV", "184/041880"): "<html></html>"}, {})
        self.assertEqual(r.fetch(ROW).status, "unreadable")


class Run(unittest.TestCase):
    def test_run_stores_the_answer_for_the_questions_page(self):
        conn = db.init_db(db.connect(":memory:"))
        conn.execute("INSERT INTO es_hist_questions (question_key, legislature, expediente, date, title, "
                     "asker, status, areas, matched_terms, tier) VALUES (?,?,?,?,?,?,?,?,?,?)",
                     (ROW["key"], "XV", "184/041880", "2026-07-14", ROW["title"], ROW["asker"],
                      "Tramitado por completo sin req. acuerdo o decisión", "[5]",
                      '["violencia de género"]', 1))
        r = reader_for({es.record_url("XV", "184/041880"): RECORD_PAGE},
                       {"e_0122517_n_000.pdf": QUESTION_PDF, "e_0128484_n_000.pdf": REPLY_PDF})
        out = pa.run(conn, r, today="2026-10-23", log=lambda *a: None)
        self.assertEqual([o.status for o in out], ["answered"])
        got = conn.execute("SELECT status, answered, key_line FROM pq_answers WHERE cc='es'").fetchone()
        self.assertEqual(got["status"], "answered")
        self.assertEqual(got["answered"], "2026-09-23")
        self.assertTrue(got["key_line"])
        # A second run reads the store, not the site.
        r.seen.clear()
        pa.run(conn, r, today="2026-10-24", log=lambda *a: None)
        self.assertEqual(r.seen, [])


if __name__ == "__main__":
    unittest.main()
