"""Portugal's bill pages: the votes the open-data files leave out."""

import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db  # noqa: E402
import pt_bill_pages as pages  # noqa: E402

P = "ctl00_ctl51_g_951a_ctl00_"


def span(where, name, text):
    return '<span id="{0}{1}{2}" class="TextoRegular">{3}</span>'.format(P, where, name, text)


def vote(phase, kind, where, result, detail):
    at = "rptFases_ctl{0}_IniciativaFase_Detalhe_PLC1_{1}".format(phase, kind)
    return (span(at, "lblReuniao", where) + span(at, "lblResultado", "<b>{0}</b>".format(result))
            + span(at, "lblDetalhes", detail))


def phase(n, date, event):
    at = "rptFases_ctl{0}_".format(n)
    return span(at, "lblData", date) + span(at, "lblEvento", event)


def bill(number, title, text="Substituição"):
    said = "Votação em 2020-07-23 na Reunião Plenária n.º 76, " + text
    plenary = "ucVotacoes_rptVotacoes_ctl00_"
    detail = ("<br />A Favor: <I>PS</I>, <I> Joacine Katar Moreira (Ninsc)</I><BR>Contra:<I>CDS-PP</I>")
    return (span("", "lblTitulo", "Projeto de Lei {0}/XIV/1".format(number))
            + span("ucLinkDocumento_", "lblDocumentoTitulo", title)
            + '<a id="x_rptAutores_ctl00_hplAutor" title="Detalhe" class="L" '
              'href="/DeputadoGP/Paginas/Biografia.aspx?BID=4030">Carlos Peixoto (PSD)</a>'
            + phase("00", "2019-11-22", "Entrada")
            + phase("03", "2019-11-26", "Baixa comissão")
            + vote("03", "ucActividadeComissao_rptVotacoes_ctl00_ucVotacao_",
                   "Votação na reunião da Comissão n.º 24 em 2020-03-04", "Aprovado", "")
            + phase("08", "2020-07-23", "Votação na generalidade")
            + vote("08", plenary, said, "Aprovado", detail)
            + '<a id="x_rptDiscussoesConjuntas_ctl01_hplTitulo" title="Detalhe" class="T" '
              'href="/ActividadeParlamentar/Paginas/DetalheIniciativa.aspx?BID=44449">Interrupção '
              'voluntária da gravidez</a>'
            + phase("09", "2020-07-23", "Votação final global")
            + vote("09", plenary, said, "Aprovado por unanimidade", detail))


class PageTests(unittest.TestCase):
    def test_a_page_reads_as_the_open_data_does(self):
        ini = pages.parse_page(bill(112, "Altera o C&oacute;digo Penal"), 44171)
        self.assertEqual((ini["key"], ini["ini_id"], ini["title"], ini["authors"]),
                         ("XIV/J/112", 44171, "Altera o Código Penal", [(4030, "PSD")]))
        self.assertEqual((ini["entered"], ini["latest_phase"]), ("2019-11-22", "Votação final global"))
        first, last = ini["divisions"]          # the committee's opinion has no position
        self.assertEqual((first["date"], first["phase"], first["meeting"], first["meeting_type"]),
                         ("2020-07-23", "Votação na generalidade", "76", "RP"))
        self.assertEqual(first["groups"], [("PS", "A Favor", None), ("CDS-PP", "Contra", None)])
        self.assertEqual(first["people"], [("Joacine Katar Moreira", "Ninsc", "A Favor")])
        self.assertEqual((last["result"], last["unanimous"]), ("Aprovado", 1))
        self.assertNotEqual(first["key"], last["key"])
        self.assertLess(first["vote_id"], 0)

    def test_a_joint_vote_is_one_vote_and_a_bare_one_is_the_bills_own(self):
        keys = lambda n, text: [d["key"] for d in pages.parse_page(bill(n, "A", text), n)["divisions"]]  # noqa: E731
        self.assertEqual(keys(1, "Texto de substituição"), keys(2, "Texto de substituição"))
        self.assertNotEqual(keys(1, ""), keys(2, ""))

    def test_a_page_with_no_bill(self):
        self.assertIsNone(pages.parse_page("<html>Iniciativa não encontrada</html>", 1))

    def test_only_our_bills_are_read_once_with_those_discussed_jointly(self):
        path = os.path.join(os.environ.get("TMPDIR", "/tmp"), "pt-bill-pages-{0}.db".format(os.getpid()))
        self.addCleanup(lambda: os.path.exists(path) and os.remove(path))
        recs = [{"ActividadesRelacionadas": [
            {"tipo": "INI", "id": "44171", "titulo": "Eutanásia: despenaliza a morte assistida"},
            {"tipo": "INI", "id": "44000", "titulo": "Orçamento das autarquias"},
            {"tipo": "DEB", "id": "44001", "titulo": "Aborto"}]}, {"ActividadesRelacionadas": None}]
        asked = []

        class Client:
            def get_text(self, url, feed, slug, **kw):
                bid = int(url.rsplit("=", 1)[1])
                asked.append(bid)
                return bill(bid - 44000, "Interrupção voluntária da gravidez")

        with mock.patch.object(pages, "guard", lambda *a: Client()), \
                mock.patch.object(pages.pt, "fetch_dataset", lambda *a: recs):
            self.assertEqual(pages.main(["--legislature", "XIV", "--db", path]), 0)
            self.assertEqual(pages.main(["--legislature", "XIV", "--db", path]), 0)
        self.assertEqual(asked, [44171, 44449])
        conn = db.connect(path)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM pt_initiatives").fetchone()[0], 2)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM pt_divisions").fetchone()[0], 2)
        conn.close()


if __name__ == "__main__":
    unittest.main()
