"""Australia's petitions from the Hansard (src/au_petitions.py,
tools/au_petitions.py), their edition block (tools/au_monitor.py) and the
shared petitions page (src/country_pages.py). No network: the official
Hansard XML OpenAustralia mirrors, trimmed to the PETITIONS debates of the
House on 12 October 2026 (four petitions, four ministerial responses) and
the Senate on 15 October 2026 (two lodged, two tabled by leave)."""

import datetime
import gzip
import importlib.util
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
FIX = os.path.join(ROOT, "tests", "fixtures", "au")

from src import au_petitions as A  # noqa: E402
from src import country_pages, db, petitions  # noqa: E402
from src.http import FetchError  # noqa: E402


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


aup = _load("au_petitions")
aum = _load("au_monitor")


def fixture(name):
    with gzip.open(os.path.join(FIX, name), "rb") as fh:
        return fh.read()


HOUSE = fixture("origxml_house_2026-10-12.xml.gz")
SENATE = fixture("origxml_senate_2026-10-15.xml.gz")
LISTING = ('<a href="{0}.xml">{0}.xml</a>          {1}  553K\n')


class FakeClient:
    """Listings and origxml by URL; records what was fetched."""

    def __init__(self, days):
        self.days = days            # {(folder, date): bytes}
        self.fetched = []

    def get_text(self, url, feed, slug, archive=True, **kw):
        folder = "representatives" if "representatives_debates" in url else "senate"
        rows = "".join(LISTING.format(d, "2026-10-16 09:05") for (f, d) in self.days if f == folder)
        rows = rows or LISTING.format("2024-01-01", "2024-01-02 09:05")   # before the Parliament
        return "<pre>" + rows + "</pre>"

    def get_bytes(self, url, feed, slug, archive=True, **kw):
        self.fetched.append(url)
        for (folder, date), raw in self.days.items():
            if url == A.ORIGXML.format(folder, date):
                if raw is None:
                    raise FetchError("404", feed, slug, 1, None)
                return raw
        raise FetchError("unexpected " + url, feed, slug, 1, None)


def store():
    return db.init_db(sqlite3.connect(":memory:"))


class ParseTests(unittest.TestCase):
    def test_house_petitions_carry_number_count_words_and_link(self):
        got = A.parse(HOUSE, "house", "2026-10-12")
        ids = [p["item_id"] for p in got["petitions"]]
        self.assertEqual(ids, ["hr:EN10010", "hr:EN10375", "hr:EN10389", "hr:EN9243"])
        by = {p["item_id"]: p for p in got["petitions"]}
        self.assertEqual(by["hr:EN10010"]["signatures"], 4)          # "from four citizens"
        self.assertEqual(by["hr:EN10389"]["signatures"], 1064)       # "from 1,064 citizens"
        p = by["hr:EN10375"]
        self.assertTrue(p["title"].startswith("We therefore ask the House to call upon"))
        self.assertEqual(p["url"], "https://www.aph.gov.au/e-petitions/petition/EN10375")
        self.assertEqual(p["opened"], "2026-10-12")
        self.assertIsNone(p["closes"])
        self.assertEqual(p["body"], "House of Representatives")
        self.assertEqual(p["author"], "Standing Committee on Petitions")
        # A stub request runs on into its list.
        self.assertTrue(by["hr:EN9243"]["title"].startswith("We therefore ask the House to : 1."))
        for p in got["petitions"]:
            self.assertNotIn("Principal Petitioner", p["text"] or "")

    def test_house_petitions_titled_by_subject_take_their_number_from_the_count_line(self):
        got = A.parse(fixture("origxml_house_2026-08-17.xml.gz"), "house", "2026-08-17")
        by = {p["item_id"]: p for p in got["petitions"]}
        self.assertEqual(sorted(by), ["hr:EN7946", "hr:EN7947"])
        self.assertTrue(by["hr:EN7946"]["title"].startswith("Nuclear Energy: We therefore ask the House to"))
        self.assertEqual(by["hr:EN7947"]["signatures"], 2)
        self.assertEqual(by["hr:EN7946"]["url"], "https://www.aph.gov.au/e-petitions/petition/EN7946")

    def test_house_responses_name_the_minister_and_the_petitions_they_cite(self):
        got = A.parse(HOUSE, "house", "2026-10-12")
        subjects = [(r["subject"], r["cites"]) for r in got["responses"]]
        self.assertIn(("Migration", ["EN10015"]), subjects)
        mig = [r for r in got["responses"] if r["subject"] == "Migration"][0]
        self.assertEqual(mig["minister"], "Assistant Minister for Immigration, Mr Thistlethwaite")
        self.assertTrue(mig["excerpt"].startswith("Thank you for your correspondence"))
        self.assertLessEqual(len(mig["excerpt"]), A.RESPONSE_EXCERPT)
        self.assertFalse(any(r["excerpt"].startswith("Dear") for r in got["responses"]))

    def test_senate_lodged_and_tabled_petitions_are_kept_apart(self):
        got = A.parse(SENATE, "senate", "2026-10-15")
        by = {p["item_id"]: p for p in got["petitions"]}
        self.assertEqual(len(by), 4)
        inn = by["sen:2026-10-15-innaloo-post-office"]
        self.assertEqual((inn["signatures"], inn["author"]), (454, "Senator Dean Smith"))
        self.assertTrue(inn["status"].startswith("lodged with the Clerk"))
        self.assertIn("sen:2026-10-15-rubicon-battery-energy-storage-system", by)
        tabled = by["sen:2026-10-15-rubicon-battery-energy-storage-system-tabled"]
        self.assertEqual(tabled["author"], "Senator Bridget McKenzie")
        self.assertIn("non-conforming", tabled["status"])
        self.assertEqual(by["sen:2026-10-15-children-s-ground-tabled"]["signatures"], 10500)
        self.assertEqual(tabled["url"], "https://www.openaustralia.org.au/senate/?d=2026-10-15")

    def test_an_empty_body_is_a_gap_never_no_petitions(self):
        with self.assertRaises(ValueError):
            A.parse(b"", "house", "2026-10-13")

    def test_counts(self):
        self.assertEqual(A.count("from one citizen (Petition No. EN1)"), 1)
        self.assertEqual(A.count("by Senator X (from 1,969 citizens)."), 1969)
        self.assertEqual(A.count("from 454 petitioners"), 454)
        self.assertEqual(A.count("a petition with more than 10,500 signatures demanding"), 10500)
        self.assertIsNone(A.count("I table a petition"))

    def test_has_petitions_reads_the_scraped_headings(self):
        with open(os.path.join(FIX, "senate_debates_2026-09-10.xml"), "rb") as fh:
            self.assertFalse(A.has_petitions(fh.read()))
        self.assertTrue(A.has_petitions(b"<publicwhip><major-heading>PETITIONS </major-heading></publicwhip>"))
        self.assertTrue(A.has_petitions(None))          # nothing archived: read the day


class PullTests(unittest.TestCase):
    TODAY = "2026-10-20"

    def pull(self, conn, client, raw_dir=None):
        return aup.pull(conn, client, self.TODAY, raw_dir=raw_dir, log=lambda *a: None)

    def test_reads_each_day_once_into_the_shared_shape(self):
        conn = store()
        client = FakeClient({("representatives", "2026-10-12"): HOUSE, ("senate", "2026-10-15"): SENATE})
        s = self.pull(conn, client)
        self.assertEqual((s["days"], s["petitions"], s["responses"], s["gaps"]), (2, 8, 4, 0))
        n = conn.execute("SELECT COUNT(*) FROM country_petitions WHERE cc='au'").fetchone()[0]
        self.assertEqual(n, 8)
        areas = conn.execute("SELECT areas, kind FROM country_petitions WHERE item_id='hr:EN10375'").fetchone()
        self.assertIn(7, petitions.loads(areas[0]))        # freedom of expression
        self.assertEqual(areas[1], "petition")
        runs = conn.execute("SELECT source, listed FROM country_petition_runs WHERE cc='au' "
                            "ORDER BY source").fetchall()
        self.assertEqual(runs, [("hr", 4), ("sen", 4)])
        # A second run reads nothing new.
        s = self.pull(conn, client)
        self.assertEqual(s["days"], 0)
        self.assertEqual(len(client.fetched), 2)

    def test_a_day_archived_today_without_petitions_costs_no_fetch(self):
        conn = store()
        with tempfile.TemporaryDirectory() as raw_dir:
            os.makedirs(os.path.join(raw_dir, self.TODAY))
            with open(os.path.join(FIX, "senate_debates_2026-09-10.xml"), "rb") as fh:
                scraped = fh.read()
            with gzip.open(os.path.join(raw_dir, self.TODAY, "au-rollcalls_senate-2026-09-10.json.gz"), "wb") as fh:
                fh.write(scraped)
            client = FakeClient({("senate", "2026-09-10"): None})
            s = self.pull(conn, client, raw_dir)
        self.assertEqual((s["days"], s["skipped"], s["gaps"]), (1, 1, 0))
        self.assertEqual(client.fetched, [])

    def test_a_refused_day_is_a_gap_and_is_read_again(self):
        conn = store()
        client = FakeClient({("senate", "2026-10-15"): None})
        s = self.pull(conn, client)
        self.assertEqual((s["days"], s["gaps"]), (0, 1))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM au_petition_days").fetchone()[0], 0)

    def test_a_cited_response_marks_its_petition(self):
        conn = store()
        petitions.store(conn, "au", [petitions.entry("hr", "EN10015", "Parent visas", opened="2026-08-17",
                                                     status="presented to the House 2026-08-17")],
                        self.TODAY)
        self.pull(conn, FakeClient({("representatives", "2026-10-12"): HOUSE}))
        status = conn.execute("SELECT status FROM country_petitions WHERE item_id='hr:EN10015'").fetchone()[0]
        self.assertEqual(status, "presented to the House 2026-08-17; ministerial response presented "
                                 "2026-10-12 (Assistant Minister for Immigration, Mr Thistlethwaite)")

    def test_the_page_lists_them_and_says_what_is_not_collected(self):
        conn = store()
        self.pull(conn, FakeClient({("representatives", "2026-10-12"): HOUSE, ("senate", "2026-10-15"): SENATE}))
        rows, read = country_pages.petition_rows(conn, "au", datetime.date(2026, 10, 20))
        self.assertEqual(read, ["au"])
        ids = {r["id"] for r in rows}
        self.assertIn("hr:EN10375", ids)
        where = {r["where"] for r in rows}
        self.assertIn("House of Representatives: petitions presented (Hansard)", where)
        md = country_pages.petitions_page("au", rows, {})
        self.assertIn("aph.gov.au, which refuses our collectors", md)
        self.assertIn("Not collected: petitions still open for signature", md)

    def test_older_than_the_window_leaves_the_page_and_is_not_read(self):
        conn = store()
        client = FakeClient({("representatives", "2026-10-12"): HOUSE})
        self.pull(conn, client)
        aup.pull(conn, client, "2027-06-01", log=lambda *a: None)
        rows, _ = country_pages.petition_rows(conn, "au", datetime.date(2027, 6, 1))
        self.assertEqual(rows, [])
        conn2 = store()
        s = aup.pull(conn2, FakeClient({("representatives", "2026-10-12"): HOUSE}), "2027-06-01",
                     log=lambda *a: None)
        self.assertEqual(s["days"], 0)


class EditionTests(unittest.TestCase):
    def test_the_block_lists_the_weeks_petitions_on_our_ground(self):
        conn = store()
        aup.pull(conn, FakeClient({("representatives", "2026-10-12"): HOUSE, ("senate", "2026-10-15"): SENATE}),
                 "2026-10-16", log=lambda *a: None)
        block = aum.render_petitions(conn, "2026-10-16", {7: "Free speech", 6: "Children"})
        self.assertTrue(block.startswith("## Petitions presented this week ("))
        self.assertIn("EN10375 [We therefore ask the House to call upon", block)
        self.assertIn("9 signatures; presented by the Standing Committee on Petitions", block)
        self.assertIn("aph.gov.au, which refuses our collectors", block)
        self.assertNotIn("EN10010", block)                     # not on our ground
        self.assertNotIn("—", block)

    def test_no_table_no_block(self):
        conn = sqlite3.connect(":memory:")
        self.assertIsNone(aum.render_petitions(conn, "2026-10-16", {}))


if __name__ == "__main__":
    unittest.main()
