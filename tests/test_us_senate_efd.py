"""The Senate eFD reader (src/us_senate_efd.py, tools/us_senate_efd.py).

The pages here are SYNTHETIC, written to the shape the site serves (a
Django terms form, a DataTables JSON listing, one HTML table per Part) with
the columns the probe of 25 November 2026 printed (efd-probe.yml run 1: a
first column without a header; 'Who Was Paid', 'Owner', 'Debtor').
"""

import json
import os
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import member_intel as mi  # noqa: E402
from src import us_senate_efd as efd  # noqa: E402

HOME = """<form action="" method="POST" id="agreement_form">
<input type="checkbox" id="agree_statement" value="1" name="prohibition_agreement" /> I understand
<input type="hidden" name="csrfmiddlewaretoken" value="tok123"></form>"""

SEARCH = """<form><input type="hidden" name="csrfmiddlewaretoken" value="tok456">
<label><input type="checkbox" name="report_types" value="7"> Annual</label>
<label><input type="checkbox" name="report_types" value="11"> Periodic Transactions</label>
<label><input type="checkbox" name="filer_types" value="1"> Senator</label></form>"""

LISTING = {"draw": 1, "recordsTotal": 4, "recordsFiltered": 4, "data": [
    ["Jane", "Doe", "Doe, Jane (Senator)",
     '<a href="/search/view/annual/aaaa-1111/" target="_blank">Annual Report for CY 2025</a>',
     "05/15/2026"],
    ["Jane", "Doe", "Doe, Jane (Senator)",
     '<a href="/search/view/annual/aaaa-0000/" target="_blank">Annual Report for CY 2024</a>',
     "05/14/2025"],
    ["John Q.", "Public", "Public, John (Senator)",
     '<a href="/search/view/paper/bbbb-2222/" target="_blank">Annual Report for CY 2025</a>',
     "05/10/2026"],
    ["Ann", "Other", "Other, Ann (Senator)",
     '<a href="/search/view/annual/cccc-3333/" target="_blank">Annual Report for CY 2025 '
     '(Amendment 1)</a>', "06/01/2026"],
]}

REPORT = """<html><body>
<section><h3 class="h4">Part 1. Honoraria Payments</h3><p>None disclosed.</p></section>
<section><h3 class="h4">Part 2. Earned and Non-Investment Income</h3>
<table class="table"><thead><tr><th></th><th>#</th><th>Who Was Paid</th><th>Type</th><th>Who Paid</th>
<th>Amount Paid</th></tr></thead><tbody>
<tr><td></td><td>1</td><td>Self</td><td>Salary</td><td>State University</td><td>$12,000.00</td></tr>
<tr><td></td><td>2</td><td>Spouse</td><td>Salary</td><td>Acme Corp</td><td>N/A</td></tr>
</tbody></table></section>
<section><h3 class="h4">Part 3. Assets</h3>
<table class="table"><thead><tr><th></th><th>Asset</th><th>Asset Type</th><th>Owner</th>
<th>Value</th><th>Income Type</th><th>Income</th></tr></thead><tbody>
<tr><td>1</td><td><strong>Vanguard 500 Index</strong><div class="muted">Fund</div></td>
<td>Mutual Funds</td><td>Self</td><td>$15,001 - $50,000</td><td>Dividends</td><td>$201 - $1,000</td></tr>
<tr><td>2</td><td>Family home loan note</td><td>Other</td><td>Joint</td><td>$1,001 - $15,000</td>
<td>None</td><td>None</td></tr>
<tr><td>3</td><td>College savings</td><td>529 Plan</td><td>Dependent Child</td><td>$1,001 - $15,000</td>
<td>None</td><td>None</td></tr>
<tr><td>4</td><td>Account for my spouse's business</td><td>Bank</td><td>Self</td><td>$1,001 - $15,000</td>
<td>None</td><td>None</td></tr>
</tbody></table></section>
<section><h3 class="h4">Part 4b. Transactions</h3>
<table><thead><tr><th>#</th><th>Owner</th><th>Asset</th></tr></thead><tbody>
<tr><td>1</td><td>Self</td><td>Sold shares</td></tr></tbody></table></section>
<section><h3 class="h4">Part 6. Travel</h3>
<table><thead><tr><th>#</th><th>Travel Dates</th><th>Traveler</th><th>Reimbursed For</th>
<th>Paid By</th><th>Itinerary</th></tr></thead><tbody>
<tr><td>1</td><td>03/02/2025 - 03/05/2025</td><td>Self</td><td>Speech</td><td>Family Policy Council</td>
<td>Washington, DC - Denver, CO - Washington, DC</td></tr>
</tbody></table></section>
<section><h3 class="h4">Part 8. Positions</h3>
<table><thead><tr><th>#</th><th>Position Dates</th><th>Position</th><th>Entity</th></tr></thead><tbody>
<tr><td>1</td><td>Jan 2019 - Present</td><td>Board member</td><td>Pro-Life Trust</td></tr>
</tbody></table></section>
</body></html>"""


class Forms(unittest.TestCase):

    def test_terms_form_and_token(self):
        self.assertTrue(efd.agreement_form(HOME))
        self.assertFalse(efd.agreement_form(SEARCH))
        self.assertEqual(efd.form_token(HOME), "tok123")
        self.assertEqual(efd.form_token(SEARCH), "tok456")

    def test_form_options(self):
        self.assertEqual(efd.form_options(SEARCH, "report_types"),
                         {"Annual": "7", "Periodic Transactions": "11"})
        self.assertEqual(efd.form_options(SEARCH, "filer_types"), {"Senator": "1"})

    def test_search_fields(self):
        f = dict(efd.search_fields("tok", 100, "2024-01-01"))
        self.assertEqual(f["report_types"], "[7]")
        self.assertEqual(f["filer_types"], "[1]")
        self.assertEqual(f["start"], "100")
        self.assertEqual(f["submitted_start_date"], "01/01/2024 00:00:00")
        self.assertEqual(f["csrfmiddlewaretoken"], "tok")


class Listing(unittest.TestCase):

    def test_parse_listing(self):
        total, rows = efd.parse_listing(json.dumps(LISTING))
        self.assertEqual(total, 4)
        self.assertEqual(rows[0]["url"], "https://efdsearch.senate.gov/search/view/annual/aaaa-1111/")
        self.assertEqual(rows[0]["year"], "2025")
        self.assertEqual(rows[0]["filed"], "2026-05-15")
        self.assertEqual(rows[2]["kind"], "paper")
        self.assertTrue(rows[3]["amended"])
        self.assertFalse(rows[0]["amended"])

    def test_latest_per_senator_and_year(self):
        _, rows = efd.parse_listing(LISTING)
        got = efd.latest(rows + [dict(rows[0], filed="2026-07-01", url="u-amended")])
        doe = sorted((r["year"], r["url"]) for r in got if r["last"] == "Doe")
        self.assertEqual(doe, [("2024", "https://efdsearch.senate.gov/search/view/annual/aaaa-0000/"),
                               ("2025", "u-amended")])


class Report(unittest.TestCase):

    def setUp(self):
        _, rows = efd.parse_listing(LISTING)
        self.report = rows[0]
        self.rows = efd.parse_report(REPORT, self.report, "D000001")

    def by(self, word):
        return [r for r in self.rows if word in (r["category"] or "")]

    def test_parts_found(self):
        titles = [(n, t) for n, t, _, _ in efd.parts(REPORT)]
        self.assertEqual(titles[:3], [("1", "Honoraria Payments"),
                                      ("2", "Earned and Non-Investment Income"), ("3", "Assets")])
        self.assertIn(("4b", "Transactions"), titles)

    def test_report_filed_row(self):
        filed = self.by("Report filed")
        self.assertEqual(len(filed), 1)
        self.assertEqual(filed[0]["text"], "Annual report for 2025")
        self.assertIsNone(filed[0]["role"])
        self.assertEqual(filed[0]["declared"], "2026-05-15")
        self.assertEqual(filed[0]["member_ref"], "aaaa-1111")

    def test_family_rule(self):
        text = " ".join((r["text"] or "") + " " + (r["role"] or "") for r in self.rows)
        self.assertNotIn("Acme", text)               # the spouse's salary
        self.assertNotIn("home loan", text)          # joint
        self.assertNotIn("College savings", text)    # the dependent child's
        self.assertNotIn("spouse", text.lower())     # an entry naming the spouse

    def test_assets(self):
        assets = self.by("Assets")
        self.assertEqual(len(assets), 1)
        self.assertEqual(assets[0]["category"], "Part 3: Assets and unearned income")
        self.assertEqual(assets[0]["text"], "Vanguard 500 Index Fund [Mutual Funds]")
        self.assertEqual(assets[0]["role"], "value $15,001 - $50,000")

    def test_income_and_positions(self):
        income = self.by("Earned")
        self.assertEqual(len(income), 1)
        self.assertEqual(income[0]["text"], "Salary")
        self.assertIn("State University", income[0]["role"])
        pos = self.by("Positions")
        self.assertEqual(len(pos), 1)
        self.assertIn("Pro-Life Trust", pos[0]["role"])

    def test_transactions_not_read(self):
        self.assertFalse(any("Sold shares" in (r["text"] or "") for r in self.rows))
        self.assertFalse(self.by("Transaction"))

    def test_travel_dates(self):
        trip = self.by("Travel")
        self.assertEqual(len(trip), 1)
        self.assertEqual((trip[0]["start"], trip[0]["end"]), ("2025-03-02", "2025-03-05"))
        self.assertIn("Family Policy Council", trip[0]["role"])

    def test_paper_filing(self):
        _, rows = efd.parse_listing(LISTING)
        got = efd.parse_report(None, rows[2], "P000001")
        self.assertEqual(len(got), 1)
        self.assertIn("paper filing", got[0]["role"])


class Matching(unittest.TestCase):

    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.execute("CREATE TABLE us_members (bioguide TEXT, name TEXT, party TEXT, state TEXT, "
                          "district TEXT, chamber TEXT, lis_id TEXT, as_of TEXT, first_seen TEXT, "
                          "last_seen TEXT)")
        for b, n in [("D000001", "Jane Doe"), ("P000001", "John Public"), ("S000033", "Bernard Sanders"),
                     ("H000001", "Martin Heinrich"), ("H000002", "Kate Heinrich")]:
            self.conn.execute("INSERT INTO us_members (bioguide, name, chamber, last_seen) "
                              "VALUES (?,?,'senate','2026-11-20')", (b, n))
        self.keys = efd.senate_keys(self.conn)

    def test_match(self):
        self.assertEqual(efd.match({"first": "Jane", "last": "Doe"}, self.keys), "D000001")
        self.assertEqual(efd.match({"first": "John Q.", "last": "Public"}, self.keys), "P000001")
        # A first name the store spells otherwise: the one Senator of that name.
        self.assertEqual(efd.match({"first": "Bernie", "last": "Sanders"}, self.keys), "S000033")
        self.assertEqual(efd.match({"first": "Martin", "last": "Heinrich"}, self.keys), "H000001")
        self.assertIsNone(efd.match({"first": "Mo", "last": "Heinrich"}, self.keys))
        self.assertIsNone(efd.match({"first": "No", "last": "Body"}, self.keys))
        # The listing's 'Justice, II' and a middle name.
        self.conn.execute("INSERT INTO us_members (bioguide, name, chamber, last_seen) "
                          "VALUES ('J000312','Jim Justice','senate','2026-11-20')")
        keys = efd.senate_keys(self.conn)
        self.assertEqual(efd.match({"first": "James Conley", "last": "Justice, II"}, keys), "J000312")


class Run(unittest.TestCase):
    """The tool: listing, matching, incremental reads, the store's rows."""

    def test_main(self):
        import us_senate_efd as tool
        tmp = tempfile.mkdtemp()
        dbp = os.path.join(tmp, "t.db")
        conn = sqlite3.connect(dbp)
        conn.execute("CREATE TABLE us_members (bioguide TEXT, name TEXT, party TEXT, state TEXT, "
                     "district TEXT, chamber TEXT, lis_id TEXT, as_of TEXT, first_seen TEXT, "
                     "last_seen TEXT)")
        conn.execute("INSERT INTO us_members (bioguide, name, chamber, last_seen) VALUES "
                     "('D000001','Jane Doe','senate','2026-11-20'), "
                     "('P000001','John Public','senate','2026-11-20')")
        conn.commit()
        conn.close()
        _, listing = efd.parse_listing(LISTING)

        class Client:
            fetched = []

            def get_text(self, url, feed, slug, archive=True, **kw):
                assert archive is False
                self.fetched.append(url)
                return REPORT

        client = Client()
        with mock.patch.object(tool, "session", return_value=(client, [], SEARCH)), \
                mock.patch.object(tool, "listing", return_value=listing), \
                mock.patch("builtins.print"):
            self.assertEqual(tool.main(["--db", dbp, "--date", "2026-11-25"]), 0)
            self.assertEqual(client.fetched, ["https://efdsearch.senate.gov/search/view/annual/aaaa-1111/"])
            # Read again: nothing fetched, the rows kept.
            client.fetched = []
            self.assertEqual(tool.main(["--db", dbp, "--date", "2026-12-02"]), 0)
            self.assertEqual(client.fetched, [])
        conn = sqlite3.connect(dbp)
        rows = conn.execute("SELECT member_key, category FROM mi_interests WHERE source='us-efd'").fetchall()
        self.assertIn(("P000001", "Report filed"), rows)
        self.assertIn(("D000001", "Part 3: Assets and unearned income"), rows)
        # Report filed, income, the asset, the trip, the position.
        self.assertEqual(len([r for r in rows if r[0] == "D000001"]), 5)
        run = conn.execute("SELECT full_ran, note FROM mi_runs WHERE source='us-efd'").fetchone()
        self.assertEqual(run[0], "2026-12-02")

    def test_refused_is_a_gap(self):
        import us_senate_efd as tool
        from src.http import FetchError
        out = []
        with mock.patch.object(tool, "session", side_effect=FetchError("u", "f", "s", 1, "403")), \
                mock.patch("builtins.print", side_effect=lambda *a: out.append(" ".join(map(str, a)))):
            self.assertEqual(tool.main(["--db", ":memory:"]), 1)
        self.assertTrue(any("[gap] us-efd" in o for o in out))


class Notices(unittest.TestCase):

    def test_source_line_carries_the_law(self):
        line = mi.SOURCE_LINES["us-efd"]
        self.assertIn("13107(c)", line)
        self.assertIn("never used in a donation ask", line)
        self.assertIn("us-efd", mi.SOURCE_NAMES)


if __name__ == "__main__":
    unittest.main()
