"""Senate roll calls the store lacks, from Voteview (tools/us_senate_voteview.py,
26 November 2026): cast codes, the Vice President's casting vote, the totals
check, only missing rolls stored, never a held row changed. No network."""

import csv
import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import us_rollcalls as usr  # noqa: E402
import us_senate_voteview as V  # noqa: E402
from src import db, filter as filt  # noqa: E402

TAX = filt.load_taxonomy(usr.TAXONOMY)
WL = usr.empty_watchlist()
TODAY = "2026-11-26"


def rows(text):
    return list(csv.DictReader(io.StringIO(text)))


MEMBERS = rows(
    "congress,chamber,icpsr,state_abbrev,party_code,bioname,bioguide_id\n"
    "116,President,99912,USA,200,\"TRUMP, Donald John\",\n"
    "116,Senate,14009.0,KY,200,\"McCONNELL, Addison Mitchell (Mitch)\",M000355\n"
    "116,Senate,29147.0,VT,328,\"SANDERS, Bernard\",S000033\n"
    "116,Senate,41110.0,UT,200,\"ROMNEY, Willard Mitt\",R000615\n"
    "116,Senate,40915.0,MN,100,\"KLOBUCHAR, Amy\",K000367\n"
    "116,House,20001.0,TX,100,\"SOMEONE, Else\",X000001\n"
    "116,Senate,15000.0,ZZ,100,\"NOBODY, Known\",\n")

ROLLCALLS = rows(
    "congress,chamber,rollnumber,date,session,clerk_rollnumber,yea_count,nay_count,"
    "majority_requirement,vote_result,bill_number,vote_question,vote_desc,dtl_desc\n"
    # 1: two yeas, one nay, one paired; the store already holds it.
    "116,Senate,1,2019-01-03,1,1,2,1,1/2,Agreed to,HR6395,On Passage of the Bill,"
    "A bill to fund the government,\n"
    # 2: two-two, the Vice President breaks the tie: 3-2 in Voteview's totals.
    "116,Senate,2,2019-01-04,1,2,3,2,1/2,Amendment Agreed to,S47,On the Amendment,"
    "An amendment on abortion,S.Amdt. 112 to S. 47\n"
    # 3: a senator with no Bioguide ID votes: never stored, a gap.
    "116,Senate,3,2019-01-05,1,3,2,0,1/2,Agreed to,PN12,On the Nomination,A nominee,\n"
    # 4: the totals do not add up: a gap.
    "116,Senate,4,2019-01-06,1,4,4,0,1/2,Agreed to,,On the Motion,A motion,\n"
    # 5: the clerk's numbering restarts in the second session.
    "116,Senate,5,2020-01-07,2,1,1,0,1/2,Agreed to,SRES5,On the Resolution,A resolution,\n")

VOTES = rows(
    "congress,chamber,rollnumber,icpsr,cast_code,prob\n"
    "116,Senate,1,14009.0,1,99\n116,Senate,1,29147.0,1,99\n116,Senate,1,41110.0,6,99\n"
    "116,Senate,1,40915.0,2,99\n116,House,1,20001.0,1,99\n"
    "116,Senate,2,14009.0,1,99\n116,Senate,2,41110.0,1,99\n116,Senate,2,29147.0,6,99\n"
    "116,Senate,2,40915.0,6,99\n116,Senate,2,99912,1,99\n"
    "116,Senate,3,14009.0,1,99\n116,Senate,3,15000.0,1,99\n"
    "116,Senate,4,14009.0,1,99\n116,Senate,4,41110.0,0,99\n"
    "116,Senate,5,41110.0,1,99\n116,Senate,5,40915.0,7,99\n")


def built():
    return V.build(116, ROLLCALLS, VOTES, MEMBERS)


class BuildTests(unittest.TestCase):
    def test_cast_codes_and_the_store_shape(self):
        d, why = built()[(1, 1)]
        self.assertIsNone(why)
        self.assertEqual((d["yeas"], d["nays"], d["present"], d["not_voting"]), (2, 1, None, 1))
        self.assertEqual({p["bioguide"]: p["position"] for p in d["positions"]},
                         {"M000355": "Yea", "S000033": "Yea", "R000615": "Nay",
                          "K000367": "Not Voting"})
        self.assertEqual({p["bioguide"]: p["party"] for p in d["positions"]}["S000033"], "I")
        self.assertEqual(d["legis_num"], "H.R. 6395")
        self.assertEqual((d["chamber"], d["congress"], d["session"], d["roll"], d["date"]),
                         ("senate", 116, 1, 1, "2019-01-03"))

    def test_the_vice_presidents_vote_counts_toward_the_totals_never_as_a_senator(self):
        d, why = built()[(1, 2)]
        self.assertIsNone(why)
        self.assertEqual((d["yeas"], d["nays"]), (2, 2))
        self.assertEqual(len(d["positions"]), 4)
        self.assertEqual(d["amendment_num"], "S.Amdt. 112")

    def test_no_bioguide_or_totals_that_do_not_add_up_is_a_gap(self):
        b = built()
        self.assertIsNone(b[(1, 3)][0])
        self.assertIn("no Bioguide ID", b[(1, 3)][1])
        self.assertIsNone(b[(1, 4)][0])
        self.assertIn("totals 4-0", b[(1, 4)][1])
        self.assertEqual(b[(2, 1)][0]["present"], 1)        # the second session's roll 1

    def test_bill_numbers(self):
        self.assertEqual(V.legis_num("SJRES12"), "S.J.Res. 12")
        self.assertEqual(V.legis_num("HCONRES 7"), "H.Con.Res. 7")
        self.assertEqual(V.legis_num("S47"), "S. 47")
        self.assertIsNone(V.legis_num("PN12"))
        self.assertIsNone(V.legis_num(""))


class FillTests(unittest.TestCase):
    def store(self):
        conn = db.init_db(db.connect(":memory:"))
        held = dict(built()[(1, 1)][0], yeas=9, question="As the Record printed it")
        usr.store_division(conn, held, TAX, WL, "2026-11-01")
        conn.execute("UPDATE us_divisions SET record_source='record' WHERE division_key=?",
                     ("senate-116-1-1",))
        return conn

    def test_only_missing_rolls_are_stored_and_a_held_row_is_never_touched(self):
        conn = self.store()
        before = [tuple(r) for r in conn.execute("SELECT * FROM us_divisions")]
        votes_before = [tuple(r) for r in conn.execute(
            "SELECT * FROM us_votes WHERE division_key='senate-116-1-1' ORDER BY bioguide")]
        stored, _ours, gaps = V.fill(conn, 116, built(), TODAY, TAX, WL, log=lambda *_: None)
        self.assertEqual((stored, gaps), (2, 2))
        self.assertEqual([tuple(r) for r in conn.execute(
            "SELECT * FROM us_divisions WHERE division_key='senate-116-1-1'")], before)
        self.assertEqual([tuple(r) for r in conn.execute(
            "SELECT * FROM us_votes WHERE division_key='senate-116-1-1' ORDER BY bioguide")],
            votes_before)
        self.assertEqual([tuple(r) for r in conn.execute(
            "SELECT division_key, record_source, yeas, nays FROM us_divisions "
            "WHERE record_source='voteview' ORDER BY 1")],
            [("senate-116-1-2", "voteview", 2, 2), ("senate-116-2-1", "voteview", 1, 0)])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM us_votes WHERE "
                                      "division_key='senate-116-1-2'").fetchone()[0], 4)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM gaps WHERE feed=?",
                                      (V.FEED,)).fetchone()[0], 2)
        # A second run stores nothing more.
        self.assertEqual(V.fill(conn, 116, built(), TODAY, TAX, WL, log=lambda *_: None)[0], 0)

    def test_dry_run_stores_nothing(self):
        conn = self.store()
        stored, _o, _g = V.fill(conn, 116, built(), TODAY, TAX, WL, dry_run=True,
                                log=lambda *_: None)
        self.assertEqual(stored, 2)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM us_divisions").fetchone()[0], 1)

    def test_check_compares_held_rolls(self):
        conn = self.store()
        rolls, tot, ok, n = V.check(conn, 116, built(), 20)
        self.assertEqual((rolls, tot, ok, n), (1, 0, 4, 4))     # yeas held as 9


class MainTests(unittest.TestCase):
    def test_main_reads_three_archived_files_a_congress(self):
        files = {"rollcalls": ROLLCALLS, "votes": VOTES, "members": MEMBERS}

        def to_csv(rs):
            out = io.StringIO()
            w = csv.DictWriter(out, fieldnames=list(rs[0]))
            w.writeheader()
            w.writerows(rs)
            return out.getvalue().encode()

        asked = []

        class Client:
            def __init__(self, raw_dir=None):
                pass

            def get_bytes(self, url, feed, slug, **kw):
                asked.append(url)
                return to_csv(files[url.split("/")[-2]])

        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "s.db")
            out = io.StringIO()
            with mock.patch.object(V, "HttpClient", Client), redirect_stdout(out):
                rc = V.main(["--congress", "116", "--db", path, "--raw-dir", tmp])
            self.assertEqual(rc, 3)                        # two gaps
            self.assertEqual(asked, [V.BASE.format(w, 116) for w in ("rollcalls", "votes", "members")])
            self.assertIn("S116: Voteview lists 5 roll call(s), the store held 0; stored 3", out.getvalue())

    def test_the_job_collects_outside_the_lock_with_its_own_heartbeat(self):
        from tools import coverage
        src = open(os.path.join(ROOT, "jobs", "us-senate-voteview-backfill.sh")).read()
        self.assertIn("\n# mini_run: collect-outside-lock\n", src)
        self.assertIn('GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-US Senate Voteview}"', src)
        self.assertIn("US Senate Voteview", coverage.ON_DEMAND)


if __name__ == "__main__":
    unittest.main()
