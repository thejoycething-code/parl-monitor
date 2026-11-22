"""The European Parliament's reader for src/pq_answers.py (src/pq_answers_eu.py). No network."""

import io
import os
import sys
import unittest
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, pq_answers, pq_answers_eu as eu  # noqa: E402

DIST = "distribution/reds_iMaQp/E-10-2026-002605/E-10-2026-002605_en.docx"
ADIST = "distribution/reds_iMaQp_Asw/E-10-2026-002605-ASW/E-10-2026-002605-ASW_en.docx"


def expr(path, alt=None):
    e = {"is_embodied_by": [{"is_exemplified_by": path}], "title": {"en": "x"}}
    if alt:
        e["title_alternative"] = {"en": alt}
    return e


# Abridged from api/v2/parliamentary-questions/E-10-2026-002605, 19 October 2026.
RECORD = {"data": [{
    "identifier": "E-10-2026-002605", "document_date": "2026-06-24",
    "is_realized_by": [expr(DIST, "Question for written answer E-002605/2026 - to the Commission "
                                  "- Rule 144 - Dan-Ştefan Motreanu (PPE)")],
    "creator": ["person/197647"],
    "workHadParticipation": [
        {"had_participant_organization": ["org/COM"], "participation_role": "def/ep-roles/ADDRESSEE"},
        {"had_participant_person": ["person/197647"], "participation_role": "def/ep-roles/AUTHOR"}],
    "inverse_answers_to": [{"identifier": "E-10-2026-002605-ASW", "document_date": "2026-08-31",
                            "is_realized_by": [expr(ADIST)]}]}]}


def docx(paras):
    xml = "<w:document><w:body>{0}</w:body></w:document>".format(
        "".join("<w:p><w:r><w:t>{0}</w:t></w:r></w:p>".format(p) for p in paras))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml", xml)
    return buf.getvalue()


QUESTION = docx(["Question for written answer E-002605/2026", "to the Commission", "Rule 144",
                 "Dan-Ştefan Motreanu (PPE)",
                 "Subject: Extension of the Prüm II Regulation to non-EU countries",
                 "The regulation provides a framework for the automated exchange of biometric data.",
                 "What measures is the Commission exploring to ensure adequate protection?",
                 "Submitted: 24.6.2026"])
ANSWER = docx(["EN", "E-002605/2026", "Answer given by Mr Brunner",
               "on behalf of the European Commission", "(31.8.2026)",
               "The so-called Prüm International initiative aims at strengthening information "
               "exchange for law enforcement purposes with key trusted non-EU countries.",
               "Directive (EU) 2016/680 applies to exchange of data between competent authorities."])


class FakeClient:
    def __init__(self, record, files):
        self.record, self.files, self.calls = record, files, []

    def get_json(self, url, feed, slug, timeout=None, archive=True):
        self.calls.append(url)
        return self.record

    def get_bytes(self, url, feed, slug, timeout=None, archive=True, **kw):
        self.calls.append(url)
        return self.files[url.rsplit("/", 1)[-1]]


class ReaderTests(unittest.TestCase):
    def files(self):
        return {DIST.rsplit("/", 1)[-1]: QUESTION, ADIST.rsplit("/", 1)[-1]: ANSWER}

    def test_answered(self):
        a = eu.make_reader(FakeClient(RECORD, self.files())).fetch({"key": "E-10-2026-002605"})
        self.assertEqual(a.status, "answered")
        self.assertEqual(a.answered, "2026-08-31")
        self.assertEqual((a.answered_by, a.ministry), ("Mr Brunner", "European Commission"))
        self.assertTrue(a.question_text.startswith("Subject: Extension"))
        self.assertNotIn("Submitted", a.question_text)
        self.assertTrue(a.answer_text.startswith("The so-called Prüm"))
        self.assertEqual((a.asker, a.asker_id), ("Dan-Ştefan Motreanu (PPE)", "197647"))
        self.assertEqual(a.refs, ["E-10-2026-002605", "E-10-2026-002605-ASW"])

    def test_unanswered(self):
        rec = {"data": [dict(RECORD["data"][0], inverse_answers_to=None)]}
        a = eu.make_reader(FakeClient(rec, self.files())).fetch({"key": "E-10-2026-002605"})
        self.assertEqual((a.status, a.answer_text), ("unanswered", None))

    def test_unreadable(self):
        r = eu.make_reader(FakeClient({"data": []}, {}))
        self.assertEqual(r.fetch({"key": "E-10-2026-002605"}).status, "unreadable")
        self.assertEqual(r.fetch({"key": "nonsense"}).status, "unreadable")

    def test_a_list_of_roles_is_read_like_one(self):
        # Some 2023 records give participation_role as a list (E-9-2023-003157).
        rec = {"workHadParticipation": [
            {"participation_role": ["def/ep-roles/AUTHOR"], "had_participant_person": ["person/197400"]},
            {"participation_role": ["def/ep-roles/X", "def/ep-roles/ADDRESSEE"],
             "had_participant_organization": ["org/COM"]}]}
        self.assertEqual(eu.author_id(rec), "197400")
        self.assertIsNotNone(eu.addressee(rec))

    def test_many_authors_are_capped(self):
        rec = {"is_realized_by": [{"title_alternative": {"en": "Q - Rule 144 - A (S&D), B (Renew), "
                                                               "C (PPE), D (ECR), E (PfE)"}}]}
        self.assertEqual(eu.askers(rec), "A (S&D), B (Renew), C (PPE) and 2 others")

    def test_candidates_and_process(self):
        conn = db.init_db(db.connect(":memory:"))
        for ident, areas in (("E-10-2026-002605", "[5]"), ("E-10-2026-002606", "[]")):
            conn.execute("INSERT INTO eu_pqs (identifier, date, title, asker, areas, first_seen, "
                         "last_seen) VALUES (?,?,?,?,?,?,?)",
                         (ident, "2026-06-24", "t", "197647", areas, "x", "x"))
        conn.execute("INSERT INTO eu_meps (person_id, name, first_seen, last_seen) VALUES "
                     "('197647', 'Dan-Ştefan Motreanu', 'x', 'x')")
        r = eu.make_reader(FakeClient(RECORD, self.files()))
        rows = r.candidates(conn)
        self.assertEqual([x["key"] for x in rows], ["E-10-2026-002605"])
        taxes, wl, mask = r.taxonomy()
        o = pq_answers.process(conn, r, rows[0], r.fetch(rows[0]), taxes, wl, mask)
        self.assertEqual((o.status, o.asker_linked), ("answered", 1))
        self.assertTrue(o.key_line)


if __name__ == "__main__":
    unittest.main()
