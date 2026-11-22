"""The consultations and calls for evidence page (src/consultations_page.py)
and its committee collector (tools/pull_calls_for_evidence.py), 26 October 2026."""

import datetime
import json
import os
import re
import sqlite3
import tempfile
import unittest

from src import consultations_page, db, filter as filt
from tools import pull_calls_for_evidence as pull

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = datetime.date(2026, 10, 26)
API = pull.API

# Canned Committees API answers, shaped as the live API gave them on 26 October 2026.
LIST = {"items": [
    {"id": 10015, "title": "Technology-facilitated abuse", "type": {"id": 1, "name": "Inquiry"},
     "openDate": "2026-10-01T00:00:00", "closeDate": None,
     "openSubmissionPeriods": [{"startDate": "2026-10-07T14:00:00", "endDate": "2026-11-04T23:59:00",
                                "submissionType": "WrittenEvidence"}]},
    {"id": 8885, "title": "Electronic voting", "type": {"id": 1, "name": "Inquiry"},
     "openDate": "2025-01-29T00:00:00", "openSubmissionPeriods": [{"startDate": "2025-02-03T15:15:00", "endDate": None}]},
    {"id": 9001, "title": "Assisted dying: a rolling call", "type": {"id": 1, "name": "Inquiry"},
     "openDate": "2026-09-01T00:00:00", "openSubmissionPeriods": []},
], "totalResults": 3}
DETAIL = {
    10015: {"scope": "<p>How online abuse, including <b>online safety</b> failures, affects women.</p>"},
    8885: {"scope": "<p>When a division is called in the House of Commons&nbsp;...</p>"},
    9001: {"scope": "<p>The committee looks at assisted dying.</p>"},
}
COMMITTEES = {10015: [{"id": 1, "name": "Women and Equalities Committee", "house": "Commons"}],
              9001: [{"id": 2, "name": "Health and Social Care Committee", "house": "Commons"}]}


class FakeClient:
    def __init__(self):
        self.urls = []

    def get_json(self, url, feed, slug, **_kw):
        self.urls.append(url)
        if "/CommitteeBusiness?" in url:
            return LIST
        m = re.search(r"/CommitteeBusiness/(\d+)$", url)
        if m:
            return DETAIL[int(m.group(1))]
        m = re.search(r"CommitteeBusinessId=(\d+)", url)
        return {"items": [{"value": c} for c in COMMITTEES.get(int(m.group(1)), [])]}


def taxonomy():
    return (filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml")),
            filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml")))


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    conn.execute("INSERT INTO committee_calls (id, title, business_type, committees, house, opened, closes, scope, areas, "
                 "matched_terms, tier, url, first_seen, last_seen) VALUES "
                 "(10015, 'Technology-facilitated abuse', 'Inquiry', 'Women and Equalities Committee', 'Commons', "
                 "'2026-10-07', '2026-11-04', 'How online abuse affects women.', '[7]', '[]', 1, "
                 "'https://committees.parliament.uk/work/10015/', '2026-10-20', '2026-10-26'),"
                 "(9001, 'A rolling call', 'Inquiry', 'Health and Social Care Committee', 'Commons', '2026-09-01', NULL, "
                 "'Rolling.', '[2]', '[]', 2, 'https://committees.parliament.uk/work/9001/', '2026-10-20', '2026-10-26'),"
                 "(9002, 'Withdrawn call', 'Inquiry', 'Home Affairs Committee', 'Commons', '2026-09-01', NULL, "
                 "'Gone.', '[5]', '[]', 2, 'https://committees.parliament.uk/work/9002/', '2026-10-01', '2026-10-19'),"
                 "(9003, 'Migration only call', 'Inquiry', 'Home Affairs Committee', 'Commons', '2026-09-01', '2026-11-20', "
                 "'', '[11]', '[]', 2, 'https://committees.parliament.uk/work/9003/', '2026-10-01', '2026-10-26')")
    conn.execute("INSERT INTO govuk_docs (base_path, title, doc_type, organisation, closing_date, opening_date, url, areas, "
                 "description, source, tier, first_seen, last_seen) VALUES "
                 "('/a', 'Tying the Knot', 'closed_consultation', 'Ministry of Justice', '2026-09-24', '2026-07-16', "
                 "'https://www.gov.uk/government/consultations/tying-the-knot', '[9]', 'Weddings law.', 'govuk', 1, '2026-09-01', '2026-10-18'),"
                 "('/b', 'Call for Evidence: A Safer Life Online', 'consultation', 'Ofcom', '2026-11-04', '2026-09-09', "
                 "'https://www.ofcom.org.uk/x', '[7]', 'Ofcom asks.', 'ofcom', 2, '2026-09-10', '2026-10-18'),"
                 "('/c', 'A press release', 'press_release', 'DfE', NULL, NULL, 'https://www.gov.uk/c', '[6]', '', 'govuk', 1, "
                 "'2026-09-10', '2026-10-18')")
    conn.execute("INSERT INTO dg_consultations (key, nation, title, url, summary, opened, closes, areas, tier, first_seen, last_seen) VALUES "
                 "('ni:/de/re/', 'ni', 'RE syllabus', 'https://consultations.nidirect.gov.uk/de/re/', 'Draft RE syllabus.', "
                 "'2026-07-01', '2026-10-29', '[6]', 1, '2026-07-02', '2026-10-24'),"
                 "('ni:/doj/survey/', 'ni', 'A survey', 'https://consultations.nidirect.gov.uk/doj/survey/', 'No match.', "
                 "'2026-07-01', '2027-10-29', '[]', NULL, '2026-07-02', '2026-10-24'),"
                 "('scotland:/x/', 'scotland', 'Invited views', 'https://consult.gov.scot/x/', 'By invitation only.', "
                 "'2026-07-01', '2026-12-01', '[5]', 2, '2026-07-02', '2026-10-24')")
    conn.execute("INSERT INTO items (id, captured_at, source_feed, item_type, title, url, deadline, issue_areas, tier) VALUES "
                 "('committee:9955', '2026-09-01', 'committee', 'inquiry', "
                 "'Communications and Digital Committee: The Online Safety Act (Inquiry), evidence closes 2026-09-21', "
                 "'https://committees.parliament.uk/work/9955/', '2026-09-21', '[7]', 1),"
                 "('committee:10015', '2026-10-10', 'committee', 'inquiry', 'Women and Equalities Committee: dup (Inquiry)', "
                 "'https://committees.parliament.uk/work/10015/', '2026-11-04', '[7]', 1)")
    return conn


class Collector(unittest.TestCase):
    def test_keeps_taxonomy_matches_with_dates_and_committee(self):
        tax, wl = taxonomy()
        client = FakeClient()
        rows = {r["id"]: r for r in pull.collect(client, tax, wl, log=lambda *_: None)}
        self.assertNotIn(8885, rows)                       # electronic voting: not ours
        self.assertIn(9001, rows)
        self.assertEqual(rows[9001]["closes"], None)        # no period: no closing date, never guessed
        self.assertEqual(rows[9001]["committees"], "Health and Social Care Committee")
        # committee names are asked for the matched items only
        self.assertFalse(any("CommitteeBusinessId=8885" in u for u in client.urls))

    def test_dates_and_plain_scope(self):
        self.assertEqual(pull.dates(LIST["items"][0]), ("2026-10-07", "2026-11-04"))
        self.assertEqual(pull.dates(LIST["items"][2]), ("2026-09-01", None))
        self.assertEqual(pull.plain(DETAIL[8885]["scope"]), "When a division is called in the House of Commons ...")

    def test_store_upserts_and_keeps_first_seen(self):
        tax, wl = taxonomy()
        conn = db.init_db(sqlite3.connect(":memory:"))
        rows = pull.collect(FakeClient(), tax, wl, log=lambda *_: None)
        pull.store(conn, rows, datetime.date(2026, 10, 19))
        pull.store(conn, rows, TODAY)
        got = conn.execute("SELECT first_seen, last_seen FROM committee_calls WHERE id = 9001").fetchone()
        self.assertEqual(tuple(got), ("2026-10-19", "2026-10-26"))


class Page(unittest.TestCase):
    def build(self):
        conn = store()
        with tempfile.TemporaryDirectory() as site:
            path = consultations_page.build(site, conn, {2: "Assisted dying", 5: "Sex based rights", 6: "Parental rights education",
                                                         7: "Free speech", 9: "Marriage family"}, today=TODAY)
            with open(path, encoding="utf-8") as handle:
                return handle.read()

    def rows(self, page):
        return {r["t"]: r for r in json.loads(re.search(r"window\.CS = (\{.*?\});\n", page, re.S).group(1))["rows"]}

    def test_sources_merged_one_per_link(self):
        rows = self.rows(self.build())
        self.assertEqual(set(rows), {"Technology-facilitated abuse", "A rolling call", "Withdrawn call", "Tying the Knot",
                                     "Call for Evidence: A Safer Life Online", "RE syllabus", "The Online Safety Act"})
        self.assertEqual(rows["Technology-facilitated abuse"]["s"], "Committees API")   # the collector's row wins

    def test_who_is_asking_and_groups(self):
        rows = self.rows(self.build())
        self.assertEqual(rows["Call for Evidence: A Safer Life Online"]["g"], "regulators")
        self.assertEqual(rows["Call for Evidence: A Safer Life Online"]["k"], "Call for evidence")
        self.assertEqual(rows["Tying the Knot"]["g"], "government")
        self.assertEqual(rows["RE syllabus"]["w"], "Department of Education")
        self.assertEqual(rows["RE syllabus"]["g"], "devolved")
        self.assertEqual(rows["The Online Safety Act"]["w"], "Communications and Digital Committee")
        self.assertEqual(rows["Technology-facilitated abuse"]["a"], ["Free speech"])

    def test_no_date_said_and_closed_flags_from_data(self):
        page = self.build()
        rows = self.rows(page)
        self.assertEqual(rows["A rolling call"]["cl"], "")
        self.assertFalse(rows["A rolling call"]["x"])
        self.assertTrue(rows["Withdrawn call"]["x"])          # no longer listed by the API
        self.assertTrue(rows["Tying the Knot"]["x"])          # GOV.UK says closed
        self.assertIn("no closing date given", page)
        self.assertIn("closes in", page)                      # countdowns are worked out in the browser

    def test_filters_counts_and_sidebar(self):
        page = self.build()
        for g in ("government", "parliament", "devolved", "regulators"):
            self.assertIn('data-v="{0}"'.format(g), page)
        self.assertIn('id="cs-q"', page)
        self.assertIn('id="cs-n-soon"', page)
        self.assertIn("Closed recently", page)
        self.assertIn('id="side"', page)
        self.assertNotIn("Invited views", page)               # by invitation only
        self.assertNotIn("Migration only call", page)



class NhsEngland(unittest.TestCase):
    """G5 (Chris, 22 November 2026): NHS England's consultation hub, read like the NI and Scottish Citizen Space."""

    def test_finder_parsed_and_shown_as_government(self):
        from src import consultations_page as cp
        from src.ingest import devolved
        html = ('<ul><li class="x consultation-state-open"><h2><a href="/specialised-commissioning/gender-service/">'
                'Draft service specification: children and young people\'s gender service</a></h2>'
                '<span>We are seeking views on the draft service specification.</span>'
                '<span>Opened</span> 3 November 2026</li></ul>')
        got = devolved.parse_citizen_space_finder(html, "nhse", "https://www.engage.england.nhs.uk")
        self.assertEqual(got[0].url, "https://www.engage.england.nhs.uk/specialised-commissioning/gender-service/")
        conn = store()
        conn.execute("INSERT INTO dg_consultations (key, nation, title, url, summary, opened, closes, areas, tier, first_seen, "
                     "last_seen) VALUES ('nhse:/g/', 'nhse', 'Draft service specification', 'https://www.engage.england.nhs.uk/g/', "
                     "'Views on the draft.', '2026-11-03', '2027-01-12', '[3]', 1, '2026-11-08', '2026-11-08')")
        row = next(r for r in cp.devolved_rows(conn) if r["t"] == "Draft service specification")
        self.assertEqual((row["w"], row["g"], row["s"]), ("NHS England", "government", "NHS England engagement hub"))

if __name__ == "__main__":
    unittest.main()
