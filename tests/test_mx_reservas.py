"""Mexico's reservas from the Gaceta Parlamentaria's Proyecto de Acta
(tools/mx_reservas.py, 20 October 2026). Fixture: the Gaceta issue of 25 June
2025 as the Wayback Machine holds it (the Chamber's hosts do not answer UK
addresses), which narrates the sitting of 24 June 2025: the Guardia
Nacional law, 46 reservas, votes 349-132 and 351-124. No network."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, mx_store  # noqa: E402
from src.http import FetchError  # noqa: E402
import mx_reservas as mr  # noqa: E402

PAGE = open(os.path.join(ROOT, "tests", "fixtures", "mx_reservas", "gaceta-20250625.html"),
            encoding="utf-8", errors="replace").read()


class ParseTests(unittest.TestCase):
    def test_acta(self):
        blocks = mr.parse_acta(PAGE)
        b = [x for x in blocks if any((v["favor"], v["contra"]) == (351, 124) for v in x["votes"])][0]
        self.assertEqual(len(b["reservas"]), 46)
        fates = [r["fate"] for r in b["reservas"]]
        self.assertEqual((fates.count("desechada"), fates.count("retirada"), fates.count("aceptada")),
                         (30, 13, 3))

    def test_tally_wordings(self):
        cases = {"351 votos a favor y 124 votos en contra": (351, 124),
                 "278 votos a favor, 25 en contra y 136 en abtención": (278, 25),
                 "324 votos a favor, 119 en contra y una abstención": (324, 119),
                 "368 votos a favor y 104 abstenciones": (368, 0),
                 "unanimidad de 421 votos": (421, 0),
                 "mayoría calificada de 335 votos a favor y 111 en contra": (335, 111),
                 "449 votos a favor y uno en contra": (449, 1),
                 "483 votos": (483, 0),
                 "mayoría calificada de trescientos treinta y dos votos a favor, y ciento diecinueve en contra":
                     (332, 119),
                 "unanimidad de cuatrocientos dieciocho votos": (418, 0)}
        for words, want in cases.items():
            v = mr.tally_of(words, "")
            self.assertEqual((v["favor"], v["contra"]), want, words)

    def test_only_the_acta_of_the_day(self):
        page = ("<p>Cámara de Diputados del Congreso de la Unión celebrada el martes 6 de octubre de 2026</p>"
                "<p>En votación nominal, por 300 votos a favor y 100 en contra, se aprueba, en lo general y en lo "
                "particular, lo no reservado. • Ana Pérez López, de Morena, quien solicita que su propuesta sea "
                "retirada. la Presidencia, de conformidad. En votación nominal, por 299 votos a favor y 92 en "
                "contra, se aprueba, en lo general y en lo particular, el dictamen.</p>"
                "<p>Cámara de Diputados del Congreso de la Unión celebrada el miércoles 7 de octubre de 2026</p>"
                "<p>En votación nominal, por 325 votos a favor y 114 en contra, se aprueba, en lo general y en lo "
                "particular, lo no reservado. En votación nominal, por 310 votos a favor y 97 en contra, se "
                "aprueba, el dictamen.</p>")
        six = mr.parse_acta(page, "2026-10-06")
        self.assertEqual([[(v["favor"], v["contra"]) for v in b["votes"]] for b in six], [[(300, 100), (299, 92)]])
        self.assertEqual([r["fate"] for r in six[0]["reservas"]], ["retirada"])
        self.assertEqual(len(mr.parse_acta(page, "2026-10-07")), 1)
        self.assertEqual(mr.parse_acta(page, "2026-10-08"), [])

    def test_near_tally_only_when_alone(self):
        block = {"votes": [{"favor": 302, "contra": 112, "what": "el proyecto"}]}
        self.assertEqual(mr.match(block, [{"division_key": "a", "favor": 302, "contra": 113}]), "a")
        self.assertIsNone(mr.match(block, [{"division_key": "a", "favor": 302, "contra": 113},
                                           {"division_key": "b", "favor": 303, "contra": 112}]))
        self.assertEqual(mr.match(block, [{"division_key": "a", "favor": 302, "contra": 113},
                                          {"division_key": "b", "favor": 302, "contra": 112}]), "b")

    def test_url(self):
        self.assertEqual(mr.day_url("2025-06-25"),
                         "https://gaceta.diputados.gob.mx/Gaceta/66/2025/jun/20250625.html")
        self.assertEqual(mr.day_url("2019-04-08"),
                         "https://gaceta.diputados.gob.mx/Gaceta/64/2019/abr/20190408.html")

    def test_lxiv_acta_wording(self):
        # 10 December 2026: the LXIV writes "los artículos no reservados" and dashes each reserva.
        page = ("<p>De la sesión de la Cámara de Diputados del Congreso de la Unión, celebrada el jueves 13 de "
                "septiembre de 2018, correspondiente al primer periodo.</p><p>En votación nominal por cuatrocientos "
                "treinta y tres votos a favor; nueve en contra; y una abstención, se aprueba en lo general y en lo "
                "particular los artículos no reservados. A discusión en lo particular: - Soraya Pérez Munguía, del "
                "Partido Revolucionario Institucional, al artículo dos, que en votación económica se desecha la "
                "propuesta. En votación nominal por doscientos cuarenta y seis votos a favor; y ciento once en "
                "contra, se aprueban en lo particular los artículos reservados.</p>")
        got = mr.parse_acta(page, "2018-09-13")
        self.assertEqual(len(got), 1)
        self.assertEqual([(r["presenter"], r["fate"]) for r in got[0]["reservas"]],
                         [("Soraya Pérez Munguía", "desechada")])

    def test_plural_and_mid_sentence_votes(self):
        # 11 December 2026: "se aprueban ... los artículos no reservados" (LXV) and a
        # vote opened mid-sentence (LXIV) both open and close a block.
        page = ("<p>Cámara de Diputados del Congreso de la Unión, celebrada el lunes 24 de abril de 2023</p>"
                "<p>En votación nominal, por unanimidad de 481 votos, se aprueban, en lo general y en lo "
                "particular, los artículos no reservados del proyecto de decreto. • Lilia Aguilar Gil, del "
                "Partido del Trabajo, a los artículos uno y dos, que no se admiten a discusión; se desecha. "
                "La Presidencia, de conformidad. Sin más oradores registrados en votación nominal, por "
                "unanimidad de 481 votos, se aprueba, en lo general y en lo particular, el proyecto de decreto.</p>")
        got = mr.parse_acta(page, "2023-04-24")
        self.assertEqual([[(v["favor"], v["contra"]) for v in b["votes"]] for b in got], [[(481, 0), (481, 0)]])
        self.assertEqual([r["presenter"] for r in got[0]["reservas"]], ["Lilia Aguilar Gil"])

    def test_prose_and_dashed_bulleted_reservas(self):
        # 11 December 2026: a lone reserva narrated in prose, and a dashed presenter whose reservas are bulleted.
        page = ("<p>Cámara de Diputados del Congreso de la Unión, celebrada el jueves 4 de abril de 2019</p>"
                "<p>En votación nominal por unanimidad de cuatrocientos treinta y nueve votos, se aprueba en lo "
                "general y en lo particular los artículos no reservados. Se concede el uso de la palabra a la "
                "diputada María Guadalupe Edith Castañeda Ortiz, de Morena, para presentar propuestas de "
                "modificación a los artículos segundo y tercero transitorios, que, en votación económica, se "
                "acepta y en votación nominal por trescientos setenta y dos votos a favor; y cuarenta y nueve en "
                "contra, se aprueba en lo particular, la supresión de los artículos transitorios.</p>")
        got = mr.parse_acta(page, "2019-04-04")
        self.assertEqual([(r["presenter"], r["party"], r["fate"]) for r in got[0]["reservas"]],
                         [("María Guadalupe Edith Castañeda Ortiz", "Morena", "aceptada")])
        page = ("<p>Cámara de Diputados del Congreso de la Unión, celebrada el martes 27 de noviembre de 2018</p>"
                "<p>En votación nominal por cuatrocientos sesenta y nueve votos a favor; tres en contra; y seis "
                "abstenciones, se aprueba en lo general y en lo particular los artículos no reservados. Se somete a "
                "discusión en lo particular: - Claudia Pastor Badilla, del Partido Revolucionario Institucional: "
                "• Al artículo treinta y ocho, que en votación económica no se admite a discusión, se desecha. "
                "• Al artículo treinta y nueve, que en votación económica no se admite a discusión, se desecha. "
                "- Kehila Abigail Ku Escalante, de Movimiento Ciudadano, al artículo treinta y ocho, que en "
                "votación económica no se admite a discusión, se desecha. En votación nominal por doscientos "
                "ochenta votos a favor; y ciento setenta y uno en contra, se aprueban los artículos reservados.</p>")
        got = mr.parse_acta(page, "2018-11-27")
        self.assertEqual([r["presenter"] for r in got[0]["reservas"]],
                         ["Claudia Pastor Badilla", "Kehila Abigail Ku Escalante"])

    def test_old_acta_wording(self):
        # LXI-LXIII actas (15 December 2026): spelled-out heading dates, "Se
        # aprobaron ... los artículos no reservados por N votos", reservas in
        # prose, the reserved articles' vote "en votación nominal se aprobó".
        page = ("<p>Acta de la sesión de la Cámara de Diputados del Congreso de la Unión, celebrada el martes "
                "dieciséis de febrero de dos mil doce. Se aprobaron en lo general y en lo particular los "
                "artículos no reservados por 359 votos, 3 en contra. Se concedió el uso de la palabra al "
                "diputado Juan Enrique Ibarra Pedroza, del Partido del Trabajo, para presentar propuesta de "
                "modificación al artículo 20 Bis, que en votación económica se desechó. En votación nominal "
                "se aprobó el artículo 20 Bis, en términos del dictamen por 358 votos a favor, 18 en contra. "
                "El siguiente punto del orden del día.</p>")
        blocks = mr.parse_acta(page, "2012-02-16")
        self.assertEqual(len(blocks), 1)
        b = blocks[0]
        self.assertEqual([(v["favor"], v["contra"]) for v in b["votes"]], [(359, 3), (358, 18)])
        self.assertEqual([(r["presenter"], r["party"], r["fate"]) for r in b["reservas"]],
                         [("Juan Enrique Ibarra Pedroza", "Partido del Trabajo", "desechada")])
        divs = [{"division_key": "dip-61-1", "favor": 358, "contra": 18},
                {"division_key": "dip-61-2", "favor": 359, "contra": 3}]
        self.assertEqual(mr.match(b, divs), "dip-61-1")
        self.assertEqual(mr.parse_acta(page, "2012-02-17"), [])

    def test_old_acta_votes_article_by_article(self):
        # The LXII actas vote reserved articles one by one, bulleting the
        # reservas: each vote owns the reservas narrated since the vote before.
        page = ("Cámara de Diputados del Congreso de la Unión, celebrada el jueves veintidós de noviembre de dos "
                "mil doce. Se aprobaron en lo general y en lo particular los artículos no reservados por 333 votos "
                "a favor, 50 en contra. • Lilia Aguilar Gil, del Partido del Trabajo, para presentar propuesta de "
                "modificación al artículo 32. En votación económica no se admitió a discusión. En votación nominal "
                "se aprobó en lo particular el artículo 32 en los términos del dictamen por 383 votos a favor y 22 "
                "en contra. • Rocío Esmeralda Reza Gallegos, del Partido Acción Nacional, para presentar propuesta "
                "de modificación al artículo 37. En votación económica se aceptó. En votación nominal se aprobó en "
                "lo particular el artículo 37 por 219 votos a favor, 133 en contra. El siguiente punto del orden "
                "del día.")
        blocks = mr.parse_acta(page, "2012-11-22")
        self.assertEqual([[(v["favor"], v["contra"]) for v in b["votes"]] for b in blocks],
                         [[(333, 50), (383, 22)], [(333, 50), (219, 133)]])
        self.assertEqual([[(r["presenter"], r["fate"]) for r in b["reservas"]] for b in blocks],
                         [[("Lilia Aguilar Gil", "desechada")], [("Rocío Esmeralda Reza Gallegos", "aceptada")]])

    def test_old_acta_count_first_ordinals_semicolons_and_lists(self):
        # 15 December 2026: "por 403 votos; 32 en contra", "artículos 1o., 2o.",
        # the count before the verb, and reservas listed with semicolons.
        page = ("Cámara de Diputados del Congreso de la Unión, celebrada el martes diecinueve de octubre de dos mil "
                "diez. Se aprobaron en lo general y en lo particular los artículos no impugnados del proyecto de "
                "decreto por 403 votos; 32 en contra y 6 abstenciones. Presentan propuestas de modificación los "
                "diputados: Ramón Jiménez López, del Partido de la Revolución Democrática, con relación a los "
                "artículos 1o. y 2o., que en votación económica se desecha la propuesta; Laura Itzel Castillo "
                "Juárez, del Partido del Trabajo, al artículo 3o., que en votación económica se desecha. "
                "En votación nominal, se aprobaron en lo particular los artículos 1o., 2o. y 3o., en los términos "
                "del dictamen, por 343 votos; 74 en contra y una abstención. Pasó al Senado. "
                "En votación nominal, por 351 votos a favor, 130 en contra y 10 abstenciones, se aprobó en lo "
                "general y en lo particular los artículos no impugnados del proyecto de decreto.")
        blocks = mr.parse_acta(page, "2010-10-19")
        self.assertEqual([(v["favor"], v["contra"]) for v in blocks[0]["votes"]], [(403, 32), (343, 74)])
        self.assertEqual([(r["presenter"], r["fate"]) for r in blocks[0]["reservas"]],
                         [("Ramón Jiménez López", "desechada"), ("Laura Itzel Castillo Juárez", "desechada")])
        self.assertEqual([(m.group(1)[:12], m.group(2)[:7]) for m in mr.old_votes(page)][-1],
                         ("en lo genera", "351 vot"))

    def test_old_acta_purpose_before_the_name(self):
        # 16 December 2026: "para presentar sus propuestas ... al diputado X" and
        # "a la diputada X, del Partido Y, para referirse al artículo".
        page = ("Cámara de Diputados del Congreso de la Unión, celebrada el jueves veinte de octubre de dos mil "
                "once. Se aprobaron en lo general y en lo particular los artículos no reservados por 380 votos, "
                "3 en contra. Se concedió el uso de la palabra para presentar sus propuestas de modificación a los "
                "artículos reservados 2o. y 6o. transitorios al diputado Mario Alberto di Costanzo Armenta, del "
                "Partido del Trabajo. En votación económica se desecharon. En votación nominal se aprobaron en lo "
                "particular los artículos reservados 2o. y 6o. transitorios por 311 votos a favor; 56 en contra.")
        b = mr.parse_acta(page, "2011-10-20")[0]
        self.assertEqual([(v["favor"], v["contra"]) for v in b["votes"]], [(380, 3), (311, 56)])
        self.assertEqual([(r["presenter"], r["party"], r["fate"]) for r in b["reservas"]],
                         [("Mario Alberto di Costanzo Armenta", "Partido del Trabajo", "desechada")])

    def test_spelled_tallies_with_accents_and_joined_tens(self):
        self.assertEqual((mr.tally_of("trescientos cinco votos a favor, veintidós en contra y diecisiete "
                                      "abstenciones", "x")["contra"]), 22)
        self.assertEqual(mr.tally_of("trescientos sesenta votos a favor y cincuentainueve en contra", "x")["contra"],
                         59)

    def test_nominal_vote_on_one_reserva(self):
        # 16 December 2026: the LXI voted some reservas nominally; SITL titles
        # them "(... si se acepta la modificación propuesta ...)".
        self.assertTrue(mr.is_reserva_vote("(en lo particular, el artículo 35, fracción VI, si se acepta la "
                                           "modificación propuesta)"))
        self.assertFalse(mr.is_reserva_vote("en lo particular los artículos reservados"))
        page = ("Cámara de Diputados del Congreso de la Unión, celebrada el martes veinticinco de octubre de dos "
                "mil once. Se da lectura a la propuesta de modificación al artículo treinta y cinco presentada por "
                "la diputada Adriana Hinojosa Céspedes, del Partido Acción Nacional. En votación nominal se desecha "
                "por ciento cincuenta votos a favor; ciento setenta y seis en contra, y una abstención. Se da "
                "lectura a la propuesta de adición al artículo setenta y uno por el diputado Arturo Santana Alfaro "
                "del Partido de la Revolución Democrática. En votación nominal se desecha por ciento sesenta y "
                "cinco votos a favor; doscientos trece en contra.")
        blocks = mr.parse_acta(page, "2011-10-25")
        self.assertEqual([((b["votes"][0]["favor"], b["votes"][0]["contra"]), b["reservas"][0]["presenter"],
                           b["reservas"][0]["fate"]) for b in blocks],
                         [((150, 176), "Adriana Hinojosa Céspedes", "desechada"),
                          ((165, 213), "Arturo Santana Alfaro", "desechada")])
        divs = [{"division_key": "dip-61-1", "favor": 165, "contra": 211}]
        self.assertEqual(mr.match(blocks[1], divs), "dip-61-1")

    def test_is_reserved_in_every_wording(self):
        # 15 December 2026: back to the LXI; mixed case, unaccented, one article.
        yes = ["X (EN LO PARTICULAR LOS ARTÍCULOS RESERVADOS, EN TÉRMINOS DEL DICTAMEN)",
               "X (en lo particular los artículos reservados, en sus términos)",
               "X (en lo particular, el artículo 35, fracción VIII, reservado, en sus términos)",
               "X (EN LO PARTICULAR LOS ARTICULOS RESERVADOS EN TERMINOS DEL DICTAMEN)"]
        no = ["X (en lo general y en lo particular los artículos no reservados)",
              "X (EN LO GENERAL Y EN LO PARTICULAR LOS ARTÍCULOS NO RESERVADOS)", "X (en lo general)"]
        self.assertTrue(all(mr.is_reserved(t) for t in yes))
        self.assertFalse(any(mr.is_reserved(t) for t in no))
        self.assertEqual(mr.leg_of("2010-03-09"), 61)
        self.assertIn("/Gaceta/62/2014/", mr.day_url("2014-03-04"))


class Client:
    def __init__(self):
        self.asked = []

    def get_text(self, url, feed, slug, **kw):
        self.asked.append(url)
        if url.endswith("20250625.html"):
            return PAGE
        raise FetchError(url, feed, slug, 1, "HTTP Error 404: Not Found")


class RunTests(unittest.TestCase):
    def test_run_ties_the_reservas_to_the_vote(self):
        conn = db.init_db(db.connect(":memory:"))
        mx_store.ensure_schema(conn)
        ins = ("INSERT INTO mx_divisions (division_key, chamber, legislature, votaciont, date, title, favor, "
               "contra) VALUES (?,?,?,?,?,?,?,?)")
        conn.execute(ins, ("dip-66-118", "diputados", 66, 118, "2025-06-24", "LEY DE LA GUARDIA NACIONAL (EN LO "
                           "GENERAL Y EN LO PARTICULAR LOS ARTÍCULOS NO RESERVADOS)", 349, 132))
        conn.execute(ins, ("dip-66-119", "diputados", 66, 119, "2025-06-24", "LEY DE LA GUARDIA NACIONAL (EN LO "
                           "PARTICULAR LOS ARTÍCULOS RESERVADOS, EN TÉRMINOS DEL DICTAMEN)", 351, 124))
        # An earlier legislature's reserved-articles vote (10 December 2026):
        # asked too, under its own /Gaceta/64/ folder; no acta found here.
        conn.execute(ins, ("dip-64-500", "diputados", 64, 500, "2020-04-29", "LEY X (EN LO PARTICULAR LOS "
                           "ARTÍCULOS RESERVADOS)", 300, 100))
        conn.commit()
        self.assertEqual([c["division_key"] for c in mr.candidates(conn)], ["dip-66-119", "dip-64-500"])
        client = Client()
        read, stored, gaps = mr.run(conn, client, "2026-10-26", None, log=lambda *a: None)
        self.assertEqual((read, stored, gaps), (1, 46, 0))
        self.assertIn("https://gaceta.diputados.gob.mx/Gaceta/64/2020/abr/20200430.html", client.asked)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM mx_reservas WHERE division_key='dip-66-119'")
                         .fetchone()[0], 46)
        self.assertEqual([c["division_key"] for c in mr.candidates(conn)], ["dip-64-500"])  # 66 read once

    def test_a_tally_that_matches_nothing_is_a_gap(self):
        conn = db.init_db(db.connect(":memory:"))
        mx_store.ensure_schema(conn)
        conn.execute("INSERT INTO mx_divisions (division_key, chamber, legislature, votaciont, date, title, favor, "
                     "contra) VALUES ('dip-66-9', 'diputados', 66, 9, '2025-06-24', 'X (EN LO PARTICULAR LOS "
                     "ARTÍCULOS RESERVADOS)', 300, 100)")
        conn.commit()
        read, stored, gaps = mr.run(conn, Client(), "2026-10-26", None, log=lambda *a: None)
        self.assertEqual((read, stored, gaps), (1, 0, 1))

    def test_same_tally_as_the_no_reservado_vote(self):
        # 11 December 2026: both votes unanimous at 481; only the reserved-articles vote is matched.
        conn = db.init_db(db.connect(":memory:"))
        mx_store.ensure_schema(conn)
        ins = ("INSERT INTO mx_divisions (division_key, chamber, legislature, votaciont, date, title, favor, "
               "contra) VALUES (?,?,?,?,?,?,?,?)")
        conn.execute(ins, ("dip-66-118", "diputados", 66, 118, "2025-06-24", "LEY DE LA GUARDIA NACIONAL (EN LO "
                           "GENERAL Y EN LO PARTICULAR LOS ARTÍCULOS NO RESERVADOS)", 351, 124))
        conn.execute(ins, ("dip-66-119", "diputados", 66, 119, "2025-06-24", "LEY DE LA GUARDIA NACIONAL (EN LO "
                           "PARTICULAR LOS ARTÍCULOS RESERVADOS, EN TÉRMINOS DEL DICTAMEN)", 351, 124))
        conn.commit()
        read, stored, gaps = mr.run(conn, Client(), "2026-10-26", None, log=lambda *a: None)
        self.assertEqual((read, stored, gaps), (1, 46, 0))

    def test_never_asked_votes_first(self):
        # 15 December 2026: a vote asked before waits behind one never asked, whatever their dates.
        from src import chamber_store as cs
        conn = db.init_db(db.connect(":memory:"))
        mx_store.ensure_schema(conn)
        cs.ensure_schema(conn, ("mx",))
        ins = ("INSERT INTO mx_divisions (division_key, chamber, legislature, votaciont, date, title, favor, "
               "contra) VALUES (?,?,?,?,?,?,?,?)")
        conn.execute(ins, ("dip-66-9", "diputados", 66, 9, "2025-06-10", "X (EN LO PARTICULAR LOS ARTÍCULOS "
                           "RESERVADOS)", 300, 100))
        conn.execute(ins, ("dip-62-9", "diputados", 62, 9, "2013-04-02", "Y (en lo particular los artículos "
                           "reservados, en sus términos)", 300, 100))
        cs.mark_read(conn, "mx", "reservas/dip-66-9", "reservas", "2025-06-10", "no acta", 0, 0, 0,
                     "2026-12-01", "asked")
        conn.commit()
        client = Client()
        mr.run(conn, client, "2026-12-15", None, log=lambda *a: None)
        self.assertIn("/Gaceta/62/2013/abr/20130403.html", client.asked[0])
        self.assertEqual(cs.read_state(conn, "mx", "reservas/dip-62-9"), ("no acta", "asked"))


if __name__ == "__main__":
    unittest.main()


def test_title_names_the_reserva():
    # 18 December 2026: the official vote title is the record.
    r = mr.title_reserva("Ley X (en lo particular el artículo 6, si se admite a discusión la modificación "
                         "propuesta por la diputada Verónica Delgadillo García).", 159, 179)
    assert r["presenter"] == "Verónica Delgadillo García" and r["fate"] == "desechada"
    r = mr.title_reserva("(en lo particular, el artículo 35, fracción VI, si se acepta la modificación propuesta "
                         "por el diputado Jaime Cárdenas Gracia).", 230, 200)
    assert r["presenter"] == "Jaime Cárdenas Gracia" and r["fate"] == "aceptada"
    r = mr.title_reserva("noveno transitorio con la modificación propuesta por el diputado Waldo Fernández "
                         "González y aceptada por la asamblea).", 308, 1)
    assert r["presenter"] == "Waldo Fernández González" and r["fate"] == "aceptada"
    assert mr.title_reserva("(en lo particular el artículo 3, reservado, en sus términos).", 300, 10) is None


def test_title_names_the_reserva_after_the_article():
    r = mr.title_reserva("(en lo particular, si se admite a discusión la modificación al anexo 18, propuesta por el "
                         "diputado Ricardo Monreal Avila).", 218, 235)
    assert r["presenter"] == "Ricardo Monreal Avila" and r["fate"] == "desechada"
    r = mr.title_reserva("(si se admiten a discusión las modificaciones a los artículos 40 y 41, propuestas por los "
                         "diputados Francisco Ricardo Sheffield Padilla y Lorena del Carmen Alfaro García).", 206, 250)
    assert r["presenter"] == "Francisco Ricardo Sheffield Padilla y Lorena del Carmen Alfaro García"
    assert mr.title_reserva("(en lo particular, si se acepta votar por separado los artículos reservados de la Ley "
                            "del Impuesto al Valor Agregado).", 195, 278) is None


def test_lone_block_a_few_votes_apart():
    blk = {"votes": [{"what": "en lo general y en lo particular los artículos no reservados", "favor": 433, "contra": 9},
                     {"what": "en lo particular los artículos uno y dos", "favor": 246, "contra": 111}],
           "reservas": [{"presenter": "X"}]}
    c = {"division_key": "dip-64-2", "favor": 244, "contra": 108}
    assert mr.lone_drift(c, [("2018-09-18", blk)], [c]) == [("2018-09-18", blk)]
    other = {"division_key": "dip-64-3", "favor": 250, "contra": 105}
    assert mr.lone_drift(c, [("2018-09-18", blk)], [c, other]) == []
    far = dict(c, favor=200)
    assert mr.lone_drift(far, [("2018-09-18", blk)], [far]) == []
