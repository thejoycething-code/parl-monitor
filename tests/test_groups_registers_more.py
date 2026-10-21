"""Cross-party groups and registers for more editions (UK-parity package 8,
21 October 2026, branch groups-registers-more): src/member_intel.py (CH, PL
groups) and src/member_registers.py. Fixtures saved from the live sources
that day and trimmed; the Swiss register's secretariat lines (a staff
member's name, telephone and e-mail) are made up, and one senator is added
to the Polish group (tests/fixtures/member_intel/)."""
import gzip
import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import member_intel as mi  # noqa: E402
from tests.test_country_agenda import FakeClient  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "member_intel")
QUIET = dict(log=lambda *a: None)


def text(name):
    with gzip.open(os.path.join(FIX, name), "rt", encoding="utf-8") as fh:
        return fh.read()


def store(*stmts):
    conn = mi.ensure(sqlite3.connect(":memory:"))
    for s in stmts:
        conn.execute(s)
    return conn


CH_MEMBERS = ("CREATE TABLE ch_members (person_number INTEGER PRIMARY KEY, first_name TEXT, "
              "last_name TEXT, canton TEXT, active INTEGER)")


class Switzerland(unittest.TestCase):
    def setUp(self):
        self.conn = store(CH_MEMBERS,
                          "INSERT INTO ch_members VALUES (4300, 'Laurent', 'Wehrli', 'VD', 1)",
                          "INSERT INTO ch_members VALUES (4301, 'Marc', 'Jost', 'BE', 1)",
                          "INSERT INTO ch_members VALUES (4302, 'Marianne', 'Binder-Keller', "
                          "'AG', 1)",
                          "INSERT INTO ch_members VALUES (9, 'Marc', 'Jost', 'ZH', 0)")

    def test_every_member_with_the_registers_office(self):
        rows = mi.parse_ch_register(text("ch-gruppen.txt.gz"), keys=mi.ch_keys(self.conn))
        self.assertEqual(len(rows), 18)
        self.assertEqual({r["group_name"] for r in rows}, {"Christ+Politik"})
        self.assertTrue(all(r["kind"] == "cross_party" for r in rows))
        offices = {r["name"]: r["role"] for r in rows if r["role"] != "Mitglied"}
        self.assertEqual(offices, {"Wehrli Laurent": "Président/e", "Jost Marc": "Vizepräsident/in"})
        keyed = {r["name"]: r["member_key"] for r in rows if r["member_key"]}
        self.assertEqual(keyed, {"Wehrli Laurent": "4300", "Jost Marc": "4301",
                                 "Binder-Keller Marianne": "4302"})

    def test_the_secretariat_is_never_a_row(self):
        rows = mi.parse_ch_register(text("ch-gruppen.txt.gz"))
        blob = json.dumps(rows)
        for s in ("Muster", "example.ch", "+41", "Beispielverein", "Musterstrasse"):
            self.assertNotIn(s, blob)

    def test_members_continue_over_a_page_break(self):
        rows = mi.parse_ch_register(text("ch-gruppen.txt.gz"))
        self.assertIn("Wehrli Laurent", {r["name"] for r in rows})       # on page 44

    def test_fetch_reads_both_registers_through_the_guard(self):
        import src.member_registers as mr
        reg = text("ch-gruppen.txt.gz")
        orig = mr.pdf_text
        mr.pdf_text = lambda raw: raw
        try:
            client = FakeClient({"robots.txt": "User-agent: *\nDisallow:\n",
                                 "gruppen-der-bundesversammlung.pdf": reg,
                                 "freundschaftsgruppe-bundesversammlung.pdf": reg.replace(
                                     "Christ+Politik", "Schweiz - Holy See")})
            got = mi.fetch_ch_groups(self.conn, client, "2026-10-21", **QUIET)
        finally:
            mr.pdf_text = orig
        self.assertEqual(set(got), {"ch-gruppen", "ch-freundschaftsgruppen"})
        rows, _, full, note = got["ch-gruppen"]
        self.assertEqual((len(rows), full, note), (18, True, "register as of 2026-10-05"))
        self.assertEqual(got["ch-freundschaftsgruppen"][0][0]["group_type"],
                         "Parlamentarische Freundschaftsgruppe")


class Poland(unittest.TestCase):
    def test_current_members_of_a_bilateral_group(self):
        rows = mi.parse_pl_bilateral(json.loads(text("pl-bilateral-532.json.gz")), 10)
        self.assertEqual(len(rows), 12)               # two ended memberships left out
        chair = rows[0]
        self.assertEqual((chair["member_key"], chair["name"], chair["role"], chair["start"]),
                         ("10/312", "Bartosz Romowicz", "przewodniczący", "2025-01-09"))
        self.assertEqual(chair["group_name"], "Polsko-Albańska Grupa Parlamentarna")
        senator = rows[-1]
        self.assertEqual((senator["member_key"], senator["name"]),
                         (None, "Piotr Masłowski (senator)"))

    def test_fetch_lists_then_reads_each_group(self):
        detail = json.loads(text("pl-bilateral-532.json.gz"))
        client = FakeClient({"bilateralGroups/532": detail,
                             "bilateralGroups": [{"id": 532, "name": detail["name"]}],
                             "/committees": []})
        got = mi.collect(store(), client, "pl", "2026-10-21", **QUIET)
        self.assertEqual(got, {"pl-committees": (0, 0), "pl-bilateralne": (12, 0)})
        self.assertFalse([u for u in client.asked if "www.sejm.gov.pl" in u])


class Flags(unittest.TestCase):
    def test_proposed_swiss_groups_on_our_ground(self):
        flags = mi.load_flags()
        for name, area in (("Christ+Politik", 8), ("Familienpolitik", 9), ("LGBTI", 4),
                           ("Menschenhandel", 12), ("Patientenverfügung und Selbstbestimmung", 2),
                           ("Sexuelle Gesundheit und Rechte", 3)):
            got = mi.flag(flags, "ch", name)
            self.assertIsNotNone(got, name)
            self.assertIn(area, got[0], name)
        self.assertIsNone(mi.flag(flags, "ch", "Bienen"))


if __name__ == "__main__":
    unittest.main()
