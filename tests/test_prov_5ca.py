"""tools/prov_5ca.py and config/prov_stance.yaml. No network.

The stance file ships EMPTY: every provincial sheet is an evidence list
until Christopher confirms a reading. These tests confirm a reading only in
a temporary stance file, to show what a confirmation would do.
"""

import csv
import importlib.util
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import prov_names as pn, prov_store as ps  # noqa: E402
from src.ingest import prov_ab as ab  # noqa: E402
from tests.test_prov_ab import DATE, conn_with_terms, fx  # noqa: E402


def _load():
    spec = importlib.util.spec_from_file_location("prov_5ca", os.path.join(ROOT, "tools", "prov_5ca.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


p5 = _load()
NAMES = {3: "Gender medicine children"}


def store_proof(conn):
    """The 3 December 2024 V&P, stored as the collector stores it."""
    r = pn.Resolver.from_conn(conn, "ab")
    for d in ab.parse_vp(fx("ab_vp_20241203.txt"), r.surname_vocab()):
        votes, ok, note = ab.resolve_division(d, r, DATE, 31)
        bkey = ps.bill_key("ab", 31, 1, d["bill_number"])
        ps.store_division(conn, {
            "division_key": ps.division_key("ab", 31, 1, DATE, d["seq"]), "prov": "ab",
            "legislature": 31, "session": 1, "date": DATE, "seq": d["seq"], "kind": "recorded",
            "vote_on": d["vote_on"], "bill_key": bkey, "stage": d["stage"], "result": d["result"],
            "yeas": d["yeas"], "nays": d["nays"], "areas": [3] if bkey == "ab-31-1/26" else [],
            "positions_ok": 1 if ok else 0, "tally_note": note, "votes": votes})
    conn.execute("UPDATE prov_members SET sitting=1 WHERE prov='ab'")
    conn.execute("UPDATE prov_members SET sitting=0 WHERE prov='ab' AND member_key='0791'")
    conn.commit()


class StanceFileTests(unittest.TestCase):
    def test_the_shipped_stance_file_is_confirmed(self):
        """Christopher, 3 October 2026: "Confirm all the readings." No draft
        remains; read-first entries carry no values and place nobody."""
        entries = p5.load_stance(p5.STANCE_PATH, "divisions")
        self.assertGreater(len(entries), 10)
        # The read-first entries drafted on 2 October 2026 ("Draft the 10
        # 'read first' readings") were confirmed the same day ("Confirm all
        # the readings"): no draft remains, and each keeps the text it was
        # read from.
        read_2_oct = ["ab-31-1-2024-11-27-3", "ab-31-1-2024-11-27-4",
                      "ab-31-1-2024-11-27-5", "bc-43-2-2026-02-26-126.1"]
        # The drafts of 8 October 2026 (Christopher: "draft READINGS for the
        # recorded divisions on our ground"): Alberta's are counted here,
        # Quebec's in tests/test_prov_stance_qc.py, the other six provinces' below; none places anyone until
        # confirmed, and no other province has a draft or read-first entry.
        def ab(state):
            return sorted(k for k, e in entries.items() if k.startswith("ab-") and p5.status(e) == state)
        drafted = ("ab-", "qc-", "bc-", "on-", "mb-", "sk-", "nb-", "ns-")
        self.assertEqual([k for k, e in entries.items() if not k.startswith(drafted)
                          and p5.status(e) in ("draft", "unread")], [])
        # Confirmed on Christopher's delegation, 8 October 2026 ("Score for
        # me and Greg can amend if necessary"): only the read-first remain.
        self.assertEqual(len(ab("draft")), 0)
        # The three read-first entries were read on 9 October 2026 ("Read
        # the four unscored debates"): two Nay-only readings, one evidence.
        self.assertEqual(ab("unread"), [])
        self.assertEqual(len(ab("unplaceable")), 91)
        self.assertEqual(len(ab("confirmed")), 32)
        bill3, bill10, a2 = (entries[k] for k in ("ab-28-1-2012-11-19-3", "ab-28-3-2014-12-02-1",
                                                   "ab-28-3-2014-12-03-1"))
        self.assertEqual((bill3.get("yea"), bill3["nay"]), (None, -1))
        self.assertEqual((bill10.get("yea"), bill10["nay"]), (None, -1))
        self.assertEqual(p5.status(a2), "unplaceable")
        for k in ab("unread"):
            self.assertTrue(entries[k].get("draft"), k)
        for k in ab("draft") + ab("unread") + ab("unplaceable"):
            e = entries[k]
            if k in ("ab-31-1-2024-12-03-1", "ab-31-1-2024-11-26-5"):
                continue  # confirmed placeable: false entries of 3 October
            self.assertTrue(e.get("text") and e.get("moved_by") and e.get("source")
                            and e.get("dated") and e.get("result") and e.get("lobbies"), k)
        self.assertEqual({p5.status(entries[k]) for k in read_2_oct}, {"confirmed"})
        # The confirmed entries stay confirmed: only entries carrying `draft:
        # true` are drafts, and none of the 2-3 October readings carries it.
        for k, e in entries.items():
            if p5.status(e) == "draft":
                self.assertTrue(e.get("draft"), k)
        self.assertEqual(p5.status(entries["sk-29-3-2023-10-19-6"]), "unplaceable")
        for k in read_2_oct + ["sk-29-3-2023-10-19-6"]:
            self.assertTrue(entries[k].get("text") and entries[k].get("moved_by")
                            and entries[k].get("source"), k)
        self.assertEqual(p5.status(entries["ab-31-1-2024-12-03-2"]), "confirmed")
        with open(p5.STANCE_PATH, encoding="utf-8") as fh:
            header = fh.read()
        self.assertIn("draft: true", header)
        self.assertIn("places NOBODY", header)

    def test_the_8_october_drafts(self):
        """Drafted 8 October 2026 for BC, Ontario, Manitoba, Saskatchewan, New
        Brunswick and Nova Scotia ("draft READINGS for the provincial recorded
        divisions on our ground that have none"). Every one is `draft: true`,
        so none places anybody until Christopher confirms it."""
        import collections
        entries = p5.load_stance(p5.STANCE_PATH, "divisions")
        provs = ("bc", "on", "mb", "sk", "nb", "ns")
        # Confirmed 8 October 2026 on delegation ("Score for me and Greg can
        # amend if necessary"): no draft remains bar Nova Scotia's read-first.
        allp = {k: e for k, e in entries.items() if k.split("-")[0] in provs}
        by = collections.Counter((k.split("-")[0], p5.status(e)) for k, e in allp.items())
        self.assertEqual(dict(by), {
            ("bc", "confirmed"): 5, ("bc", "unplaceable"): 36,
            ("on", "confirmed"): 7, ("on", "unplaceable"): 34,
            ("mb", "confirmed"): 6, ("mb", "unplaceable"): 14,
            ("sk", "confirmed"): 4, ("sk", "unplaceable"): 7,
            ("nb", "confirmed"): 2, ("nb", "unplaceable"): 3,
            ("ns", "unplaceable"): 3})
        new = {k: e for k, e in allp.items() if e.get("text") or p5.status(e) == "unread"}
        for k, e in new.items():
            for field in ("title", "text", "moved_by", "source", "dated", "result", "lobbies"):
                self.assertTrue(e.get(field), (k, field))
            if p5.status(e) == "confirmed":
                self.assertTrue(e.get("why_yea") or e.get("why_nay"), k)
        # Motion 13 (BC, 83-3): only the Nay places; a Yea tells no member apart.
        m13 = entries["bc-43-2-2026-03-12-141.2"]
        self.assertIsNone(m13.get("yea"))
        self.assertEqual(m13.get("nay"), 1)
        # Confirmed entries in these provinces were not touched.
        self.assertEqual(p5.status(entries["sk-29-3-2023-10-20-1"]), "confirmed")
        self.assertEqual(p5.status(entries["on-43-1-2022-11-03-3"]), "unplaceable")
        self.assertFalse(entries["on-43-1-2022-11-03-3"].get("draft"))

    def test_a_reading_can_state_its_own_area(self):
        src = open(p5.__file__, encoding="utf-8").read()
        self.assertIn('(entries.get(r["division_key"]) or {}).get("areas")', src)
        e = p5.load_stance(p5.STANCE_PATH, "divisions")["ab-31-1-2024-10-30-2"]
        self.assertEqual(e.get("areas"), [1])

    def test_status(self):
        self.assertEqual(p5.status({"key": "k", "yea": 2, "nay": -2, "draft": True}), "draft")
        self.assertEqual(p5.status({"key": "k", "yea": 2, "nay": -2}), "confirmed")
        self.assertEqual(p5.status({"key": "k", "placeable": False}), "unplaceable")
        self.assertEqual(p5.status({"key": "k", "read_first": "x"}), "unread")


class SheetTests(unittest.TestCase):
    def setUp(self):
        self.conn = conn_with_terms()
        store_proof(self.conn)
        self.key = "ab-31-1-2024-12-03-2"

    def test_with_no_reading_it_is_an_evidence_list(self):
        rows, trusted, untrusted, voice = p5.build_rows(self.conn, "ab", 3, {}, {})
        self.assertTrue(all(r["column"] == "0" for r in rows))
        smith = [r for r in rows if r["key"] == "0814"][0]
        self.assertTrue(any("VOTE YEA as United Conservative" in c and "no reading" in c
                            for c in smith["comments"]))
        notley = [r for r in rows if r["key"] == "0791"][0]
        self.assertIn("[FORMER]", notley["decision_maker"])

    def test_a_confirmed_reading_places_and_a_draft_does_not(self):
        reading = {self.key: {"key": self.key, "yea": 2, "nay": -2, "why_yea": "t", "why_nay": "t"}}
        rows, *_ = p5.build_rows(self.conn, "ab", 3, reading, {})
        col = {r["key"]: r["column"] for r in rows}
        self.assertEqual((col["0814"], col["0924"]), ("++", "++"))       # Smith, LaGrange
        self.assertEqual((col["0791"], col["0848"]), ("--", "--"))       # Notley, Gray
        draft = {self.key: dict(reading[self.key], draft=True)}
        rows, *_ = p5.build_rows(self.conn, "ab", 3, draft, {})
        self.assertTrue(all(r["column"] == "0" for r in rows))

    def test_a_one_member_unknown_division_is_asterisked_on_the_sheet(self):
        # 12 November 2026, Chris: trusted, but marked wherever it is shown.
        self.conn.execute("UPDATE prov_divisions SET tally_note=? WHERE division_key=?",
                          (ps.PARTIAL + " " + ps.PARTIAL_WORDS + ": Yea: 1 name(s) read, 2 printed", self.key))
        rows, trusted, untrusted, voice = p5.build_rows(self.conn, "ab", 3, {}, {})
        smith = [r for r in rows if r["key"] == "0814"][0]
        self.assertTrue(any("VOTE YEA" in c and ")*" in c for c in smith["comments"]))
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "s.csv")
            p5.write_sheet(path, rows, voice, untrusted,
                           partial=any(ps.is_partial(d["tally_note"]) for d in trusted))
            with open(path, encoding="utf-8") as fh:
                self.assertIn(ps.PARTIAL_FOOTNOTE, fh.read())

    def test_a_taxonomy_false_positive_is_left_off_the_sheet(self):
        fp = {self.key: {"key": self.key, "placeable": False,
                         "reason": "TAXONOMY FALSE POSITIVE: Bill 2, Back to School Act."}}
        rows, trusted, untrusted, voice = p5.build_rows(self.conn, "ab", 3, fp, {}, amendments={}, party_caps={})
        self.assertNotIn(self.key, [d["division_key"] for d in trusted])
        self.assertFalse(any(self.key.split("-")[-1] and "never places" in c
                             for r in rows for c in r["comments"]))

    def test_a_member_amendment_wins_over_the_record_and_says_so(self):
        reading = {self.key: {"key": self.key, "yea": 2, "nay": -2, "why_yea": "t", "why_nay": "t"}}
        amend = {("ab", "0814", 3): {"column": "0", "by": "Greg Tomchyshyn", "dated": "2026-10-16",
                                     "why": "Keeps changing party."}}
        rows, *_ = p5.build_rows(self.conn, "ab", 3, reading, {}, amendments=amend)
        smith = [r for r in rows if r["key"] == "0814"][0]
        self.assertEqual(smith["column"], "0")
        self.assertEqual(smith["based_on"], "reviewer amendment")
        self.assertTrue(smith["comments"][0].startswith(
            "AMENDED to 0 by Greg Tomchyshyn, 2026-10-16 (the record gave ++): Keeps changing party."))
        lagrange = [r for r in rows if r["key"] == "0924"][0]
        self.assertEqual(lagrange["column"], "++")                       # nobody else moves
        rows, *_ = p5.build_rows(self.conn, "bc", 3, reading, {}, amendments=amend)
        self.assertFalse(any(r["key"] == "0814" and r["column"] == "0" and r["based_on"] == "reviewer amendment"
                             for r in rows))                              # keyed by province too

    def test_a_party_cap_holds_its_members_below_double_plus(self):
        reading = {self.key: {"key": self.key, "yea": 2, "nay": -2, "why_yea": "t", "why_nay": "t"}}
        rows, *_ = p5.build_rows(self.conn, "ab", 3, reading, {}, amendments={}, party_caps={})
        party = [r for r in rows if r["key"] == "0814"][0]["party"]     # the row's party is the cap's key
        caps ={("ab", party): {"max": "+", "by": "Greg Tomchyshyn", "dated": "2026-10-16", "why": "Never ++."}}
        rows, *_ = p5.build_rows(self.conn, "ab", 3, reading, {}, amendments={}, party_caps=caps)
        smith = [r for r in rows if r["key"] == "0814"][0]
        self.assertEqual(smith["column"], "+")
        self.assertTrue(smith["comments"][0].startswith("CAPPED at + by party rule (Greg Tomchyshyn"))
        notley = [r for r in rows if r["key"] == "0791"][0]
        self.assertEqual(notley["column"], "--")                         # the cap never touches the minus side
        amend = {("ab", "0814", 3): {"column": "++", "by": "Greg Tomchyshyn", "dated": "2026-10-16", "why": "t"}}
        rows, *_ = p5.build_rows(self.conn, "ab", 3, reading, {}, amendments=amend, party_caps=caps)
        self.assertEqual([r for r in rows if r["key"] == "0814"][0]["column"], "++")   # a member amendment wins

    def test_the_shipped_party_caps(self):
        self.assertEqual(p5.load_party_caps()[("on", "PC")]["max"], "+")  # Greg, 16 Oct: no Ontario PC at ++

    def test_the_shipped_member_amendments_are_well_formed(self):
        amendments = p5.load_member_amendments()
        self.assertIn(("bc", "52", 3), amendments)                        # Milobar, Greg 16 Oct
        for e in amendments.values():
            self.assertTrue(e.get("by") and e.get("dated") and e.get("why") and e.get("source"))

    def test_a_division_on_two_bills_names_both_on_the_sheet(self):
        """prov_division_bills (2 October 2026): one question deciding two
        bills is shown under both, never as if it decided only the primary."""
        self.conn.execute("INSERT INTO prov_division_bills (division_key, bill_key, is_primary) "
                          "VALUES (?, 'ab-31-1/99', 0)", (self.key,))
        rows, *_ = p5.build_rows(self.conn, "ab", 3, {}, {})
        smith = [r for r in rows if r["key"] == "0814"][0]
        self.assertTrue(any("ab-31-1/26 + ab-31-1/99 Third Reading" in c for c in smith["comments"]),
                        smith["comments"][:3])

    def test_an_untrusted_division_places_nobody_and_shows_no_positions(self):
        self.conn.execute("UPDATE prov_divisions SET positions_ok=0 WHERE division_key=?", (self.key,))
        reading = {self.key: {"key": self.key, "yea": 2, "nay": -2}}
        rows, trusted, untrusted, voice = p5.build_rows(self.conn, "ab", 3, reading, {})
        self.assertEqual([d["division_key"] for d in untrusted], [self.key])
        self.assertTrue(all(r["column"] == "0" for r in rows))
        self.assertFalse(any(self.key[-12:] in c for r in rows for c in r["comments"]))

    def test_voice_decisions_are_said_on_the_sheet(self):
        ps.store_division(self.conn, {"division_key": "ab-31-1-2024-11-27-v26-cw", "prov": "ab",
                                      "legislature": 31, "session": 1, "date": "2024-11-27",
                                      "kind": "voice", "bill_key": "ab-31-1/26",
                                      "stage": "Committee of the Whole", "areas": [3]})
        with tempfile.TemporaryDirectory() as out:
            path = p5.run(self.conn, "ab", 3, {}, {}, NAMES, out, log=lambda *a: None)
            with open(path, encoding="utf-8") as fh:
                rows = list(csv.reader(fh))
        self.assertTrue(rows[-1][0].startswith("Passed on voice, no member record: 2024-11-27 ab-31-1/26"))

    def test_consensus_legislatures_are_refused(self):
        self.assertEqual(p5.main(["--prov", "nt", "--area", "1"]), 1)


if __name__ == "__main__":
    unittest.main()

    def test_consensus_legislature_in_the_weekly_all_call_is_not_a_failure(self):
        # prov-weekly runs --all for nt and nu: exit 1 reported the whole run FAILED.
        self.assertEqual(p5.main(["--prov", "nt", "--all"]), 0)
        self.assertEqual(p5.main(["--prov", "nu", "--all"]), 0)
