"""Ireland's length of service from the Oireachtas members API
(src/member_service.fetch_ie, spell_lines; src/ie_profiles.member_service;
23 October 2026: Chris, "Do whatever else is possible for parity"). Replies
abridged from api.oireachtas.ie/v1/members as read that day."""

import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import member_service as ms  # noqa: E402

MARTIN = "Micheál-Martin.D.1989-06-29"
CAHILL = "Michael-Cahill.D.2024-11-29"


def membership(house_no, start, end, parties, offices=(), committees=(), chamber="dail", seat="Cork South-Central"):
    ordinal = {34: "34th", 33: "33rd", 26: "26th", 25: "25th"}[house_no]
    return {"membership": {
        "dateRange": {"start": start, "end": end},
        "house": {"showAs": "{0} {1}".format(ordinal, "Dáil" if chamber == "dail" else "Seanad"),
                  "houseNo": str(house_no), "houseCode": chamber},
        "parties": [{"party": {"showAs": p, "partyCode": p.replace(" ", "_"),
                               "dateRange": {"start": a, "end": b}}} for p, a, b in parties],
        "represents": [{"represent": {"showAs": seat}}],
        "offices": [{"office": {"officeName": {"showAs": o}, "dateRange": {"start": a, "end": b}}}
                    for o, a, b in offices],
        "committees": [{"committeeID": i, "memberDateRange": {"start": a + " 00:00:00+00:00", "end": b},
                        "committeeName": [{"nameEn": n, "dateRange": {"start": "2025-05-01"}}]}
                       for i, (n, a, b) in enumerate(committees)]}}


def reply(*members):
    return {"head": {"counts": {"memberCount": len(members)}},
            "results": [{"member": {"memberCode": c, "fullName": n, "memberships": [m]}}
                        for c, n, m in members]}


HOUSES = {
    ("dail", 34): reply(
        (MARTIN, "Micheál Martin", membership(34, "2024-11-29", None, [("Fianna Fáil", "2024-11-29", None)],
                                              offices=[("Taoiseach", "2025-01-23", None)])),
        (CAHILL, "Michael Cahill", membership(34, "2024-11-29", None, [("Fianna Fáil", "2024-11-29", None)],
                                              committees=[("Joint Committee on Agriculture and Food",
                                                           "2026-04-21", None)], seat="Kerry"))),
    ("dail", 33): reply(
        (MARTIN, "Micheál Martin", membership(33, "2020-02-08", "2024-11-08",
                                              [("Fianna Fáil", "2020-02-08", "2024-11-08")],
                                              offices=[("Taoiseach", "2020-06-27", "2022-12-17")])),
        ("Someone-Else.D.2020-02-08", "Someone Else", membership(33, "2020-02-08", "2024-11-08", []))),
    ("dail", 26): reply(
        (MARTIN, "Micheál Martin", membership(26, "1989-06-29", "1992-11-05",
                                              [("Fianna Fáil", "1989-06-15", "1992-11-05")]))),
    # The 25th Dáil ended before anyone held first sat: the walk stops after it.
    ("dail", 25): reply(("Old-Member.D.1987-03-10", "Old Member",
                         membership(25, "1987-03-10", "1989-05-25", []))),
    ("seanad", 27): reply(),
    ("seanad", 26): reply(),
}


class FakeClient:
    def __init__(self):
        self.asked = []

    def get_json(self, url, feed, slug, **kw):
        chamber = url.split("chamber=")[1].split("&")[0]
        no = int(url.split("house_no=")[1].split("&")[0])
        self.asked.append((chamber, no))
        if chamber == "seanad" and no < 26:
            return {"results": [{"member": {"memberCode": "x", "memberships": [
                {"membership": {"dateRange": {"start": "1980-01-01", "end": "1981-01-01"}}}]}}]}
        return HOUSES.get((chamber, no)) or reply()


def store():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE ie_members (member_code TEXT PRIMARY KEY, name TEXT, house TEXT, house_no INTEGER)")
    conn.executemany("INSERT INTO ie_members VALUES (?,?,?,?)",
                     [(MARTIN, "Micheál Martin", "dail", 34), (CAHILL, "Michael Cahill", "dail", 34)])
    return ms.ensure(conn)


class IrishService(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        self.client = FakeClient()
        ms.collect(self.conn, self.client, "ie", "2026-10-23", log=lambda *a: None)
        self.svc = ms.load(self.conn, "ie")

    def test_the_walk_stops_at_the_first_house_before_anyone_held(self):
        dail = [n for c, n in self.client.asked if c == "dail"]
        self.assertEqual(dail[0], 34)
        self.assertEqual(dail[-1], 25)
        self.assertEqual(ms.ie_first_day(MARTIN), "1989-06-29")

    def test_every_membership_and_spell_of_a_member_held(self):
        s = self.svc["by_key"][MARTIN]
        self.assertEqual(sorted(p["term"] for p in s.periods), ["26th Dáil", "33rd Dáil", "34th Dáil"])
        self.assertEqual(sorted(x["kind"] for x in s.spells).count("office"), 2)
        self.assertNotIn("Someone-Else.D.2020-02-08", self.svc["by_key"])
        self.assertNotIn("Old-Member.D.1987-03-10", self.svc["by_key"])

    def test_lines_say_first_elected_offices_and_one_party(self):
        s = self.svc["by_key"][MARTIN]
        text = "\n".join(ms.lines("ie", s, self.svc["covers"], "2026-10-23") + ms.spell_lines(s, "2026-10-23"))
        self.assertIn("**Serving since:** 29 November 2024 (Dáil Éireann; 34th Dáil", text)
        self.assertIn("**First elected:** 1989", text)
        self.assertIn("**Terms served:** 3", text)
        self.assertIn("**Party:** Fianna Fáil (from 15 June 1989)", text)
        self.assertIn("Taoiseach (from 23 January 2025); Taoiseach (27 June 2020 to 17 December 2022)", text)
        c = self.svc["by_key"][CAHILL]
        self.assertIn("**Committees:** Joint Committee on Agriculture and Food (from 21 April 2026)",
                      "\n".join(ms.spell_lines(c, "2026-10-23")))

    def test_the_profile_carries_the_lines(self):
        from src import ie_profiles
        got = ie_profiles.member_service(self.conn, {MARTIN: 0}, "2026-10-23")
        self.assertEqual(list(got), [MARTIN])
        self.assertTrue(got[MARTIN][0].startswith("**Serving since:**"))
        self.assertEqual(ie_profiles.member_service(sqlite3.connect(":memory:"), {MARTIN: 0}, "2026-10-23"), {})


if __name__ == "__main__":
    unittest.main()
