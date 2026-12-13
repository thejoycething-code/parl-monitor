"""Honduras's speeches, from the actas C-Libre published (tools/hn_chamber.py)."""

import json
import os
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import hn_chamber as hn  # noqa: E402
from src import chamber_store as cs, db  # noqa: E402

PAGE = """<ul><li><a href="http://clibrehonduras.com/wp-content/uploads/2022/03/G-9-2017.pdf">Acta 09</a></li>
<li><a href="images/Doc/actas_CN/2017/G-10-2017.pdf">Acta 10</a></li><li><a href="/otro.pdf">Otro</a></li></ul>"""
LIST = json.dumps([{"slug": "actas-2017", "link": "https://clibrehonduras.com/2022/03/15/actas-2017/"},
                   {"slug": "actas-del-congreso-nacional-2011-2021", "link": "x"}])

# The shape of acta 9 of 2017, cut down; the words on our ground added.
ACTA = """A C T A No.9
En la Ciudad de Tegucigalpa, Municipio del Distrito Central, en el Salón de
Sesiones del Congreso Nacional, a los veinte días del mes de Julio del año Dos
Mil Diecisiete, siendo las 9:58 de la noche, se inició la sesión presidida por el
Honorable Diputado Presidente Antonio César Rivera Callejas.
1.- La Secretaría procedió a la comprobación del quórum.
5.- La Secretaría anunció el punto Dictámenes:
1) Dictamen favorable presentado por la Comisión Especial nombrada para
dictaminar el Proyecto de Decreto orientado a reformar la LEY DE SALUD.
La Secretaría anunció la discusión del Artículo 1, interviniendo el Honorable
Diputado Jari Dixon Herrera Hernández quien expresó: Gracias Presidente,
hablaré del aborto
- 51 -
en esta sesión.
Continuando en el uso de la palabra el Honorable Diputado Presidente
Antonio César Rivera Callejas manifestó: Adelante.
El Doctor Francisco Javier Álvarez, Asesor de la Comisión del Código Penal
apuntó: El aborto está en el Código. En la discusión de este Artículo 4, intervino
la Honorable Diputada Doris Alejandrina Gutiérrez enfatizó: El aborto no.
6.- Se suspendió la sesión a las 8:12 de la noche.- 122 -
7.- La Presidencia previa comprobación del quórum efectuada por la
Secretaría, reanudó la sesión el día Miércoles 2 de Agosto del año Dos Mil
Diecisiete, a las 4:00 de la tarde.
8.- La Secretaría anunció el punto Dictámenes:
3) Se anunció la discusión en tercer debate del CAPÍTULO IV, DELITOS CONTRA
LA VIDA del CÓDIGO PENAL.
a) Las personas que practiquen el Decreto de este artículo.
El Honorable Diputado Juan Pérez puntualizó: El aborto, Señor Presidente.
"""


class TextTests(unittest.TestCase):
    def test_the_list(self):
        self.assertEqual([(a["id"], a["title"], a["url"]) for a in hn.listed(PAGE, 2017)], [
            ("G-9-2017", "Acta 09", "https://clibrehonduras.com/wp-content/uploads/2022/03/G-9-2017.pdf"),
            ("G-10-2017", "Acta 10", "https://clibrehonduras.com/images/Doc/actas_CN/2017/G-10-2017.pdf")])

    def test_the_day(self):
        for words, year, want in (
                ("a los veintiuno días del mes de Marzo del año Dos Mil Dieciocho, siendo", 2018, "2018-03-21"),
                ("a los catorce días del mes Mayo del año Dos Mil Catorce, siendo", 2014, "2014-05-14"),
                ("el uno de Marzo del año Dos Mil Once, siendo", 2011, "2011-03-01"),
                ("a los treinta y un días del mes de Octubre del año Dos Mil Doce", 2012, "2012-10-31"),
                ("a los dos días del mes de Noviembre del año Dos Mil Seis", 2016, "2016-11-02"),
                ("en el Salón de Sesiones", 2016, None)):
            self.assertEqual(hn.printed_date("Congreso Nacional, " + words, year), want, words)

    def test_contributions(self):
        said = hn.contributions(ACTA, 2017)
        self.assertEqual([(t["kind"], t["name"], t["date"]) for t in said], [
            ("member", "Jari Dixon Herrera Hernández", None), ("chair", "Presidente Antonio César Rivera Callejas", None),
            ("guest", "Doctor Francisco Javier Álvarez, Asesor de la Comisión del Código Penal", None),
            ("member", "Doris Alejandrina Gutiérrez", None), ("member", "Juan Pérez", "2017-08-02")])
        self.assertEqual(said[0]["text"], "Gracias Presidente, hablaré del aborto en esta sesión.")
        self.assertEqual(said[2]["text"], "El aborto está en el Código.")       # the minutes' own words cut
        self.assertEqual(said[3]["text"], "El aborto no.")                      # the next item ends it
        self.assertEqual(said[0]["debate"], "Proyecto de Decreto orientado a reformar la LEY DE SALUD")
        self.assertEqual(said[4]["debate"], "CAPÍTULO IV, DELITOS CONTRA LA VIDA del CÓDIGO PENAL")


class RunTests(unittest.TestCase):
    def run_once(self, conn, until):
        asked = []

        class Client:
            def get_bytes(self, url, *a, **k):
                asked.append(url.rsplit("/", 1)[-1] or url.rsplit("/", 2)[-2])
                return (LIST if "wp-json" in url else PAGE if url.endswith("/") else "%PDF").encode()
        run = cs.Run("hn", conn, Client(), "2026-12-13", "2017-01-01", SimpleNamespace(exhausted=lambda: False),
                     cs.load_taxonomies("hn"), log=lambda *_: None)
        run.until = until
        with mock.patch.object(hn, "pdf_text", lambda raw: ACTA):
            hn.speeches(run)
        return asked[1:]

    def test_a_run(self):
        conn = db.init_db(db.connect(":memory:"))
        conn.execute("INSERT INTO hn_members (user_id, display_name, party) VALUES (7, 'JARI DIXON HERRERA HERNÁNDEZ', 'LIBRE')")
        self.assertEqual(self.run_once(conn, None), [])                       # the weekly: no later year is up
        self.assertEqual(self.run_once(conn, "2017-12-31"), ["actas-2017", "G-10-2017.pdf", "G-9-2017.pdf"])
        self.assertEqual(self.run_once(conn, "2017-12-31"), ["actas-2017"])   # read once
        rows = [tuple(r) for r in conn.execute("SELECT speaker, person_id, party, role, date FROM hn_speeches "
                                               "WHERE doc_id='G-9-2017' ORDER BY rowid")]
        self.assertEqual(rows, [
            ("Jari Dixon Herrera Hernández", "7", None, "member", "2017-07-20"),
            ("Doctor Francisco Javier Álvarez, Asesor de la Comisión del Código Penal", None, None, "guest", "2017-07-20"),
            ("Doris Alejandrina Gutiérrez", None, None, "member", "2017-07-20"),
            ("Juan Pérez", None, None, "member", "2017-08-02")])


if __name__ == "__main__":
    unittest.main()
