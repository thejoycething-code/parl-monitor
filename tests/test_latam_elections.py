"""The Latin America edition's Elections page (29 October 2026):
src/latam_elections.py (parse, store, draw), tools/pull_latam_elections.py
(read once, gaps keep rows) and config/latam_elections.yaml, on the official
files as read from the Mac Mini on 29 October 2026
(tests/fixtures/latam_elections/: Panama's and the ONE's tables whole,
Uruguay's and Colombia's cut to their first rows, the Colombian candidates'
identity numbers blanked). No network."""

import datetime
import gzip
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import country_elections_page as cep, country_site, db, latam_elections as le  # noqa: E402
from src.http import FetchError  # noqa: E402
import pull_latam_elections as pull  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "latam_elections")
STAMP = "2026-10-29T11:00:00+00:00"
TODAY = datetime.date(2026, 10, 29)
FILES = {"co_mmv": "co-mmv-presidente2v-sample.zip", "uy_desglose": "uy-desglose.csv.gz", "uy_totales": "uy-totales.csv.gz",
         "pa_president": "pa-cuadro-02-presidente.csv.gz", "pa_seats": "pa-cuadro-07-curules.csv.gz",
         "do_one": "do-one-presidenciales.csv.gz"}


def raw(parser):
    path = os.path.join(FIX, FILES[parser])
    if path.endswith(".gz"):
        with gzip.open(path, "rb") as fh:
            return fh.read()
    with open(path, "rb") as fh:
        return fh.read()


class Client:
    def __init__(self, refuse=()):
        self.refuse, self.asked = set(refuse), []
        self.by_url = {url: parser for *_x, url, parser, _a in le.EVENTS}

    def get_bytes(self, url, feed, slug, **kw):
        self.asked.append((url, kw.get("archive", True)))
        if url in self.refuse:
            raise FetchError(url, feed, slug, 1, "HTTP Error 403: Forbidden")
        return raw(self.by_url[url])


def quiet(*_a, **_k):
    pass


def store():
    return db.init_db(sqlite3.connect(":memory:"))


class ParseTests(unittest.TestCase):
    def test_colombia_mesa_a_mesa(self):
        rows = {r["option_key"]: r for r in le.parse_co_mmv(raw("co_mmv"))}
        self.assertEqual(rows["26-1"]["option"], "Iván Cepeda Castro")
        self.assertEqual(rows["26-1"]["party"], "Movimiento Político Pacto Histórico")
        self.assertEqual(rows["1003-2"]["option"], "Abelardo de la Espriella")
        self.assertEqual({rows[k]["kind"] for k in ("996", "997", "998")}, {"blank", "null", "unmarked"})
        # Shares of the valid votes, blank included; null and unmarked have none.
        self.assertAlmostEqual(sum(r["share"] for r in rows.values() if r["share"] is not None), 100, delta=0.05)
        self.assertIsNone(rows["997"]["share"])
        self.assertEqual(sum(r["votes"] for r in rows.values()),
                         sum(int(l.split(";")[11]) for l in self._escrutinio()))

    def _escrutinio(self):
        import io
        import zipfile
        z = zipfile.ZipFile(io.BytesIO(raw("co_mmv")))
        name = [n for n in z.namelist() if n.endswith(".csv")][0]
        return [l for l in z.read(name).decode("latin-1").splitlines() if l.count(";") >= 11]

    def test_uruguay(self):
        rows = le.parse_uy_desglose(raw("uy_desglose"))
        self.assertIn("Partido Frente Amplio", [r["option"] for r in rows])
        self.assertAlmostEqual(sum(r["share"] for r in rows), 100, delta=0.05)
        tot = {r["option_key"]: r["votes"] for r in le.parse_uy_totales(raw("uy_totales"))}
        self.assertGreater(tot["TotalVotosEmitidos"], tot["TotalEnBlanco"])

    def test_panama(self):
        pres = {r["option"]: r for r in le.parse_pa_president(raw("pa_president"))}
        self.assertEqual(pres["José Raúl Mulino Quintero"]["votes"], 778763)
        self.assertEqual(pres["José Raúl Mulino Quintero"]["party"], "Alianza para Salvar Panamá")
        self.assertEqual(pres["Martín Torrijos"]["votes"], 364536)
        self.assertEqual(sum(r["votes"] for r in pres.values()), 2275179)        # cuadro 2's own total of valid votes
        seats = {r["option"]: r["seats"] for r in le.parse_pa_seats(raw("pa_seats"))}
        self.assertEqual(sum(seats.values()), 71)
        self.assertEqual(seats["Libre Postulación"], 20)
        self.assertNotIn("Vamos con Todo Panamá", seats)                        # an alliance's own row

    def test_dominican_republic(self):
        by = le.parse_do_one(raw("do_one"))
        self.assertEqual(sorted(by), ["2016", "2020", "2024"])
        top = max(by["2024"], key=lambda r: r["votes"])
        self.assertEqual(top["option"], "Partido Revolucionario Moderno y aliados")
        self.assertAlmostEqual(top["share"], 57.44, places=2)

    def test_a_file_we_do_not_know_is_unreadable(self):
        for fn in (le.parse_uy_desglose, le.parse_uy_totales, le.parse_pa_president, le.parse_pa_seats, le.parse_do_one):
            with self.assertRaises(le.Unreadable):
                fn(b"a;b;c\n1;2;3\n")
        import io
        import zipfile
        buf = io.BytesIO()
        zipfile.ZipFile(buf, "w").writestr("x.txt", "nothing")
        with self.assertRaises(le.Unreadable):
            le.parse_co_mmv(buf.getvalue())


class PullTests(unittest.TestCase):
    def test_every_event_once(self):
        conn, client = store(), Client()
        self.assertEqual(pull.run(conn, client, STAMP, log=quiet), [])
        self.assertEqual(len(client.asked), len(le.EVENTS))
        self.assertEqual({r[0] for r in conn.execute("SELECT DISTINCT cc FROM latam_election_results")},
                         {"co", "uy", "pa", "do"})
        # The large files are not archived; their URL is the provenance.
        self.assertFalse(any(a for url, a in client.asked if url.endswith(".zip") or "desglose" in url))
        again = Client()
        pull.run(conn, again, "2026-11-01T11:00:00+00:00", log=quiet)
        self.assertEqual(again.asked, [])                 # results do not change: nothing is read twice
        pull.run(conn, again, "2026-11-01T11:00:00+00:00", countries={"pa"}, refresh=True, log=quiet)
        self.assertEqual(len(again.asked), 2)

    def test_a_refused_file_is_a_gap_that_keeps_what_is_stored(self):
        conn = store()
        pull.run(conn, Client(), STAMP, log=quiet)
        url = [ev[4] for ev in le.EVENTS if ev[1] == "pa-2024-president"][0]
        gaps = pull.run(conn, Client(refuse={url}), STAMP, countries={"pa"}, refresh=True, log=quiet)
        self.assertEqual(len(gaps), 1)
        self.assertEqual(le.stored(conn, "pa", "pa-2024-president"), 8)


def hf_rows():
    """Rows shaped like the Hugging Face copy's Parquet (22 November 2026), as
    tools/co_congress_hf.py hands them over: the special votes under the copy's
    own (swapped) names; a candidate identity number the reader must ignore."""
    out = []
    for corp, circ in (("SENADO", "NACIONAL"), ("SENADO", "INDIGENAS"), ("CAMARA", "TERRITORIAL DEPARTAMENTAL"),
                       ("CAMARA", "AFRO-DESCENDIENTES")):
        for mesa in range(2):
            out += [
                {"corporacion": corp, "circunscripcion_nombre": circ, "cod_partido": "00026", "partido": "PACTO HISTÓRICO",
                 "cod_candidato": "001", "tipo_registro": "CANDIDATO", "tipo_voto_especial": None, "votos": 40,
                 "candidato_cedula": "12345678"},
                {"corporacion": corp, "circunscripcion_nombre": circ, "cod_partido": "00026", "partido": "PACTO HISTÓRICO",
                 "cod_candidato": "000", "tipo_registro": "SOLO_PARTIDO", "tipo_voto_especial": None, "votos": 10},
                {"corporacion": corp, "circunscripcion_nombre": circ, "cod_partido": "00004", "partido": "PARTIDO CENTRO DEMOCRÁTICO",
                 "cod_candidato": "003", "tipo_registro": "CANDIDATO", "tipo_voto_especial": None, "votos": 30},
                {"corporacion": corp, "circunscripcion_nombre": circ, "cod_partido": "00000", "partido": None,
                 "cod_candidato": "996", "tipo_registro": "ESPECIAL", "tipo_voto_especial": "TARJETAS_NO_MARCADAS", "votos": 20},
                {"corporacion": corp, "circunscripcion_nombre": circ, "cod_partido": "00000", "partido": None,
                 "cod_candidato": "997", "tipo_registro": "ESPECIAL", "tipo_voto_especial": "VOTOS_NULOS", "votos": 5},
                {"corporacion": corp, "circunscripcion_nombre": circ, "cod_partido": "00000", "partido": None,
                 "cod_candidato": "998", "tipo_registro": "ESPECIAL", "tipo_voto_especial": "VOTO_EN_BLANCO", "votos": 3},
            ]
    return out


class ColombiaCongressTests(unittest.TestCase):
    def events(self, rows=None):
        return le.co_congress_events(le.co_congress_sum(hf_rows() if rows is None else rows))

    def test_lists_summed_and_specials_named_as_the_registraduria_does(self):
        ev = self.events()
        self.assertEqual(sorted(ev), ["co-2026-house", "co-2026-house-afro-descendientes", "co-2026-senate",
                                      "co-2026-senate-indigenas"])
        title, rows = ev["co-2026-senate"]
        self.assertEqual(title, "Congress election: Senate, national list")
        by = {r["option_key"]: r for r in rows}
        self.assertEqual(by["pacto historico"]["votes"], 100)    # the list's own votes and its candidates', two mesas
        self.assertEqual(by["pacto historico"]["option"], "Pacto Histórico")
        self.assertEqual(by["pacto historico"]["kind"], "party")
        self.assertEqual(by["partido centro democratico"]["votes"], 60)
        # The copy's TARJETAS_NO_MARCADAS are the blank votes (996), its VOTO_EN_BLANCO the unmarked (998).
        self.assertEqual((by["996"]["kind"], by["996"]["votes"]), ("blank", 40))
        self.assertEqual((by["997"]["kind"], by["997"]["votes"]), ("null", 10))
        self.assertEqual((by["998"]["kind"], by["998"]["votes"]), ("unmarked", 6))
        # Shares of the valid votes, blank included (200); null and unmarked have none.
        self.assertEqual(by["pacto historico"]["share"], 50.0)
        self.assertEqual(by["996"]["share"], 20.0)
        self.assertIsNone(by["998"]["share"])

    def test_one_party_s_department_lists_are_one_row(self):
        rows = hf_rows() + [{"corporacion": "CAMARA", "circunscripcion_nombre": "TERRITORIAL DEPARTAMENTAL",
                             "cod_partido": "00099", "partido": "PACTO HISTÓRICO", "cod_candidato": "000",
                             "tipo_registro": "SOLO_PARTIDO", "tipo_voto_especial": None, "votos": 7}]
        by = {r["option_key"]: r for r in self.events(rows)["co-2026-house"][1]}
        self.assertEqual(by["pacto historico"]["votes"], 107)
        self.assertEqual(sum(r["kind"] == "party" for r in by.values()), 2)

    def test_identity_numbers_are_never_read(self):
        self.assertNotIn("candidato_cedula", le.CO_HF_COLUMNS)
        self.assertFalse(any("candidato_nombre" in c or "apellido" in c for c in le.CO_HF_COLUMNS))
        for _t, rows in self.events().values():
            for r in rows:
                self.assertNotIn("12345678", repr(r))

    def test_an_unknown_special_vote_or_a_missing_chamber_is_unreadable(self):
        rows = hf_rows()
        rows[3] = dict(rows[3], tipo_voto_especial="OTRO")
        with self.assertRaises(le.Unreadable):
            self.events(rows)
        with self.assertRaises(le.Unreadable):
            self.events([r for r in hf_rows() if r["corporacion"] == "SENADO"])

    def test_the_tool_reads_the_partition_folder(self):
        import co_congress_hf as tool
        self.assertEqual(tool.partition("/c/data/cod_corporacion=002/cod_departamento=68/data_0.parquet",
                                        "cod_corporacion"), "002")
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, "cod_corporacion=001", "cod_departamento=01"))
        for name in ("cod_corporacion=001/cod_departamento=01/data_0.parquet", ".DS_Store"):
            open(os.path.join(d, name), "w").close()
        self.assertEqual([os.path.basename(p) for p in tool.parquet_files(d)], ["data_0.parquet"])

    def test_the_page_draws_both_chambers_with_the_credit(self):
        conn = store()
        pull.run(conn, Client(), STAMP, log=quiet)
        for event, (title, rows) in self.events().items():
            le.store(conn, "co", event, le.CO_CONGRESS_DATE, title, rows, le.CO_HF_URL, STAMP)
        site = tempfile.mkdtemp()
        with open(cep.write(site, "latam", "Latin America (11)", conn, TODAY)[0], encoding="utf-8") as fh:
            html = fh.read()
        res = html.split('id="results"')[1].split('id="glance"')[0]
        self.assertIn("Congress election: Senate, national list", res)
        self.assertIn("Congress election: House of Representatives, territorial seats summed nationally", res)
        self.assertNotIn("Afro-Colombian seats", res)                # stored, not drawn
        self.assertIn(le.CO_HF_DATASET, res)
        self.assertIn("CC BY 4.0", html)
        self.assertIn("Iván Cepeda Castro", res)                      # the presidential tables stay


class PageTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        pull.run(self.conn, Client(), STAMP, log=quiet)
        self.site = tempfile.mkdtemp()

    def page(self, conn=None):
        paths = cep.write(self.site, "latam", "Latin America (11)", conn or self.conn, TODAY)
        self.assertEqual(len(paths), 1)
        with open(paths[0], encoding="utf-8") as fh:
            return fh.read()

    def test_every_member_has_a_row(self):
        html = self.page()
        glance = html.split('id="glance"')[1]
        for cc in country_site.members("latam"):
            self.assertIn("<b>{0}</b>".format(country_site._cc_name(cc) if cc != "do" else "Dominican Republic"), glance)
        self.assertEqual(glance.count("<tr>"), 12)                          # the header and 11 members
        self.assertEqual(glance.count(">collected<"), 4)
        self.assertIn("4 of 11", html)

    def test_no_date_is_guessed(self):
        html = self.page()
        up = html.split('id="el-up"')[1].split("</section>")[0]
        cfg = le.load_config()
        dated = sum(1 for m in cfg.values() for n in m["next"] if n.get("date"))
        self.assertEqual(up.count("data-cd="), dated)
        self.assertIn("date not fixed yet", up)                             # Guatemala: not convened
        self.assertIn("Not confirmed: the CNE", up)                         # Ecuador's sectionals
        self.assertIn('data-cd="2027-02-28"', up)                           # El Salvador, the TSE's own date
        self.assertLess(up.index('data-cd="2027-02-28"'), up.index('data-cd="2029-05-06"'))

    def test_no_unverified_past_date_is_stated(self):
        cfg = le.load_config()
        glance = self.page().split('id="glance"')[1]
        for m in cfg.values():
            for x in m["last"]:
                if x.get("status") == "tbc":
                    self.assertNotIn("date", x)                      # a tbc entry carries no date at all
                    self.assertTrue(x.get("why"))
                else:
                    self.assertTrue(x.get("source"), x)              # a stated date names the page it was read on
        self.assertIn("2026 <span class=\"el-mu\">(date to be confirmed)</span>: Presidential election, run-off", glance)
        self.assertNotIn("7 Jun 2026", glance)
        self.assertNotIn("4 Oct 2026", glance)
        self.assertNotIn("16 Nov 2025", glance)
        self.assertIn("21 Jun 2026: Presidential election, run-off", glance)
        # The KPI's last poll is a verified one only.
        self.assertIn("21 Jun 2026</b><span>last poll: Colombia", self.page())

    def test_results_and_credits(self):
        html = self.page()
        res = html.split('id="results"')[1].split('id="glance"')[0]
        self.assertIn("Iván Cepeda Castro", res)
        self.assertIn("José Raúl Mulino Quintero", res)
        self.assertIn("Partido Revolucionario Moderno y aliados", res)
        self.assertIn("Results not collected: ONPE", res)
        self.assertIn("521 MB", res)
        self.assertIn("Registraduría Nacional del Estado Civil", html)
        self.assertIn("CC0", html)
        self.assertIn("ODbL", html)

    def test_without_results_the_dates_still_show(self):
        html = self.page(store())
        self.assertIn("0 of 11", html)
        self.assertIn('data-cd="2028-05-21"', html)

    def test_only_the_latam_edition(self):
        self.assertEqual(le.write(self.site, "pe", "Peru", self.conn, TODAY), [])

    def test_the_sidebar_links_it(self):
        self.page()
        old = country_site.SITE_DIR
        try:
            country_site.use_site(self.site)
            ed = country_site.edition("latam")
        finally:
            country_site.use_site(old)
        self.assertIn("Elections", [t[1] for t in ed["tools"]])
        self.assertEqual(country_site.country_active(ed, "elections.html"), "/latam/elections.html")


if __name__ == "__main__":
    unittest.main()
