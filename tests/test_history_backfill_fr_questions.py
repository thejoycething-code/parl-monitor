"""France's written questions from earlier legislatures (23 October 2026:
Chris, "backfill everyone back to 2010"). No network: built zips."""

import io
import json
import os
import sys
import unittest
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import fr_chamber as fc  # noqa: E402
from src import pq_answers_fr as ans  # noqa: E402


def q(num, code="QE", date="14/01/2015", answered="02/03/2015"):
    return {"uid": "QANR5L14{0}{1}".format(code, num), "type": code,
            "identifiant": {"numero": str(num)},
            "indexationAN": {"rubrique": "famille", "analyses": {"analyse": "IVG"}},
            "textesQuestion": {"texteQuestion": {"infoJO": {"dateJO": date}, "texte": "M. X interroge"}},
            "textesReponse": {"texteReponse": {"infoJO": {"dateJO": answered}, "texte": "Réponse."}}}


def zip_of(files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for n, obj in files.items():
            z.writestr(n, json.dumps(obj))
    buf.seek(0)
    return buf


class FranceQuestionsTests(unittest.TestCase):
    def test_urls_and_keys(self):
        self.assertTrue(ans.dump_url(15, "QE").endswith(
            "/15/questions/questions_ecrites/Questions_ecrites_XV.json.zip"))
        self.assertTrue(ans.dump_url(16, "QG").endswith(
            "/16/questions/questions_gouvernement/Questions_gouvernement.json.zip"))
        self.assertEqual(ans.KEY.match("QE 15/123").groups(), ("QE", "15", "123"))
        self.assertEqual(ans.KEY.match("QE 123").groups(), ("QE", None, "123"))

    def test_an_earlier_legislatures_question_is_keyed_and_dated(self):
        got = fc.parse_question(q(7), "written", 14)
        self.assertEqual((got["question_id"], got["date"], got["answered"]),
                         ("QE 14/7", "2015-01-14", "2015-03-02"))
        self.assertIn("/q14/14-7QE.htm", got["url"])
        self.assertEqual(fc.parse_question(q(7), "written")["question_id"], "QE 7")

    def test_the_15th_legislatures_analyse_ana_subject_is_read(self):
        # The XV dump spells the subject {"ANALYSE": {"ANA": ...}} (15 December 2026):
        # without it 45,000 questions were classified on the one-word rubrique.
        item = q(9, date="14/01/2019", answered="02/03/2019")
        item["indexationAN"] = {"rubrique": "famille", "teteAnalyse": None,
                                "ANALYSE": {"ANA": "Situation des centres d'IVG"}}
        got = fc.parse_question(item, "written", 15)
        self.assertIn("Situation des centres d'IVG", got["title"])

    def test_single_file_export_and_reader(self):
        export = zip_of({"Questions_ecrites_XIV.json": {"export": {"questionsEcrites": {
            "question": [q(7), q(8)]}}}})
        self.assertEqual([r["identifiant"]["numero"] for r in
                          ans.dump_records(zipfile.ZipFile(export))], ["7", "8"])
        export.seek(0)
        blob = export.read()

        class Client:
            urls = []

            def get_bytes(self, url, *a, **k):
                self.urls.append(url)
                return blob
        c = Client()
        reader = ans.make_reader(c)
        got = reader.fetch({"key": "QE 14/8", "url": None, "date": "2015-01-14", "title": ""})
        self.assertEqual((got.status, got.answered), ("answered", "2015-03-02"))
        self.assertIn("Questions_ecrites_XIV", c.urls[0])
        reader.fetch({"key": "QE 14/7", "url": None, "date": "2015-01-14", "title": ""})
        self.assertEqual(len(c.urls), 1)                    # one download, one index

    def test_the_dumps_are_read_in_parts_where_the_client_can(self):
        blob = zip_of({"Questions_ecrites_XIV.json": {"export": {"questionsEcrites": {
            "question": [q(7)]}}}}).read()

        class Client:
            def __init__(self):
                self.parts, self.whole = [], []

            def get_bytes_in_parts(self, url, *a, **k):
                self.parts.append(url)
                return blob

            def get_bytes(self, url, *a, **k):
                self.whole.append(url)
                return blob
        c = Client()
        got = ans.make_reader(c).fetch({"key": "QE 14/7", "url": None, "date": "2015-01-14", "title": ""})
        self.assertEqual(got.status, "answered")
        self.assertEqual((len(c.parts), c.whole), (1, []))

        class Run:
            client, since, until, today, questions, taxes = c, "2012-06-20", "2017-06-20", "2026-12-09", [], []
            reads = []

            def out_of_time(self, *a):
                return False

            def gap(self, msg):
                raise AssertionError(msg)

            def read(self, *a):
                self.reads.append(a)

            def log(self, *a):
                pass

            def question(self, *a):
                pass
        c.parts.clear()
        fc.past_questions(Run(), 14)
        self.assertEqual(len(c.parts), 2)                   # QE and QG, both in parts
        self.assertEqual(c.whole, [])


if __name__ == "__main__":
    unittest.main()
