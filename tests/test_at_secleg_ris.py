"""Austria's made Verordnungen (BGBl Teil II) read from RIS into sec_leg
(src/secondary_leg_sources/at.py; Chris, 27 October 2026: "Austria build").

secleg-bgbl-search.json is cut from the Mac Mini's raw archive of the AT
weekly's live BgblAuth search of 24 October 2026 (Kundmachung 24 July to 24
October, pages 1 and 2): ten real references (four Teil II Verordnungen,
Kundmachungen of all three Teile, Bundesgesetze, a Teil III 'Sonstiges'),
plus BGBLA_2026_II_999, a made-up TEST ROW. No RIS document text had been
read when this was built (the RIS window was shut: Tuesday morning), so
secleg-text-*.html are made up, and say so; the HTML rendering's shape is
checked on the first live run."""

import datetime
import json
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, petitions, ris_ogd as R, secondary_leg as SL  # noqa: E402
from src.http import FetchError  # noqa: E402
from src.secondary_leg_sources import at  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "ris")
UTC = datetime.timezone.utc
TODAY = "2026-10-24"
SAT_NIGHT = datetime.datetime(2026, 10, 24, 2, 0, tzinfo=UTC)      # Sat 04:00 Vienna
TUE_MORNING = datetime.datetime(2026, 10, 27, 6, 51, tzinfo=UTC)   # Tue 07:51 Vienna


def fx(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as h:
        return h.read() if name.endswith(".html") else json.load(h)


class Clock:
    def __init__(self):
        self.t = 1000.0

    def clock(self):
        return self.t

    def sleep(self, s):
        self.t += s


class Served:
    """RIS replies by URL: the listing for API URLs, texts for ContentUrls."""

    def __init__(self, listing, texts=None):
        self.listing = listing
        self.texts = texts or {}
        self.asked = []

    def get_json(self, url, feed, slug, **kw):
        self.asked.append(url)
        if url.startswith(R.API):
            return self.listing
        raise FetchError(url, feed, slug, 1, "no fixture")

    def get_text(self, url, feed, slug, **kw):
        self.asked.append(url)
        for part, page in self.texts.items():
            if part in url:
                return page
        return fx("secleg-text-plain.html")


def ris(served, now=SAT_NIGHT, env=None, **kw):
    c = Clock()
    return R.RisClient(served, clock=c.clock, sleep=c.sleep, now=lambda: now,
                       env={} if env is None else env, **kw)


def store():
    conn = db.init_db(db.connect(":memory:"))
    petitions.ensure_schema(conn)
    return conn


def served_week():
    return Served(fx("secleg-bgbl-search.json"),
                  {"BGBLA_2026_II_999": fx("secleg-text-test-row.html")})


def quiet(*a):
    return None


class ParseTests(unittest.TestCase):
    def test_teil2_verordnungen_only(self):
        total, got = at.parse_teil2(fx("secleg-bgbl-search.json"))
        self.assertEqual(total, 11)
        self.assertEqual([v["id"] for v in got], ["BGBLA_2026_II_309", "BGBLA_2026_II_304",
                                                  "BGBLA_2026_II_286", "BGBLA_2026_II_287",
                                                  "BGBLA_2026_II_999"])
        v = got[0]
        self.assertEqual(v["nummer"], "BGBl. II Nr. 309/2026")
        self.assertEqual(v["date"], "2026-10-22")
        self.assertEqual(v["text_url"],
                         "https://ogd.ris.bka.gv.at/Dokumente/BgblAuth/BGBLA_2026_II_309/BGBLA_2026_II_309.html")
        self.assertTrue(v["url"].startswith("https://www.ris.bka.gv.at/eli/bgbl/II/2026/309"))

    def test_error_object(self):
        with self.assertRaises(ValueError):
            at.parse_teil2(fx("error.json"))


class InForceTests(unittest.TestCase):
    def test_dated_clause_earliest_and_ausser_kraft_ignored(self):
        text = at.text_of(fx("secleg-text-test-row.html"))
        day, words = at.in_force_of(text, "2026-10-20")
        self.assertEqual(day, "2027-02-01")
        self.assertIn("tritt mit 1. Februar 2027 in Kraft", words)

    def test_the_day_after_publication(self):
        self.assertEqual(at.in_force_of("§ 2. Diese Verordnung tritt mit dem der Kundmachung folgenden "
                                        "Tag in Kraft.", "2026-10-22")[0], "2026-10-23")
        self.assertEqual(at.in_force_of("Diese Verordnung tritt mit Ablauf des Tages der Kundmachung "
                                        "im Bundesgesetzblatt in Kraft.", "2026-10-31")[0], "2026-11-01")

    def test_numeric_and_plural(self):
        self.assertEqual(at.in_force_of("Die §§ 3 und 4 treten mit 1.1.2027 in Kraft.", "2026-10-22")[0],
                         "2027-01-01")

    def test_nothing_guessed(self):
        self.assertEqual(at.in_force_of("Diese Verordnung tritt nach Maßgabe des § 5 in Kraft.", "2026-10-22"),
                         (None, None))
        self.assertEqual(at.in_force_of("Die Verordnung tritt mit 1. März 2027 außer Kraft.", "2026-10-22"),
                         (None, None))
        self.assertEqual(at.in_force_of("", "2026-10-22"), (None, None))

    def test_hauptausschuss(self):
        self.assertTrue(at.with_hauptausschuss(at.text_of(fx("secleg-text-test-row.html"))))
        self.assertFalse(at.with_hauptausschuss(at.text_of(fx("secleg-text-plain.html"))))


class ReaderTests(unittest.TestCase):
    def setUp(self):
        R.reset()

    def test_first_run_searches_the_live_window_and_reads_texts(self):
        conn, served = store(), served_week()
        res = at.read_bgbl(conn, ris(served), TODAY)
        self.assertFalse(res.skipped)
        self.assertEqual(res.gaps, [])
        self.assertEqual(res.listed, 5)
        self.assertIn("Applikation=BgblAuth", served.asked[0])
        self.assertIn("Kundmachung.Von=2026-07-24", served.asked[0])
        texts = [u for u in served.asked if u.startswith(R.DOCS)]
        self.assertEqual(len(texts), 5)
        self.assertTrue(all(u.endswith(".html") for u in texts))
        self.assertEqual(texts[0].rsplit("/", 1)[-1], "BGBLA_2026_II_309.html")      # newest first
        self.assertEqual([i["inst_id"] for i in res.instruments], ["gd:bgbl:BGBLA_2026_II_999"])
        inst = res.instruments[0]
        self.assertEqual(inst["areas"], [6])
        self.assertEqual(inst["tier"], 1)
        self.assertEqual(inst["kind"], "Verordnung")
        self.assertEqual(inst["procedure"], at.HAUPTAUSSCHUSS)
        self.assertEqual([(s["step"], s["date"]) for s in inst["steps"]],
                         [("registered", "2026-10-20"), ("in_force", "2027-02-01")])
        self.assertIn("BGBl. II Nr. 999/2026", inst["steps"][0]["detail"])
        self.assertIn("5 Verordnungen in BGBl II", res.note)
        self.assertIn("1 by their text", res.note)
        self.assertIn("CC BY 4.0", res.note)
        reads = dict(conn.execute("SELECT doc_id, matched FROM gov_doc_text_reads WHERE cc='at'").fetchall())
        self.assertEqual(len(reads), 5)
        self.assertEqual(reads["bgbl:BGBLA_2026_II_999"], 1)

    def test_texts_are_read_once(self):
        conn = store()
        at.read_bgbl(conn, ris(served_week()), TODAY)
        R.reset()
        again = served_week()
        at.read_bgbl(conn, ris(again), TODAY)
        self.assertEqual([u for u in again.asked if u.startswith(R.DOCS)], [])

    def test_later_runs_ask_history_since_the_last_ok_run(self):
        conn = store()
        SL.record_run(conn, "at", "bgbl", "2026-10-17", True, 0, 0, "")
        SL.record_run(conn, "at", "bgbl", "2026-10-20", False, 0, 0, "")
        served = served_week()
        at.read_bgbl(conn, ris(served), TODAY)
        self.assertIn("History?Anwendung=BgblAuth&AenderungenVon=2026-10-16&AenderungenBis=2026-10-24",
                      served.asked[0])

    def test_text_cap_is_a_gap_and_the_backlog_drains(self):
        conn = store()
        with mock.patch.object(at, "TEXT_READS", 2):
            res = at.read_bgbl(conn, ris(served_week()), TODAY)
            self.assertTrue(any("3 Verordnung text(s) not read" in g for g in res.gaps))
            R.reset()
            served = served_week()
            at.read_bgbl(conn, ris(served), TODAY)
        self.assertEqual(len([u for u in served.asked if u.startswith(R.DOCS)]), 2)

    def test_outside_the_window_a_skip_and_nothing_asked(self):
        served = served_week()
        res = at.read_bgbl(store(), ris(served, now=TUE_MORNING), TODAY)
        self.assertTrue(res.skipped)
        self.assertEqual(served.asked, [])
        self.assertEqual(res.gaps, [])
        self.assertIn("outside the RIS window (Vienna Tue 07:51", res.note)

    def test_never_from_github(self):
        served = served_week()
        res = at.read_bgbl(store(), ris(served, env={"GITHUB_ACTIONS": "true"}), TODAY)
        self.assertTrue(res.skipped)
        self.assertEqual(served.asked, [])

    def test_backfill_and_offline_skip(self):
        served = served_week()
        with mock.patch.dict(os.environ, {"PM_BACKFILL": "1"}):
            self.assertTrue(at.read_bgbl(store(), ris(served), TODAY).skipped)
        self.assertTrue(at.read_bgbl(store(), None, TODAY).skipped)
        self.assertEqual(served.asked, [])

    def test_two_seconds_apart_and_within_the_cap(self):
        c = Clock()
        served = served_week()
        rc = R.RisClient(served, clock=c.clock, sleep=c.sleep, now=lambda: SAT_NIGHT, env={})
        at.read_bgbl(store(), rc, TODAY)
        self.assertEqual(R.requests_made(), 6)
        self.assertGreaterEqual(c.t - 1000.0, 2.0 * 5)
        self.assertLessEqual(at.LIST_PAGES + at.TEXT_READS, R.MAX_REQUESTS)

    def test_a_made_verordnung_closes_its_draft(self):
        conn = store()
        conn.execute(
            "INSERT INTO gov_docs (cc, doc_id, title, doc_type, published, closing_date, areas, matched_terms, "
            "tier, first_seen, last_seen, source, watch_keys) VALUES ('at', 'begut:BEGUT_X', ?, "
            "'regulation_draft', '2026-08-01', '2026-09-01', '[6]', '[\"Sexualpädagogik*\"]', 1, '2026-08-01', "
            "'2026-08-01', 'begut', '[]')", ("Änderung der Lehrpläne der Mittelschulen (TEST ROW, not a real "
                                             "Verordnung)",))
        res = at.read_bgbl(conn, ris(served_week()), TODAY)
        ids = [i["inst_id"] for i in res.instruments]
        self.assertEqual(ids, ["gd:begut:BEGUT_X"])
        steps = [(s["step"], s["date"]) for s in res.instruments[0]["steps"]]
        self.assertEqual(steps, [("proposed", "2026-08-01"), ("comment_closes", "2026-09-01"),
                                 ("registered", "2026-10-20"), ("in_force", "2027-02-01"),
                                 ("final", "2026-10-20")])


class CollectTests(unittest.TestCase):
    def setUp(self):
        R.reset()

    def test_stored_with_its_stages_and_shown_in_the_block(self):
        conn = store()
        listed, kept, gaps = SL.collect(conn, "at", ris(served_week()), TODAY, log=quiet, mod=at)
        self.assertEqual((listed, kept, gaps), (5, 1, 0))
        row = conn.execute("SELECT stage, stage_date, status, procedure, kind FROM sec_leg WHERE cc='at' "
                           "AND inst_id='gd:bgbl:BGBLA_2026_II_999'").fetchone()
        self.assertEqual(tuple(row)[:2], ("registered", "2026-10-20"))     # in force ahead, not yet
        self.assertEqual(row[2], "Registered 2026-10-20")
        self.assertEqual(row[3], at.HAUPTAUSSCHUSS)
        runs = {r[0]: tuple(r[1:]) for r in conn.execute(
            "SELECT source, ok, listed, kept FROM sec_leg_runs WHERE cc='at'")}
        self.assertEqual(runs["bgbl"], (1, 5, 1))
        board = SL.board_rows(conn, "at", "2026-10-17", TODAY)
        self.assertEqual([r["inst_id"] for r in board], ["gd:bgbl:BGBLA_2026_II_999"])
        line = SL.coverage_lines(conn, "at")[0]
        self.assertIn("Bundesgesetzblatt Teil II Verordnungen (RIS OGD, BgblAuth, with their texts): read "
                      "2026-10-24, 5 in the window, 1 on our ground", line)
        SL.refresh_stages(conn, "at", "2027-02-01")
        self.assertEqual(conn.execute("SELECT stage FROM sec_leg WHERE inst_id='gd:bgbl:BGBLA_2026_II_999'")
                         .fetchone()[0], "in_force")

    def test_outside_the_window_no_run_row_and_no_gap(self):
        conn = store()
        logged = []
        listed, kept, gaps = SL.collect(conn, "at", ris(served_week(), now=TUE_MORNING), TODAY,
                                        log=logged.append, mod=at)
        self.assertEqual(gaps, 0)
        self.assertEqual([r[0] for r in conn.execute("SELECT source FROM sec_leg_runs WHERE cc='at'")], ["gd"])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM gaps").fetchone()[0], 0)
        self.assertTrue(any("[skip] at-secleg-bgbl: outside the RIS window" in x for x in logged))

    def test_the_mirror_and_the_reader_make_one_row(self):
        conn = store()
        conn.execute(
            "INSERT INTO gov_docs (cc, doc_id, title, doc_type, published, areas, matched_terms, tier, first_seen, "
            "last_seen, source, watch_keys) VALUES ('at', 'bgbl:BGBLA_2026_II_999', 'Änderung der Lehrpläne der "
            "Mittelschulen (TEST ROW, not a real Verordnung)', 'regulation', '2026-10-20', '[6]', '[]', 1, "
            "'2026-10-24', '2026-10-24', 'bgbl', '[]')")
        SL.collect(conn, "at", ris(served_week()), TODAY, log=quiet, mod=at)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM sec_leg WHERE cc='at'").fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
