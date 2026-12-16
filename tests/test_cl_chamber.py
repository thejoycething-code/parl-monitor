"""Chile's speeches, from the BCN's session diaries (tools/cl_chamber.py)."""

import json
import os
import sys
import unittest
from types import SimpleNamespace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import cl_chamber as cc  # noqa: E402
from src import chamber_store as cs, cl_store, db  # noqa: E402
from src.http import FetchError  # noqa: E402

# The shape of Diario 695053 (24 June 2021), cut down; the words on our ground added.
DIARY = """<akomaNtoso xmlns="http://www.akomantoso.org/2.0" xmlns:bcn="http://datos.bcn.cl"><debate>
<meta><TLCPerson showAs="x"/></meta><coverPage><p>El señor NADIE.- portada</p></coverPage><debateBody>
<debateSection name="ProyectoDeLey" bcn:uriProyectoLey="#p"><heading>DESPENALIZACIÓN DEL
 ABORTO (BOLETÍN N° 9895-11)</heading>
<p>El señor UNDURRAGA (Vicepresidente).-</p><p>Tiene la palabra la diputada Flores.</p>
<debateSection name="Participacion"><p/><p>La señora <person refersTo="#per1">FLORES</person> .-</p>
<p> Señor Presidente, votaré en contra del aborto.</p><p>--(Aplausos en tribunas).</p><p>He dicho.</p></debateSection>
<p>El señor PÉREZ (don José) [vía telemática].- El aborto no.</p>
<p>El señor Prosecretario dará lectura a la Cuenta.</p>
<p>El señor PARIS (ministro de Salud).-</p><p>El aborto es un asunto de salud.</p>
</debateSection>
<debateSection name="TextoDebate"><heading>INTEGRACIÓN DE COMISIONES</heading>
<p>El señor NÚÑEZ, don Marco Antonio (Presidente).- Se acuerda.</p>
<p>La señora FLORES.- De acuerdo.</p></debateSection>
<debateSection name="DocumentosDeLaCuenta"><heading>DOCUMENTOS</heading><p>El señor FLORES.- aborto</p></debateSection>
</debateBody></debate></akomaNtoso>""".encode("utf-8")


class TwoLarrainsTests(unittest.TestCase):
    PEOPLE = [("S-?larrain p., carlos", "Larraín P., Carlos", None, None), ("S-34", "Hernán Larraín Fernández", None, None)]

    def test_the_surname_alone(self):
        for house, label, date, key in (("senado", "Larraín", "2012-12-11", "S-34"), ("senado", "Carlos Larraín", "2012-12-11", None),
                                        ("senado", "Larraín", "2018-09-04", None), ("camara", "Larraín", "2012-12-11", None)):
            got = cc.bare(house, label, date, self.PEOPLE)
            self.assertEqual(got and got[0], key, (house, label, date))
        self.assertIsNone(cc.bare("senado", "Larraín", "2012-12-11", self.PEOPLE[:1]))      # not voting about then


class TextTests(unittest.TestCase):
    def test_contributions(self):
        said = cc.contributions(DIARY)
        self.assertEqual([(t["name"], t["role"]) for t in said], [
            ("Undurraga", "chair"), ("Flores", "member"), ("Pérez", "member"), ("Paris", "minister"),
            ("Núñez", "chair"), ("Flores", "member")])
        self.assertEqual(said[1]["text"], "Señor Presidente, votaré en contra del aborto.\nHe dicho.")
        self.assertEqual(said[1]["debate"], "DESPENALIZACIÓN DEL ABORTO (BOLETÍN N° 9895-11)")
        self.assertEqual((said[2]["given"], said[2]["text"]),
                         ("José", "El aborto no.\nEl señor Prosecretario dará lectura a la Cuenta."))
        self.assertEqual(said[5]["debate"], "INTEGRACIÓN DE COMISIONES")

    def test_labels(self):
        for text, want in (
                ("El señor NÚÑEZ, don Marco Antonio (Presidente).- Se abre.",
                 ("Núñez", "Marco Antonio", "Presidente", "chair", False, "Se abre.")),
                ("La señora RINCÓN, doña Ximena (ministra del Trabajo) [de pie].-",
                 ("Rincón", "Ximena", "ministra del Trabajo", "minister", True, "")),
                ("El señor GARCÍA (ministro secretario general de la Presidencia).-",
                 ("García", "", "ministro secretario general de la Presidencia", "minister", False, "")),
                ("El señor ZAPATA (abogado defensor).-", ("Zapata", "", "abogado defensor", "guest", False, "")),
                ("El señor ALLIENDE ( Prosecretario ).-", ("Alliende", "", "Prosecretario", "chair", False, "")),
                ("El señor VAN RYSSELBERGHE.-", ("Van Rysselberghe", "", "", "member", False, "")),
                ("El señor UNDURRAGA (Vicepresidente)-.", ("Undurraga", "", "Vicepresidente", "chair", False, ""))):
            self.assertEqual(cc.label(text), want)
        self.assertIsNone(cc.label("El señor Secretario da lectura a la Cuenta.- Es larga."))


class RunTests(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(db.connect(":memory:"))
        cl_store.ensure_schema(self.conn)
        for key, name, sex in (("D-1", "Camila Flores Oporto", "Femenino"), ("D-2", "Iván Flores García", "Masculino"),
                               ("D-3", "JOSÉ PÉREZ ARRIAGADA", None), ("D-4", "Pérez L., Leopoldo", None),
                               ("D-5", "Ana Soto Pérez", None)):
            self.conn.execute("INSERT INTO cl_members (member_key, chamber, name, sex) VALUES (?,'camara',?,?)",
                              (key, name, sex))
            self.conn.execute("INSERT INTO cl_votes (division_key, member_key, position, party) VALUES "
                              "('camara-1',?,'Afirmativo','X')", (key,))
        self.conn.execute("INSERT INTO cl_divisions (division_key, chamber, date) VALUES ('camara-1','camara',"
                          "'2021-06-01T10:00:00')")
        self.conn.execute("INSERT INTO cl_party_spells VALUES ('D-1','RN','Renovación Nacional','2018-03-11',NULL)")

    def test_who_spoke_is_never_guessed(self):
        roll = cc.Roll(self.conn)
        near = roll.near("camara", "2021-06-24")
        self.assertEqual(cc.resolve("Flores", "", near, True)[0], "D-1")
        self.assertEqual(cc.resolve("Flores", "Iván", near, False)[0], "D-2")
        self.assertIsNone(cc.resolve("Flores", "", near))
        self.assertIsNone(cc.resolve("Pérez", "", near, False))              # two, sex not on file
        self.assertEqual(cc.resolve("Pérez", "Leopoldo", near, False)[0], "D-4")
        self.assertIsNone(cc.resolve("Arriagada", "", near))                  # a mother's surname
        senate = [("S-1", "García R., José", "", None), ("S-2", "José García Ruminot", None, None),
                  ("S-3", "Juan Luis Castro González", None, "PS"), ("S-4", "Castro P., Juan", None, None)]
        self.assertEqual(cc.resolve("García", "", senate)[0], "S-2")          # one senator, listed twice
        self.assertEqual(cc.resolve("Castro", "Juan Luis", senate)[0], "S-3")
        self.assertIsNone(cc.resolve("Castro", "Juan", senate))
        senate += [("S-6", "Alejandro García-Huidobro Sanfuentes", None, None), ("S-7", "Víctor Pérez Varela", None, None)]
        self.assertEqual(cc.resolve("García", "", senate)[0], "S-2")
        self.assertEqual(cc.resolve("García-Huidobro", "", senate)[0], "S-6")
        self.assertEqual(cc.resolve("Pérez Varela", "", senate)[0], "S-7")
        self.assertEqual(cc.resolve("Prokurica", "", senate + [("S-8", "Baldo Prokurica", None, None)])[0], "S-8")
        self.assertIsNone(cc.resolve("García", "", senate + [("S-5", "Pedro García Rojas", None, None)]))
        self.assertEqual(roll.near("camara", "2015-06-24"), [])
        self.assertEqual(roll.near("senado", "2021-06-24"), [])
        self.assertEqual((roll.party("D-1", "2021-06-24", "X"), roll.party("D-2", "2021-06-24", "X")), ("RN", "X"))

    def run_window(self, since, until=None):
        asked = []

        def row(n, date, who, xml=True):
            b = {"d": {"value": "http://datos.bcn.cl/recurso/cl/documento/%d" % n}, "date": {"value": date},
                 "who": {"value": "http://datos.bcn.cl/recurso/cl/organismo/" + who}}
            return dict(b, xml={"value": "x"}) if xml else b

        class Client:
            def get_json(self, url, *a, **k):
                return {"results": {"bindings": [row(7, "2021-06-24", "camara-de-diputados"),
                                                 row(8, "2021-06-23", "senado", xml=False),
                                                 row(9, "2021-06-23", "congreso-pleno")]}}

            def get_bytes(self, url, *a, **k):
                if url.endswith("/8.txt"):                   # no XML, and no plain text either: no gap
                    raise FetchError(url, "cl-chamber", "texto-8", 1, "HTTP Error 500")
                asked.append(url)
                return DIARY
        run = cs.Run("cl", self.conn, Client(), "2021-09-13", since,
                     SimpleNamespace(exhausted=lambda: False), cs.load_taxonomies("cl"), log=lambda *_: None)
        run.until = until
        cc.speeches(run)
        return asked, run

    def test_a_diary_with_no_xml_is_read_from_its_plain_text(self):
        text = ("\ufeffÍNDICE GENERAL\nII. APERTURA DE LA SESIÓN13\nI. ASISTENCIA\nEl señor NADIE.- No.\n"
                "II. APERTURA DE LA SESIÓN \nLa señora FERNÁNDEZ, doña Maya (Presidenta).- Se abre la sesión.\n"
                "V. OBJETO DE LA SESIÓN\nANÁLISIS DE LA LEY DE ABORTO EN TRES CAUSALES\n"
                "El señor DÍAZ.- Señora Presidenta, el aborto.\n\nSigo.\n"
                "GUILLERMO CUMMING DÍAZ,\nJefe de la Redacción de Sesiones.\nVI. DOCUMENTOS DE LA CUENTA\nEl señor OTRO.- No.\n")
        client = SimpleNamespace(get_bytes=lambda *a, **k: text.encode("utf-8"))
        got = cc.contributions(cc.from_text(client, "8"))
        self.assertEqual([(c["name"], c["role"], c["debate"], c["text"]) for c in got], [
            ("Fernández", "chair", "APERTURA DE LA SESIÓN", "Se abre la sesión."),
            ("Díaz", "member", "ANÁLISIS DE LA LEY DE ABORTO EN TRES CAUSALES", "Señora Presidenta, el aborto.\nSigo.")])
        text = "En estos momentos no se encuentra disponible la Versión Oficial de la presente sesión."
        self.assertIsNone(cc.from_text(client, "8"))

    def test_a_file_the_library_cannot_serve_is_read_from_its_sections(self):
        def section(name, first, words):
            return {"s": {"value": "http://datos.bcn.cl/recurso/cl/documento/7/seccion/akn7-" + name},
                    "x": {"value": '<debateSection id="akn7-{0}" name="ProyectoDeLey"><heading>LEY {1}</heading>'
                                   '<p id="akn7-{0}-p{2}">El señor {1}.-</p><p id="akn7-{0}-p{3}">Hola.</p>'
                                   "</debateSection>".format(name, words, first, first + 1)}}

        def refuse(*a, **k):
            raise FetchError("u", "cl-chamber", "diario-7", 2, OSError("HTTP 500"))

        def client(*sections):
            return SimpleNamespace(get_bytes=refuse,
                                   get_json=lambda *a, **k: {"results": {"bindings": list(sections)}})
        whole = [section("ad1", 5, "TRES"), section("ds10", 3, "DOS"), section("ds9", 1, "UNO")]
        got = cc.contributions(cc.text_of(client(section("ds9-ds2", 1, "UNO"), *whole), "7"))
        self.assertEqual([(c["name"], c["debate"], c["text"]) for c in got],
                         [("Uno", "LEY UNO", "Hola."), ("Dos", "LEY DOS", "Hola."), ("Tres", "LEY TRES", "Hola.")])
        for part in ([], whole[:1]):                    # none, or paragraphs 5 and 6 alone
            with self.assertRaises(FetchError):
                cc.text_of(client(*part), "7")

    def test_a_run(self):
        asked, run = self.run_window("2021-01-01", "2021-12-31")
        self.assertEqual(asked, ["https://datos.bcn.cl/recurso/cl/documento/7.xml"])
        self.assertEqual(self.run_window("2021-08-20")[0], [])                # read once, the weekly too
        rows = self.conn.execute("SELECT speaker, party, chamber, role, areas, url FROM cl_speeches "
                                 "ORDER BY speech_id").fetchall()
        self.assertEqual([tuple(r[:4]) for r in rows], [
            ("Camila Flores Oporto", "RN", "Cámara de Diputados", "member"),
            ("José Pérez Arriagada", "X", "Cámara de Diputados", "member"),
            ("Paris, ministro de Salud", None, "Cámara de Diputados", "minister")])
        self.assertIn(1, json.loads(rows[0][4]))                           
        self.conn.execute("UPDATE cl_speeches SET party=NULL")                # a party on file later is put on
        self.run_window("2021-08-20")
        self.assertEqual([r[0] for r in self.conn.execute("SELECT party FROM cl_speeches ORDER BY speech_id")],
                         ["RN", None, None])
        self.assertEqual(rows[0][5], "https://datos.bcn.cl/recurso/cl/documento/7")


if __name__ == "__main__":
    unittest.main()
