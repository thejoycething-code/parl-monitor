"""Votes filed under the bill their own question names (src/prov_named_bill.py).

Every question is Ontario's or Manitoba's own, as stored on 15 December 2026, cut at its start."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src import db, prov_named_bill as nb, prov_store as ps  # noqa: E402
from src.ingest import prov_on as on  # noqa: E402

WAS = " was carried on the following division:-"
ON = (
    ("DEFERRED VOTES The deferred vote on the motion for Third Reading of Bill 163, An Act to amend Christopher’s Law "
     "(Sex Offender Registry), 2000," + WAS, ("163", "Third Reading")),
    # the item before names another bill
    ("And the Bill 114 was accordingly read the second time and Ordered referred to the Standing Committee on Social Policy. "
     "The question having been put on the motion for Second Reading of Bill 83, An Act to prevent picketing of supported "
     "group living residences, it" + WAS, ("83", "Second Reading")),
    ("The Order of the Day for Third Reading of Bill 196, An Act to amend the Election Act having been read, In accordance "
     "with the Order of the House, the Speaker put the question forthwith on the motion which question" + WAS,
     ("196", "Third Reading")),
    ("INTRODUCTION OF BILLS On motion by Hon. Mr. Bethlenfalvy, Bill 124, An Act to implement moderation measures, was "
     "introduced and read the first time. Carried on the following division:-", ("124", "First Reading")),
    # votes that only mention a bill
    ("A debate arose on the motion for Second Reading of Bill 65, An Act to revise the law in respect of not-for-profit "
     "corporations. After some time, Mr. Chudleigh moved the adjournment of the debate, which motion was lost on the "
     "following division:-", None),
    ("The deferred vote on the motion for Second Reading of Bill 9, An Act. The question having been put on Mr. Wilson’s "
     "Resolution Number 33, it was lost on the following division:-", None),
    ("Motion relating to the time allocation of Bill 18, An Act to amend various statutes. Carried on the following "
     "division:-", None),
    ("Bill 16, An Act to implement 2010 Budget measures. The motion having been put," + WAS, None),
    ("The deferred vote on the motion for Third Reading of Bill 163, An Act.", None),
)
MB = "Hon. Mr. FRIESEN moved: THAT Bill ( No. 27) – The Administrative Tribunal Jurisdiction Act/Loi, be now read a Second Time"


class NamedBill(unittest.TestCase):
    def test_ontario_takes_the_reading_put_and_nothing_a_vote_only_mentions(self):
        for question, want in ON:
            self.assertEqual(nb.ontario(question), want, question[:80])

    def test_a_first_reading_and_a_committee_report_put_to_a_vote(self):
        """8 August 2018's shape; and the Finance committee's report of 6 May 2010."""
        self.assertEqual(nb.ontario("On motion by Mme Gélinas, Bill 44, An Act to do one thing. Hon. Mr. Duncan. On motion by "
                                    "Mr. Caplan, Bill 77, An Act to amend the Public Hospitals Act was introduced and read the "
                                    "first time on the following division:-"), ("77", "First Reading"))
        report = ("Your Committee begs to report the following Bill as amended:- Bill 16, An Act to implement 2010 Budget "
                  "measures. The motion having been put, was carried on the following division:-")
        self.assertEqual(nb.ontario(report), ("16", "Report Stage"))
        self.assertIsNone(nb.ontario(report.replace("The motion having", "Mr. X moved the adjournment. The motion having")
                                     .replace("measures.", "measures. Bill 17, An Act.")))

    def test_a_manitoba_amendment_names_its_bill(self):
        q = "Mr. SWAN then moved: THAT Bill 16 be amended in Clause 18. And the Question being put on the amendment."
        self.assertEqual(nb.manitoba(q, "Motion"), ("16", "Report Stage"))
        self.assertIsNone(nb.manitoba("supporting constitutional challenges to Bill 21 be amended", "Motion"))

    def test_manitoba_closes_up_the_printed_spaces_and_needs_one_bill(self):
        self.assertEqual(nb.manitoba_numbers("THAT Bill (No. 1 1) and BILL (No. 62)"), ["11", "62"])
        self.assertEqual(nb.manitoba(MB, "Second Reading"), ("27", "Second Reading"))
        self.assertIsNone(nb.manitoba(MB, "Motion"))
        self.assertIsNone(nb.manitoba(MB + " Bill (No. 28)", "Second Reading"))

    def test_the_reader_files_the_vote_under_its_own_bill(self):
        lists = [("list", "Yea", 1, ["Smith"]), ("list", "Nay", 1, ["Jones"])]
        divisions, _v, _t = on.parse_vp([
            ("h", "ORDERS OF THE DAY"), ("p", "Second Reading of Bill 114, An Act to do one thing."),
            ("p", "And the Bill was accordingly read the second time."), ("p", ON[1][0].split(". ", 1)[1])] + lists)
        self.assertEqual([(d["bill_number"], d["stage"]) for d in divisions], [("83", "Second Reading")])

    def test_stored_votes_are_filed_and_the_positions_left_alone(self):
        conn = db.init_db(db.connect(":memory:"))
        ps.store_bill(conn, {"bill_key": "on-39-2/83", "prov": "on", "legislature": 39, "session": 2, "number": "83",
                             "title_en": "X", "areas": [5], "matched_terms": ["t"], "tier": 2})
        for seq, (q, bill) in enumerate(((ON[0][0], None), (ON[1][0], "on-39-2/114"), (ON[4][0], "on-39-2/65")), 1):
            ps.store_division(conn, {
                "division_key": "d{0}".format(seq), "prov": "on", "legislature": 39, "session": 2, "date": "2010-10-28",
                "seq": seq, "kind": "recorded", "question": q, "bill_key": bill, "stage": "Second Reading" if bill else "Motion",
                "yeas": 1, "nays": 0, "source_url": "u", "areas": [], "matched_terms": [], "tier": None, "positions_ok": 1,
                "votes": [{"position": "Yea", "ordinal": 1, "raw_label": "Smith", "member_key": None, "how": "x",
                           "party_at_vote": None}]})
        self.assertEqual(nb.relink(conn, "on", log=lambda _m: None), 2)
        rows = conn.execute("SELECT bill_key, stage, areas FROM prov_divisions ORDER BY division_key").fetchall()
        self.assertEqual([tuple(r) for r in rows], [("on-39-2/163", "Third Reading", "[]"), ("on-39-2/83", "Second Reading", "[5]"),
                                                    ("on-39-2/65", "Second Reading", "[]")])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM prov_votes").fetchone()[0], 3)
        self.assertEqual(nb.relink(conn, "on", log=lambda _m: None), 0)      # nothing left to do


PUT = "the question being put, it was agreed to on the following recorded "
YT = (
    # (the question as stored, its bill and stage as stored before, what it is on)
    ("ADJOURNMENT Chair of Committee of the Whole, reported progress on Bill No. 14, First Appropriation Act. A debate "
     "arising on Motion No. 612, and " + PUT + "Division:", ("yt-33-1/14", "Committee of the Whole"), (None, None)),
    ("INTRODUCTION OF BILLS The following bills were introduced and read a first time: Bill No. 6, Act to \u2026 The debate "
     "continuing on the Address in Reply to the Speech from the Throne and " + PUT + "division:", ("yt-33-1/6", None), (None, None)),
    ("A debate arising on Bill No. 20, accordingly, passed the House. ADJOURNMENT Moved by the Hon. Mr. Streicker: THAT the "
     "House do now adjourn. The question being put, it was negatived on the following recorded division:",
     ("yt-33-1/20", None), (None, None)),
    ("The following bill was called for Third Reading: Bill #7 - First Appropriation Act, 2012-13 -Hon. Mr. Pasloski, "
     "Premier The question being put on the motion for Third Reading of Bill #7, it was agreed to on the following recorded "
     "Division:", (None, "Third Reading"), ("yt-33-1/7", "Third Reading")),
    ("Motion No. 195 \u2014 THAT the Third Reading of Bill No. 8 be rescinded. A debate arising on the motion and " + PUT
     + "division:", ("yt-33-1/8", None), ("yt-33-1/8", None)),
)


class Yukon(unittest.TestCase):
    def test_a_motion_leaves_the_bill_mentioned_earlier_and_a_reading_finds_its_own(self):
        conn = db.init_db(db.connect(":memory:"))
        for seq, (q, (bill, stage), _want) in enumerate(YT, 1):
            ps.store_division(conn, {
                "division_key": "y{0}".format(seq), "prov": "yt", "legislature": 33, "session": 1, "date": "2014-04-09",
                "seq": seq, "kind": "recorded", "question": q, "bill_key": bill, "stage": stage, "yeas": 1, "nays": 0,
                "source_url": "u", "areas": [], "matched_terms": [], "tier": None, "positions_ok": 1, "votes": []})
        self.assertEqual(nb.relink(conn, "yt", log=lambda _m: None), 4)
        rows = conn.execute("SELECT bill_key, stage FROM prov_divisions ORDER BY division_key").fetchall()
        self.assertEqual([tuple(r) for r in rows], [want for _q, _was, want in YT])
        self.assertEqual(nb.relink(conn, "yt", log=lambda _m: None), 0)


class AddNamed(unittest.TestCase):
    def test_the_title_a_vote_prints(self):
        for prov, number, question, title in (
            ("nt", "16", "BILL 16: AN ACT TO AMEND THE EDUCATION ACT \u2013 AMENDMENT TO CLAUSE 4 (RE: MANDATORY REVIEW)",
             "An Act to Amend the Education Act"),
            ("nt", "5", "BILL 5: AN ACT TO AMEND THE SUMMARY CONVICTION PROCEDURES ACT, AS AMENDED",
             "An Act to Amend the Summary Conviction Procedures Act"),
            ("nt", "11", "BILL 11: SUPPLEMENTARY APPROPRIATION ACT (OPERATIONS EXPENDITURES), NO. 1, 2016- 2017",
             "Supplementary Appropriation Act (Operations Expenditures), No. 1, 2016-2017"),
            ("nt", "48", "BILL 48: POST-SECONDARY EDUCATION ACT", "Post-Secondary Education Act"),
            ("nt", "7", "BILL 48: POST-SECONDARY EDUCATION ACT", None),
            ("bc", "3", "BILL 3 \u2014 ELECTION AMENDMENT ACT, 2017 | Hon. A. Wilkinson: I move that the bill be introduced",
             "Election Amendment Act, 2017"),
            ("on", "16", "The deferred vote on the motion for Second Reading of Bill 16, An Act to implement 2010 Budget "
             "measures and to enact or amend various Acts. The motion having been put," + WAS,
             "An Act to implement 2010 Budget measures and to enact or amend various Acts"),
            ("on", "72", "Bill 72, An Act to enact the Water Opportunities Act, 2010 and to amend other Acts was introduced "
             "and read the first time on the following division:-",
             "An Act to enact the Water Opportunities Act, 2010 and to amend other Acts"),
            ("on", "44", "Second Reading of Bill 44 having been read, the question" + WAS, None),
        ):
            self.assertEqual(nb.printed_title(prov, number, question), title)

    def test_only_unheld_bills_with_one_title_are_added(self):
        conn = db.init_db(db.connect(":memory:"))
        ps.store_bill(conn, {"bill_key": "nt-18-2/13", "prov": "nt", "legislature": 18, "session": 2, "number": "13",
                             "title_en": "Held", "areas": []})
        for i, (n, q) in enumerate((("13", "BILL 13: MARRIAGE ACT"), ("16", "BILL 16: EDUCATION ACT"),
                                    ("16", "BILL 16: EDUCATION ACT \u2013 CLAUSE 4"), ("20", "BILL 20: OMBUD ACT"),
                                    ("20", "BILL 20: CORONERS ACT"))):
            conn.execute("INSERT INTO prov_divisions (division_key, prov, legislature, session, date, kind, bill_key, question) "
                         "VALUES (?,'nt',18,2,'2017-03-07','recorded',?,?)", ("v%d" % i, "nt-18-2/" + n, q))
        self.assertEqual(nb.add_named(conn, "nt", log=lambda *a: None), 1)
        self.assertEqual([tuple(r) for r in conn.execute("SELECT bill_key, title_en FROM prov_bills ORDER BY 1")],
                         [("nt-18-2/13", "Held"), ("nt-18-2/16", "Education Act")])


if __name__ == "__main__":
    unittest.main()
