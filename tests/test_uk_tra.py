"""Teacher misconduct panel outcomes (tools/uk_tra.py), 22 December 2026."""

import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import uk_tra as tra  # noqa: E402
from src import courts_page, db  # noqa: E402

FILLER = "The panel considered the evidence of the school's records and the witness statements. " * 30
LISTING = {"total": 2, "results": [
    {"title": "Teacher misconduct panel outcome: Mr Joshua Sutcliffe",
     "link": "/government/publications/teacher-misconduct-panel-outcome-mr-joshua-sutcliffe",
     "public_timestamp": "2023-05-24T23:00:00Z"},
    {"title": "Teacher misconduct panel outcome: Ms X", "link": "", "public_timestamp": "2023-05-01T23:00:00Z"}]}
CONTENT = {"details": {
    "body": "<p>Teacher\u2019s date of birth: 05 June 1990</p>\n<p>Outcome type: prohibition order</p>",
    "attachments": [{"url": "https://assets.publishing.service.gov.uk/media/x/notice.html", "content_type": "text/html"},
                    {"url": "https://assets.publishing.service.gov.uk/media/y/decision.pdf",
                     "content_type": "application/pdf"}]}}


class TraTests(unittest.TestCase):
    def test_listing(self):
        url = tra.search_url(200)
        self.assertIn("filter_organisations=teaching-regulation-agency", url)
        self.assertIn("filter_content_store_document_type=decision", url)
        self.assertIn("order=-public_timestamp", url)
        rows, total = tra.parse_listing(json.dumps(LISTING))
        self.assertEqual(total, 2)
        self.assertEqual(rows, [("/government/publications/teacher-misconduct-panel-outcome-mr-joshua-sutcliffe",
                                 "Teacher misconduct panel outcome: Mr Joshua Sutcliffe", "2023-05-24")])

    def test_outcome_page_and_title(self):
        pdf, outcome = tra.outcome_page(json.dumps(CONTENT))
        self.assertEqual(pdf, "https://assets.publishing.service.gov.uk/media/y/decision.pdf")
        self.assertEqual(outcome, "prohibition order")
        self.assertEqual(tra.title_of("Teacher misconduct panel outcome: Mr Joshua Sutcliffe", outcome),
                         "Mr Joshua Sutcliffe: teacher misconduct panel (prohibition order)")
        self.assertEqual(tra.outcome_page("{}"), (None, None))

    def test_store_and_page(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        link = LISTING["results"][0]["link"]
        text = ("Mr Sutcliffe said his Christian beliefs meant he could not use the pupil's preferred pronouns. "
                + FILLER + "He described his Christian beliefs about gender identity to the pupils. " + FILLER)
        self.assertTrue(tra.store(conn, link, "Mr Joshua Sutcliffe: teacher misconduct panel", "2023-05-24",
                                  text, "2026-12-22T05:00:00"))
        self.assertFalse(tra.store(conn, "/government/publications/other", "Ms X: teacher misconduct panel",
                                   "2023-05-01", "Theft of school funds. " + FILLER, "2026-12-22T05:00:00"))
        self.assertEqual(len(tra.held(conn)), 2)
        rows = courts_page.stored_rulings(conn)
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["c"], rows[0]["ul"]), ("trib", "Read the outcome on GOV.UK"))
        self.assertEqual(rows[0]["u"], "https://www.gov.uk" + link)
        # nothing personal beyond the name and the outcome
        row = conn.execute("SELECT title, ncn, excerpt FROM uk_court_rulings WHERE key=?", ("tra:" + link,)).fetchone()
        self.assertNotIn("1990", " ".join(str(x) for x in row))

    def test_a_teachers_own_misconduct_is_not_our_ground(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        text = ("Mr Z admitted visiting a brothel while on a school trip. " + FILLER +
                "He hit a pupil and claimed reasonable chastisement; he had visited a brothel again. " + FILLER)
        self.assertFalse(tra.store(conn, "/government/publications/z", "Mr Z: teacher misconduct panel",
                                   "2024-01-06", text, "2026-12-22T08:00:00"))

    def test_a_teacher_charged_over_views_is_marked_but_stays_off_the_courts_page(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        charge = "Allegations. It was alleged that Ms V posted comments about 'trans kids' online. Summary of evidence. "
        self.assertFalse(tra.store(conn, "/government/publications/v", "Ms V: teacher misconduct panel",
                                   "2026-01-06", charge + FILLER, "2026-12-26T12:00:00"))
        self.assertIn("Hamas", tra.charged_over_views(
            "Allegations The panel considered the allegation set out in the notice of hearing. You posted in praise of Hamas. Summary of evidence"))
        # the same words outside the charges mark nothing
        tra.store(conn, "/government/publications/w", "Mr W: teacher misconduct panel", "2026-01-06",
                  "It was alleged that Mr W took money. Summary of evidence. A witness spoke of trans kids. " + FILLER,
                  "2026-12-26T12:00:00")
        from src import court_gate
        court_gate.regate_held(conn, "tra:", *tra._lists(), tra.DROP)
        rows = dict((k, (a, json.loads(t), e)) for k, a, t, e in conn.execute(
            "SELECT key, areas, matched_terms, excerpt FROM uk_court_rulings"))
        areas, terms, excerpt = rows["tra:/government/publications/v"]
        self.assertEqual((areas, terms), ("[]", [tra.CHARGED_LABEL]))
        self.assertIn("trans kids", excerpt)
        self.assertEqual(rows["tra:/government/publications/w"][:2], ("[]", []))
        self.assertEqual(courts_page.stored_rulings(conn), [])

    def test_religious_education_alone_is_not_our_ground(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        text = ("Mr Y was a teacher of religious education. " + FILLER +
                "He taught religious education at the school and took money from the trip fund. " + FILLER)
        self.assertFalse(tra.store(conn, "/government/publications/y", "Mr Y: teacher misconduct panel",
                                   "2026-01-06", text, "2026-12-22T05:00:00"))


if __name__ == "__main__":
    unittest.main()
