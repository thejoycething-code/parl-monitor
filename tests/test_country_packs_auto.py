"""The weekly's debate packs (src/country_packs_auto.py,
tools/country_debate_packs.py), the older editions in the pack tool
(src/country_debatepack.py OWN) and their briefs (src/country_briefs.py
own_bills), and the staff summary on the country pack page. Temporary
folders and stores; no network, no Slack, no model."""

import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_briefs as cb  # noqa: E402
from src import country_countdown as ccd  # noqa: E402
from src import country_debatepack as dp  # noqa: E402
from src import country_packs_auto as auto  # noqa: E402

TODAY = "2026-10-20"
QUIET = lambda *a, **k: None  # noqa: E731


def row(date="2026-10-22", where="SEJM", score=None, watched=False, title="Projekt ustawy",
        detail="plenary", key="pt-1", tier=2, region=None, keys=("10/2110",), session=None):
    item = {"kind": "agenda", "key": key, "tier": tier, "watch_key": keys[0] if watched else None}
    if region:
        item["region"] = region
    return ccd.CRow(date=date, where=where, title=title, url="https://example.org/" + key,
                    detail=detail, note=None, areas=[1], score=score, running=False, clock=600,
                    kind="event", session=session, keys=list(keys), item=item, watched=watched)


class ReasonTests(unittest.TestCase):
    def test_the_rules(self):
        self.assertEqual(auto.reason_of(row(score=3)), "big")
        self.assertEqual(auto.reason_of(row(score=3), "committee"), "big")
        self.assertEqual(auto.reason_of(row(watched=True)), "watched_unread")
        self.assertEqual(auto.reason_of(row(watched=True, score=2)), "watched")
        self.assertIsNone(auto.reason_of(row(watched=True, score=1)))
        self.assertEqual(auto.reason_of(row(score=2), "plenary"), "plenary")
        self.assertIsNone(auto.reason_of(row(score=2), "committee"))
        self.assertEqual(auto.reason_of(row(tier=1), "plenary"), "plenary_unread")
        self.assertIsNone(auto.reason_of(row(tier=2), "plenary"))
        self.assertIsNone(auto.reason_of(row(score=1), "plenary"))

    def test_triggers_window_place_and_order(self):
        rows = [row(date="2026-10-30", score=2, key="later-plenary"),
                row(date="2026-10-25", watched=True, score=2, key="watched"),
                row(date="2026-10-28", score=3, key="big"),
                row(date="2026-11-04", score=3, key="too-far"),            # beyond the fortnight
                row(date="2026-10-19", score=3, key="past"),
                row(where="GOVT", score=3, key="govt"),
                row(where="SEJMIK MAZOWIECKIE", score=3, key="regional"),
                row(where="SEJM", score=3, key="region-flag", region="Mazowieckie"),
                row(score=3, key="closed", session="Private meeting"),
                row(score=1, key="low")]
        kinds = {"later-plenary": "plenary"}
        got = auto.triggers(rows, "pl", TODAY, kind_of=kinds.get)
        self.assertEqual([(r.item["key"], why) for r, why in got],
                         [("big", "big"), ("watched", "watched"), ("later-plenary", "plenary")])

    def test_keys_find_by_bill_then_point(self):
        r = row(watched=True, keys=("10/2110", "druk 12"), key="pt-9")
        self.assertEqual(auto.keys_of(r), ["10/2110", "druk 12", "agenda:pt-9"])

    def test_countries_are_the_countdown_editions(self):
        for cc in ("pl", "fr", "ca", "us", "ie", "au", "eu", "de"):
            self.assertIn(cc, auto.COUNTRIES)
        for cc in ("co", "cl", "uy"):
            self.assertNotIn(cc, auto.COUNTRIES)        # the Latam monthly has no countdown
        self.assertEqual(auto.national_tags("ie"), {"DÁIL", "SEANAD", "OIREACHTAS COMMITTEE"})


def fake_pack(cc, date, subject, today, lang="en"):
    return {"cc": cc, "country": "Testland", "bill_keys": [subject["subject"]], "lang": lang,
            "date": date, "today": today, "subject": subject["subject"], "title": subject["title"],
            "areas": [1], "watched": True, "url": "https://example.org/bill", "ids": [subject["subject"]],
            "bill_votes": [], "decisive": [], "topic_votes": [], "chamber": None,
            "member_votes": False, "derived": False, "meanings": {}, "agenda_state": "collected",
            "agenda": [{"date": date, "time": "10:00", "body": "Dáil Éireann", "title": subject["title"],
                        "url": None}],
            "own_votes": [{"key": "v1", "date": "2026-09-01", "title": "Division 12",
                           "takeaway": "Tá 40, Níl 60", "lines": [], "url": None}],
            "positions": {}, "members": {}, "placements": {}, "confirmed": 0, "speakers": [],
            "watch": [], "attendance": [], "attendance_collected": False, "participation": {},
            "plenary": {}}


class RunTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.packs = os.path.join(self.tmp, "packs")
        self.ledger = os.path.join(self.tmp, "ledger")
        self.rows = [row(date="2026-10-22", where="DÁIL", watched=True, score=None,
                         title="Second Stage", keys=("2026/92",), key="dail-1")]
        self.rows[0].why = "Would let anyone change legal sex by declaration."

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_auto(self, today=TODAY):
        subject = {"subject": "2026/92", "title": "Non-Binary and Intersex Recognition Bill 2026",
                   "cands": [], "ids": ["2026/92"], "areas": [5], "watched": True, "url": None}
        with mock.patch.object(auto.ccd, "timeline", return_value=self.rows), \
                mock.patch.object(auto.dp, "find_subjects", return_value=[subject]), \
                mock.patch.object(auto.dp, "assemble",
                                  side_effect=lambda conn, cc, date, subj, **kw: fake_pack(
                                      cc, date, subj, kw.get("today"))):
            return auto.run(sqlite3.connect(":memory:"), "ie", today, root=self.packs,
                            ledger_dir=self.ledger, log=QUIET)

    def folder(self, date="2026-10-22"):
        return dp.pack_dir("ie", date, "Non-Binary and Intersex Recognition Bill 2026", self.packs)

    def test_makes_a_pack_with_an_english_summary_and_a_ledger(self):
        got = self.run_auto()
        self.assertEqual(len(got["made"]), 1)
        f = self.folder()
        for name in ("pack.md", "checklist.md", "summary.md", "README.md", "members.csv", "pack.json"):
            self.assertTrue(os.path.exists(os.path.join(f, name)), name)
        summary = open(os.path.join(f, "summary.md"), encoding="utf-8").read()
        self.assertIn("# Staff summary: Non-Binary", summary)
        self.assertIn("Thu 22 Oct, 10:00", summary)
        self.assertIn("a watched bill on the agenda, not yet read by the session judge", summary)
        self.assertIn("(the session judge's why-line): Would let anyone change legal sex", summary)
        self.assertIn("/ie/debate-packs/ie-2026-10-22-", summary)
        pack = open(os.path.join(f, "pack.md"), encoding="utf-8").read()
        self.assertIn("2026-09-01: *Division 12*. Tá 40, Níl 60", pack)
        self.assertIn("data/5ca/ie-5ca-*.csv", pack)
        meta = json.load(open(os.path.join(f, "pack.json"), encoding="utf-8"))
        self.assertEqual(meta["auto"]["reason"], "watched_unread")
        self.assertEqual(meta["own_votes"], ["v1"])
        ledger = json.load(open(os.path.join(self.ledger, "ie.json"), encoding="utf-8"))
        self.assertEqual(ledger["2026/92"]["date"], "2026-10-22")

    def test_refreshes_keeps_an_answered_checklist_and_follows_a_move(self):
        self.run_auto()
        check = os.path.join(self.folder(), "checklist.md")
        with open(check, "a", encoding="utf-8") as h:
            h.write("\n### member: A Member\nONSIDE: yes\nNOTE: met her\n")
        answered = open(check, encoding="utf-8").read()
        got = self.run_auto()
        self.assertEqual((len(got["made"]), len(got["refreshed"])), (0, 1))
        self.assertEqual(open(check, encoding="utf-8").read(), answered)
        self.rows[0].date = "2026-10-29"                 # the debate moved a week
        got = self.run_auto()
        self.assertEqual(len(got["refreshed"]), 1)
        self.assertFalse(os.path.exists(self.folder()))
        self.assertEqual(open(os.path.join(self.folder("2026-10-29"), "checklist.md"),
                              encoding="utf-8").read(), answered)

    def test_a_past_debate_keeps_its_pack_and_a_later_one_gets_its_own(self):
        self.run_auto()
        self.rows[0].date = "2026-11-05"
        got = self.run_auto(today="2026-10-30")
        self.assertEqual(len(got["made"]), 1)
        self.assertEqual(got["kept"], [os.path.basename(self.folder())])
        self.assertTrue(os.path.exists(self.folder()))
        self.assertTrue(os.path.exists(self.folder("2026-11-05")))

    def test_dry_run_writes_nothing(self):
        with mock.patch.object(auto.ccd, "timeline", return_value=self.rows), \
                mock.patch.object(auto.dp, "find_subjects", return_value=[]):
            got = auto.run(sqlite3.connect(":memory:"), "ie", TODAY, root=self.packs,
                           ledger_dir=self.ledger, dry_run=True, log=QUIET)
        self.assertEqual(got["missed"], ["Second Stage"])
        self.assertFalse(os.path.exists(self.packs))


class WindowTests(unittest.TestCase):
    """The per-edition look-ahead (21 October 2026, branch packs-window)."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def conf(self, text):
        with open(os.path.join(self.tmp, auto.WINDOW_CONFIG), "w", encoding="utf-8") as h:
            h.write(text)
        return self.tmp

    def test_the_repository_config(self):
        for cc in ("fr", "es", "pt", "at", "ch", "hr", "br", "mx", "ar"):
            self.assertEqual(auto.window_days(cc), 56, cc)
        # Germany and the editions that already had triggers keep the UK's fortnight.
        for cc in ("de", "pl", "it", "nl", "be", "sk", "hu", "ca", "us", "ie", "au", "eu"):
            self.assertEqual(auto.window_days(cc), auto.FORTNIGHT, cc)

    def test_a_missing_or_bad_config_is_the_fortnight(self):
        self.assertEqual(auto.window_days("fr", self.tmp), auto.FORTNIGHT)     # no file
        d = self.conf("default_days: 21\nwindow_days: {fr: 0, es: forty, pt: true, at: 35}\n")
        self.assertEqual(auto.window_days("fr", d), 21)
        self.assertEqual(auto.window_days("es", d), 21)
        self.assertEqual(auto.window_days("pt", d), 21)
        self.assertEqual(auto.window_days("at", d), 35)
        self.assertEqual(auto.window_days("fr", self.conf("- not a mapping\n")), auto.FORTNIGHT)
        self.assertEqual(auto.window_days("fr", self.conf("window_days: [\n")), auto.FORTNIGHT)

    def test_a_debate_five_weeks_out_is_a_pack_for_france_not_germany(self):
        far = row(date="2026-11-24", where="ASSEMBLÉE", score=3, key="an-1", keys=("an-1",))
        subject = {"subject": "an-1", "title": "Proposition de loi", "cands": [], "ids": ["an-1"],
                   "areas": [1], "watched": False, "url": None}
        got = {}
        for cc, where in (("fr", "ASSEMBLÉE"), ("de", "BUNDESTAG")):
            far.where = where
            with mock.patch.object(auto.ccd, "timeline", return_value=[far]), \
                    mock.patch.object(auto, "national_tags", return_value={where}), \
                    mock.patch.object(auto.dp, "find_subjects", return_value=[subject]), \
                    mock.patch.object(auto.dp, "assemble",
                                      side_effect=lambda conn, c, date, subj, **kw: fake_pack(
                                          c, date, subj, kw.get("today"))):
                got[cc] = auto.run(sqlite3.connect(":memory:"), cc, TODAY,
                                   root=os.path.join(self.tmp, "packs"),
                                   ledger_dir=os.path.join(self.tmp, "ledger"), dry_run=True,
                                   log=QUIET)
        self.assertEqual((got["fr"]["days"], got["fr"]["triggers"], len(got["fr"]["made"])),
                         (56, 1, 1))
        self.assertEqual((got["de"]["days"], got["de"]["triggers"]), (14, 0))
        # --days still overrides the config for a run.
        with mock.patch.object(auto.ccd, "timeline", return_value=[far]), \
                mock.patch.object(auto, "national_tags", return_value={"BUNDESTAG"}):
            one = auto.run(sqlite3.connect(":memory:"), "de", TODAY, days=40, dry_run=True,
                           root=os.path.join(self.tmp, "packs"),
                           ledger_dir=os.path.join(self.tmp, "ledger"), log=QUIET,
                           max_new=0)
        self.assertEqual((one["days"], one["triggers"]), (40, 1))


class AgendaTitleTests(unittest.TestCase):
    def test_a_heading_takes_its_detail(self):
        c = {"title": "Regeling van de werkzaamheden:", "kind": "agenda",
             "extra": {"agenda": {"detail": "Wetsvoorstel euthanasie, nrs. 183/1 en 2."}}}
        self.assertEqual(dp.agenda_title(c),
                         "Regeling van de werkzaamheden: Wetsvoorstel euthanasie, nrs. 183/1 en 2.")
        c["title"] = "Wetsvoorstel euthanasie"
        self.assertEqual(dp.agenda_title(c), "Wetsvoorstel euthanasie")

    def test_own_editions_are_pack_countries(self):
        for cc in ("ca", "us", "ie", "au", "eu", "de"):
            self.assertIn(cc, dp.COUNTRIES)
        self.assertEqual(dp.i18n.lang_of("de"), "de")


class OwnBillsTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.execute("CREATE TABLE us_bills (bill_key, title, introduced, latest_action, "
                          "latest_action_at, law, areas, tier, sponsor_name, triage_score)")
        rows = [("119/s/5565", "Abortion is Health Care Everywhere Act", "2026-09-24", "Referred",
                 "2026-09-24", None, "[1]", 1, "Sen. Booker", 3),
                ("119/hr/10017", "Permanent CBDC Ban Act", "2026-08-01", "Referred", "2026-09-01",
                 None, "[7]", 1, None, 0),                                   # triage 0: out
                ("119/hr/15", "Equality Act", "2025-04-29", "Referred", "2025-04-29", None,
                 "[5]", 2, None, 0),                                         # watched: in
                ("119/hr/1", "Old Act", "2025-01-01", "Became Public Law", "2026-09-10", "PL 1",
                 "[1]", 1, None, None)]
        self.conn.executemany("INSERT INTO us_bills VALUES (?,?,?,?,?,?,?,?,?,?)", rows)

    def test_us_bills(self):
        got = cb.own_bills(self.conn, "us", "2025-01-01", TODAY, {"119/hr/15": {"areas": [5]}})
        by = {it["key"]: it for it in got}
        self.assertEqual(sorted(by), ["119/hr/1", "119/hr/15", "119/s/5565"])
        self.assertEqual(by["119/s/5565"]["kind"], "new")
        self.assertEqual(by["119/s/5565"]["title"], "S. 5565: Abortion is Health Care Everywhere Act")
        self.assertEqual(by["119/hr/1"]["kind"], "law")
        self.assertTrue(by["119/hr/15"]["watched"])
        self.assertEqual(cb.own_bills(self.conn, "us", "2026-10-01", TODAY, {}), [])
        self.assertEqual(cb.own_bills(self.conn, "pl", "2025-01-01", TODAY, {}), [])

    def test_own_editions_point_to_their_own_5ca(self):
        self.assertEqual(cb.five_columns(None, "us", {}, {}, TODAY), {"kind": "own"})
        self.assertIn("data/5ca/{cc}-5ca-*.csv", cb.FCA_OWN)
        cfg = cb.load_config()
        for cc, lst in (("ca", "EN CA"), ("us", "EN US"), ("ie", "EN IE"), ("au", "EN AU")):
            self.assertEqual(cfg["countries"][cc]["list"], lst)
        self.assertIn("CAMPAIGNER", cfg["countries"]["eu"]["list"])


class WeeklyStepTests(unittest.TestCase):
    def test_every_countdown_weekly_runs_the_step(self):
        for cc in auto.COUNTRIES:
            path = os.path.join(ROOT, "jobs", "mx-collect.sh" if cc == "mx" else cc + "-weekly.sh")
            src = open(path, encoding="utf-8").read()
            self.assertIn("python3 tools/country_debate_packs.py --cc {0} ".format(cc), src, path)
            step = src.index("country_debate_packs.py --cc " + cc)
            push = src.rfind("tools/db_state.py --push")
            if push >= 0:
                self.assertLess(step, push, path)
            self.assertNotRegex(src[step:step + 200], r"--send|slack", path)

    def test_older_editions_draft_briefs_and_commit_them(self):
        for cc in ("ca", "us", "ie", "au", "eu"):
            src = open(os.path.join(ROOT, "jobs", cc + "-weekly.sh"), encoding="utf-8").read()
            self.assertIn("python3 tools/country_briefs.py --cc " + cc, src)
            self.assertRegex(src, r"(?m)^# mini_run: commit .*\bbriefs\b")
            flow = open(os.path.join(ROOT, ".github", "workflows", cc + "-weekly.yml"),
                        encoding="utf-8").read()
            self.assertTrue(re.search(r"git add .*briefs/", flow), cc)


class PackPageTests(unittest.TestCase):
    def test_summary_heads_the_page(self):
        from src import country_pages
        tmp = tempfile.mkdtemp()
        try:
            for name, body in (("pack.md", "# Dossier\n\nIl testo."), ("summary.md", "# Staff summary: X\n\n- **When:** Thu"),
                               ("checklist.md", "# Check\n")):
                with open(os.path.join(tmp, name), "w", encoding="utf-8") as h:
                    h.write(body)
            page = country_pages.pack_page("it", tmp, {"title": "X", "place": "Camera", "date": "2026-10-30"})
        finally:
            shutil.rmtree(tmp)
        self.assertIn("For staff, in English", page)
        self.assertLess(page.index("For staff, in English"), page.index("Il testo."))


if __name__ == "__main__":
    unittest.main()
