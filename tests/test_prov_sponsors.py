"""prov_names.link_sponsors: a bill's printed sponsor linked to its member."""

import io
import json
import os
import sqlite3
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src import prov_names as pn  # noqa: E402
from src import prov_store as ps  # noqa: E402


def store():
    conn = sqlite3.connect(":memory:")
    ps.ensure_schema(conn)
    people = [
        ("nahanni-fontaine", "Nahanni Fontaine", "Fontaine", "Nahanni", 43, "2023-10-03", None),
        ("andrew-smith", "Andrew Smith", "Smith", "Andrew", 42, "2016-04-19", "2023-10-03"),
        ("bernadette-smith", "Bernadette Smith", "Smith", "Bernadette", 42, "2017-06-13", None),
        ("bernadette-smith", "Bernadette Smith", "Smith", "Bernadette", 43, "2023-10-03", None),
        ("megan-mitton", "Megan Mitton", "Mitton", "Megan", 59, "2018-09-24", None),
        ("brian-gallant", "Brian Gallant", "Gallant", "Brian", 58, "2014-09-22", None),
        ("jennifer-stevens", "Jennifer Stevens", "Stevens", "Jennifer", 43, "2022-06-02", None),
    ]
    for key, name, sur, given, leg, start, end in people:
        ps.upsert_member(conn, "mb", key, name=name, surname=sur, given=given)
        conn.execute("INSERT INTO prov_member_terms (prov, member_key, legislature, party, "
                     "riding, start, end, source) VALUES ('mb',?,?,?,?,?,?,'roster')",
                     (key, leg, "NDP", "Somewhere", start, end))
    return conn


def bill(conn, key, leg, sponsor, first=None, sponsor_key=None):
    stages = [{"stage": "First Reading", "date": first}] if first else []
    ps.store_bill(conn, {"bill_key": key, "prov": "mb", "legislature": leg, "number": key[-3:],
                         "sponsor": sponsor, "sponsor_key": sponsor_key, "stages": stages})


def key_of(conn, key):
    return conn.execute("SELECT sponsor_key FROM prov_bills WHERE bill_key=?", (key,)).fetchone()[0]


class LinkSponsorsTests(unittest.TestCase):
    def run_link(self, conn):
        return pn.link_sponsors(conn, "mb", log=io.StringIO().write,
                                resolver=pn.Resolver.from_conn(conn, "mb"))

    def test_honorific_forms_link_to_the_one_member(self):
        conn = store()
        bill(conn, "mb-43-1/200", 43, "MLA Fontaine", "2024-03-07")
        bill(conn, "mb-43-1/201", 43, "Hon. Minister Fontaine", "2024-03-07")
        bill(conn, "mb-43-1/202", 43, "Ms. Fontaine")
        out = self.run_link(conn)
        self.assertEqual(out, {"sponsors_linked": 3, "sponsors_unlinked": 0})
        for k in ("mb-43-1/200", "mb-43-1/201", "mb-43-1/202"):
            self.assertEqual(key_of(conn, k), "nahanni-fontaine")

    def test_a_vote_stands_for_a_missing_term(self):
        conn = store()
        ps.upsert_member(conn, "mb", "wade-mac", name="Wade MacLauchlan", surname="MacLauchlan", given="Wade")
        conn.execute("INSERT INTO prov_divisions (division_key, prov, legislature, kind) VALUES ('d','mb',41,'recorded')")
        conn.execute("INSERT INTO prov_votes (division_key, position, ordinal, raw_label, member_key) "
                     "VALUES ('d','Yea',1,'MacLauchlan','wade-mac')")
        bill(conn, "mb-41-1/300", 41, "Hon. Wade MacLauchlan", "2015-06-04")
        bill(conn, "mb-40-1/301", 40, "Hon. Wade MacLauchlan", "2010-06-04")   # no vote there
        bill(conn, "mb-41-1/302", 41, "Hon. MacLauchlan", "2015-06-04")        # a surname alone
        self.run_link(conn)
        self.assertEqual([key_of(conn, "mb-" + k) for k in ("41-1/300", "40-1/301", "41-1/302")], ["wade-mac", None, None])

    def test_two_namesakes_sitting_that_day_stay_unlinked(self):
        conn = store()
        bill(conn, "mb-42-2/210", 42, "Mr. Smith", "2018-03-01")
        out = self.run_link(conn)
        self.assertEqual(out["sponsors_unlinked"], 1)
        self.assertIsNone(key_of(conn, "mb-42-2/210"))

    def test_the_first_reading_day_tells_namesakes_apart(self):
        conn = store()
        bill(conn, "mb-42-1/220", 42, "Mr. Smith", "2016-05-01")   # before Bernadette's by-election
        self.run_link(conn)
        self.assertEqual(key_of(conn, "mb-42-1/220"), "andrew-smith")

    def test_upper_case_surname_qc_and_nickname_bracket(self):
        conn = store()
        bill(conn, "mb-59-3/035", 59, "Megan MITTON", "2021-03-30")
        bill(conn, "mb-58-1/010", 58, "Brian GALLANT, Q.C.", "2015-01-01")
        bill(conn, "mb-43-1/099", 43, "Stevens, Jennifer (Jennie)", "2023-01-01")
        self.run_link(conn)
        self.assertEqual(key_of(conn, "mb-59-3/035"), "megan-mitton")
        self.assertEqual(key_of(conn, "mb-58-1/010"), "brian-gallant")
        self.assertEqual(key_of(conn, "mb-43-1/099"), "jennifer-stevens")

    def test_unknown_name_and_wrong_legislature_stay_unlinked(self):
        conn = store()
        bill(conn, "mb-43-1/300", 43, "Mr. Nobody", "2024-01-01")
        bill(conn, "mb-41-1/301", 41, "Ms. Fontaine", "2017-01-01")
        self.run_link(conn)
        self.assertIsNone(key_of(conn, "mb-43-1/300"))
        self.assertIsNone(key_of(conn, "mb-41-1/301"))

    def test_a_key_already_set_is_never_changed(self):
        conn = store()
        bill(conn, "mb-43-1/400", 43, "Ms. Fontaine", "2024-01-01", sponsor_key="someone-else")
        out = self.run_link(conn)
        self.assertEqual(out, {"sponsors_linked": 0, "sponsors_unlinked": 0})
        self.assertEqual(key_of(conn, "mb-43-1/400"), "someone-else")

    def test_first_reading_prefers_the_first_reading_stage(self):
        self.assertEqual(pn.first_reading(json.dumps([
            {"stage": "Second Reading", "date": "2024-01-02"},
            {"stage": "First Reading", "date": "2024-01-05"}])), "2024-01-05")
        self.assertEqual(pn.first_reading("[]"), None)
        self.assertEqual(pn.first_reading(None), None)


if __name__ == "__main__":
    unittest.main()
