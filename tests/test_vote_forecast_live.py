"""The live Commons vote forecast, leverage list and ledger (src/vote_forecast_live.py,
tools/make_vote_forecast.py; Chris, 27 November 2026: "Build in all of these").
A small made-up Commons (tests/test_vote_forecast.commons), so no store is needed."""
import datetime
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import vote_forecast as vf  # noqa: E402
from src import vote_forecast_live as vfl  # noqa: E402
from test_vote_forecast import commons  # noqa: E402

FREE = ["Terminally Ill Adults (End of Life) Bill"]
TARGET = {"key": "as-next", "title": "The next assisted suicide vote", "issue": "assisted-suicide-2026",
          "our_side": "no", "free": True, "match": "Terminally Ill Adults"}


def world(n_members=60, days=6, sinn_fein=(), seats_csv=True):
    """The made-up Commons with a members table, a few upcoming items and a seat file."""
    conn, signed = commons(n_members=n_members, days=days)
    conn.execute("CREATE TABLE members (id INTEGER, name TEXT, party TEXT, seat TEXT, current_mp INTEGER)")
    for m in range(n_members):
        party = "Sinn Féin" if m in sinn_fein else ("Labour (Co-op)" if m == 1 else ("Lab" if m % 2 else "Con"))
        conn.execute("INSERT INTO members VALUES (?, ?, ?, ?, 1)", (m, "Member {0}".format(m), party, "Seat {0}".format(m)))
    conn.execute("CREATE TABLE items (event_date TEXT, title TEXT, issue_areas TEXT, source_feed TEXT)")
    conn.executemany("INSERT INTO items VALUES (?, ?, ?, 'whatson')", [
        ("2026-12-04", "Commons Private Members' Bills. Hospice Funding Bill: Second Reading", '["end-of-life"]'),
        ("2026-12-04", "Commons. Terminally Ill Adults (End of Life) Bill: Second Reading", '["end-of-life"]'),
        ("2026-12-04", "Commons. Finance Bill: Committee", "[]"),
        ("2027-06-01", "Commons. Far off Bill: Second Reading", '["life"]')])
    tracker = {"divisions": [{"id": d["id"], "issue": "assisted-suicide", "signed_off": True, "our_side": "no",
                              "landmark": i % 2 == 0} for i, d in enumerate(signed)],
               "issues": [{"id": "assisted-suicide", "area": 2}, {"id": "assisted-suicide-2026", "area": 2}]}
    path = os.path.join(tempfile.gettempdir(), "no-such-seat-file.csv")
    if seats_csv:
        fd, path = tempfile.mkstemp(suffix=".csv")
        with os.fdopen(fd, "w") as fh:
            fh.write("seat,supporters,marketable,supporters_projected,marketable_projected,source,as_of\n")
            for m in range(n_members):
                fh.write("Seat {0},{1},{2},,,test,2026-11-23\n".format(m, 100 + m, 50 + m))
    return conn, tracker, path


class PiecesTests(unittest.TestCase):
    def test_targets_need_a_key_a_title_an_issue_and_our_side(self):
        got = vfl.targets({"targets": [
            dict(TARGET, expected=datetime.date(2027, 1, 15), lines={"Labour (Co-op)": "aye", "Con": "no", "X": "maybe"}),
            {"key": "no-side", "title": "t", "issue": "i"},
            {"title": "no key", "issue": "i", "our_side": "aye"}]})
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0]["our_side"], vf.NO)
        self.assertEqual(got[0]["expected"], "2027-01-15")
        self.assertEqual(got[0]["lines"], {"Labour": vf.AYE, "Con": vf.NO})

    def test_the_seeded_config_is_valid(self):
        got = vfl.targets()
        self.assertTrue(got)
        self.assertTrue(all(t["our_side"] in (vf.AYE, vf.NO) for t in got))

    def test_win_chance_is_even_on_a_coin_toss_and_the_spread_tempers_it(self):
        even = [{"p": 0.5, "pv": 1.0}] * 100
        self.assertAlmostEqual(vfl.win_chance(even), 0.5)
        ahead = [{"p": 0.55, "pv": 1.0}] * 600
        self.assertGreater(vfl.win_chance(ahead), 0.99)
        self.assertLess(vfl.win_chance(ahead, margin_sd=55), vfl.win_chance(ahead, margin_sd=30))
        self.assertGreater(vfl.win_chance(ahead, margin_sd=55), 0.5)

    def test_turnout_shrinks_to_the_house_not_to_a_half(self):
        f = vf.Forecaster(FREE)
        d = {"id": 1, "date": "2025-01-01", "title": "Terminally Ill Adults (End of Life) Bill: Second Reading",
             "issue": "assisted-suicide", "our_side": vf.NO, "landmark": True}
        roll = {m: "Lab" for m in range(10)}
        for k in range(2):
            rows = {m: ("N", "Lab") for m in range(9)}             # nine of ten vote, twice
            f.commit(dict(d, id=k + 1), f.add(dict(d, id=k + 1), rows, roll, {}), roll)
        self.assertGreater(f.turnout(0, "assisted-suicide", landmark=True), 0.9)   # (2 + 2*.9)/4 = .95, not .75
        self.assertLess(f.turnout(9, "assisted-suicide", landmark=True), 0.5)


class BuildTests(unittest.TestCase):
    def build(self, ledger=None, today="2026-11-27", target=None, **kw):
        conn, tracker, path = world(**kw)
        self.addCleanup(lambda: path and os.path.exists(path) and os.remove(path))
        ledger = {} if ledger is None else ledger
        out = vfl.build(conn, today, ledger, cfg={"targets": [target or TARGET]}, tracker=tracker,
                        free_titles=FREE, seat_path=path)
        return conn, out, ledger

    def test_every_sitting_member_is_forecast_and_the_tally_adds_up(self):
        _, out, _ = self.build()
        fc = out["targets"][0]["forecast"]
        self.assertEqual(len(fc["rows"]), 60)
        self.assertAlmostEqual(fc["with_us"] + fc["against"], fc["voters"])
        self.assertTrue(fc["free"])
        self.assertTrue(all(0 < r["p"] < 1 for r in fc["rows"]))
        self.assertEqual(next(r for r in fc["rows"] if r["id"] == 1)["party"], "Labour")   # (Co-op) votes as Labour

    def test_leverage_is_uncertainty_times_turnout_times_supporters(self):
        _, out, _ = self.build(sinn_fein=(4,))
        rows = {r["id"]: r for r in out["targets"][0]["forecast"]["rows"]}
        r = rows[7]
        self.assertEqual(r["marketable"], 57)
        self.assertAlmostEqual(r["leverage"], r["pv"] * 4 * r["p"] * (1 - r["p"]) * 57)
        self.assertEqual(rows[4]["pv"], 0.0)                       # Sinn Féin never take their seats
        self.assertEqual(rows[4]["leverage"], 0.0)

    def test_no_seat_file_means_no_leverage_but_a_forecast(self):
        _, out, _ = self.build(seats_csv=False)
        self.assertTrue(out["targets"][0]["forecast"]["rows"])
        self.assertFalse(out["seats"])

    def test_candidates_are_upcoming_commons_business_on_our_ground_without_a_target(self):
        _, out, _ = self.build()
        titles = [c["title"] for c in out["candidates"]]
        self.assertEqual(len(titles), 1)
        self.assertIn("Hospice Funding Bill", titles[0])            # the target's match, no areas, too far: left out


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.b = BuildTests()
        self.b.addCleanup = self.addCleanup

    def test_a_forecast_is_kept_each_day_until_the_expected_day(self):
        target = dict(TARGET, expected="2026-12-01")
        _, _, ledger = self.b.build(today="2026-11-27", target=target)
        self.b.build(ledger=ledger, today="2026-11-27", target=target)             # same day: replaced, not added
        self.b.build(ledger=ledger, today="2026-11-28", target=target)
        self.b.build(ledger=ledger, today="2026-12-01", target=target)             # the day: no new forecast
        e = ledger["targets"]["as-next"]
        self.assertEqual([f["on"] for f in e["forecasts"]], ["2026-11-27", "2026-11-28"])
        self.assertEqual(len(e["members"]), 60)
        self.assertNotIn("scored", e)

    def test_the_vote_is_scored_against_the_last_forecast_before_it_and_frozen(self):
        conn, _, ledger = self.b.build(today="2026-11-27", target=dict(TARGET, expected="2026-12-01"))
        # The division arrives: add it to a fresh copy of the world and score.
        conn2, tracker, path = world()
        self.addCleanup(lambda: os.remove(path))
        conn2.execute("INSERT INTO cv_divisions VALUES (999, '2026-12-01', 'Terminally Ill Adults (End of Life) Bill: Second Reading', 0, 0)")
        conn2.executemany("INSERT INTO cv_votes VALUES (999, ?, ?, ?)",
                          [(m, "N" if m < 35 else "A", "Lab" if m % 2 else "Con") for m in range(60)])
        target = dict(TARGET, expected="2026-12-01")
        vfl.build(conn2, "2026-12-02", ledger, cfg={"targets": [target]}, tracker=tracker, free_titles=FREE, seat_path=path)
        sc = ledger["targets"]["as-next"]["scored"]
        self.assertEqual((sc["division"], sc["with_us"], sc["against"], sc["won"]), (999, 35, 25, True))
        self.assertEqual(sc["forecast_on"], "2026-11-27")
        self.assertEqual(sc["members_scored"], 60)
        before = dict(sc)
        vfl.build(conn2, "2026-12-09", ledger, cfg={"targets": [target]}, tracker=tracker, free_titles=FREE, seat_path=path)
        self.assertEqual(ledger["targets"]["as-next"]["scored"], before)
        self.assertEqual(len(ledger["targets"]["as-next"]["forecasts"]), 1)

    def test_a_vote_with_no_forecast_before_it_says_so(self):
        conn, tracker, path = world()
        self.addCleanup(lambda: os.remove(path))
        conn.execute("INSERT INTO cv_divisions VALUES (999, '2026-12-01', 'Terminally Ill Adults (End of Life) Bill: Second Reading', 0, 0)")
        ledger = {}
        vfl.build(conn, "2026-12-02", ledger, cfg={"targets": [dict(TARGET, division=999)]}, tracker=tracker,
                  free_titles=FREE, seat_path=path)
        self.assertIn("no forecast", ledger["targets"]["as-next"]["scored"]["note"])


class SendsTests(unittest.TestCase):
    """Did the sends move them? (Chris, 27 November 2026: "Build the send-tracking loop")."""

    def test_effect_finds_a_real_gap_and_not_a_made_up_one(self):
        import random
        rnd = random.Random(5)
        rows = []
        for i in range(600):
            p = rnd.random()
            reached = i % 2 == 0
            y = int(rnd.random() < min(1.0, p + (0.15 if reached else 0)))
            rows.append((min(int(p * 5), 4), reached, y - p, i))
        got = vfl.effect(rows, permutations=400)
        self.assertGreater(got["estimate"], 0.05)
        self.assertLess(got["p"], 0.05)
        self.assertIn("beat their forecasts", got["verdict"])
        null = []
        for i in range(600):
            p = rnd.random()
            null.append((min(int(p * 5), 4), i % 2 == 0, int(rnd.random() < p) - p, i))
        got = vfl.effect(null, permutations=400)
        self.assertGreater(got["p"], 0.05)
        self.assertIn("No clear effect", got["verdict"])

    def test_too_few_members_says_so(self):
        rows = [(0, i < 5, 0.3 if i < 5 else -0.1, i) for i in range(50)]
        self.assertIn("Too few members", vfl.effect(rows, permutations=50)["verdict"])

    def test_sends_after_the_vote_do_not_count(self):
        entry = {"our_side": vf.NO, "members": {"1": [0.5, 1.0]},
                 "pushes": [{"date": "2026-12-02", "note": "", "all": True, "seats": {"seat 1": 10}}]}
        data = {"votes": {9: {1: ("N", "Lab")}}}
        self.assertIsNone(vfl.residuals(entry, data, {"id": 9, "date": "2026-12-01"}, {1: "Seat 1"}, lambda x: x.lower()))


class SendsBuildTests(unittest.TestCase):
    def setUp(self):
        self.b = BuildTests()
        self.b.addCleanup = self.addCleanup

    def test_send_recorded_before_the_vote_is_scored_after_it(self):
        reached = ["Seat {0}".format(m) for m in range(0, 60, 2)]
        target = dict(TARGET, expected="2026-12-01", pushes=[{"date": "2026-11-28", "seats": reached, "note": "test send"}])
        _, out, ledger = self.b.build(today="2026-11-28", target=target)
        e = ledger["targets"]["as-next"]
        self.assertEqual(len(e["pushes"]), 1)
        self.assertEqual(e["pushes"][0]["seats"]["seat 2"], 52)          # marketable in Seat 2, that day
        self.assertIsNone(out["targets"][0]["sends"])                     # not voted yet
        self.b.build(ledger=ledger, today="2026-11-29", target=target)
        self.assertEqual(len(ledger["targets"]["as-next"]["pushes"]), 1)  # copied once
        conn2, tracker, path = world()
        self.addCleanup(lambda: os.remove(path))
        conn2.execute("INSERT INTO cv_divisions VALUES (999, '2026-12-01', 'Terminally Ill Adults (End of Life) Bill: Second Reading', 0, 0)")
        conn2.executemany("INSERT INTO cv_votes VALUES (999, ?, ?, ?)",
                          [(m, "N" if m % 2 == 0 else "A", "Lab" if m % 2 else "Con") for m in range(60)])
        got = vfl.build(conn2, "2026-12-02", ledger, cfg={"targets": [target]}, tracker=tracker,
                        free_titles=FREE, seat_path=path)
        sends = got["targets"][0]["sends"]
        self.assertEqual((sends["reached"], sends["not_reached"]), (30, 30))
        self.assertGreater(sends["estimate"], 0)
        self.assertEqual(got["sends_votes"], 1)
        self.assertIsNotNone(got["sends"])

    def test_a_send_logged_after_the_vote_rebuilds_the_forecast_from_before_it(self):
        conn, tracker, path = world()
        self.addCleanup(lambda: os.remove(path))
        conn.execute("INSERT INTO cv_divisions VALUES (999, '2026-12-01', 'Terminally Ill Adults (End of Life) Bill: Second Reading', 0, 0)")
        conn.executemany("INSERT INTO cv_votes VALUES (999, ?, ?, ?)",
                         [(m, "N" if m < 30 else "A", "Lab" if m % 2 else "Con") for m in range(60)])
        ledger = {}
        target = dict(TARGET, division=999, pushes=[{"date": datetime.date(2026, 11, 20), "seats": "all"}])
        got = vfl.build(conn, "2026-12-05", ledger, cfg={"targets": [target]}, tracker=tracker,
                        free_titles=FREE, seat_path=path)
        e = ledger["targets"]["as-next"]
        self.assertTrue(e["reconstructed"])
        self.assertEqual(e["forecasts"][0]["on"], "reconstructed")
        self.assertEqual(e["scored"]["with_us"], 30)
        self.assertIsNotNone(got["targets"][0]["sends"])
        import make_vote_forecast as tool
        text = tool.page(got)
        self.assertIn("Did the sends move them?", text)
        self.assertIn("rebuilt after the vote", text)
        self.assertNotIn("—", text)


class PageTests(unittest.TestCase):
    def test_the_page_names_the_members_links_them_and_has_no_em_dash(self):
        import make_vote_forecast as tool
        b = BuildTests()
        b.addCleanup = self.addCleanup
        _, out, _ = b.build()
        text = tool.page(out)
        self.assertNotIn("—", text)
        self.assertIn("Where supporters can move it", text)
        self.assertIn('href="/politicians/mps/', text)
        self.assertIn('href="/constituencies/seat-', text)
        self.assertIn("Hospice Funding Bill", text)
        self.assertIn("Staff only", text)

    def test_a_soft_side_is_labelled_and_a_target_can_carry_its_own_area(self):
        import make_vote_forecast as tool
        b = BuildTests()
        b.addCleanup = self.addCleanup
        soft = dict(TARGET, key="soft", issue="not-in-the-tracker", area=2, our_side="aye", soft=True)
        _, out, _ = b.build(target=soft)
        self.assertTrue(out["targets"][0]["forecast"]["rows"])
        self.assertIn("Aye (soft: not carried into the stance scores", tool.page(out))
        _, plain, _ = b.build()
        self.assertNotIn("(soft:", tool.page(plain))

    def test_the_4_december_bills_are_off_the_page_with_their_sides_kept(self):
        # Chris, 29 November 2026: "Take them off" (neither model was credible).
        # The signed sides stay in the config, commented out, to come back.
        got = {t["key"] for t in vfl.targets()}
        self.assertNotIn("rse-fe-second-reading", got)
        self.assertNotIn("worship-vat-second-reading", got)
        with open(os.path.join(ROOT, "config", "vote_forecast.yaml"), encoding="utf-8") as fh:
            text = fh.read()
        rse = text[text.index("# - key: rse-fe-second-reading"):text.index("# - key: worship-vat-second-reading")]
        vat = text[text.index("# - key: worship-vat-second-reading"):]
        self.assertIn('our_side: "no"', rse)
        self.assertIn("soft: true", rse)
        self.assertIn('our_side: "aye"', vat)
        self.assertIn("soft: true", vat)

    def test_the_sidebar_knows_the_page(self):
        from src import home_page
        self.assertEqual(home_page.active_for("vote-forecast.html"), "/vote-forecast.html")
        self.assertIn("/vote-forecast.html", [t[2] for t in home_page.TOOLS])

    def test_the_deploy_builds_it(self):
        with open(os.path.join(ROOT, "jobs", "deploy-tracker.sh"), encoding="utf-8") as fh:
            self.assertIn("tools/make_vote_forecast.py partner_site", fh.read())


if __name__ == "__main__":
    unittest.main()
