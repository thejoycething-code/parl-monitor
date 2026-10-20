"""Australia's debates and the EU's questions, citizens' initiatives and court
judgments in the shared frameworks (20 October 2026).

PR #285 made the country trackers carry every item a country's own edition
is built from (src/country_site.ground_items, through the reader adapter).
Two readers gave less than their editions: Australia's read divisions only,
not the Hansard speeches its edition's Debate section lists (au_speeches),
and the EU's read plenary divisions only, not the written questions,
citizens' initiatives and court judgments its edition lists. These tests
hold the readers to the edition, the answer line to the questions, the
deadline to the initiatives, one entry to each case, the AU 5CA's speeches
to evidence that places nobody, and migration hidden throughout."""

import datetime
import importlib.util
import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import country_countdown as ccd  # noqa: E402
from src import country_edition as ce  # noqa: E402
from src import country_site, db, intel  # noqa: E402
from src.editions import au as au_edition  # noqa: E402
from src.editions import eu as eu_edition  # noqa: E402

TODAY = "2026-10-20"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    conn.row_factory = sqlite3.Row
    return conn


def labels():
    return intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml"))


# --- Australia -------------------------------------------------------------------

def speech(conn, key, chamber, date, name, party, major, minor, areas, bills=(), kind="speech",
           person="10001", excerpt="The words the speaker said about the matter."):
    conn.execute("INSERT INTO au_speeches (speech_key, chamber, date, time, person_id, name, party, "
                 "kind, major_heading, minor_heading, bill_ids, words, own_areas, areas, areas_from, "
                 "matched_terms, tier, excerpt, url, first_seen, last_seen) "
                 "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                 (key, chamber, date, "10:00", person, name, party, kind, major, minor,
                  json.dumps(list(bills)), 300, json.dumps(areas), json.dumps(areas), "own",
                  "[]", 1, excerpt, "https://www.openaustralia.org.au/debate/?id=" + key, date, date))


def au_store():
    conn = store()
    bill = "Online Safety Amendment (Digital Duty of Care) Bill 2026"
    speech(conn, "house/2026-10-14.1.1", "house", "2026-10-14", "Anika Wells",
           "Australian Labor Party", bill, "Second Reading", [7], bills=["r7553"])
    speech(conn, "house/2026-10-15.2.1", "house", "2026-10-15", "Zali Steggall", "Independent",
           bill, "Second Reading", [7], bills=["r7553"], person="10002")
    speech(conn, "senate/2026-10-13.3.1", "senate", "2026-10-13", "Malcolm Roberts",
           "Pauline Hanson's One Nation Party", "QUESTIONS WITHOUT NOTICE", "Cybersafety", [7],
           kind="motion", person="10003")
    speech(conn, "senate/2026-10-14.3.1", "senate", "2026-10-14", "Malcolm Roberts",
           "Pauline Hanson's One Nation Party", "QUESTIONS WITHOUT NOTICE", "Cybersafety", [7],
           person="10003")
    speech(conn, "house/2026-10-14.9.1", "house", "2026-10-14", "A Member", "Liberal Party",
           "Migration", "Visas", [11], person="10004")
    speech(conn, "house/2026-10-14.9.2", "house", "2026-10-14", "B Member", "Liberal Party",
           "Grievance Debate", "Roads", [], person="10005")
    conn.commit()
    return conn


class AustralianDebates(unittest.TestCase):
    def test_one_item_per_debate_with_each_speaker(self):
        conn = au_store()
        got = au_edition.debates(conn, "2026-10-12", "2026-10-16", {})
        self.assertEqual(len(got), 2)          # the bill's debate and Cybersafety, each over two days
        bill = next(i for i in got if i["refs"] == ["r7553"])
        self.assertEqual(bill["kind"], "speech")
        self.assertEqual(bill["date"], "2026-10-15")
        self.assertIn("2 speeches on our ground (House) on 14 Oct, 15 Oct", bill["takeaway"])
        self.assertTrue(bill["lines"][0].startswith("Anika Wells (Australian Labor Party), House, 14 Oct: “"))
        qt = [i for i in got if "Cybersafety" in i["title"]]
        self.assertEqual([i["date"] for i in qt], ["2026-10-14"])    # dated by its latest day
        self.assertEqual(qt[0]["title"], "QUESTIONS WITHOUT NOTICE: Cybersafety")
        self.assertIn(", moving a motion: “", " ".join(l for i in qt for l in i["lines"]))

    def test_migration_and_unmatched_speeches_stay_out(self):
        conn = au_store()
        got = au_edition.debates(conn, "2026-10-12", "2026-10-16", {})
        self.assertFalse([i for i in got if "Visas" in i["title"] or "Roads" in i["title"]])
        self.assertTrue(all(11 not in i["areas"] for i in got))

    def test_a_debate_on_a_watched_bill_is_watched(self):
        conn = au_store()
        got = au_edition.debates(conn, "2026-10-12", "2026-10-16", {"r7553": {}})
        self.assertTrue(next(i for i in got if i["refs"] == ["r7553"])["watched"])
        self.assertIsNone(next(i for i in got if i["refs"] == ["r7553"])["watch_key"])

    def test_the_adapter_and_the_tracker_carry_them(self):
        conn = au_store()
        kinds = {i["kind"] for i in au_edition.COUNTRY.items(conn, "2026-10-12", "2026-10-16", {})}
        self.assertEqual(kinds, {"speech"})
        items = country_site.ground_items(conn, "au", datetime.date(2026, 10, 20), labels(), [])
        self.assertEqual(sorted(i["type"] for i in items), ["event", "event"])


class AustralianFiveCA(unittest.TestCase):
    def test_speeches_are_evidence_on_their_own_chamber_and_area_only(self):
        au5 = _load("au_5ca")
        conn = au_store()
        conn.execute("INSERT INTO au_members (person_id, name, party, house, current) VALUES "
                     "('10001', 'Anika Wells', 'Australian Labor Party', 'house', 1)")
        conn.execute("INSERT INTO au_members (person_id, name, party, house, current) VALUES "
                     "('10003', 'Malcolm Roberts', 'One Nation', 'senate', 1)")
        house = au5.speech_lines(conn, 7, "house")
        self.assertIn("10001", house)
        self.assertNotIn("10003", house)                    # a senator, not on a House sheet
        self.assertIn("[activity, not direction]", house["10001"])
        self.assertTrue(house["10001"].startswith("2026-10-14 SPEECHES x1"))
        self.assertIn("motion moved", au5.speech_lines(conn, 7, "senate")["10003"])
        self.assertEqual(au5.speech_lines(conn, 11, "house"), {})     # migration, never
        rows, _d, _l = au5.build_rows(conn, 7, "house", {}, TODAY)
        wells = next(r for r in rows if r["person_id"] == "10001")
        self.assertEqual(wells["column"], "0")              # a speech places nobody
        self.assertEqual(wells["n_events"], 1)


# --- the EU ----------------------------------------------------------------------

def eu_store():
    conn = store()
    conn.execute("INSERT INTO eu_meps (person_id, name, first_seen, last_seen) VALUES "
                 "('257062', 'Stanisław TYSZKA', '2026-09-01', '2026-10-17')")
    for ident, date, title, areas, tier, score in (
            ("E-10-2026-003976", "2026-10-01", "European Democracy Shield and free speech", [7], 1, 2),
            ("E-10-2026-004054", "2026-10-07", "Implementation of the Pact on Migration", [11], 1, 2),
            ("E-10-2026-004099", "2026-10-08", "Unrelated question on fisheries", [], None, None),
            ("P-10-2026-003877", "2026-09-28", "Hate speech proposal", [7], 2, 0)):
        conn.execute("INSERT INTO eu_pqs (identifier, date, title, asker, areas, matched_terms, tier, "
                     "first_seen, last_seen, triage_score) VALUES (?,?,?,?,?,?,?,?,?,?)",
                     (ident, date, title, "257062", json.dumps(areas), "[]", tier, date, date, score))
    conn.execute("INSERT INTO pq_answers (cc, question_key, status, answered, ministry, key_line, url, "
                 "fetched_at) VALUES ('eu', 'E-10-2026-003976', 'answered', '2026-10-15', "
                 "'European Commission', 'The Commission has no plans to restrict lawful speech.', "
                 "'https://example.org/a', '2026-10-16')")
    for reg, status, sup, prev, areas, score, first, last, start, deadline in (
            ("ECI(2026)000011", "ONGOING", 59216, 55638, [7], 2, "2026-09-12", "2026-10-17",
             "2026-08-25", "2026-11-30"),
            ("ECI(2024)000004", "ANSWERED", 1124513, 1124513, [1], 3, "2026-09-12", "2026-10-17",
             None, None),
            ("ECI(2026)000007", "ONGOING", 404, None, [], None, "2026-10-17", "2026-10-17",
             None, None)):
        conn.execute("INSERT INTO eu_ecis (reg_num, title, status, supporters, prev_supporters, "
                     "support_link, areas, matched_terms, tier, first_seen, last_seen, triage_score, "
                     "collection_start, deadline) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                     (reg, "Initiative " + reg, status, sup, prev, "https://eci.example/" + reg,
                      json.dumps(areas), "[]", 1, first, last, score, start, deadline))
    for item, doc, app, date, name, concl, resp, areas, score in (
            ("001-251193", "HEJUD", "55299/20;31515/22", "2026-07-16",
             "CASE OF G.K. AND A.S. v. SWITZERLAND", "Violation of Article 8", "CHE", [8], 2),
            ("002-14630", "CLIN", "55299/20;31515/22", "2026-07-16", "G.K. and A.S. v. Switzerland",
             "Violation of Article 8", "CHE", [8], 2),
            ("003-1", "PR", "", "2026-07-20", "Judgment G.K. and A.S. v. Switzerland - press summary",
             "", None, [8], 0),
            ("CJEU:62023TJ0133", "General Court judgment", "62023TJ0133", "2026-09-30",
             "Judgment of the General Court (Intermediate Chamber) of 30 September 2026.",
             "found by search term: religious freedom", None, [8], 1),
            ("CJEU:62025CC0012", "AG opinion", "62025CC0012", None,
             "Opinion of Advocate General Medina delivered on 1 October 2026.",
             "found by search term: religious freedom", None, [8], 2),
            ("CJEU:62024CJ0001", "CJEU judgment", "62024CJ0001", "2026-09-03",
             "Judgment of the Court of 3 September 2026.", "found by search term: abortion", None,
             [1], 0),
            ("001-9", "HEJUD", "1/26", "2026-09-01", "CASE OF X v. Y", "Violation", "Y", [11], 3)):
        conn.execute("INSERT INTO eu_judgments (item_id, case_name, doc_type, app_no, conclusion, date, "
                     "respondent, url, areas, matched_terms, tier, first_seen, last_seen, triage_score) "
                     "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                     (item, name, doc, app, concl, date, resp, "https://court.example/" + item,
                      json.dumps(areas), "[]", 1, date or "2026-10-01", "2026-10-17", score))
    conn.commit()
    return conn


class EUQuestions(unittest.TestCase):
    def test_questions_on_our_ground_keyed_by_identifier(self):
        conn = eu_store()
        got = eu_edition.questions(conn, "2026-04-20", TODAY, {})
        self.assertEqual([i["key"] for i in got], ["E-10-2026-003976"])     # migration, off-ground, scored 0 out
        it = got[0]
        self.assertEqual(it["asker"], "Stanisław TYSZKA")
        self.assertTrue(it["takeaway"].startswith("Written question from Stanisław TYSZKA"))
        self.assertEqual(it["url"], "https://www.europarl.europa.eu/doceo/document/E-10-2026-003976_EN.html")

    def test_gather_puts_the_answer_line_under_it(self):
        conn = eu_store()
        got = [i for i in ce.gather(conn, eu_edition.COUNTRY, "2026-09-20", TODAY) if i["kind"] == "question"]
        self.assertEqual(len(got), 1)
        self.assertIn("Answered on", got[0]["lines"][-1])
        self.assertIn("“The Commission has no plans to restrict lawful speech.”", got[0]["lines"][-1])

    def test_key_questions_table_names_the_asker_and_the_answer(self):
        conn = eu_store()
        rows = ccd.key_questions(conn, eu_edition.COUNTRY, TODAY)
        self.assertEqual(rows[0]["asker"], "Stanisław TYSZKA")
        table = ccd.render_key_questions(rows)
        self.assertIn("E-10-2026-003976", table)
        self.assertIn("answered 15 Oct by European Commission: “The Commission has no plans", table)


class EUInitiatives(unittest.TestCase):
    def test_initiatives_carry_signatures_and_collection_dates(self):
        conn = eu_store()
        got = {i["key"]: i for i in eu_edition.eci_items(conn, "2026-10-13", TODAY, {})}
        self.assertEqual(sorted(got), ["ECI(2024)000004", "ECI(2026)000011"])
        live = got["ECI(2026)000011"]
        self.assertEqual(live["kind"], "petition")
        self.assertIn("Signatures: 59,216 (+3,578 since the previous weekly read).", live["lines"])
        self.assertIn("Collection: opened 25 August 2026, closes 30 November 2026.", live["lines"])
        self.assertIn("closes 30 Nov", live["takeaway"])
        self.assertEqual(got["ECI(2024)000004"]["status"], "answered by the Commission")

    def test_a_closing_initiative_is_a_deadline_row(self):
        conn = eu_store()
        rows = eu_edition.timeline_rows(conn, TODAY, "2026-12-15", {})
        eci = [r for r in rows if r["key"] == "eci:ECI(2026)000011"]
        self.assertEqual(len(eci), 1)
        self.assertEqual((eci[0]["where"], eci[0]["detail"], eci[0]["date"]),
                         ("DEADLINE", "citizens' initiative closes", "2026-11-30"))
        self.assertEqual(eu_edition.timeline_rows(conn, TODAY, "2026-11-29", {}), [])

    def test_the_collector_reads_the_dates_from_the_details_record(self):
        eci = _load("eu_eci")
        conn = store()

        class Client:
            asked = []

            def get_json(self, url, feed, slug, archive=True):
                self.asked.append(url)
                if "/details/" in url:
                    return {"deadline": "25/08/2027", "startCollectionDate": "25/08/2026"}
                if "ONGOING" in url:
                    return {"entries": [{"pubRegNum": "ECI(2026)000011", "year": "2026", "number": "000011",
                                         "title": "Stop Killing The Internet: No Digital ID & No Age Verification",
                                         "status": "ONGOING", "totalSupporters": 59216}]}
                return {"entries": []}
        client = Client()
        n, ours, gaps = eci.pull(conn, client, TODAY, log=lambda *a: None)
        self.assertEqual(gaps, 0)
        row = conn.execute("SELECT * FROM eu_ecis").fetchone()
        self.assertEqual(json.loads(row["areas"]), [7])
        self.assertEqual((row["collection_start"], row["deadline"]), ("2026-08-25", "2027-08-25"))
        self.assertTrue(any("/details/2026/000011" in u for u in client.asked))
        self.assertEqual(eci.iso_day("15/10/2027 00:00"), "2027-10-15")
        self.assertIsNone(eci.iso_day("soon"))


class EUJudgments(unittest.TestCase):
    def test_one_item_per_case_with_court_and_number(self):
        conn = eu_store()
        got = {i["key"]: i for i in eu_edition.ruling_items(conn, "2026-04-20", TODAY, {})}
        self.assertEqual(sorted(got), ["001-251193", "CJEU:62023TJ0133", "CJEU:62025CC0012"])
        gk = got["001-251193"]
        self.assertEqual(gk["kind"], "ruling")
        self.assertEqual((gk["status"], gk["document"]), ("European Court of Human Rights", "judgment"))
        self.assertEqual(gk["case"], "Application no. 55299/20, 31515/22")
        self.assertEqual(gk["lines"][0], "Conclusion: Violation of Article 8")
        self.assertTrue(any(l.startswith("Also: legal summary") for l in gk["lines"]))
        gc = got["CJEU:62023TJ0133"]
        self.assertEqual((gc["status"], gc["document"], gc["case"]), ("General Court", "judgment", "T-133/23"))
        ag = got["CJEU:62025CC0012"]
        self.assertEqual((ag["date"], ag["case"]), ("2026-10-01", "C-12/25"))   # dated from its title

    def test_the_eu_tracker_carries_questions_initiatives_and_judgments(self):
        conn = eu_store()
        items = country_site.ground_items(conn, "eu", datetime.date(2026, 10, 20), labels(), [])
        types = sorted(i["type"] for i in items)
        self.assertEqual(types, ["judgment", "judgment", "judgment", "pet", "pet", "pq"])
        self.assertTrue(all("Migration" not in a for i in items for a in i["areas"]))


class EUEdition(unittest.TestCase):
    def test_the_edition_draws_the_three_sections_from_the_reader(self):
        eum = _load("eu_monitor")
        conn = eu_store()
        court = "\n".join(eum.court_lines(conn, TODAY))
        self.assertIn("## Court judgments on our ground (Court of Justice, General Court, ECtHR", court)
        self.assertIn("**30 Sep** General Court, judgment, T-133/23: *Judgment of the General Court "
                      "(Intermediate Chamber) of 30 September 2026*", court)
        self.assertNotIn("CASE OF X v. Y", court)                    # migration
        qs = "\n".join(eum.question_lines(conn, TODAY))
        self.assertIn("| Date | Where | Question | Asked / why it matters |", qs)
        self.assertNotIn("## Key questions", qs)                    # the countdown names it
        ecis = "\n".join(eum.eci_lines(conn, TODAY))
        self.assertIn("Collection: opened 25 August 2026, closes 30 November 2026.", ecis)
        text = eum.render_classic(conn, TODAY)
        for head in ("## Written questions on our ground", "## Citizens' initiatives on our ground",
                     "## Court judgments on our ground"):
            self.assertIn(head, text)
        self.assertNotIn("Strasbourg watch", text)


if __name__ == "__main__":
    unittest.main()
