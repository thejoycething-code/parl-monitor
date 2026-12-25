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
        # Amendment 6 is in a range with no English version yet: its first
        # other language is read (20 December 2026); this fake serves the
        # English 1-4 bundle for every file, so no block 6 is found: a gap.
        lk = r.fetch(dict(row, number=6), r.refs(dict(row, number=6)))
        self.assertEqual(lk.status, "unreadable")
        self.assertIn("B-10-2026-0423-AM-005-008", lk.gap)
        self.assertTrue(any(u.endswith("_nl.docx") or "AM-005-008" in u for u in r.client.asked))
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


def _docx(paras):
    """A minimal DOCX whose body is these paragraphs."""
    import io
    import zipfile
    from xml.sax.saxutils import escape
    w = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    body = "".join("<w:p><w:r><w:t>{0}</w:t></w:r></w:p>".format(escape(p)) for p in paras)
    xml = '<w:document xmlns:w="{0}"><w:body>{1}</w:body></w:document>'.format(w, body)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml", xml)
    return buf.getvalue()


MOTION = _docx(["CONTENTS", "MOTION FOR A EUROPEAN PARLIAMENT RESOLUTION3", "EXPLANATORY STATEMENT42",
                "MOTION FOR A EUROPEAN PARLIAMENT RESOLUTION", "on the Gender Equality Strategy 2025",
                "The European Parliament,", "–having regard to Article 2 TEU,",
                "–having regard to the Charter,–having regard to the CRC,", "A.whereas the rights to equal treatment are fundamental;",
                "B.whereas abortion care is health care;", "1.Calls on the Commission to act;",
                "Gender-based violence", "2.Calls on the Commission to:", "(a)fund shelters;",
                "(b)protect the unborn child;", "3.Instructs its President to forward this resolution.",
                "EXPLANATORY STATEMENT", "4.Not part of the motion."])


def _docx_rows(paras):
    """_docx, where an item that is a list is a one-row table."""
    import io
    import zipfile
    from xml.sax.saxutils import escape
    w = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

    def p(t):
        return "<w:p><w:r><w:t>{0}</w:t></w:r></w:p>".format(escape(t))
    body = "".join("<w:tbl><w:tr>{0}</w:tr></w:tbl>".format("".join("<w:tc>{0}</w:tc>".format(p(c)) for c in x))
                   if isinstance(x, list) else p(x) for x in paras)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml", '<w:document xmlns:w="{0}"><w:body>{1}</w:body></w:document>'.format(w, body))
    return buf.getvalue()


class EPMotionTests(unittest.TestCase):
    """20 December 2026: the EP votes on a report's own paragraphs, recitals,
    citations and the text as a whole, whose words were never read."""

    def test_targets(self):
        self.assertEqual(eu.target("Gender Equality Strategy 2025 — § 46"), ("§", "46", None))
        self.assertEqual(eu.target("Rule of Law — A9-0025/2024 - Sophia in 't Veld - § 67/3: ‘believes - that’"),
                         ("§", "67", None))
        self.assertEqual(eu.target("X — A10-0261/2026 – Vlad Vasile-Voiculescu – § 4, point aj/2: ‘a’"),
                         ("§", "4", "aj"))
        self.assertEqual(eu.target("X — B10-0423/2026 - Considérant D/2"), ("Recital", "D", None))
        self.assertEqual(eu.target("X — Recital AC"), ("Recital", "AC", None))
        self.assertEqual(eu.target("X — A9-0030/2024 – José Gusmão – Citation 4"), ("Citation", "4", None))
        self.assertEqual(eu.target("X — A9-0030/2024 – J G – Motion for a resolution (text as a whole)"),
                         ("whole", None, None))
        self.assertEqual(eu.target("X — B9-0223/2024 - Proposition de résolution (ensemble du texte)"),
                         ("whole", None, None))
        self.assertIsNone(eu.target("X — After § 4"))                   # a new text, not identified
        self.assertIsNone(eu.target("X — A10-0278/2026 – N L – § 4 – Am 17"))
        self.assertIsNone(eu.target("X — A10-0290/2026 - E Y - Article 14, après le § 2"))
        self.assertIsNone(eu.target("Recommendation on EU-China political relations"))

    def test_ninth_term_and_revised_amendments(self):
        self.assertEqual(eu.parse_label("Hate speech — A9-0377/2023 – Maite Pagazaurtundúa – After § 1 – Am 4"),
                         ("A9-0377/2023", 4, None))
        self.assertEqual(eu.doc_id("A9-0377/2023"), "A-9-2023-0377")
        self.assertEqual(eu.parse_label("Abortion — B9-0205/2024 – § 6 – Am 6D"), ("B9-0205/2024", 6, None))
        annex = "JOINT MOTION FOR A RESOLUTION on Israeli settler attacks - RC-B10-0579/2026 - § 4 - Am 20"
        self.assertEqual(eu.parse_label(annex), ("RC-B10-0579/2026", 20, None))
        self.assertEqual(eu.target(annex.replace(" - Am 20", "/1")), ("§", "4", None))
        self.assertEqual(eu.parse_label("Omnibus — A10-0290/2026 - E Y - Article 8, alinéa 1, point a - Am 60cp2= 85="),
                         ("A10-0290/2026", 60, None))
        self.assertEqual(eu.parse_label("ePrivacy — X – Article 3 – Am 26 CP1= 31 CP1= 4 CP1="), None)
        self.assertTrue(eu.HEAD.match("Amendment 8 /rev"))
        self.assertTrue(eu.HEAD.match("Amendement 103"))
        self.assertFalse(eu.HEAD.match("Paragraph 4"))

    def test_the_motion_between_its_head_and_the_next_section(self):
        mo = eu.motion(MOTION)
        self.assertEqual(len(mo["citations"]), 3)                      # two shared a paragraph
        self.assertEqual(sorted(mo["recitals"]), ["A", "B"])
        self.assertEqual(sorted(mo["paragraphs"]), [1, 2, 3])          # 4 is after the motion
        self.assertNotIn("Gender-based violence", mo["paragraphs"][1])  # a sub-heading
        self.assertIn("(b)protect the unborn child;", mo["paragraphs"][2])
        self.assertEqual(eu.passage(mo, "§", "2", "b"), "(b)protect the unborn child;")
        self.assertEqual(eu.passage(mo, "Recital", "B"), "B.whereas abortion care is health care;")
        self.assertEqual(eu.passage(mo, "Citation", "2"), "–having regard to the Charter,")
        self.assertEqual(eu.passage(mo, "Citation", "3"), "–having regard to the CRC,")
        self.assertIsNone(eu.passage(mo, "§", "9"))

    def test_a_quotation_box_inside_a_paragraph_does_not_end_the_motion(self):
        mo = eu.motion(_docx_rows(["–having regard to the Charter,", "A.whereas x;", "3.Urges a Convention:",
                                   ["Article 3 Right to bodily autonomy"], "4.Condemns backsliding;",
                                   ["Motion for a resolution", "Amendment"], "5.An opinion's text."]))
        self.assertEqual(sorted(mo["paragraphs"]), [3, 4])
        self.assertIn("bodily autonomy", mo["paragraphs"][3])

    def test_fetch_a_paragraph_and_the_whole(self):
        listing = {"data": [{"id": "eli/dl/doc/A-10-2025-0210", "is_realized_by": [
            {"id": "eli/dl/doc/A-10-2025-0210/en", "is_embodied_by": [
                {"id": "eli/dl/doc/A-10-2025-0210/en/docx",
                 "is_exemplified_by": "distribution/x/A-10-2025-0210_en.docx"}]}]}]}
        r = eu.EPReader(FakeClient(listing=listing, docx=MOTION))
        row = {"key": "MTG-2", "kind": "para", "ref": "A10-0210/2025", "target": ("Recital", "B", None)}
        lk = r.fetch(row, r.refs(row))
        self.assertEqual(lk.status, "ok")
        self.assertIn("abortion care", lk.texts[0]["purpose"])
        whole = {"key": "MTG-3", "kind": "whole", "ref": "A10-0210/2025", "target": ("whole", None, None)}
        lk = r.fetch(whole, r.refs(whole))
        self.assertEqual(lk.status, "ok")
        self.assertIn("Recital B", lk.texts[0]["purpose"])              # the parts on our ground
        self.assertNotIn("Instructs its President", lk.texts[0]["purpose"])
        lk = r.fetch(dict(row, target=("§", "9", None)), ["A10-0210/2025", "§ 9"])
        self.assertIn("no § 9", lk.gap)

    def test_candidates_take_the_sittings_one_reference(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE eu_divisions (vote_id TEXT, date TEXT, label TEXT, areas TEXT)")
        conn.executemany("INSERT INTO eu_divisions VALUES (?, ?, ?, ?)", [
            ("a", "2025-11-13", "Gender Equality Strategy 2025 — § 46", '[3]'),
            ("b", "2025-11-13", "Gender Equality Strategy 2025 — A10-0210/2025 – Marko Vešligaj – § 64", '[]'),
            ("c", "2025-11-13", "Other — § 2", '[3]'),
            ("d", "2025-11-13", "Off ground — A10-0001/2025 – § 2", '[]')])
        got = {c["key"]: c for c in eu.EPReader(FakeClient()).candidates(conn)}
        self.assertEqual(got["a"]["ref"], "A10-0210/2025")
        self.assertIsNone(got["c"]["ref"])                              # no reference that sitting: a gap
        self.assertNotIn("b", got)                                       # not on our ground
        self.assertNotIn("d", got)


class DashedRefTests(unittest.TestCase):
    """25 December 2026: labels since December 2024 print references with en dashes."""

    def test_en_dash_references_read(self):
        from src import amendtext_eu as eu
        lab = eu.ref_dashes("The need for EU support towards a just transition and reconstruction in Syria — "
                            "RC–B10–0157/2025 – After recital P – Am 14")
        self.assertEqual(eu.parse_label(lab), ("RC-B10-0157/2025", 14, None))
        lab = eu.ref_dashes("European Central Bank – annual report 2024 — A10–0003/2025 – Anouk Van Brug – "
                            "After § 26 – Am 2")
        self.assertEqual(eu.parse_label(lab), ("A10-0003/2025", 2, None))
        self.assertEqual(eu.doc_id("RC-B10-0157/2025"), "RC-10-2025-0157")

    def test_other_dashes_stay(self):
        from src import amendtext_eu as eu
        self.assertEqual(eu.ref_dashes("Report – A9-0030/2024 – § 3"), "Report – A9-0030/2024 – § 3")


class DeletionTests(unittest.TestCase):
    """25 December 2026: "Paragraph 34 deleted" carries the paragraph it deletes."""

    def reader(self, mo):
        r = eu.EPReader(FakeClient())
        r._motion = lambda ident: (mo, "https://example/motion_en.docx")
        return r

    def test_the_deleted_paragraph_is_attached(self):
        mo = {"paragraphs": {34: "34.Calls for safe and legal access to abortion;"}, "recitals": {"P": "P.whereas y;"},
              "citations": [], "points": {}}
        r = self.reader(mo)
        got = r._deleted_passage({"ref": "A9-0376/2023"}, {"article": "Paragraph 34", "words": "deleted"})
        self.assertIn("abortion", got["text"])
        self.assertTrue(got["label"].startswith("the text it deletes: § 34 of A9-0376/2023"))
        got = r._deleted_passage({"ref": "RC-B9-0166/2021"}, {"article": "Recital P", "words": "deleted"})
        self.assertIn("whereas y", got["text"])

    def test_not_a_deletion(self):
        r = self.reader({"paragraphs": {34: "x"}, "recitals": {}, "citations": [], "points": {}})
        self.assertIsNone(r._deleted_passage({"ref": "A9-0376/2023"},
                                             {"article": "Paragraph 34", "words": "Calls for x;"}))

    def test_a_stored_deletion_is_read_once_more(self):
        r = eu.EPReader(FakeClient())
        one = amendtext.Lookup("ok", refs=[], texts=[{"kind": "amendment", "purpose": "deleted"}], version="eu-1")
        self.assertTrue(r.stale(one))
        self.assertEqual(r.version_for(one), "eu-1.del")
        again = amendtext.Lookup("ok", refs=[], texts=[{"kind": "amendment", "purpose": "deleted"}], version="eu-1.del")
        self.assertFalse(r.stale(again))
