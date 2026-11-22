"""Registers of interests where the editions were short (23 October 2026:
Chris, 'source the data where we are short'; branch tier2-registers).

Austria's § 9 BezBegrBVG lists (src/member_registers.py fetch_at): the
Parliament's own JSON of each chamber's page, saved that day and trimmed to
three members (tests/fixtures/member_intel/at-unvtrans-*.json.gz). One item
naming a husband is made up, to test the family rule."""
import gzip
import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import member_intel as mi  # noqa: E402
from src import member_registers as mr  # noqa: E402
from tests.test_country_agenda import FakeClient  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "member_intel")


def load(name):
    with gzip.open(os.path.join(FIX, name), "rt", encoding="utf-8") as fh:
        return json.load(fh)


class Austria(unittest.TestCase):
    def test_nationalrat_rows_by_section(self):
        rows = mr.parse_at_unvtrans(load("at-unvtrans-nr.json.gz"), "NR")
        self.assertEqual({r["member_key"] for r in rows}, {"30688", "14835"})
        auer = [r for r in rows if r["member_key"] == "30688"]
        z1 = [r for r in auer if r["category"].endswith("Z 1")]
        self.assertEqual(len(z1), 6)
        self.assertEqual(z1[0]["text"],
                         "Volkshilfe LebensART GmbH, Glimpfingerstr. 48 4020 Linz, FN 320759 f")
        self.assertEqual((z1[0]["role"], z1[0]["paid"]),
                         ("Aufsichtsratsvorsitzende", "keine Vermögensvorteile"))
        z2 = [r for r in auer if r["category"].endswith("Z 2")]
        self.assertEqual([(r["text"], r["role"], r["paid"]) for r in z2],
                         [("Stadt Steyr", "Stadträtin", "Vermögensvorteile (lit. c)")])
        self.assertEqual(auer[0]["name"], "Mag. Katrin Auer")
        self.assertEqual(auer[0]["declared"], "2026-06-11")
        self.assertEqual(auer[0]["url"],
                         "https://www.parlament.gv.at/person/unvtrans/BezBegrBVGPar9-NR.html")

    def test_income_category_kept_and_pending_years_not(self):
        rows = mr.parse_at_unvtrans(load("at-unvtrans-nr.json.gz"), "NR")
        income = [r for r in rows if r["member_key"] == "30688" and "Einkommen" in r["category"]]
        self.assertTrue(income)
        self.assertTrue(all(r["paid"][0] in "12345" for r in income))
        self.assertFalse(any("Meldefrist" in r["text"] for r in rows))
        self.assertEqual(income[0]["start"][-6:], "-01-01")

    def test_family_item_never_stored(self):
        rows = mr.parse_at_unvtrans(load("at-unvtrans-nr.json.gz"), "NR")
        self.assertNotIn("Ehemann", json.dumps(rows, ensure_ascii=False))
        self.assertEqual(len([r for r in rows if r["member_key"] == "14835"]), 10)

    def test_bundesrat_and_keys(self):
        rows = mr.parse_at_unvtrans(load("at-unvtrans-br.json.gz"), "BR")
        self.assertEqual({r["name"] for r in rows}, {"Nikolaus Amhof"})
        self.assertEqual(rows[0]["url"][-7:], "BR.html")
        self.assertEqual(mr.parse_at_unvtrans(load("at-unvtrans-br.json.gz"), "BR", keys={"1"}), [])

    def test_fetch_two_requests_one_source(self):
        conn = mi.ensure(sqlite3.connect(":memory:"))
        conn.execute("CREATE TABLE at_members (pad TEXT, name TEXT)")
        conn.executemany("INSERT INTO at_members VALUES (?, ?)",
                         [("30688", "Auer"), ("33457", "Amhof")])
        client = FakeClient({"robots.txt": "User-agent: *\nDisallow: /dokument/XXV/\n",
                             "BezBegrBVGPar9-NR": load("at-unvtrans-nr.json.gz"),
                             "BezBegrBVGPar9-BR": load("at-unvtrans-br.json.gz")})
        got = mr.fetch_at(conn, client, "2026-10-23", log=lambda *a: None)
        groups, interests, full, _note = got[mr.AT_SOURCE]
        self.assertEqual(groups, [])
        self.assertTrue(full)
        self.assertEqual({r["member_key"] for r in interests}, {"30688", "33457"})
        asked = [u for u in client.asked if "robots" not in u]
        self.assertEqual(len(asked), 2)
        self.assertTrue(all(u.endswith("?json=TRUE") for u in asked))


if __name__ == "__main__":
    unittest.main()
