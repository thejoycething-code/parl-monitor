"""OHCHR's alternative routes (13 October 2026; HRC via Indico.UN 28 October).

www.ohchr.org put the HRC sessions page and the calls-for-input listing behind
a Cloudflare challenge. HRC sessions now come from the HRC's own portal
(hrcportal.ohchr.org, where hrcmeetings.ohchr.org redirects); the treaty body
master calendar is not fetched while tbinternet's robots.txt disallows it (the
request goes through src/robots_guard) and treaty body SESSIONS come from
Indico.UN instead; calls for input have no legitimate alternative yet and say
so. On 28 October 2026 hrcportal.ohchr.org was challenged too, and HRC
sessions moved to Indico.UN's category 885 export, the portal and www.ohchr.org
kept as fallbacks. Fixtures only.
"""

import datetime
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import un_checks  # noqa: E402
from src.http import FetchError  # noqa: E402
from src.ingest import un_calendar  # noqa: E402
from tests.robots_fakes import guarded  # noqa: E402
from tests.test_un_checks import Unreachable  # noqa: E402
from tests.un_fixtures import fixture_text, un_filter  # noqa: E402

import un_forward  # noqa: E402

PORTAL = fixture_text("hrcportal-sessions-all.html.gz")
HRC_INDICO = fixture_text("indico-category-885.ics.gz")
INDICO = {un_calendar.TB_INDICO_ICS.format(c): fixture_text("indico-category-{0}.ics".format(c))
          for _t, c, _n in un_calendar.TB_INDICO_CATEGORIES}
INDICO[un_calendar.HRC_INDICO_ICS] = HRC_INDICO
DISALLOW_ALL = "User-agent: *\nDisallow: /\n"
CHALLENGE = "HTTP Error 403: Forbidden (cf-mitigated: challenge)"


class PortalParseTests(unittest.TestCase):
    def setUp(self):
        self.sessions = un_calendar.parse_hrcportal_sessions(PORTAL)

    def test_every_regular_session_listed(self):
        self.assertEqual([s.number for s in self.sessions], list(range(46, 64)))

    def test_the_63rd(self):
        s63 = self.sessions[-1]
        self.assertEqual((s63.starts, s63.ends),
                         (datetime.date(2026, 9, 7), datetime.date(2026, 10, 7)))
        self.assertEqual(s63.url, "https://hrcportal.ohchr.org/node/18091")
        self.assertEqual(s63.name, "63rd session of the Human Rights Council")

    def test_organisational_meetings_are_not_sessions(self):
        self.assertIn("Organizational meeting", PORTAL)
        self.assertEqual(len(self.sessions), 18)

    def test_a_session_across_new_year(self):
        html = ('<article class="node node--session x"><h2><a href="/node/9">64th regular '
                'session of the Human Rights Council</a></h2><div class="field_session_dates">'
                '<svg/> Date : 14 Dec – 10 Jan 2027</div></article>')
        (s,) = un_calendar.parse_hrcportal_sessions(html)
        self.assertEqual((s.starts, s.ends), (datetime.date(2026, 12, 14), datetime.date(2027, 1, 10)))

    def test_a_changed_page_parses_to_nothing(self):
        self.assertEqual(un_calendar.parse_hrcportal_sessions("<html>Just a moment...</html>"), [])


class IndicoHrcParseTests(unittest.TestCase):
    """Category 885 as exported on 28 October 2026: 96 events across the
    Council's sub-categories, four of them regular sessions."""

    def setUp(self):
        self.sessions = un_calendar.parse_indico_hrc_sessions(HRC_INDICO)

    def test_only_the_regular_sessions(self):
        self.assertEqual([(s.number, s.starts, s.ends) for s in self.sessions], [
            (63, datetime.date(2026, 9, 7), datetime.date(2026, 10, 7)),
            (64, datetime.date(2027, 2, 22), datetime.date(2027, 4, 2)),
            (65, datetime.date(2027, 6, 14), datetime.date(2027, 7, 9)),
            (66, datetime.date(2027, 9, 6), datetime.date(2027, 10, 8)),
        ])

    def test_names_and_links(self):
        s64 = self.sessions[1]
        self.assertEqual(s64.name, "64th session of the Human Rights Council")
        self.assertEqual(s64.url, "https://indico.un.org/event/1025865/")

    def test_same_numbered_sub_category_sessions_are_not_the_council(self):
        # A 3-day "64th session" (26-28 April 2027), a 5-day "63rd session"
        # (16-20 November 2026) and a CANCELLED "64th session" are in the export.
        self.assertIn("SUMMARY:CANCELLED - 64th session", HRC_INDICO)
        self.assertIn("DTSTART:20270426T080000Z", HRC_INDICO)
        self.assertEqual(len(self.sessions), 4)

    def test_informal_consultations_and_organisational_meetings_are_skipped(self):
        ics = ("BEGIN:VCALENDAR\nBEGIN:VEVENT\nSUMMARY:63rd Session | Informal consultations\n"
               "DTSTART:20260907T080000Z\nDTEND:20261007T160000Z\nEND:VEVENT\n"
               "BEGIN:VEVENT\nSUMMARY:Organizational meeting for the 64th session of the Human"
               " Rights Council\nDTSTART:20270208T080000Z\nDTEND:20270308T160000Z\nEND:VEVENT\n"
               "END:VCALENDAR\n")
        self.assertEqual(un_calendar.parse_indico_hrc_sessions(ics), [])

    def test_a_challenge_page_parses_to_nothing(self):
        self.assertEqual(un_calendar.parse_indico_hrc_sessions("<html>Just a moment...</html>"), [])


class Client(Unreachable):
    """Indico.UN serves the HRC and treaty body exports; hrcportal answers
    (the fallback); www.ohchr.org is challenged; tbinternet's robots.txt says
    Disallow: /. Every
    request that is actually sent is recorded (robots.txt reads are served by
    tests/robots_fakes and recorded there)."""

    tb_robots = DISALLOW_ALL
    indico = INDICO

    def __init__(self):
        self.asked = []

    def get_text(self, url, feed, slug, *a, **k):
        self.asked.append(url)
        if url == un_calendar.HRC_PORTAL_SESSIONS:
            return PORTAL
        if url in self.indico:
            return self.indico[url]
        if "www.ohchr.org" in url:
            raise FetchError(url, feed, slug, 1, CHALLENGE)
        raise FetchError(url, feed, slug, 1, "HTTP Error 503")


def collect(client, robots=None):
    tax, wl = un_filter()
    tb_client, _serving = guarded(
        client, robots if robots is not None else {"tbinternet.ohchr.org": client.tb_robots},
        "uncal")
    return un_forward.collect(client, datetime.date(2026, 10, 13), 180, tax, wl,
                              walk=False, pga_client=client, log=lambda *a: None,
                              tb_client=tb_client)


class CheckLogWiringTests(unittest.TestCase):
    def test_hrc_sessions_read_ok_via_indico(self):
        client = Client()
        got = collect(client)
        hrc = {c.source: c for c in got.checks.checks}[un_forward.HRC_SOURCE]
        self.assertEqual(hrc.status, un_checks.READ_OK)
        self.assertEqual(hrc.count, 4)
        self.assertEqual(hrc.newest_date, "2027-09-06")
        self.assertIn("via indico.un.org", hrc.detail)
        # Both OHCHR hosts are fallbacks only: not asked when Indico answers.
        self.assertNotIn(un_calendar.HRC_PORTAL_SESSIONS, client.asked)
        self.assertNotIn(un_calendar.HRC_SESSIONS, client.asked)
        names = [r[2] for r in got.rows if r[1] == "SESSION"]
        self.assertIn("64th session of the Human Rights Council", names)
        self.assertNotIn("63rd session of the Human Rights Council", names)   # ended 7 Oct

    def test_indico_down_falls_back_to_the_portal(self):
        class Down(Client):
            def get_text(self, url, feed, slug, *a, **k):
                if url == un_calendar.HRC_INDICO_ICS:
                    self.asked.append(url)
                    raise FetchError(url, feed, slug, 1, "HTTP Error 502")
                return Client.get_text(self, url, feed, slug, *a, **k)

        client = Down()
        hrc = {c.source: c for c in collect(client).checks.checks}[un_forward.HRC_SOURCE]
        self.assertEqual(hrc.status, un_checks.READ_OK)
        self.assertEqual(hrc.count, 18)
        self.assertIn("via hrcportal.ohchr.org", hrc.detail)
        self.assertNotIn(un_calendar.HRC_SESSIONS, client.asked)

    def test_every_route_down_names_all_three(self):
        class Down(Client):
            def get_text(self, url, feed, slug, *a, **k):
                if url in (un_calendar.HRC_INDICO_ICS, un_calendar.HRC_PORTAL_SESSIONS):
                    self.asked.append(url)
                    raise FetchError(url, feed, slug, 1, CHALLENGE if "ohchr" in url
                                     else "HTTP Error 502")
                return Client.get_text(self, url, feed, slug, *a, **k)

        client = Down()
        hrc = {c.source: c for c in collect(client).checks.checks}[un_forward.HRC_SOURCE]
        self.assertEqual(hrc.status, un_checks.NOT_READ)
        self.assertIn(un_calendar.HRC_SESSIONS, client.asked)
        self.assertIn("indico.un.org: HTTP Error 502", hrc.detail)
        self.assertIn("hrcportal.ohchr.org: HTTP Error 403", hrc.detail)
        self.assertIn("www.ohchr.org: HTTP Error 403", hrc.detail)

    def test_indico_refused_by_robots_falls_back_without_asking_it(self):
        client = Client()
        got = collect(client, robots={"tbinternet.ohchr.org": DISALLOW_ALL,
                                      "indico.un.org": DISALLOW_ALL})
        hrc = {c.source: c for c in got.checks.checks}[un_forward.HRC_SOURCE]
        self.assertEqual(hrc.status, un_checks.READ_OK)
        self.assertIn("via hrcportal.ohchr.org", hrc.detail)
        self.assertNotIn(un_calendar.HRC_INDICO_ICS, client.asked)

    def test_treaty_bodies_read_ok_via_indico_deadlines_refused_by_robots(self):
        client = Client()
        got = collect(client)
        tb = {c.source: c for c in got.checks.checks}[un_forward.TB_SOURCE]
        self.assertEqual(tb.status, un_checks.READ_OK)
        self.assertEqual(tb.count, 12)
        self.assertIn("sessions via indico.un.org", tb.detail)
        self.assertIn("robots.txt disallows", tb.detail)
        # The master calendar was never requested: robots.txt refused it.
        self.assertNotIn(un_calendar.TB_CALENDAR, client.asked)
        sessions = [r for r in got.rows if r[1] == "SESSION" and r[2].startswith(
            ("CEDAW", "CRC", "CCPR"))]
        names = [r[2] for r in sessions]
        self.assertIn("CEDAW 93rd session", names)       # sitting now
        self.assertIn("CCPR 146th session", names)
        self.assertIn("CRC 102nd session", names)
        self.assertNotIn("CRC 101st session", names)     # ended 28 September
        ccpr = next(r for r in sessions if r[2] == "CCPR 146th session")
        self.assertEqual(ccpr[4], "committee")
        self.assertIn("reviews Austria, Cameroon, Jamaica, Rwanda", ccpr[3])
        self.assertEqual(ccpr[6], "session:ccpr:146")

    def test_treaty_bodies_fetched_when_robots_txt_allows(self):
        class Allowed(Client):
            tb_robots = "User-agent: *\nDisallow: /admin/\n"

        client = Allowed()
        collect(client)
        self.assertIn(un_calendar.TB_CALENDAR, client.asked)

    def test_indico_refused_by_robots_is_not_read_and_says_why(self):
        client = Client()
        got = collect(client, robots={"tbinternet.ohchr.org": DISALLOW_ALL,
                                      "indico.un.org": DISALLOW_ALL})
        tb = {c.source: c for c in got.checks.checks}[un_forward.TB_SOURCE]
        self.assertEqual(tb.status, un_checks.NOT_READ)
        self.assertIn("indico.un.org", tb.detail)
        self.assertIn("robots.txt disallows", tb.detail)
        self.assertFalse([u for u in client.asked if "indico.un.org" in u])

    def test_calls_for_input_say_no_alternative_was_found(self):
        calls = {c.source: c for c in collect(Client()).checks.checks}["OHCHR calls for input"]
        self.assertEqual(calls.status, un_checks.NOT_READ)
        self.assertIn("Cloudflare", calls.detail)
        self.assertIn("no unchallenged alternative", calls.detail)


class RobotsTests(unittest.TestCase):
    def test_a_missing_robots_txt_allows(self):
        class NoRobots(Unreachable):
            def get_text(self, url, feed, slug, *a, **k):
                raise FetchError(url, feed, slug, 1, "HTTP Error 404: Not Found")

        self.assertTrue(un_calendar.robots_allows(NoRobots(), "https://example.org/x"))

    def test_an_unreadable_robots_txt_raises(self):
        with self.assertRaises(FetchError):
            un_calendar.robots_allows(Unreachable(), "https://example.org/x")

    def test_hrcportal_robots_allows_the_sessions_page(self):
        robots = ("User-agent: *\nDisallow: /admin/\nDisallow: /search/\nDisallow: /user/login\n"
                  "Crawl-delay: 10\n\nUser-agent: Claude-SearchBot\nCrawl-delay: 30\n"
                  "Disallow: /admin/\n")

        class Portal(Unreachable):
            def get_text(self, url, feed, slug, *a, **k):
                return robots

        self.assertTrue(un_calendar.robots_allows(Portal(), un_calendar.HRC_PORTAL_SESSIONS))
        self.assertFalse(un_calendar.robots_allows(Portal(), un_calendar.HRC_PORTAL + "/admin/x"))


if __name__ == "__main__":
    unittest.main()
