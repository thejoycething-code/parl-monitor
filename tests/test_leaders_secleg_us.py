"""Parity for the leaders, the US (23 October 2026: Chris, parity for the
leaders): the American edition, which renders its own document
(tools/us_monitor.py), now carries the UK-style 'Secondary legislation'
block (src/country_countdown.secondary_leg_block, as src/digest.render_si);
and each House's receipt of a rule under the Congressional Review Act, read
from the Record's executive communications (src/us_cra.py), is the rule's
'laid' step (src/secondary_leg_sources/us.py)."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, secondary_leg as SL, us_cra  # noqa: E402
from src.secondary_leg_sources import us as sl_us  # noqa: E402
import us_monitor  # noqa: E402

TODAY = "2026-10-23"
QUIET = lambda *a: None  # noqa: E731


def store():
    return db.init_db(db.connect(":memory:"))


def rule(cc, n, steps, areas=(5,)):
    return SL.instrument("fr" if cc == "us" else "p2", "x-{0}".format(n), "Rule {0} on schools".format(n),
                         "Rule", steps, body="Education Department", url="https://example.org/{0}".format(n),
                         areas=list(areas), procedure="the procedure")


class EditionBlockTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()

    def test_us_block_lists_a_live_rule_with_its_procedure_and_status(self):
        SL.store(self.conn, "us", [rule("us", 1, [SL.step("proposed", "2026-10-05"),
                                                  SL.step("comment_closes", "2026-11-04")])], TODAY)
        (block,) = us_monitor.secondary_leg_blocks(self.conn, TODAY)
        self.assertIn("## Secondary legislation", block)
        self.assertIn("| Instrument | Procedure | Status | Issue |", block)
        self.assertIn("Rule 1 on schools", block)
        self.assertIn("the procedure", block)
        self.assertIn("comment period closes 2026-11-04", block)

    def test_no_block_without_instruments_on_our_ground(self):
        SL.store(self.conn, "us", [rule("us", 3, [SL.step("registered", "2026-10-21")], areas=(11,))], TODAY)
        self.assertEqual(us_monitor.secondary_leg_blocks(self.conn, TODAY), (None,))


HOUSE = """<html><body><pre>
                     EXECUTIVE COMMUNICATIONS, ETC.

       EC-4854. A letter from the Assistant Secretary, Department of State,
     transmitting Department Notification Number: RSAT 26-96; to the
     Committee on Foreign Affairs.
       EC-4861. A letter from the Assistant Secretary, Department of
     Education, transmitting the Department's final rule -- Title IX;
     Recodification [Docket No.: ED-2026-0001] (RIN: 1870-AA00) received
     October 5, 2026, pursuant to 5 U.S.C. 801(a)(1)(A); Public Law 104-121,
     Sec. 251; (110 Stat. 868); to the Committee on Education and Workforce.

                          ____________________
</pre></body></html>"""
SENATE = """<html><body><pre>
       EC-4957. A communication from the Deputy General Counsel, Department
     of Education, transmitting, pursuant to law, the report of a rule entitled
     ``Title IX; Recodification'' (RIN1870-AA00) received in the Office of the
     President of the [[Page S4985]] Senate on September 30, 2026; to the
     Committee on Health, Education, Labor, and Pensions.
</pre></body></html>"""
MODS = """<mods><relatedItem type="constituent" ID="id-CREC-2026-10-15-pt1-PgH6044-3"><titleInfo>
<title>EXECUTIVE COMMUNICATIONS, ETC.</title></titleInfo></relatedItem>
<relatedItem type="constituent" ID="id-CREC-2026-10-15-pt1-PgS4985-2"><titleInfo>
<title>EXECUTIVE AND OTHER COMMUNICATIONS</title></titleInfo></relatedItem>
<relatedItem type="constituent" ID="id-CREC-2026-10-15-pt1-PgH6040-1"><titleInfo>
<title>PRAYER</title></titleInfo></relatedItem></mods>"""


class CraReceiptsTests(unittest.TestCase):
    def test_each_houses_entries_give_the_rule_its_date_and_committee(self):
        (h,) = us_cra.parse_entries(us_cra.page_text(HOUSE), "House")
        self.assertEqual((h["ec_number"], h["title"], h["received"]),
                         ("EC-4861", "Title IX; Recodification", "2026-10-05"))
        self.assertEqual(h["committee"], "Education and Workforce")
        (s,) = us_cra.parse_entries(us_cra.page_text(SENATE), "Senate")
        self.assertEqual((s["title"], s["received"]), ("Title IX; Recodification", "2026-09-30"))
        self.assertEqual(s["committee"], "Health, Education, Labor, and Pensions")

    def test_the_days_communication_granules(self):
        self.assertEqual(us_cra.communication_granules(MODS),
                         [("CREC-2026-10-15-pt1-PgH6044-3", "House"), ("CREC-2026-10-15-pt1-PgS4985-2", "Senate")])

    def test_a_day_is_read_once_and_the_rule_is_laid_in_each_house(self):
        conn = store()
        conn.execute("INSERT INTO us_record_days (package_id, date, congress, status) VALUES "
                     "('CREC-2026-10-15', '2026-10-15', 119, 'read')")

        class Client:
            urls = []

            def get_bytes(self, url, *a, **k):
                self.urls.append(url)
                return (MODS if url.endswith("mods.xml") else HOUSE if "PgH" in url else SENATE).encode()
        client = Client()
        self.assertEqual(us_cra.read(conn, client, TODAY, log=QUIET), (1, 2, 0))
        self.assertEqual(us_cra.read(conn, client, TODAY, log=QUIET), (0, 0, 0))        # read once
        self.assertEqual(len(client.urls), 3)
        conn.execute("INSERT INTO us_fr_documents (document_number, doc_type, title, agencies, publication_date, "
                     "html_url, areas, matched_terms, tier, first_seen, last_seen) VALUES ('2026-19929', 'Rule', "
                     "'Title IX; Recodification', '[\"Education Department\"]', '2026-09-29', 'https://fr/x', '[4]', "
                     "'[]', 1, '2026-09-29', '2026-09-29')")
        got = sl_us.read(conn, None, TODAY, QUIET)
        (inst,) = [i for i in got.instruments if i["inst_id"] == "fr:2026-19929"]
        laid = sorted((s["house"], s["date"]) for s in inst["steps"] if s["step"] == "laid")
        self.assertEqual(laid, [("House", "2026-10-05"), ("Senate", "2026-09-30")])
        self.assertIn("2 receipt(s) by a House under the CRA joined", got.note)

    def test_a_receipt_before_the_rule_is_not_about_it(self):
        insts = {"fr:1": SL.instrument("fr", "1", "Rule X", "Rule", [SL.step("registered", "2026-10-01")])}
        insts["fr:1"]["fold_titles"] = ["rule x"]
        n = sl_us.attach_receipts(insts, [{"title": "Rule X", "received": "2025-01-01", "chamber": "House",
                                           "ec_number": "EC-1"}])
        self.assertEqual(n, 0)


if __name__ == "__main__":
    unittest.main()
