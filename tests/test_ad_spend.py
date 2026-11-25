"""src/ad_spend.py: members' election ad spend from Google's report (Chris, 24 November 2026)."""
import datetime
import io
import json
import os
import sqlite3
import sys
import unittest
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import ad_spend, db  # noqa: E402

TODAY = datetime.date(2026, 11, 24)
HEAD = ("Advertiser_ID,Advertiser_Name,Public_IDs_List,Regions,Elections,Total_Creatives,Spend_USD,Spend_EUR,"
        "Spend_GBP\n")
STATS = HEAD + ("AR1,CRUZ FOR SENATE,FEC ID C00492785,US,,40,250000,0,0\n"
                "AR2,SARAH G. NORMAN,,US,,4,400,0,0\n"
                "AR3,Some PAC,EIN ID 81-1; FEC ID C00999999,US,,2,200,0,0\n")
WEEKLY = ("Advertiser_ID,Advertiser_Name,Election_Cycle,Week_Start_Date,Spend_USD,Spend_EUR,Spend_GBP\n"
          "AR1,CRUZ FOR SENATE,,2024-10-27,90000,0,0\n"
          "AR1,CRUZ FOR SENATE,,2026-10-04,300,0,0\n"
          "AR1,CRUZ FOR SENATE,,2026-11-15,200,0,0\n"
          "AR2,SARAH G. NORMAN,,2026-11-15,100,0,0\n")
LEGISLATORS = [{"id": {"bioguide": "C001098", "fec": ["S2TX00312"]}},
               {"id": {"bioguide": "X000001"}}]
CCL = "S2TX00312|2024|2024|C00492785|S|P|1\nH0XX00001|2024|2024|C00111111|H|P|2\n"


def bundle():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("README.txt", "readme " * 50)
        z.writestr(ad_spend.STATS, STATS)
        z.writestr(ad_spend.WEEKLY, WEEKLY)
    return buf.getvalue()


class ZipTests(unittest.TestCase):
    def test_two_files_read_by_range_from_the_tail_alone(self):
        data = bundle()
        entries = ad_spend.zip_directory(data[-400:])
        self.assertEqual(set(entries), {"README.txt", ad_spend.STATS, ad_spend.WEEKLY})
        first, last = ad_spend.entry_range(entries[ad_spend.STATS])
        rows = ad_spend.read_csv(ad_spend.inflate(data[first:last + 1]))
        self.assertEqual([r["Advertiser_ID"] for r in rows], ["AR1", "AR2", "AR3"])

    def test_a_tail_without_the_directory_says_so(self):
        with self.assertRaises(ValueError):
            ad_spend.zip_directory(b"no zip here")


class MatchTests(unittest.TestCase):
    def test_only_fec_committees_linked_to_a_member_match(self):
        links = ad_spend.us_links(LEGISLATORS, [CCL])
        self.assertEqual(links, {"C00492785": "C001098"})
        stats = ad_spend.read_csv(STATS.encode())
        got = ad_spend.us_matches(stats, links)
        self.assertEqual([(k, r["Advertiser_ID"], c) for k, r, c in got], [("C001098", "AR1", "C00492785")])

    def test_recent_spend_counts_the_last_90_days(self):
        weekly = ad_spend.read_csv(WEEKLY.encode())
        got = ad_spend.recent_spend(weekly, {"AR1"}, TODAY)
        self.assertEqual(got, {"AR1": ({"USD": 500}, "2026-11-15")})


class StoreTests(unittest.TestCase):
    def test_stored_and_summarised_for_a_profile(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        links = ad_spend.us_links(LEGISLATORS, [CCL])
        matches = ad_spend.us_matches(ad_spend.read_csv(STATS.encode()), links)
        recent = ad_spend.recent_spend(ad_spend.read_csv(WEEKLY.encode()), {"AR1"}, TODAY)
        ad_spend.store(conn, "us", matches, recent, TODAY)
        ad_spend.store(conn, "us", matches, recent, TODAY)          # idempotent
        row = conn.execute("SELECT advertiser, how, spend, recent, url FROM ad_spend").fetchall()
        self.assertEqual(len(row), 1)
        self.assertEqual(json.loads(row[0][2]), {"USD": 250000})
        self.assertEqual(row[0][1], "fec-committee C00492785")
        self.assertIn("adstransparency.google.com/advertiser/AR1", row[0][4])
        s = ad_spend.summary(conn, "us", "C001098")
        self.assertEqual((s["total"], s["recent"]), ("$250,000", "$500"))
        lines = ad_spend.lines(s)
        self.assertIn("$250,000 in all since 2018, $500 in the last 90 days", lines[0])
        self.assertTrue(lines[1].startswith("- CRUZ FOR SENATE: $250,000, latest week 2026-11-15"))
        self.assertIsNone(ad_spend.summary(conn, "us", "X000001"))
        self.assertNotIn("—", "\n".join(lines))

    def test_the_profile_card(self):
        from src import politicians
        s = {"advertisers": [("CRUZ FOR SENATE", "$250,000", "$500", "2026-11-15", "https://x/AR1")],
             "total": "$250,000", "recent": "$500"}
        html = politicians._ad_spend_card({"ad_spend": s})
        self.assertIn("Election ad spend", html)
        self.assertIn("$250,000 on Google and YouTube since 2018, $500 in the last 90 days", html)
        self.assertEqual(politicians._ad_spend_card({}), "")


NAMED = HEAD.replace("Spend_GBP", "Spend_GBP,Spend_BRL,Spend_AUD") + (
    "AR10,Wera Hobhouse MP,,GB,,3,0,0,1200,0,0\n"
    "AR11,David Smith,,GB,,1,0,0,50,0,0\n"                       # two David Smiths sit: nobody
    "AR12,ELEICAO 2022 PEDRO BANDARRA WESTPHALEN DEPUTADO FEDERAL,,BR,,9,0,0,0,5000,0\n"
    "AR13,ELEICAO 2022 JOAO DARC RAMOS DE OLIVEIRA DEPUTADO DISTRITAL,,BR,,2,0,0,0,900,0\n"
    "AR14,Green Party of England and Wales,,GB,,80,0,0,90000,0,0\n"
    "AR15,The Hon. Anne Aly MP,,AU,,5,0,0,0,0,7000\n"
    "AR16,Anne Aly,,US,,1,10,0,0,0,0\n")                       # a US region: never by name
ROSTERS = {"uk": [("4407", "Wera Hobhouse"), ("1", "David Smith"), ("2", "David Smith"),
                  ("3", "Caroline Lucas")],
           "br": [("camara-204406", "Pedro Westphalen"), ("camara-1", "João Oliveira")],
           "au": [("10863", "Anne Aly")]}


class NamedTests(unittest.TestCase):
    """Outside the US, by exact name alone (25 November 2026)."""

    def setUp(self):
        self.got = ad_spend.named_matches(ad_spend.read_csv(NAMED.encode()), ROSTERS)
        self.pairs = {(cc, key, row["Advertiser_ID"]) for cc, key, row, _n in self.got}

    def test_exact_names_titles_dropped(self):
        self.assertIn(("uk", "4407", "AR10"), self.pairs)
        self.assertIn(("au", "10863", "AR15"), self.pairs)

    def test_brazil_candidate_account_for_the_members_own_chamber(self):
        self.assertIn(("br", "camara-204406", "AR12"), self.pairs)
        # A district-assembly candidate is not the federal deputy of a shorter name.
        self.assertFalse([p for p in self.pairs if p[2] == "AR13"])

    def test_ambiguous_organisations_and_us_never_match(self):
        ids = {p[2] for p in self.pairs}
        self.assertNotIn("AR11", ids)
        self.assertNotIn("AR14", ids)
        self.assertNotIn("AR16", ids)
        self.assertEqual(len(self.got), 3)

    def test_stored_and_labelled_by_name(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        uk = [(key, row, name) for cc, key, row, name in self.got if cc == "uk"]
        ad_spend.store(conn, "uk", uk, {}, TODAY, region="GB", how=lambda n: "name " + n)
        how, url = conn.execute("SELECT how, url FROM ad_spend").fetchone()
        self.assertEqual(how, "name hobhouse wera")
        self.assertIn("region=GB", url)
        s = ad_spend.summary(conn, "uk", "4407")
        self.assertTrue(s["by_name"])
        self.assertIn("matched by name only", ad_spend.lines(s)[0])
        self.assertEqual(s["total"], "1,200 GBP")
        from src import politicians
        self.assertIn("matched by name only", politicians._ad_spend_card({"ad_spend": s}))


class FecTests(unittest.TestCase):
    BY_PURPOSE = {"results": [{"purpose": "ADMINISTRATIVE", "total": 8719130.15, "count": 297},
                              {"purpose": "ADVERTISING", "total": 33852473.1, "count": 55}]}

    def test_campaign_committees_only_principal_and_authorised(self):
        ccl = CCL + "S2TX00312|2024|2024|C00777777|N|J|3\n"            # joint fundraising: left out
        self.assertEqual(ad_spend.us_campaign_committees(LEGISLATORS, [ccl]), {"C00492785": "C001098"})
        self.assertEqual(ad_spend.advertising_of(self.BY_PURPOSE), (33852473, 55))
        self.assertEqual(ad_spend.advertising_of({"results": []}), (0, 0))

    def test_due_store_and_summary(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        cmtes = {"C00492785": "C001098"}
        self.assertEqual(ad_spend.fec_due(conn, cmtes, [2026, 2024], TODAY), [("C00492785", 2026), ("C00492785", 2024)])
        ad_spend.store_fec(conn, "us", "C001098", "C00492785", 2024, 33852473, 55, TODAY)
        ad_spend.store_fec(conn, "us", "C001098", "C00492785", 2026, 0, 0, TODAY)
        self.assertEqual(ad_spend.fec_due(conn, cmtes, [2026, 2024], TODAY), [])
        later = TODAY + datetime.timedelta(days=30)
        self.assertEqual(ad_spend.fec_due(conn, cmtes, [2026, 2024], later), [("C00492785", 2026)])   # closed cycle read once
        s = ad_spend.fec_summary(conn, "us", "C001098")
        self.assertEqual(s["total"], "$33,852,473")
        self.assertEqual([c[0] for c in s["cycles"]], ["2024"])
        self.assertIsNone(ad_spend.summary(conn, "us", "C001098"))          # the Google summary is its own
        lines = ad_spend.fec_lines(s)
        self.assertIn("$33,852,473 across 1 cycle(s)", lines[0])
        self.assertIn("fec.gov/data/committee/C00492785/?cycle=2024", lines[1])
        from src import politicians
        self.assertIn("Campaign advertising", politicians._fec_media_card({"fec_media": s}))

    def test_the_key_travels_as_a_header(self):
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import pull_ad_spend as tool
        calls = []

        class Client:
            def get_bytes(self, url, feed, slug, headers=None, **_kw):
                calls.append((url, headers))
                return json.dumps(FecTests.BY_PURPOSE).encode()
        conn = db.init_db(sqlite3.connect(":memory:"))
        gaps = tool.fec_media(conn, Client(), {"C00492785": "C001098"}, TODAY, key="SECRET")
        self.assertEqual(gaps, [])
        self.assertTrue(calls and all("SECRET" not in u and h == {"X-Api-Key": "SECRET"} for u, h in calls))
        self.assertIsNotNone(ad_spend.fec_summary(conn, "us", "C001098"))


if __name__ == "__main__":
    unittest.main()
