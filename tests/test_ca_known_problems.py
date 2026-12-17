"""Chris's Canada "Known problems" list (17 December 2026): the Senate's
sitting calendar, senators' display names, a provincial bill's own tagging on
the countdown, the Home's questions with no answer yet and the vote brief's
chamber. Fixtures: tests/fixtures/ca/ (sencanada.ca read 17 December 2026).
No network."""

import datetime
import gzip
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import ca_senate_calendar as scal  # noqa: E402
from src import ca_store, db  # noqa: E402
from src import country_sittings_page as csp  # noqa: E402
from src import country_vote_brief as cvb  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "ca")
PDF = os.path.join(FIX, "senate-calendar-2027.pdf")


def have_poppler():
    return shutil.which("pdftotext") and shutil.which("pdftoppm")


class SenateCalendar(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.conn = ca_store.ensure_schema(db.init_db(db.connect(os.path.join(self.tmp, "s.db"))))

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_pdf_links_from_the_calendar_page(self):
        with gzip.open(os.path.join(FIX, "senate-calendar-page-2026-12-17.html.gz"), "rt", encoding="utf-8") as fh:
            links = scal.pdf_links(fh.read())
        self.assertTrue(links[2027].endswith("/2027-senate-sitting-calendar.pdf"))
        self.assertTrue(links[2026].startswith("https://sencanada.ca/media/"))

    @unittest.skipUnless(have_poppler(), "poppler not installed")
    def test_fixed_and_possible_days(self):
        days = scal.parse_pdf(PDF, 2027)
        fixed = sorted(d for d, k in days.items() if k == "fixed")
        possible = sorted(d for d, k in days.items() if k == "possible")
        self.assertEqual((len(fixed), len(possible)), (80, 51))
        self.assertEqual(fixed[0], "2027-01-26")
        self.assertEqual(days["2027-06-04"], "possible")
        self.assertEqual(days["2027-06-08"], "fixed")
        self.assertNotIn("2027-07-06", days)              # summer: unshaded

    @unittest.skipUnless(have_poppler(), "poppler not installed")
    def test_the_sitting_page_draws_the_senate_ahead(self):
        scal.store(self.conn, 2027, scal.parse_pdf(PDF, 2027), "2026-12-17T20:00:00+00:00")
        data = csp.calendar_data(self.conn, "ca", datetime.date(2026, 12, 17))
        senate = next(x for x in data["legs"] if x["k"] == "Senate")
        self.assertEqual((senate["pattern"], senate["until"]), ([1, 2, 3, 4, 5], "2027-12-23"))
        self.assertTrue(senate["senate"])
        recess = [r for r in data["rows"] if r[0] == "Senate" and r[1] == "recess"]
        self.assertIn(["Senate", "recess", "2027-07-01", "2027-09-20"][:2], [r[:2] for r in recess])
        self.assertIn("The Senate's calendar.", csp._foot(data))


class SenatorNames(unittest.TestCase):
    def test_display_name_column(self):
        tmp = tempfile.mkdtemp()
        try:
            conn = ca_store.ensure_schema(db.init_db(db.connect(os.path.join(tmp, "s.db"))))
            conn.execute("INSERT INTO ca_senators (person_id, name, first_seen, last_seen) "
                         "VALUES ('senator-1', 'Simons, Paula', '2026-12-17', '2026-12-17')")
            ca_store.add_columns(conn)
            self.assertEqual(tuple(conn.execute("SELECT name, display_name FROM ca_senators").fetchone()),
                             ("Simons, Paula", "Paula Simons"))
            conn.close()
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class ItemCorrections(unittest.TestCase):
    def test_a_reviewed_item_loses_its_wrong_area(self):
        tmp = tempfile.mkdtemp()
        try:
            conn = ca_store.ensure_schema(db.init_db(db.connect(os.path.join(tmp, "s.db"))))
            conn.execute("INSERT INTO ca_petitions (petition_id, areas, tier, first_seen, last_seen) "
                         "VALUES ('e-7340', '[2]', 2, '2026-12-17', '2026-12-17')")
            ids = {(c["table"], c["id"]) for c in ca_store.item_corrections()}
            self.assertIn(("ca_petitions", "e-7340"), ids)
            self.assertIn(("ca_questions", "45-1/q-1571"), ids)
            self.assertEqual(ca_store.correct_item_areas(conn), 1)
            self.assertEqual(tuple(conn.execute("SELECT areas, tier FROM ca_petitions").fetchone()), ("[]", None))
            self.assertEqual(ca_store.correct_item_areas(conn), 0)       # idempotent
            conn.close()
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class HomeQuestions(unittest.TestCase):
    def test_the_empty_card_counts_questions_asked(self):
        from src import country_home as ch
        got = ch.gap_lines("ca", {"ministers": (None, "no answered question on our ground stored in the last 21 days; asked: 14")})
        self.assertEqual(got["ministers"], "14 questions to the government on our issues in the last three weeks, "
                                           "none answered yet; they are on the Questions page.")
        got = ch.gap_lines("ca", {"ministers": (None, "no store")})
        self.assertTrue(got["ministers"].startswith("No question"))


class VoteBriefChamber(unittest.TestCase):
    def test_a_commons_only_brief_names_the_commons(self):
        self.assertEqual(cvb.chamber("ca", [{"chamber": "House of Commons"}]), "House of Commons")
        self.assertEqual(cvb.chamber("ca", [{"chamber": "House of Commons"}, {"chamber": "Senate"}]),
                         "House of Commons and Senate")
        self.assertEqual(cvb.chamber("ca"), "House of Commons and Senate")


if __name__ == "__main__":
    unittest.main()
