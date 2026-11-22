"""The Statements and publications archive (src/statements_page.py) and its
collector (tools/pull_statements.py), 26 October 2026."""

import datetime
import json
import os
import re
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, filter as filt, statements_page, uk_civic_store  # noqa: E402
import pull_statements  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "statements")
TODAY = datetime.date(2026, 10, 26)
LABELS = {2: "Assisted dying", 5: "Sex based rights", 11: "Migration"}


def fixture(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as handle:
        return json.load(handle)


class FakeClient:
    """The Written Statements API from the canned fixture: the month list and each statement in full."""

    def __init__(self):
        self.listing, self.detail, self.urls = fixture("wms_list.json"), fixture("wms_detail.json"), []

    def get_json(self, url, feed, slug, archive=True):
        self.urls.append(url)
        m = re.search(r"/statements/(\d+)\?", url)
        if m:
            return self.detail[m.group(1)]
        return self.listing if "madeWhenFrom=2026-10-01" in url else {"totalResults": 0, "results": []}


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    uk_civic_store.ensure_schema(conn)
    return conn


def collect(conn):
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    return pull_statements.written(FakeClient(), conn, tax, wl, datetime.date(2026, 10, 1), datetime.date(2026, 10, 20),
                                   TODAY.isoformat(), log=lambda *_: None)


def page(conn):
    with tempfile.TemporaryDirectory() as site:
        path = statements_page.build(site, conn, LABELS, today=TODAY)
        with open(path, encoding="utf-8") as handle:
            return handle.read()


def data(text):
    return json.loads(re.search(r"window\.ST = (\{.*?\});\n", text, re.S).group(1))


class Collector(unittest.TestCase):
    def test_keeps_matches_read_in_full_with_the_link_and_excerpt(self):
        conn = store()
        kept, failed = collect(conn)
        self.assertEqual((kept, failed), (2, 0))
        rows = {r[0]: r for r in conn.execute("SELECT id, kind, house, made, department, minister, url, areas, tier, linked, excerpt FROM statements")}
        self.assertEqual(sorted(rows), ["wms:101", "wms:102"])        # roads left out
        r = rows["wms:101"]
        self.assertEqual(r[1:5], ("written", "Commons", "2026-10-13", "Department of Health and Social Care"))
        self.assertEqual(r[5], "Minister of State for Care (Stephen Kinnock)")
        self.assertEqual(r[6], "https://questions-statements.parliament.uk/written-statements/detail/2026-10-13/HCWS10")
        self.assertEqual(json.loads(r[7]), [2])
        self.assertEqual(json.loads(r[9]), ["wms:102"])
        self.assertIn("assisted dying service", r[10])                # the matched passage, tags stripped
        self.assertNotIn("<p>", r[10])

    def test_rerun_updates_in_place(self):
        conn = store()
        collect(conn)
        collect(conn)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM statements").fetchone()[0], 2)

    def test_months_split_a_window(self):
        got = list(pull_statements.months(datetime.date(2024, 7, 15), datetime.date(2024, 9, 3)))
        self.assertEqual(got[0], (datetime.date(2024, 7, 15), datetime.date(2024, 7, 31)))
        self.assertEqual(got[-1], (datetime.date(2024, 9, 1), datetime.date(2024, 9, 3)))

    def test_oral_department_comes_only_from_a_role_with_one_department(self):
        conn = store()
        collect(conn)
        deps = pull_statements.role_departments(conn)
        self.assertEqual(deps["minister of state for care"], "Department of Health and Social Care")


class Page(unittest.TestCase):
    def build(self):
        conn = store()
        collect(conn)
        conn.execute("INSERT INTO items (id, captured_at, source_feed, item_type, title, url, event_date, issue_areas, tier, why_it_matters) "
                     "VALUES ('wms:101', '2026-10-19', 'wms', 'statement', 'WMS (Commons): Assisted dying: implementation update', NULL, "
                     "'2026-10-13', '[2]', 1, 'Sets when the service may open.')")
        conn.execute("INSERT INTO items (id, captured_at, source_feed, item_type, title, url, event_date, issue_areas, tier, extra) "
                     "VALUES ('oral:ABC', '2026-10-19', 'oral', 'statement', 'Oral statement (Commons): Small boats', "
                     "'https://hansard.parliament.uk/Commons/2026-09-08/debates/ABC/', '2026-09-08', '[11]', 2, '{}')")
        conn.execute("INSERT INTO govuk_docs (base_path, title, doc_type, organisation, public_updated_at, url, areas, matched_terms, "
                     "first_seen, last_seen, description, source, tier) VALUES ('/guidance/x', 'Single-sex spaces guidance', "
                     "'statutory_guidance', 'Government Equalities Office', '2026-10-16', 'https://www.gov.uk/guidance/x', '[5]', '[]', "
                     "'2026-10-18', '2026-10-18', 'How providers should apply the law. </script>', 'govuk', 1)")
        conn.execute("INSERT INTO govuk_text_reads VALUES ('/guidance/x', '2026-10-16', '2026-10-18', 1)")
        return page(conn)

    def test_both_houses_are_one_entry_with_the_weekly_why(self):
        rows = data(self.build())["rows"]
        ad = [r for r in rows if r["t"].startswith("Assisted dying")]
        self.assertEqual(len(ad), 1)
        self.assertEqual([h[0] for h in ad[0]["h"]], ["Commons", "Lords"])
        self.assertTrue(ad[0]["h"][1][2].endswith("/HLWS9"))
        self.assertEqual(ad[0]["y"], "Sets when the service may open.")
        self.assertEqual(ad[0]["a"], ["Assisted dying"])
        self.assertEqual(ad[0]["s"], 1)

    def test_weekly_item_without_history_and_govuk_publication(self):
        rows = data(self.build())["rows"]
        oral = next(r for r in rows if r["t"] == "Small boats")
        self.assertEqual((oral["k"], oral["h"][0][0], oral["d"], oral["s"]), ("oral", "Commons", "2026-09-08", 0))
        gov = next(r for r in rows if r["src"] == "GOV.UK")
        self.assertEqual((gov["k"], gov["dp"], gov["u"]), ("guidance", "Government Equalities Office", "https://www.gov.uk/guidance/x"))

    def test_newest_first_months_filters_and_footer(self):
        text = self.build()
        d = data(text)
        self.assertEqual([r["d"] for r in d["rows"]], sorted((r["d"] for r in d["rows"]), reverse=True))
        self.assertEqual(d["months"], ["2026-10", "2026-09"])
        self.assertIn('<option value="@Statements to Parliament">', text)
        self.assertIn('<option value="guidance">Guidance</option>', text)
        self.assertIn("Department of Health and Social Care (1)", text)
        area = text.split('id="st-area"')[1].split("</select>")[0]
        self.assertLess(area.index("Assisted dying"), area.index("Migration"))      # Migration last
        self.assertIn("Devolved government statements", text)
        self.assertIn("1 texts read", text)
        self.assertNotIn("law. </script>", text)                                    # embedded JSON cannot close the script

    def test_empty_store_still_builds(self):
        text = page(db.init_db(sqlite3.connect(":memory:")))
        self.assertEqual(data(text)["rows"], [])
        self.assertIn("st-list", text)


if __name__ == "__main__":
    unittest.main()
