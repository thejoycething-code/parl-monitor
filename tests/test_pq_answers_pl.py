"""Poland: the government's replies to Sejm interpellations (src/pq_answers_pl.py).

Samples abridged from the Sejm API read on 19 October 2026: interpellation
19796 (answered in HTML by the Ministry of Education), 12000 (answered by a
PDF attachment), 20051 (a delay notice only), 20130 (unanswered). Served by
a fake client keyed on the URL. No network.
"""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, pq_answers, pq_answers_pl as pl, pq_scan  # noqa: E402

API = "https://api.sejm.gov.pl/sejm/term10/interpellations/"


def q_body(num, recipient, title, author, words):
    return ('<!DOCTYPE html><html lang="pl"><head><title>Interpelacja w sprawie x</title></head><body>'
            '<h1>Interpelacja nr {0}</h1>\n<p class="int-recipient">{1}</p>\n'
            '<p class="int-title">{2}</p>\n<p class="intAuthor">Zgłaszający: {3}</p>\n'
            '<p class="intDateTresc">Data wpływu: 14-09-2026</p>\n{4}</body></html>').format(
                num, recipient, title, author, words)


I19796 = {
    "num": 19796, "receiptDate": "2026-09-14", "sentDate": "2026-09-17", "term": 10,
    "title": "Interpelacja w sprawie przygotowania szkół do prowadzenia obowiązkowych zajęć z edukacji zdrowotnej",
    "from": ["412"], "to": ["minister edukacji"],
    "links": [{"href": "https://sejm.gov.pl/sejm10.nsf/interpelacja.xsp?typ=int&nr=19796",
               "rel": "web-description"}],
    "replies": [{"from": "Sekretarz stanu Katarzyna Lubnauer", "key": "DYNHK3",
                 "links": [{"href": "https://sejm.gov.pl/sejm10.nsf/interpelacjaTresc.xsp?key=DYNHK3",
                            "rel": "web-body"}],
                 "onlyAttachment": False, "prolongation": False, "receiptDate": "2026-10-07"}]}
Q19796 = q_body(19796, "do ministra edukacji", "w sprawie przygotowania szkół do prowadzenia "
                "obowiązkowych zajęć z edukacji zdrowotnej", "Olga Ewa Semeniuk-Patkowska",
                "<p>Szanowna Pani Minister,</p><p>od 1 września 2026 r. edukacja zdrowotna jest "
                "obowiązkowym przedmiotem w szkołach.</p><ol><li>Ilu nauczycieli posiada obecnie "
                "kwalifikacje uprawniające do prowadzenia edukacji zdrowotnej?</li></ol>")
R19796 = ('<!DOCTYPE html><html lang="pl"><head><title>Odpowiedź</title></head><body>'
          '<h1>Odpowiedź na interpelację nr 19796</h1>\n<p class="int-title">w sprawie przygotowania '
          'szkół</p>\n<p class="intAuthor">Odpowiadający: sekretarz stanu w Ministerstwie Edukacji '
          'Narodowej Katarzyna Lubnauer</p>\n<p class="intDate">Warszawa, 07-10-2026</p>\n'
          '<p><i>Szanowna Pani Poseł,</i></p>\n<p>nauczycielem przedmiotu edukacja zdrowotna może być '
          'osoba, która spełnia wymagania kwalifikacyjne, o których mowa w § 3 rozporządzenia.</p>\n'
          '<p>Szacowana łączna liczba ww. nauczycieli uprawnionych do nauczania edukacji zdrowotnej '
          'wynosi ok. 120 000–130 000 osób.</p></body></html>')

I12000 = {
    "num": 12000, "receiptDate": "2025-09-01", "sentDate": "2025-09-09", "term": 10,
    "title": "Interpelacja w sprawie środków finansowych przyznanych gm. Świerzno", "from": ["234"],
    "to": ["minister funduszy i polityki regionalnej"], "links": [],
    "replies": [{"attachments": [{"URL": API + "attachment/ATTDLZHZ5/i12000-o1.pdf",
                                  "name": "i12000-o1.pdf"}],
                 "from": "Sekretarz stanu Jan Szyszko", "key": "DLZHZ5", "links": [],
                 "onlyAttachment": True, "prolongation": False, "receiptDate": "2025-09-25"}]}
R12000 = ('<html><body><h1>Odpowiedź na interpelację nr 12000</h1><p class="intAuthor">Odpowiadający: '
          'sekretarz stanu w Ministerstwie Funduszy i Polityki Regionalnej Jan Szyszko</p>'
          '<p class="intDate">Warszawa, 25-09-2025</p><p>Treść odpowiedzi znajduje się w załączniku.</p>'
          '<h2 class="attachments">Załączniki</h2><ol><li>x.pdf</li></ol></body></html>')

I20051 = {"num": 20051, "receiptDate": "2026-09-25", "sentDate": "2026-09-29", "term": 10,
          "title": "Interpelacja w sprawie x", "from": ["17"], "to": ["minister klimatu i środowiska"],
          "links": [], "replies": [{"from": "podsekretarz stanu w Ministerstwie Klimatu i Środowiska - "
                                            "Anita Sowińska", "links": [], "onlyAttachment": False,
                                    "prolongation": True, "receiptDate": "2026-10-08"}]}
I20130 = {"num": 20130, "receiptDate": "2026-09-28", "sentDate": "2026-10-08", "term": 10,
          "title": "Interpelacja w sprawie y", "from": ["5", "6"],
          "to": ["minister rodziny, pracy i polityki społecznej", "minister zdrowia"], "links": [],
          "replies": []}


class FakeClient:
    def __init__(self, pages):
        self.pages = pages
        self.asked = []

    def _get(self, url):
        self.asked.append(url)
        if url not in self.pages:
            raise AssertionError("unexpected URL " + url)
        return self.pages[url]

    def get_json(self, url, feed, slug, timeout=None):
        return self._get(url)

    def get_text(self, url, feed, slug, timeout=None):
        return self._get(url)

    def get_bytes(self, url, feed, slug, timeout=None):
        return self._get(url)


PAGES = {
    API + "19796": I19796, API + "19796/body": Q19796, API + "19796/reply/DYNHK3/body": R19796,
    API + "12000": I12000, API + "12000/body": q_body(12000, "do ministra", "w sprawie Świerzna",
                                                      "Dariusz Matecki", "<p>Proszę o odpowiedź.</p>"),
    API + "12000/reply/DLZHZ5/body": R12000,
    API + "attachment/ATTDLZHZ5/i12000-o1.pdf": b"%PDF-1.5 fake",
    API + "20051": I20051, API + "20051/body": q_body(20051, "do ministra", "w sprawie x", "A B", ""),
    API + "20130": I20130, API + "20130/body": q_body(20130, "do ministra", "w sprawie y",
                                                      "C D, E F", "<p>Pytania.</p>"),
}


class ParseTests(unittest.TestCase):
    def test_keys(self):
        self.assertEqual(pl.parse_key("I 10/19796"), ("interpellations", 10, 19796))
        self.assertEqual(pl.parse_key("Z 10/3000"), ("writtenQuestions", 10, 3000))
        self.assertIsNone(pl.parse_key("debate-abc"))

    def test_signatory_and_ministry(self):
        self.assertEqual(pl.signatory_name("Sekretarz stanu Katarzyna Lubnauer"), "Katarzyna Lubnauer")
        self.assertEqual(pl.signatory_name("Sekretarz stanu Władysław Teofil Bartoszewski"),
                         "Władysław Teofil Bartoszewski")
        self.assertEqual(pl.signatory_name("podsekretarz stanu w Ministerstwie Klimatu - Anita Sowińska"),
                         "Anita Sowińska")
        self.assertEqual(pl.ministry_of("sekretarz stanu w Ministerstwie Edukacji Narodowej Katarzyna "
                                        "Lubnauer", "Katarzyna Lubnauer"),
                         "Ministerstwo Edukacji Narodowej")
        self.assertEqual(pl.ministry_of("minister zdrowia Jan Nowak", "Jan Nowak"), "minister zdrowia")

    def test_body_parts(self):
        head, words = pl.body_parts(R19796)
        self.assertTrue(head["intAuthor"].startswith("Odpowiadający: sekretarz stanu"))
        self.assertIn("120 000", words)
        self.assertNotIn("Odpowiedź na interpelację nr", words)


class FetchTests(unittest.TestCase):
    def setUp(self):
        self.reader = pl.PolandReader(FakeClient(PAGES))

    def test_html_reply(self):
        a = self.reader.fetch({"key": "I 10/19796", "url": None})
        self.assertEqual(a.status, "answered")
        self.assertEqual(a.answered, "2026-10-07")
        self.assertEqual(a.ministry, "Ministerstwo Edukacji Narodowej")
        self.assertEqual(a.answered_by, "Katarzyna Lubnauer")
        self.assertEqual(a.asker, "Olga Ewa Semeniuk-Patkowska")
        self.assertEqual(a.asker_id, "412")
        self.assertIn("edukacja zdrowotna jest obowiązkowym", a.question_text)
        self.assertIn("120 000–130 000", a.answer_text)
        self.assertIn("reply:DYNHK3", a.refs)
        self.assertTrue(a.url.endswith("key=DYNHK3"))
        line = pq_answers.key_line(a.answer_text, ["edukacj* zdrowotn*"], "pl")
        self.assertIn("edukacji zdrowotnej", line)   # a sentence with the term, not the salutation

    def test_attachment_reply(self):
        orig = pq_scan.pdf_text
        pq_scan.pdf_text = lambda raw, lang, ocr_mod=None: (
            "ul. Wspólna 2/4\n00-926 Warszawa\nznak sprawy: DPI-XXIII.054.19.2025\nPan\n"
            "Szymon Hołownia\nSzanowny Panie Marszałku,\nodpowiadając na interpelacje ...", "text")
        try:
            a = self.reader.fetch({"key": "I 10/12000", "url": None})
        finally:
            pq_scan.pdf_text = orig
        self.assertEqual(a.status, "answered")
        self.assertTrue(a.answer_text.startswith("Szanowny Panie Marszałku"))
        self.assertEqual(a.ministry, "Ministerstwo Funduszy i Polityki Regionalnej")

    def test_unreadable_attachment_is_a_gap(self):
        orig = pq_scan.pdf_text

        def boom(raw, lang, ocr_mod=None):
            raise pq_scan.Unreadable("scanned PDF with no text layer")
        pq_scan.pdf_text = boom
        try:
            a = self.reader.fetch({"key": "I 10/12000", "url": None})
        finally:
            pq_scan.pdf_text = orig
        self.assertEqual(a.status, "unreadable")
        self.assertIn("scanned PDF", a.gap)

    def test_delay_notice_is_not_an_answer(self):
        a = self.reader.fetch({"key": "I 10/20051", "url": None})
        self.assertEqual(a.status, "unanswered")
        self.assertIsNone(a.due)
        self.assertIn("delay notice 2026-10-08", a.refs)

    def test_unanswered_due_21_days_after_sending(self):
        a = self.reader.fetch({"key": "I 10/20130", "url": None})
        self.assertEqual(a.status, "unanswered")
        self.assertEqual(a.due, "2026-10-29")
        self.assertEqual(a.asker_id, "5")


class KeyLineTests(unittest.TestCase):
    def test_the_replys_restating_opener_is_not_the_key_line(self):
        """I 10/19650 (22 October 2026): the line was the opener that names
        the interpellation and its askers."""
        t = ("Szanowny Panie Marszałku! Odpowiadając na interpelację nr 19650 Poseł Alicji "
             "Łepkowskiej-Gołaś i grupy Posłów, w sprawie leczenia, uprzejmie informuję. "
             "Ministerstwo Zdrowia nie planuje zmian w wykazie leków refundowanych w tym zakresie.")
        self.assertTrue(pq_answers.key_line(t, [], "pl").startswith("Ministerstwo Zdrowia nie planuje"))


class BodyNotYetPublishedTests(unittest.TestCase):
    """I 10/20480 on 21 October 2026: listed by the API, no reply, /body a
    404 (published a day or two later)."""

    REC = {"num": 20480, "receiptDate": "2026-10-19", "term": 10, "title": "Interpelacja w sprawie z",
           "from": ["182", "196"], "to": ["minister zdrowia"], "links": [], "replies": []}

    class Client(FakeClient):
        def get_text(self, url, feed, slug, timeout=None):
            if url.endswith("/body"):
                from src.http import FetchError
                raise FetchError(url, feed, slug, 1, Exception("HTTP Error 404: Not Found"))
            return super().get_text(url, feed, slug, timeout)

    def test_no_reply_and_no_body_is_unanswered(self):
        reader = pl.PolandReader(self.Client({API + "20480": self.REC}))
        a = reader.fetch({"key": "I 10/20480", "url": None})
        self.assertEqual(a.status, "unanswered")
        self.assertIsNone(a.question_text)
        self.assertEqual(a.asker_id, "182")
        self.assertEqual(a.due, "2026-11-09")
        self.assertIn("question text not published yet", a.refs)

    def test_a_reply_with_no_body_is_still_a_gap(self):
        rec = dict(self.REC, replies=[{"key": "ABC", "from": "minister zdrowia - X Y", "links": [],
                                       "onlyAttachment": False, "prolongation": False,
                                       "receiptDate": "2026-10-20"}])
        reader = pl.PolandReader(self.Client({API + "20480": rec}))
        with self.assertRaises(Exception):
            reader.fetch({"key": "I 10/20480", "url": None})


class CandidateTests(unittest.TestCase):
    def test_on_ground_only(self):
        conn = db.init_db(db.connect(":memory:"))
        # Area 11 alone is hidden ground (src/latam.areas_of): not read.
        for qid, areas in (("I 10/1", "[6]"), ("I 10/2", "[]"), ("Z 10/3", "[5]"), ("Z 10/4", "[11]")):
            conn.execute("INSERT INTO pl_questions (question_id, kind, date, title, areas) "
                         "VALUES (?,?,?,?,?)", (qid, "interpellation", "2026-10-01", "t", areas))
        keys = sorted(r["key"] for r in pl.PolandReader(None).candidates(conn))
        self.assertEqual(keys, ["I 10/1", "Z 10/3"])


if __name__ == "__main__":
    unittest.main()
