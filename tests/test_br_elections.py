"""Brazil's Elections page (29 October 2026): src/br_elections.py (aggregate,
store, read), tools/pull_br_elections.py (read once but the current cycle,
gaps keep rows) and src/country_elections_page.py's Brazil page, on extracts
of the TSE's own files as read from the Mac Mini on 29 October 2026
(tests/fixtures/br_elections/: Acre's rows and the President's in Acre and
abroad; the candidates' personal columns blanked). No network."""

import datetime
import gzip
import io
import os
import sqlite3
import sys
import tempfile
import unittest
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import br_elections as be, br_store, br_tse, country_elections_page as cep, db  # noqa: E402
from src.http import FetchError  # noqa: E402
import pull_br_elections as pull  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "br_elections")
STAMP = "2026-10-29T20:00:00+00:00"
TODAY = datetime.date(2026, 10, 29)
CONFIG = {"years": [2026], "current": 2026, "reread_until": "2027-01-02"}


def zipped(kind, year):
    """The fixture extract as the TSE ships it: a zip holding <kind>_<year>_BRASIL.csv."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        with gzip.open(os.path.join(FIX, "{0}_{1}.csv.gz".format(kind, year))) as fh:
            zf.writestr("{0}_{1}_BRASIL.csv".format(kind, year), fh.read())
    return buf.getvalue()


class Client:
    """Canned zips; a URL with no fixture answers 404, `refuse` ones 403."""

    def __init__(self, refuse=()):
        self.refuse, self.asked = set(refuse), []

    def get_bytes(self, url, feed, slug, **_kw):
        self.asked.append(url)
        if url in self.refuse:
            raise FetchError(url, feed, slug, 1, "HTTP Error 403: Forbidden")
        for kind in be.FILES:
            for year in (2026, 2018):
                if url == br_tse.url(kind, year) and os.path.exists(os.path.join(FIX, "{0}_{1}.csv.gz".format(kind, year))):
                    return zipped(kind, year)
        raise FetchError(url, feed, slug, 1, "HTTP Error 404: Not Found")


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    br_store.ensure_schema(conn)
    return conn


def quiet(*_a, **_k):
    pass


class Few(unittest.TestCase):
    """Acre elects 8 deputies, not 513: the plausibility floor is lowered for the fixture."""

    def setUp(self):
        self.old, be.MIN_DEPUTIES = be.MIN_DEPUTIES, 8

    def tearDown(self):
        be.MIN_DEPUTIES = self.old


class AggregateTests(unittest.TestCase):
    def test_candidacies_seats_and_rounds(self):
        cands, seats, rounds, generated = be.candidacies(br_tse.rows(zipped("consulta_cand", 2026), "consulta_cand", 2026))
        self.assertEqual(rounds, {1: ("2026-10-04", "6259"), 2: ("2026-10-25", "6260")})
        self.assertEqual(generated, "2026-10-29")
        self.assertEqual(sum(n for k, n in seats.items() if k[1] == "federal_deputy" and k[2] == "AC"), 8)
        self.assertEqual(sum(n for k, n in seats.items() if k[1] == "senator"), 2)
        self.assertEqual(seats[(2, "governor", "AC", "PP")], 1)
        self.assertEqual(seats[(2, "president", "BR", "PT")], 1)
        # Pablo Marçal's candidacy (28) was replaced: the row with an outcome is kept
        self.assertEqual(cands[(1, "president", "BR", "28")]["name"], "LEONARDO AVALANCHE")

    def test_no_personal_data_is_kept(self):
        row = {"ANO_ELEICAO": "2026", "NR_TURNO": "1", "DS_CARGO": "DEPUTADO FEDERAL", "SG_UF": "AC",
               "NM_URNA_CANDIDATO": "X", "NR_CPF_CANDIDATO": "12345678900", "DS_EMAIL": "a@b", "DT_NASCIMENTO": "1/1/1970",
               "DS_SIT_TOT_TURNO": "ELEITO POR QP"}
        self.assertFalse({"cpf", "email", "birth"} & set(br_tse.candidacy(row)))
        self.assertNotIn("12345678900", repr(br_tse.candidacy(row)))

    def test_a_supplementary_election_is_left_out(self):
        rows = [{"CD_TIPO_ELEICAO": "1", "NR_TURNO": "1", "DS_CARGO": "Governador", "SG_UF": "AC", "SG_PARTIDO": "PT",
                 "QT_VOTOS_NOMINAIS_VALIDOS": "100"},
                {"CD_TIPO_ELEICAO": "2", "NR_TURNO": "1", "DS_CARGO": "Governador", "SG_UF": "AC", "SG_PARTIDO": "PT",
                 "QT_VOTOS_NOMINAIS_VALIDOS": "7"}]
        self.assertEqual(be.party_votes(rows)[(1, "governor", "AC", "PT")][0], 7)

    def test_the_presidents_votes_by_state_and_nationally(self):
        cands, seats, _r, _g = be.candidacies(br_tse.rows(zipped("consulta_cand", 2026), "consulta_cand", 2026))
        votes = be.party_votes(br_tse.rows(zipped("votacao_partido_munzona", 2026), "votacao_partido_munzona", 2026))
        rows = {(r["round"], r["office"], r["uf"], r["candidate"]): r for r in be.results(cands, seats, votes)}
        lula_ac, lula_zz, lula = (rows[(2, "president", uf, "LULA")] for uf in ("AC", "ZZ", "BR"))
        self.assertEqual((lula_ac["votes"], lula_zz["votes"]), (144513, 200154))
        self.assertEqual(lula["votes"], lula_ac["votes"] + lula_zz["votes"])
        self.assertEqual((lula["elected"], lula["seats"], lula_ac["elected"]), (1, 1, None))
        self.assertEqual(rows[(1, "president", "BR", "FLAVIO BOLSONARO")]["elected"], 2)
        mailza = rows[(2, "governor", "AC", "MAILZA ASSIS")]
        self.assertEqual((mailza["votes"], mailza["elected"], mailza["party"]), (272635, 1, "PP"))
        self.assertEqual(rows[(1, "governor", "AC", "ALAN RICK")]["elected"], 2)

    def test_2018_columns(self):
        _c, seats, rounds, _g = be.candidacies(br_tse.rows(zipped("consulta_cand", 2018), "consulta_cand", 2018))
        self.assertEqual(rounds[1][0], "2018-10-07")
        self.assertEqual(sum(n for k, n in seats.items() if k[1] == "federal_deputy"), 8)
        votes = be.party_votes(br_tse.rows(zipped("votacao_partido_munzona", 2018), "votacao_partido_munzona", 2018))
        self.assertEqual(sum(v[0] for k, v in votes.items() if k[1] == "federal_deputy"), 417502)

    def test_turnout_totals(self):
        tots = be.totals(br_tse.rows(zipped("detalhe_votacao_munzona", 2026), "detalhe_votacao_munzona", 2026))
        ac = tots[(2, "governor", "AC")]
        self.assertEqual((ac["electorate"], ac["turnout"], ac["valid"]), (613336, 453334, 411743))
        self.assertIn((2, "president", "ZZ"), tots)


class RunTests(Few):
    def test_the_first_run_then_a_week_later(self):
        conn, client = store(), Client()
        self.assertEqual(pull.run(conn, client, STAMP, CONFIG, log=quiet), [])
        self.assertEqual(len(client.asked), 3)
        self.assertEqual(be.seats_by_party(conn, 2026, "federal_deputy")[0][:2], ("PP", 2))
        self.assertEqual(be.governors(conn, 2026)["AC"]["round"], 2)
        # the current cycle is read again before reread_until, once after it, then never
        self.assertEqual(pull.run(conn, client, "2026-11-05T20:00:00+00:00", CONFIG, log=quiet), [])
        self.assertEqual(len(client.asked), 6)
        pull.run(conn, client, "2027-01-09T20:00:00+00:00", CONFIG, log=quiet)
        self.assertEqual(len(client.asked), 9)
        pull.run(conn, client, "2027-01-16T20:00:00+00:00", CONFIG, log=quiet)
        self.assertEqual(len(client.asked), 9)

    def test_a_past_year_is_read_once(self):
        conn = store()
        conn.execute("INSERT INTO br_elections (year, round, results_read) VALUES (2022, 1, ?)", (STAMP,))
        self.assertFalse(be.due(conn, 2022, CONFIG, TODAY))
        self.assertTrue(be.due(conn, 2018, CONFIG, TODAY))

    def test_a_refusal_is_a_gap_that_keeps_the_rows(self):
        conn = store()
        pull.run(conn, Client(), STAMP, CONFIG, log=quiet)
        before = conn.execute("SELECT COUNT(*) FROM br_election_results").fetchone()[0]
        gaps = pull.run(conn, Client(refuse={br_tse.url("detalhe_votacao_munzona", 2026)}), "2026-11-05T20:00:00+00:00",
                        CONFIG, log=quiet)
        self.assertEqual(len(gaps), 1)
        self.assertIn("403", gaps[0])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM br_election_results").fetchone()[0], before)

    def test_a_truncated_read_is_not_stored(self):
        be.MIN_DEPUTIES = 400
        conn = store()
        gaps = pull.run(conn, Client(), STAMP, CONFIG, log=quiet)
        self.assertIn("truncated", gaps[0])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM br_election_results").fetchone()[0], 0)


class LawTests(unittest.TestCase):
    def test_polling_days(self):
        self.assertEqual(br_tse.polling_days(2026), (datetime.date(2026, 10, 4), datetime.date(2026, 10, 25)))
        self.assertEqual(br_tse.polling_days(2028), (datetime.date(2028, 10, 1), datetime.date(2028, 10, 29)))
        self.assertEqual(br_tse.polling_days(2030), (datetime.date(2030, 10, 6), datetime.date(2030, 10, 27)))

    def test_coming_up(self):
        cards = cep.br_coming_up(be.load_config(), TODAY)
        titles = [c["title"] for c in cards]
        self.assertEqual(titles[:3], ["Diplomação of the elected", "President and Vice-President take office",
                                      "Governors take office"])           # the undated one by mid-December
        self.assertEqual(next(c for c in cards if c["title"] == "Municipal elections 2028")["d2"], "2028-10-29")
        later = cep.br_coming_up(be.load_config(), datetime.date(2027, 3, 1))
        self.assertEqual([c["title"] for c in later], ["Municipal elections 2028", "General elections 2030"])


class PageTests(Few):
    def test_the_page(self):
        conn = store()
        pull.run(conn, Client(), STAMP, CONFIG, log=quiet)
        with tempfile.TemporaryDirectory() as site:
            paths = cep.write(site, "br", "Brazil", conn, TODAY)
            self.assertEqual(len(paths), 1)
            with open(paths[0], encoding="utf-8") as fh:
                page = fh.read()
        for want in ("Mailza Assis", "second round", "check by hand", "1 Oct 2028", "Lula", "No by-elections for Congress",
                     "Tribunal Superior Eleitoral (TSE)", "Chamber of Deputies: 8 seats"):
            self.assertIn(want, page)
        self.assertEqual(cep.write(site, "br", "Brazil", store(), TODAY), [])     # nothing stored, no page

    def test_names(self):
        self.assertEqual(cep.br_name("FLAVIO BOLSONARO"), "Flavio Bolsonaro")
        self.assertEqual(cep.br_name("ACM NETO"), "ACM Neto")
        self.assertEqual(cep.br_name("PROFESSORA MARIA DO CARMO"), "Professora Maria do Carmo")


if __name__ == "__main__":
    unittest.main()
