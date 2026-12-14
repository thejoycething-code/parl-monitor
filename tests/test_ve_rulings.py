"""Venezuela's Sala Constitucional from the Wayback Machine (14 December 2026): src/ve_tsj.py, tools/ve_rulings.py."""

import gzip
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import courts, db, latam, ve_tsj  # noqa: E402
from src.http import FetchError  # noqa: E402
from tests.test_courts import FakeClient, tool  # noqa: E402

BASE = "http://historico.tsj.gob.ve/decisiones/scon/"
JUNE = BASE + "junio/821-18612-2012-12-0704.HTML"
ENERO = BASE + "enero/206827-0001-11118-2018-17-1219.HTML"
with open(os.path.join(ROOT, "tests", "fixtures", "courts", "ve_821-18612-2012-12-0704.html"), "rb") as fh:
    PAGE = fh.read()
ABORTION = ("<html><body><p>SALA CONSTITUCIONAL</p><p>Magistrada Ponente: LUISA ESTELLA MORALES</p><p>Expediente N° 17-1219"
            "</p><p>El 5 de diciembre de 2017, la ciudadana ANA PÉREZ, titular de la cédula de identidad N° V-12.345.678, "
            "inscrita en el Instituto de Previsión Social del Abogado bajo el N° 32.731, interpuso demanda de nulidad "
            "del artículo 430 del Código Penal, que castiga el aborto, por la violación del derecho a la salud.</p><p>"
            + "La Sala pasa a decidir. " * 30 + "</p><p>DECISIÓN</p><p>Por las razones expuestas, administrando justicia "
            "por autoridad de la ley, declara INADMISIBLE la demanda. Publíquese y regístrese.</p></body></html>"
            ).encode("cp1252")


class TheName(unittest.TestCase):
    def test_every_way_the_files_are_named(self):
        for path, want in {
                "enero/206827-0001-11118-2018-17-1219.HTML": (1, "2018-01-11", "17-1219"),
                "agosto/328468-1264-15823-2023-23-0357.HTML": (1264, "2023-08-15", "23-0357"),
                "Noviembre/1526-161112-2012-12-0246.html": (1526, "2012-11-16", "12-0246"),
                "enero/01-200105-03-1254.HTM": (1, "2005-01-20", "03-1254"),
                "octubre/1251-241000-00-2323%20.HTM": (1251, "2000-10-24", "00-2323"),
                "mayo/199168-370-24517-2017-2017-560.HTML": (370, "2017-05-24", "17-560")}.items():
            got = ve_tsj.facts(BASE + path)
            self.assertEqual(want, (got["number"], got["date"], got["case_no"]), path)

    def test_what_is_no_ruling(self):
        for path in ("octubre/1960-161001-00-2639_archivos/header.htm", "enero/02-3253.HTM", "enero/image001.jpg",
                     "octubre/99-991399-2013-12-0001.HTML"):
            self.assertIsNone(ve_tsj.facts(BASE + path), path)


class ThePage(unittest.TestCase):
    def test_a_real_ruling(self):
        got = ve_tsj.read(PAGE)
        self.assertEqual("LUISA ESTELLA MORALES LAMUÑO", got["judge"])
        self.assertTrue(got["opening"].startswith("El 15 de junio de 2012, fue recibido"), got["opening"][:80])
        self.assertTrue(got["decision"].startswith("declara LA CONSTITUCIONALIDAD"), got["decision"][:80])
        self.assertNotIn("Cúmplase", got["decision"])
        self.assertEqual(got, ve_tsj.read(gzip.compress(PAGE)))

    def test_identity_numbers_are_left_out(self):
        got = ve_tsj.read(ABORTION)
        self.assertNotRegex(got["opening"], r"12\.345\.678|32\.731|cédula")
        self.assertIn("ANA PÉREZ", got["opening"])
        self.assertEqual("declara INADMISIBLE la demanda.", got["decision"])

    def test_a_judge_in_small_letters_and_no_judge(self):
        page = ABORTION.replace("LUISA ESTELLA MORALES".encode("cp1252"), b"Arcadio Delgado Rosales")
        got = ve_tsj.read(page)
        self.assertEqual("Arcadio Delgado Rosales", got["judge"])
        self.assertTrue(got["opening"].startswith("El 5 de diciembre de 2017"), got["opening"][:60])
        self.assertEqual("", ve_tsj.read(page.replace(b"Magistrada Ponente: Arcadio Delgado Rosales", b""))["judge"])

    def test_the_archives_own_page_is_no_ruling(self):
        self.assertIsNone(ve_tsj.read(b"<html>The Wayback Machine has not archived that URL.</html>"))


class TheTool(unittest.TestCase):
    def setUp(self):
        self.mod, self.conn = tool("ve_rulings"), db.init_db(db.connect(":memory:"))
        self.tax = courts.load_taxonomy("ve")

    def pull(self, page=ABORTION, today="2026-12-14", index=None):
        rows = {"enero": "20190101000000 " + ENERO + "\n20190101000000 " + BASE + "enero/image001.jpg\n",
                "junio": "20130101000000 " + JUNE + "\n"}
        routes = [("scon%2F{0}%2F".format(m), index or rows.get(m, "")) for m in ve_tsj.MONTHS]
        client = FakeClient(routes + [("0001-11118", page), ("821-18612", PAGE)])
        client.get_bytes = lambda url, feed, slug, **kw: client._find(url)
        return client, self.mod.pull(self.conn, client, today, self.tax, log=lambda *_a: None)

    def test_read_once_newest_first_and_only_the_archive_is_asked(self):
        client, got = self.pull()
        self.assertEqual((2, 2, 1, 0, 0), tuple(got[k] for k in ("listed", "read", "ours", "left", "gaps")))
        self.assertTrue(all(u.startswith("https://web.archive.org/") for u in client.asked))
        self.assertIn("0001-11118", client.asked[12])
        row = self.conn.execute("SELECT title, areas, url FROM ve_rulings WHERE ruling_key='ve:scon:2018/0001'").fetchone()
        self.assertEqual("Sentencia 1 de 2018, expediente 17-1219", row[0])
        self.assertEqual("[1]", row[1])
        self.assertEqual("https://web.archive.org/web/20190101000000/" + ENERO, row[2])
        self.assertEqual(0, self.pull()[1]["read"])

    def test_a_page_or_an_index_that_does_not_answer_is_a_gap(self):
        self.assertEqual((1, 1), tuple(self.pull(page=FetchError("https://web.archive.org/x", "ve-rulings", "x", 4, "504"))[1][k] for k in ("read", "gaps")))
        self.assertEqual(12, self.pull(index="<html>Temporarily Offline</html>")[1]["gaps"])

    def test_a_violated_right_and_a_childrens_court_are_no_match(self):
        said = ("solicitó la revisión de la sentencia del Tribunal Superior de Protección de Niños, Niñas y Adolescentes "
                "del Estado Aragua, por la violación del derecho a la defensa")
        self.assertEqual([], courts.classify(self.tax, "", courts._masked("ve", said))[0])
        self.assertEqual([], courts.classify(self.tax, "", courts._masked(
            "ve", "el ciudadano Domingo Ramírez, de nacionalidad argentina, interpuso amparo"))[0])
        self.assertEqual("delito de violación sexual", courts._masked("ve", "delito de violación sexual"))
        self.assertEqual(said, courts._masked("co", said))

    def test_the_monitor_shows_a_new_ruling_and_not_the_backfill(self):
        self.pull(today="2026-12-14")
        self.assertEqual([], latam.items_rulings(self.conn, "ve", "2026-12-01", "2026-12-31"))


if __name__ == "__main__":
    unittest.main()
