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
