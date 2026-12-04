"""Members' paid political ads (tools/mp_ads.py; Chris, 22 November 2026: "Add in 5")."""

import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]

import mp_ads  # noqa: E402
from src import filter as filt, on_record, robots_guard  # noqa: E402

TAX = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
WL = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))


class FakeClient:
    def __init__(self):
        self.calls = []

    def get_bytes(self, url, feed, slug, headers=None, **kw):
        self.calls.append((url, headers))
        page2 = "after=abc" in url
        data = {"data": [
            {"id": "2", "page_id": "99", "page_name": "Somebody Else", "ad_creative_bodies": ["Vote for Jo Bloggs"]},
        ]} if page2 else {"data": [
            {"id": "1", "page_id": "11", "page_name": "Jo Bloggs MP", "ad_delivery_start_time": "2026-03-01",
             "ad_creative_bodies": ["I will vote against the assisted dying bill"],
             "spend": {"lower_bound": "100", "upper_bound": "199"}},
            {"id": "3", "page_id": "11", "page_name": "Jo Bloggs MP", "ad_delivery_start_time": "2026-04-01",
             "ad_creative_bodies": ["Come to my surgery on Friday"]},
        ], "paging": {"next": mp_ads.API + "?after=abc&access_token=SECRET"}}
        return json.dumps(data).encode()


def store():
    conn = sqlite3.connect(":memory:")
    conn.executescript("CREATE TABLE member_contact (member_id INTEGER, kind TEXT, value TEXT);"
                       "CREATE TABLE members (id INTEGER, name TEXT);"
                       "INSERT INTO member_contact VALUES (7, 'facebook', 'https://facebook.com/jobloggsmp');"
                       "INSERT INTO members VALUES (7, 'Jo Bloggs');")
    return conn


class AdsTests(unittest.TestCase):
    def test_no_token_does_nothing(self):
        lines = []
        self.assertIsNone(mp_ads.run(store(), FakeClient(), "", TAX, WL, "2026-11-22", log=lines.append))
        self.assertIn("no meta_ad_library_token", lines[0])

    def test_own_page_ads_kept_with_areas_and_the_token_never_in_a_url(self):
        conn, client = store(), FakeClient()
        self.assertEqual(mp_ads.run(conn, client, "SECRET", TAX, WL, "2026-11-22", log=lambda *_: None), 2)
        self.assertTrue(all("SECRET" not in url for url, _h in client.calls))
        self.assertTrue(all(h == {"Authorization": "Bearer SECRET"} for _u, h in client.calls))
        got = on_record.ads_summary(conn, 7)
        self.assertEqual((got["ads"], got["ours"], got["since"]), (2, 1, "2026-03-01"))
        self.assertIn("2 paid political ad(s)", on_record.ad_lines(got)[0])
        self.assertEqual(conn.execute("SELECT page_id FROM mp_ad_pages").fetchall(), [("11",)])

    def test_a_refused_token_says_so_in_words_the_health_dm_knows(self):
        import urllib.error
        from src.http import FetchError

        class Refusing:
            def get_bytes(self, url, feed, slug, headers=None, **kw):
                raise FetchError(url, feed, slug, 1, urllib.error.HTTPError(url, 400, "Bad Request", {}, None))
        conn = store()
        for i in range(8, 11):
            conn.execute("INSERT INTO member_contact VALUES (?, 'facebook', 'https://facebook.com/x')", (i,))
            conn.execute("INSERT INTO members VALUES (?, ?)", (i, "Member Number{0}".format(i)))
        lines = []
        mp_ads.run(conn, Refusing(), "SECRET", TAX, WL, "2026-11-22", log=lines.append)
        self.assertIn(mp_ads.TOKEN_REFUSED + " (HTTP 400)", lines[-2])
        self.assertTrue(all("SECRET" not in l for l in lines))

    def test_name_matching(self):
        self.assertTrue(mp_ads.own_page("Sir Jo Bloggs MP", "Jo Bloggs", set(), "1"))
        self.assertFalse(mp_ads.own_page("Jo Smith", "Jo Bloggs", set(), "1"))
        self.assertTrue(mp_ads.own_page("Anything", "Jo Bloggs", {"1"}, "1"))

    def test_members_abroad_are_asked_in_their_own_country_and_rotated(self):
        conn, client = store(), FakeClient()
        rosters = {"br": [("camara-1", "Jo Bloggs"), ("camara-2", "Ana Souza")], "us": [("B000001", "Jo Bloggs")]}
        mp_ads.run(conn, client, "SECRET", TAX, WL, "2026-12-04", log=lambda *_: None, rosters=rosters, limit=2)
        asked = [u for u, _h in client.calls if "after=abc" not in u]
        self.assertEqual(len(asked), 3)                     # the UK member and two abroad
        self.assertIn("%5B%22BR%22%5D", asked[1])
        got = on_record.ads_summary(conn, "camara-1", "br")
        self.assertEqual((got["ads"], got["ours"]), (2, 1))
        self.assertIsNone(on_record.ads_summary(conn, "camara-2", "br"))
        # The next run starts with the one not yet asked.
        self.assertEqual(mp_ads.due_abroad(conn, rosters, 1), [("us", "B000001", "Jo Bloggs")])

    def test_the_parliaments_abroad_match_the_profiles(self):
        from src import country_politicians
        self.assertEqual(country_politicians.ADS_ABROAD, frozenset(mp_ads.ABROAD))

    def test_accented_names_and_chamber_titles_match(self):
        self.assertTrue(mp_ads.own_page("Dep. José Martínez Diputado", "José Martínez", set(), "1"))
        self.assertTrue(mp_ads.own_page("Senador Joao da Silva", "João da Silva", set(), "1"))

    def test_the_ad_library_is_a_documented_api(self):
        self.assertTrue(robots_guard.is_documented_api(mp_ads.API + "?x=1"))


if __name__ == "__main__":
    unittest.main()
