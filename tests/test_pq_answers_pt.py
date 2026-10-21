"""Portugal's reader of the Government's reply to a pergunta or requerimento
(src/pq_answers_pt.py, 19 October 2026). Records abridged from the
Assembleia's PerguntasRequerimentos XVII file (XVII/1/P/2351, XVII/1/P/1237)."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import chamber_store as cs  # noqa: E402
from src import db  # noqa: E402
from src import pq_answers as pa  # noqa: E402
from src import pq_answers_pt as pt  # noqa: E402

DOC = "http://app.parlamento.pt/webutils/docs/doc.pdf?path=6148&fich={0}.pdf&Inline=true"


def dest(name, sent="2026-07-28", replies=None, **kw):
    d = {"dataEnvio": sent, "dataProrrogacao": None, "dataReenvio": None, "devolvido": None,
         "nomeEntidade": name, "prazoProrrogacao": None, "prorrogado": None, "reenviado": None,
         "respostas": replies, "retirado": None}
    d.update(kw)
    return d


def reply(day, ent, fich="88c2303f", annex=None):
    files = [{"tipo": "Resposta", "url": DOC.format(fich)}] if fich else []
    files += [{"tipo": "Anexo", "url": DOC.format(annex)}] if annex else []
    return {"dataResposta": day, "entidade": ent, "ficheiro": "", "ficheiroComTipo": files}


def record(dests, nr="2351", sessao="1", rid="220463", ficheiro=DOC.format("d8e3f9a9")):
    return {"Assunto": "Continuidade do Projeto Cultiva, na Escola Básica e Secundária Gil Vicente",
            "Autores": [{"GP": "BE", "idCadastro": "7040", "nome": "Fabian Figueiredo"}],
            "DataEnvio": "2026-07-28", "Destinatarios": dests, "Ficheiro": ficheiro,
            "Fundamentacao": None, "Id": rid, "Legislatura": "XVII", "Nr": nr, "Sessao": sessao,
            "Tipo": "Pergunta"}


QUESTION_PDF = """PERGUNTA Número / XVII( 1.ª)
Assunto: Continuidade do Projeto Cultiva, na Escola Básica e Secundária Gil Vicente
Destinatário:Ministro da Educação, Ciência e Inovação
No recinto da Escola Básica e Secundária Gil Vicente desenvolve-se desde 2024 o Projeto Cultiva."""

REPLY_PDF = """Gabinete do Ministro da
Educação, Ciência e Inovação
Exma. Senhora
Chefe do Gabinete do Ministro dos Assuntos Parlamentares
NOSSA REFERÊNCIA: N.º: 6303/2026
ASSUNTO: Pergunta parlamentar n.º 2351/XVII/1.ª (BE), de 28 de julho de 2026
"Continuidade do Projeto Cultiva"

Na sequência do envio da pergunta parlamentar identificada em epígrafe, encarrega-
me o Senhor Ministro de transmitir a V. Ex.ª o seguinte:
Contudo, decorridos dois anos de implementação do projeto, a avaliação efetuada pelo AEGV não sustenta a continuidade da cedência."""

ROW = {"key": "XVII/1/P/2351", "url": "https://www.parlamento.pt/ActividadeParlamentar/"
                                      "Paginas/DetalhePerguntaRequerimento.aspx?BID=220463"}


def reader_for(recs, pdfs=None):
    r = pt.make_reader(None)
    r._files["XVII"] = ({str(x["Id"]): x for x in recs}, {pt.key_of(x): x for x in recs})
    pdfs = pdfs if pdfs is not None else {"d8e3f9a9": QUESTION_PDF, "88c2303f": REPLY_PDF,
                                          "8d809140": REPLY_PDF}
    seen = []

    def fake_pdf(url, slug):
        assert url.startswith("https://"), url
        seen.append(url)
        return pdfs[url.split("fich=", 1)[1].split(".pdf", 1)[0]]
    r._pdf = fake_pdf
    r.seen = seen
    return r


class State(unittest.TestCase):
    def test_answered(self):
        s = pt.state(record([dest("Ministro da Educação", replies=[reply("2026-09-16", "Ministro")])]))
        self.assertEqual((s["status"], s["due"]), ("answered", None))

    def test_unanswered_due_is_thirty_days_after_sending(self):
        s = pt.state(record([dest("Ministro da Educação")]))
        self.assertEqual((s["status"], s["due"]), ("unanswered", "2026-08-27"))

    def test_extension_and_resend_move_the_due_date(self):
        s = pt.state(record([dest("Ministra da Saúde", prorrogado="S", prazoProrrogacao="30")]))
        self.assertEqual(s["due"], "2026-09-26")
        s = pt.state(record([dest("Ministra da Saúde", reenviado="S", dataReenvio="2026-08-10")]))
        self.assertEqual(s["due"], "2026-09-09")

    def test_partial_when_one_of_two_answered(self):
        s = pt.state(record([dest("Ministro das Infraestruturas e Habitação", sent="2026-03-23",
                                  replies=[reply("2026-05-15", "Ministro das Infraestruturas")]),
                             dest("Ministro da Defesa Nacional", sent="2026-03-23")]))
        self.assertEqual((s["status"], s["due"]), ("partial", "2026-04-22"))

    def test_withdrawn_and_returned_owe_nothing(self):
        self.assertEqual(pt.state(record([dest("Ministro", retirado="S")]))["status"], "withdrawn")
        s = pt.state(record([dest("A", replies=[reply("2026-09-01", "A")]),
                             dest("B", devolvido="S")]))
        self.assertEqual(s["status"], "answered")

    def test_key_of(self):
        self.assertEqual(pt.key_of(record([], nr="17", sessao="2")), "XVII/2/P/17")
        self.assertEqual(pt.key_of(dict(record([]), Tipo="Requerimento")), "XVII/1/R/2351")

    def test_letter_body_starts_after_the_assunto_block(self):
        body = pt.letter_body(REPLY_PDF)
        self.assertTrue(body.startswith("Na sequência"), body[:40])
        self.assertNotIn("NOSSA REFERÊNCIA", body)
        self.assertEqual(pt.letter_body("Sem cabeçalho."), "Sem cabeçalho.")


class Fetch(unittest.TestCase):
    def test_answered_reads_both_pdfs_over_https(self):
        r = reader_for([record([dest("Ministro da Educação, Ciência e Inovação",
                                     replies=[reply("2026-09-16", "Ministro da Educação, Ciência e "
                                                    "Inovação", annex="aa11")])])])
        a = r.fetch(dict(ROW))
        self.assertEqual(a.status, "answered")
        self.assertEqual(a.answered, "2026-09-16")
        self.assertEqual(a.ministry, "Ministro da Educação, Ciência e Inovação")
        self.assertEqual((a.asker, a.asker_id), ("Fabian Figueiredo", "7040"))
        self.assertIn("Projeto Cultiva", a.question_text)
        self.assertIn("não sustenta a continuidade", a.answer_text)
        self.assertTrue(a.url.startswith("https://app.parlamento.pt/"))
        self.assertIn("annex:aa11.pdf", a.refs)
        self.assertEqual(len(r.seen), 2)                 # the annex is not read
        self.assertIn("não sustenta", pa.key_line(a.answer_text, ["continuidade"], "pt"))

    def test_partial(self):
        rec = record([dest("Ministro das Infraestruturas e Habitação", sent="2026-03-23",
                           replies=[reply("2026-05-15", "Ministro das Infraestruturas e Habitação",
                                          fich="8d809140")]),
                      dest("Ministro da Defesa Nacional", sent="2026-03-23")],
                     nr="1237", rid="200001")
        a = reader_for([rec]).fetch({"key": "XVII/1/P/1237", "url": "x?BID=200001"})
        self.assertEqual((a.status, a.due, a.answered), ("partial", "2026-04-22", "2026-05-15"))

    def test_unanswered_no_reply_read(self):
        r = reader_for([record([dest("Ministro")])])
        a = r.fetch(dict(ROW))
        self.assertEqual((a.status, a.due), ("unanswered", "2026-08-27"))
        self.assertIn("BID=220463", a.url)

    def test_reply_listed_without_a_document(self):
        a = reader_for([record([dest("M", replies=[reply("2026-09-16", "M", fich=None)])])]).fetch(
            dict(ROW))
        self.assertEqual((a.status, a.answer_text, a.answered), ("answered", None, "2026-09-16"))

    def test_no_question_pdf_falls_back_to_the_assunto(self):
        a = reader_for([record([dest("M")], ficheiro=None)]).fetch(dict(ROW))
        self.assertTrue(a.question_text.startswith("Continuidade do Projeto Cultiva"))

    def test_record_id_must_match_the_key(self):
        a = reader_for([record([dest("M")], nr="9")]).fetch(dict(ROW))
        self.assertEqual(a.status, "unreadable")

    def test_falls_back_to_the_key_and_fails_loud_when_missing(self):
        a = reader_for([record([dest("M")])]).fetch({"key": "XVII/1/P/2351", "url": None})
        self.assertEqual(a.status, "unanswered")
        a = reader_for([]).fetch({"key": "XVII/1/P/9999", "url": None})
        self.assertEqual(a.status, "unreadable")

    def test_blank_reply_pdf_is_unreadable(self):
        r = reader_for([record([dest("M", replies=[reply("2026-09-16", "M")])])],
                       pdfs={"d8e3f9a9": QUESTION_PDF, "88c2303f": ""})
        self.assertEqual(r.fetch(dict(ROW)).status, "unreadable")

    def test_dataset_failure_is_unreadable(self):
        r = pt.make_reader(None)
        r._files["XVII"] = "PerguntasRequerimentos XVII: FetchError: timed out"
        self.assertEqual(r.fetch(dict(ROW)).status, "unreadable")


class ScannedPdf(unittest.TestCase):
    """XVII/1/P/2490 and P/2462 (21 October 2026): replies that are scans.
    The text layer first, then OCR in Portuguese; no OCR is a gap."""

    class Client:
        def get_bytes(self, url, feed, slug):
            return b"%PDF-1.4 scan"

    class Ocr:
        def __init__(self, ok):
            self.ok = ok

        def available(self, lang):
            return self.ok and lang == "por"

        def why_not(self, lang):
            return "tesseract is not installed"

        def page_images(self, raw):
            return [(1, [("p1.png", b"img")])]

        def image_text(self, data, name, lang, psm=None):
            return "Exma. Senhora Chefe do Gabinete. A avaliação efetuada pelo agrupamento de escolas não sustenta a continuidade da cedência do terreno."

    def reader(self, ok):
        r = pt.make_reader(self.Client())
        r.ocr_mod = self.Ocr(ok)
        r._files["XVII"] = ({"220463": record([dest("M", replies=[reply("2026-09-16", "M")])],
                                              ficheiro=None)}, {})
        return r

    def fetch(self, ok):
        """No text layer anywhere: pypdf's and src/prov_fetch's both empty."""
        from src import prov_fetch
        orig, orig_pf = pt.pdf_text, prov_fetch.pdf_text
        pt.pdf_text = lambda data: ""
        prov_fetch.pdf_text = lambda raw, joiner="\n": ""
        try:
            return self.reader(ok).fetch(dict(ROW))
        finally:
            pt.pdf_text, prov_fetch.pdf_text = orig, orig_pf

    def test_ocr_reads_a_scanned_reply(self):
        a = self.fetch(True)
        self.assertEqual(a.status, "answered")
        self.assertIn("não sustenta a continuidade", a.answer_text)
        self.assertIn("ocr:tesseract", a.refs)

    def test_no_ocr_is_a_gap_that_says_so(self):
        a = self.fetch(False)
        self.assertEqual(a.status, "unreadable")
        self.assertIn("OCR not available", a.gap)


class Candidates(unittest.TestCase):
    def test_on_ground_only(self):
        conn = db.init_db(db.connect(":memory:"))
        cs.ensure_schema(conn, ["pt"])
        for qid, areas in (("XVII/2/P/102", "[1]"), ("XVII/2/P/132", "[11]"),
                           ("XVII/2/P/5", "[]")):
            conn.execute("INSERT INTO pt_questions (question_id, kind, date, title, url, areas) "
                         "VALUES (?,?,?,?,?,?)", (qid, "written", "2026-10-02", "Acesso ...",
                                                  ROW["url"], areas))
        self.assertEqual([r["key"] for r in pt.make_reader(None).candidates(conn)],
                         ["XVII/2/P/102"])


if __name__ == "__main__":
    unittest.main()
