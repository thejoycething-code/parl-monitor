"""The judgments.courts.ie reader (src/court_sources/ie_official.py,
tools/ie_judgments.py; 23 December 2026), switched off until the Courts
Service's written yes. Tested on SYNTHETIC pages
(tests/fixtures/ie_official_SYNTHETIC/): nobody has fetched the real site."""

import importlib.util
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, robots_guard  # noqa: E402
from src.court_sources import ie, ie_official  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "ie_official_SYNTHETIC")
TODAY = "2026-12-23"
SINCE = "2026-11-25"
MINI = {"MINI_JOB": "ie-judgments"}


def tool():
    spec = importlib.util.spec_from_file_location("ie_judgments",
                                                  os.path.join(ROOT, "tools", "ie_judgments.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def store():
    return db.init_db(db.connect(":memory:"))


class SwitchedOff(unittest.TestCase):
    def test_off_in_the_code(self):
        self.assertEqual(ie_official.ENABLED, 0)

    def test_every_courts_ie_host_refused_by_the_owner_scope(self):
        for url in ("https://judgments.courts.ie/", "https://judgments.courts.ie/judgments/x",
                    "https://www.courts.ie/judgments", "https://www2.courts.ie/x",
                    "https://ww2.courts.ie/x", "https://highcourtsearch.courts.ie/",
                    "https://courts.ie/"):
            self.assertIsNotNone(robots_guard.scope_refusal(url), url)
        self.assertIsNone(robots_guard.scope_refusal("https://www.bailii.org/recent-decisions-ie.html"))

    def test_off_makes_no_request(self):
        client = tool().FixtureClient(FIX)
        rows, gaps, asked = ie_official.read(client, SINCE, TODAY, env=MINI)
        self.assertEqual((rows, gaps, asked, client.asked), ([], [], 0, []))

    def test_on_but_not_the_mini_makes_no_request(self):
        client = tool().FixtureClient(FIX)
        rows, _gaps, asked = ie_official.read(client, SINCE, TODAY, env={}, enabled=1)
        self.assertEqual((rows, asked, client.asked), ([], 0, []))
        self.assertIn("Mac Mini", ie_official.switch({}, 1))

    def test_the_daily_tool_off_builds_no_client(self):
        t = tool()
        with mock.patch("src.http.HttpClient", side_effect=AssertionError("no client while off")):
            self.assertEqual(t.main(["--db", ":memory:"]), 0)

    def test_the_job_stops_before_the_store_when_off(self):
        src = open(os.path.join(ROOT, "jobs", "ie-judgments.sh"), encoding="utf-8").read()
        self.assertLess(src.index("m.switch()"), src.index("tools/ie_judgments.py ||"))
        self.assertLess(src.index("exit 0"), src.index("db_state.py --push"))


class SwitchedOnOnFixtures(unittest.TestCase):
    def read(self, **kw):
        client = tool().FixtureClient(FIX)
        rows, gaps, asked = ie_official.read(client, SINCE, TODAY, env=MINI, enabled=1, **kw)
        return client, {r["ruling_key"]: r for r in rows}, gaps, asked

    def test_ten_seconds_apart_and_the_agreed_user_agent(self):
        client, _by, _g, _a = self.read()
        self.assertEqual(client.throttles, {"judgments.courts.ie": 10.0})
        self.assertEqual(ie_official.USER_AGENT,
                         "CitizenGO-ParlMonitor/1.0 (contact: cjoyce@citizengo.net)")
        from src import http
        self.assertEqual(http.USER_AGENT_TEMPLATE.format(contact=http.DEFAULT_CONTACT),
                         ie_official.USER_AGENT)

    def test_a_different_user_agent_is_refused(self):
        client = tool().FixtureClient(FIX)
        client.user_agent = "Mozilla/5.0"
        rows, gaps, asked = ie_official.read(client, SINCE, TODAY, env=MINI, enabled=1)
        self.assertEqual((rows, asked, client.asked), ([], 0, []))
        self.assertIn("User-Agent", gaps[0])

    def test_three_lists_then_new_judgments_and_summaries_only(self):
        client, by, gaps, asked = self.read()
        self.assertEqual(client.asked[:3], list(ie_official.LIST_URLS.values()))
        self.assertEqual(asked, len(client.asked))
        self.assertTrue(all(ie_official.in_scope(u) for u in client.asked))
        self.assertFalse([u for u in client.asked if "full-text" in u or "page=2" in u
                          or "www.courts.ie" in u or "/search" in u])
        self.assertEqual(sorted(by), ["ie:2026_IECA_301", "ie:2026_IEHC_702", "ie:2026_IESC_50",
                                      "ie:2026_IESC_51"])          # IESC 44: before the window
        m = by["ie:2026_IESC_51"]
        self.assertEqual((m["date"], m["title"], m["formation"]),
                         ("2026-12-18", "Murphy v The Minister for Health", "Supreme Court"))
        self.assertIn("termination of pregnancy", m["summary"])
        self.assertIn("Ms Justice Example", m["summary"])
        self.assertIn("provocation", by["ie:2026_IESC_50"]["summary"])  # summary on the page
        self.assertEqual(by["ie:2026_IECA_301"]["date"], "2026-12-17")
        self.assertEqual(by["ie:2026_IEHC_702"]["date"], "2026-12-19")
        self.assertTrue([g for g in gaps if "IEHC 702" in g])            # its summary missing

    def test_known_judgments_are_not_read_again(self):
        client, by, _g, _a = self.read(known={"ie:2026_IESC_51": "x", "ie:2026_IESC_50": "x"})
        self.assertNotIn("ie:2026_IESC_51", by)
        self.assertFalse([u for u in client.asked if "iesc-5" in u])

    def test_once_a_day(self):
        client, by, gaps, asked = self.read(read_today=True)
        self.assertEqual((by, asked, client.asked), ({}, 0, []))

    def test_detail_cap_leaves_the_rest_for_tomorrow(self):
        with mock.patch.object(ie_official, "MAX_DETAIL", 1):
            _c, by, gaps, _a = self.read()
        self.assertEqual(len(by), 1)
        self.assertTrue([g for g in gaps if "left for tomorrow" in g])

    def test_scope(self):
        ok = ("https://judgments.courts.ie/judgments/2026-iesc-51",
              "https://judgments.courts.ie/summaries/2026-iesc-51")
        no = ("http://judgments.courts.ie/judgments/x", "https://www.courts.ie/judgments/x",
              "https://judgments.courts.ie/search?q=x", "https://judgments.courts.ie/",
              "https://judgments.courts.ie/judgments/x/full-text.pdf",
              "https://www.bailii.org/ie/cases/IESC/2026/2026IESC44.html")
        self.assertTrue(all(ie_official.in_scope(u) for u in ok))
        self.assertFalse([u for u in no if ie_official.in_scope(u)])


class Store(unittest.TestCase):
    def test_daily_tool_stores_and_records_the_read(self):
        t = tool()
        conn = store()
        client = t.FixtureClient(FIX)
        asked, n, new, gaps = t.run(conn, client, TODAY, SINCE, log=lambda *_: None, env=MINI,
                                    enabled=1)
        self.assertEqual((n, new), (4, 4))
        self.assertTrue(t.read_today(conn, TODAY))
        again = t.run(conn, t.FixtureClient(FIX), TODAY, SINCE, log=lambda *_: None, env=MINI,
                      enabled=1)
        self.assertEqual(again[0], 0)                                    # nothing asked twice a day
        src = dict(conn.execute("SELECT ruling_key, source FROM ie_rulings").fetchall())
        self.assertEqual(set(src.values()), {ie_official.SOURCE})

    def test_the_stopgap_leaves_official_rows_alone(self):
        class Client:
            def get_text(self, url, *a, **kw):
                if "bailii" in url:
                    return ('<li><a href="/ie/cases/IESC/2026/2026IESC51.html">Murphy v Minister '
                            '(Approved) [2026] IESC 51 (18 December 2026)</a></li>'
                            '<li><a href="/ie/cases/IESC/2026/2026IESC52.html">Other v State '
                            '(Approved) [2026] IESC 52 (19 December 2026)</a></li>')
                return "<html></html>"
        rows, _gaps = ie.read(Client(), SINCE, TODAY,
                              sources={"ie:2026_IESC_51": ie_official.SOURCE})
        self.assertEqual([r["ruling_key"] for r in rows], ["ie:2026_IESC_52"])
        rows, _gaps = ie.read(Client(), SINCE, TODAY)
        self.assertEqual(len(rows), 2)                                   # unchanged without it

    def test_merge_prefers_the_court(self):
        got = ie_official.merge(
            [{"ruling_key": "k", "title": "BAILII title", "summary": "report", "url": "bailii"}],
            [{"ruling_key": "k", "title": "Court title", "summary": None, "url": "courts"}])
        self.assertEqual(got, [{"ruling_key": "k", "title": "Court title", "summary": "report",
                                "url": "courts"}])


if __name__ == "__main__":
    unittest.main()
