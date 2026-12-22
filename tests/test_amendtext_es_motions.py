"""Spain: motions, points and earlier legislatures (src/amendtext_es.py, 20 December 2026).

Fixtures in tests/fixtures/amendtext/es, from a probe of www.congreso.es run
from the laptop on 20 December 2026 (the Congreso refuses the cloud):
  record-XV-162-000814.boletines.html   the Boletines section of the record page of
                                        the XV's PNL 162/000814, verbatim
  record-X-121-000105.boletines.html    the same for the X's 121/000105, abridged to
                                        three entries (one the Senate's)
  BOCG-10-D-380.excerpt.txt             pdf_text of the 173/000124 item, its points
                                        3 to 6 abridged to one sentence each
  BOCG-15-D-599.excerpt.txt             pdf_text of the 162/000814 item: the
                                        rejection and Junts's amendment (the
                                        motion itself is in D-569)
"""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import amendtext_es as es  # noqa: E402
from src.pq_answers_es import record_url  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "amendtext", "es")
D380 = "https://www.congreso.es/public_oficiales/L10/CONG/BOCG/D/BOCG-10-D-380.PDF"
D569 = "https://www.congreso.es/public_oficiales/L15/CONG/BOCG/D/BOCG-15-D-569.PDF"
D599 = "https://www.congreso.es/public_oficiales/L15/CONG/BOCG/D/BOCG-15-D-599.PDF"


def fixture(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as fh:
        return fh.read()


class FakeClient:
    def __init__(self, pages, pdfs):
        self.pages, self.pdfs, self.asked = pages, pdfs, []

    def get_text(self, url, feed, slug):
        self.asked.append(url)
        if url not in self.pages:
            raise RuntimeError("HTTP 404")
        return self.pages[url]

    def get_bytes(self, url, feed, slug, archive=True):
        self.asked.append(url)
        if url not in self.pdfs:
            raise RuntimeError("HTTP 404")
        return b"%PDF-" + url.encode()


def reader(pages, texts):
    r = es.SpainReader(FakeClient(pages, set(texts)))
    import src.prov_fetch as pf
    orig = pf.pdf_text
    pf.pdf_text = lambda raw, **_k: texts[raw[5:].decode()]
    return r, (pf, orig)


MOTION = {"key": "congreso-10-150-3", "date": "2013-12-12", "initiative_key": "10/173/000124",
          "subgroup": "Votación separada por puntos Puntos 1, 2 y 5", "motion": True}
PAGE_173 = ('<h3>Boletines</h3><ul class="boletines"><li><div>BOCG. Congreso de los Diputados Núm. D-380 de '
            '20/12/2013 Pág.: 25 <br />Iniciativa</div><div><a href="/public_oficiales/L10/CONG/BOCG/D/'
            'BOCG-10-D-380.PDF#page=25" /> PDF</a></div></li><li><div>BOCG. Congreso de los Diputados Núm. '
            'D-380 de 20/12/2013 Pág.: 25 <br />Rechazada</div><div><a href="/public_oficiales/L10/CONG/BOCG/'
            'D/BOCG-10-D-380.PDF#page=25" /> PDF</a></div></li></ul><h3>Diarios</h3>')


class HelperTests(unittest.TestCase):
    def test_roman_and_keys(self):
        self.assertEqual([es.roman(n) for n in (10, 12, 14, 15)], ["X", "XII", "XIV", "XV"])
        self.assertEqual(es.split_key("10/173/000124"), (10, "173/000124"))
        self.assertEqual(es.split_key("nonsense"), (None, None))
        self.assertTrue(es.legislative("14/121/000001"))
        self.assertFalse(es.legislative("15/162/000814"))

    def test_bulletins(self):
        got = es.bulletins(fixture("record-XV-162-000814.boletines.html"))
        self.assertEqual([(b["number"], b["date"], b["page"], b["label"]) for b in got],
                         [("D-569", "2026-07-17", 10, "Iniciativa"), ("D-599", "2026-10-08", 10, "Enmiendas"),
                          ("D-599", "2026-10-08", 10, "Rechazada")])
        self.assertEqual(got[0]["url"], D569 + "#page=10")
        got = es.bulletins(fixture("record-X-121-000105.boletines.html"))
        self.assertEqual([b["number"] for b in got], ["A-105-1", "A-105-2"])      # the Senate's is left out

    def test_refs(self):
        self.assertEqual(es.motion_refs(MOTION), ["10/173/000124", "points", "1", "2", "5"])
        self.assertEqual(es.motion_refs(dict(MOTION, subgroup="Votación separada por puntos Punto 6")),
                         ["10/173/000124", "points", "6"])
        self.assertEqual(es.motion_refs(dict(MOTION, subgroup=None)), ["10/173/000124", "whole"])
        self.assertEqual(es.motion_refs(dict(MOTION, subgroup="Votación separada por puntos Resto de puntos")), [])
        self.assertEqual(es.motion_refs(dict(MOTION, subgroup="Enmienda transaccional")), [])

    def test_amendment_votes_of_earlier_legislatures(self):
        row = {"initiative_key": "10/121/000105",
               "subgroup": "Enmiendas del Grupo Parlamentario de IU, ICV-EUiA, CHA: La Izquierda Plural "
                           "Enmiendas 102 a 104, 111 y 135"}
        self.assertEqual(es.refs_of(row), ["10/121/000105", "Grupo Parlamentario de IU, ICV-EUiA, CHA: La "
                                           "Izquierda Plural", "102", "103", "104", "111", "135"])
        row["subgroup"] = "Enmiendas del Grupo Parlamentario Catalán (Convergència i Unió) Enmienda 261"
        self.assertEqual(es.refs_of(row)[2:], ["261"])
        row["subgroup"] = "Enmiendas del Grupo Parlamentario Vasco (EAJ-PNV) Enmiendas 4 a 400"
        self.assertEqual(es.refs_of(row), [])                                     # not a range

    def test_item_points_and_operative(self):
        item = es.motion_item(fixture("BOCG-10-D-380.excerpt.txt"), "173/000124")
        self.assertTrue(item.startswith("El Pleno de la Cámara"))
        self.assertNotIn("292/000032", item)
        self.assertNotIn("BOLETÍN OFICIAL", item)
        self.assertFalse(es.approved(item))
        op = es.operative_text(item)
        self.assertTrue(op.startswith("El Congreso de los Diputados:"))
        pts = es.points(op)
        self.assertEqual(sorted(pts), [1, 2, 3, 4, 5, 6])
        self.assertTrue(pts[3].startswith("Insta al Gobierno a retirar"))
        self.assertIn("consensuar la reforma", es.amendments_part(item))
        self.assertNotIn("consensuar", op)

    def test_an_amendment_is_never_the_motion(self):
        item = es.motion_item(fixture("BOCG-15-D-599.excerpt.txt"), "162/000814")
        self.assertIsNone(es.operative_text(item))                  # Junts's «El Congreso ...» is an amendment
        self.assertIn("150.2", es.amendments_part(item))
        self.assertIsNone(es.motion_item("162/000814 Proposición no de Ley ..... 10\n", "162/000814"))  # sumario

    def test_points_in_sequence_only(self):
        pts = es.points("El Congreso insta al Gobierno a: 1. Aplicar el artículo 150.2 de la Constitución. "
                        "2. Publicar el informe del 3. trimestre. 3. Informar.")
        self.assertEqual(sorted(pts), [1, 2, 3])
        self.assertEqual(pts[3], "Informar.")


class LayoutTests(unittest.TestCase):
    """Layouts the laptop probe found on 20 December 2026 (D-426, D-535,
    D-550, D-311), abridged."""

    def test_a_quoted_word_inside_does_not_end_the_text(self):
        item = ("La Comisión ... «El Congreso de los Diputados insta al Gobierno a: 1. Revisar la "
                "llamada «perspectiva de género» en los planes. 2. Publicar los datos. "
                "3. Informar a la Cámara.» Palacio del Congreso de los Diputados, 3 de marzo de 2025.")
        op = es.operative_text(item)
        self.assertEqual(sorted(es.points(op)), [1, 2, 3])
        self.assertIn("«perspectiva de género» en los planes", op)

    def test_dash_bullets_are_counted_as_points(self):
        item = ("«El Congreso de los Diputados: — Acuerda reprobar al Ministro. — Insta al Gobierno a "
                "retirar el proyecto. — Insta al Gobierno a comparecer.» Palacio del Congreso.")
        pts = es.points(es.operative_text(item))
        self.assertEqual(sorted(pts), [1, 2, 3])
        self.assertTrue(pts[2].startswith("Insta al Gobierno a retirar"))

    def test_por_todo_ello_and_the_approved_text_after_the_amendments(self):
        item = ("Exposición de motivos ... Por todo ello se presenta la siguiente moción: «Por todo ello, "
                "el Congreso de los Diputados insta al Gobierno a: 1. Bajar el IVA 2. Subir las pensiones.» "
                "A la Mesa del Congreso de los Diputados El Grupo Parlamentario VOX presenta la siguiente "
                "enmienda: «5. Nuevo punto. 5. Otro.» El Pleno del Congreso de los Diputados, en su sesión "
                "del día de hoy, ha acordado lo siguiente: «El Congreso de los Diputados insta al Gobierno a: "
                "1. Bajar el IVA de los alimentos. 2. Subir las pensiones conforme al IPC.» Palacio del Congreso.")
        self.assertTrue(es.approved(item))
        op = es.operative_text(item)
        self.assertTrue(op.startswith("El Congreso de los Diputados insta"))
        self.assertEqual(es.points(op)[2], "Subir las pensiones conforme al IPC.")

    def test_por_todo_ello_as_tabled(self):
        item = ("«Por todo ello, el Congreso de los Diputados insta al Gobierno a: 1. Bajar el IVA "
                "2. Subir las pensiones.» A la Mesa ... presenta la siguiente enmienda: «El Congreso ...»")
        self.assertFalse(es.approved(item))
        self.assertEqual(es.points(es.operative_text(item)), {1: "Bajar el IVA", 2: "Subir las pensiones."})


class MotionFetchTests(unittest.TestCase):
    def setUp(self):
        self.r, self.patch = reader({record_url("X", "173/000124"): PAGE_173},
                                    {D380: fixture("BOCG-10-D-380.excerpt.txt")})

    def tearDown(self):
        pf, orig = self.patch
        pf.pdf_text = orig

    def test_points_read(self):
        refs = self.r.refs(MOTION)
        lk = self.r.fetch(MOTION, refs)
        self.assertEqual(lk.status, "ok")
        labels = [t["label"] for t in lk.texts]
        self.assertEqual(labels[:3], ["point 1 of the motion as published (BOCG-10-D-380)",
                                      "point 2 of the motion as published (BOCG-10-D-380)",
                                      "point 5 of the motion as published (BOCG-10-D-380)"])
        self.assertTrue(lk.texts[2]["purpose"].startswith("Insta al Gobierno a garantizar"))
        self.assertEqual(lk.texts[3]["kind"], "motion")
        self.assertEqual(lk.texts[-1]["kind"], "enmiendas")
        self.assertEqual(lk.texts[-1]["purpose"], "")                  # review only
        self.assertEqual(self.r.client.asked.count(D380), 1)          # the issue read once, not per bulletin

    def test_missing_point_is_a_gap(self):
        row = dict(MOTION, subgroup="Votación separada por puntos Punto 9")
        lk = self.r.fetch(row, self.r.refs(row))
        self.assertEqual(lk.status, "unreadable")
        self.assertIn("point(s) 9 not found", lk.gap)

    def test_no_record_page_is_a_gap(self):
        row = dict(MOTION, initiative_key="10/173/000999")
        lk = self.r.fetch(row, self.r.refs(row))
        self.assertEqual(lk.status, "unreadable")
        self.assertIn("record page of 10/173/000999", lk.gap)




class XivLayoutTests(unittest.TestCase):
    """XIV-legislature motions the laptop probe found on 22 December 2026
    (D-299, D-304, D-329, D-334), abridged."""

    PP = ("El Pleno de la Cámara, en su sesión del día de hoy, rechazó la Moción ... Asimismo se inserta la "
          "enmienda formulada a la misma.\nA la Mesa del Congreso de los Diputados\nEl Grupo Parlamentario Popular "
          "... presenta la siguiente Moción ... Exposición de motivos ... «Filomena» ...\nMoción.\n«Por todo ello, el "
          "Grupo Parlamentario Popular insta al Gobierno a:\n{points}»\nPalacio del Congreso de los Diputados, 15 de "
          "junio de 2021.\nA la Mesa del Congreso de los Diputados\nEl Grupo Parlamentario Plural ... presenta la "
          "siguiente enmienda ...\nRedacción que se propone: «El Congreso de los Diputados insta al Gobierno a: "
          "Primero. Otra cosa.»")

    def test_por_todo_ello_el_grupo_insta(self):
        item = self.PP.format(points="1. Denegar el indulto a los condenados.\n2. Desistir de su pretensión.")
        op = es.operative_text(item, tabled=True)
        self.assertTrue(op.startswith("Por todo ello, el Grupo Parlamentario Popular insta"))
        self.assertEqual(es.points(op)[2], "Desistir de su pretensión.")

    def test_points_numbered_in_words(self):
        item = self.PP.format(points="Primero. La reducción del tipo de gravamen del 7 % al 0 %.\nSegundo. Suprimir "
                                     "de los costes regulados.")
        pts = es.points(es.operative_text(item))
        self.assertEqual(sorted(pts), [1, 2])
        self.assertEqual(pts[2], "Suprimir de los costes regulados.")

    def test_an_unquoted_motion(self):
        item = ("El Pleno de la Cámara ... rechazó la Moción ... presentada por el Grupo Parlamentario Mixto ...\n"
                "A la Mesa del Congreso de los Diputados\nEl Grupo Parlamentario Mixto ... presenta la siguiente "
                "Moción consecuencia de interpelación urgente.\nEl Congreso de los Diputados insta al Gobierno de "
                "España a arbitrar los mecanismos, en los términos siguientes:\n1. Reconocer al personal interino.\n"
                "2. Convocar los procesos.\nPalacio del Congreso de los Diputados, 8 de septiembre de 2021.\n"
                "A la Mesa del Congreso de los Diputados\nEl Grupo Parlamentario VOX ... presenta la siguiente "
                "enmienda ... «El Congreso de los Diputados insta al Gobierno a: 1. Otra.»")
        op = es.operative_text(item)
        self.assertTrue(op.startswith("El Congreso de los Diputados insta al Gobierno de España"))
        self.assertEqual(es.points(op), {1: "Reconocer al personal interino.", 2: "Convocar los procesos."})


class BigPdfTests(unittest.TestCase):
    def test_the_stream_cap_is_raised_for_one_read_and_restored(self):
        import zlib
        from pypdf import filters
        from src.prov_fetch import pdf_text, Unreadable
        body = b"BT /F1 12 Tf 10 10 Td (Hola) Tj ET" + b" " * 5000
        comp = zlib.compress(body)
        objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
                b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] /Contents 4 0 R "
                b"/Resources << /Font << /F1 5 0 R >> >> >>",
                b"<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(comp) + comp + b"\nendstream",
                b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
        out, offs = b"%PDF-1.4\n", []
        for i, o in enumerate(objs, 1):
            offs.append(len(out))
            out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
        x = len(out)
        out += b"xref\n0 6\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % o for o in offs)
        out += b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % x
        saved = filters.ZLIB_MAX_OUTPUT_LENGTH
        filters.ZLIB_MAX_OUTPUT_LENGTH = 100                       # smaller than the stream
        try:
            with self.assertRaises(Unreadable):
                pdf_text(out)
            self.assertIn("Hola", pdf_text(out, limit_mb=1))
            self.assertEqual(filters.ZLIB_MAX_OUTPUT_LENGTH, 100)  # restored
        finally:
            filters.ZLIB_MAX_OUTPUT_LENGTH = saved


class XLayoutTests(unittest.TestCase):
    """2015 and 2021 layouts from the laptop probe of 22 December 2026 (D-631, D-655, D-205)."""

    def test_el_pleno_del_congreso(self):
        item = ("... presenta la siguiente Moción ... para su debate en Pleno.\nMoción\n«El Pleno del Congreso de los "
                "Diputados expresa su voluntad de que las Cortes Generales adopten las siguientes medidas: 1. Suprimir "
                "los coches oficiales. 2. Revisar las retribuciones. Asimismo, el Congreso de los Diputados insta al "
                "Gobierno a: 3. Hacer público el gasto de las tarjetas. 4. Aplicar las dietas.» Palacio del Congreso de "
                "los Diputados, 10 de marzo de 2015.\nA la Mesa del Congreso de los Diputados ... presenta la "
                "siguiente enmienda ... «El Congreso de los Diputados insta al Gobierno a tomar medidas.»")
        pts = es.points(es.operative_text(item, tabled=True))
        self.assertEqual(sorted(pts), [1, 2, 3, 4])
        self.assertTrue(pts[3].startswith("Hacer público"))

    def test_a_quote_after_the_lead_in(self):
        item = ("Amaiur presenta la siguiente Moción, consecuencia de interpelación urgente, por la que se insta a "
                "este Gobierno a que antes del próximo Consejo Europeo: «1. Se reúna con los sectores. 2. Se dé un "
                "debate monográfico.» Palacio del Congreso de los Diputados, 21 de abril de 2015.\nA la Mesa del "
                "Congreso de los Diputados ... presenta la siguiente enmienda ... «El Congreso de los Diputados "
                "insta al Gobierno a: a) Defender la transparencia.»")
        self.assertEqual(es.points(es.operative_text(item, tabled=True)),
                         {1: "Se reúna con los sectores.", 2: "Se dé un debate monográfico."})

    def test_a_struck_point_keeps_the_count(self):
        op = ("El Congreso de los Diputados insta al Gobierno español a: 1. Iniciar las acciones. 2. Garantizar el "
              "deber. 3. […]. 4. Impulsar reformas. 5. Garantizar la igualdad.")
        pts = es.points(op)
        self.assertEqual(sorted(pts), [1, 2, 3, 4, 5])
        self.assertEqual(pts[3], "[…].")

class PartlyApprovedTests(unittest.TestCase):
    """A motion voted by points and passed in part: the text approved keeps
    only the points that passed, renumbered (173/000156, D-507, 2026)."""

    def test_a_point_vote_reads_the_motion_as_tabled(self):
        d1 = "https://www.congreso.es/public_oficiales/L15/CONG/BOCG/D/BOCG-15-D-500.PDF"
        d2 = "https://www.congreso.es/public_oficiales/L15/CONG/BOCG/D/BOCG-15-D-507.PDF"
        page = ('<h3>Boletines</h3><ul><li><div>BOCG. Congreso de los Diputados Núm. D-500 de 20/03/2026 '
                'Pág.: 3 <br />Iniciativa</div><div><a href="/public_oficiales/L15/CONG/BOCG/D/BOCG-15-D-500.PDF'
                '#page=3" /> PDF</a></div></li><li><div>BOCG. Congreso de los Diputados Núm. D-507 de 01/04/2026 '
                'Pág.: 9 <br />Aprobada</div><div><a href="/public_oficiales/L15/CONG/BOCG/D/BOCG-15-D-507.PDF'
                '#page=9" /> PDF</a></div></li></ul><h3>Diarios</h3>')
        tabled = ("173/000156\nA la Mesa ... presenta la siguiente Moción ... «El Congreso de los Diputados insta "
                  "al Gobierno a: 1. Uno. 2. Dos. 3. Tres sobre el aborto. 4. Cuatro.» Palacio del Congreso.\n")
        passed = ("173/000156\nEl Pleno del Congreso de los Diputados, en su sesión del día de hoy, ha acordado "
                  "lo siguiente: «El Congreso de los Diputados insta al Gobierno a: 1. Uno. 2. Cuatro.» "
                  "Palacio del Congreso.\n")
        r, (pf, orig) = reader({record_url("XV", "173/000156"): page}, {d1: tabled, d2: passed})
        try:
            row = {"key": "congreso-15-169-41", "date": "2026-03-26", "initiative_key": "15/173/000156",
                   "subgroup": "Votación separada por puntos Punto 3", "motion": True}
            lk = r.fetch(row, r.refs(row))
            self.assertEqual(lk.status, "ok")
            self.assertEqual(lk.texts[0]["label"], "point 3 of the motion as published (BOCG-15-D-500)")
            self.assertEqual(lk.texts[0]["purpose"], "Tres sobre el aborto.")
            self.assertEqual(lk.texts[1]["label"], "the text approved (BOCG-15-D-507)")
        finally:
            pf.pdf_text = orig

class EarlierBocgTests(unittest.TestCase):
    def test_old_file_names(self):
        old = "https://www.congreso.es/public_oficiales/L10/CONG/BOCG/B/B_002-01.PDF#page=1"
        self.assertEqual(es.bocg_base(old).format(3),
                         "https://www.congreso.es/public_oficiales/L10/CONG/BOCG/B/B_002-03.PDF")
        new = "https://www.congreso.es/public_oficiales/L14/CONG/BOCG/A/BOCG-14-A-89-1.PDF#page=1"
        self.assertEqual(es.bocg_base(new).format(3),
                         "https://www.congreso.es/public_oficiales/L14/CONG/BOCG/A/BOCG-14-A-89-3.PDF")
        self.assertIsNone(es.bocg_base("https://www.congreso.es/public_oficiales/L10/SEN/BOCG/2015/x.PDF"))

    def test_first_publication_from_the_record_page(self):
        page = fixture("record-X-121-000105.boletines.html")
        r = es.SpainReader(FakeClient({record_url("X", "121/000105"): page}, set()))
        self.assertEqual(r._bocg({"initiative_key": "10/121/000105"}),
                         "https://www.congreso.es/public_oficiales/L10/CONG/BOCG/A/BOCG-10-A-105-1.PDF#page=1")
        self.assertEqual(r._bocg({"initiative_key": "10/121/000105", "bocg": "x"}),
                         "https://www.congreso.es/public_oficiales/L10/CONG/BOCG/A/BOCG-10-A-105-1.PDF#page=1")
        self.assertEqual(len(r.client.asked), 1)                     # the record page cached


    def test_a_bill_the_record_page_does_not_list_is_guessed_and_checked(self):
        a82 = "https://www.congreso.es/public_oficiales/L10/CONG/BOCG/A/BOCG-10-A-82-1.PDF"
        a90 = "https://www.congreso.es/public_oficiales/L10/CONG/BOCG/A/BOCG-10-A-90-1.PDF"
        pages = {record_url("X", "121/000082"): "<h3>Boletines</h3><h3>Diarios</h3>",
                 record_url("X", "121/000090"): "<h3>Boletines</h3><h3>Diarios</h3>",
                 record_url("X", "121/000091"): "<h3>Boletines</h3><h3>Diarios</h3>",
                 record_url("X", "122/000082"): "<h3>Boletines</h3><h3>Diarios</h3>"}
        r, (pf, orig) = reader(pages, {a82: "PROYECTOS DE LEY 121/000082 Proyecto de Ley ...",
                                       a90: "PROYECTOS DE LEY 121/000089 Otro proyecto"})
        try:
            self.assertEqual(r._bocg({"initiative_key": "10/121/000082"}), a82)
            self.assertIsNone(r._bocg({"initiative_key": "10/121/000090"}))     # prints another bill
            self.assertIsNone(r._bocg({"initiative_key": "10/121/000091"}))     # no such file
            self.assertIsNone(r._bocg({"initiative_key": "10/122/000082"}))     # Serie B: never guessed
        finally:
            pf.pdf_text = orig

class PartsAndFailedIssuesTests(unittest.TestCase):
    """Two record pages the Mini read on 22 December 2026 (after the
    Congreso's maintenance): a first publication printed in parts
    (122/000003, BOCG-14-B-28-1-C1) and a motion whose first issue answers
    404 while the next prints its amendments and then the text approved
    (162/001208, D-637 and D-660)."""

    C1 = "https://www.congreso.es/public_oficiales/L14/CONG/BOCG/B/BOCG-14-B-28-1-C1.PDF"

    def test_a_first_publication_in_parts(self):
        self.assertEqual(es.bocg_base(self.C1 + "#page=1").format(4),
                         "https://www.congreso.es/public_oficiales/L14/CONG/BOCG/B/BOCG-14-B-28-4.PDF")
        self.assertEqual(es.first_pub(self.C1 + "#page=1"), self.C1)            # the name as listed
        self.assertEqual(es.first_pub("https://www.congreso.es/public_oficiales/L14/CONG/BOCG/B/"
                                      "BOCG-14-B-28-4.PDF"),
                         "https://www.congreso.es/public_oficiales/L14/CONG/BOCG/B/BOCG-14-B-28-1.PDF")
        self.assertEqual(es.first_pub("https://www.congreso.es/public_oficiales/L10/CONG/BOCG/B/B_002-03.PDF"),
                         "https://www.congreso.es/public_oficiales/L10/CONG/BOCG/B/B_002-01.PDF")
        page = ('<h3>Boletines</h3><ul><li><div>BOCG. Congreso de los Diputados Núm. B-28-1 de 21/02/2020 '
                'Pág.: 1 <br />Iniciativa</div><div><a href="/public_oficiales/L14/CONG/BOCG/B/'
                'BOCG-14-B-28-1-C1.PDF#page=1" /> PDF</a></div></li></ul><h3>Diarios</h3>')
        r, (pf, orig) = reader({record_url("XIV", "122/000003"): page},
                               {self.C1: "PROPOSICIONES DE LEY 122/000003 Proposición de Ley ... "
                                         "EXPOSICIÓN DE MOTIVOS La Ley Orgánica 4/2015 ..."})
        try:
            row = {"key": "congreso-14-45-1", "initiative_key": "14/122/000003", "bocg": None,
                   "subgroup": None, "whole": True}
            lk = r.fetch(row, r.refs(row))
            self.assertEqual(lk.status, "ok")
            self.assertEqual(lk.texts[0]["url"], self.C1)
            self.assertTrue(lk.texts[0]["purpose"].startswith("La Ley Orgánica 4/2015"))
        finally:
            pf.pdf_text = orig

    def test_a_failed_issue_is_passed_over_and_the_approved_item_read(self):
        d637 = "https://www.congreso.es/public_oficiales/L10/CONG/BOCG/D/BOCG-10-D-637.PDF"
        d660 = "https://www.congreso.es/public_oficiales/L10/CONG/BOCG/D/BOCG-10-D-660.PDF"
        page = ('<h3>Boletines</h3><ul><li><div>BOCG. Congreso de los Diputados Núm. D-637 de 27/03/2015 '
                'Pág.: 31 <br />Iniciativa</div><div><a href="/public_oficiales/L10/CONG/BOCG/D/BOCG-10-D-637.PDF'
                '#page=31" /> PDF</a></div></li><li><div>BOCG. Congreso de los Diputados Núm. D-660 de '
                '07/05/2015 Pág.: 3 <br />Enmiendas</div><div><a href="/public_oficiales/L10/CONG/BOCG/D/'
                'BOCG-10-D-660.PDF#page=3" /> PDF</a></div></li><li><div>BOCG. Congreso de los Diputados Núm. '
                'D-660 de 07/05/2015 Pág.: 7 <br />Aprobación por el Pleno</div><div><a href="/public_oficiales/'
                'L10/CONG/BOCG/D/BOCG-10-D-660.PDF#page=7" /> PDF</a></div></li></ul><h3>Diarios</h3>')
        issue = ("162/001208\nSe ordena la publicación ... de las enmiendas formuladas a la Proposición no de Ley "
                 "... A la Mesa del Congreso de los Diputados El Grupo Parlamentario IU presenta las siguientes "
                 "enmiendas: Enmienda Al punto 1 De modificación. «1. Elaborar un protocolo.» Justificación. "
                 "Mejora técnica.\n"
                 "162/001208\nEl Pleno del Congreso de los Diputados, en su sesión del día de hoy, ... ha acordado "
                 "lo siguiente: «El Congreso de los Diputados insta al Gobierno a: 1. Continuar promoviendo una "
                 "cultura de tolerancia cero frente al acoso sexual. 2. Elaborar un protocolo.» Palacio del "
                 "Congreso de los Diputados.\n")
        r, (pf, orig) = reader({record_url("X", "162/001208"): page}, {d660: issue})     # D-637: 404
        try:
            row = {"key": "congreso-10-259-3", "date": "2015-04-28", "initiative_key": "10/162/001208",
                   "subgroup": None, "motion": True}
            lk = r.fetch(row, r.refs(row))
            self.assertEqual(lk.status, "ok")
            self.assertEqual(lk.texts[0]["label"], "the text approved (BOCG-10-D-660)")
            self.assertIn("tolerancia cero", lk.texts[0]["purpose"])
            self.assertIn(d637, r.client.asked)
            self.assertEqual(len(es.motion_items(issue, "162/001208")), 2)
            self.assertTrue(es.motion_item(issue, "162/001208").startswith("Se ordena"))   # the first, as before
        finally:
            pf.pdf_text = orig

    def test_every_issue_failing_is_a_gap_naming_them(self):
        page = ('<h3>Boletines</h3><ul><li><div>BOCG. Congreso de los Diputados Núm. D-637 de 27/03/2015 '
                'Pág.: 31 <br />Iniciativa</div><div><a href="/public_oficiales/L10/CONG/BOCG/D/BOCG-10-D-637.PDF'
                '#page=31" /> PDF</a></div></li></ul><h3>Diarios</h3>')
        r, (pf, orig) = reader({record_url("X", "162/001208"): page}, {})
        try:
            row = {"key": "congreso-10-259-3", "initiative_key": "10/162/001208", "subgroup": None, "motion": True}
            lk = r.fetch(row, r.refs(row))
            self.assertEqual(lk.status, "unreadable")
            self.assertIn("BOCG-10-D-637.PDF: HTTP 404", lk.gap)
        finally:
            pf.pdf_text = orig


if __name__ == "__main__":
    unittest.main()


class BudgetVolumeTests(unittest.TestCase):
    """The PGE amendments are scanned volumes linked from one-page covers
    (22 December 2026): read only what the OCR prints clearly, marked OCR."""

    KEY = "14/121/000035"
    VOL = "https://www.congreso.es/docu/pge2021/enmiendas/PRESUPUESTOS_2021_TOMO_5_ENMIENDAS_1401_A_1742.pdf"

    def test_volume_range_from_the_file_name(self):
        self.assertEqual(es.volume_range(self.VOL), (1401, 1742))
        self.assertEqual(es.volume_range(".../TOMO_12_ENMIENDAS_3619_AL_3793.pdf"), (3619, 3793))
        self.assertIsNone(es.volume_range(".../Listado_enmiendas_PGE_2021.pdf"))
        # a range starting with 2 kept whole (the Mini's check, 22 December 2026)
        self.assertEqual(es.volume_range(".../PRESUPUESTOS_2021_TOMO_2_ENMIENDAS_293_A_622.pdf"), (293, 622))
        self.assertEqual(es.volume_range(".../PRESUPUESTOS_2021_%20TOMO_1_ENMIENDAS_%201_AL_292.pdf"), (1, 292))
        # 2022: Roman tomo, hyphenated range
        self.assertEqual(es.volume_range(".../Enmiendas_Presupuestos_2022_TOMO_II_259-570.pdf"), (259, 570))
        self.assertIsNone(es.volume_range(".../Listado_enmiendas_articulado.pdf"))

    def _reader(self, text, tmp):
        r = es.SpainReader(FakeClient({}, set()))
        r.ocr_dir = tmp
        r._vols[self.KEY] = [(self.VOL, 1401, 1742)]
        r._volume_text = lambda url: (text, "tesseract 5.3 spa")
        return r

    def _fetch(self, r, nums):
        row = {"key": "congreso-14-60-1", "initiative_key": self.KEY, "bocg": None,
               "subgroup": "Enmiendas del Grupo Parlamentario Popular en el Congreso. Enmiendas {0}".format(
                   " y ".join(nums))}
        r._amendment_pubs = lambda bocg: []
        refs = [self.KEY, "Grupo Parlamentario Popular en el Congreso"] + nums
        return r.fetch(row, refs)

    # as the Mini's Tesseract read TOMO_5 (22 December 2026), body shortened
    BODY = ("A LA MESA DE LA COMISIÓN DE PRESUPUESTOS\n"
            "El Grupo Parlamentario Popular en el Congreso, al amparo de lo dispuesto en el\n"
            "artículo 110 y ss. del Reglamento de la Cámara, presenta la siguiente enmienda a la\n"
            "totalidad de la Sección 30 Ministerio de Igualdad.\nMadrid, 17 de noviembre de 2010\n"
            "PARLAMENTARIO\nPOPULAR EN EL PD\nCONGRESO\n001705\nENMIENDA DE DEVOLUCIÓN A\n"
            "SECCIÓN 30: MINISTERIO DE IGUALDAD\nJUSTIFICACIÓN\nApoyo a la maternidad y a las familias "
            "numerosas en situación de vulnerabilidad, importe de 500.000 euros.\n")

    def test_a_clear_block_is_read_and_marked_ocr(self):
        import tempfile
        r = self._reader(self.BODY + "A LA MESA DE LA COMISIÓN\nEl Grupo Parlamentario Republicano, al amparo de lo "
                                    "dispuesto, presenta\n001706\nJUSTIFICACIÓN\nOtra cosa.\n", tempfile.mkdtemp())
        lk = self._fetch(r, ["1705"])
        self.assertEqual(lk.status, "ok")
        self.assertIn(es.OCR_MARK, lk.refs)
        self.assertIn("OCR", lk.texts[0]["label"])
        self.assertIn("maternidad", lk.texts[0]["text"])

    def test_split_volume_by_register_stamps_in_range(self):
        text = ("El Grupo Parlamentario Vox, al amparo del Reglamento, presenta las siguientes enmiendas\n"
                "C Congreso\n000264 ENMIENDA N 2 6\nTIPO DE ENMIENDA: MODIFICACIÓN\nJUSTIFICACIÓN:\nUno.\n"
                "importe 001000 euros\nENMIENDA Nº 7 000265\nJUSTIFICACIÓN:\nDos.\n")
        got = es.split_volume(text, 259, 570)
        self.assertEqual(sorted(got), ["264", "265"])
        self.assertIn("Uno", got["264"][0][0])
        self.assertNotIn("Dos", got["264"][0][0])
        self.assertEqual(got["265"][0][1], "Vox")

    def test_a_series_running_on_from_the_volume_before_carries_its_group(self):
        prev = "El Grupo Parlamentario Ciudadanos, al amparo del Reglamento, presenta\n000569\nJUSTIFICACIÓN: a.\n"
        text = "C Congreso\n000571 ENMIENDA Nº 313\nTIPO DE ENMIENDA: ALTA\nJUSTIFICACIÓN: b.\n"
        self.assertEqual(es.last_letter_group(prev), "Ciudadanos")
        self.assertEqual(es.split_volume(text, 571, 892)["571"][0][1], "")
        self.assertEqual(es.split_volume(text, 571, 892, "Ciudadanos")["571"][0][1], "Ciudadanos")

    def test_carried_reads_the_cached_volume_before_only(self):
        import json, os, tempfile
        tmp = tempfile.mkdtemp()
        r = es.SpainReader(FakeClient({}, set()))
        r.ocr_dir = tmp
        a = ("https://www.congreso.es/docu/pge2022/enmiendas/Enmiendas_Presupuestos_2022_TOMO_II_259-570.pdf", 259, 570)
        b = ("https://www.congreso.es/docu/pge2022/enmiendas/Enmiendas_Presupuestos_2022_TOMO_III_571-892.pdf", 571, 892)
        self.assertEqual(r._carried([a, b], b), "")
        with open(r._cache_path(a[0]), "w", encoding="utf-8") as fh:
            json.dump({"url": a[0], "engine": "scanner text layer",
                       "pages": ["El Grupo Parlamentario Ciudadanos, al amparo de X, presenta\n"]}, fh)
        self.assertEqual(r._carried([a, b], b), "Ciudadanos")
        self.assertEqual(r._carried([a, b], a), "")
        gap = (b[0].replace("571-892", "900-950"), 900, 950)
        self.assertEqual(r._carried([a, gap], gap), "")

    def test_a_letter_by_a_deputy_of_the_group(self):
        letter = ("El Grupo Parlamentario Plural, por iniciativa del Diputado del BLOQUE NACIONALISTA \nGALEGO, "
                  "Néstor Rego Candamil, al amparo de lo establecido en los artículos 110 y siguientes, presenta "
                  "las siguientes ENMIENDAS\n")
        self.assertEqual(es.last_letter_group(letter), "Plural")

    def test_a_spaced_stamp_and_a_block_naming_its_own_group(self):
        text = ("El Grupo Parlamentario Popular en el Congreso, al amparo de X, presenta\n"
                "*Partit\nDemócrata PDeCAT\nENMIENDA 0 0 3 8 1 4\nQue presenta el Grupo Parlamentario Plural, a "
                "instancias de FERRAN\nBEL i ACCENSI diputado del PDeCAT, al Proyecto de Ley\n"
                "Redacción que se propone:\nArtículo 63 bis.\nJUSTIFICACIÓN\nRebaja del IVA.\n")
        got = es.split_volume(text, 3814, 4141)
        self.assertEqual(list(got), ["3814"])
        self.assertEqual(got["3814"][0][1], "Plural")

    def test_a_scanner_text_layer_is_marked_ocr_too(self):
        import tempfile
        r = self._reader(self.BODY, tempfile.mkdtemp())
        r._volume_text = lambda url: (self.BODY, "scanner text layer")
        lk = self._fetch(r, ["1705"])
        self.assertIn(es.OCR_MARK, lk.refs)
        self.assertIn("OCR", lk.texts[0]["label"])

    def test_an_unclear_number_or_group_stays_a_gap(self):
        import tempfile
        garbled = self.BODY.replace("001705", "0017O5")
        r = self._reader(garbled, tempfile.mkdtemp())
        lk = self._fetch(r, ["1705"])
        self.assertNotEqual(lk.status, "ok")
        self.assertNotEqual(self._fetch(self._reader(self.BODY.replace("Popular en el Congreso", "Popu1ar"),
                                                     tempfile.mkdtemp()), ["1705"]).status, "ok")
        wrong_group = self.BODY.replace("Popular en el Congreso", "Republicano")
        lk = self._fetch(self._reader(wrong_group, tempfile.mkdtemp()), ["1705"])
        self.assertNotEqual(lk.status, "ok")

    def test_no_ocr_dir_no_volumes(self):
        r = es.SpainReader(FakeClient({}, set()))
        r.ocr_dir = None
        lk = self._fetch(r, ["1705"])
        self.assertNotEqual(lk.status, "ok")

    def test_volume_text_cache_is_read_back(self):
        import json, os, tempfile
        tmp = tempfile.mkdtemp()
        r = es.SpainReader(FakeClient({}, set()))
        r.ocr_dir = tmp
        name = self.VOL.rsplit("/", 1)[-1] + ".json"
        with open(os.path.join(tmp, name), "w", encoding="utf-8") as fh:
            json.dump({"url": self.VOL, "engine": "tesseract 5 spa", "pages": ["a", "b"]}, fh)
        self.assertEqual(r._volume_text(self.VOL), ("a\nb", "tesseract 5 spa"))


class TrailingGroupTitleTests(unittest.TestCase):
    def test_a_title_naming_the_group_again_after_the_number(self):
        sub = ("Enmienda presentada por el Grupo Parlamentario Plural (Sr. Rego Candamil). Enmienda 3292 "
               "presentada por el Grupo Parlamentario Plural (Sr. Rego Candamil).")
        self.assertEqual(es.refs_of({"subgroup": sub, "initiative_key": "14/121/000070"}),
                         ["14/121/000070", "Grupo Parlamentario Plural (Sr. Rego Candamil)", "3292"])


class MaintenanceTests(unittest.TestCase):
    def test_the_maintenance_page_is_an_outage_not_an_empty_record(self):
        url = record_url("XIV", "122/000003")
        r = es.SpainReader(FakeClient({url: "<title>La página web que está solicitando no está disponible por "
                                            "razones de mantenimiento</title>"}, set()))
        with self.assertRaises(RuntimeError):
            r._record("14/122/000003")
        self.assertNotIn("14/122/000003", r._records)
