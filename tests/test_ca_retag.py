"""The additive Canadian retag (tools/ca_retag.py). No network."""

import importlib.util
import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import ca_store, db, filter as filt  # noqa: E402

spec = importlib.util.spec_from_file_location("ca_retag", os.path.join(ROOT, "tools", "ca_retag.py"))
rt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rt)
TAX = filt.load_taxonomy(rt.TAXONOMY)
WL = filt.load_watchlist(rt.WATCHLIST)


def store():
    conn = sqlite3.connect(":memory:")
    db.init_db(conn)
    return ca_store.ensure_schema(conn)


class RetagTests(unittest.TestCase):
    def test_a_petition_gains_an_area_and_keeps_the_ones_it_had(self):
        conn = store()
        conn.execute("INSERT INTO ca_petitions (petition_id, category, keywords, prayer, areas, "
                     "matched_terms, tier) VALUES (?,?,?,?,?,?,?)",
                     ("e-4000", "Foreign affairs", json.dumps(["China"]),
                      "We call on the Government to act against forced organ harvesting in China.",
                      json.dumps([7]), json.dumps(["kept term"]), 2))
        # floor=0: the stored 7 is deliberately one the re-match cannot see.
        changes = rt.retag(conn, TAX, WL, log=lambda *a: None, floor=0)
        self.assertEqual([(c[0], c[1], c[2]) for c in changes], [("ca_petitions", "e-4000", [13])])
        areas, terms = conn.execute("SELECT areas, matched_terms FROM ca_petitions").fetchone()
        self.assertEqual(json.loads(areas), [7, 13], "7 was earned from text the retag may not see")
        self.assertIn("kept term", json.loads(terms))

    def test_nothing_is_ever_removed(self):
        conn = store()
        conn.execute("INSERT INTO ca_bills (bill_key, parliament, session, number, long_title, "
                     "areas, tier) VALUES ('45-1/C-2', 45, 1, 'C-2', 'An Act about fisheries', "
                     "'[2]', 1)")
        self.assertEqual(rt.retag(conn, TAX, WL, log=lambda *a: None, floor=0), [])
        self.assertEqual(conn.execute("SELECT areas FROM ca_bills").fetchone()[0], "[2]")

    def test_a_senate_vote_is_read_with_its_bills_long_title(self):
        """ca_rollcalls.reclassify reads the subject alone, which is why it is not used."""
        conn = store()
        conn.execute("INSERT INTO ca_bills (bill_key, parliament, session, number, long_title) "
                     "VALUES ('45-1/S-9', 45, 1, 'S-9', 'An Act to amend the Criminal Code "
                     "(medical assistance in dying)')")
        conn.execute("INSERT INTO ca_divisions (division_key, chamber, parliament, session, number, "
                     "subject, bill_number, areas) VALUES ('senate-45-1-7', 'senate', 45, 1, 7, "
                     "'Third reading of Bill S-9', 'S-9', '[]')")
        added = {c[1]: c[2] for c in rt.retag(conn, TAX, WL, log=lambda *a: None)}
        self.assertIn(2, added.get("senate-45-1-7", []))

    def test_a_gated_table_that_does_not_reproduce_its_tags_writes_nothing(self):
        """The trust check: stored areas the re-match cannot reproduce mean
        the retag is not reading what the collector read."""
        conn = store()
        for n in range(3):
            conn.execute("INSERT INTO ca_bills (bill_key, parliament, session, number, long_title, "
                         "areas) VALUES (?, 45, 1, ?, 'An Act about fisheries', '[4]')",
                         ("45-1/C-%d" % n, "C-%d" % n))
        conn.execute("INSERT INTO ca_petitions (petition_id, category, keywords, prayer, areas) "
                     "VALUES ('e-1', 'Foreign affairs', '[]', 'End forced organ harvesting.', '[]')")
        with self.assertRaises(rt.Untrusted):
            rt.retag(conn, TAX, WL, log=lambda *a: None)
        self.assertEqual(conn.execute("SELECT areas FROM ca_petitions").fetchone()[0], "[]")

    def test_the_gazette_is_reported_not_gated(self):
        conn = store()
        conn.execute("INSERT INTO ca_gazette_items (item_key, issue_key, title, excerpt, areas, "
                     "matched_on) VALUES ('u', 'p2-2020-01-01', 'Regulations Amending X', "
                     "'a passage of the body', '[4]', 'body')")
        said = []
        rt.retag(conn, TAX, WL, log=said.append)
        self.assertTrue(any("reported, not gated" in m for m in said))

    def test_a_dry_run_writes_nothing(self):
        conn = store()
        conn.execute("INSERT INTO ca_speeches (speech_id, sitting_key, text, subject, areas) "
                     "VALUES ('1', '45-1-1', 'Forced organ harvesting must end.', 'Petitions', '[]')")
        self.assertEqual(len(rt.retag(conn, TAX, WL, dry_run=True, log=lambda *a: None)), 1)
        self.assertEqual(conn.execute("SELECT areas FROM ca_speeches").fetchone()[0], "[]")


if __name__ == "__main__":
    unittest.main()



class BillKeyRetagTests(unittest.TestCase):
    """3 Oct 2026: the v1.15 Canadian retag refused (ca_divisions 91.8%)
    because the collectors honour a watched bill KEY and the retag did not."""

    def test_the_retag_applies_bill_key_areas(self):
        src = open(os.path.join(ROOT, "tools", "ca_retag.py"), encoding="utf-8").read()
        body = src[src.index("def _rows("):src.index("ca_bills", src.index("def _rows(") + 400)]
        self.assertIn("add_bill_key_areas", body)


class AreaCorrectionTests(unittest.TestCase):
    """Roxanne's Law (40-3/C-510, coerced abortion) was filed under area 2,
    assisted dying, on the word "coercion". A reviewed correction
    (config/ca_area_corrections.yaml) makes it area 1 and not area 2, on the
    bill and its divisions only (8 October 2026)."""

    SUBJECT = "2nd reading of Bill C-510, An Act to amend the Criminal Code (coercion)"

    def c510(self, conn, areas="[2]"):
        conn.execute("INSERT INTO ca_bills (bill_key, parliament, session, number, long_title, short_title, "
                     "areas, matched_terms, tier) VALUES ('40-3/C-510', 40, 3, 'C-510', "
                     "'An Act to amend the Criminal Code (coercion)', 'An Act to Prevent Coercion of "
                     "Pregnant Women to Abort (Roxanne''s Law)', ?, '[\"coercion\"]', 2)", (areas,))
        conn.execute("INSERT INTO ca_divisions (division_key, chamber, parliament, session, number, subject, "
                     "bill_number, areas, matched_terms, tier) VALUES ('commons-40-3-151', 'commons', 40, 3, "
                     "151, ?, 'C-510', ?, '[\"coercion\"]', 2)", (self.SUBJECT, areas))

    def test_the_classifier_files_it_under_abortion_only(self):
        ro = _load_tool("ca_rollcalls")
        self.assertEqual(ro.classify_division(TAX, WL, self.SUBJECT, 40, 3, "C-510").issue_areas, [1])
        # the same words on any other bill are untouched: "coercion" still reads area 2
        self.assertEqual(ro.classify_division(TAX, WL, self.SUBJECT, 41, 1, "C-510").issue_areas, [2])
        res = ca_store.correct_areas(filt.filter_item(TAX, WL, "An Act to amend the Criminal Code (coercion)"),
                                     40, 3, "C-510")
        self.assertEqual(res.issue_areas, [1])
        self.assertIn("corrected:40-3/C-510", res.watchlist_hits)

    def test_the_retag_corrects_the_stored_rows_and_nothing_else(self):
        conn = store()
        self.c510(conn)
        conn.execute("INSERT INTO ca_bills (bill_key, parliament, session, number, long_title, areas, tier) "
                     "VALUES ('45-1/C-260', 45, 1, 'C-260', 'An Act to amend the Criminal Code (medical "
                     "assistance in dying — protection against coercion)', '[2]', 1)")
        changes = rt.retag(conn, TAX, WL, log=lambda *a: None)
        self.assertEqual(sorted((c[0], c[1], c[2], c[4]) for c in changes),
                         [("ca_bills", "40-3/C-510", [1], [2]), ("ca_divisions", "commons-40-3-151", [1], [2])])
        got = dict(conn.execute("SELECT bill_key, areas FROM ca_bills").fetchall())
        self.assertEqual(got, {"40-3/C-510": "[1]", "45-1/C-260": "[2]"})
        self.assertEqual(conn.execute("SELECT areas FROM ca_divisions").fetchone()[0], "[1]")
        terms = json.loads(conn.execute("SELECT matched_terms FROM ca_divisions").fetchone()[0])
        self.assertIn("corrected:40-3/C-510", terms)
        # a second retag finds nothing to do
        self.assertEqual(rt.retag(conn, TAX, WL, log=lambda *a: None), [])

    def test_the_trust_check_does_not_count_a_corrected_area_as_lost(self):
        conn = store()
        self.c510(conn)
        conn.execute("INSERT INTO ca_divisions (division_key, chamber, parliament, session, number, subject, "
                     "areas) VALUES ('commons-44-1-646', 'commons', 44, 1, 646, '3rd reading of Bill C-62, An "
                     "Act to amend An Act to amend the Criminal Code (medical assistance in dying), No. 2', '[2]')")
        said = []
        rt.retag(conn, TAX, WL, dry_run=True, log=said.append)      # 1 of 2 would be under the floor
        self.assertTrue(any("ca_divisions" in m and "1/1" in m for m in said), said)


class SpeechCorrectionTests(unittest.TestCase):
    """The C-510 debates (1 November and 13 December 2010): speeches carrying
    area 2 for the word "coercion" lose it (Christopher, 8 October 2026:
    "Remove the tag."). Only that debate's speeches; nothing is added."""

    def speech(self, conn, sid, key, subject, bill, text, areas):
        conn.execute("INSERT INTO ca_speeches (speech_id, sitting_key, subject, bill_number, text, areas, "
                     "matched_terms) VALUES (?,?,?,?,?,?,?)",
                     (sid, key, subject, bill, text, areas, json.dumps(["abortion", "coercion"])))

    def test_only_the_c510_debate_loses_area_2(self):
        conn = store()
        text = ("This bill protects a pregnant woman from coercion to have an abortion. "
                "No woman should face an abortion she does not want.")
        short = "An Act to Prevent Coercion of Pregnant Women to Abort (Roxanne\u2019s Law)"
        self.speech(conn, "a", "40-3-91", short, None, text, "[1, 2]")            # 1 Nov 2010, no bill number
        self.speech(conn, "b", "40-3-116", "Criminal Code", "C-510", text, "[1, 2]")  # 13 Dec 2010
        self.speech(conn, "c", "45-1-20", "Criminal Code", "C-260", text, "[1, 2]")   # another debate
        self.speech(conn, "d", "41-1-5", short, None, text, "[1, 2]")             # another session
        changes = rt.retag(conn, TAX, WL, log=lambda *a: None)
        self.assertEqual(sorted((c[1], c[4]) for c in changes if len(c) > 4), [("a", [2]), ("b", [2])])
        got = dict(conn.execute("SELECT speech_id, areas FROM ca_speeches").fetchall())
        self.assertEqual(got, {"a": "[1]", "b": "[1]", "c": "[1, 2]", "d": "[1, 2]"})
        self.assertIn("corrected:40-3/C-510",
                      json.loads(conn.execute("SELECT matched_terms FROM ca_speeches WHERE speech_id='b'").fetchone()[0]))
        self.assertEqual([c for c in rt.retag(conn, TAX, WL, log=lambda *a: None) if c[0] == "ca_speeches"], [])

    def test_the_collector_path(self):
        self.assertEqual(ca_store.correct_speech_areas([1, 2], ["coercion"], "40-3-116", "C-510", "Criminal Code"),
                         ([1], ["coercion", "corrected:40-3/C-510"]))
        self.assertEqual(ca_store.correct_speech_areas([2], ["coercion"], "45-1-3", "C-260", "Criminal Code"),
                         ([2], ["coercion"]))


def _load_tool(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class AmendmentTextTrustTests(unittest.TestCase):
    """20 October 2026: the Mini's CA_RETAG run for taxonomy v1.29 was refused
    at ca_divisions 292/299 (97.7%) because the areas the amendment-text step
    (src/amendtext_ca.py) put on a division come from its motion's words, which
    the retag's re-match of the subject never sees. The trust check sets those
    areas (and only those) aside; the 99% floor still bites on the rest."""

    MOTION = ("That, in the opinion of the House, the government should not expand medical "
              "assistance in dying to persons whose sole underlying condition is a mental illness.")

    def division(self, conn, key, subject, areas, bill=None):
        conn.execute("INSERT INTO ca_divisions (division_key, chamber, parliament, session, number, subject, "
                     "bill_number, areas) VALUES (?, 'commons', 44, 1, ?, ?, ?, ?)",
                     (key, int(key.rsplit("-", 1)[1]), subject, bill, json.dumps(areas)))

    def motion(self, conn, key, text):
        from src import amendtext
        conn.execute("INSERT INTO amendment_text (cc, division_key, refs, texts, fetched_at) VALUES ('ca', ?, '[]', ?, '2026-10-20')",
                     (key, json.dumps([amendtext.entry("Commons division", "motion", key, None, text, text,
                                                       purpose_chars=amendtext.OPERATIVE_CHARS)])))

    def test_the_motion_areas_are_set_aside_and_kept(self):
        conn = store()
        self.division(conn, "commons-44-1-300", "Opposition Motion (Mental illness)", [2])
        self.motion(conn, "commons-44-1-300", self.MOTION)
        self.assertEqual(rt.amendment_areas(conn), {"commons-44-1-300": {2}})
        said = []
        self.assertEqual(rt.retag(conn, TAX, WL, log=said.append), [])     # not refused
        self.assertEqual(conn.execute("SELECT areas FROM ca_divisions").fetchone()[0], "[2]")

    def test_an_area_the_motion_does_not_supply_still_counts(self):
        conn = store()
        self.division(conn, "commons-44-1-301", "Opposition Motion (Mental illness)", [2, 4])
        self.motion(conn, "commons-44-1-301", self.MOTION)
        with self.assertRaises(rt.Untrusted):
            rt.retag(conn, TAX, WL, log=lambda *a: None)

    def test_a_motion_that_only_mentions_it_in_passing_excuses_nothing(self):
        """Only what the ledger gate would apply is set aside, not every area the text matched."""
        conn = store()
        self.division(conn, "commons-44-1-302", "Opposition Motion (Housing)", [2])
        self.motion(conn, "commons-44-1-302", "That the House call on the government to build housing.")
        self.assertEqual(rt.amendment_areas(conn), {})
        with self.assertRaises(rt.Untrusted):
            rt.retag(conn, TAX, WL, log=lambda *a: None)

    def test_the_reapply_does_not_undo_a_reviewed_correction(self):
        """C-299 (41-1): area 6 off its report stage division; the re-apply
        after the retag must not put it back."""
        from src import amendtext_ca
        conn = store()
        conn.execute("INSERT INTO ca_divisions (division_key, chamber, parliament, session, number, subject, "
                     "bill_number, areas) VALUES ('commons-41-1-479', 'commons', 41, 1, 479, 'C-299', "
                     "'C-299', '[]')")
        row = {"key": "commons-41-1-479", "parliament": 41, "session": 1, "bill_number": "C-299"}
        reader = amendtext_ca.CanadaReader(None)
        self.assertFalse(reader.apply(conn, row, filt.FilterResult(matched_terms=["parental rights"],
                                                                   issue_areas=[6], tier=1)))
        self.assertEqual(conn.execute("SELECT areas FROM ca_divisions").fetchone()[0], "[]")
        self.assertTrue(reader.apply(conn, row, filt.FilterResult(matched_terms=["x"], issue_areas=[1, 6], tier=1)))
        self.assertEqual(json.loads(conn.execute("SELECT areas FROM ca_divisions").fetchone()[0]), [1])

    def test_the_backfill_regates_after_the_retag(self):
        with open(os.path.join(ROOT, "jobs", "ca-backfill.sh")) as fh:
            src = fh.read()
        retag = src.index("python3 tools/ca_retag.py")
        self.assertLess(retag, src.index("python3 tools/amendment_text.py --cc ca --limit 0", retag))

    def test_the_weekly_reclassify_switch_reclassifies_then_regates(self):
        with open(os.path.join(ROOT, "jobs", "ca-weekly.sh")) as fh:
            src = fh.read()
        block = src[src.index('if [ "${CA_RECLASSIFY:-}" = "true" ]; then'):]
        block = block[:block.index("\nfi\n")]
        self.assertLess(block.index("tools/ca_rollcalls.py --reclassify"),
                        block.index("tools/amendment_text.py --cc ca --limit 0"))
        self.assertLess(src.index("CA_RECLASSIFY:-"), src.index("python3 tools/ca_rollcalls.py --session 45-1"))


class TierUpgradeTests(unittest.TestCase):
    """Taxonomy v1.29 (20 October 2026) moved MAiD to tier 1 within area 2:
    a row it tagged gains no area, only its tier, which the retag now writes
    (2 -> 1, never back)."""

    def test_a_maid_bill_moves_to_tier_1(self):
        conn = store()
        conn.execute("INSERT INTO ca_bills (bill_key, parliament, session, number, long_title, areas, "
                     "matched_terms, tier) VALUES ('44-1/C-39', 44, 1, 'C-39', 'An Act to amend An Act to "
                     "amend the Criminal Code (medical assistance in dying)', '[2]', '[]', 2)")
        changes = rt.retag(conn, TAX, WL, log=lambda *a: None)
        self.assertEqual([(c[0], c[1], c[2]) for c in changes], [("ca_bills", "44-1/C-39", [])])
        self.assertEqual(conn.execute("SELECT areas, tier FROM ca_bills").fetchone(), ("[2]", 1))
        self.assertEqual(rt.retag(conn, TAX, WL, log=lambda *a: None), [])

    def test_a_correction_that_leaves_no_area_leaves_no_tier(self):
        conn = store()
        conn.execute("INSERT INTO ca_divisions (division_key, chamber, parliament, session, number, subject, "
                     "bill_number, areas, tier) VALUES ('commons-41-1-479', 'commons', 41, 1, 479, "
                     "'Bill C-299, An Act to amend the Criminal Code (kidnapping of young person) (report "
                     "stage amendment)', 'C-299', '[6]', 1)")
        rt.retag(conn, TAX, WL, log=lambda *a: None)
        self.assertEqual(conn.execute("SELECT areas, tier FROM ca_divisions").fetchone(), ("[]", None))
