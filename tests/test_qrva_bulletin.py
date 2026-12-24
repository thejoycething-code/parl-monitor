"""Belgium: written questions and answers from the Chamber's printed bulletins (src/qrva_bulletin.py)."""

import gzip
import os
import sys
import unittest
from urllib.error import HTTPError

from src.http import FetchError
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import pq_answers_be as be, qrva_bulletin as qb  # noqa: E402

with gzip.open(os.path.join(ROOT, "tests", "fixtures", "be", "qrva_bulletin_53_151_pages.xml.gz"), "rt",
               encoding="utf-8") as fh:
    PAGES = fh.read()                      # QRVA 53 151 (10 March 2014), pages 64-65 and 97-98
with gzip.open(os.path.join(ROOT, "tests", "fixtures", "be", "qrva_bulletin_54_125_pages.xml.gz"), "rt",
               encoding="utf-8") as fh:
    PAGES_54 = fh.read()                   # QRVA 54 125 (2017): the asker's language printed left
REJECTED = (b"<html><head><title>Request Rejected</title></head><body>The requested URL was rejected. "
            b"Please consult with your administrator.</body></html>")
URL = ("https://www.lachambre.be/kvvcr/showpage.cfm?section=qrva&language=nl&cfm=qrvaXml.cfm?legislat=53"
       "&dossierID=53-B151-{0}.xml")


class BulletinTests(unittest.TestCase):
    def setUp(self):
        self.cols = qb.columns(PAGES)

    def test_where(self):
        self.assertEqual(qb.where("53-B151-0670-1251-2013201416282"), (53, 151, "2013201416282"))
        self.assertIsNone(qb.where("54--7-3118-2018201926114"))

    def test_an_answered_question(self):
        got = qb.find(self.cols, "2013201416344", "nl")
        self.assertTrue(got["answered"])
        self.assertEqual(got["answered_on"], "2014-03-07")
        self.assertTrue(got["question"].startswith("Vraag nr. 127 van de heer volksvertegenwoordiger Theo Francken"))
        self.assertTrue(got["answer"].endswith("te bewaren.\"."))                       # the next minister's heading cut
        self.assertTrue(got["minister"].startswith("Antwoord van de eerste minister van 07 maart 2014"))
        fr = qb.find(self.cols, "2013201416344", "fr")
        self.assertTrue(fr["answer"].endswith("colloque singulier.\"."))

    def test_a_late_question(self):
        got = qb.find(self.cols, "2013201416282", "nl")
        self.assertFalse(got["answered"])
        self.assertIn("De handel in organen.", got["question"])
        self.assertNotIn("ZITTINGSPERIODE", got["question"])                              # running heads left out
        self.assertIsNone(qb.find(self.cols, "2013201499999", "nl"))


    def test_the_askers_language_stands_left_in_the_54th(self):
        cols = qb.columns(PAGES_54)
        nl, fr = qb.find(cols, "2016201716728", "nl"), qb.find(cols, "2016201716728", "fr")
        self.assertTrue(nl["question"].startswith("Vraag nr. 1188 van mevrouw de volksvertegenwoordiger Els Van Hoof"))
        self.assertTrue(fr["question"].startswith("Question n° 1188 de madame la députée Els Van Hoof"))
        self.assertFalse(nl["answered"])


    def test_one_question_to_two_ministers(self):
        cols = {"left": ["DO 2013201415941", "Question n° 1341 de monsieur le député Theo Francken",
                         "du 09 janvier 2014 (N.) à la ministre de l'Intérieur:", "Les étrangers."],
                "right": ["DO 2013201415941", "Vraag nr. 1341 van de heer volksvertegenwoordiger",
                          "Theo Francken van 09 januari 2014 (N.) aan de minister van Binnenlandse Zaken:",
                          "De vreemdelingen.", "Antwoord van de minister van Binnenlandse Zaken van 3 maart 2014, op de",
                          "vraag nr. 1341 van 09 januari 2014:", "Het antwoord."]}
        self.assertIsNone(qb.find(cols, "2013201415941", None, "1220"))             # Justice's number: not this block
        got = qb.find(cols, "2013201415941", None, "1341")
        self.assertEqual((got["language"], got["answered"], got["answered_on"], got["answer"]),
                         ("nl", True, "2014-03-03", "Het antwoord."))


    def test_a_page_with_no_bulletin_starts_near_its_neighbours(self):
        self.assertEqual(qb.where("54-Bxxx-0863-1328-2018201927001"), (54, None, "2018201927001"))
        anchors = [(54, "2018-10-23", 176), (54, "2018-11-30", 181), (53, "2018-11-30", 161)]
        self.assertEqual(qb.estimate(anchors, 54, "2018-12-05"), 178)
        self.assertIsNone(qb.estimate(anchors, 54, "2010-01-01"))


class ReaderTests(unittest.TestCase):
    def reader(self, bulletins, flaky=()):
        asked = []

        class Client:
            def get_bytes(self, url, feed, slug, archive=True, headers=None, timeout=None):
                asked.append(url)
                if "showpage.cfm" in url:
                    return REJECTED
                if url in flaky:
                    raise RuntimeError("timed out")
                if url in bulletins:
                    return b"%PDF-1.5 " + url.encode()
                raise FetchError(url, feed, slug, 1, HTTPError(url, 404, "Not Found", {}, None))
        return be.BelgiumReader(Client()), asked

    def test_a_rejected_page_is_read_from_the_bulletin(self):
        reader, asked = self.reader({qb.PDF.format(53, 151)})
        with mock.patch.object(qb, "boxes", return_value=PAGES):
            a = reader.fetch({"key": "53-0665-0127", "url": URL.format("0665-0127-2013201416344")})
        self.assertEqual((a.status, a.answered, a.language), ("answered", "2014-03-07", "nl"))
        self.assertEqual(a.url, "https://www.lachambre.be/QRVA/pdf/53/53K0151.pdf")
        self.assertIn("B151", a.refs)
        self.assertEqual(asked[-1], qb.PDF.format(53, 151))                               # found in the first

    def test_a_question_never_answered_in_the_bulletins(self):
        reader, asked = self.reader({qb.PDF.format(53, 151), qb.PDF.format(53, 152)})
        with mock.patch.object(qb, "boxes", return_value=PAGES):
            a = reader.fetch({"key": "53-0670-1251", "url": URL.format("0670-1251-2013201416282")})
        self.assertEqual(a.status, "unanswered")
        self.assertIn("De handel in organen.", a.question_text)
        self.assertEqual([u for u in asked if "QRVA" in u][-2:],
                         [qb.PDF.format(53, 153), qb.PDF.format(53, 154)])                # two missing: the end

    def test_a_failed_fetch_is_neither_the_end_nor_cached(self):
        b151, b152 = qb.PDF.format(53, 151), qb.PDF.format(53, 152)
        reader, asked = self.reader({b151}, flaky={b151})
        with mock.patch.object(qb, "boxes", return_value=PAGES):
            a = reader.fetch({"key": "53-0665-0127", "url": URL.format("0665-0127-2013201416344")})
            self.assertEqual(a.status, "unreadable")
            self.assertIn("B151", a.reason)
            flaky_free, _ = self.reader({b151})
            reader.client = flaky_free.client
            again = reader.fetch({"key": "53-0665-0127", "url": URL.format("0665-0127-2013201416344")})
        self.assertEqual(again.status, "answered")

    def test_bulletins_are_fetched_once(self):
        reader, asked = self.reader({qb.PDF.format(53, 151)})
        with mock.patch.object(qb, "boxes", return_value=PAGES):
            reader.fetch({"key": "53-0665-0127", "url": URL.format("0665-0127-2013201416344")})
            reader.fetch({"key": "53-0665-0127", "url": URL.format("0665-0127-2013201416344")})
        self.assertEqual(sum(u == qb.PDF.format(53, 151) for u in asked), 1)


if __name__ == "__main__":
    unittest.main()
