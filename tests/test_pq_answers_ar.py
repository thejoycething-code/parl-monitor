"""Argentina: the Executive's reply to a Senate pedido de informes
(src/pq_answers_ar.py, 25 October 2026: Chris, "fix the 13 readers that stored
nothing").

Inline samples abridged from www.senado.gob.ar expediente pages read on 25
October 2026: S-1801/17 (answered: PE RP 468/18 of 10 January 2019), the reply
P.E. 138/25 (its own page, "JEFATURA DE GABINETE: REMITE RESPUESTA ...") and
S-532/26 (no reply: no PRESIDENCIA/OFICIALES VARIOS table). No network.
"""

import io
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, pq_answers, pq_answers_ar as ar  # noqa: E402

PAGE_ANSWERED = """<span>Datos del Expediente</span>
<h1 >Número de Expediente 1801/17</h1>
  <table class="table table-bordered" summary="Número de Expediente 1801/17" >
     <thead ><tr><th>N°</th><th>Origen</th><th>Tipo</th><th>Extracto</th></tr></thead>
    <tbody>
	<tr>
		<td>1801/17</td>
		<td>   Senado De La Nación
		<td>   Proyecto De Comunicación
		<td>   GIMENEZ: PROYECTO DE COMUNICACION QUE SOLICITA INFORMES SOBRE EL RESULTADO DE LA PRIMERA JORNADA &quot;EDUCAR EN IGUALDAD&quot;.
	</tr>
	</tbody>
	</table>
	<h2 class="h2Chico">PRESIDENCIA/OFICIALES VARIOS</h2>
	<table class="table table-bordered" summary="PRESIDENCIA/OFICIALES VARIOS">
		<thead><tr><th>ORIGEN</th><th>TIPO</th><th>NUMERO</th><th>FECHA</th><th>AR</th></tr></thead>
		<tbody>
			<tr>
				<td>PE</td>
				<td>RP</td>
				<td>468/18</td>
				<td> 10-01-2019 </td>
				<td></td>
			</tr>
			<tr>
				<td>OV</td>
				<td>NT</td>
				<td>12/19</td>
				<td> 01-02-2019 </td>
				<td></td>
			</tr>
		</tbody>
	</table>
	<div role="tabpanel" class="tab-pane" id="textoOriginal">
<a href="/parlamentario/parlamentaria/300001/downloadPdf" target="_blank">Texto Original<span style="display:none">300001</span>
</a></div>"""

PAGE_REPLY = """<span>Datos del Expediente</span>
<h1 >Número de Expediente 468/18</h1>
  <table class="table table-bordered" summary="Número de Expediente 468/18" >
    <tbody>
	<tr>
		<td>468/18</td>
		<td>   Poder Ejecutivo Nacional
		<td>   Respuesta De Presidencia
		<td>   JEFATURA DE GABINETE: REMITE RESPUESTA SOBRE EL RESULTADO DE LA PRIMERA JORNADA &quot;EDUCAR EN IGUALDAD&quot;. (REF.S.1801/17)
	</tr>
	</tbody>
	</table>
	<div role="tabpanel" class="tab-pane" id="textoOriginal">
<a href="/parlamentario/parlamentaria/420924/downloadPdf" target="_blank">Texto Original</a></div>"""

PAGE_UNANSWERED = """<span>Datos del Expediente</span>
  <table class="table table-bordered" summary="Número de Expediente 532/26" >
    <tbody>
	<tr>
		<td>532/26</td>
		<td>   Senado De La Nación
		<td>   Proyecto De Comunicación
		<td>   ROYÓN: PROYECTO DE COMUNICACIÓN QUE SOLICITA INFORMES SOBRE LA OCUPACIÓN DE TERRENOS Y VÍAS FÉRREAS.
	</tr>
	</tbody>
	</table>
	<div role="tabpanel" class="tab-pane" id="textoOriginal">
<a href="/parlamentario/parlamentaria/495645/downloadPdf" target="_blank">Texto Original</a></div>"""

ANSWER = ("Por disposición del Sr. Jefe de Gabinete de Ministros ... me dirijo a usted a fin de "
          "remitirle la respuesta al Pedido de Informes S-1801/2017. La información solicitada puede "
          "ser consultada en el Informe Nº 111 JGM bajo el título Política Educativa.")
QUESTION = ("(S-1801/17) PROYECTO DE COMUNICACION El Senado de la Nación Vería con agrado que el "
            "Poder Ejecutivo Nacional informe sobre el resultado de la primera Jornada.")


class Client:
    def __init__(self, pages):
        self.pages, self.asked = pages, []

    def get_bytes(self, url, feed, slug, **kw):
        self.asked.append(url)
        return self.pages[url]


EXP = "https://www.senado.gob.ar/parlamentario/comisiones/verExp/{0}/S/PC"


def reader(pages):
    r = ar.ArgentinaReader(Client(pages))
    texts = {"https://www.senado.gob.ar/parlamentario/parlamentaria/300001/downloadPdf": QUESTION,
             "https://www.senado.gob.ar/parlamentario/parlamentaria/420924/downloadPdf": ANSWER}

    def pdf(url, slug, ocr=True):
        r.client.asked.append(url)
        return texts[url], "text"
    r._pdf = pdf
    return r


class PageTests(unittest.TestCase):
    def test_replies_and_extracto(self):
        rows = ar.replies(PAGE_ANSWERED)
        self.assertEqual(rows, [{"origin": "PE", "type": "RP", "number": "468/18", "date": "2019-01-10"},
                                {"origin": "OV", "type": "NT", "number": "12/19", "date": "2019-02-01"}])
        self.assertEqual(ar.reply_url(rows[0]),
                         "https://www.senado.gob.ar/parlamentario/comisiones/verExp/468.18/PE/RP")
        self.assertTrue(ar.extracto(PAGE_ANSWERED).startswith("GIMENEZ: PROYECTO DE COMUNICACION"))
        self.assertIn('"EDUCAR EN IGUALDAD"', ar.extracto(PAGE_ANSWERED))
        self.assertEqual(ar.ministry_of(ar.extracto(PAGE_REPLY)), "Jefatura De Gabinete")
        self.assertEqual(ar.original_pdf(PAGE_REPLY),
                         "https://www.senado.gob.ar/parlamentario/parlamentaria/420924/downloadPdf")
        self.assertEqual(ar.replies(PAGE_UNANSWERED), [])

    def test_attachments_are_found(self):
        import pypdf
        inner = io.BytesIO()
        w = pypdf.PdfWriter()
        w.add_blank_page(100, 100)
        w.write(inner)
        outer = io.BytesIO()
        w2 = pypdf.PdfWriter()
        w2.add_blank_page(100, 100)
        w2.add_attachment("S-1801-17.pdf", inner.getvalue())
        w2.add_attachment("nota.txt", b"not a pdf")
        w2.write(outer)
        got = ar.attachments(outer.getvalue())
        self.assertEqual(len(got), 1)
        self.assertTrue(got[0].startswith(b"%PDF-"))
        self.assertEqual(ar.attachments(b"not a pdf"), [])


class FetchTests(unittest.TestCase):
    def test_answered_by_the_page_row_only(self):
        r = reader({EXP.format("1801.17"): PAGE_ANSWERED.encode("utf-8"),
                    "https://www.senado.gob.ar/parlamentario/comisiones/verExp/468.18/PE/RP":
                        PAGE_REPLY.encode("utf-8")})
        a = r.fetch({"key": "S-1801/17", "url": EXP.format("1801.17"), "title": "x", "asker": "Gimenez"})
        self.assertEqual(a.status, "answered")
        self.assertEqual(a.answered, "2019-01-10")
        self.assertEqual(a.ministry, "Jefatura De Gabinete")
        self.assertEqual(a.answer_text, ANSWER)
        self.assertEqual(a.question_text, QUESTION)            # the pedido's own text, not the extracto
        self.assertEqual(a.url, "https://www.senado.gob.ar/parlamentario/parlamentaria/420924/downloadPdf")
        self.assertIn("PE RP 468/18", a.refs)
        self.assertIn("OV NT 12/19", a.refs)                   # listed, never counted
        self.assertNotIn("https://www.senado.gob.ar/parlamentario/comisiones/verExp/12.19/OV/NT",
                         r.client.asked)

    def test_unanswered_reads_one_page(self):
        r = reader({EXP.format("532.26"): PAGE_UNANSWERED.encode("utf-8")})
        a = r.fetch({"key": "S-532/26", "url": EXP.format("532.26"), "title": "t", "asker": "Royón"})
        self.assertEqual(a.status, "unanswered")
        self.assertTrue(a.question_text.startswith("ROYÓN: PROYECTO"))
        self.assertEqual(r.client.asked, [EXP.format("532.26")])

    def test_unreadable_reply_pdf_still_answered(self):
        from src import pq_scan
        r = reader({EXP.format("1801.17"): PAGE_ANSWERED.encode("utf-8"),
                    "https://www.senado.gob.ar/parlamentario/comisiones/verExp/468.18/PE/RP":
                        PAGE_REPLY.encode("utf-8")})

        def pdf(url, slug, ocr=True):
            if ocr:
                raise pq_scan.Unreadable("scanned PDF with no text layer; OCR not available here")
            return QUESTION, "text"
        r._pdf = pdf
        a = r.fetch({"key": "S-1801/17", "url": EXP.format("1801.17"), "title": "x"})
        self.assertEqual((a.status, a.answered, a.answer_text), ("answered", "2019-01-10", None))
        self.assertTrue(any("reply PDF unread" in x for x in a.refs))

    def test_no_page_stored_is_a_gap(self):
        a = reader({}).fetch({"key": "S-1/26", "url": None})
        self.assertEqual(a.status, "unreadable")

    def test_run_stores_the_answer(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        conn.row_factory = sqlite3.Row
        conn.execute("INSERT INTO ar_questions (question_id, kind, date, title, asker, answered, url, "
                     "areas) VALUES (?,?,?,?,?,?,?,?)",
                     ("S-1801/17", "request", "2017-05-31",
                      "Proyecto de comunicación S-1801/17: Que solicita informes sobre Educar en Igualdad",
                      "Gimenez", "untracked", EXP.format("1801.17"), "[12]"))
        r = reader({EXP.format("1801.17"): PAGE_ANSWERED.encode("utf-8"),
                    "https://www.senado.gob.ar/parlamentario/comisiones/verExp/468.18/PE/RP":
                        PAGE_REPLY.encode("utf-8")})
        out = pq_answers.run(conn, r, log=lambda *a: None)
        self.assertEqual([o.status for o in out], ["answered"])
        row = conn.execute("SELECT status, answered, ministry FROM pq_answers WHERE cc='ar' AND "
                           "question_key='S-1801/17'").fetchone()
        self.assertEqual(tuple(row), ("answered", "2019-01-10", "Jefatura De Gabinete"))

    def test_registered_for_the_chamber_step(self):
        import importlib
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        tool = importlib.import_module("pq_answers")
        self.assertIn("ar", tool.countries())


if __name__ == "__main__":
    unittest.main()
