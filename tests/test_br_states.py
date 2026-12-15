"""Brazil's state assemblies (tools/br_states.py, src/brs_store.py,
src/brs_edition.py), offline: fixtures under tests/fixtures/br_states/ (the
ALMG search and bill pages and the ALERJ Notes view as fetched on 13 October
2026, trimmed; ALESP's open-data files and the SAPL API answers rebuilt
small, in the sources' own shapes). No network.
"""

import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import br_states as S  # noqa: E402
from src import brs_edition, brs_store, db, drain  # noqa: E402
from src import country_edition as ce  # noqa: E402
from src.http import FetchError  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "br_states")
TODAY = "2026-10-10"


def fixture(name):
    with open(os.path.join(FIX, name), "rb") as fh:
        return fh.read()


# URL fragment -> fixture file, first match wins.
ROUTES = (
    ("proposituras.zip", "sp_proposituras.zip"),
    ("documento_autor.zip", "sp_autores.zip"),
    ("documento_andamento_atual.zip", "sp_andamento.zip"),
    ("deputados.xml", "sp_deputados.xml"),
    ("comissoes_permanentes_reunioes.xml", "sp_reunioes.xml"),
    ("comissoes_permanentes_votacoes.xml", "sp_votacoes.xml"),
    ("comissoes_permanentes_deliberacoes.xml", "sp_deliberacoes.xml"),
    ("comissoes.xml", "sp_comissoes.xml"),
    ("www.almg.gov.br/atividade-parlamentar/projetos-de-lei/", "mg_list.html"),
    ("www.almg.gov.br/projetos-de-lei/", "mg_bill.html"),
    ("LeiInt?OpenForm", "rj_view.html"),
    ("tipomaterialegislativa", "sapl_tipos.json"),
    ("materia/materialegislativa", "sapl_materias.json"),
    ("materia/tramitacao", "sapl_tramitacao.json"),
    ("base/autor", "sapl_autor.json"),
    ("sessao/registrovotacao", "sapl_votos.json"),
    # The alternative routes (13 October 2026), fetched live that day, trimmed.
    ("transparencialegislativa.al.rn.leg.br/elegis-api-transp-legislativa/processo/ultimas", "rn_votos.json"),
    ("transparencialegislativa.al.rn.leg.br/elegis-api-transp-legislativa/processo?", "rn_processos.json"),
    ("dadosabertos.alepe.pe.gov.br/api/v1/proposicoes/projetos/", "pe_projetos.xml"),
    ("legisla.casacivil.go.gov.br/api/v2/pesquisa/legislacoes", "go_leis.json"),
    # Santa Catarina, GitHub only: read from a GitHub runner (the read-only
    # probe workflow, runs 38334238732 and 38337781720, 13 October 2026), trimmed.
    ("processo-legislativo?page=1", "sc_elegis_page1_trimmed.html"),
    ("processo-legislativo?page=2", "sc_elegis_page2_trimmed.html"),
)

# POSTed forms: URL fragment -> fixture (and its encoding).
POST_ROUTES = (
    ("busca.php?nome=31_legislatura&tabela=projeto_lei&opcao=T", "ce_tramitando.html", "latin-1"),
    ("busca.php?nome=31_legislatura&tabela=projeto_lei&opcao=D", "ce_deliberados.html", "latin-1"),
    ("www.alepa.pa.gov.br/Legislativo/Proposicoes", "pa_proposicoes.html", "utf-8"),
    ("www.legislacao.pr.gov.br/legislacao/listarAtosAno.do", "pr_leis.html", "utf-8"),
)


class FakeClient:
    def __init__(self, fail=(), fail_times=0):
        self.urls = []
        self.posts = []
        self.fail = fail
        self.fail_times = fail_times    # fail the first N matching requests, then answer

    def post_form(self, url, fields, feed, slug, encoding="utf-8", **kw):
        self.urls.append(url)
        self.posts.append((url, dict(fields)))
        if any(f in url for f in self.fail):
            raise FetchError(url, feed, slug, 1, "HTTP Error 503")
        for frag, name, enc in POST_ROUTES:
            if frag in url:
                if "Numero" in fields:      # ALEPA, asked by number: no card
                    return "<html></html>"
                return fixture(name).decode(enc)
        return "<html></html>"     # an empty list (the other CE tables)

    def get_bytes(self, url, feed, slug, **kw):
        self.urls.append(url)
        if any(f in url for f in self.fail) and self.fail_times != -1:
            if not self.fail_times:
                raise FetchError(url, feed, slug, 1, "HTTP Error 503")
            self.fail_times -= 1
            if not self.fail_times:
                self.fail_times = -1        # answered from here on
            raise FetchError(url, feed, slug, 1, "timed out")
        for frag, name in ROUTES:
            if frag in url:
                return fixture(name)
        raise FetchError(url, feed, slug, 1, "HTTP Error 404: no fixture")


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    conn.row_factory = sqlite3.Row
    return conn


def tax():
    return S.load_taxonomy()


class Parsers(unittest.TestCase):
    def test_sp_proposituras_keeps_bills_of_this_legislature(self):
        got = S.parse_sp_proposituras(fixture("sp_proposituras.zip"))
        keys = sorted(b["bill_key"] for b in got.values())
        # The indicação and the 2019 bill are left out.
        self.assertEqual(keys, ["sp/PEC 1/2026", "sp/PL 640/2026", "sp/PL 641/2026"])
        b = got["1000699001"]
        self.assertEqual(b["presented"], "2026-07-22")
        self.assertEqual(b["url"], "https://www.al.sp.gov.br/propositura/?id=1000699001")

    def test_sp_andamento_latest_and_no_information(self):
        got = S.parse_sp_andamento(fixture("sp_andamento.zip"), {"1000699001", "1000699002"})
        self.assertEqual(got["1000699001"],
                         ("Pauta: Incluído na pauta da Comissão de Educação.", "2026-08-04"))
        # "tramita exclusivamente no Alesp Sem Papel" says nothing of the stage.
        self.assertEqual(got["1000699002"][0], None)

    def test_sp_deputados_reads_name_and_party_only(self):
        got = S.parse_sp_deputados(fixture("sp_deputados.xml"))
        self.assertEqual(got["1000000342"], ("Alex Madureira", "PL"))
        self.assertNotIn("never stored", json.dumps(got))

    def test_mg_list(self):
        got = S.parse_mg_list(fixture("mg_list.html").decode("utf-8"))
        keys = [b["bill_key"] for b in got]
        self.assertEqual(keys[:2], ["mg/PL 6070/2026", "mg/PL 6067/2026"])
        first = got[0]
        self.assertEqual(first["authors"], "Thiago Cota (PDT)")
        self.assertEqual(first["status"], "Aguardando designação de relator em comissão")
        self.assertEqual(first["url"], "https://www.almg.gov.br/projetos-de-lei/PL/6070/2026")
        # PL 6055/2026 has no ementa: ALMG prints its last action there instead.
        last = [b for b in got if b["bill_key"] == "mg/PL 6055/2026"][0]
        self.assertIsNone(last["title"])

    def test_mg_bill_page(self):
        got = S.parse_mg_bill(fixture("mg_bill.html").decode("utf-8"))
        self.assertEqual(got["presented"], "2026-08-14")
        self.assertEqual(got["status"], "Aguardando designação de relator em comissão")
        self.assertEqual(got["local"], "Comissão de Constituição e Justiça")
        self.assertEqual(got["step_date"], "2026-08-14")
        self.assertTrue(got["step"].startswith("Comissão de Constituição e Justiça: Proposição recebida"))

    def test_rj_view(self):
        got = S.parse_rj_view(S.decode(fixture("rj_view.html")))
        self.assertEqual(len(got), 15)
        b = [x for x in got if x["bill_key"] == "rj/PL 8397/2026"][0]
        self.assertEqual(b["presented"], "2026-10-08")     # Notes prints US dates
        self.assertEqual(b["authors"], "RENATO MIRANDA")
        self.assertIn("ACOMPANHANTE", b["title"])
        self.assertIn("Defesa dos Direitos da Mulher", b["committees"])
        self.assertTrue(b["url"].startswith("https://alerjln1.alerj.rj.gov.br/scpro2327.nsf/"))

    def test_sapl_types_pick_bills_and_unique_siglas(self):
        got = S.sapl_types(json.loads(fixture("sapl_tipos.json"))["results"])
        self.assertEqual(got, {"1": ["PLO", "Projeto de Lei Ordinária"],
                               "5": ["PLC", "Projeto de Lei Complementar"],
                               "12": ["PEC", "Proposta de Emenda Constitucional"],
                               "36": ["PEC-36", "Proposta de Emenda a Constitucional da Casa"]})

    def test_sapl_tramitacao_and_vote(self):
        row = json.loads(fixture("sapl_tramitacao.json"))["results"][0]
        self.assertEqual(S.parse_sapl_tramitacao(row),
                         ("Aguardando parecer da Comissão de Constituição e Justiça", "2026-10-08"))
        votes = json.loads(fixture("sapl_votos.json"))["results"]
        v = S.parse_sapl_vote("ro", votes[0], {"57992": "ro/PLO 1542/2026"})
        self.assertEqual((v["yes"], v["no"], v["abstain"], v["result"], v["date"]),
                         (14, 3, 1, "Aprovado", "2026-10-09"))
        self.assertIsNone(S.parse_sapl_vote("ro", votes[1], {"57992": "ro/PLO 1542/2026"}))


class AltParsers(unittest.TestCase):
    """The alternative routes of 13 October 2026."""

    def test_rn_processo(self):
        rows = json.loads(fixture("rn_processos.json"))["dados"]
        b, member = S.parse_rn_processo(rows[0])
        self.assertEqual(b["bill_key"], "rn/PL 428/2026")
        self.assertEqual(b["presented"], "2026-10-08")
        self.assertEqual(b["authors"], "TAVEIRA JÚNIOR (PSDB)")
        self.assertEqual(b["status"], "Publicado no Diário Oficial Eletrônico da ALRN")
        self.assertEqual(b["url"], "https://transparencialegislativa.al.rn.leg.br/projeto/64058")
        self.assertEqual(member, ("rn/55", "rn", "TAVEIRA JÚNIOR", "PSDB"))

    def test_rn_votes_keep_bills_only(self):
        rows = json.loads(fixture("rn_votos.json"))["dados"]
        got = [S.parse_rn_vote(r) for r in rows]
        keys = sorted(v["bill_key"] for v in got if v)
        self.assertEqual(keys, ["rn/PL 195/2026", "rn/PLC 22/2026"])     # the REQ is not a bill
        v = [v for v in got if v and v["bill_key"] == "rn/PL 195/2026"][0]
        self.assertEqual((v["date"], v["result"], v["yes"]), ("2026-09-22", "Aprovada", None))

    def test_ce_lists(self):
        got = S.parse_ce_search(fixture("ce_deliberados.html").decode("latin-1"), "projeto_lei", "PL",
                                "Projeto de Lei", 31)
        b = got[0]
        self.assertEqual(b["bill_key"], "ce/PL 58/2026")
        self.assertEqual(b["status"], "Deliberado: Aprovado (Lei nº 19.865)")
        self.assertEqual(b["authors"], "ALMIR BIÉ")
        self.assertTrue(b["url"].endswith("ver.php?nome=31_legislatura&tabela=projeto_lei&codigo=3410"))
        got = S.parse_ce_search(fixture("ce_tramitando.html").decode("latin-1"), "projeto_lei", "PL",
                                "Projeto de Lei", 31)
        self.assertEqual(len(got), 3)
        self.assertEqual(got[0]["status"], "Tramitando")

    def test_ce_legislature(self):
        self.assertEqual(S.ce_legislature("2026-10-13"), 31)
        self.assertEqual(S.ce_legislature("2027-01-20"), 31)
        self.assertEqual(S.ce_legislature("2027-02-01"), 32)

    def test_pe_projetos_bills_only(self):
        got = {b["bill_key"]: b for b in S.parse_pe_projetos(fixture("pe_projetos.xml"))}
        # The resolution (a medal) is not a bill.
        self.assertEqual(sorted(got), ["pe/PLO 3692/2026", "pe/PLO 3763/2026", "pe/PLO 80/2019"])
        self.assertEqual(got["pe/PLO 80/2019"]["status"], "Desarquivado")
        self.assertEqual(got["pe/PLO 3763/2026"]["presented"], "2026-02-10")
        self.assertIn("docid=16133", got["pe/PLO 3763/2026"]["url"])

    def test_pa_cards(self):
        got = S.parse_pa_cards(fixture("pa_proposicoes.html").decode("utf-8"))
        self.assertEqual([b["bill_key"] for b in got], ["pa/PLO 665/2026", "pa/PLO 664/2026", "pa/PLO 663/2026"])
        self.assertEqual((got[0]["presented"], got[0]["authors"]), ("2026-10-07", "JOÃO PINGARILHO"))

    def test_laws(self):
        go = S.parse_go_laws(json.loads(fixture("go_leis.json")))
        self.assertEqual(go[0]["bill_key"], "go/Lei 24564/2026")
        self.assertEqual(go[0]["presented"], "2026-10-08")
        self.assertEqual(go[0]["status"], "Lei Ordinária publicada no Diário Oficial nº 24.882 (em vigor)")
        pr = S.parse_pr_laws(fixture("pr_leis.html").decode("utf-8"))
        self.assertEqual([b["bill_key"] for b in pr], ["pr/Lei 23448/2026", "pr/Lei 23447/2026",
                                                        "pr/Lei 23446/2026"])
        self.assertEqual(pr[0]["presented"], "2026-09-09")
        self.assertTrue(pr[0]["url"].endswith("action=exibir&codAto=405228"))
        self.assertNotIn("jsessionid", pr[0]["url"])


class Collect(unittest.TestCase):
    def run_sources(self, conn, sources, client=None, budget=600, sleeps=None):
        client = client or FakeClient()
        return S.run(conn, sources, tax(), TODAY, drain.Budget(budget), lambda: client,
                     now=TODAY + "T10:00:00", workers=1,
                     sleep=(sleeps.append if sleeps is not None else (lambda s: None))), client

    def test_alternative_routes(self):
        conn = store()
        (_res, gaps), client = self.run_sources(conn, ["rn", "ce", "pe", "pa", "go", "pr"])
        self.assertEqual(gaps, 0)
        reads = {r["source"]: r["status"] for r in conn.execute("SELECT * FROM brs_reads")}
        self.assertEqual(set(reads.values()), {"ok"})
        n = dict(conn.execute("SELECT uf, COUNT(*) FROM brs_bills GROUP BY uf").fetchall())
        self.assertEqual(n, {"rn": 5, "ce": 5, "pe": 3, "pa": 3, "go": 3, "pr": 3})
        # ALRN: the bill on our ground (religious organisations) and the votes.
        b = conn.execute("SELECT * FROM brs_bills WHERE bill_key='rn/PL 419/2026'").fetchone()
        self.assertIn(8, json.loads(b["areas"]))
        self.assertEqual([r[0] for r in conn.execute("SELECT vote_key FROM brs_votes ORDER BY 1")],
                         ["rn/v59662", "rn/v59665"])
        self.assertEqual(conn.execute("SELECT party FROM brs_members WHERE member_key='rn/55'").fetchone()[0],
                         "PSDB")
        # ALEPE: the LGBT bill is on our ground.
        b = conn.execute("SELECT * FROM brs_bills WHERE bill_key='pe/PLO 3763/2026'").fetchone()
        self.assertEqual(json.loads(b["areas"]), [5])
        # ALECE: a bill in both lists keeps the decided one.
        b = conn.execute("SELECT status FROM brs_bills WHERE bill_key='ce/PL 58/2026'").fetchone()
        self.assertTrue(b[0].startswith("Deliberado"))
        ce_posts = [f for u, f in client.posts if "al.ce.gov.br" in u]
        self.assertEqual(len(ce_posts), 8)       # four tables, in passage and decided
        self.assertEqual(ce_posts[0], {"pesquisa": "26", "escolha": "ano", "B1": "Busca"})
        # The laws carry their source, for the edition's "(via ...)".
        self.assertEqual(conn.execute("SELECT source FROM brs_bills WHERE bill_key='pr/Lei 23448/2026'")
                         .fetchone()[0], "pr")

    def test_pa_fills_numbered_gaps(self):
        conn = store()
        b = {"bill_key": "pa/PLO 655/2026", "uf": "pa", "source": "pa", "title": "x"}
        brs_store.upsert_bill(conn, b, [], [], None, "2026-10-01", True)
        brs_store.record_read(conn, "pa", "pa", "ok", None, 1, 1, None, "2026-10-01T10:00:00")
        conn.commit()

        class TenCards(FakeClient):
            def post_form(self, url, fields, feed, slug, **kw):
                text = super().post_form(url, fields, feed, slug, **kw)
                if "alepa" in url and "Numero" not in fields and fields["ComboBoxTipoProposicao_VI"] == "3":
                    # pretend the page held ten cards, the oldest 660
                    cards = text.count("card-proposicao")
                    return text + "".join(
                        text[text.index("<div onclick"):text.index("</div>") + 6]
                        .replace("665/2026", "{0}/2026".format(n)) for n in range(660, 660 + 10 - cards))
                return text

        (_res, _g), client = self.run_sources(conn, ["pa"], client=TenCards())
        asked = [f["Numero"] for u, f in client.posts if "Numero" in f]
        self.assertEqual(asked, [str(n) for n in range(656, 660)])

    def test_mg_retries_then_reads(self):
        conn = store()
        sleeps = []
        client = FakeClient(fail=("www.almg.gov.br/atividade-parlamentar",), fail_times=2)
        (_res, gaps), _c = self.run_sources(conn, ["mg"], client=client, sleeps=sleeps)
        self.assertEqual(sleeps, list(S.MG_RETRY_WAITS))
        self.assertTrue(conn.execute("SELECT 1 FROM brs_bills WHERE bill_key='mg/PL 6070/2026'").fetchone())

    def test_mg_down_gives_up_without_burning_the_budget(self):
        conn = store()
        sleeps = []
        client = FakeClient(fail=("www.almg.gov.br",))
        (_res, gaps), _c = self.run_sources(conn, ["mg"], client=client, sleeps=sleeps)
        # The first type is retried; the other two get one try each.
        self.assertEqual(sleeps, list(S.MG_RETRY_WAITS))
        self.assertEqual(sum("pesquisou=true" in u for u in client.urls), 3 + 1 + 1)
        self.assertEqual(conn.execute("SELECT status FROM brs_reads WHERE source='mg'").fetchone()[0],
                         "unreachable")

    def test_sp_bills_stage_and_committee_votes(self):
        conn = store()
        (_res, gaps), _c = self.run_sources(conn, ["sp"])
        self.assertEqual(gaps, 0)
        b = conn.execute("SELECT * FROM brs_bills WHERE bill_key='sp/PL 640/2026'").fetchone()
        self.assertEqual(json.loads(b["areas"]), [5])
        self.assertEqual(b["authors"], "Alex Madureira (PL); Fabiana Bolsonaro (PL)")
        self.assertEqual(b["status_date"], "2026-08-04")
        v = conn.execute("SELECT * FROM brs_votes").fetchall()
        # Only the bill on our ground keeps its vote.
        self.assertEqual(len(v), 1)
        self.assertEqual((v[0]["yes"], v[0]["no"], v[0]["result"], v[0]["body"]),
                         (2, 1, "APROVADO", "Comissão de Educação e Cultura"))
        pos = conn.execute("SELECT member, party, position FROM brs_positions ORDER BY member").fetchall()
        self.assertEqual([tuple(p) for p in pos][2], ("Luiz Claudio Marcolino", "PT",
                                                      "Contrário ao voto do relator"))
        meta = brs_store.read_meta(conn, "sp")
        self.assertEqual(meta["last_meeting"], "2026-08-04")
        # A second run with no newer meeting does not download the votes again.
        (_res, _g), client = self.run_sources(conn, ["sp"])
        self.assertFalse(any("votacoes" in u for u in client.urls))

    def test_mg_reads_detail_only_for_our_ground(self):
        conn = store()
        (_res, gaps), client = self.run_sources(conn, ["mg"])
        details = [u for u in client.urls if "/projetos-de-lei/PL/" in u and "pesquisou" not in u]
        self.assertEqual(details, ["https://www.almg.gov.br/projetos-de-lei/PL/6070/2026"])
        b = conn.execute("SELECT * FROM brs_bills WHERE bill_key='mg/PL 6070/2026'").fetchone()
        self.assertEqual(json.loads(b["areas"]), [5])
        self.assertEqual(b["presented"], "2026-08-14")
        self.assertEqual(b["seed"], 1)
        self.assertEqual(conn.execute("SELECT party FROM brs_members WHERE name='Thiago Cota'")
                         .fetchone()[0], "PDT")

    def test_mg_revisits_older_bill_on_our_ground(self):
        conn = store()
        b = {"bill_key": "mg/PL 1200/2024", "uf": "mg", "source": "mg", "title": "Escola sem Partido",
             "status": "Aguardando parecer"}
        brs_store.upsert_bill(conn, b, [6], [], 1, "2026-09-01", False)
        conn.commit()
        (_res, _g), client = self.run_sources(conn, ["mg"])
        self.assertIn("https://www.almg.gov.br/projetos-de-lei/PL/1200/2024", client.urls)
        r = conn.execute("SELECT * FROM brs_bills WHERE bill_key='mg/PL 1200/2024'").fetchone()
        self.assertEqual(r["status"], "Aguardando designação de relator em comissão")
        self.assertEqual(r["status_date"], "2026-08-14")
        self.assertEqual(json.loads(r["areas"]), [6])
        self.assertEqual(r["title"], "Escola sem Partido")

    def test_sapl_house(self):
        conn = store()
        (_res, gaps), client = self.run_sources(conn, ["sapl:ro"])
        self.assertEqual(gaps, 0)
        keys = [r[0] for r in conn.execute("SELECT bill_key FROM brs_bills ORDER BY bill_key")]
        self.assertEqual(keys, ["ro/PEC-36 2/2026", "ro/PLO 1541/2026", "ro/PLO 1542/2026"])
        b = conn.execute("SELECT * FROM brs_bills WHERE bill_key='ro/PLO 1542/2026'").fetchone()
        self.assertEqual(json.loads(b["areas"]), [1])
        self.assertEqual(b["status"], "Aguardando parecer da Comissão de Constituição e Justiça")
        self.assertEqual(b["authors"], "Fulano de Tal")
        # The tramitação and the autor are read for the bill on our ground only.
        self.assertEqual(sum("materia/tramitacao" in u for u in client.urls), 1)
        self.assertEqual(sum("base/autor" in u for u in client.urls), 1)
        q = [u for u in client.urls if "/materia/materialegislativa/?" in u][0]
        self.assertIn("tipo__in=1,5,12,36", q)
        self.assertIn("data_ultima_atualizacao__gte=2026-09-10", q)
        v = conn.execute("SELECT * FROM brs_votes").fetchall()
        self.assertEqual([r["vote_key"] for r in v], ["ro/v16770"])
        meta = brs_store.read_meta(conn, "sapl:ro")
        self.assertEqual(meta["last_read"], TODAY)
        # The editor's IP the API returns is never stored.
        self.assertNotIn("45.190.142.123", json.dumps([dict(r) for r in conn.execute(
            "SELECT * FROM brs_bills")]))

    def test_sapl_votes_read_past_the_first_page(self):
        # One page only kept the first 100 (Piauí, 15 Dec 2026): follow next_page.
        first = json.loads(fixture("sapl_votos.json"))
        second = json.loads(fixture("sapl_votos.json"))
        r2 = dict(second["results"][0], id=99999)
        second["results"] = [r2]
        first["pagination"] = dict(first.get("pagination") or {}, next_page=2)
        second["pagination"] = dict(second.get("pagination") or {}, next_page=None)

        class Paged(FakeClient):
            def get_bytes(self, url, feed, slug, **kw):
                if "sessao/registrovotacao" in url:
                    self.urls.append(url)
                    return json.dumps(second if "page=2" in url else first).encode()
                return super().get_bytes(url, feed, slug, **kw)

        conn = store()
        (_res, gaps), client = self.run_sources(conn, ["sapl:ro"], client=Paged())
        self.assertEqual(gaps, 0)
        self.assertEqual(sum("registrovotacao" in u for u in client.urls), 2)
        keys = sorted(r[0] for r in conn.execute("SELECT vote_key FROM brs_votes"))
        self.assertEqual(keys, ["ro/v16770", "ro/v99999"])

    def test_sapl_types_cached(self):
        conn = store()
        self.run_sources(conn, ["sapl:ro"])
        (_res, _g), client = self.run_sources(conn, ["sapl:ro"])
        self.assertFalse(any("tipomaterialegislativa" in u for u in client.urls))
        q = [u for u in client.urls if "/materia/materialegislativa/?" in u][0]
        self.assertIn("data_ultima_atualizacao__gte=2026-10-08", q)

    def test_unreachable_source_is_a_gap_not_a_failure(self):
        conn = store()
        (_res, gaps), _c = self.run_sources(conn, ["rj", "sapl:to"],
                                            client=FakeClient(fail=("alerjln1", "sapl.al.to")))
        self.assertEqual(gaps, 2)
        reads = {r["source"]: r["status"] for r in conn.execute("SELECT * FROM brs_reads")}
        self.assertEqual(reads, {"rj": "unreachable", "sapl:to": "unreachable"})
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM gaps WHERE feed='br-states'").fetchone()[0], 2)

    def test_status_change_dated_the_day_seen(self):
        conn = store()
        b = {"bill_key": "mg/PL 1/2026", "uf": "mg", "source": "mg", "status": "A"}
        brs_store.upsert_bill(conn, b, [5], [], 1, "2026-10-01", True)
        self.assertIsNone(conn.execute("SELECT status_date FROM brs_bills").fetchone()[0])
        brs_store.upsert_bill(conn, dict(b, status="B"), [5], [], 1, "2026-10-08", False)
        self.assertEqual(conn.execute("SELECT status_date FROM brs_bills").fetchone()[0], "2026-10-08")
        brs_store.upsert_bill(conn, dict(b, status="B"), [5], [], 1, "2026-10-15", False)
        self.assertEqual(conn.execute("SELECT status_date FROM brs_bills").fetchone()[0], "2026-10-08")

    def test_reclassify_offline(self):
        conn = store()
        self.run_sources(conn, ["sapl:ro"])
        conn.execute("UPDATE brs_bills SET areas=NULL")
        n, ours = S.reclassify(conn, tax())
        self.assertEqual((n, ours), (3, 1))


class Edition(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        client = FakeClient()
        S.run(self.conn, ["sp", "sapl:ro"], tax(), TODAY, drain.Budget(600), lambda: client,
              now=TODAY + "T10:00:00", workers=1)

    def test_items(self):
        got = brs_edition.items(self.conn, "2026-10-03", "2026-10-10", wl={})
        kinds = sorted((it["kind"], it["key"]) for it in got)
        self.assertEqual(kinds, [("new", "ro/PLO 1542/2026"), ("vote", "ro/v16770")])
        got = brs_edition.items(self.conn, "2026-07-20", "2026-08-10", wl={})
        kinds = sorted((it["kind"], it["key"]) for it in got)
        # ALESP's bill is new on 22 July and its committee vote is on 4 August.
        self.assertEqual(kinds, [("new", "sp/PL 640/2026"),
                                 ("vote", "sp/c1000007752/1000699001")])
        vote = [it for it in got if it["kind"] == "vote"][0]
        text = "\n".join(vote["lines"])
        self.assertIn("2 for, 1 against", text)
        self.assertIn("Against: Luiz Claudio Marcolino", text)

    def test_section_and_post_render(self):
        country = ce.adapter("br")
        text = "# Brazil\n\ncovering 4 October 2026 to 10 October 2026\n\n## Watchlist\n\n- x\n"
        out = brs_edition.post_render(self.conn, country, TODAY, text)
        self.assertIn("## State assemblies", out)
        self.assertLess(out.index("## State assemblies"), out.index("## Watchlist"))
        self.assertIn("ro/PLO 1542/2026", out)
        self.assertIn("Read cleanly (2 of 27", out)
        self.assertIn("ALRS (no answer from outside Brazil)", out)
        self.assertNotIn("—", out)

    def test_quiet_section(self):
        country = ce.adapter("br")
        out = "\n".join(brs_edition.section(self.conn, country, "2026-01-01", "2026-01-08"))
        self.assertIn("Nothing on our ground in the state assemblies read this week.", out)

    def test_via_note_on_alternative_routes(self):
        client = FakeClient()
        S.run(self.conn, ["pe"], tax(), TODAY, drain.Budget(600), lambda: client,
              now=TODAY + "T10:00:00", workers=1)
        got = brs_edition.items(self.conn, "2026-02-01", "2026-02-28", wl={})
        it = [i for i in got if i["key"] == "pe/PLO 3763/2026"][0]
        self.assertIn("(via ALEPE's open-data API)", it["takeaway"])

    def test_coverage_line_marks_laws_only(self):
        client = FakeClient()
        S.run(self.conn, ["pr"], tax(), TODAY, drain.Budget(600), lambda: client,
              now=TODAY + "T10:00:00", workers=1)
        self.assertIn("ALEP (adopted laws only)", brs_edition.reads_line(self.conn))

    def test_dm_notice(self):
        self.assertIsNone(brs_edition.notice(self.conn, TODAY, dm=False))


class AlmgClient(FakeClient):
    """ALMG's open-data API (dadosabertos.almg.gov.br), answered from the
    calls made live on 15 October 2026 (allowed by robots.txt; trimmed)."""

    EMPTY_MEETINGS = b'{"resultadoPesquisaReunioesPlenario": {"tamanhoPagina": 20, "numeroOcorrencias": 0}}'
    NOT_COMPLETE = b'{"reuniao": {"reuniao": {"id": 1, "resultadoCompleto": false}}}'

    @staticmethod
    def pl_page(page):
        """Pages 2 to 5 of the 100 PLs published on 14 August 2026: page 1's
        items renumbered downwards from PL 6042 (20 a page)."""
        data = json.loads(fixture("almg_api_pl_20260814.json"))
        r = data["resultado"]
        first = 6042 - 20 * (page - 2)
        r["listaItem"] = [dict(it, numero=str(first - i)) for i, it in
                          enumerate(r["listaItem"])] if page <= 5 else []
        r["numPagina"] = page
        return json.dumps(data).encode("utf-8")

    def get_bytes(self, url, feed, slug, **kw):
        if "dadosabertos.almg.gov.br" not in url:
            return super().get_bytes(url, feed, slug, **kw)
        self.urls.append(url)
        if any(f in url for f in self.fail):
            raise FetchError(url, feed, slug, 1, "timed out")
        q = dict(part.split("=", 1) for part in url.split("?", 1)[1].split("&")) if "?" in url else {}
        path = url.split("/api/v2/", 1)[1].split("?", 1)[0]

        def covers(day):
            return q.get("ini", "99") <= day <= q.get("fim", "00")
        if path == "deputados/em_exercicio":
            return fixture("almg_api_deputados.json")
        if path == "proposicoes/pesquisa/direcionada":
            if q.get("tipo") == "PL" and covers("20260814"):
                if q.get("p", "1") == "1":
                    return fixture("almg_api_pl_20260814.json")
                return self.pl_page(int(q["p"]))
            if q.get("tipo") == "PEC" and covers("20260814"):
                return fixture("almg_api_pec_20260809_20260815.json")
            return fixture("almg_api_empty.json")
        if path.startswith("proposicoes/"):
            name = "almg_api_" + path.split("/", 1)[1].replace("/", "_").lower() + ".json"
            if os.path.exists(os.path.join(FIX, name)):
                return fixture(name)
            return fixture("almg_api_none.json")
        if path == "plenario/reunioes/pesquisa":
            return (fixture("almg_api_plenario_20260621_20260627.json") if covers("20260623")
                    else self.EMPTY_MEETINGS)
        if path == "plenario/reunioes/detalhes/2026/06/23/14:00":
            return fixture("almg_api_plenario_detalhes_20260623.json")
        if path.startswith("plenario/reunioes/detalhes/"):
            return self.NOT_COMPLETE
        raise FetchError(url, feed, slug, 1, "HTTP Error 404: no fixture")


class MinasGeraisApi(unittest.TestCase):
    """ALMG's open-data API: since 13 November 2026 paged with p= (ALMG lifted
    the robots.txt lines on 10 November and asked us to page), never with
    tp=, ord= or ordenacao=."""

    DAY = "2026-08-20"

    def run_mg(self, conn, client):
        return S.run(conn, ["mg"], tax(), self.DAY, drain.Budget(600), lambda: client,
                     now=self.DAY + "T10:00:00", workers=1, sleep=lambda s: None)

    def test_url_builder_pages_but_never_resizes_or_sorts(self):
        self.assertEqual(S.mg_api_url("proposicoes/pesquisa/direcionada", tipo="PL", ini="20260814",
                                      fim="20260814", formato="json"),
                         "https://dadosabertos.almg.gov.br/api/v2/proposicoes/pesquisa/direcionada"
                         "?tipo=PL&ini=20260814&fim=20260814&formato=json")
        self.assertTrue(S.mg_api_url("proposicoes/pesquisa/direcionada", tipo="PL", p=2)
                        .endswith("?tipo=PL&p=2"))
        for bad in ({"tp": 100}, {"ord": 0}, {"ordenacao": 1}):
            with self.assertRaises(ValueError):
                S.mg_api_url("proposicoes/pesquisa/direcionada", tipo="PL", **bad)

    def test_parsers(self):
        items, n, size = S.parse_mg_api_search(json.loads(fixture("almg_api_pl_20260814.json")))
        self.assertEqual((n, size, len(items)), (100, 20, 20))
        b = S.parse_mg_api_item(items[0])
        self.assertEqual(b["bill_key"], "mg/PL 6067/2026")
        self.assertEqual(b["authors"], "Thiago Cota (PDT)")
        self.assertEqual((b["presented"], b["status_date"]), ("2026-08-14", "2026-08-14"))
        self.assertEqual(b["status"], "Aguardando designação de relator em comissão")
        self.assertEqual(b["committees"], "Comissão de Constituição e Justiça")
        self.assertEqual(b["url"], "https://www.almg.gov.br/projetos-de-lei/PL/6067/2026")
        votes = S.parse_mg_api_plenary(json.loads(fixture("almg_api_plenario_detalhes_20260623.json")))
        self.assertEqual([v["bill_key"] for v in votes],
                         ["mg/PL 4172/2025", "mg/PL 948/2023", "mg/PL 1117/2023"])
        self.assertTrue(all(v["yes"] is None and v["body"] == "plenary" for v in votes))
        meetings, n, _s = S.parse_mg_api_meetings(json.loads(
            fixture("almg_api_plenario_20260621_20260627.json")))
        self.assertEqual(n, 4)
        self.assertEqual(meetings[1], ("2026-06-23", "14:00", "ordinaria"))
        members = S.parse_mg_api_deputies(json.loads(fixture("almg_api_deputados.json")))
        self.assertIn(("mg/12193", "mg", "Adalclever Lopes", "PV"), members)

    def test_bills_votes_and_members_from_the_api(self):
        conn = store()
        client = AlmgClient()
        (_res, gaps) = self.run_mg(conn, client)
        # Paged, never resized or re-sorted; never the website.
        self.assertFalse([u for u in client.urls if S.MG_API_FORBIDDEN.search(u)])
        self.assertFalse([u for u in client.urls if "www.almg.gov.br" in u])
        # The busy week is read page by page (pages 2 to 5), not split by day
        # and not walked bill by bill.
        pl = [u for u in client.urls if "direcionada" in u and "tipo=PL&" in u]
        self.assertEqual([u.rsplit("&p=", 1)[1] for u in pl if "&p=" in u], ["2", "3", "4", "5"])
        self.assertFalse([u for u in client.urls if "/proposicoes/PL/60" in u])
        b = conn.execute("SELECT * FROM brs_bills WHERE bill_key='mg/PL 6067/2026'").fetchone()
        self.assertEqual((b["source"], b["authors"], b["presented"]), ("mg", "Thiago Cota (PDT)", "2026-08-14"))
        for key in ("mg/PL 6043/2026", "mg/PL 6042/2026", "mg/PL 5963/2026", "mg/PEC 68/2026"):
            self.assertTrue(conn.execute("SELECT 1 FROM brs_bills WHERE bill_key=?", (key,)).fetchone(), key)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM brs_bills WHERE uf='mg' AND year=2026"
                                      " AND kind='PL'").fetchone()[0], 100)
        self.assertEqual(gaps, 0)
        meta = brs_store.read_meta(conn, "mg")
        self.assertEqual(meta["route"], "api")
        self.assertEqual(meta["api"]["pending"], [])
        self.assertEqual(meta["api"]["through"], self.DAY)
        # Plenary results: the bill on our ground (pre-natal care, 2023) is
        # read by number and stored with its vote; the other is not kept.
        b = conn.execute("SELECT * FROM brs_bills WHERE bill_key='mg/PL 948/2023'").fetchone()
        self.assertEqual(json.loads(b["areas"]), [1])
        votes = [tuple(r) for r in conn.execute("SELECT vote_key, result, yes FROM brs_votes ORDER BY 1")]
        self.assertIn(("mg/p8522/PL 948/2023/8",
                       "Aprovado em 2º turno na forma do Substitutivo nº 1 ao vencido em 1º turno.", None),
                      votes)
        self.assertFalse([v for v in votes if "4172" in v[0]])
        # Deputies in office, by ALMG id, with party.
        self.assertEqual(conn.execute("SELECT party FROM brs_members WHERE member_key='mg/12193'")
                         .fetchone()[0], "PV")

    def test_unfinished_one_by_one_day_is_searched_again_with_pages(self):
        conn = store()
        brs_store.record_read(conn, "mg", "mg", "ok", None, 20, 20, None, self.DAY + "T09:00:00",
                              meta={"api": {"through": self.DAY, "pending": [
                                  {"kind": "PL", "day": "2026-08-14", "next": 6040, "need": 78}]}})
        client = AlmgClient()
        self.run_mg(conn, client)
        day = [u for u in client.urls if "ini=20260814&fim=20260814" in u]
        self.assertEqual(len(day), 5)
        self.assertEqual(brs_store.read_meta(conn, "mg")["api"]["pending"], [])
        self.assertTrue(conn.execute("SELECT 1 FROM brs_bills WHERE bill_key='mg/PL 5963/2026'").fetchone())

    def test_api_down_falls_back_to_the_website(self):
        conn = store()
        client = AlmgClient(fail=("dadosabertos.almg.gov.br",))
        S.run(conn, ["mg"], tax(), TODAY, drain.Budget(600), lambda: client,
              now=TODAY + "T10:00:00", workers=1, sleep=lambda s: None)
        self.assertEqual(sum("dadosabertos" in u for u in client.urls), 1)
        self.assertTrue(conn.execute("SELECT 1 FROM brs_bills WHERE bill_key='mg/PL 6070/2026'").fetchone())
        gaps = [r[0] for r in conn.execute("SELECT detail FROM gaps WHERE feed='br-states'")]
        self.assertTrue(any("ALMG open-data API not usable this run" in g for g in gaps))
        self.assertEqual(brs_store.read_meta(conn, "mg")["route"], "site")


class WatchlistSeed(unittest.TestCase):
    """config/watchlist-br-states.yaml, seeded 13 October 2026: exact bill
    keys ('<uf>/<type> <number>/<year>') with areas and a why."""

    def test_keys_are_bill_keys_with_areas(self):
        wl = brs_store.watchlist()
        self.assertGreaterEqual(len(wl), 10)
        for key, spec in wl.items():
            self.assertRegex(key, r"^[a-z]{2}/[A-Z]{2,4} \d+/\d{4}$")
            self.assertIn(key.split("/")[0], brs_store.STATES)
            self.assertTrue(spec["areas"] and all(1 <= a <= 15 for a in spec["areas"]), key)
            self.assertTrue(spec["why"], key)
        self.assertEqual(wl["al/PLO 1275/2025"]["areas"], [1])
        self.assertIn("sp/PL 734/2026", wl)

    def test_watched_key_lends_its_areas(self):
        from src import filter as filt
        res = brs_store.add_watch_areas(filt.FilterResult(), "sp/PL 670/2026")
        self.assertEqual(res.issue_areas, [6, 8])
        self.assertIn("watch:sp/PL 670/2026", res.watchlist_hits)


class SantaCatarina(unittest.TestCase):
    """ALESC's e-Legis list (tools/br_states.py fetch_sc), the GitHub-only source."""

    def test_cards(self):
        got = S.parse_sc_cards(fixture("sc_elegis_page1_trimmed.html").decode("utf-8"))
        self.assertEqual([b["bill_key"] for b in got], ["sc/PL 640/2026", "sc/PL 639/2026",
                                                        "sc/PL 638/2026"])
        b = got[0]
        self.assertEqual((b["presented"], b["authors"], b["status"]),
                         ("2026-10-07", "Altair Silva", "Aguardando Publicação"))
        self.assertTrue(b["title"].startswith("Altera a Lei Estadual nº 19.720"))
        self.assertEqual(b["url"], "https://portalelegis.alesc.sc.gov.br/proposicoes/NQeb8")

    def test_first_read_and_via_note(self):
        conn = store()
        client = FakeClient()
        _res, gaps = S.run(conn, ["sc"], tax(), TODAY, drain.Budget(600), lambda: client,
                           now=TODAY + "T10:00:00", workers=1)
        # A first read asks three pages; the third has no fixture: one gap, rows kept.
        self.assertEqual(sum("page=" in u for u in client.urls), 3)
        n = conn.execute("SELECT COUNT(*) FROM brs_bills WHERE uf='sc'").fetchone()[0]
        self.assertEqual(n, 5)
        self.assertEqual(gaps, 1)
        self.assertEqual(brs_store.via("sc"), "(via ALESC's e-Legis portal, read from GitHub)")

    def test_later_read_stops_at_a_page_with_nothing_new(self):
        conn = store()
        S.run(conn, ["sc"], tax(), TODAY, drain.Budget(600), lambda: FakeClient(),
              now=TODAY + "T10:00:00", workers=1)
        brs_store.record_read(conn, "sc", "sc", "ok", None, 5, 5, None, TODAY + "T10:00:00")
        conn.commit()
        client = FakeClient()
        S.run(conn, ["sc"], tax(), TODAY, drain.Budget(600), lambda: client,
              now=TODAY + "T11:00:00", workers=1)
        self.assertEqual(sum("page=" in u for u in client.urls), 1)

    def test_first_page_retried_after_a_refusal(self):
        # 24 October 2026 (Chris, "add the retry to Santa Catarina too"): one
        # GitHub runner's address can be refused where the next is not.
        import urllib.error
        from unittest import mock
        from src import http

        class Refusing(FakeClient):
            refusals = 1

            def get_bytes(self, url, feed, slug, **kw):
                if "page=1" in url and self.refusals:
                    self.refusals -= 1
                    self.urls.append(url)
                    raise FetchError(url, feed, slug, 1, urllib.error.HTTPError(
                        url, 403, "Forbidden", {}, None))
                return super().get_bytes(url, feed, slug, **kw)

        conn = store()
        client = Refusing()
        with mock.patch.object(http.time, "sleep") as slept:
            S.run(conn, ["sc"], tax(), TODAY, drain.Budget(600), lambda: client,
                  now=TODAY + "T10:00:00", workers=1)
        self.assertEqual(sum("page=1" in u for u in client.urls), 2)
        self.assertEqual(slept.call_args_list[0].args[0], 20)
        n = conn.execute("SELECT COUNT(*) FROM brs_bills WHERE uf='sc'").fetchone()[0]
        self.assertEqual(n, 5)

    def test_exclude_sources(self):
        self.assertIn("sc", S.SOURCE_ORDER)
        self.assertIn("sc", S.GITHUB_SOURCES)
        self.assertNotIn("sc", S.NOT_READ)
        self.assertIn("robots.txt disallows", S.NOT_READ["mt"])


if __name__ == "__main__":
    unittest.main()
