"""Brazil's reader of the minister's reply to a request for information
(src/pq_answers_br.py, 19 October 2026). Samples abridged from the Câmara's
open-data API and the Ofícios it links (RIC 1641/2026, RIC 5657/2025)."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import chamber_store as cs  # noqa: E402
from src import db  # noqa: E402
from src import pq_answers as pa  # noqa: E402
from src import pq_answers_br as br  # noqa: E402

API = br.API


def step(day, seq, code, desc, despacho, url=None):
    return {"dataHora": day, "sequencia": seq, "codTipoTramitacao": code,
            "descricaoTramitacao": desc, "despacho": despacho, "url": url}


PRESENTED = step("2026-06-01T15:20", 1, "100", "Apresentação de Proposição",
                 "Apresentação do RIC n. 1641/2026 (Requerimento de Informação), pelo Deputado "
                 "Albuquerque (REPUBLIC/RR), que \"Solicita informações ...\".")
SENT = step("2026-06-24T00:00", 16, "138", "Remessa a Ministério",
            "Remessa por meio do Ofício 1ªSec/RI/E nº 345 /2026, ao Ministro .",
            "https://www.camara.leg.br/proposicoesWeb/prop_mostrarintegra?codteor=3152209")
PRAZO = step("2026-06-24T00:00", 17, "350", "Abertura de Prazo",
             "Prazo para Resposta Externas (de 25/06/2026 a 24/07/2026)")
REPLY = step("2026-07-24T00:00", 18, "162", "Recebimento de Resposta",
             "Recebimento de resposta conforme Ofício nº 730/2026/ASPAR/MS, de 2026, do "
             "Ministério da Saúde.",
             "https://www.camara.leg.br/proposicoesWeb/prop_mostrarintegra?codteor=3167304")

REQUEST_PDF = """REQUERIMENTO DE INFORMAÇÃO nº de, 2026.
(Do Senhor Albuquerque)
Solicita informações ao Excelentíssimo Ministro de Estado da Saúde sobre os
investimentos federais e indicadores de atendimento na área da saúde.
*CD266926514000* RIC n.1641/2026
Apresentação: 01/06/2026 15:20:13.023 - Mesa
Assinado eletronicamente pelo(a) Dep. Albuquerque
Para verificar a assinatura, acesse https://infoleg-autenticidade-assinatura.camara.leg.br/CD266926514000
3. Indicadores de Partos: Informar o quantitativo de partos realizados na rede pública."""

REPLY_PDF = """Ministério da Saúde
Assessoria Especial de Assuntos Parlamentares e Federativos
OFÍCIO Nº 730/2026/ASPAR/MS
Brasília, 24 de julho de 2026.
A Sua Excelência o Senhor
Deputado Federal Carlos Veras
Referência: Requerimentos de Informação nºs 1517, 1641 e 1645, todos de 2026
Senhor Primeiro-Secretário,
1. Cumprimentando-o cordialmente, sirvo-
me do presente para encaminhar as informações prestadas pelas áreas técnicas.
2. Em 2025 foram realizados 412 partos normais e 198 cesarianas no município.
Atenciosamente,
ALEXANDRE ROCHA SANTOS PADILHA
Ministro de Estado da Saúde
Documento assinado eletronicamente por Alexandre Rocha Santos Padilha,
Ministro de Estado da Saúde, em 24/07/2026, às 15:40, conforme horário oficial de Brasília"""


class FakeClient:
    def __init__(self, json_by_path):
        self.json = json_by_path
        self.asked = []

    def get_json(self, url, feed, slug, *a, **k):
        self.asked.append(url)
        return {"dados": self.json[url[len(API):]]}


def reader_for(tram, detail=None, pdfs=None):
    detail = detail or {"siglaTipo": "RIC", "numero": 1641, "ano": 2026,
                        "urlInteiroTeor": "https://www.camara.leg.br/proposicoesWeb/"
                                          "prop_mostrarintegra?codteor=3140216"}
    client = FakeClient({
        "/proposicoes/2629450": detail,
        "/proposicoes/2629450/autores": [
            {"nome": "Albuquerque", "ordemAssinatura": 1,
             "uri": "https://dadosabertos.camara.leg.br/api/v2/deputados/220538"}],
        "/proposicoes/2629450/tramitacoes": tram})
    r = br.make_reader(client)
    pdfs = pdfs if pdfs is not None else {"3140216": REQUEST_PDF, "3167304": REPLY_PDF}
    r._pdf = lambda url, slug, before=0: pdfs[url.rsplit("=", 1)[-1]]
    return r


ROW = {"key": "RIC 1641/2026",
       "url": "https://www.camara.leg.br/proposicoesWeb/fichadetramitacao?idProposicao=2629450"}


class Parsing(unittest.TestCase):
    def test_steps_give_reply_due_and_sending(self):
        got = br.read_steps([REPLY, PRAZO, SENT, PRESENTED])
        self.assertEqual(got["due"], "2026-07-24")
        self.assertEqual(got["sent"], "2026-06-24")
        self.assertEqual([t["sequencia"] for t in got["replies"]], [18])
        self.assertFalse(got["withdrawn"])

    def test_due_is_derived_from_the_sending_without_a_deadline_step(self):
        self.assertEqual(br.read_steps([PRESENTED, SENT])["due"], "2026-07-24")
        self.assertIsNone(br.read_steps([PRESENTED])["due"])

    def test_ministry_and_oficio_from_the_reply_step(self):
        self.assertEqual(br.ministry_of(REPLY["despacho"]), "Ministério da Saúde")
        self.assertEqual(br.oficio_of(REPLY["despacho"]), "Ofício nº 730/2026/ASPAR/MS")
        self.assertEqual(br.ministry_of(
            "Recebimento de resposta conforme Ofício nº 7392/2025/MPI, de 13 de novembro de "
            "2025, do Ministério dos Povos Indígenas."), "Ministério dos Povos Indígenas")

    def test_signature_lines(self):
        self.assertEqual(br.signed_by(REPLY_PDF),
                         "Alexandre Rocha Santos Padilha, Ministro de Estado da Saúde")
        self.assertEqual(br.signed_by(
            "Documento assinado eletronicamente por Sonia Guajajara registrado(a) civilmente como "
            "Sonia Bone\nde Sousa Silva, Ministro(a) de Estado, em 13/11/2025"),
            "Sonia Guajajara, Ministro(a) de Estado")
        self.assertIsNone(br.signed_by("Atenciosamente, a equipa."))

    def test_stamp_lines_cut_and_letter_head_cut(self):
        q = br.clean(REQUEST_PDF)
        self.assertNotIn("CD266926514000", q)
        self.assertNotIn("Apresentação:", q)
        self.assertIn("partos realizados", q)
        body = br.letter_body(REPLY_PDF)
        self.assertTrue(body.startswith("Senhor Primeiro-Secretário,"))
        self.assertNotIn("Referência", body)
        self.assertEqual(br.letter_body("Nota técnica sem saudação."), "Nota técnica sem saudação.")

    def test_clitic_hyphen_kept_broken_word_joined(self):
        self.assertEqual(br._HYPHEN.sub(r"\1\2", br._CLITIC.sub(r"\1-\2", "sirvo-\nme do regula-\nmento")),
                         "sirvo-me do regulamento")


class Fetch(unittest.TestCase):
    def test_answered(self):
        a = reader_for([PRESENTED, SENT, PRAZO, REPLY]).fetch(dict(ROW))
        self.assertEqual(a.status, "answered")
        self.assertEqual(a.answered, "2026-07-24")
        self.assertEqual(a.ministry, "Ministério da Saúde")
        self.assertEqual(a.answered_by, "Alexandre Rocha Santos Padilha, Ministro de Estado da Saúde")
        self.assertEqual(a.asker_id, "camara-220538")
        self.assertTrue(a.answer_text.startswith("Senhor Primeiro-Secretário,"))
        self.assertIn("412 partos normais", a.answer_text)
        self.assertTrue(a.url.endswith("codteor=3167304"))
        self.assertIn("codteor:3167304", a.refs)
        self.assertIn("Ofício nº 730/2026/ASPAR/MS", a.refs)
        line = pa.key_line(a.answer_text, ["partos"], "pt")
        self.assertIn("412 partos normais", line)

    def test_unanswered_with_due(self):
        a = reader_for([PRESENTED, SENT, PRAZO]).fetch(dict(ROW))
        self.assertEqual((a.status, a.due), ("unanswered", "2026-07-24"))
        self.assertIn("idProposicao=2629450", a.url)

    def test_not_yet_sent_has_no_due(self):
        a = reader_for([PRESENTED]).fetch(dict(ROW))
        self.assertEqual((a.status, a.due), ("unanswered", None))

    def test_withdrawn(self):
        a = reader_for([PRESENTED, step("2026-06-03T10:00", 2, "194", "Retirada pelo(a) Autor(a)",
                                        "Retirado pelo autor.")]).fetch(dict(ROW))
        self.assertEqual(a.status, "withdrawn")

    def test_reply_under_seal_is_answered_without_text(self):
        sealed = dict(REPLY, url=None)
        a = reader_for([PRESENTED, SENT, PRAZO, sealed]).fetch(dict(ROW))
        self.assertEqual((a.status, a.answer_text, a.answered), ("answered", None, "2026-07-24"))

    def test_id_must_be_the_rows_request(self):
        r = reader_for([PRESENTED], detail={"siglaTipo": "RIC", "numero": 1642, "ano": 2026})
        a = r.fetch(dict(ROW))
        self.assertEqual(a.status, "unreadable")
        self.assertIn("RIC 1642/2026", a.reason)

    def test_blank_pdf_is_unreadable_never_unanswered(self):
        r = reader_for([PRESENTED, SENT, PRAZO, REPLY], pdfs={"3140216": REQUEST_PDF, "3167304": ""})
        self.assertEqual(r.fetch(dict(ROW)).status, "unreadable")

    def test_row_without_an_id(self):
        self.assertEqual(reader_for([]).fetch({"key": "RIC 1/2026", "url": None}).status,
                         "unreadable")


class Candidates(unittest.TestCase):
    def test_on_ground_only(self):
        conn = db.init_db(db.connect(":memory:"))
        cs.ensure_schema(conn, ["br"])
        for qid, areas in (("RIC 1641/2026", "[1]"), ("RIC 1642/2026", "[]"),
                           ("RIC 1643/2026", "[11]")):
            conn.execute("INSERT INTO br_questions (question_id, kind, date, title, url, areas) "
                         "VALUES (?,?,?,?,?,?)", (qid, "request", "2026-06-01", "Solicita ...",
                                                  ROW["url"], areas))
        got = br.make_reader(None).candidates(conn)
        self.assertEqual([r["key"] for r in got], ["RIC 1641/2026"])
        self.assertEqual(got[0]["url"], ROW["url"])


if __name__ == "__main__":
    unittest.main()


class BigPdfArchiveTests(unittest.TestCase):
    """A big reply PDF goes to the raw archive only when its text could not
    be read (12 November 2026, Chris)."""

    class Client:
        def __init__(self, data):
            self.data, self.archived = data, []

        def get_bytes(self, url, feed, slug, archive=True):
            assert archive is False
            return self.data

        def archive(self, raw, feed, slug):
            self.archived.append(slug)

    def run_pdf(self, data, text):
        client = self.Client(data)
        orig = br.pdf_text
        br.pdf_text = lambda d: text
        try:
            got = br.BrazilReader(client)._pdf("https://x/y?codteor=1", "ric-resp-1-1")
        finally:
            br.pdf_text = orig
        return got, client.archived

    def test_the_rule(self):
        big, small = b"%PDF-" + b"x" * (5 * 1000 * 1000), b"%PDF-small"
        words = "Senhor Presidente, " * 100
        self.assertEqual(self.run_pdf(big, words), (words, []))                  # read: not kept
        self.assertEqual(self.run_pdf(big, "")[1], ["ric-resp-1-1"])            # a scan: kept
        self.assertEqual(self.run_pdf(big, "x" * 415)[1], ["ric-resp-1-1"])     # barely read: kept
        self.assertEqual(self.run_pdf(big, "x" * pa.TEXT_CHARS)[1], ["ric-resp-1-1"])   # cut: kept
        self.assertEqual(self.run_pdf(small, words)[1], ["ric-resp-1-1"])       # small: kept
        # Read whole, but the answer already holds text: together they are cut.
        client = self.Client(big)
        orig = br.pdf_text
        br.pdf_text = lambda d: words
        try:
            br.BrazilReader(client)._pdf("https://x/y", "ric-resp-1-2", before=pa.TEXT_CHARS - 10)
        finally:
            br.pdf_text = orig
        self.assertEqual(client.archived, ["ric-resp-1-2"])
        client = self.Client(b"<html>")
        with self.assertRaises(ValueError):
            br.BrazilReader(client)._pdf("https://x/y", "ric-resp-1-1")
        self.assertEqual(client.archived, ["ric-resp-1-1"])                    # not a PDF: kept

    def test_a_scan_is_read_by_ocr_and_still_archived(self):
        from unittest import mock
        from src import ocr
        big = b"%PDF" + b"0" * (br.BIG_PDF + 1)
        with mock.patch.object(ocr, "scan_text", return_value="OFÍCIO Nº 7 " * 20) as seen:
            got, kept = self.run_pdf(big, "  ")
            self.assertIn("OFÍCIO", got)
            self.assertEqual(kept, ["ric-resp-1-1"])            # OCR is not the document: kept whole
            self.run_pdf(big, "palavra " * 20)                   # it has words of its own: not a scan
        self.assertEqual(seen.call_count, 1)
