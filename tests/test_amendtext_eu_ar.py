"""The EP's amendments (src/amendtext_eu.py) and the Argentine Senate's
dictamen parts (src/amendtext_ar.py), 21 October 2026, parity package 13.
Fixtures: the EP's open-data listing of B10-0423/2026's amendment documents
and the English DOCX of its amendments 1-4, as served that day. No network."""
import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import amendtext  # noqa: E402
from src import amendtext_ar as ar  # noqa: E402
from src import amendtext_eu as eu  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "amendtext")
DOCX = open(os.path.join(FIX, "eu-B-10-2026-0423-AM-001-004_en.docx"), "rb").read()
LISTING = json.load(open(os.path.join(FIX, "eu-B-10-2026-0423.json"), encoding="utf-8"))
LABEL = "The upcoming EU anti-corruption strategy — B10-0423/2026 - Après le § 19 - Am 4"


class FakeClient:
    def __init__(self, listing=LISTING, docx=DOCX, page="", pdf=b""):
        self.listing, self.docx, self.page, self.pdf, self.asked = listing, docx, page, pdf, []

    def get_json(self, url, feed, slug, **kw):
        self.asked.append(url)
        return self.listing

    def get_text(self, url, feed, slug, **kw):
        self.asked.append(url)
        return self.page

    def get_bytes(self, url, feed, slug, **kw):
        self.asked.append(url)
        return self.docx if "europa" in url else self.pdf


class EPTests(unittest.TestCase):
    def test_labels_and_document_ids(self):
        self.assertEqual(eu.parse_label(LABEL), ("B10-0423/2026", 4, None))
        self.assertEqual(eu.parse_label("Nigeria — RC-B10-0345/2026/REV1 – § 1 – Am 2/2: the words ‘x’"),
                         ("RC-B10-0345/2026", 2, 2))
        self.assertIsNone(eu.parse_label("Transport — A10-0136/2025 - Matteo Ricci - Vote unique"))
        self.assertEqual(eu.doc_id("A10-0136/2025"), "A-10-2025-0136")
        self.assertEqual(eu.doc_id("RC-B10-0345/2026"), "RC-10-2026-0345")

    def test_ranges_keep_only_an_english_docx(self):
        got = eu.ranges(LISTING)
        self.assertEqual([(a, b) for a, b, _u, _i in got], [(1, 4), (5, 8), (9, 14)])
        self.assertTrue(got[0][2].endswith("B-10-2026-0423-AM-001-004_en.docx"))
        self.assertIsNone(got[1][2])                     # tabled language only so far

    def test_the_docx_gives_each_amendment_its_words(self):
        ams = eu.amendments(DOCX)
        self.assertEqual(sorted(ams), [1, 2, 3, 4])
        self.assertEqual(ams[4]["article"], "Recital 19 a (new)")
        self.assertTrue(ams[4]["words"].startswith("19a.Calls for a stricter"))
        self.assertNotIn("Or.", ams[1]["words"])

    def test_fetch_links_by_number_only(self):
        r = eu.EPReader(FakeClient())
        row = {"key": "MTG-1", "ref": "B10-0423/2026", "number": 4, "part": None, "title": LABEL}
        lk = r.fetch(row, r.refs(row))
        self.assertEqual(lk.status, "ok")
        self.assertIn("B-10-2026-0423-AM-001-004", lk.refs)
        self.assertTrue(lk.texts[0]["purpose"].startswith("19a.Calls"))
        # Amendment 6 is in a range with no English version yet: a gap.
        lk = r.fetch(dict(row, number=6), r.refs(dict(row, number=6)))
        self.assertEqual(lk.status, "unreadable")
        self.assertIn("no English version", lk.gap)
        # No range holds 40: a gap, never a guess.
        lk = r.fetch(dict(row, number=40), r.refs(dict(row, number=40)))
        self.assertIn("0 amendment document(s)", lk.gap)

    def test_a_host_wide_refusal_stops_every_request(self):
        # 25 October 2026: on 24 October the robots.txt of
        # data.europarl.europa.eu answered 429 at the first DOCX (Disallow: /
        # for the run); the reader then asked the API for 38 more documents.
        from src.http import RobotsRefused

        class Refusing(FakeClient):
            def get_bytes(self, url, feed, slug, **kw):
                self.asked.append(url)
                raise RobotsRefused(url, feed, slug, "robots.txt for data.europarl.europa.eu "
                                    "answered HTTP 429 (too many requests); host skipped this run",
                                    host_skipped=True)
        client = Refusing()
        r = eu.EPReader(client)
        row = {"key": "MTG-1", "ref": "B10-0423/2026", "number": 4, "part": None, "title": LABEL}
        self.assertIn("429", r.fetch(row, r.refs(row)).gap)
        asked = len(client.asked)
        other = dict(row, ref="A10-0136/2025", number=2)
        lk = r.fetch(other, r.refs(other))
        self.assertEqual(lk.status, "unreadable")
        self.assertIn("429", lk.gap)
        self.assertEqual(len(client.asked), asked)          # nothing more asked of the host

    def test_a_single_refused_file_does_not_stop_the_run(self):
        from src.http import RobotsRefused

        class OneRefused(FakeClient):
            def get_bytes(self, url, feed, slug, **kw):
                self.asked.append(url)
                raise RobotsRefused(url, feed, slug, "robots.txt disallows it", host_skipped=False)
        r = eu.EPReader(OneRefused())
        row = {"key": "MTG-1", "ref": "B10-0423/2026", "number": 4, "part": None, "title": LABEL}
        r.fetch(row, r.refs(row))
        self.assertIsNone(r._backoff)

    def test_candidates_from_the_store(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE eu_divisions (vote_id TEXT, date TEXT, label TEXT, areas TEXT)")
        conn.executemany("INSERT INTO eu_divisions VALUES (?, ?, ?, '[]')",
                         [("a", "2026-10-08", LABEL), ("b", "2026-10-08", "Something — B10-0423/2026 - Résolution")])
        got = eu.EPReader(FakeClient()).candidates(conn)
        self.assertEqual([(c["key"], c["number"]) for c in got], [("a", 4)])


BILL = ("CONGRESO NACIONAL ORDEN DEL DÍA Nº 699 DICTAMEN DE COMISIÓN Honorable Senado: aconsejan la "
        "aprobación del siguiente: PROYECTO DE LEY El Senado y Cámara de Diputados ... TÍTULO I Contrato "
        "ARTÍCULO 1°- Sustitúyese el artículo 16 de la Ley 20.744 por el siguiente: ARTÍCULO 16- Ámbito. "
        "Texto citado. ARTÍCULO 2°- Sustitúyese el artículo 3° por el siguiente: ARTÍCULO 3°- Citado. "
        "ARTÍCULO 3°- Incorpórase el aborto como prestación. ARTÍCULO 4°- Otra cosa. "
        "TÍTULO II Otro TÍTULO III Bolsas de Trabajo ARTÍCULO 124- Bolsas. TÍTULO IV Final "
        "ARTÍCULO 125- Comuníquese. Dictamen en minoría ARTÍCULO 1°- Nada.")


class ArgentinaTests(unittest.TestCase):
    def test_the_part_a_title_names(self):
        self.assertEqual(ar.part_of("Modernización Laboral. Título XIII."), ("titulo", 13, None))
        self.assertEqual(ar.part_of("Modificación de la Ley 26.639 ... Art. 5°"), ("articulo", 5, None))
        self.assertEqual(ar.part_of("Aumento al financiamiento de las Universidades Nacionales. Artículo 8"),
                         ("articulo", 8, None))
        self.assertEqual(ar.part_of("Capítulo II del proyecto"), ("capitulo", 2, None))
        self.assertEqual(ar.part_of("Biocombustibles. Título I, capítulo VI."), ("capitulo", 6, 1))
        self.assertIsNone(ar.part_of("Biocombustibles. Título I, capítulos VII a X."))
        self.assertIsNone(ar.part_of("Pliego de Fernando Iglesias como embajador"))

    def test_quoted_articles_are_never_guessed(self):
        bill = ar.bill_text(BILL)
        self.assertNotIn("Nada", bill)                         # the minority dictamen is cut
        text, why = ar.find_part(bill, "articulo", 3)
        self.assertIsNone(text)
        self.assertIn("appears 2 times", why)
        text, _ = ar.find_part(bill, "articulo", 1)
        self.assertIn("Texto citado", text)                    # its quoted text stays with it
        text, _ = ar.find_part(bill, "titulo", 3)
        self.assertEqual(text, "TÍTULO III Bolsas de Trabajo ARTÍCULO 124- Bolsas.")
        self.assertIn("not in the dictamen", ar.find_part(bill, "titulo", 9)[1])
        text, _ = ar.find_part(bill, "articulo", 124, within=3)
        self.assertEqual(text, "ARTÍCULO 124- Bolsas.")

    def test_an_orden_and_its_annex(self):
        page = ('367/2026 (N) <a href="/parlamentario/comisiones/verExp/7.26/CD/PL">CD-7/26-PL NORMAL '
                '<a href="/parlamentario/parlamentaria/51696/downloadOrdenDia"> descargar 367/2026 (A) '
                '<a href="/x">CD-7/26-PL ANEXO <a href="/parlamentario/parlamentaria/51742/downloadOrdenDia">')
        self.assertEqual([(k, i) for k, _p, i in ar.od_documents(page)], [("N", "51696"), ("A", "51742")])

    def test_fetch_from_the_orden_del_dia(self):
        page = '699/2025 (N) PE-159/25-PL NORMAL <a href="/parlamentario/parlamentaria/47445/downloadOrdenDia">descargar</a>'
        r = ar.ArgentinaReader(FakeClient(page=page, pdf=b"%PDF-1.4 x"))
        ar_pdf = ar.pdf_text
        try:
            ar.pdf_text = lambda data: BILL
            row = {"key": "senado/1", "orders": ["OD-699/2025"], "part": ("titulo", 3, None), "title": "x. Título III"}
            lk = r.fetch(row, r.refs(row))
            self.assertEqual(lk.status, "ok")
            self.assertTrue(r.client.asked[0].endswith("ordenDelDiaResultadoLink/2025/699"))
            self.assertNotIn("hcdn", " ".join(r.client.asked))
            lk = r.fetch(dict(row, orders=[]), [])
            self.assertIn("not one", lk.gap)
        finally:
            ar.pdf_text = ar_pdf

    def test_a_scanned_orden_is_a_gap(self):
        self.assertIsNone(ar.bill_text("ORDEN DEL DÍA Nº 700 DICTAMEN DE COMISIÓN aconsejan su aprobación."))


class Registered(unittest.TestCase):
    def test_the_tool_knows_both(self):
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import amendment_text
        self.assertIn("eu", amendment_text.COUNTRIES)
        self.assertIn("ar", amendment_text.COUNTRIES)
        self.assertNotIn("hr", amendment_text.COUNTRIES)
        self.assertTrue(isinstance(amendtext.Lookup("none"), amendtext.Lookup))


if __name__ == "__main__":
    unittest.main()
