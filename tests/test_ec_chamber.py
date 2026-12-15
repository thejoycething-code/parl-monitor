"""Ecuador's speeches, from the Asamblea's archive of minutes (tools/ec_chamber.py)."""

import json
import os
import sys
import time
import unittest
from types import SimpleNamespace
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import ec_chamber as ec  # noqa: E402
import ec_wayback as ecw  # noqa: E402
from src import chamber_store as cs, db, ec_store  # noqa: E402

# The shape of acta 898 (8 February 2024) as the scanner read it, cut down; the words on our ground added.
ACTA = """REPÚBLICA DEL ECUADOR

fuJá'b,r'/
Acta 898

8 DE FEBRERO DE 2024
EL SEÑOR PRESIDENTE. Secretario, por favor.
EL SEÑOR SECRETARIO. "2. Informe para segundo debate del Proyecto de Ley que regula la
interrupción del embarazo". Hasta ahí. ---------
LA ASAMBLEfSTA CABEZAS CASTILLO PAOLA. Gracias, señor
presidente, hablaré del aborto
Pdgina 6 de 703

REPÚBLICA DEL TCUADOR

fuJ6,b,,'/
Acta 898

en esta sesión.

EL SEñOR pRESIDENTE. Tiene la palabra.
EL ASAMBLEÍSrA VERA pALAcIos orro. El aborto no.
INTERVENCIÓN DE LA ABOGADA ALICIA CONTERO, ESPECIALISTA
DE LA FUNDACIÓN. El aborto es un asunto de salud.
EL SEÑOR PRESIDENTE CLAUSURA LA COMISIÓN GENERAL.
EL ASAMBLEÍSTA PEREZ LOPEZ JUAN. El aborto, señor presidente.
"""


def article(slug, title, date, thumb, more=""):
    return ('<article class="search-result"><a href="/index.php/{0}"><img src="{3}"/></a><a class="h5" '
            'href="/index.php/{0}" title="{1}">{1}</a> EC · Unidad documental simple · {2} ACTA N° 898 {4}'
            "</article>").format(slug, title, date, thumb, more)


PAGE = "<p>Mostrando 5 resultados</p>" + "".join((
    article("acta-a", "ACTAS ASAMBLEA NACIONAL 2023-2025", "2024-02-08", "/uploads/r/x/aa11/898_20240208_142.jpg"),
    article("acta-a2", "ACTAS ASAMBLEA NACIONAL 2023-2025", "2024-02-08", "/uploads/r/x/aa11/898_20240208_142.jpg"),
    article("acta-b", "Actas-2009-2011", "10/28/2010", "/uploads/r/x/bb22/AN-09-11-154_142.jpg"),
    article("acta-c", "ACTAS ASAMBLEA NACIONAL 2025 - 2027", "2024-03-01", "/plugins/generic.png"),
    article("acta-d", "ACTAS ASAMBLEA NACIONAL 2019-2021", "", "/uploads/r/x/cc33/AN-19-21-053_621_20190926_142.jpg"),
    article("res-e", "RESOLUCIONES LEGISLATIVAS 2017-2019", "2018-01-01", "/uploads/r/x/R_142.jpg"),
    article("old-f", "ACTAS ASAMBLEA NACIONAL 1883-1884", "1884-03-10", "/uploads/r/x/A_142.jpg")))


class TextTests(unittest.TestCase):
    def test_the_list(self):
        self.assertEqual([(e["slug"], e["date"], e["pdf"]) for e in ec.entries(PAGE) if e["slug"] != "acta-a2"], [
            ("acta-a", "2024-02-08", "/uploads/r/x/aa11/898_20240208.pdf"),
            ("acta-b", "2010-10-28", "/uploads/r/x/bb22/AN-09-11-154.pdf"), ("acta-c", "2024-03-01", None),
            ("acta-d", "2019-09-26", "/uploads/r/x/cc33/AN-19-21-053_621_20190926.pdf")])

    def test_contributions(self):
        said = ec.contributions(ACTA)
        self.assertEqual([t["kind"] for t in said],
                         ["chair", "chair", "member", "chair", "member", "guest", "chair", "member"])
        self.assertEqual(said[2]["text"], "Gracias, señor presidente, hablaré del aborto en esta sesión.")
        self.assertEqual(said[4]["text"], "El aborto no.")
        self.assertIn("ALICIA CONTERO", said[5]["name"])
        self.assertTrue(said[2]["debate"].startswith("Informe para segundo debate del Proyecto de Ley"))
        self.assertEqual(ec.printed_date(ACTA), "2024-02-08")

    def test_the_day(self):
        self.assertEqual(ec.sitting_date("2024-10-15", "2024-10-15", "2025-10-15"), "2024-10-15")
        self.assertEqual(ec.sitting_date("2021-10-15", "2024-10-15", "2024-10-15"), "2024-10-15")
        self.assertEqual(ec.sitting_date(None, "2025-06-10", "2025-06-26"), "2025-06-10")
        self.assertEqual(ec.sitting_date(None, None, "2012-01-03"), "2012-01-03")

    def test_who_spoke_is_never_guessed(self):
        people = ["CABEZAS CASTILLO JANETH PAOLA", "CABEZAS GUERRERO ELIZABETH ENRIQUETA",
                  "VERA PALACIOS OTTO SANTIAGO", "MATOVELLE VERA DIEGO", "PEREZ LOPEZ JOSE"]
        self.assertEqual(ec.resolve("CABEZAS CASTILLO PAOLA", people), people[0])
        self.assertEqual(ec.resolve("VERA pALAcIos orro", people), people[2])
        self.assertEqual(ec.resolve("MAT9yELLE yERA DIEG9", people), people[3])
        self.assertIsNone(ec.resolve("PEREZ LOPEZ JUAN", people))             # another of the same surnames
        self.assertIsNone(ec.resolve("CABEZAS", people))
        self.assertIsNone(ec.resolve("PEREZ LOPEZ JOSE", people + ["PEREZ LOPEZ JOSE LUIS"]))


class ScanTests(unittest.TestCase):
    def test_a_scan_with_no_text_is_read_by_ocr(self):
        with mock.patch.object(ec, "pdf_text", lambda raw: ("\f\f", 2)):
            with mock.patch.object(ec.ocr, "rendered_pdf_text", lambda raw, **k: [(1, "uno"), (2, "dos")]):
                self.assertEqual(ec.minutes(b""), ("uno\fdos", "ocr"))
            with mock.patch.object(ec.ocr, "rendered_pdf_text", lambda raw, **k: None):
                self.assertIsNone(ec.minutes(b"")[0])
        with mock.patch.object(ec, "pdf_text", lambda raw: (ACTA, 1)):
            self.assertEqual(ec.minutes(b""), (ACTA, "layer"))

    def test_typed_rules_go(self):
        self.assertEqual(list(ec.body_lines("| LA LEY. ===== «omo\nGracias, señor. ---=========--\nSí, no. -=--=====mmo.-")),
                         ["LA LEY.", "Gracias, señor.", "Sí, no."])


class RunTests(unittest.TestCase):
    def test_a_run(self):
        conn = db.init_db(db.connect(":memory:"))
        ec_store.ensure_schema(conn)
        conn.execute("INSERT INTO ec_divisions (division_key, voting_id, date) VALUES ('ec-1', 1, '2024-01-20')")
        for name in ("CABEZAS CASTILLO JANETH PAOLA", "VERA PALACIOS OTTO SANTIAGO", "PEREZ LOPEZ JOSE"):
            conn.execute("INSERT INTO ec_votes VALUES ('ec-1', ?, ?, 'SI', NULL)", (name, ec_store.name_key(name)))
        asked = []

        class Client:
            def get_bytes(self, url, *a, **k):
                asked.append(url)
                return PAGE.encode("utf-8") if "browse" in url else b"%PDF-1.4"

        def once():
            del asked[:]
            run = cs.Run("ec", conn, Client(), "2026-12-13", "2024-01-01", SimpleNamespace(exhausted=lambda: False),
                         cs.load_taxonomies("ec"), log=lambda *_: None)
            run.until = "2024-12-31"
            with mock.patch.object(ec, "pdf_text", lambda raw: (ACTA, 1)):
                ec.speeches(run)
            return [u for u in asked if u.endswith(".pdf")]
        self.assertEqual(once(), ["https://archivo.asambleanacional.gob.ec/uploads/r/x/aa11/898_20240208.pdf"])
        self.assertEqual(once(), [])                                          # read once
        rows = [tuple(r) for r in conn.execute("SELECT speaker, person_id, role, date, url FROM ec_speeches "
                                               "ORDER BY speech_id")]
        self.assertEqual([r[:3] for r in rows], [
            ("Cabezas Castillo Janeth Paola", "CABEZAS CASTILLO JANETH PAOLA", "member"),
            ("Vera Palacios Otto Santiago", "VERA PALACIOS OTTO SANTIAGO", "member"),
            ("Abogada Alicia Contero, Especialista de la Fundación", None, "guest"),
            ("Perez Lopez Juan", None, "member")])
        self.assertEqual(rows[0][3:], ("2024-02-08", "https://archivo.asambleanacional.gob.ec/index.php/acta-a"))
        self.assertIn(1, json.loads(conn.execute("SELECT areas FROM ec_speeches").fetchone()[0]))


class CopyTests(unittest.TestCase):
    """tools/ec_wayback.py: the Internet Archive's copies, under the same ids."""
    BASE = "http://archivo.asambleanacional.gob.ec/uploads/r/archivo/a/b/c/"

    def line(self, sha, name, size=100, day="20240609"):
        return "{0}010203 {1}{2}/{3}.pdf {4}".format(day, self.BASE, sha * 64, name, size)

    def test_only_the_plenarys_minutes(self):
        got = ecw.copies("\n".join([
            self.line("a", "AN-09-11-083", 5, "20200101"), self.line("a", "AN-09-11-083"),
            self.line("a", "AN-09-11-083", 7, "20250101"), self.line("b", "AN-19-21-170_681_20200909"),
            self.line("c", "AN-21-23-027_717_20210714"), self.line("9", "2._Acta_de_la_sesi__n_No._2023-2025-045"),
            self.line("d", "AN-2015-1343-A"), self.line("e", "ACTA_192"), self.line("f", "CD-CE-1875-070")]))
        self.assertEqual([(e["id"], e["acta"], e["filed"], e["term"][0]) for e in got], [
            ("archivo/" + "c" * 16, "027", "2021-07-14", "2021-05-14"),
            ("archivo/" + "b" * 16, "170", "2020-09-09", "2019-05-14"),
            ("archivo/" + "a" * 16, "083", None, "2009-05-14")])
        self.assertIn("/20240609010203id_/", got[2]["copy"])                  # the largest capture of the three
        self.assertTrue(got[0]["copy"].startswith("https://web.archive.org/web/20240609010203id_/http://archivo."))

    def test_a_run(self):
        conn = db.init_db(db.connect(":memory:"))
        ec_store.ensure_schema(conn)
        listing = "\n".join([self.line("c", "AN-23-25-027"), self.line("a", "AN-09-11-083"),
                             self.line("b", "AN-23-25-028")])

        class Client:
            def get_bytes(self, url, *a, **k):
                if "/cdx/" in url:
                    return listing.encode()
                return b"%PDF-1.4 cut" if "AN-23-25-028" in url else b"%PDF-1.4 %%EOF\n"
        gaps = []
        for _ in range(2):
            run = cs.Run("ec", conn, Client(), "2026-12-15", "2009-07-31", SimpleNamespace(exhausted=lambda: False),
                         cs.load_taxonomies("ec"), log=lambda *_: None)
            run.until = "2025-12-31"
            run.gap = lambda text, **k: gaps.append(text)
            with mock.patch.object(ec, "pdf_text", lambda raw: (ACTA, 1)):
                ecw.speeches(run)
        read = conn.execute("SELECT doc_id, date FROM ec_record_reads").fetchall()
        self.assertEqual([tuple(r) for r in read], [("archivo/" + "c" * 16, "2024-02-08")])
        # The same text under a file of 2009 to 2011: its day is not in that term, so nothing is stored.
        self.assertIn("cut short", gaps[0])
        self.assertIn("no date", gaps[1])
        self.assertTrue(conn.execute("SELECT url FROM ec_speeches").fetchone()[0].startswith("https://web.archive.org/"))


class SlowTests(unittest.TestCase):
    def test_a_trickling_file_is_left_for_another_day(self):
        conn, asked, gaps = db.init_db(db.connect(":memory:")), [], []
        ec_store.ensure_schema(conn)

        class Client:
            def get_bytes(self, url, *a, **k):
                if "browse" in url:
                    return PAGE.encode("utf-8")
                asked.append(url)
                time.sleep(5)
        run = cs.Run("ec", conn, Client(), "2026-12-13", "2009-01-01", SimpleNamespace(exhausted=lambda: False),
                     cs.load_taxonomies("ec"), log=lambda *_: None)
        run.until = "2024-12-31"
        run.gap = lambda detail, permanent=False: gaps.append(detail)
        began = time.time()
        with mock.patch.object(ec, "SLOW", 0.05):
            ec.speeches(run)
        self.assertLess(time.time() - began, 4)
        self.assertEqual(len(asked), ec.SLOW_STOP)
        self.assertIn("too slow today: 1 set(s)", gaps[-1])


if __name__ == "__main__":
    unittest.main()
