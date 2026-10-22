"""More of the House from openparliament.ca (tools/ca_openparliament.py parts 4-7):
bills, written questions, MP contacts and House committee meetings. No network.

22 October 2026: Chris, more of the House from openparliament.ca while the
House refuses us.

The fixtures in tests/fixtures/ca_openparliament/ follow api.openparliament.ca's
v1 shapes as read live on 22 October 2026 (/bills/, /bills/45-1/C-9/,
/politicians/<slug>/, /committees/, /committees/health/,
/committees/meetings/?date__gte=, /speeches/?document=/debates/2023/09/18/),
with names, numbers and words invented.
"""

import datetime
import importlib.util
import json
import os
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock
from urllib.parse import parse_qsl, urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import agenda, ca_store, db  # noqa: E402
from src.agendas import ca as ag_ca  # noqa: E402
from src.http import BREAKER_ENV, FetchError  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "ca_openparliament")
TODAY = "2026-10-22"


def _load():
    spec = importlib.util.spec_from_file_location(
        "ca_openparliament_more", os.path.join(ROOT, "tools", "ca_openparliament.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


op = _load()


def fixture(name):
    with open(os.path.join(FIX, name + ".json"), encoding="utf-8") as fh:
        return json.load(fh)


ROUTES = {
    ("/bills/", (("limit", "500"), ("session", "45-1"))): "bills-list",
    ("/bills/45-1/C-9/", ()): "bill-C-9",
    ("/bills/45-1/C-300/", ()): "bill-C-300",
    ("/bills/45-1/C-301/", ()): "bill-C-301",
    ("/politicians/cy-cole/", ()): "politician-cy-cole",
    ("/politicians/ana-ames/", ()): "politician-ana-ames",
    ("/committees/", (("limit", "100"),)): "committees",
    ("/committees/meetings/", (("date__gte", "2026-10-08"), ("limit", "500"))): "meetings",
    ("/committees/health/", ()): "committee-health",
    ("/committees/justice/", ()): "committee-justice",
}


class FakeClient:
    """Answers only api.openparliament.ca, from the fixtures; fails the test on
    any other host and on a missing version=v1."""

    def __init__(self, test):
        self.test, self.urls = test, []

    def get_json(self, url, feed, slug, archive=True):
        self.urls.append(url)
        parts = urlsplit(url)
        self.test.assertEqual(parts.netloc, "api.openparliament.ca", url)
        self.test.assertFalse(parts.path.startswith("/search"), url)
        query = dict(parse_qsl(parts.query))
        self.test.assertEqual(query.pop("version", None), "v1", url)
        key = (parts.path, tuple(sorted(query.items())))
        self.test.assertIn(key, ROUTES, url)
        return fixture(ROUTES[key])

    def paths(self):
        return [urlsplit(u).path for u in self.urls]


def store():
    conn = ca_store.ensure_schema(db.init_db(db.connect(":memory:")))
    conn.row_factory = None
    conn.executemany(
        "INSERT INTO ca_members (person_id, name, party, constituency, province, as_of, sitting) "
        "VALUES (?,?,?,?,?,?,?)",
        [("1001", "Ana Ames", "Conservative", "Edmonton—North", "Alberta", "2025-04-28", 1),
         ("1002", "Bea Bell", "Bloc Québécois", "Montmorency—Charlevoix", "Quebec", "2025-04-28", 0)])
    conn.executemany(
        "INSERT INTO ca_openparl_politicians (slug, person_id, name, party, memberships, how, read_at) "
        "VALUES (?,?,?,?,?,?,?)",
        [("ana-ames", "1001", "Ana Ames", "Conservative", "{}", "name+riding", TODAY),
         ("bea-bell", "1002", "Bea Bell", "Bloc Québécois", "{}", "name+riding", TODAY)])
    conn.execute("INSERT INTO ca_divisions (division_key, chamber, parliament, session, number, date, "
                 "positions_fetched) VALUES ('commons-45-1-178','commons',45,1,178,'2026-10-08',1)")
    # LEGISinfo's own rows, as tools/ca_rollcalls.py stored them before the refusal.
    conn.executemany(
        "INSERT INTO ca_bills (bill_key, parliament, session, number, long_title, short_title, status, "
        "is_government, bill_type, introduced_at, areas, tier, first_seen, last_seen) "
        "VALUES (?,45,1,?,?,?,?,?,?,?,?,1,'2025-09-20','2026-10-19')",
        [("45-1/C-9", "C-9", "An Act to amend the Criminal Code (hate propaganda)", "Combatting Hate Act",
          "At third reading in the Senate", 1, "House Government Bill", "2025-09-19", "[7, 8]"),
         ("45-1/C-50", "C-50", "An Act respecting fisheries licences", None,
          "At second reading in the House of Commons", 1, "House Government Bill", "2025-10-01", "[]")])
    conn.commit()
    return conn


class TriggerTests(unittest.TestCase):

    def test_bills_follow_legisinfos_host_alone(self):
        conn = store()
        db.record_gaps(conn, "ca-rollcalls", [
            "division list 45-1: fetch failed for ca-rollcalls/divisions-45-1: "
            "https://www.ourcommons.ca/members/en/votes/xml?parlSession=45-1 (HTTP Error 403: Forbidden)"],
            edition=TODAY)
        self.assertTrue(op.house_refused(conn, TODAY, *op.TRIGGERS["divisions"]))
        self.assertFalse(op.house_refused(conn, TODAY, *op.TRIGGERS["bills"]))
        db.record_gaps(conn, "ca-rollcalls", [
            "bills 45-1: fetch failed for ca-rollcalls/bills-45-1: "
            "https://www.parl.ca/legisinfo/en/bills/json?parlsession=45-1 (HTTP Error 403: Forbidden)"],
            edition=TODAY)
        self.assertTrue(op.house_refused(conn, TODAY, *op.TRIGGERS["bills"]))

    def test_a_closed_legisinfo_host_in_the_breaker_file_triggers_bills_only(self):
        conn = store()
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "breaker.json")
            with open(path, "w") as fh:
                json.dump({"www.parl.ca": {"reason": "refused 3 request(s) in a row (HTTP 403)"}}, fh)
            with mock.patch.dict(os.environ, {BREAKER_ENV: path}):
                self.assertTrue(op.house_refused(conn, TODAY, *op.TRIGGERS["bills"]))
                self.assertFalse(op.house_refused(conn, TODAY, *op.TRIGGERS["committees"]))

    def test_nothing_is_read_when_the_house_answered(self):
        conn = store()
        fake = FakeClient(self)
        self.assertEqual(op.run(conn, fake, TODAY, if_refused=True, log=lambda *_: None), 0)
        self.assertEqual(fake.urls, [])


class BillTests(unittest.TestCase):

    def setUp(self):
        self.conn = store()
        self.fake = FakeClient(self)
        self.report = op.pull_bills(self.conn, self.fake, TODAY, log=lambda *_: None)

    def bill(self, number):
        return self.conn.execute(
            "SELECT status, short_title, bill_type, is_government, sponsor, sponsor_person_id, "
            "introduced_at, source FROM ca_bills WHERE bill_key=?", ("45-1/" + number,)).fetchone()

    def test_a_stored_bill_on_our_ground_gains_its_status_in_legisinfos_words(self):
        # LEGISinfo's short title, type and introduction stand; the status is
        # the code's LEGISinfo words; the sponsor is the linked MP's PersonId.
        self.assertEqual(self.bill("C-9"), ("Royal assent received", "Combatting Hate Act",
                                            "House Government Bill", 1, "Ana Ames", "1001",
                                            "2025-09-19", "openparliament"))
        self.assertEqual(self.report["changed"],
                         [("C-9", "At third reading in the Senate", "Royal assent received")])

    def test_a_new_bill_is_added_classified_on_both_titles(self):
        row = self.bill("C-300")
        self.assertEqual(row, ("At second reading in the House of Commons", "Mental Illness Safeguards Act",
                               "Private Member’s Bill", 0, "Cy Cole", "999001", "2026-10-20",
                               "openparliament"))
        areas = json.loads(self.conn.execute("SELECT areas FROM ca_bills WHERE bill_key='45-1/C-300'")
                           .fetchone()[0])
        self.assertIn(2, areas)

    def test_an_unseen_status_code_keeps_openparliaments_own_words(self):
        self.assertEqual(self.bill("C-301")[0], "In committee (House)")

    def test_pro_forma_bills_are_never_stored(self):
        self.assertIsNone(self.bill("C-1"))
        self.assertNotIn("/bills/45-1/C-1/", self.fake.paths())

    def test_an_existing_bill_off_our_ground_is_not_read_in_detail(self):
        self.assertNotIn("/bills/45-1/C-50/", self.fake.paths())
        self.assertEqual(self.bill("C-50")[0], "At second reading in the House of Commons")
        self.assertIsNone(self.bill("C-50")[7])

    def test_a_listed_division_with_no_bill_gains_it(self):
        self.assertEqual(self.conn.execute("SELECT bill_number FROM ca_divisions WHERE "
                                           "division_key='commons-45-1-178'").fetchone()[0], "C-9")
        self.assertEqual(self.report["votes"], 1)

    def test_the_report(self):
        self.assertEqual((self.report["listed"], sorted(self.report["added"]), self.report["ours"]),
                         (5, ["C-300", "C-301"], 2))


class RecordGapTests(unittest.TestCase):

    def client(self, failing, cause):
        test = self

        class Failing(FakeClient):
            def get_json(self, url, feed, slug, archive=True):
                if urlsplit(url).path in failing:
                    self.urls.append(url)
                    raise FetchError(url, feed, slug, 1, cause)
                return FakeClient.get_json(self, url, feed, slug, archive)

        return Failing(test)

    def test_one_unreadable_bill_is_a_gap_and_the_rest_are_read(self):
        conn = store()
        fake = self.client({"/bills/45-1/C-300/"}, "HTTP Error 404: Not Found")
        r = op.pull_bills(conn, fake, TODAY, log=lambda *_: None)
        self.assertEqual((sorted(r["added"]), r["gaps"]), (["C-301"], 1))
        self.assertIn("/bills/45-1/C-9/", fake.paths())
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM gaps WHERE feed=?", (op.FEED,)).fetchone()[0], 1)

    def test_a_refusal_stops_the_part(self):
        conn = store()
        fake = self.client({"/bills/45-1/C-300/"}, "HTTP Error 429: Too Many Requests")
        r = op.pull_bills(conn, fake, TODAY, log=lambda *_: None)
        self.assertEqual((r["added"], r["gaps"]), ([], 1))
        self.assertNotIn("/bills/45-1/C-301/", fake.paths())
        self.assertNotIn("/bills/45-1/C-9/", fake.paths())

    def test_an_unreadable_committee_is_asked_once_a_run(self):
        conn = store()
        fake = self.client({"/committees/justice/"}, "HTTP Error 500: Server Error")
        r = op.pull_committees(conn, fake, TODAY, log=lambda *_: None)
        self.assertEqual((r["gaps"], r["unkeyed"]), (1, 2))
        self.assertEqual(fake.paths().count("/committees/justice/"), 1)


class WrittenQuestionTests(unittest.TestCase):

    def setUp(self):
        self.found = op.written_questions([op.statement(s)
                                           for s in fixture("speeches-order-paper")["objects"]])
        self.by = {(q["number"], q["section"]): q for q in self.found}

    def test_the_numbers_the_government_lists(self):
        listed = sorted(n for (n, k), q in self.by.items() if q["listed"])
        self.assertEqual(listed, [812, 813, 814, 815, 1600, 1601, 1602])
        self.assertEqual(op.numbers_in("Nos. 1525 to 1528, 1531 and 1691"),
                         [1525, 1526, 1527, 1528, 1531, 1691])

    def test_a_question_printed_with_its_answer(self):
        q = self.by[(1600, "answer")]
        self.assertEqual((q["asker"], q["slug"], q["answerer"]),
                         ("Ms. Ana Ames", "ana-ames", "Hon. Bo Brand (Minister of Health, Lib.)"))
        self.assertTrue(q["text"].startswith("With regard to medical assistance in dying"))
        self.assertEqual(q["answer"].split("\n"), [
            "Mr. Speaker, with regard to part (a), 412 assessors have completed the curriculum.",
            "With regard to part (b), the safeguards in the Criminal Code apply."])

    def test_a_return_tabled(self):
        q = self.by[(1602, "return")]
        self.assertTrue(q["returned"])
        self.assertIsNone(q["answer"])

    def test_other_sections_are_not_questions(self):
        self.assertFalse(any("point of order" in (q["text"] or "") for q in self.found))

    def test_stored_on_our_ground_only_with_provenance(self):
        conn = store()
        conn.row_factory = sqlite3.Row
        counts = op.store_written(conn, self.found, "44-1", "2023-09-18", TODAY, {"ana-ames": "1001"})
        self.assertEqual(counts, {"printed": 3, "ours": 2, "marked": 0})
        rows = {r["question_id"]: r for r in conn.execute("SELECT * FROM ca_questions")}
        self.assertEqual(sorted(rows), ["44-1/q-1600", "44-1/q-1602"])
        q = rows["44-1/q-1600"]
        self.assertEqual((q["asker"], q["answered"], q["source"], q["kind"]),
                         ("Ana Ames", "2023-09-18", "openparliament", "written"))
        self.assertEqual(q["url"], "https://openparliament.ca/debates/2023/9/18/ana-ames-1/")
        a = conn.execute("SELECT * FROM pq_answers WHERE cc='ca' AND question_key='44-1/q-1600'").fetchone()
        self.assertEqual((a["status"], a["answered"], a["asker_id"], a["reader_version"]),
                         ("answered", "2023-09-18", "1001", "openparliament-1"))
        self.assertIn("412 assessors", a["answer_text"])
        ret = conn.execute("SELECT answer_text, refs FROM pq_answers WHERE question_key='44-1/q-1602'").fetchone()
        self.assertEqual(ret["answer_text"], "Return tabled.")
        self.assertIn("Order for Return", json.loads(ret["refs"]))

    def test_a_number_alone_marks_our_stored_question_answered_and_nothing_else(self):
        conn = store()
        conn.row_factory = sqlite3.Row
        conn.execute("INSERT INTO ca_questions (question_id, kind, date, title, text, asker, url, areas, tier) "
                     "VALUES ('45-1/q-812','written','2026-09-01','With regard to MAID','With regard to "
                     "MAID: what?','Ana Ames','https://www.ourcommons.ca/written-questions/45-1/q-812','[2]',1)")
        conn.execute("INSERT INTO pq_answers (cc, question_key, status, due, fetched_at, checked_at, "
                     "reader_version) VALUES ('ca','45-1/q-812','unanswered','2026-10-16','2026-09-02',"
                     "'2026-10-14','1')")
        found = op.written_questions([{"h2": "Questions on the Order Paper", "h3": None, "label": "x",
                                       "text": "Mr. Speaker, the following questions will be answered "
                                               "today: Nos. 812 to 814.", "slug": None, "procedural": False}])
        self.assertEqual(op.store_written(conn, found, "45-1", "2026-10-21", TODAY),
                         {"printed": 0, "ours": 0, "marked": 1})
        q = conn.execute("SELECT date, text, answered, source FROM ca_questions WHERE "
                         "question_id='45-1/q-812'").fetchone()
        self.assertEqual(tuple(q), ("2026-09-01", "With regard to MAID: what?", "2026-10-21", None))
        a = conn.execute("SELECT status, answered, reader_version FROM pq_answers").fetchone()
        self.assertEqual(tuple(a), ("answered", "2026-10-21", "openparliament-1"))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM ca_questions").fetchone()[0], 1)

    def test_the_speeches_read_hand_their_statements_on(self):
        from tests.test_ca_openparliament import FakeClient as SpeechClient, store as speech_store
        conn = speech_store()
        seen = []
        with mock.patch.object(op, "store_written",
                               side_effect=lambda c, found, *a, **k: seen.append(found) or
                               {"printed": 0, "ours": 0, "marked": 0}):
            op.pull_speeches(conn, SpeechClient(self), TODAY, log=lambda *_: None)
        self.assertEqual(len(seen), 1)


class ContactTests(unittest.TestCase):

    def setUp(self):
        self.conn = store()

    def test_a_sitting_mps_office_details_and_house_page(self):
        fake = FakeClient(self)
        self.assertEqual(op.pull_contacts(self.conn, fake, TODAY, log=lambda *_: None), (1, 1, 1, 0))
        row = self.conn.execute("SELECT cc, source, member_key, member_ref, name, email, phone, fax, web "
                                "FROM mi_contacts").fetchall()
        self.assertEqual(row, [("ca", op.CONTACTS, "1001", "ana-ames", "Ana Ames", "ana.ames@parl.gc.ca",
                                "613-555-0101", None, "https://www.ourcommons.ca/members/en/ana-ames(1001)")])
        # Bea Bell is not sitting: never read.
        self.assertEqual(fake.paths(), ["/politicians/ana-ames/"])
        run = self.conn.execute("SELECT last_seen, full_ran, note FROM mi_runs WHERE cc='ca' AND source=?",
                                (op.CONTACTS,)).fetchone()
        self.assertEqual(run[:2], (TODAY, TODAY))
        # Never credited to openparliament.ca (22 October 2026: Chris, freely
        # available official information).
        self.assertNotIn("openparliament", run[2].lower())
        self.assertIn("office contact details", run[2])

    def test_read_at_most_weekly(self):
        op.pull_contacts(self.conn, FakeClient(self), TODAY, log=lambda *_: None)
        again = FakeClient(self)
        self.assertEqual(op.pull_contacts(self.conn, again, "2026-10-28", log=lambda *_: None), (0, 0, 0, 0))
        self.assertEqual(again.urls, [])
        later = FakeClient(self)
        self.assertEqual(op.pull_contacts(self.conn, later, "2026-10-29", log=lambda *_: None), (1, 1, 1, 0))
        self.assertEqual(self.conn.execute("SELECT COUNT(*), MAX(last_seen) FROM mi_contacts").fetchone(),
                         (1, "2026-10-29"))


class CommitteeTests(unittest.TestCase):

    def setUp(self):
        self.conn = store()
        self.fake = FakeClient(self)
        self.report = op.pull_committees(self.conn, self.fake, TODAY, log=lambda *_: None)

    def test_meetings_keyed_as_the_house_keys_them(self):
        rows = self.conn.execute("SELECT url, acronym, number, date, in_camera, has_evidence, meeting_key "
                                 "FROM ca_openparl_meetings ORDER BY date").fetchall()
        self.assertEqual(rows, [
            ("/committees/health/45-1/49/", "HESA", 49, "2026-10-08", 0, 1, "45-1-HESA-49"),
            ("/committees/justice/45-1/40/", "JUST", 40, "2026-10-22", 0, 0, "45-1-JUST-40"),
            ("/committees/justice/45-1/41/", "JUST", 41, "2026-10-27", 1, 0, "45-1-JUST-41"),
            ("/committees/health/45-1/50/", "HESA", 50, "2026-10-29", 0, 0, "45-1-HESA-50")])
        self.assertEqual((self.report["committees"], self.report["meetings"], self.report["ahead"],
                          self.report["acronyms"]), (3, 4, 3, 2))
        self.assertEqual(self.conn.execute("SELECT parent_slug FROM ca_openparl_committees WHERE "
                                           "slug='health-sap'").fetchone()[0], "health")

    def test_a_committees_acronyms_are_read_once(self):
        fake = FakeClient(self)
        op.pull_committees(self.conn, fake, TODAY, log=lambda *_: None)
        self.assertEqual(fake.paths(), ["/committees/", "/committees/meetings/"])

    def test_the_week_ahead_fills_from_them_only_when_the_house_refused(self):
        self.conn.execute("INSERT INTO ca_openparl_meetings (url, committee, acronym, session, number, date, "
                          "in_camera, read_at) VALUES ('/committees/health/45-1/51/','health','HESA','45-1',"
                          "51,'2026-10-30',0,'2026-10-01')")     # read three weeks ago: stale
        answered = agenda.fetched([], gaps=[])
        self.assertIs(ag_ca.fill_from_store(self.conn, TODAY, 14, answered, log=lambda *_: None), answered)
        refused = agenda.fetched([], gaps=["House committee meetings unreadable: refused; fetch failed"])
        got = ag_ca.fill_from_store(self.conn, TODAY, 14, refused, log=lambda *_: None)
        self.assertEqual([(p["item_id"], p["date"], p["title"], p["body"], p["status"], p["url"])
                          for p in got.points], [
            ("oparl-mtg-45-1-JUST-40", "2026-10-22", "Meeting 40", "House committee: Justice and Human Rights",
             None, "https://www.ourcommons.ca/DocumentViewer/en/45-1/JUST/meeting-40/notice"),
            ("oparl-mtg-45-1-JUST-41", "2026-10-27", "Meeting 41", "House committee: Justice and Human Rights",
             "In camera", "https://www.ourcommons.ca/DocumentViewer/en/45-1/JUST/meeting-41/notice"),
            ("oparl-mtg-45-1-HESA-50", "2026-10-29", "Meeting 50", "House committee: Health", None,
             "https://www.ourcommons.ca/DocumentViewer/en/45-1/HESA/meeting-50/notice")])
        self.assertIn(ca_store.OPENPARLIAMENT_CREDIT, got.note)
        self.assertEqual(got.gaps, refused.gaps)

    def test_the_agenda_marks_a_refusal_in_its_gap(self):
        class Refusing:
            def get_text(self, url, feed, slug, archive=True):
                if "ourcommons" in url:
                    raise FetchError(url, feed, slug, 1, "HTTP Error 403: Forbidden")
                raise FetchError(url, feed, slug, 1, "HTTP Error 500: Server Error")

        got = ag_ca.fetch(Refusing(), TODAY, 14, log=lambda *_: None)
        house = [g for g in got.gaps if g.startswith(ag_ca.HOUSE_MEETINGS_GAP)]
        self.assertEqual(len(house), 1)
        self.assertIn("refused;", house[0])
        self.assertFalse(any("refused;" in g for g in got.gaps if "Senate" in g))


class CreditAndSchemaTests(unittest.TestCase):

    def test_a_fresh_store_carries_the_provenance_columns(self):
        conn = db.init_db(db.connect(":memory:"))
        for table in ("ca_bills", "ca_questions"):
            self.assertIn("source", {r[1] for r in conn.execute("PRAGMA table_info({0})".format(table))})
        self.assertIn("contacts_read_at", {r[1] for r in conn.execute(
            "PRAGMA table_info(ca_openparl_politicians)")})

    def test_the_edition_credits_bills_and_questions(self):
        from src.editions import ca as ed_ca
        conn = store()
        conn.row_factory = sqlite3.Row
        conn.execute("INSERT INTO ca_bills (bill_key, parliament, session, number, long_title, status, "
                     "introduced_at, areas, tier, source) VALUES ('45-1/C-300',45,1,'C-300','An Act "
                     "(medical assistance in dying)','At second reading in the House of Commons',"
                     "'2026-10-20','[2]',1,'openparliament')")
        conn.execute("INSERT INTO ca_questions (question_id, kind, date, title, text, asker, url, areas, "
                     "tier, source) VALUES ('45-1/q-9','written','2026-10-20','With regard to MAID',"
                     "'With regard to MAID: what?','Ana Ames',NULL,'[2]',1,'openparliament')")
        credit = "Source: {0}.".format(ca_store.OPENPARLIAMENT_CREDIT)
        bills = [i for i in ed_ca._bills(conn, "2026-10-15", TODAY, {}) if i["key"] == "45-1/C-300"]
        self.assertIn(credit, bills[0]["lines"])
        qs = ed_ca._questions(conn, "2026-10-15", TODAY, {})
        self.assertIn(credit, qs[0]["lines"])


if __name__ == "__main__":
    unittest.main()
