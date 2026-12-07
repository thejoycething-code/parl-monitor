"""RIS (the Austrian Rechtsinformationssystem's open-data interfaces) under
RIS-IT Support's written conditions (23 October 2026: RIS-IT Support / Cámara Unidad de
Informática replies): src/ris_ogd.py, the BGBl and Begutachtungsentwürfe readers
in src/gov_doc_sources/at.py, the permission in src/robots_guard.py.

bgbl-live-2026-10-23.json and begut-live-2026-10-23.json are live replies
of 23 October 2026, read at 20:05 Vienna (inside RIS's hours; 5 requests in
all, through RisClient), trimmed to a few records. The others follow the
documentation on data.gv.at (OGD-RIS API and Service Handbuch V2_6):
bgbl-handbook-example.json is the Service Handbuch's BgblAuth result
(BGBLA_2021_II_388) as JSON in the API's convention (the live LgblAuth reply
in tests/fixtures/at_landtage/ris-landesrecht.json shows that form); the
other bgbl-*.json rows are made up (titled TEST ROW). The handbooks print no
Begut result, so begut-search.json is made up on the fields the live reply
confirmed; begut-unknown-shape.json names its frist differently, to test the
gap."""

import datetime
import json
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, gov_docs as G, petitions, ris_ogd as R, robots_guard  # noqa: E402
from src import secondary_leg as SL  # noqa: E402
from src.gov_doc_sources import at  # noqa: E402
from src.http import FetchError  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "ris")
UTC = datetime.timezone.utc
TODAY = "2026-10-24"
SAT_NIGHT = datetime.datetime(2026, 10, 24, 2, 0, tzinfo=UTC)      # Sat 04:00 Vienna


def fx(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as h:
        return json.load(h)


def at_utc(y, m, d, hh, mm=0):
    return datetime.datetime(y, m, d, hh, mm, tzinfo=UTC)


class FakeClock:
    def __init__(self):
        self.t = 1000.0
        self.slept = []

    def clock(self):
        return self.t

    def sleep(self, s):
        self.slept.append(round(s, 3))
        self.t += s


class Served:
    """Serves RIS replies by a substring of the URL; records what was asked."""

    def __init__(self, routes, clock=None, cost=0.3):
        self.routes = routes
        self.asked = []
        self.clock = clock
        self.cost = cost
        self.throttles = {}

    def set_host_throttle(self, host, seconds):
        self.throttles[host] = seconds

    def get_json(self, url, feed, slug, **kw):
        self.asked.append(url)
        if self.clock:
            self.clock.t += self.cost
        for part, reply in self.routes:
            if part in url:
                if isinstance(reply, Exception):
                    raise reply
                return reply
        raise FetchError(url, feed, slug, 1, "no fixture")

    get_text = get_json


def ris(served, now=SAT_NIGHT, clock=None, env=None, **kw):
    clock = clock or FakeClock()
    return R.RisClient(served, clock=clock.clock, sleep=clock.sleep, now=lambda: now,
                       env={} if env is None else env, **kw)


class WindowTests(unittest.TestCase):
    def test_holidays_2026(self):
        h = R.holidays(2026)
        self.assertEqual(R.easter(2026), datetime.date(2026, 4, 5))
        for d, name in (((4, 6), "Ostermontag"), ((5, 14), "Christi Himmelfahrt"),
                        ((5, 25), "Pfingstmontag"), ((6, 4), "Fronleichnam"),
                        ((10, 26), "Nationalfeiertag"), ((12, 8), "Mariä Empfängnis"),
                        ((1, 6), "Heilige Drei Könige"), ((12, 26), "Stefanitag")):
            self.assertEqual(h[datetime.date(2026, *d)], name)
        self.assertEqual(len(h), 13)
        self.assertNotIn(datetime.date(2026, 4, 3), h)       # Karfreitag: not since 2019
        self.assertEqual(R.easter(2027), datetime.date(2027, 3, 28))

    def test_office_hours_on_a_working_day_are_closed(self):
        # Friday 23 October 2026, 18:29 Vienna (CEST, UTC+2): when this was built.
        self.assertFalse(R.is_open(at_utc(2026, 10, 23, 16, 29)))
        self.assertFalse(R.is_open(at_utc(2026, 10, 22, 3, 0)))     # Thu 05:00 Vienna
        self.assertFalse(R.is_open(at_utc(2026, 10, 22, 17, 59)))   # Thu 19:59

    def test_night_weekend_and_holiday_are_open(self):
        self.assertEqual(R.window_reason(at_utc(2026, 10, 22, 18, 0)), "night")   # Thu 20:00
        self.assertEqual(R.window_reason(at_utc(2026, 10, 22, 2, 59)), "night")   # Thu 04:59
        self.assertEqual(R.window_reason(at_utc(2026, 10, 24, 10, 0)), "weekend")
        self.assertEqual(R.window_reason(at_utc(2026, 10, 26, 10, 0)), "holiday: Nationalfeiertag")

    def test_summer_and_winter_time(self):
        # 18:30 UTC is 20:30 in summer time (open) but 19:30 in winter time (closed).
        self.assertTrue(R.is_open(at_utc(2026, 10, 23, 18, 30)))
        self.assertFalse(R.is_open(at_utc(2026, 11, 3, 18, 30)))
        self.assertTrue(R.is_open(at_utc(2026, 11, 3, 19, 0)))      # 20:00 CET

    def test_refusal_words_and_next_window(self):
        why = R.refusal(at_utc(2026, 10, 23, 16, 29), {})
        self.assertIn("outside the RIS window (Vienna Fri 18:29", why)
        self.assertIn("next window Fri 23 Oct 20:00", why)
        self.assertIsNone(R.refusal(SAT_NIGHT, {}))

    def test_never_from_github(self):
        why = R.refusal(SAT_NIGHT, {"GITHUB_ACTIONS": "true"})
        self.assertIn("Mac Mini only", why)


class ClientTests(unittest.TestCase):
    def setUp(self):
        R.reset()
        self.url = R.search_url("Bundesrecht", [("Applikation", "BgblAuth")])

    def test_two_seconds_between_requests_and_the_hosts_throttled(self):
        clock = FakeClock()
        served = Served([("Bundesrecht", fx("bgbl-search.json"))], clock=clock)
        c = ris(served, clock=clock)
        for _ in range(3):
            c.get_json(self.url, "f", "s")
        self.assertEqual(len(served.asked), 3)
        self.assertEqual(clock.slept, [2.0, 2.0])         # measured from the end of the last reply
        self.assertEqual(served.throttles, {"data.bka.gv.at": 2.0, "ogd.ris.bka.gv.at": 2.0})

    def test_no_wait_when_two_seconds_have_passed(self):
        clock = FakeClock()
        c = ris(Served([("Bundesrecht", {})], clock=clock), clock=clock)
        c.get_json(self.url, "f", "s")
        clock.t += 5
        c.get_json(self.url, "f", "s")
        self.assertEqual(clock.slept, [])

    def test_one_request_at_a_time(self):
        import threading
        live, peak = [0], [0]

        class Slow(Served):
            def get_json(self, url, feed, slug, **kw):
                live[0] += 1
                peak[0] = max(peak[0], live[0])
                import time
                time.sleep(0.02)
                live[0] -= 1
                return {}
        c = R.RisClient(Slow([]), now=lambda: SAT_NIGHT, env={}, sleep=lambda s: None)
        threads = [threading.Thread(target=c.get_json, args=(self.url, "f", "s")) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(peak[0], 1)

    def test_outside_the_window_nothing_is_sent(self):
        served = Served([("Bundesrecht", {})])
        c = ris(served, now=at_utc(2026, 10, 23, 16, 29))
        with self.assertRaises(R.RisClosed):
            c.get_json(self.url, "f", "s")
        self.assertEqual(served.asked, [])

    def test_the_window_is_asked_before_every_request(self):
        moments = iter([at_utc(2026, 10, 22, 2, 59), at_utc(2026, 10, 22, 3, 0)])  # 04:59, 05:00
        served = Served([("Bundesrecht", {})])
        c = R.RisClient(served, now=lambda: next(moments), env={}, sleep=lambda s: None)
        c.get_json(self.url, "f", "s")
        with self.assertRaises(R.RisClosed):
            c.get_json(self.url, "f", "s")
        self.assertEqual(len(served.asked), 1)

    def test_no_bulk(self):
        served = Served([("Bundesrecht", {})])
        c = ris(served, max_requests=3)
        for _ in range(3):
            c.get_json(self.url, "f", "s")
        with self.assertRaises(R.RisClosed) as cm:
            c.get_json(self.url, "f", "s")
        self.assertIn("no bulk downloads", str(cm.exception))
        self.assertEqual(len(served.asked), 3)

    def test_documents_only_through_returned_content_urls(self):
        served = Served([("Bundesrecht", fx("bgbl-search.json")), ("Dokumente", "<xml/>")])
        c = ris(served)
        doc = R.DOCS + "BgblAuth/BGBLA_2026_II_901/BGBLA_2026_II_901.xml"
        with self.assertRaises(R.RisClosed):
            c.get_text(doc, "f", "s")                    # not yet returned by the API
        c.get_json(self.url, "f", "s")
        self.assertEqual(c.get_text(doc, "f", "s"), "<xml/>")
        with self.assertRaises(R.RisClosed):
            c.get_text(R.DOCS + "BgblAuth/OTHER/OTHER.xml", "f", "s")

    def test_only_the_interfaces(self):
        c = ris(Served([]))
        for url in ("https://www.ris.bka.gv.at/Dokument.wxe?Abfrage=BgblAuth",
                    "https://data.bka.gv.at/ris/api/v2.6/Content/Examples.zip",
                    "https://data.bka.gv.at/"):
            with self.assertRaises(R.RisClosed):
                c.get_text(url, "f", "s")

    def test_history_url(self):
        u = R.history_url("BgblAuth", "2026-10-16", "2026-10-24", 2)
        self.assertEqual(u, R.API + "History?Anwendung=BgblAuth&AenderungenVon=2026-10-16&"
                         "AenderungenBis=2026-10-24&DokumenteProSeite=OneHundred&Seitennummer=2")


class PermissionTests(unittest.TestCase):
    def test_narrow_prefixes(self):
        p = robots_guard.permission_for(R.API + "Bundesrecht?Applikation=Begut")
        self.assertEqual(p.date, "2026-10-23")
        self.assertIn("Höchstens 0,5 Requests pro Sekunde", p.condition)
        self.assertIn("31.51.160.254", p.condition)
        self.assertIsNotNone(robots_guard.permission_for(R.API + "History?Anwendung=BgblAuth"))
        self.assertIsNotNone(robots_guard.permission_for(R.DOCS + "BgblAuth/X/X.xml"))
        self.assertIsNone(robots_guard.permission_for("https://data.bka.gv.at/ris/api/v2.6/Content/x"))
        self.assertIsNone(robots_guard.permission_for("https://www.ris.bka.gv.at/Dokument.wxe"))

    def test_condition_matches_the_module(self):
        self.assertIn(R.CONDITIONS, robots_guard.permission_for(R.API + "Bundesrecht").condition)


class ParseTests(unittest.TestCase):
    def test_handbook_example(self):
        total, got = at.parse_bgbl(fx("bgbl-handbook-example.json"))
        self.assertEqual(total, 1)
        e = got[0]
        self.assertEqual(e["doc_id"], "bgbl:BGBLA_2021_II_388")
        self.assertEqual(e["doc_type"], "regulation")
        self.assertEqual(e["published"], "2021-09-08")
        self.assertEqual(e["title"], "BMKÖS-Datenaufbewahrungsverordnung – BMKÖS-DAV")
        self.assertEqual(e["url"], "https://www.ris.bka.gv.at/eli/bgbl/II/2021/388/20210908")
        self.assertIn("BGBl. II Nr. 388/2021", e["refs"])
        self.assertIn("CC BY 4.0", e["status"])
        self.assertTrue(e["body"].startswith("BMKOES"))

    def test_kinds(self):
        _, got = at.parse_bgbl(fx("bgbl-search.json"))
        self.assertEqual([e["doc_type"] for e in got], ["regulation", "law", "regulation"])
        self.assertEqual(at.bgbl_kind("Kundmachung"), "publication")
        self.assertEqual(at.bgbl_kind("BVG"), "law")

    def test_error_object(self):
        with self.assertRaises(ValueError):
            at.parse_bgbl(fx("error.json"))

    def test_content_urls(self):
        urls = R.content_urls(fx("bgbl-handbook-example.json"))
        self.assertEqual(len(urls), 3)
        self.assertTrue(all(u.startswith(R.DOCS) for u in urls))

    def test_live_bgbl_of_23_october(self):
        total, got = at.parse_bgbl(fx("bgbl-live-2026-10-23.json"))
        kinds = {e["status"].split("(")[1].split(")")[0]: e["doc_type"] for e in got}
        self.assertEqual(kinds, {"Bundesgesetz": "law", "Verordnung": "regulation", "Kundmachung": "publication",
                                 "Sonstiges": "publication"})
        sv = [e for e in got if "Sterbeverfügung" in e["title"]][0]
        self.assertEqual(sv["doc_type"], "law")
        self.assertTrue(sv["url"].startswith("https://www.ris.bka.gv.at/eli/bgbl/I/2026/"))
        taxes, wl = G.taxonomies("at"), G.watchlist("at")
        kept = G.classify(sv, taxes, wl)
        self.assertTrue(G.on_ground(kept))
        self.assertIn(2, kept["areas"])

    def test_live_begut_of_23_october(self):
        total, got, keys = at.parse_begut(fx("begut-live-2026-10-23.json"))
        self.assertEqual(keys, {"Abkuerzung", "BeginnBegutachtungsfrist", "EinbringendeStelle",
                                "EndeBegutachtungsfrist", "Schlagworte"})
        e = got[0]
        self.assertEqual((e["doc_type"], e["published"], e["closing_date"]), ("bill_draft", "2026-10-15", "2026-11-26"))
        self.assertTrue(e["body"].startswith("BMLUK"))
        self.assertIn("Schlagworte: F-Gase", e["summary"])
        self.assertTrue(all(x["closing_date"] for x in got))

    def test_begut(self):
        total, got, keys = at.parse_begut(fx("begut-search.json"))
        e = got[0]
        self.assertEqual((e["doc_type"], e["closing_date"], e["published"]),
                         ("regulation_draft", "2026-11-27", "2026-10-16"))
        self.assertIn("EndeBegutachtungsfrist", keys)


def store_with_runs(runs=()):
    conn = db.init_db(db.connect(":memory:"))
    petitions.ensure_schema(conn)
    for source, day, ok in runs:
        G.record_run(conn, "at", source, day, ok, 0, 0, "")
    return conn


class ReaderTests(unittest.TestCase):
    def setUp(self):
        R.reset()

    def test_first_run_searches_the_window(self):
        conn = store_with_runs()
        served = Served([("Bundesrecht", fx("bgbl-search.json"))])
        res = at.fetch_bgbl(ris(served), TODAY, conn=conn, window_days=92)
        self.assertEqual(len(res.entries), 3)
        self.assertIn("Applikation=BgblAuth", served.asked[0])
        self.assertIn("Kundmachung.Von=2026-07-24", served.asked[0])
        self.assertIn("BgblAuth search since 2026-07-24", res.note)
        self.assertIn("CC BY 4.0", res.note)

    def test_later_runs_ask_history_since_the_last_ok_run(self):
        conn = store_with_runs([("bgbl", "2026-10-17", 1), ("bgbl", "2026-10-20", 0)])
        served = Served([("History", fx("bgbl-history.json"))])
        res = at.fetch_bgbl(ris(served), TODAY, conn=conn)
        self.assertEqual(len(served.asked), 1)
        self.assertIn("History?Anwendung=BgblAuth&AenderungenVon=2026-10-16&AenderungenBis=2026-10-24",
                      served.asked[0])
        self.assertEqual([e["doc_id"] for e in res.entries], ["bgbl:BGBLA_2026_II_901"])

    def test_backfill_searches_by_date(self):
        conn = store_with_runs([("bgbl", "2026-10-17", 1)])
        served = Served([("Bundesrecht", fx("bgbl-search.json"))])
        with mock.patch.dict(os.environ, {"PM_BACKFILL": "1"}):
            at.fetch_bgbl(ris(served), "2014-12-31", conn=conn, window_days=366)
        self.assertIn("Kundmachung.Von=2013-12-30&Kundmachung.Bis=2014-12-31", served.asked[0])

    def test_outside_the_window_a_skip_and_nothing_asked(self):
        # 27 October 2026 (Chris approved): a skip, not a gap, as the
        # secondary-legislation source does.
        served = Served([("Bundesrecht", fx("bgbl-search.json")), ("Begut", fx("begut-search.json"))])
        for fetch in (at.fetch_bgbl, at.fetch_begut):
            res = fetch(ris(served, now=at_utc(2026, 10, 23, 16, 29)), TODAY, conn=store_with_runs())
            self.assertEqual(served.asked, [])
            self.assertEqual((res.entries, res.gaps, res.skipped), ([], [], True))
            self.assertIn("outside the RIS window", res.note)

    def test_on_githubs_runners_a_skip_and_nothing_asked(self):
        served = Served([("Bundesrecht", fx("bgbl-search.json"))])
        res = at.fetch_bgbl(ris(served, env={"GITHUB_ACTIONS": "true"}), TODAY, conn=store_with_runs())
        self.assertEqual(served.asked, [])
        self.assertEqual((res.gaps, res.skipped), ([], True))
        self.assertIn("Mac Mini only", res.note)

    def test_over_the_cap_is_still_a_gap(self):
        served = Served([("Bundesrecht", fx("bgbl-search.json"))])
        res = at.fetch_bgbl(ris(served, max_requests=0), TODAY, conn=store_with_runs())
        self.assertEqual(served.asked, [])
        self.assertFalse(res.skipped)
        self.assertIn("no bulk downloads", res.gaps[0])

    def test_paging_stops_at_the_hits(self):
        big = fx("bgbl-search.json")
        big["OgdSearchResult"]["OgdDocumentResults"]["Hits"]["#text"] = "150"
        served = Served([("Bundesrecht", big)])
        at.fetch_bgbl(ris(served), TODAY, conn=store_with_runs())
        self.assertEqual(len(served.asked), 2)
        self.assertIn("Seitennummer=2", served.asked[1])

    def test_begut_without_a_frist_is_a_gap(self):
        served = Served([("Begut", fx("begut-unknown-shape.json"))])
        res = at.fetch_begut(ris(served), TODAY, conn=store_with_runs())
        self.assertEqual(len(res.entries), 1)
        self.assertTrue(any("Frist" in g and "shape changed" in g for g in res.gaps))

    def test_same_draft_by_frist_kind_and_title_words(self):
        ris = at.G.entry("begut", "X", "Bundesgesetz, mit dem das Chemikaliengesetz 1996, das Fluorierte "
                         "Treibhausgase-Gesetz 2009 und das Biozidproduktegesetz geändert werden", "bill_draft",
                         closing_date="2026-11-26")
        me = "Chemikaliengesetz, Fluorierte Treibhausgase-Gesetz 2009, Biozidproduktegesetz, Änderung"
        self.assertTrue(at.same_draft(ris, me, "2026-11-26"))
        self.assertFalse(at.same_draft(ris, me, "2026-11-27"))
        vo = dict(ris, title="Verordnung über Qualifikationsmaßnahmen bei fluorierten Treibhausgasen",
                  doc_type="regulation_draft")
        self.assertFalse(at.same_draft(vo, me, "2026-11-26"))
        other = dict(ris, title="Bundesgesetz, mit dem das Universitätsgesetz 2002 geändert wird")
        self.assertFalse(at.same_draft(other, me, "2026-11-26"))
        self.assertTrue(at.same_draft(dict(other, closing_date="2026-10-22"),
                                      "Universitätsgesetz, Hochschul-Qualitätssicherungsgesetz", "2026-10-22"))

    def test_begut_the_same_draft_as_the_parliaments_is_left_to_me(self):
        conn = store_with_runs()
        conn.execute("INSERT INTO country_petitions (cc, item_id, source, kind, title, closes, last_seen) VALUES "
                     "('at', 'me:XXVIII/ME/999', 'me', 'consultation', "
                     "'Fortpflanzungsmedizingesetz, Änderung (TEST ROW, not a real draft)', '2026-11-20', "
                     "'2026-10-11')")
        _, got, _ = at.parse_begut(fx("begut-search.json"))
        kept = at.settle_begut(conn, "at", got)
        self.assertEqual([e["doc_id"] for e in kept], ["begut:BEGUT_TEST_1"])


class CollectTests(unittest.TestCase):
    """The weekly path end to end: gov_docs.collect stores what is ours, and the
    secondary-legislation mirror gives it its steps."""

    def setUp(self):
        R.reset()
        self.conn = store_with_runs()
        served = Served([("Applikation=BgblAuth", fx("bgbl-search.json")),
                         ("Applikation=Begut", fx("begut-search.json"))])
        self.served = served
        self.listed, self.kept, self.gaps = G.collect(
            self.conn, "at", ris(served), TODAY, read_text=False, log=lambda *a: None,
            only={"bgbl", "begut"})

    def test_stored_on_our_ground(self):
        self.assertEqual(self.gaps, 0)
        ids = {r[0]: r[1] for r in self.conn.execute("SELECT doc_id, doc_type FROM gov_docs WHERE cc='at'")}
        self.assertEqual(ids, {"bgbl:BGBLA_2026_II_901": "regulation", "bgbl:BGBLA_2026_I_902": "law",
                               "begut:BEGUT_TEST_1": "regulation_draft",
                               "begut:BEGUT_TEST_2": "bill_draft"})
        runs = {r[0]: r[1] for r in self.conn.execute("SELECT source, ok FROM gov_doc_runs WHERE cc='at'")}
        self.assertEqual(runs, {"bgbl": 1, "begut": 1})
        self.assertEqual(len(self.served.asked), 2)

    def test_outside_the_window_no_gap_no_run_row_and_the_backfill_retries(self):
        # 27 October 2026 (Chris approved): skipped sources leave no gap and no
        # gov_doc_runs row; tools/country_gov_docs.py's line keeps the history
        # backfill's period open (src/history_backfill.outcome: 'partial').
        from src import history_backfill as hb
        R.reset()
        conn = store_with_runs()
        served = Served([("Applikation=BgblAuth", fx("bgbl-search.json"))])
        skips, logged = [], []
        listed, kept, gaps = G.collect(
            conn, "at", ris(served, now=at_utc(2026, 10, 23, 16, 29)), TODAY, read_text=False,
            log=logged.append, only={"bgbl", "begut"}, skips=skips)
        self.assertEqual((listed, kept, gaps, served.asked), (0, 0, 0, []))
        self.assertEqual(skips, ["bgbl", "begut"])
        self.assertTrue(any(l.startswith("  [skip] at-govdocs-bgbl: outside the RIS window")
                            for l in logged))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM gov_doc_runs").fetchone()[0], 0)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM gaps").fetchone()[0], 0)
        line = "at-govdocs: 2 source(s) skipped, not asked now (bgbl, begut); they wait for next run"
        self.assertEqual(hb.outcome(0, line), ("partial", False))

    def test_the_draft_deadline_is_a_countdown_row(self):
        got = G.deadline_rows(self.conn, "at", TODAY, "2027-01-31")
        self.assertIn("begut:BEGUT_TEST_1", [d["doc_id"] for d in got])

    def test_secondary_legislation_steps(self):
        from src.secondary_leg_sources import at as slat
        SL.collect(self.conn, "at", None, TODAY, log=lambda *a: None, mod=slat)
        rows = {r[0]: (r[1], r[2]) for r in self.conn.execute(
            "SELECT inst_id, stage, deadline FROM sec_leg WHERE cc='at'")}
        self.assertEqual(rows["gd:bgbl:BGBLA_2026_II_901"], ("registered", None))
        self.assertEqual(rows["gd:begut:BEGUT_TEST_1"], ("comment_closes", "2026-11-27"))


class CourtsTests(unittest.TestCase):
    def test_vfgh_outside_the_window_reads_the_press_feed_only(self):
        from src.court_sources import at as cat
        press = ('<rss><item><title>X</title><link>https://www.vfgh.gv.at/medien/X.de.php</link>'
                 '<pubDate>Thu, 15 Oct 2026 10:00:00 +0200</pubDate><description>Y (G 1/2026)'
                 '</description></item></rss>')
        served = Served([("rss_Feed", press)])
        R.reset()
        rows, gaps = cat.read(ris(served, now=at_utc(2026, 10, 23, 16, 29)), "2026-10-01", "2026-10-23")
        self.assertEqual([r["case_no"] for r in rows], ["G 1/2026"])
        self.assertTrue(all("data.bka.gv.at" not in u for u in served.asked))
        self.assertIn("RIS OGD (Vfgh) not asked: outside the RIS window", gaps[0])

    def test_vfgh_reaches_back_for_late_headnotes(self):
        # Headnotes reach RIS weeks after the decision: a four-week window
        # read nothing from 31 October to 5 December 2026.
        from src.court_sources import at as cat
        served = Served([("Vfgh", {"OgdSearchResult": {"OgdDocumentResults": {"Hits": {"#text": "0"}}}})])
        R.reset()
        cat.read(ris(served, now=at_utc(2026, 12, 5, 3, 0)), "2026-11-07", "2026-12-05")
        self.assertEqual(len(served.asked), 1)
        self.assertIn("EntscheidungsdatumVon=2026-08-07", served.asked[0])


if __name__ == "__main__":
    unittest.main()
