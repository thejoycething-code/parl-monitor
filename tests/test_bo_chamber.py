"""Bolivia's speeches and rolls called aloud, from El Redactor (tools/bo_chamber.py)."""

import os
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import bo_chamber as bo  # noqa: E402
from src import bo_store, chamber_store as cs, db  # noqa: E402

PAGE = "".join(
    '<div class="_df_thumb " data-title="{0}" _slug="{0}">X</div><script>window.option_df_1 = {{"source":"{1}"}};'
    "</script>".format(slug, url.replace("/", "\\/")) for slug, url in (
        ("10-redactor-agosto-2da-parte-2024", "https://diputados.gob.bo/wp-content/uploads/2025/02/10.pdf"),
        ("05-el-redactor-mayo-2026", "https://diputados.gob.bo/wp-content/uploads/2026/09/005.pdf"),
        ("escala-salarial", "https://diputados.gob.bo/wp-content/uploads/2026/04/E.pdf")))

PEOPLE = ["{0} {1} Ana".format(a, b) for a in ("Solis", "Rocha", "Borda", "Campos") for b in (
    "Valencia", "Mercado", "Ticona", "Vargas", "Apala")]

# The shape of the May 2026 volume, cut down; the words on our ground added.
HEAD = """EL REDACTOR
MAYO
2026
105ª SESIÓN ORDINARIA
LEGISLATURA 2025 - 2026
LA PAZ, VIERNES 8 DE MAYO DE 2026
CABRERA GUILLÉN DANIELA
PRESIDENTA EN EJERCICIO DE LA CÁMARA DE DIPUTADOS
PRESIDENTA, DIP. CABRERA GUILLÉN DANIELA: Muy buenos días.
-Asume la Secretaria, el Diputado Maldonado Gemio JoséSECRETARIO: (Lee).
“PROYECTO DE LEY N° 417/2025-2026, “SE ABROGA LA LEY Nº 1720 DE 10 DE ABRIL DE 2026””.
DIP. SOLIS VALENCIA ANA: Gracias, Presidenta, hablaré del aborto
152

M AYO 2 0 2 6

CÁMARA DE DIPUTADOS

E L R E DACTO R

en esta sesión.
DECRETA: Artículo Único.
MINISTRO DE SALUD, PEREZ JUAN: El aborto es un asunto de salud.
DIP. NADIE CONOCIDO JUAN: El aborto no.
PRESIDENTA: Por favor, Diputado Secretario, sírvase realizar la votación nominal.
"""
ANSWERS = ["Sí, por la Dispensación.", "No.", "Positivo.", "Rechazo.", "Me abstengo.", "(No audible).",
           "No, a la Dispensación de Cruzcaya, no se me habilitó."] + ["Sí."] * 13
ROLL = "".join("SECRETARIO: {0}.\nDIP. {1}: {2}\n".format(n, n.upper(), a) for n, a in zip(PEOPLE, ANSWERS))
TAIL = """PRESIDENTA: Informe, Diputado Secretario.
SECRETARIO: Han votado veinte (20) colegas: dieciséis (16) por el sí y tres (3) por el no.
DIP. ROCHA TICONA ANA: El aborto, señora Presidenta.
PRESIDENTA: Lea la convocatoria.
SECRETARIO: (Lee).
106ª SESIÓN ORDINARIA
LA PAZ, SÁBADO 9 DE MAYO DE 2026
ORDEN DEL DÍA
185ª SESIÓN ORDINARIA
LEGISLATURA 2025 – 2026
COCHABAMBA, LUNES 11 DE MAYO DE 2026
PRESIDENTE: Buenos días.
ÍNDICE
105ª SESIÓN ORDINARIA
LA PAZ, VIERNES 8 DE MAYO DE 2026
19
"""


class TextTests(unittest.TestCase):
    def test_the_list(self):
        self.assertEqual([(v["id"], v["month"], v["url"][-7:]) for v in bo.volumes(PAGE)], [
            ("05-el-redactor-mayo-2026", "2026-05", "005.pdf"),
            ("10-redactor-agosto-2da-parte-2024", "2024-08", "/10.pdf")])

    def test_sittings(self):
        held = bo.sittings(HEAD + ROLL + TAIL)
        self.assertEqual([(s["title"], s["date"]) for s in held],
                         [("105ª SESIÓN ORDINARIA", "2026-05-08"), ("185ª SESIÓN ORDINARIA", "2026-05-11")])
        turns = held[0]["turns"]
        self.assertEqual([t["kind"] for t in turns[:6]], ["chair", "chair", "member", "minister", "member", "chair"])
        self.assertIn("hablaré del aborto en esta sesión.", turns[2]["text"])
        self.assertEqual(bo.bill_keys(turns[1]["text"]), ["PL 417/2025-2026 CD"])

    def test_bills(self):
        self.assertEqual(bo.bill_keys("PROYECTO DE LEY C.S. N° 237/2024-2025 y Proyecto de Ley N° C.S. 12/2024-2025, "
                                      "Proyecto de Ley Nº417/2025-2026"),
                         ["PL 237/2024-2025 CS", "PL 12/2024-2025 CS", "PL 417/2025-2026 CD"])

    def test_answers(self):
        for words, want in (("Sí, a la Dispensación.", "Sí"), ("Me voy por la Dispensación.", "Sí"), ("Aprobado.", "Sí"),
                            ("No, a la Dispensación.", "No"), ("Janiwa, mana, no.", "No"), ("Negativo.", "No"),
                            ("Me abstengo.", "Abstención"), ("(No audible).", None), ("Dispensación.", None),
                            ("Quiero decir que sí hay dudas sobre esta ley y por eso mismo digo no", None),
                            ("Si nos damos cuenta, esta plancha no representa a nadie, y lo digo con mucho respeto a todos", None),
                            ("Gracias Presidente, hemos escuchado a todos con respeto y por eso mi voto es por el no. Gracias", "No"),
                            ("Son empresas unipersonales y es privatizar la minería en Bolivia, por ello, rechazo.", "No")):
            self.assertEqual(bo.position(words), want, words)

    def test_the_total_read_out(self):
        def said(text):
            return bo.announced([{"kind": "chair", "text": text}], 0)
        self.assertEqual(said("98 votantes. Y votaron por él sí, sesenta y cuatro (64). Y por el no, treinta y cuatro (34)."),
                         (64, 34))
        self.assertEqual(said("cincuenta y seis (56) por el sí y cuarenta y cuatro (44) por el no."), (56, 44))
        self.assertEqual(said("noventa y tres (93) votaron por el SÍ; veintiocho (28) votaron por el NO, un (1) voto"), (93, 28))
        self.assertEqual(said("por el no son treinta (30), por el sí, bueno."), (None, None))


    def test_a_misspelt_name(self):
        conn = db.init_db(db.connect(":memory:"))
        bo_store.ensure_schema(conn)
        for i, name in enumerate(("Constancio Gutiérrez Catacora", "Juan José Torrez Flores", "Juan José Torrico Flores",
                                  "Richard Nilson López Martínez")):
            conn.execute("INSERT INTO bo_members (member_key, chamber, name) VALUES (?, 'diputados', ?)", (str(i), name))
        roster = bo.Roster(conn)
        for printed, want in (("GUITIERREZ CATACORA CONSTANCIO", "0"), ("LÓPEZ MARTÍNEZ RICHARD NILSSON", "3"),
                              ("GUTIÉRREZ CATACORA MARÍA", None), ("LÓPEZ CHOQUE FREDDY", None), ("TORREZ", None)):
            got = roster.resolve(printed)
            self.assertEqual(got and got[0], want, printed)

    def test_an_election_is_not_a_vote(self):
        names = "".join("SECRETARIO: {0}.\nDIP. {1}: 1. Cuellar Mercado Olga.\n2. Muñoz Egues.\n".format(n, n.upper())
                        for n in PEOPLE)
        self.assertEqual(bo.rolls(bo.sittings(HEAD + names + TAIL)[0]["turns"]), [])
        self.assertEqual(len(bo.rolls(bo.sittings(HEAD + ROLL + TAIL)[0]["turns"])), 1)


class YearTests(unittest.TestCase):
    def test_a_year_misprinted(self):
        self.assertEqual(bo.year_of("redactor/02-el-redactor-febrero-2026", "2025-02-05"), "2026-02-05")
        self.assertEqual(bo.year_of("redactor/02-el-redactor-febrero-2026", "2026-02-26"), "2026-02-26")
        self.assertEqual(bo.year_of("redactor/12-el-redactor-diciembre-2025", "2025-11-30"), "2025-11-30")   # another month stands

    def test_stored_speeches(self):
        conn = db.init_db(db.connect(":memory:"))
        bo_store.ensure_schema(conn)
        for key, doc, date in (("a", "redactor/02-el-redactor-febrero-2026", "2025-02-05"),
                               ("b", "redactor/02-el-redactor-febrero-2026", "2026-02-26")):
            conn.execute("INSERT INTO bo_speeches (speech_id, doc_id, date, speaker, role, party) VALUES (?,?,?,?,?,?)",
                         (key, doc, date, "Carlos Alarcón Mondonio", "member", "Comunidad Ciudadana"))
        self.assertEqual((bo.redate(conn), bo.redate(conn)), (1, 0))
        self.assertEqual([tuple(r) for r in conn.execute("SELECT speech_id, date, party FROM bo_speeches ORDER BY 1")],
                         [("a", "2026-02-05", None), ("b", "2026-02-26", "Comunidad Ciudadana")])


class RunTests(unittest.TestCase):
    def test_a_volume(self):
        conn = db.init_db(db.connect(":memory:"))
        bo_store.ensure_schema(conn)
        for i, name in enumerate(PEOPLE):
            conn.execute("INSERT INTO bo_members (member_key, chamber, name) VALUES (?, 'diputados', ?)",
                         ("diputados/{0}".format(i), name))
        conn.execute("INSERT INTO bo_bills (bill_key, kind, title) VALUES ('PL 417/2025-2026 CD', 'PL', 'Abroga la Ley 1720')")
        asked = []

        class Client:
            def get_bytes(self, url, *a, **k):
                asked.append(url)
                return PAGE.encode() if url == bo.PAGE else b"%PDF"

        run = cs.Run("bo", conn, Client(), "2026-07-01", "2026-06-20", SimpleNamespace(exhausted=lambda: False),
                     cs.load_taxonomies("bo"), log=lambda *_: None)
        with mock.patch.object(bo, "pdf_text", lambda raw: HEAD + ROLL + TAIL):
            bo.speeches(run)
            first = list(asked)
            bo.speeches(run)
        self.assertEqual(asked[len(first):], [bo.PAGE])                       # read once
        asked = first
        spoken = [dict(zip(("speaker", "person_id", "role", "debate"), r)) for r in conn.execute(
            "SELECT speaker, person_id, role, debate FROM bo_speeches ORDER BY rowid")]
        self.assertEqual(asked, [bo.PAGE, "https://diputados.gob.bo/wp-content/uploads/2026/09/005.pdf"])
        self.assertEqual([(r["speaker"], r["person_id"], r["role"]) for r in spoken], [
            ("Solis Valencia Ana", "diputados/0", "member"), ("Ministro de Salud, Perez Juan", None, "minister"),
            ("Nadie Conocido Juan", None, "member"), ("Rocha Ticona Ana", "diputados/7", "member")])
        self.assertEqual({r["debate"] for r in spoken}, {"PL 417/2025-2026 CD: Abroga la Ley 1720"})
        row = conn.execute("SELECT date, bill_key, yes, no, abstain, unclear, announced_yes, announced_no FROM bo_divisions"
                           ).fetchall()
        self.assertEqual([tuple(r) for r in row], [("2026-05-08", "PL 417/2025-2026 CD", 15, 3, 1, 1, 16, 3)])
        votes = dict((r[0], r[1]) for r in conn.execute("SELECT member_key, position FROM bo_votes"))
        self.assertEqual((len(votes), votes["diputados/0"], votes["diputados/1"], votes["diputados/5"]), (20, "Sí", "No", None))


if __name__ == "__main__":
    unittest.main()
