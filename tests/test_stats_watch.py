"""Official statistics on our ground (tools/stats_watch.py, 22 October 2026)
against fixtures captured live on 22 October 2026 (tests/fixtures/stats_watch:
GOV.UK's release calendar trimmed to 55 announcements, Public Health
Scotland's forthcoming list trimmed to 14 records, and National Records of
Scotland's upcoming table). No network."""

import copy
import datetime
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import countdown as cd, db  # noqa: E402
from src.http import FetchError  # noqa: E402
from tools import stats_watch as sw  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "stats_watch")
TODAY = datetime.date(2026, 10, 22)
TOPICS, EXCLUDE = sw.load_topics()
DHSC = "/government/statistics/announcements/abortion-statistics-for-england-and-wales-2024"


def _read(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as fh:
        return fh.read()


def _calendar():
    return json.loads(_read("calendar.json"))


class Client:
    def __init__(self, calendar=None, fail=()):
        self.calendar = calendar if calendar is not None else _calendar()
        self.fail = fail
        self.urls = []

    def _maybe_fail(self, url):
        if any(f in url for f in self.fail):
            raise FetchError(url, "test", "slug", 3, "HTTP Error 503")

    def get_json(self, url, feed, slug, archive=True):
        self.urls.append(url)
        self._maybe_fail(url)
        if "start=0&" in url:
            return self.calendar
        return {"results": [], "total": self.calendar.get("total", 0)}

    def get_text(self, url, feed, slug, archive=True, **_kw):
        self.urls.append(url)
        self._maybe_fail(url)
        if url == sw.PHS_FORTHCOMING:
            return _read("phs_forthcoming.html")
        if url == sw.NRS_UPCOMING:
            return _read("nrs_upcoming.html")
        raise FetchError(url, "test", "slug", 3, "HTTP Error 404")


def _store():
    return db.init_db(db.connect(":memory:"))


def _run(conn=None, client=None, today=TODAY):
    conn = conn or _store()
    sweep = sw.Sweep(client or Client(), conn, TOPICS, EXCLUDE, today, log=lambda *a: None)
    sweep.run()
    return conn, sweep


def _row(conn, key):
    conn.row_factory = None
    cols = [r[1] for r in conn.execute("PRAGMA table_info(stats_releases)")]
    got = conn.execute("SELECT * FROM stats_releases WHERE key = ?", (key,)).fetchone()
    return dict(zip(cols, got)) if got else None


class TopicTests(unittest.TestCase):
    def _topics(self, title):
        got = sw.classify(title, TOPICS, EXCLUDE)
        return got[0] if got else None

    def test_our_releases_match(self):
        self.assertEqual(self._topics("Abortion statistics for England and Wales: 2024"), ["abortion"])
        self.assertEqual(self._topics("Northern Ireland abortion statistics 2025/26"), ["abortion"])
        self.assertEqual(self._topics("Abortions Statistics"), ["abortion"])
        self.assertEqual(self._topics("Termination of pregnancy statistics"), ["abortion"])
        self.assertEqual(self._topics("Conceptions in England and Wales: 2024"), ["conceptions"])
        self.assertEqual(self._topics("Teenage Pregnancies"), ["conceptions"])
        self.assertEqual(self._topics("Marriages and civil partnerships in England and Wales: 2024 and 2025"),
                         ["marriage"])
        self.assertEqual(self._topics("Divorces in England and Wales: 2024"), ["marriage"])
        self.assertEqual(self._topics("Quarterly births, deaths and other vital events, Q3 2026"), ["births"])
        self.assertEqual(self._topics("Children looked after in England including adoptions, year ending "
                                      "31 March 2026"), ["children_care"])
        self.assertEqual(self._topics("IVF Waiting Times"), ["surrogacy"])
        self.assertEqual(self._topics("Probable Suicides, 2025"), ["end_of_life"])

    def test_areas_follow_the_taxonomy_numbers(self):
        _keys, areas = sw.classify("Conceptions in England and Wales: 2024", TOPICS, EXCLUDE)
        self.assertEqual(areas, [1, 9])

    def test_noise_is_left_out(self):
        for title in ("Breastfeeding at 6 to 8 weeks after birth: April 2025 to March 2026",
                      "Research update on population estimates by country of birth for England and Wales: 2026",
                      "Monthly Marriages (Northern Ireland): October 2026",
                      "Births registered weekly in Scotland",
                      "Modern Slavery: NRM cases awaiting a conclusive grounds decision: Oct 2026",
                      "Near to real-time suspected suicide surveillance for England: data to July 2026",
                      "AI adoption in UK businesses: 2026",
                      "Electric vehicle adoption: quarterly update",
                      "Soil fertility and nutrient balance, England",
                      "Cattle births and deaths: 2026",
                      "Children's social work workforce, year ending 30 September 2026",
                      "Pupil attendance in schools"):
            self.assertIsNone(sw.classify(title, TOPICS, EXCLUDE), title)

    def test_short_capitals_are_case_sensitive(self):
        # 'IVF' and 'AI' are acronyms: 'ai' inside a word or sentence never counts.
        self.assertIsNone(sw.classify("Waiting times in Wales: maintained", TOPICS, EXCLUDE))
        self.assertIsNotNone(sw.classify("IVF Waiting Times", TOPICS, EXCLUDE))


class ParsingTests(unittest.TestCase):
    def test_calendar_carries_date_state_and_producer(self):
        got, total = sw.parse_calendar(_calendar())
        self.assertEqual(total, 55)
        dhsc = next(r for r in got if r.key == DHSC)
        self.assertEqual((dhsc.release_date, dhsc.state, dhsc.producer), ("2026-12-03", "confirmed", "DHSC"))
        self.assertEqual(dhsc.url, "https://www.gov.uk" + DHSC)
        ni = next(r for r in got if r.title == "Northern Ireland abortion statistics 2025/26")
        self.assertEqual((ni.release_date, ni.state, ni.producer), ("2026-12-02", "provisional", "NISRA, DoH (NI)"))

    def test_phs_list_is_read_from_the_page_and_month_only_dates_kept_as_text(self):
        got = {r.title: r for r in sw.parse_phs(_read("phs_forthcoming.html"))}
        self.assertEqual(got["Births in Scotland"].release_date, "2026-11-24")
        ab = got["Abortions Statistics"]
        self.assertEqual((ab.release_date, ab.date_text, ab.state), (None, "May 2027", "month only"))
        self.assertEqual(ab.key, "phs:abortions-statistics")

    def test_a_recurring_phs_title_is_keyed_with_its_date(self):
        keys = [r.key for r in sw.parse_phs(_read("phs_forthcoming.html")) if r.title == "IVF Waiting Times"]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertTrue(all(k.startswith("phs:ivf-waiting-times:") for k in keys))

    def test_nrs_table(self):
        got = {r.title: r for r in sw.parse_nrs(_read("nrs_upcoming.html"))}
        q = got["Quarterly births, deaths and other vital events, Q3 2026"]
        self.assertEqual((q.release_date, q.state, q.url), ("2026-12-08", "confirmed", sw.NRS_UPCOMING))
        self.assertEqual(got["Probable Suicides, 2025"].release_date, "2026-11-03")
        le = got["Life Expectancy in Scotland, 2023-2025"]
        self.assertEqual((le.release_date, le.date_text), (None, "Winter 2026/27"))
        weekly = got["Deaths registered weekly in Scotland"]
        self.assertTrue(weekly.url.startswith("https://www.nrscotland.gov.uk/publications/"))

    def test_date_text(self):
        self.assertEqual(sw.parse_date_text("27&nbsp;October 2026"), "2026-10-27")
        self.assertEqual(sw.parse_date_text("8 December 2026"), "2026-12-08")
        self.assertIsNone(sw.parse_date_text("November 2026"))
        self.assertIsNone(sw.parse_date_text("Winter 2026/27"))
        self.assertIsNone(sw.parse_date_text("31 February 2027"))


class SweepTests(unittest.TestCase):
    def test_stores_our_releases_from_all_three_calendars(self):
        conn, sweep = _run()
        self.assertEqual(sweep.gaps, [])
        self.assertEqual(_row(conn, DHSC)["release_date"], "2026-12-03")
        sources = {r[0] for r in conn.execute("SELECT DISTINCT source FROM stats_releases")}
        self.assertEqual(sources, {"govuk-calendar", "phs", "nrs"})
        titles = {r[0] for r in conn.execute("SELECT title FROM stats_releases")}
        self.assertIn("Marriages and civil partnerships in England and Wales: 2024 and 2025", titles)
        self.assertIn("Abortions Statistics", titles)
        self.assertNotIn("Births registered weekly in Scotland", titles)
        run = conn.execute("SELECT ok, matched FROM uk_civic_runs WHERE source = ?", (sw.FEED,)).fetchone()
        self.assertEqual(run[0], 1)

    def test_the_calendar_is_asked_for_the_window(self):
        client = Client()
        _run(client=client)
        cal = [u for u in client.urls if u.startswith(sw.SEARCH)]
        self.assertTrue(cal)
        self.assertIn("filter_release_timestamp=from%3A2026-10-08%2Cto%3A2027-04-20", cal[0])
        self.assertIn("filter_format=statistics_announcement", cal[0])

    def test_a_failed_read_is_a_gap_and_the_others_still_land(self):
        conn, sweep = _run(client=Client(fail=("publichealthscotland",)))
        self.assertEqual(len(sweep.gaps), 1)
        self.assertIn("Public Health Scotland", sweep.gaps[0])
        self.assertIsNotNone(_row(conn, DHSC))
        run = conn.execute("SELECT ok FROM uk_civic_runs WHERE source = ?", (sw.FEED,)).fetchone()
        self.assertEqual(run[0], 0)

    def test_a_moved_date_is_kept(self):
        conn, _ = _run()
        later = _calendar()
        for r in later["results"]:
            if r["link"] == DHSC:
                r["release_timestamp"] = "2026-12-10T09:30:00.000+00:00"
        _run(conn, Client(calendar=later), today=TODAY + datetime.timedelta(days=7))
        row = _row(conn, DHSC)
        self.assertEqual((row["release_date"], row["previous_date"], row["date_changed_on"]),
                         ("2026-12-10", "2026-12-03", "2026-10-29"))
        self.assertEqual(row["first_seen"], "2026-10-22")

    def test_next_years_edition_of_a_recurring_title_is_not_a_move(self):
        conn = _store()
        conn.execute("INSERT INTO stats_releases (key, source, title, release_date, first_seen, last_seen) "
                     "VALUES ('phs:births-in-scotland', 'phs', 'Births in Scotland', '2025-11-25', "
                     "'2025-10-20', '2025-11-20')")
        _run(conn)
        row = _row(conn, "phs:births-in-scotland")
        self.assertEqual((row["release_date"], row["previous_date"]), ("2026-11-24", None))


class TighteningTests(unittest.TestCase):
    def test_a_release_off_our_ground_now_is_dropped(self):
        conn = _store()
        conn.execute("INSERT INTO stats_releases (key, source, title, release_date, first_seen, last_seen) "
                     "VALUES ('/government/statistics/announcements/breastfeeding-at-6-to-8-weeks-after-birth"
                     "-april-2025-to-march-2026-annual-2025-to-2026', 'govuk-calendar', 'Breastfeeding at 6 to "
                     "8 weeks after birth', '2026-11-03', '2026-10-15', '2026-10-15')")
        cal = _calendar()
        self.assertTrue([r for r in cal["results"] if r["title"].startswith("Breastfeeding at 6 to 8 weeks")])
        _conn, sweep = _run(conn)
        self.assertGreaterEqual(sweep.stats["dropped"], 1)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM stats_releases WHERE title LIKE 'Breastfeeding%'")
                         .fetchone()[0], 0)


class EditionTests(unittest.TestCase):
    def test_no_rows_is_a_coverage_note(self):
        self.assertEqual(cd.stats_from_store(_store(), "2026-10-26"), ([], [], cd.STATS_NOTE))

    def test_coming_up_puts_abortion_first_with_its_date(self):
        conn, _ = _run()
        conn.row_factory = __import__("sqlite3").Row
        released, upcoming, note = cd.stats_from_store(conn, "2026-11-30")
        self.assertIsNone(note)
        self.assertEqual(upcoming[0]["title"], "Northern Ireland abortion statistics 2025/26")
        self.assertEqual(upcoming[1]["title"], "Abortion statistics for England and Wales: 2024")
        md = cd.render_stats(released, upcoming, week_commencing="2026-11-30")
        self.assertIn("## Official statistics", md)
        self.assertIn("- Thu 3 Dec · [Abortion statistics for England and Wales: 2024](https://www.gov.uk{0})"
                      " (DHSC) · ".format(DHSC), md)
        self.assertIn("(NISRA, DoH (NI), provisional date)", md)
        self.assertNotIn("—", md)

    def test_out_last_week(self):
        conn, _ = _run()
        conn.row_factory = __import__("sqlite3").Row
        released, _upcoming, _note = cd.stats_from_store(conn, "2026-12-07")
        titles = [r["title"] for r in released]
        self.assertIn("Abortion statistics for England and Wales: 2024", titles)
        self.assertIn("Marriages and civil partnerships in England and Wales: 2024 and 2025", titles)
        md = cd.render_stats(released, [], week_commencing="2026-12-07")
        self.assertIn("**Out last week**", md)
        self.assertNotIn("Coming up", md)

    def test_a_month_only_release_appears_in_its_month(self):
        conn, _ = _run()
        conn.row_factory = __import__("sqlite3").Row
        _released, upcoming, _note = cd.stats_from_store(conn, "2027-04-26")
        ab = [u for u in upcoming if u["title"] == "Abortions Statistics"]
        self.assertEqual(len(ab), 1)
        md = cd.render_stats([], upcoming, week_commencing="2027-04-26")
        self.assertIn("- May 2027 · [Abortions Statistics]", md)

    def test_the_first_run_announces_nothing_as_new_and_a_later_one_does(self):
        conn, _ = _run()
        conn.row_factory = __import__("sqlite3").Row
        _r, upcoming, _n = cd.stats_from_store(conn, "2026-10-26")
        self.assertFalse([u for u in upcoming if u["new"]])
        conn.execute("UPDATE stats_releases SET first_seen = '2026-10-25' WHERE key = ?", (DHSC,))
        _r, upcoming, _n = cd.stats_from_store(conn, "2026-10-26")
        self.assertEqual([u["title"] for u in upcoming if u["new"]],
                         ["Abortion statistics for England and Wales: 2024"])
        md = cd.render_stats([], upcoming, week_commencing="2026-10-26")
        self.assertIn("(DHSC, newly announced)", md)

    def test_a_moved_date_says_so(self):
        conn, _ = _run()
        later = copy.deepcopy(_calendar())
        for r in later["results"]:
            if r["link"] == DHSC:
                r["release_timestamp"] = "2026-12-10T09:30:00.000+00:00"
        _run(conn, Client(calendar=later), today=datetime.date(2026, 11, 29))
        conn.row_factory = __import__("sqlite3").Row
        _r, upcoming, _n = cd.stats_from_store(conn, "2026-11-30")
        md = cd.render_stats([], upcoming, week_commencing="2026-11-30")
        self.assertIn("(DHSC, moved from Thu 3 Dec)", md)

    def test_nothing_to_show_renders_nothing(self):
        self.assertIsNone(cd.render_stats([], []))


if __name__ == "__main__":
    unittest.main()
