"""Croatia: members' questions and the government's answers (src/pq_answers_hr.py,
the `questions` step of tools/hr_chamber.py).

Cards abridged from e-Doc (edoc.sabor.hr) read on 19 October 2026: 14800
(written, answered by the Ministry of Science), 15000 (oral, at the 10th
sitting) and 14500 (withheld for personal data). The documents are scans:
OCR is a fake module here. No network.
"""

import io
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, pq_answers_hr as hr  # noqa: E402

P = "ctl00_ContentPlaceHolder_"


def span(name, value):
    return '<span id="{0}{1}">{2}</span>'.format(P, name, value)


CARD_14800 = (
    "<h2>" + span("lblzastupnikValue", "Lugarić, Marija (SDP)") + span("lblStrankaValue", "") + "</h2>"
    '<h3><a id="{0}PitanjeFonogram" href="../DocumentView.aspx?entid=2038478" target="_blank">'
    .format(P) + span("lblZastupnickoPitanje", "Zastupničko pitanje ") + span("lblVezanoUz", "vezano uz ")
    + span("lblopisPitanjaValue", "preporuke Ministarstva znanosti, obrazovanja i mladih školama za "
                                  "kupnju knjiga") + "</a></h3>"
    "<dl><dd>" + span("lblsazivValue", "XI") + "</dd><dd>"
    + span("lbldatumPostavljanjaValue", "15.1.2026.") + "</dd><dd>"
    + span("lblnacinPostavljanjaValue", "u pisanom obliku") + "</dd><dd>"
    + span("hledokumentiPitanja", "Fuchs, Radovan / Ministarstvo znanosti, obrazovanja i mladih; ")
    + "</dd><dd>" + span("lblpodrucjeValue", "Obrazovanje i znanost; ") + "</dd><dd>"
    + span("lblsignaturaValue", "XI-391Pd/2025") + "</dd></dl>"
    '<h3><a id="{0}OdgovorFonogram" href="../DocumentView.aspx?entid=2039332" target="_blank">'
    .format(P) + span("Label16", "Odgovor na pitanje") + "</a></h3><dl><dd>"
    + span("hledokumentiOdgovora", "Fuchs, Radovan / Ministarstvo znanosti, obrazovanja i mladih; ")
    + "</dd><dd>" + span("lbldatumOdgovoraValue", "18.3.2026.") + "</dd></dl>")

CARD_15000 = (
    "<h2>" + span("lblzastupnikValue", "Mesić, Ivica (DP)") + "</h2>"
    + span("lblopisPitanjaValue", "mogućnost izdvajanja dionice Horvati-Mraclin")
    + span("lbldatumPostavljanjaValue", "8.4.2026.") + span("lblnacinPostavljanjaValue", "na 10. sjednici")
    + span("hledokumentiPitanja", "Butković, Oleg / Ministarstvo mora, prometa i infrastrukture; "))

CARD_14500 = ("<h2>" + span("lblzastupnikValue", "") + "</h2>" + span("lblopisPitanjaValue", "")
              + "<p>*Pitanje sadrži osobne ili klasificirane podatke, te u skladu sa zakonskim "
                "odredbama nije javno dostupno</p>")


def blank_pdf():
    import pypdf
    w = pypdf.PdfWriter()
    w.add_blank_page(width=200, height=200)
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


class FakeOCR:
    def __init__(self, texts, ok=True):
        self.texts, self.ok = list(texts), ok

    def available(self, lang):
        return self.ok and lang == "hrv"

    def why_not(self, lang):
        return "tesseract not installed"

    def page_images(self, raw):
        return [(1, [("p1.png", b"img")])]

    def image_text(self, data, name, lang, psm=6):
        return self.texts.pop(0)


class FakeClient:
    def __init__(self):
        pdf = blank_pdf()
        self.gzip = []
        self.pages = {hr.VIEW.format(14800): CARD_14800, hr.VIEW.format(15000): CARD_15000,
                      hr.DOC.format("2038478"): pdf, hr.DOC.format("2039332"): pdf}

    def enable_gzip(self, host):
        self.gzip.append(host)

    def _get(self, url, *a, **k):
        return self.pages[url]

    get_text = get_bytes = _get


Q_TEXT = ("Poštovani ministre, molim Vas odgovor koje je preporuke Ministarstvo dalo školama za "
          "kupnju knjiga u razdoblju od 2021. do 2026. godine.")
A_TEXT = ("Poštovana zastupnice, Ministarstvo znanosti, obrazovanja i mladih nije davalo preporuke "
          "školama za kupnju pojedinih naslova knjiga.")


class CardTests(unittest.TestCase):
    def test_written_answered(self):
        q = hr.parse_question(CARD_14800, 14800)
        self.assertEqual(q["kind"], "written")
        self.assertEqual(q["date"], "2026-01-15")
        self.assertEqual(q["answered"], "2026-03-18")
        self.assertEqual((q["asker"], q["party"]), ("Lugarić, Marija", "SDP"))
        self.assertEqual(q["addressee"], "Fuchs, Radovan / Ministarstvo znanosti, obrazovanja i mladih")
        self.assertEqual((q["question_doc"], q["answer_doc"]), ("2038478", "2039332"))
        self.assertTrue(q["title"].startswith("preporuke Ministarstva"))

    def test_oral_untracked(self):
        q = hr.parse_question(CARD_15000, 15000)
        self.assertEqual(q["kind"], "oral")
        self.assertEqual(q["answered"], "untracked")
        self.assertEqual(q["session"], "na 10. sjednici")

    def test_withheld(self):
        self.assertIsNone(hr.parse_question(CARD_14500, 14500))

    def test_split_official(self):
        self.assertEqual(hr.split_official("Fuchs, Radovan / Ministarstvo znanosti; Anušić, Ivan / "
                                           "Ministarstvo obrane"),
                         ("Fuchs, Radovan; Anušić, Ivan", "Ministarstvo znanosti; Ministarstvo obrane"))


class ReaderTests(unittest.TestCase):
    def test_answered_with_ocr(self):
        client = FakeClient()
        r = hr.CroatiaReader(client, ocr_mod=FakeOCR([Q_TEXT, A_TEXT]))
        self.assertEqual(client.gzip, ["edoc.sabor.hr"])
        a = r.fetch({"key": "14800", "asker_id": "lugaric-marija-11-saziv"})
        self.assertEqual(a.status, "answered")
        self.assertEqual(a.answered, "2026-03-18")
        self.assertEqual(a.ministry, "Ministarstvo znanosti, obrazovanja i mladih")
        self.assertEqual(a.answered_by, "Fuchs, Radovan")
        self.assertEqual(a.asker, "Lugarić, Marija (SDP)")
        self.assertEqual(a.asker_id, "lugaric-marija-11-saziv")
        self.assertIn("nije davalo preporuke", a.answer_text)
        self.assertIn("ocr:tesseract", a.refs)
        self.assertEqual(a.url, hr.DOC.format("2039332"))

    def test_answered_without_ocr_is_a_gap(self):
        a = hr.CroatiaReader(FakeClient(), ocr_mod=FakeOCR([], ok=False)).fetch({"key": "14800"})
        self.assertEqual(a.status, "unreadable")
        self.assertIn("OCR not available", a.gap)

    def test_oral_has_nothing_to_read(self):
        a = hr.CroatiaReader(FakeClient(), ocr_mod=FakeOCR([])).fetch({"key": "15000"})
        self.assertEqual(a.status, "none")

    def test_candidates_link_askers_by_roster(self):
        conn = db.init_db(db.connect(":memory:"))
        conn.execute("INSERT INTO hr_members (slug, name, saziv) VALUES "
                     "('lugaric-marija-11-saziv', 'Lugarić, Marija', 11)")
        conn.execute("INSERT INTO hr_questions (question_id, kind, date, title, asker, areas) VALUES "
                     "('14800', 'written', '2026-01-15', 't', 'Lugarić, Marija', '[6]')")
        conn.execute("INSERT INTO hr_questions (question_id, kind, date, title, asker, areas) VALUES "
                     "('14801', 'written', '2026-01-15', 't', 'Nepoznat, Netko', '[6]')")
        conn.execute("INSERT INTO hr_questions (question_id, kind, date, title, asker, areas) VALUES "
                     "('14802', 'written', '2026-01-15', 't', 'Lugarić, Marija', '[]')")
        rows = {r["key"]: r for r in hr.CroatiaReader(FakeClient()).candidates(conn)}
        self.assertEqual(sorted(rows), ["14800", "14801"])
        self.assertEqual(rows["14800"]["asker_id"], "lugaric-marija-11-saziv")
        self.assertIsNone(rows["14801"]["asker_id"])


class CollectorTests(unittest.TestCase):
    def test_frontier(self):
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import hr_chamber
        page = ('<a href="Views/ZastupnickoPitanjeKarticaView.aspx?id=15219">x</a>'
                '<a href="Views/ZastupnickoPitanjeKarticaView.aspx?id=15220">y</a>')
        self.assertEqual(hr_chamber.q_frontier(page), 15220)
        self.assertIs(hr_chamber.parse_question, hr.parse_question)


if __name__ == "__main__":
    unittest.main()
