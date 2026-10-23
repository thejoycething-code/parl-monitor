"""The restyled petitions page (src/petitions_page.py, 23 October 2026)."""

import datetime
import json
import os
import re
import sqlite3
import tempfile
import unittest

from src import petitions_page

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = datetime.date(2026, 10, 23)


def store():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("CREATE TABLE petitions (id, action, url, state, signatures, areas, milestone, first_seen, last_seen, "
                 "opened_at, closing_date, response_reached, government_response_at, debate_reached, "
                 "scheduled_debate_date, debate_outcome_at)")
    conn.execute("CREATE TABLE petition_snapshots (petition_id, captured_at, signatures)")
    conn.execute("CREATE TABLE dv_petitions (key, nation, id, action, url, state, signatures, areas, milestone, first_seen, last_seen)")
    conn.execute("CREATE TABLE dv_petition_snapshots (key, captured_at, signatures)")
    rows = [(1, "Keep the safeguards", "https://petition.parliament.uk/petitions/1.json", "open", 12000, "[2]", None,
             "2026-10-01", "2026-10-18", "2026-08-01", "2027-02-01", "2026-09-01", None, None, None, None),
            (2, "Do not ban the thing", "https://petition.parliament.uk/petitions/2.json", "open", 150000, "[3]", None,
             "2026-10-01", "2026-10-18", "2026-07-01", "2027-01-01", "2026-08-01", "2026-09-01", "2026-09-10", "2026-11-02", None),
            (3, "Migration only", "https://petition.parliament.uk/petitions/3.json", "open", 500, "[11]", None,
             "2026-10-01", "2026-10-18", None, "2027-01-01", None, None, None, None, None)]
    conn.executemany("INSERT INTO petitions VALUES (" + ",".join("?" * 16) + ")", rows)
    conn.executemany("INSERT INTO petition_snapshots VALUES (?,?,?)",
                     [(1, "2026-10-11", 11000), (1, "2026-10-18", 12000), (2, "2026-10-11", 149000), (2, "2026-10-18", 150000)])
    conn.execute("INSERT INTO dv_petitions VALUES ('wales:9', 'wales', '9', 'A Senedd petition', 'https://x', 'open', 300, '[2]', '', '2026-10-18', '2026-10-18')")
    return conn


class PetitionsPage(unittest.TestCase):
    def build(self):
        conn = store()
        with tempfile.TemporaryDirectory() as site:
            path = petitions_page.build(site, conn, {2: "Assisted dying", 3: "Online safety"}, today=TODAY)
            with open(path, encoding="utf-8") as handle:
                return handle.read()

    def data(self, page):
        return json.loads(re.search(r"window\.PT = (\{.*?\});\n", page, re.S).group(1))

    def test_a_tab_per_parliament_with_stormont_saying_it_is_not_collected(self):
        page = self.build()
        self.assertEqual(re.findall(r'<button data-v="(\w+)"', page.split('id="pt-parl"')[1].split("</div>")[0]),
                         ["westminster", "senedd", "holyrood", "stormont"])
        d = self.data(page)["parliaments"]
        self.assertIn("Not collected yet", d["stormont"]["note"])
        self.assertEqual([p["t"] for p in d["senedd"]["rows"]], ["A Senedd petition"])
        self.assertEqual(d["senedd"]["th"][0][0], 250)

    def test_stages_counts_and_migration_hidden(self):
        page = self.build()
        rows = {p["i"]: p for p in self.data(page)["parliaments"]["westminster"]["rows"]}
        self.assertEqual(set(rows), {"1", "2"})
        self.assertEqual(rows["1"]["st"], "response")
        self.assertEqual(rows["2"]["st"], "debate")
        self.assertIn("debated", rows["2"]["k"])                    # scheduled counts in "debated or scheduled"
        self.assertEqual(rows["1"]["g"], 1000)
        self.assertEqual(rows["1"]["h"], [11000, 12000])
        self.assertEqual(rows["1"]["u"], "https://petition.parliament.uk/petitions/1")

    def test_no_edge_without_a_set_stance(self):
        rows = self.data(self.build())["parliaments"]["westminster"]["rows"]
        self.assertTrue(all(p["sd"] == "" for p in rows))

    def test_only_debates_are_dated(self):
        page = self.build()
        cal = page.split('class="pt-cal"')[1].split("</div></div>")[0]
        self.assertIn("2 Nov", cal)
        self.assertNotIn("Feb", cal)                                 # closing dates never appear

    def test_the_calendar_takes_debates_only(self):
        with open(os.path.join(ROOT, "src", "tracker_app.py"), encoding="utf-8") as handle:
            text = handle.read()
        self.assertNotIn('_date(r["scheduled_debate_date"]) or _date(r["closing_date"])', text)

    def test_built_every_deploy(self):
        with open(os.path.join(ROOT, "jobs", "deploy-tracker.sh"), encoding="utf-8") as handle:
            job = handle.read()
        self.assertLess(job.index("tools/make_petitions_page.py"), job.index("tools/wrap_site.py"))

    def test_stage_of(self):
        self.assertEqual(petitions_page.stage_of({}, TODAY), "open")
        self.assertEqual(petitions_page.stage_of({"scheduled_debate_date": "2026-09-07"}, TODAY), "debated")


if __name__ == "__main__":
    unittest.main()
