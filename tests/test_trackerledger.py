"""Every tracker division has its voters in the ledger (2026-09-10).

Two divisions were signed off on the tracker and published a verdict on nobody: the
card reads voters from the ledger, and the title sweep that fills the ledger could not
see them. This is the guarantee that closes that gap.
"""

import datetime
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, trackerledger as tl  # noqa: E402

CFG = {
    "issues": [{"id": "gender-medicine", "area": 3}, {"id": "single-sex-nhs", "area": 5},
               {"id": "abortion-ni", "area": 1}],
    "divisions": [{"id": 2421, "issue": "gender-medicine", "signed_off": True},
                  {"id": 2422, "issue": "single-sex-nhs", "signed_off": True},
                  {"id": 981, "issue": "abortion-ni", "house": "lords"}],
}


def breakdown_payload(division_id, n_aye=3, n_no=2, both=()):
    ayes = [{"MemberId": 1000 + i, "Name": "Aye %d" % i, "Party": "Con", "MemberFrom": "Seat %d" % i} for i in range(n_aye)]
    noes = [{"MemberId": 2000 + i, "Name": "No %d" % i, "Party": "Lab", "MemberFrom": "Seat %d" % i} for i in range(n_no)]
    for mid in both:                                    # a member in both lobbies: the recorded abstention
        ayes.append({"MemberId": mid, "Name": "Both %d" % mid, "Party": "Lab", "MemberFrom": "S"})
        noes.append({"MemberId": mid, "Name": "Both %d" % mid, "Party": "Lab", "MemberFrom": "S"})
    return {"DivisionId": division_id, "Number": 1, "Title": "Health Bill: Report Stage: New Clause %d" % division_id,
            "Date": "2026-09-08T00:00:00", "AyeCount": n_aye, "NoCount": n_no, "Ayes": ayes, "Noes": noes,
            "AyeTellers": [], "NoTellers": []}


class FakeClient(object):
    def __init__(self):
        self.calls = []

    def get_json(self, url, feed, slug, **kw):
        self.calls.append(url)
        if "lordsvotes" in url:
            raise RuntimeError("HTTP 500")          # the Lords one fails, to test the gap path
        division_id = int(url.rstrip("/").split("/")[-1].replace(".json", ""))
        return breakdown_payload(division_id)


def store():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    return db.init_db(conn)


class MissingTests(unittest.TestCase):
    def test_every_tracker_division_with_no_rows_is_missing(self):
        conn = store()
        got = tl.missing_divisions(conn, CFG)
        self.assertEqual(sorted(d for d, _h, _a, _i in got), [981, 2421, 2422])
        by_id = {d: (h, a) for d, h, a, _i in got}
        self.assertEqual(by_id[2421], ("commons", [3]))
        self.assertEqual(by_id[981], ("lords", [1]))

    def test_a_division_with_rows_is_left_alone(self):
        conn = store()
        conn.execute("INSERT INTO mp_events (member_id, date, kind, ref, line) VALUES (1, '2026-09-08', 'vote', 'div:c2421:aye', 'x')")
        conn.commit()
        self.assertNotIn(2421, [d for d, _h, _a, _i in tl.missing_divisions(conn, CFG)])

    def test_prefix_follows_the_house(self):
        self.assertEqual(tl.prefix_for("lords"), "l")
        self.assertEqual(tl.prefix_for("Lords"), "l")
        self.assertEqual(tl.prefix_for("commons"), "c")
        self.assertEqual(tl.prefix_for(None), "c")


class BothLobbiesTests(unittest.TestCase):
    """Gareth Snell, 11 September 2026: in both lobbies, ledgered as an Aye and a No,
    placed by the 5CA on the Aye side after a 'conflict'. An abstention has no side."""

    def test_a_member_in_both_lobbies_gets_one_both_event_and_a_zero_stance(self):
        from src import intel
        from src.ingest import divisions as dv
        conn = store()
        payload = breakdown_payload(2428, 2, 2, both=(4595,))
        division, voters = dv.parse_commons_breakdown(payload) if hasattr(dv, "parse_commons_breakdown") else (None, None)
        if division is None:
            class C(FakeClient):
                def get_json(self, url, feed, slug, **kw):
                    return payload
            division, voters = dv.fetch_commons_breakdown(C(), 2428)
        division.house = "Commons"
        intel.record_votes(conn, division, voters, "c", [2])
        rows = {r[0]: r[1] for r in conn.execute("SELECT ref, count(*) FROM mp_events WHERE member_id=4595 GROUP BY ref")}
        self.assertEqual(rows, {"div:c2428:both": 1})
        self.assertEqual(conn.execute("SELECT count(*) FROM mp_events WHERE ref='div:c2428:aye'").fetchone()[0], 2)
        self.assertEqual(tuple(conn.execute("SELECT stance, model FROM stance WHERE ref='div:c2428:both'").fetchone()), (0, "rule:both-lobbies"))


class EnsureTests(unittest.TestCase):
    def test_missing_commons_divisions_are_ledgered_under_the_issue_area(self):
        conn, client = store(), FakeClient()
        report = tl.ensure(conn, client, CFG, log=lambda *_a: None)
        done = {d: n for d, _h, _i, n in report if isinstance(n, int)}
        self.assertEqual(done, {2421: 5, 2422: 5})
        rows = conn.execute("SELECT ref, areas FROM mp_events WHERE ref LIKE 'div:c2421:%' ORDER BY ref").fetchall()
        self.assertEqual(len(rows), 5)
        self.assertTrue(all(r["areas"] == "[3]" for r in rows), [r["areas"] for r in rows])
        self.assertEqual(sorted({r["ref"] for r in rows}), ["div:c2421:aye", "div:c2421:no"])

    def test_a_failed_breakdown_is_a_gap_not_a_crash(self):
        conn, client = store(), FakeClient()
        report = tl.ensure(conn, client, CFG, log=lambda *_a: None)
        lords = next(r for r in report if r[0] == 981)
        self.assertEqual(lords[1], "lords")
        self.assertTrue(isinstance(lords[3], str) and lords[3].startswith("gap"))
        self.assertEqual(tl.ledger_count(conn, 2421), 5)     # the others still landed

    def test_running_twice_adds_nothing(self):
        conn, client = store(), FakeClient()
        tl.ensure(conn, client, CFG, log=lambda *_a: None)
        n1 = conn.execute("SELECT count(*) FROM mp_events").fetchone()[0]
        calls = len(client.calls)
        tl.ensure(conn, client, CFG, log=lambda *_a: None)
        self.assertEqual(conn.execute("SELECT count(*) FROM mp_events").fetchone()[0], n1)
        # only the Lords gap is retried; the ledgered ones cost no call
        self.assertEqual(len(client.calls) - calls, 1)

    def test_dry_run_fetches_nothing_and_writes_nothing(self):
        conn, client = store(), FakeClient()
        report = tl.ensure(conn, client, CFG, log=lambda *_a: None, dry_run=True)
        self.assertEqual(len(report), 3)
        self.assertEqual(client.calls, [])
        self.assertEqual(conn.execute("SELECT count(*) FROM mp_events").fetchone()[0], 0)


class AbsenceTests(unittest.TestCase):
    def test_present_that_day_but_in_neither_lobby_is_one_absent_event_with_zero_stance(self):
        conn = store()
        from src import members
        for mid in (1000, 1001, 2000, 7777, 8888):
            members.cache_put(conn, members.Member(id=mid, name="M%d" % mid, party="Lab", seat="S", house="Commons", since="2024-07-04"))
        conn.execute("UPDATE members SET current_mp = 1")
        conn.execute("UPDATE members SET current_mp = 0 WHERE id = 8888")      # a former member present in the record
        conn.executemany("INSERT INTO mp_events (member_id, date, kind, ref, line, areas) VALUES (?, '2026-09-11', 'vote', ?, 'x', '[2]')",
                         [(1000, "div:c2428:aye"), (1001, "div:c2428:aye"), (2000, "div:c2428:no")])
        conn.commit()
        present = {1000, 2000, 7777, 8888}          # 7777 voted on the closure but not on the Bill
        n = tl.record_absences(conn, 2428, "2026-09-11", "TIA: Second Reading", [2], present, log=lambda *_a: None)
        self.assertEqual(n, 1)
        rows = conn.execute("SELECT member_id, line FROM mp_events WHERE ref='div:c2428:absent'").fetchall()
        self.assertEqual([r[0] for r in rows], [7777]); self.assertIn("Did not vote, though present", rows[0][1])
        self.assertEqual(tuple(conn.execute("SELECT stance, model FROM stance WHERE ref='div:c2428:absent'").fetchone()), (0, tl.ABSENT_MODEL))
        self.assertEqual(tl.record_absences(conn, 2428, "2026-09-11", "t", [2], set(), log=lambda *_a: None), 0)
        # a teller is in the payload but not in mp_events: an explicit voted set keeps them off the absent list
        conn.execute("DELETE FROM mp_events WHERE ref='div:c2428:absent'")
        n2 = tl.record_absences(conn, 2428, "2026-09-11", "t", [2], {1000, 2000, 7777}, log=lambda *_a: None, voted={1000, 2000, 7777})
        self.assertEqual(n2, 0)

    def test_presence_is_read_from_the_days_other_archived_divisions(self):
        import gzip, json, tempfile
        raw = tempfile.mkdtemp(); os.makedirs(os.path.join(raw, "2026-09-11"))
        for did, ayes in ((2427, [5, 6]), (2428, [5, 9]), (2400, [42])):     # 2400 is another day
            payload = {"DivisionId": did, "Date": "2026-09-11T14:15:00" if did != 2400 else "2026-09-08T18:00:00",
                       "Ayes": [{"MemberId": m} for m in ayes], "Noes": [], "AyeTellers": [], "NoTellers": []}
            with gzip.open(os.path.join(raw, "2026-09-11", "division_cdetail-%d.json.gz" % did), "wb") as fh:
                fh.write(json.dumps(payload).encode())
        self.assertEqual(tl.present_that_day(raw, "2026-09-11", exclude_id=2428), {5, 6})


class SignedStanceTests(unittest.TestCase):
    """A human sign-off outranks the model (12 Sept 2026: eighteen safeguard lobby refs
    scored 0 hid the five movers from the 5CA)."""

    CFG = {"issues": [{"id": "x", "area": 2}],
           "divisions": [{"id": 2052, "issue": "x", "signed_off": True, "our_side": "aye",
                          "meaning_aye": "Backed the safeguard.", "meaning_no": "Opposed the safeguard."},
                         {"id": 999, "issue": "x", "signed_off": False, "our_side": "no",
                          "meaning_aye": "a", "meaning_no": "b"},
                         {"id": 981, "issue": "x", "house": "lords", "signed_off": True, "our_side": "aye",
                          "meaning_aye": "a", "meaning_no": "b"}]}

    def test_signed_divisions_write_plus_two_for_our_lobby_and_overwrite_the_model(self):
        conn = store()
        conn.execute("CREATE TABLE IF NOT EXISTS stance (ref TEXT PRIMARY KEY, stance INTEGER, why TEXT, model TEXT, scored_at TEXT)")
        conn.execute("INSERT INTO stance VALUES ('div:c2052:aye', 0, 'unclear', 'claude', '2026-08-01')")
        conn.commit()
        notes = []
        n = tl.apply_signed_stances(conn, self.CFG, log=notes.append)
        rows = {r[0]: (r[1], r[2][:20], r[3]) for r in conn.execute("SELECT ref, stance, why, model FROM stance")}
        self.assertEqual(rows["div:c2052:aye"][0], 2); self.assertEqual(rows["div:c2052:no"][0], -2)
        self.assertEqual(rows["div:c2052:aye"][2], tl.SIGNED_MODEL)
        self.assertEqual(rows["div:l981:aye"][0], 2)                 # the Lords prefix
        self.assertNotIn("div:c999:aye", rows)                       # unsigned: untouched
        self.assertEqual(n, 4)
        self.assertTrue(any("corrected div:c2052:aye" in x for x in notes))
        self.assertEqual(tl.apply_signed_stances(conn, self.CFG, log=notes.append), 0)   # idempotent

    def test_an_unscored_signed_division_holds_both_lobbies_at_zero(self):
        # Chris, 28 October 2026, on the school phone votes: "we are interested but
        # we won't score the vote". The old +2/-2 rows are overwritten with 0.
        cfg = {"issues": [{"id": "x", "area": 6}],
               "divisions": [{"id": 2275, "issue": "x", "signed_off": True, "our_side": tl.UNSCORED,
                              "meaning_aye": "a", "meaning_no": "b"}]}
        conn = store()
        conn.execute("CREATE TABLE IF NOT EXISTS stance (ref TEXT PRIMARY KEY, stance INTEGER, why TEXT, model TEXT, scored_at TEXT)")
        conn.execute("INSERT INTO stance VALUES ('div:c2275:aye', 2, 'old', ?, '2026-09-11')", (tl.SIGNED_MODEL,))
        conn.commit()
        tl.apply_signed_stances(conn, cfg, log=lambda *_: None)
        rows = {r[0]: (r[1], r[2]) for r in conn.execute("SELECT ref, stance, why FROM stance")}
        self.assertEqual(rows["div:c2275:aye"][0], 0)
        self.assertEqual(rows["div:c2275:no"][0], 0)
        self.assertIn("not scored", rows["div:c2275:aye"][1])

    def test_a_no_side_division_overwrites_the_models_score_with_zero(self):
        # h1495 (Ann Coffey's review clause, 2015) was signed off with no side, but
        # the model's +2 "ban on sex-selective abortion" stood until 22 Dec 2026.
        cfg = {"issues": [{"id": "x", "area": 1}],
               "divisions": [{"id": 1495, "source": "hansard", "issue": "x", "signed_off": True,
                              "our_side": "none", "meaning_aye": "a", "meaning_no": "b"}]}
        conn = store()
        conn.execute("CREATE TABLE IF NOT EXISTS stance (ref TEXT PRIMARY KEY, stance INTEGER, why TEXT, model TEXT, scored_at TEXT)")
        conn.execute("INSERT INTO stance VALUES ('div:h1495:aye', 2, 'ban', 'claude-sonnet-5', '2026-10-04')")
        conn.execute("INSERT INTO stance VALUES ('div:h1495:no', -2, 'ban', 'claude-sonnet-5', '2026-10-04')")
        conn.commit()
        tl.apply_signed_stances(conn, cfg, log=lambda *_: None)
        rows = {r[0]: (r[1], r[2], r[3]) for r in conn.execute("SELECT ref, stance, why, model FROM stance")}
        self.assertEqual(rows["div:h1495:aye"][0], 0)
        self.assertEqual(rows["div:h1495:no"][0], 0)
        self.assertIn("no side", rows["div:h1495:aye"][1])
        self.assertEqual(rows["div:h1495:aye"][2], tl.SIGNED_MODEL)


class NotAreasTests(unittest.TestCase):
    """Chris, 22 November 2026: the children's social media votes come OFF the
    parental-rights topic (area 6) entirely: "an online safety vote, not parental
    rights", and CitizenGO UK has no agreed online safety position. Not flipped, not
    scored 0, not moved to another topic: on no area, so the parental-rights sheet
    rests on the remaining parental-rights, RSHE and schools evidence. Before this
    the Aye on 15 and 22 April 2026 (Government side) placed some 240 Labour MPs at +
    and the Conservatives at - on the 16 November parental-rights sheet."""

    SOCIAL_MEDIA = {2270, 2271, 2320, 2338}    # LA37 VPNs, LA38 x3 (9 Mar, 15 Apr, 22 Apr 2026)
    SCHOOL_PHONES = {1950, 2275, 2323}         # unscored, and still on area 6

    def _vote(self, conn, mid, ref, areas, stance, date="2026-04-22"):
        from src import intel
        intel.record_event(conn, mid, date, "vote", ref, "Voted: Children's Wellbeing and Schools Bill", areas=areas)
        conn.execute("INSERT OR REPLACE INTO stance (ref, stance, why, model, scored_at) VALUES (?, ?, 'w', ?, '2026-11-22')",
                     (ref, stance, tl.SIGNED_MODEL))
        conn.commit()

    def test_the_social_media_votes_are_off_area_6_in_the_tracker(self):
        off = tl.not_areas(tl.load_config())
        for d in self.SOCIAL_MEDIA:
            self.assertEqual(off.get("div:c%d" % d), {6}, "division %d" % d)
        for d in self.SCHOOL_PHONES:
            self.assertNotIn("div:c%d" % d, off)

    def test_the_parental_rights_sheet_no_longer_rests_on_them(self):
        from src import stance
        conn = store()
        stance.ensure_table(conn)
        conn.execute("INSERT INTO members (id, name, party, seat, house) VALUES (1, 'A', 'Labour', 'S1', 'Commons')")
        conn.execute("INSERT INTO members (id, name, party, seat, house) VALUES (2, 'B', 'Conservative', 'S2', 'Commons')")
        # A: a Government-side Aye on 22 April, and nothing else on parental rights.
        self._vote(conn, 1, "div:c2338:aye", [6], 2)
        # B: a No on 15 April, and a vote against an RSE regulation (with us).
        self._vote(conn, 2, "div:c2320:no", [6], -2, date="2026-04-15")
        self._vote(conn, 2, "div:c1583:no", [6], 2, date="2023-06-28")
        tl.apply_not_areas(conn, tl.load_config(), log=lambda *_: None)
        rows = {r["member_id"]: r for r in stance.suggest_rows(conn, 6)}
        self.assertNotIn(1, rows)                                   # no parental-rights evidence left
        self.assertEqual(rows[2]["decided_ref"], "div:c1583:no")     # placed on the RSE vote alone
        self.assertNotIn("div:c2320", rows[2]["comments"])
        # The vote stays on the record, on no area, with its sign-off.
        got = conn.execute("SELECT areas FROM mp_events WHERE ref = 'div:c2338:aye'").fetchone()[0]
        self.assertIsNone(got)
        self.assertEqual(conn.execute("SELECT stance FROM stance WHERE ref = 'div:c2338:aye'").fetchone()[0], 2)

    def test_only_the_named_area_comes_off_and_a_rerun_changes_nothing(self):
        cfg = {"issues": [{"id": "x", "area": 6}],
               "divisions": [{"id": 2338, "issue": "x", "not_areas": [6]}, {"id": 2275, "issue": "x"}]}
        conn = store()
        stance_rows = [("div:c2338:aye", [6, 7]), ("div:c2338:no", [6]), ("div:c2338:absent", [6]),
                       ("div:c23380:aye", [6]), ("div:c2275:aye", [6])]
        from src import intel
        for i, (ref, areas) in enumerate(stance_rows):
            intel.record_event(conn, i + 1, "2026-04-22", "vote", ref, "x", areas=areas)
        self.assertEqual(tl.apply_not_areas(conn, cfg, log=lambda *_: None), 3)
        got = {r[0]: r[1] for r in conn.execute("SELECT ref, areas FROM mp_events")}
        self.assertEqual(got["div:c2338:aye"], "[7]")
        self.assertIsNone(got["div:c2338:no"])
        self.assertIsNone(got["div:c2338:absent"])
        self.assertEqual(got["div:c23380:aye"], "[6]")              # another division, untouched
        self.assertEqual(got["div:c2275:aye"], "[6]")
        self.assertEqual(tl.apply_not_areas(conn, cfg, log=lambda *_: None), 0)

    def test_a_division_off_its_issue_area_is_ledgered_without_it(self):
        cfg = {"issues": [{"id": "x", "area": 6}],
               "divisions": [{"id": 2338, "issue": "x", "not_areas": [6]}, {"id": 2275, "issue": "x"}]}
        got = {d: a for d, _h, a, _i in tl.missing_divisions(store(), cfg)}
        self.assertEqual(got, {2338: [], 2275: [6]})


class StoreTests(unittest.TestCase):
    """Against the real store, when it is here: no signed-off tracker division may be
    publishing a verdict on voters the ledger does not hold. Thirteen were, on
    2026-09-10, and nothing measured it."""

    def test_every_signed_off_tracker_division_has_voters_in_the_ledger(self):
        path = os.path.join(ROOT, "data", "parl-monitor.db")
        if not os.path.exists(path):
            self.skipTest("no store")
        cfg = tl.load_config()
        signed = {int(d["id"]) for d in cfg.get("divisions") or [] if d.get("id") and d.get("signed_off")}
        conn = sqlite3.connect("file:%s?mode=ro" % path, uri=True)
        try:
            missing = [(d, h, i) for d, h, _a, i in tl.missing_divisions(conn, cfg) if d in signed]
        finally:
            conn.close()
        self.assertEqual(missing, [],
                         "signed-off divisions with no voters in the ledger (run "
                         "tools/ledger_tracker_divisions.py, then push the store): %s" % missing)


if __name__ == "__main__":
    unittest.main()
