"""Employment tribunal decisions (src/ingest/uk_tribunals.py, tools/uk_tribunals.py)
and the courts' stricter gate (src/court_gate.py), 22 December 2026."""

import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import court_gate, courts_page, db, filter as filt  # noqa: E402
from src.ingest import uk_tribunals as ut  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "uk_tribunals")
TAX = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
WL = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
FILLER = "The tribunal heard evidence about the rota and the payslips. " * 30


def fixture(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as f:
        return f.read()


def text(*paragraphs):
    return "\n\n".join(p + " " + FILLER for p in paragraphs)


class ListingTests(unittest.TestCase):
    def test_upper_tribunal_lanes_are_phrases_only(self):
        lanes = ut.lanes(("utaac",))
        self.assertTrue(lanes)
        self.assertEqual({k for _, k, _ in lanes}, {"q"})
        self.assertIn("filter_format=utaac_decision", ut.search_url("utaac", "q", "abortion"))
        self.assertEqual(ut.FORMATS["utaac"][1], "Upper Tribunal (Administrative Appeals Chamber)")

    def test_search_url(self):
        url = ut.search_url("eat", "category", "religion-or-belief-discrimination", start=40)
        self.assertIn("filter_format=employment_appeal_tribunal_decision", url)
        self.assertIn("filter_tribunal_decision_categories=religion-or-belief-discrimination", url)
        self.assertIn("order=-public_timestamp", url)
        self.assertIn("start=40", url)
        self.assertIn("indexable_content", url)
        self.assertIn("q=%22gender+critical%22", ut.search_url("et", "q", '"gender critical"'))

    def test_lanes_cover_categories_and_phrases_for_both_tribunals(self):
        lanes = ut.lanes()
        self.assertIn(("et", "category", "religion-or-belief-discrimination"), lanes)
        self.assertIn(("eat", "q", '"gender critical"'), lanes)
        self.assertEqual(len(lanes), 2 * (len(ut.CATEGORIES) + len(ut.QUERIES)))

    def test_parse_employment_tribunal(self):
        decisions, total = ut.parse(fixture("et_gender_critical.json"), "et")
        self.assertEqual(total, 37)
        self.assertEqual(len(decisions), 3)
        young, darlington, peggie = decisions
        self.assertEqual((young.title, young.case_no), ("Ms L Young v Manchester City Council",
                                                        "2402779/2024 and 2404951/2024"))
        self.assertEqual((young.court, young.jurisdiction, young.decided), ("Employment Tribunal", "england-and-wales", "2026-11-12"))
        self.assertTrue(young.key.startswith("et:/employment-tribunal-decisions/ms-l-young"))
        self.assertTrue(young.url.startswith("https://www.gov.uk/employment-tribunal-decisions/"))
        self.assertIn("religion-or-belief-discrimination", young.categories)
        self.assertEqual(peggie.jurisdiction, "scotland")
        # GOV.UK's "Read the full decision in ..." lead is not the judgment's text.
        self.assertFalse(darlington.text.lstrip().startswith("Read the full decision"))
        self.assertGreater(len(darlington.text), 10000)

    def test_parse_appeal_tribunal_citation(self):
        decisions, total = ut.parse(fixture("eat_religion.json"), "eat")
        self.assertEqual(total, 35)
        lister = decisions[0]
        self.assertEqual((lister.title, lister.case_no, lister.court),
                         ("Mr K Lister v New College Swindon", "[2026] EAT 201", "Employment Appeal Tribunal"))
        self.assertEqual(ut._split_title("Mr B Dybowski v Staffroom Education Ltd [2026] EAT 182"),
                         ("Mr B Dybowski v Staffroom Education Ltd", "[2026] EAT 182"))


class GateTests(unittest.TestCase):
    def classify(self, body, title="Smith v Jones"):
        return court_gate.classify(filt, TAX, WL, title, body)

    def test_belief_cases_in_the_fixtures_are_ours(self):
        for name, code in (("et_gender_critical.json", "et"), ("eat_religion.json", "eat")):
            for d in ut.parse(fixture(name), code)[0]:
                hit = self.classify(d.text, d.title)
                self.assertIsNotNone(hit, d.title)
                self.assertIn(5, hit[0].issue_areas, d.title)

    def test_convention_headings_lend_nothing(self):
        # A defamation claim quoting Article 10 again and again.
        body = text(*["The defendant relies on her right to freedom of expression and free speech under Article 10."] * 4)
        self.assertIsNone(self.classify(body))

    def test_family_and_criminal_vocabulary_lend_nothing(self):
        body = text("The sheriff made an order depriving the father of his parental rights.",
                    "The mother gave parental consent to the placement in foster care.",
                    "He was convicted under the Offences against the Person Act 1861.")
        self.assertIsNone(self.classify(body))

    def test_migration_is_not_a_court_subject(self):
        body = text(*["The appellant sought indefinite leave to remain; the Secretary of State ordered deportation."] * 3)
        self.assertIsNone(self.classify(body))

    def test_a_safe_access_zone_case_is_ours(self):
        body = text(*["She prayed silently inside the safe access zone outside the abortion clinic."] * 3)
        hit = self.classify(body)
        self.assertIsNotNone(hit)
        self.assertIn(1, hit[0].issue_areas)

    def test_a_christian_belief_dismissal_is_ours(self):
        body = text("The claimant is a devout Christian and was dismissed after sharing her Christian beliefs on marriage.",
                    "She said that marriage is between a man and a woman, a view the respondent called offensive.")
        hit = self.classify(body)
        self.assertIsNotNone(hit)
        self.assertEqual(hit[0].issue_areas, [8, 9])
        self.assertIn("Christian belief", hit[1])

    def test_a_label_is_not_a_belief(self):
        body = text("He identifies as brown skinned, Iranian and Christian and compared himself with white partners.",
                    "He was a non practising Christian, he says, and was not supported for that reason.")
        self.assertIsNone(self.classify(body))

    def test_gender_critical_belief_is_area_5_not_7(self):
        body = text("The claimant holds gender-critical beliefs: that sex is immutable.",
                    "Her gender critical views were expressed with freedom of expression in mind.")
        hit = self.classify(body)
        self.assertEqual(hit[0].issue_areas, [5])

    def test_one_passage_is_not_enough_unless_in_the_case_name(self):
        self.assertIsNone(self.classify(text("Counsel mentioned abortion once.")))
        hit = self.classify(text("Unrelated."), title="R (Smith) v Secretary of State (Abortion Act 1967)")
        self.assertIsNotNone(hit)

    def test_regate_terms(self):
        self.assertEqual(court_gate.regate_terms(["parental rights"], [6], TAX, WL), [])
        self.assertEqual(court_gate.regate_terms(["freedom of expression", "free speech"], [7], TAX, WL), [])
        self.assertEqual(court_gate.regate_terms(["deportation*", "immigration"], [11], TAX, WL), [])
        self.assertEqual(court_gate.regate_terms(["parental rights", "For Women Scotland"], [5, 6], TAX, WL), [5])
        self.assertEqual(court_gate.regate_terms(["abortion", "safe access zone*", "freedom of expression"], [1, 7], TAX, WL), [1])
        self.assertEqual(court_gate.regate_terms(["gender-critical belief"], [5], TAX, WL), [5])

    def test_some_terms_never_carry_a_ruling_alone(self):
        # 22 December 2026: a surrogate mother in a discrimination history, a
        # smack in a contact case, a brothel in a medical history.
        for term in ("surrogacy", "IVF", "smacking", "brothel*", "organ donation*"):
            self.assertEqual(court_gate.regate_terms([term], [1, 9, 10], TAX, WL), [], term)
        self.assertTrue(court_gate.regate_terms(["surrogacy", "gender-critical belief"], [5, 9], TAX, WL))
        self.assertIsNone(self.classify(text("The claimant said her sister had acted as a surrogate mother through surrogacy. "
                                             "Later the surrogacy arrangement ended.")))


class StoreTests(unittest.TestCase):
    def test_an_employer_called_the_tavistock_is_not_our_ground(self):
        import uk_tribunals as tool
        conn = db.init_db(sqlite3.connect(":memory:"))
        d = ut.Decision(key="et:/employment-tribunal-decisions/t", jurisdiction="england-and-wales",
                        court="Employment Tribunal", title="Ms T v Tavistock and Portman NHS Foundation Trust",
                        decided="2024-01-01", published="2024-01-02", url="https://www.gov.uk/x", case_no="1/2024",
                        text=text("The Tavistock and Portman NHS Foundation Trust employed her as a receptionist.",
                                  "The Tavistock rota and the sick-note IHR forms were in dispute."))
        self.assertFalse(tool.store(conn, d, TAX, WL, "2026-12-22T08:00:00"))

    def test_store_skip_held_and_show_on_the_courts_page(self):
        import uk_tribunals as tool
        conn = db.init_db(sqlite3.connect(":memory:"))
        decisions = ut.parse(fixture("et_gender_critical.json"), "et")[0]
        for d in decisions:
            self.assertTrue(tool.store(conn, d, TAX, WL, "2026-12-22T03:00:00"))
        off = ut.Decision(key="et:/employment-tribunal-decisions/x", jurisdiction="england-and-wales",
                          court="Employment Tribunal", title="Mr X v Y Ltd", decided="2026-12-01",
                          published="2026-12-02", url="https://www.gov.uk/employment-tribunal-decisions/x",
                          case_no="1/2026", text=text("Unpaid holiday pay."))
        self.assertFalse(tool.store(conn, off, TAX, WL, "2026-12-22T03:00:00"))
        self.assertEqual(len(tool.held(conn)), 4)
        row = conn.execute("SELECT jurisdiction, court, ncn, read FROM uk_court_rulings WHERE key LIKE '%peggie%'").fetchone()
        self.assertEqual(row, ("scotland", "Employment Tribunal", "8001209/2025", "read"))
        rows = courts_page.stored_rulings(conn)
        self.assertEqual(len(rows), 3)                              # the off-ground one is not shown
        self.assertEqual({r["c"] for r in rows}, {"trib"})
        self.assertEqual({r["ul"] for r in rows}, {"Read the decision on GOV.UK"})

    def test_scottish_and_ni_rulings_reach_the_page(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        conn.execute("INSERT INTO uk_court_rulings (key, jurisdiction, court, title, ncn, decided, url, areas, "
                     "first_seen, last_seen) VALUES ('ni:2026-nica-54', 'northern-ireland', 'Court of Appeal', "
                     "'Director of Public Prosecutions and Clive Johnston', '[2026] NICA 54', '2026-12-02', "
                     "'https://www.judiciaryni.uk/judicial-decisions/2026-nica-54', '[1]', 'x', 'x')")
        conn.execute("INSERT INTO uk_court_rulings (key, jurisdiction, court, title, ncn, decided, url, areas, "
                     "first_seen, last_seen) VALUES ('sc:/media/a.pdf', 'scotland', 'Court of Session', "
                     "'AN v Renfrewshire Council', '[2026] CSIH 5', '2026-11-19', 'https://x', '[11]', 'x', 'x')")
        rows = courts_page.stored_rulings(conn)
        self.assertEqual([(r["c"], r["n"]) for r in rows], [("ni", "[2026] NICA 54")])  # migration-only left out


class RegateTests(unittest.TestCase):
    def test_court_prose_terms_and_a_watched_party(self):
        self.assertEqual(court_gate.regate_terms(["Law Commission"], [7], TAX, WL), [])
        self.assertEqual(court_gate.regate_terms(["Article 7"], [7], TAX, WL), [])
        self.assertEqual(court_gate.regate_terms(["reasonable chastisement"], [6], TAX, WL), [])
        # The Named Person case: The Christian Institute as a party keeps it
        self.assertEqual(court_gate.regate_terms(["Christian Institute", "Article 7"], [7], TAX, WL), [7])

    def test_items_narrowed_and_set_off_ground_reversibly(self):
        import regate_courts as rg
        conn = db.init_db(sqlite3.connect(":memory:"))
        cols = "id, captured_at, source_feed, item_type, title, issue_areas, matched_terms, triage_score, extra"
        conn.execute("INSERT INTO items (" + cols + ") VALUES ('judgment:a', 'x', 'judgment', 'judgment', 'Ranger v Joshi', "
                     "'[7]', '[\"free speech\", \"freedom of expression\"]', 2, '{}')")
        conn.execute("INSERT INTO items (" + cols + ") VALUES ('judgment:b', 'x', 'judgment', 'judgment', 'Neil Cox v DPP', "
                     "'[1, 7]', '[\"abortion\", \"safe access zone*\", \"freedom of expression\"]', 3, '{}')")
        self.assertEqual(rg.regate_items(conn, TAX, WL, False, "2026-12-22"), 2)
        a = conn.execute("SELECT issue_areas, triage_score, extra FROM items WHERE id='judgment:a'").fetchone()
        self.assertEqual(a[:2], ("[]", 0))
        self.assertEqual(json.loads(a[2])["court_gate_was"]["issue_areas"], [7])
        b = conn.execute("SELECT issue_areas, triage_score FROM items WHERE id='judgment:b'").fetchone()
        self.assertEqual(b, ("[1]", 3))
        self.assertEqual(rg.regate_items(conn, TAX, WL, False, "2026-12-22"), 0)  # idempotent


if __name__ == "__main__":
    unittest.main()
