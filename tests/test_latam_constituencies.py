"""The Latin America edition's Constituencies page (29 October 2026):
src/latam_constituencies.py (parse, store, draw) and
tools/pull_latam_seat_results.py (read once, gaps keep rows), on the official
files as read from the Mac Mini on 29 October 2026
(tests/fixtures/latam_seat_results/: Panama's cuadros and the ONE's table
whole, Uruguay's desglose one row in 90, Colombia's mesa-a-mesa file cut to
its first rows with the candidates' identity numbers blanked). No network."""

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

from src import country_site, db, latam_constituencies as lc  # noqa: E402
from src.http import FetchError  # noqa: E402
import pull_latam_seat_results as pull  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "latam_seat_results")
STAMP = "2026-10-29T11:00:00+00:00"
TODAY = datetime.date(2026, 10, 29)
FILES = {"pa_parties": "pa-cuadro-04-diputados-partidos.csv.gz", "pa_elected": "pa-cuadro-06-proclamados.csv.gz",
         "uy_desglose": "uy-desglose.csv.gz", "co_mmv": "co-mmv-presidente2v-sample.zip", "do_one": "do-one-presidenciales.csv.gz"}


def raw(parser):
    path = os.path.join(FIX, FILES[parser])
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rb") as fh:
        return fh.read()


class Client:
    def __init__(self, refuse=()):
        self.refuse, self.asked = set(refuse), []
        self.by_url = {url: parser for _cc, _ev, _t, url, parser, _a in lc.EVENTS}

    def get_bytes(self, url, feed, slug, **kw):
        self.asked.append((url, kw.get("archive", True)))
        if url in self.refuse:
            raise FetchError(url, feed, slug, 1, "HTTP Error 403: Forbidden")
        return raw(self.by_url[url])


def quiet(*_a, **_k):
    pass


def store(members=True):
    conn = db.init_db(sqlite3.connect(":memory:"))
    if members:
        seen = "2026-10-27T10:00:00+00:00"
        conn.execute("INSERT INTO pa_members (member_id, name, party, province, circuit, first_seen, last_seen) VALUES "
                     "(1, 'YESICA ROMERO', 'Cambio Democrático', 'Bocas del Toro', '1-1', ?, ?)", (seen, seen))
        conn.execute("INSERT INTO uy_members (chamber, name, party, departamento, first_seen, last_seen) VALUES "
                     "('representantes', 'ABDALA SCHWARZ, PABLO DANIEL', 'Nacional', 'Montevideo', ?, ?)", (seen, seen))
        conn.execute("INSERT INTO uy_members (chamber, name, party, departamento, first_seen, last_seen) VALUES "
                     "('representantes', 'GONE, OLD MEMBER', 'Colorado', 'Salto', '2024-01-01', '2025-02-01')")
        conn.execute("INSERT INTO co_members (member_key, chamber, name, party, department, first_seen, last_seen) VALUES "
                     "('camara/x', 'camara', 'Ruiz Pérez Ana', 'PARTIDO LIBERAL', 'VALLE', ?, ?)", (seen, seen))
        conn.execute("INSERT INTO do_members (member_key, legislador_id, name, role, party, province, constituency, period, "
                     "first_seen, last_seen) VALUES ('cd/1', 1, 'Juan Bolívar Cuevas Davis', 'Diputado', 'PRM', 'Bahoruco', "
                     "'n/a', '2024-2028', ?, ?)", (seen, seen))
        conn.execute("INSERT INTO pe_members (member_key, chamber, name, party, district, status, first_seen, last_seen) VALUES "
                     "('diputados/x', 'diputados', 'Infantes Castañeda, Mery Eliana', 'fuerza-popular', 'amazonas', "
                     "'en-ejercicio', ?, ?)", (seen, seen))
        conn.commit()
    return conn


class ParseTests(unittest.TestCase):
    def test_panama_circuits(self):
        rows = lc.parse_pa_parties(raw("pa_parties"))
        self.assertEqual(len({r["area_code"] for r in rows}), 39)
        c11 = {r["option_key"]: r for r in rows if r["area_code"] == "1.1"}
        self.assertEqual(c11["prd"]["votes"], 17287)
        self.assertEqual(c11["valid"]["votes"], 77413)
        self.assertEqual(c11["prd"]["parent"], "Bocas del Toro")
        # 'N/P': a party with no list in a circuit has no row there.
        self.assertNotIn("pais", {r["option_key"] for r in rows if r["area_code"] == "2.2"})
        elected = lc.parse_pa_elected(raw("pa_elected"))
        self.assertEqual(len(elected), 71)
        first = [r for r in elected if r["area_code"] == "1.1"]
        self.assertEqual([(r["option"], r["party"], r["votes"], r["note"]) for r in first][0],
                         ("Yesica Romero", "CD", 16927, "Residuo"))

    def test_uruguay_departments(self):
        rows = lc.parse_uy_desglose(raw("uy_desglose"))
        self.assertEqual(len({r["area_code"] for r in rows}), 19)
        self.assertIn("Montevideo", {r["area"] for r in rows})
        mo = [r for r in rows if r["area_code"] == "MO"]
        self.assertAlmostEqual(sum(r["share"] for r in mo), 100, delta=0.05)

    def test_colombia_departments(self):
        rows = lc.parse_co_mmv(raw("co_mmv"))
        self.assertEqual({r["area"] for r in rows}, {"Antioquia"})   # the sample's first rows are all Antioquia's
        names = {r["option"] for r in rows if r["kind"] == "candidate"}
        self.assertEqual(names, {"Iván Cepeda Castro", "Abelardo de la Espriella"})
        self.assertFalse(any(any(ch.isdigit() for ch in n) for n in names))

    def test_dominican_provinces(self):
        rows = lc.parse_do_one(raw("do_one"))
        areas = {r["area"] for r in rows}
        self.assertIn("En el Exterior", areas)                       # every country abroad summed
        self.assertNotIn("Estados Unidos", areas)
        self.assertEqual(len(areas), 34)                             # 32 provinces, the prisons, abroad

    def test_a_file_we_do_not_know_is_unreadable(self):
        for fn in (lc.parse_pa_parties, lc.parse_pa_elected, lc.parse_uy_desglose, lc.parse_do_one):
            with self.assertRaises(lc.Unreadable):
                fn(b"a;b;c\n1;2;3\n")


class PullTests(unittest.TestCase):
    def test_read_once_and_gaps_keep_rows(self):
        conn, client = store(), Client()
        self.assertEqual(pull.run(conn, client, STAMP, log=quiet), [])
        self.assertEqual(len(client.asked), len(lc.EVENTS))
        self.assertFalse(any(a for url, a in client.asked if url.endswith(".zip") or "desglose" in url))
        again = Client()
        pull.run(conn, again, STAMP, log=quiet)
        self.assertEqual(again.asked, [])
        url = [ev[3] for ev in lc.EVENTS if ev[1] == "pa-2024-elected"][0]
        gaps = pull.run(conn, Client(refuse={url}), STAMP, countries={"pa"}, refresh=True, log=quiet)
        self.assertEqual(len(gaps), 1)
        self.assertEqual(lc.stored(conn, "pa", "pa-2024-elected"), 71)


class PageTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        pull.run(self.conn, Client(), STAMP, log=quiet)
        self.site = tempfile.mkdtemp()

    def page(self):
        paths = lc.write(self.site, "latam", self.conn, TODAY)
        self.assertEqual(len(paths), 1)
        with open(paths[0], encoding="utf-8") as fh:
            return fh.read()

    def tab(self, html, cc):
        return html.split('data-t="{0}"'.format(cc))[1].split("</section>")[0]

    def test_a_tab_per_member_results_first(self):
        html = self.page()
        bar = html.split('id="lc-tabs"')[1].split("</div>")[0]
        self.assertEqual(bar.count("<button"), 11)
        self.assertLess(bar.index(">Panama<"), bar.index(">Chile<"))
        pa = self.tab(html, "pa")
        self.assertEqual(pa.count("<tr data-q="), 39)
        self.assertIn("Yesica Romero", pa)
        self.assertIn("Residuo", pa)
        self.assertIn("Yesica Romero <span", pa)                    # the sitting member, title-cased, by circuit 1-1
        self.assertIn("CC0", pa)

    def test_members_join_their_areas(self):
        html = self.page()
        uy = self.tab(html, "uy")
        self.assertIn("Pablo Daniel Abdala Schwarz", uy)
        self.assertNotIn("Old Member", uy)                          # not seen for months: not sitting
        self.assertIn("Ruiz Pérez Ana", self.tab(html, "co"))      # 'VALLE' is Valle del Cauca
        do = self.tab(html, "do")
        row = [r for r in do.split("<tr data-q=") if "Baoruco" in r][0]
        self.assertIn("Juan Bolívar Cuevas Davis", row)              # Bahoruco, the ONE's Baoruco
        pe = self.tab(html, "pe")
        self.assertIn("Mery Eliana Infantes Castañeda", pe)
        self.assertIn("Fuerza Popular", pe)
        self.assertIn("ONPE", pe)

    def test_members_without_an_area_say_so(self):
        html = self.page()
        self.assertIn("Not collected", self.tab(html, "ec"))
        self.assertIn("no member with an area is held yet", self.tab(html, "gt"))

    def test_no_store_rows_no_page(self):
        self.assertEqual(lc.write(self.site, "latam", store(members=False), TODAY), [])
        self.assertEqual(lc.write(self.site, "ca", self.conn, TODAY), [])

    def test_the_sidebar_links_it(self):
        self.page()
        old = country_site.SITE_DIR
        try:
            country_site.use_site(self.site)
            ed = country_site.edition("latam")
        finally:
            country_site.use_site(old)
        self.assertIn("Constituencies", [t[1] for t in ed["tools"]])
        self.assertEqual(country_site.country_active(ed, "constituencies.html"), "/latam/constituencies.html")


if __name__ == "__main__":
    unittest.main()
