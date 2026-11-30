"""The Commons vote forecast's backtest (src/vote_forecast.py; Chris, 27 November
2026: "Start the backtest"). A small made-up Commons, so no store is needed."""
import math
import os
import random
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import vote_forecast as vf  # noqa: E402


def store(divisions, votes):
    """divisions [(id, date, title)], votes [(division, member, side, party)]."""
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE cv_divisions (division_id INTEGER, date TEXT, title TEXT, ayes INTEGER, noes INTEGER)")
    conn.execute("CREATE TABLE cv_votes (division_id INTEGER, member_id INTEGER, side TEXT, party TEXT)")
    conn.executemany("INSERT INTO cv_divisions VALUES (?, ?, ?, 0, 0)", divisions)
    conn.executemany("INSERT INTO cv_votes VALUES (?, ?, ?, ?)", votes)
    return conn


class PiecesTests(unittest.TestCase):
    def test_load_counts_tellers_and_keeps_absent_members_on_the_roll(self):
        conn = store([(1, "2025-01-01", "A Bill")],
                     [(1, 10, "A", "Lab"), (1, 11, "TA", "Lab"), (1, 12, "TN", "Con"), (1, 13, "X", "Con")])
        data = vf.load(conn)
        self.assertEqual(data["votes"][1], {10: ("A", "Lab"), 11: ("A", "Lab"), 12: ("N", "Con")})
        self.assertEqual(data["present"][1], {10: "Lab", 11: "Lab", 12: "Con", 13: "Con"})

    def test_a_line_needs_three_votes_and_no_tie(self):
        rows = {1: ("A", "Lab"), 2: ("A", "Lab"), 3: ("N", "Lab"),
                4: ("N", "Con"), 5: ("N", "Con"),                       # two: no line
                6: ("A", "LD"), 7: ("N", "LD"), 8: ("A", "LD"), 9: ("N", "LD"),   # tied: no line
                10: ("A", "Independent"), 11: ("A", "Independent"), 12: ("A", "Independent")}
        self.assertEqual(vf.lines(rows), {"Lab": "A"})

    def test_fit_recovers_a_known_slope(self):
        rnd = random.Random(1)
        X = [(rnd.uniform(-3, 3),) for _ in range(4000)]
        y = [int(rnd.random() < vf.sigmoid(0.5 + 2.0 * x[0])) for x in X]
        w = vf.fit(X, y)
        self.assertAlmostEqual(w[0], 0.5, delta=0.15)
        self.assertAlmostEqual(w[1], 2.0, delta=0.25)

    def test_auc_and_scores(self):
        self.assertEqual(vf.auc([0.9, 0.8, 0.2, 0.1], [1, 1, 0, 0]), 1.0)
        self.assertEqual(vf.auc([0.1, 0.2, 0.8, 0.9], [1, 1, 0, 0]), 0.0)
        self.assertEqual(vf.auc([0.5, 0.5], [1, 0]), 0.5)
        self.assertIsNone(vf.auc([0.5], [1]))
        s = vf.scores([0.9, 0.1], [1, 0])
        self.assertEqual(s["accuracy"], 1.0)
        self.assertAlmostEqual(s["log_loss"], -math.log(0.9))
        self.assertAlmostEqual(s["brier"], 0.01)

    def test_free_votes_are_known_by_title(self):
        free = ["Terminally Ill Adults (End of Life) Bill", "Abortion"]
        self.assertTrue(vf.is_free("Terminally Ill Adults (End of Life) Bill: Third Reading", free))
        self.assertFalse(vf.is_free("Crime and Policing Bill: New Clause 1", free))


class SignedTests(unittest.TestCase):
    def test_only_signed_commons_divisions_this_parliament(self):
        data = {"divisions": [{"id": 1885, "date": "2024-12-10", "title": "Finance Bill Committee: New Clause 5"},
                              {"id": 1877, "date": "2024-11-29", "title": "TIA Bill: Second Reading"},
                              {"id": 2192, "date": "2025-11-24", "title": "English Devolution Bill"},
                              {"id": 900, "date": "2023-01-01", "title": "Old"},
                              {"id": 2000, "date": "2025-01-01", "title": "Unsigned"}]}
        tracker = {"divisions": [
            {"id": 1885, "house": "lords", "issue": "assisted-suicide", "signed_off": True, "our_side": "aye"},
            {"id": 2192, "source": "hansard", "issue": "third-party-campaigning-2013", "signed_off": True, "our_side": "aye"},
            {"id": 1877, "issue": "assisted-suicide", "signed_off": True, "our_side": "no"},
            {"id": 900, "issue": "x", "signed_off": True, "our_side": "no"},
            {"id": 2000, "issue": "x", "signed_off": False, "our_side": "no"},
            {"id": 1877, "issue": "x", "signed_off": True, "our_side": "unscored"}]}
        got = vf.signed_divisions(tracker, data)
        self.assertEqual([(d["id"], d["our_side"]) for d in got], [(1877, "N")])

    def test_a_bill_asked_again_is_one_issue(self):
        self.assertEqual(vf.cluster("assisted-suicide-2026"), "assisted-suicide")
        self.assertEqual(vf.cluster("abortion"), "abortion")


def commons(n_members=60, days=6, seed=3):
    """Members with a fixed conscience on one free-vote issue, across two parties
    that split on it, plus whipped divisions where a few habitual rebels break."""
    rnd = random.Random(seed)
    party = {m: ("Lab" if m % 2 else "Con") for m in range(n_members)}
    with_us = {m: rnd.random() < (0.3 if party[m] == "Lab" else 0.6) for m in range(n_members)}
    rebel = {m: m % 10 == 0 for m in range(n_members)}
    divisions, votes, signed = [], [], []
    did = 1
    for day in range(days):
        date = "2025-0{0}-01".format(day + 1)
        divisions.append((did, date, "Terminally Ill Adults (End of Life) Bill: Amendment {0}".format(day)))
        for m in range(n_members):
            side = "N" if with_us[m] else "A"                # our_side is no
            votes.append((did, m, side, party[m]))
        signed.append({"id": did, "date": date, "title": divisions[-1][2], "issue": "assisted-suicide", "our_side": "N"})
        did += 1
        for k in range(5):
            divisions.append((did, date, "Whipped Bill: Clause {0}".format(k)))
            for m in range(n_members):
                line = "A" if party[m] == "Lab" else "N"
                breaks = rebel[m] and rnd.random() < 0.5
                votes.append((did, m, ("N" if line == "A" else "A") if breaks else line, party[m]))
            did += 1
    return store(divisions, votes), signed


class BacktestTests(unittest.TestCase):
    FREE = ["Terminally Ill Adults (End of Life) Bill"]

    def test_whipped_ranks_the_habitual_rebels(self):
        conn, _ = commons()
        got = vf.backtest_whipped(vf.load(conn), "2025-03-01", self.FREE)
        self.assertGreater(got["model"]["auc"], 0.9)
        self.assertLess(got["model"]["log_loss"], got["baseline"]["log_loss"])
        self.assertEqual(got["divisions"], 20)                # four days of five whipped divisions scored

    def test_free_votes_follow_the_member_not_the_party(self):
        conn, signed = commons()
        data = vf.load(conn)
        res = vf.backtest_our_ground(data, signed, self.FREE)
        self.assertEqual(len(res), 4)                          # the first two days only train
        self.assertTrue(all(r["free"] for r in res))
        member = vf.summary(res, "member")
        party = vf.summary(res, "party")
        self.assertEqual(member["accuracy"], 1.0)
        self.assertLess(party["accuracy"], 0.8)
        for r in res:
            self.assertAlmostEqual(r["models"]["member"]["tally"], r["with_us"], delta=3)
            self.assertEqual(r["models"]["line"]["p"], [r["models"]["line"]["p"][0]] * r["voters"])   # no line on a free vote

    def test_a_forecast_never_sees_its_own_day(self):
        conn, signed = commons(days=3)
        data = vf.load(conn)
        before = vf.backtest_our_ground(data, signed, self.FREE)
        last = signed[-1]["id"]
        for m in list(data["votes"][last]):                    # everyone flips on the scored day
            side, party = data["votes"][last][m]
            data["votes"][last][m] = ("A" if side == "N" else "N", party)
        after = vf.backtest_our_ground(data, signed, self.FREE)
        self.assertEqual(before[-1]["models"]["member"]["p"], after[-1]["models"]["member"]["p"])
        self.assertNotEqual(before[-1]["with_us"], after[-1]["with_us"])


def with_words(conn, n_members=60):
    """Each member's words on area 2, before any division: +2 where their first free vote
    was with us, -2 where not, plus a vote event and a neutral reading, both to be ignored."""
    conn.execute("CREATE TABLE mp_events (member_id INTEGER, date TEXT, kind TEXT, ref TEXT, line TEXT, areas TEXT, excerpt TEXT)")
    conn.execute("CREATE TABLE stance (ref TEXT PRIMARY KEY, stance INTEGER, why TEXT, model TEXT, scored_at TEXT)")
    first = dict(conn.execute("SELECT member_id, side FROM cv_votes WHERE division_id = 1"))
    for m in range(n_members):
        conn.execute("INSERT INTO mp_events VALUES (?, '2024-12-01', 'debate', ?, '', '[2]', '')", (m, "hansard:{0}".format(m)))
        conn.execute("INSERT INTO stance VALUES (?, ?, '', '', '')", ("hansard:{0}".format(m), 2 if first[m] == "N" else -2))
        conn.execute("INSERT INTO mp_events VALUES (?, '2024-12-02', 'vote', ?, '', '[2]', '')", (m, "div:c1:no"))
        conn.execute("INSERT INTO mp_events VALUES (?, '2024-12-03', 'pq', ?, '', '[2]', '')", (m, "pq:{0}".format(m)))
        conn.execute("INSERT INTO stance VALUES (?, 0, '', '', '')", ("pq:{0}".format(m),))
    conn.execute("INSERT INTO stance VALUES ('div:c1:no', -2, '', '', '')")
    return conn


FREE = ["Terminally Ill Adults (End of Life) Bill"]


class SpeechTests(unittest.TestCase):
    def test_a_lean_is_the_shrunk_mean_of_readings_before_the_day(self):
        sp = vf.Speeches([("2025-01-01", (2,), 2), ("2025-03-01", (2, 7), -1)])
        self.assertEqual(sp.lean(2, "2025-02-01"), (1.0 / (1 + vf.SPEECH_SHRINK), 1))
        self.assertEqual(sp.lean(2, "2025-01-01"), (0.0, 0))           # a reading on the day itself does not count
        self.assertAlmostEqual(sp.lean("*")[0], 0.5 / (2 + vf.SPEECH_SHRINK))
        self.assertEqual(sp.lean(9), (0.0, 0))

    def test_load_takes_words_not_votes_and_drops_neutral_readings(self):
        conn, _ = commons()
        got = vf.load_speeches(with_words(conn))
        self.assertEqual(got[0].lean("*")[1], 1)                      # the debate only
        self.assertEqual(vf.load_speeches(commons()[0]), {})          # no ledger: no words

    def test_words_count_only_on_a_free_vote_by_a_member_with_no_record(self):
        conn, signed = commons()
        f = vf.Forecaster(FREE, {"assisted-suicide": 2}, vf.load_speeches(with_words(conn)))
        words = lambda line: f.features(0, "Con", "assisted-suicide", line, "2025-01-01")["member"][-1]
        self.assertNotEqual(words(None), 0.0)                          # free, no record
        self.assertEqual(words(1.0), 0.0)                              # whipped
        data = vf.load(conn)
        d = signed[0]
        f.commit(d, f.add(d, data["votes"][d["id"]], data["present"][d["id"]], {}), data["present"][d["id"]])
        self.assertEqual(words(None), 0.0)                             # now has a record

    def test_on_a_new_question_words_beat_the_party(self):
        conn, signed = commons()
        data = vf.load(conn)
        rows = vf.backtest_cold(data, signed, FREE, {"assisted-suicide": 2}, vf.load_speeches(with_words(conn)))
        self.assertTrue(rows)
        for r in rows:
            self.assertEqual(r["with_words"][2], 60)
            self.assertGreaterEqual(r["with_words"][0], r["without"][0])
            self.assertLess(r["with_words"][1], r["without"][1])       # surer, and right


class ReportTests(unittest.TestCase):
    def test_the_report_has_no_em_dash_and_names_the_oracle(self):
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import vote_forecast_backtest as tool
        conn, signed = commons()
        data = vf.load(conn)
        text = tool.report(vf.backtest_whipped(data, "2025-03-01", BacktestTests.FREE),
                           vf.backtest_our_ground(data, signed, BacktestTests.FREE), "2026-11-27")
        self.assertNotIn("—", text)
        self.assertIn("oracle", text)
        self.assertIn("## Headline", text)


def lords_store():
    """Four peers' votes on two Lords divisions in the member ledger, one peer who has
    left the House, one introduced after the first division, and the whip table."""
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE mp_events (member_id INTEGER, date TEXT, kind TEXT, ref TEXT, line TEXT, areas TEXT, excerpt TEXT)")
    conn.execute("CREATE TABLE members (id INTEGER PRIMARY KEY, name TEXT, party TEXT, seat TEXT, house TEXT, "
                 "current_mp INTEGER, since TEXT, list_as TEXT, current_peer INTEGER)")
    conn.execute("CREATE TABLE division_whip (ref_base TEXT PRIMARY KEY, whipped INTEGER)")
    conn.executemany("INSERT INTO members (id, party, house, since, current_peer) VALUES (?, ?, 'Lords', ?, ?)", [
        (1, "Conservative", "2000-01-01", 1), (2, "Crossbench", "2000-01-01", 1), (3, "Bishops", "2000-01-01", None),
        (4, "Labour", "2025-06-01", 1), (5, "Labour", "2000-01-01", 1), (6, "Labour", "2000-01-01", None),
        (7, "Conservative", "2000-01-01", 1)])
    ev = [(1, "2025-01-10", "div:l10:aye", "Voted Aye: Assisted Dying Bill [HL]"),
          (2, "2025-01-10", "div:l10:no", "Voted No: Assisted Dying Bill [HL]"),
          (3, "2025-01-10", "div:l10:no", "Voted No: Assisted Dying Bill [HL]"),
          (1, "2026-03-18", "div:l20:no", "Voted No: Crime and Policing Bill"),
          (4, "2026-03-18", "div:l20:aye", "Voted Aye: Crime and Policing Bill"),
          (5, "2026-03-18", "div:l20:aye", "Voted Aye: Crime and Policing Bill"),
          (7, "2026-03-18", "div:l20:no", "Voted No: Crime and Policing Bill"),
          (8, "2026-03-18", "div:c20:aye", "Voted Aye: a Commons division")]
    conn.executemany("INSERT INTO mp_events VALUES (?, ?, 'vote', ?, ?, '[2]', '')", ev)
    conn.execute("INSERT INTO division_whip VALUES ('div:l20', 1)")
    return conn


class LordsTests(unittest.TestCase):
    def test_load_lords_reads_the_ledger_with_flags_rolls_and_party_on_the_day(self):
        data = vf.load_lords(lords_store(), party_at={(10, 1): "Non-affiliated"}, whipped={10: False, 20: False})
        self.assertEqual([d["id"] for d in data["divisions"]], [10, 20])          # never the Commons ref
        first, second = data["divisions"]
        self.assertEqual(first["title"], "Assisted Dying Bill [HL]")
        self.assertTrue(first["free"])                                          # from the archived flag
        self.assertFalse(second["free"])                                        # the store's division_whip wins
        self.assertEqual(data["votes"][10][1], ("A", "Non-affiliated"))         # party on the day
        self.assertEqual(data["votes"][20][1], ("N", "Conservative"))           # party now, without one
        self.assertEqual(set(data["present"][10]), {1, 2, 3, 5, 7})             # 4 not yet introduced; 6 never seen after
        self.assertEqual(set(data["present"][20]), {1, 2, 4, 5, 7})             # 3 has left the House
        self.assertIs(data["no_line"], vf.LORDS_NO_LINE)

    def test_crossbenchers_and_bishops_have_no_line(self):
        rows = {m: ("A", "Crossbench") for m in range(5)}
        rows.update({m: ("N", "Bishops") for m in range(5, 10)})
        rows.update({m: ("A", "Labour") for m in range(10, 14)})
        self.assertEqual(vf.lines(rows, vf.LORDS_NO_LINE), {"Labour": "A"})
        self.assertEqual(vf.lines(rows), {"Crossbench": "A", "Bishops": "N", "Labour": "A"})   # the Commons rule unchanged

    def test_lords_sides_come_from_lords_entries_and_drafts_only_when_asked(self):
        data = vf.load_lords(lords_store(), whipped={10: False})
        tracker = {"divisions": [
            {"id": 10, "house": "lords", "issue": "assisted-suicide", "signed_off": True, "our_side": "no"},
            {"id": 20, "house": "lords", "issue": "abortion-pills", "signed_off": False, "our_side": "aye"},
            {"id": 20, "issue": "abortion-pills", "signed_off": True, "our_side": "aye"}]}       # a Commons entry
        got = vf.signed_divisions(tracker, data, since=None, house="lords")
        self.assertEqual([(d["id"], d["our_side"], d["free"]) for d in got], [(10, "N", True)])
        drafts = vf.signed_divisions(tracker, data, since=None, house="lords", signed_only=False)
        self.assertEqual([d["id"] for d in drafts], [10, 20])
        self.assertEqual([d["id"] for d in vf.signed_divisions(tracker, data, since=None)], [20])   # Commons entries only

    def test_a_division_flag_beats_the_title_rule(self):
        f = vf.Forecaster(["Abortion"])
        self.assertTrue(f.is_free({"title": "Crime and Policing Bill", "free": True}))
        self.assertFalse(f.is_free({"title": "Abortion (Amendment) Bill", "free": False}))
        self.assertTrue(f.is_free({"title": "Abortion (Amendment) Bill"}))
        self.assertTrue(f.is_free("Abortion (Amendment) Bill"))

    def test_free_divisions_can_be_scored_for_breaks(self):
        conn, _ = commons()
        data = vf.load(conn)
        for d in data["divisions"]:
            d["free"] = d["title"].startswith("Whipped")          # flags flipped: the whipped ones now count as free
        got = vf.backtest_whipped(data, "2025-03-01", free=True)
        self.assertEqual(got["divisions"], 20)
        self.assertEqual(vf.backtest_whipped(data, "2025-03-01")["divisions"], 4)    # the six Bill votes, now whipped

    def test_the_lords_section_reads_plainly(self):
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import vote_forecast_backtest as tool
        conn, signed = commons()
        data = vf.load(conn)
        res = vf.backtest_our_ground(data, signed, BacktestTests.FREE)
        whip = vf.backtest_whipped(data, "2025-03-01", BacktestTests.FREE)
        text = tool.lords_section(data, signed[:2], res, res, whip, whip,
                                  {"sitting": 60, "signed": 60, "sided": 60, "drafts": 4})
        self.assertNotIn("\u2014", text)
        self.assertIn("# The Lords", text)
        self.assertIn("provisional", text)
        self.assertIn("not staff's", text)


if __name__ == "__main__":
    unittest.main()
