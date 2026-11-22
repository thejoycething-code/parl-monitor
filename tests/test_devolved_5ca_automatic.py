"""The devolved 5CA sheets take the Mac Mini's AUTOMATIC verdicts where no
signed reading exists (23 October 2026: Chris, 'Just go for the Mac Mini
suggestions'): tools/sp_5ca.py, sd_5ca.py, ni_5ca.py.

A signed entry wins; an automatic verdict places at + or - only and labels the
row [AUTOMATIC]; a NOT PLACEABLE entry (no values) still places nobody;
an abstention or a non-vote never places.
"""

from __future__ import annotations

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db  # noqa: E402
import ni_5ca  # noqa: E402
import sd_5ca  # noqa: E402
import sp_5ca  # noqa: E402

SEEN = "'2026-10-01'"
AUTO_YES = {"side": "yes", "automatic": True, "basis": "judge", "confidence": "high",
            "reason": "The motion backs assisted dying.", "area": 2, "version": "2"}
AUTO_NO = dict(AUTO_YES, side="no")


def by(rows, name):
    return next(r for r in rows if name in r["decision_maker"])


class Holyrood(unittest.TestCase):
    def setUp(self):
        c = self.conn = db.init_db(db.connect(":memory:"))
        for pid, name in (("1", "Smith, Ann"), ("2", "Jones, Bob"), ("3", "Brown, Cat")):
            c.execute("INSERT INTO sp_members (person_id, name, preferred_name, is_current, party, "
                      "constituency, first_seen, last_seen) VALUES (?,?,NULL,1,'SNP','Fife',"
                      + SEEN + "," + SEEN + ")", (pid, name))
        c.execute("INSERT INTO sp_divisions (key, reference, title, dated, source, areas, first_seen, "
                  "last_seen) VALUES ('m1','S7M-00001','Assisted dying motion','2026-09-01',"
                  "'votesmotion','[2]'," + SEEN + "," + SEEN + ")")
        for pid, vote in (("1", "Yes"), ("2", "No"), ("3", "Abstain")):
            c.execute("INSERT INTO sp_votes (division_key, person_id, vote, party, shares_party) "
                      "VALUES ('m1',?,?,'SNP','Yes')", (pid, vote))
        c.commit()

    def test_automatic_places_plus_or_minus_and_is_labelled(self):
        rows = sp_5ca.build_rows(self.conn, 2, {}, {}, automatic={"m1": AUTO_NO})
        ann, bob, cat = by(rows, "Smith"), by(rows, "Jones"), by(rows, "Brown")
        self.assertEqual(ann["column"], "-")
        self.assertEqual(bob["column"], "+")
        self.assertIn("[AUTOMATIC]", ann["decision_maker"])
        self.assertEqual(ann["confidence"], "weak (automatic verdict, not signed off)")
        self.assertTrue(ann["based_on"].startswith("AUTOMATIC verdict"))
        self.assertIn("AUTOMATIC verdict (judge, high), not signed off", " | ".join(ann["comments"]))
        self.assertEqual(cat["column"], "0", "an abstention is never a direction")

    def test_signed_entry_wins(self):
        entries = {"S7M-00001": {"reference": "S7M-00001", "aye": -2, "no": 2,
                                 "why_aye": "for assisted dying", "why_no": "against"}}
        rows = sp_5ca.build_rows(self.conn, 2, entries, {}, automatic={"m1": AUTO_YES})
        ann = by(rows, "Smith")
        self.assertEqual(ann["column"], "--")
        self.assertNotIn("[AUTOMATIC]", ann["decision_maker"])

    def test_draft_entry_takes_the_automatic_verdict(self):
        entries = {"S7M-00001": {"reference": "S7M-00001", "aye": 2, "no": -2, "draft": True}}
        rows = sp_5ca.build_rows(self.conn, 2, entries, {}, automatic={"m1": AUTO_NO})
        self.assertEqual(by(rows, "Smith")["column"], "-")

    def test_not_placeable_entry_blocks_automatic(self):
        entries = {"S7M-00001": {"reference": "S7M-00001", "note": "constitutional, not ours"}}
        rows = sp_5ca.build_rows(self.conn, 2, entries, {}, automatic={"m1": AUTO_NO})
        self.assertEqual(by(rows, "Smith")["column"], "0")
        self.assertNotIn("[AUTOMATIC]", by(rows, "Smith")["decision_maker"])

    def test_without_automatic_nobody_is_placed(self):
        rows = sp_5ca.build_rows(self.conn, 2, {}, {})
        self.assertTrue(all(r["column"] == "0" for r in rows))


class Senedd(unittest.TestCase):
    def setUp(self):
        c = self.conn = db.init_db(db.connect(":memory:"))
        for pid, name in (("a", "Ann Smith"), ("b", "Bob Jones"), ("c", "Cat Brown")):
            c.execute("INSERT INTO sd_members (person_id, name, party, post, start_date, end_date, "
                      "captured_at) VALUES (?,?,'Labour','Cardiff','2026-05-07',NULL," + SEEN + ")",
                      (pid, name))
        c.execute("INSERT INTO sd_divisions (key, dated, title, areas, first_seen, last_seen) VALUES "
                  "('100','2026-09-01','Assisted dying motion','[2]'," + SEEN + "," + SEEN + ")")
        for name, vote in (("Ann Smith", "For"), ("Bob Jones", "Against"), ("Cat Brown", "DidNotVote")):
            c.execute("INSERT INTO sd_votes (division_key, member_id, member_name, result) "
                      "VALUES ('100',?,?,?)", (name[:1], name, vote))
        c.commit()

    def test_automatic_places_and_is_labelled(self):
        rows, _former, _unknown = sd_5ca.build_rows(self.conn, 2, {}, automatic={"100": AUTO_YES})
        self.assertEqual(by(rows, "Ann")["column"], "+")
        self.assertEqual(by(rows, "Bob")["column"], "-")
        self.assertEqual(by(rows, "Cat")["column"], "0")
        self.assertIn("[AUTOMATIC]", by(rows, "Ann")["decision_maker"])

    def test_signed_entry_wins(self):
        entries = {"100": {"key": "100", "for": -1, "against": 1}}
        rows, _f, _u = sd_5ca.build_rows(self.conn, 2, entries, automatic={"100": AUTO_YES})
        self.assertEqual(by(rows, "Ann")["column"], "-")
        self.assertNotIn("[AUTOMATIC]", by(rows, "Ann")["decision_maker"])

    def test_not_placeable_entry_blocks_automatic(self):
        entries = {"100": {"key": "100", "title": "LCM family"}}
        rows, _f, _u = sd_5ca.build_rows(self.conn, 2, entries, automatic={"100": AUTO_YES})
        self.assertEqual(by(rows, "Ann")["column"], "0")

    def test_a_signed_vote_outranks_an_automatic_one_of_equal_magnitude(self):
        best = sd_5ca.place([(1, "2026-09-02", "auto", "automatic"), (-1, "2026-01-01", "signed", "vote")])[2]
        self.assertEqual(best[2], "signed")


class Assembly(unittest.TestCase):
    def setUp(self):
        c = self.conn = db.init_db(db.connect(":memory:"))
        for pid, name in (("5340", "Mr Doug Beattie"), ("5797", "Dr Steve Aiken"), ("1", "Ms Cat Brown")):
            c.execute("INSERT INTO ni_members (person_id, name, display_name, party, constituency, "
                      "first_seen, last_seen) VALUES (?,?,?,'UUP','Upper Bann'," + SEEN + "," + SEEN + ")",
                      (pid, name, name))
        c.execute("INSERT INTO ni_divisions (doc_id, subject, bill, dated, kind, areas, amendment_no, "
                  "watched, first_seen, last_seen) VALUES ('493329','Amendment 97','Justice Bill',"
                  "'2026-06-30','Simple Majority','[5]',97,1," + SEEN + "," + SEEN + ")")
        for pid, vote in (("5340", "aye"), ("5797", "no"), ("1", "abstain")):
            c.execute("INSERT INTO ni_votes (doc_id, person_id, member, vote, designation, captured_at) "
                      "VALUES ('493329',?,?,?,'Unionist'," + SEEN + ")", (pid, pid, vote))
        c.commit()

    def test_automatic_places_and_is_labelled(self):
        rows = ni_5ca.build_rows(self.conn, 5, {}, automatic={"493329": AUTO_YES})
        self.assertEqual(by(rows, "Beattie")["column"], "+")
        self.assertEqual(by(rows, "Aiken")["column"], "-")
        self.assertEqual(by(rows, "Brown")["column"], "0")
        self.assertIn("[AUTOMATIC]", by(rows, "Beattie")["decision_maker"])

    def test_signed_entry_wins(self):
        entries = {"493329": {"doc_id": "493329", "aye": 2, "no": -2}}
        rows = ni_5ca.build_rows(self.conn, 5, entries, automatic={"493329": AUTO_NO})
        self.assertEqual(by(rows, "Beattie")["column"], "++")
        self.assertNotIn("[AUTOMATIC]", by(rows, "Beattie")["decision_maker"])

    def test_not_placeable_entry_blocks_automatic(self):
        entries = {"493329": {"doc_id": "493329", "note": "evidence only"}}
        rows = ni_5ca.build_rows(self.conn, 5, entries, automatic={"493329": AUTO_YES})
        self.assertEqual(by(rows, "Beattie")["column"], "0")

    def test_main_loads_the_automatic_verdicts(self):
        for tool, cc in (("sp_5ca.py", "sp"), ("sd_5ca.py", "sd"), ("ni_5ca.py", "ni")):
            src = open(os.path.join(ROOT, "tools", tool), encoding="utf-8").read()
            self.assertIn('r5.automatic_verdicts(conn, "{0}")'.format(cc), src)
            self.assertIn("place at + or - only", src)


if __name__ == "__main__":
    unittest.main()
