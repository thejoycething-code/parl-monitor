"""Clips to approve in the content engine (src/clip_suggest.py, tools/live_clip.py), 6 December 2026."""

import datetime
import json
import os
import sqlite3
import tempfile
import unittest

from src import clip_suggest as cs
from src import file_clips as fc
from tests.test_slack_clips import live_clip

AREAS = {1: "Abortion", 2: "Assisted dying", 9: "Marriage and family"}
TODAY = datetime.date(2026, 12, 6)
SHEET = "Decision-Maker,++,+,0,-,--,Target (Y/N)\n"


def store():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE be_speeches (speech_id TEXT, doc_id TEXT, date TEXT, chamber TEXT, debate TEXT, "
                 "speaker TEXT, party TEXT, role TEXT, excerpt TEXT, url TEXT, areas TEXT, tier INTEGER, "
                 "title_areas TEXT)")
    rows = [("b1", "2026-12-03", "Vermeersch, Wouter", "VB", "member", "We defend every unborn life", "[1]", 1, "[1]"),
            ("b2", "2026-12-03", "Lacroix, Anne", "PS", "member", "Euthanasia for minors must widen", "[2]", 2, "[]"),
            ("b3", "2026-12-02", "Peeters, Jan", "CD&V", "member", "Unplaced member", "[1]", 1, "[]"),
            ("b4", "2026-11-01", "Vermeersch, Wouter", "VB", "member", "Too old", "[1]", 1, "[]"),
            ("b5", "2026-12-04", "Minister, A", "MR", "Minister of Health", "A minister", "[1]", 1, "[]"),
            ("b6", "2026-12-04", "Lacroix, Anne", "PS", "member", "Placed on another issue only", "[9]", 1, "[]")]
    conn.executemany("INSERT INTO be_speeches (speech_id, date, speaker, party, role, excerpt, areas, tier, "
                     "title_areas) VALUES (?,?,?,?,?,?,?,?,?)", rows)
    return conn


def sheets(folder):
    with open(os.path.join(folder, "be-5ca-kamer-abortion.csv"), "w") as fh:
        fh.write(SHEET + "Wouter Vermeersch (VB),1,,,,,Y\nJan Peeters (CD&V),,,1,,,N\n")
    with open(os.path.join(folder, "be-5ca-kamer-assisted-dying.csv"), "w") as fh:
        fh.write(SHEET + "Anne Lacroix (PS),,,,,1,Y\n")


class Suggestions(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        sheets(self.tmp)
        self.routes = {"be": cs.ROUTES["be"]}

    def test_both_sides_placed_on_the_speech_issue_recent_members_only(self):
        got = cs.suggestions(store(), today=TODAY, folder=self.tmp, routes=self.routes, area_names=AREAS,
                             fetchers=["be_floor"])
        self.assertEqual([(s["who"], s["side"], s["issue"]) for s in got],
                         [("Wouter Vermeersch", "ally", "Abortion"), ("Anne Lacroix", "opponent", "Assisted dying")])
        first = got[0]
        self.assertEqual(first["ask"], "clip Wouter Vermeersch in the Belgian Chamber on 3 December 2026, all shapes")
        self.assertEqual((first["team"], first["place"], first["dated"], first["id"]), ("be", "De Kamer", "2026-12-03",
                                                                                         "be-b1"))
        self.assertGreater(first["score"], got[1]["score"])         # tier 1 and the title on the issue
        self.assertIn("+2 on Abortion", first["why"])

    def test_a_passing_mention_only_from_a_firm_member(self):
        conn = store()
        conn.execute("UPDATE be_speeches SET tier = 2 WHERE speech_id = 'b1'")
        with open(os.path.join(self.tmp, "be-5ca-kamer-abortion.csv"), "w") as fh:
            fh.write(SHEET + "Wouter Vermeersch (VB),,1,,,,Y\n")                  # + only
        got = cs.suggestions(conn, today=TODAY, folder=self.tmp, routes=self.routes, area_names=AREAS,
                             fetchers=["be_floor"])
        self.assertEqual([s["who"] for s in got], ["Anne Lacroix"])        # her -2 stands on a tier 2 mention

    def test_a_chamber_the_lane_cannot_cut_is_not_offered(self):
        self.assertEqual(cs.suggestions(store(), today=TODAY, folder=self.tmp, routes=self.routes, area_names=AREAS,
                                        fetchers=["us_floor"]), [])

    def test_a_missing_table_is_skipped(self):
        routes = {"hr": cs.ROUTES["hr"], "be": cs.ROUTES["be"]}
        got = cs.suggestions(store(), today=TODAY, folder=self.tmp, routes=routes, area_names=AREAS,
                             fetchers=["be_floor", "hr_floor"])
        self.assertEqual({s["country"] for s in got}, {"be"})

    def test_every_offered_chamber_routes_to_its_own_reader(self):
        """Each route's words name the parliament its reader answers to (src/file_clips.named_country)."""
        want = {"be_floor": "be", "it_floor": "it", "hu_floor": "hu", "mx_floor": "mx", "pl_floor": "pl",
                "ca_floor": "ca", "us_floor": "us", "sct_floor": "gb-sct"}
        for key, route in cs.ROUTES.items():
            ask = cs.ask_text("Jane Doe", route, TODAY)
            if route["fetcher"] in want:
                self.assertEqual(fc.named_country(ask), want[route["fetcher"]], ask)
                self.assertIn(route["fetcher"], fc.FETCHERS)
            elif route["fetcher"] == "describe":
                self.assertIsNone(fc.named_country(ask), ask)       # Westminster and the Oireachtas: describe()

    def test_names(self):
        self.assertEqual(cs.display_name("Zelić, Ivo"), "Ivo Zelić")
        self.assertEqual(cs.display_name("DEVIS DORI"), "Devis Dori")
        self.assertEqual(cs.name_key("Zelić, Ivo (HDZ) [AUTOMATIC]"), cs.name_key("IVO ZELIĆ"))
        self.assertEqual(cs.name_key("Ken O'Flynn (Independent Ireland) - Cork North-Central"), cs.name_key("Ken O'Flynn"))
        self.assertEqual(cs.name_key("Thomas H. Kean, Jr."), cs.name_key("Thomas H. Kean Jr. (R) - NJ-7"))
        self.assertEqual(cs.display_name("Thomas H. Kean, Jr."), "Thomas H. Kean, Jr.")
        self.assertEqual(cs.display_name("Constance, Angela"), "Angela Constance")


class Draft(unittest.TestCase):
    def test_draft_text_names_the_member_no_hashtags_opponents_claim(self):
        clip = {"member": {"name": "Anne Lacroix", "party": "PS"}, "quote": "Euthanasia for minors must widen",
                "link": "https://example.org/v?t=10", "post_credit": "Source: La Chambre"}
        sug = {"who": "Anne Lacroix", "place": "De Kamer", "side": "opponent", "title": "Euthanasia bill",
               "ask": "clip Anne Lacroix in the Belgian Chamber on 3 December 2026, all shapes"}
        d = cs.draft_text(clip, sug)
        self.assertTrue(d["facebook"].startswith("PS"))
        self.assertIn("claimed in the Belgian Chamber, Euthanasia bill:", d["facebook"])
        self.assertIn("Source: La Chambre", d["facebook"])
        self.assertIn("claims", d["x"])
        self.assertNotIn("#", d["facebook"] + d["x"])
        self.assertLessEqual(len(d["x"]), 280 + 60)
        self.assertEqual(d["title"], "Anne Lacroix, De Kamer")


    def test_the_record_line_on_the_issue_not_the_opening_words(self):
        """The Sejm demo, 6 December 2026: the cut opened on a jab at a heckler, not the speech's point."""
        clip = {"member": {"name": "Jerzy Meysztowicz", "party": "KO"}, "link": "https://sejm.gov.pl/x",
                "quote": "Panie marszałku, wysoka Izbo. Przede wszystkim apel do pana posła mejsty"}
        sug = {"who": "Jerzy Meysztowicz", "place": "Sejm", "side": "opponent", "title": "(agenda point not printed)",
               "ask": "clip Jerzy Meysztowicz in the Sejm, Poland on 2 December 2026, all shapes",
               "quote": "Jednak nie możemy patrzeć spokojnie na to, jak te weta uderzają w ustawę dotyczącą aborcji"}
        d = cs.draft_text(clip, sug)
        self.assertIn("aborcji", d["facebook"])
        self.assertIn("aborcji", d["x"])
        self.assertNotIn("mejsty", d["facebook"] + d["x"])
        self.assertIn("claimed in the Sejm:", d["facebook"])
        self.assertNotIn("not printed", d["facebook"])


class Lane(unittest.TestCase):
    def setUp(self):
        self.lc = live_clip()
        self.tmp = tempfile.mkdtemp()
        self.lc.LIVE = self.tmp

    def test_an_approved_suggestion_is_found_cut_stored_and_delivered(self):
        calls = []
        node = lambda *a: calls.append(a) or ([{"id": "sug-be-b1", "kind": "suggestion", "team": "be",
                                               "ask": "clip Wouter Vermeersch in the Belgian Chamber on 3 December "
                                                      "2026, all shapes", "speaker": "Wouter Vermeersch"}]
                                              if a[0] == "list" else {"ok": True})
        seen = {}

        def fetched(tag, conn):
            seen["text"] = tag["text"]
            return {"kind": "be-chamber", "found": "his speech at 14:05", "member": {"name": "Wouter Vermeersch"}}

        def cut(req, *a, **k):
            seen["req"] = req
            return {"files": {"vertical": "/v.mp4", "portrait": "/p.mp4", "landscape": "/l.mp4"},
                    "member": {"name": "Wouter Vermeersch", "party": "Vlaams Belang"}, "quote": "Every unborn life",
                    "link": "https://www.lachambre.be/v"}
        orig = fc.fetched
        fc.fetched = fetched
        try:
            done = self.lc.engine_requests({}, {}, None, None, None, node=node, cut=cut, log=lambda *a: None)
        finally:
            fc.fetched = orig
        self.assertEqual(done, [("sug-be-b1", "ready")])
        self.assertIn("Belgian Chamber", seen["text"])
        self.assertEqual((seen["req"]["kind"], seen["req"]["from"]), ("be-chamber", "engine"))
        self.assertEqual([c[:4] for c in calls if c[0] == "upload"],
                         [("upload", "sug-be-b1", "be", "reel"), ("upload", "sug-be-b1", "be", "facebook"),
                          ("upload", "sug-be-b1", "be", "x")])
        deliver = [c for c in calls if c[0] == "deliver"][0]
        self.assertEqual(deliver[1:3], ("sug-be-b1", "/p.mp4"))
        draft = json.load(open(deliver[3]))
        self.assertEqual(draft["found"], "his speech at 14:05")
        self.assertIn("Every unborn life", draft["facebook"])

    def test_a_failed_find_marks_the_suggestion_failed_with_the_reason(self):
        calls = []
        node = lambda *a: calls.append(a) or ([{"id": "sug-x", "kind": "suggestion", "team": "be",
                                               "ask": "clip Nobody in the Belgian Chamber on 3 December 2026"}]
                                              if a[0] == "list" else {"ok": True})

        def find_none(*a, **k):
            raise ValueError("No speech by Nobody that day.")
        orig = self.lc.engine_find
        self.lc.engine_find = find_none
        try:
            done = self.lc.engine_requests({}, {}, None, None, None, node=node, cut=lambda *a, **k: {}, log=lambda *a: None)
        finally:
            self.lc.engine_find = orig
        self.assertEqual(done, [("sug-x", "failed")])
        self.assertEqual(calls[-1], ("mark", "sug-x", "failed", "No speech by Nobody that day."))

    def test_ranked_suggestions_at_most_hourly(self):
        self.lc._RANKED["at"] = 0.0
        orig = cs.suggestions
        cs.suggestions = lambda conn, **k: [{"id": "be-b1"}]
        try:
            self.assertEqual(self.lc.ranked_suggestions(object(), now=10_000.0), [{"id": "be-b1"}])
            self.assertEqual(self.lc.ranked_suggestions(object(), now=10_100.0), [])
            self.assertEqual(self.lc.ranked_suggestions(None, now=99_999.0), [])
        finally:
            cs.suggestions = orig


if __name__ == "__main__":
    unittest.main()
