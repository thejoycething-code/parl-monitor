"""The US House's and Australia's House of Representatives' same-day reads
for the debate-today feed (23 October 2026: Chris, 'source the data where we
are short'): src/us_live.py (the Clerk's House Floor Proceedings) and
src/au_live.py (the Votes and Proceedings proof, via HouseLive), through
src/country_live.py. No network: a fake client answers with trimmed real
files (tests/fixtures/live/)."""

import gzip
import json
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import au_live  # noqa: E402
from src import country_live as cl  # noqa: E402
from src import us_live  # noqa: E402
from src.http import FetchError  # noqa: E402

QUIET = lambda *a, **k: None  # noqa: E731
FIX = os.path.join(ROOT, "tests", "fixtures", "live")
US_DAY, AU_DAY = "2026-09-16", "2026-10-15"
US_URL = us_live.DAY_XML.format("20260916")
AU_URL = au_live.VP.format(AU_DAY)


def _fixture(name):
    with gzip.open(os.path.join(FIX, name), "rt", encoding="utf-8") as fh:
        return fh.read()


class FakeClient:
    def __init__(self, pages):
        self.pages, self.asked = pages, []

    def get_text(self, url, feed, slug, **k):
        self.asked.append(url)
        if url in self.pages:
            return self.pages[url]
        raise FetchError(url, feed, slug, 1, Exception("HTTP Error 404: Not Found"))


def store(path):
    conn = sqlite3.connect(path)
    conn.executescript("""
        CREATE TABLE us_members (bioguide TEXT, name TEXT, party TEXT, state TEXT, district TEXT,
                                 chamber TEXT);
        CREATE TABLE us_bills (bill_key TEXT, title TEXT, areas TEXT);
        CREATE TABLE au_members (person_id TEXT, name TEXT, party TEXT, house TEXT, current INTEGER);
        CREATE TABLE au_bills (bill_id TEXT, title TEXT, areas TEXT);
    """)
    conn.executemany("INSERT INTO us_members VALUES (?,?,?,?,?,?)", [
        ("L000597", "Laurel M. Lee", "R", "FL", "15", "house"),
        ("L000273", "Teresa Leger Fernandez", "D", "NM", "3", "house"),
        ("L000598", "Nick LaLota", "R", "NY", "1", "house"),
        ("L000599", "Michael Lawler", "R", "NY", "17", "house"),
        ("P000605", "Scott Perry", "R", "PA", "10", "house"),
        ("L000999", "Barbara Lee", "D", "CA", "12", "house")])
    conn.executemany("INSERT INTO us_bills VALUES (?,?,?)", [
        ("119/hr/7834", "Safe Cloud Storage Act", "[6, 7]"),
        ("119/hr/1342", "Stopping Political Discrimination in Disaster Assistance Act", "[]"),
        ("119/hr/5334", "Lindsey O. Graham Sanctioning Russia and Iran Act of 2026", "[11]")])
    conn.executemany("INSERT INTO au_members VALUES (?,?,?,?,?)", [
        ("10931", "Anika Wells", "ALP", "house", 1), ("1", "Zali Steggall", "IND", "house", 1),
        ("2", "Michael Ryan", "X", "house", 1), ("3", "Jane Ryan", "X", "house", 1),
        ("4", "Dan Tehan", "LIB", "house", 1)])
    conn.executemany("INSERT INTO au_bills VALUES (?,?,?)", [
        ("r7553", "Online Safety Amendment (Digital Duty of Care) Bill 2026", "[7]"),
        ("r7549", "Child Support and Family Assistance Legislation Amendment Bill 2026", "[]")])
    conn.commit()
    conn.close()


class UsLiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.tmp.name, "store.db")
        store(self.db)

    def tearDown(self):
        self.tmp.cleanup()

    def test_parse_day_groups_items_and_movers(self):
        date, congress, items = us_live.parse_day(_fixture("us-floor-20260916.xml.gz"))
        self.assertEqual((date, congress), (US_DAY, 119))
        by = {i["item"]: i for i in items}
        self.assertEqual(set(by), {"H.R. 7834", "H.R. 1342", "H.R. 5334"})
        self.assertTrue(all(i["debated"] for i in items))
        self.assertEqual([m[0] for m in by["H.R. 7834"]["movers"]], ["Rep. Lee (FL)"])
        self.assertEqual([m[0] for m in by["H.R. 5334"]["movers"]], ["Rep. McCaul"])
        # A demand for the yeas and nays is not a mover (Mr. Meeks on H.R. 5334).
        self.assertNotIn("Meeks", json.dumps(by["H.R. 5334"]["movers"]))
        self.assertIn("child sexual abuse material", us_live.printed_title(by["H.R. 7834"]))

    def test_bill_keys(self):
        self.assertEqual(us_live.bill_key(119, "H.R. 7834"), "119/hr/7834")
        self.assertEqual(us_live.bill_key(119, "H.J. Res. 213"), "119/hjres/213")
        self.assertEqual(us_live.bill_key(119, "S. 2403"), "119/s/2403")
        self.assertEqual(us_live.bill_key(119, "H. Res. 1530"), "119/hres/1530")
        self.assertIsNone(us_live.bill_key(119, "House Report 119-831"))

    def test_day_read_keeps_only_our_ground_and_resolves_uniquely(self):
        client = FakeClient({US_URL: _fixture("us-floor-20260916.xml.gz")})
        speeches, docs, gaps = cl.read_day("us", US_DAY, client, store=self.db, log=QUIET)
        self.assertEqual((docs, gaps), (1, []))
        self.assertEqual({s["debate_id"] for s in speeches}, {"house-floor/2026-09-16/119/hr/7834"})
        s = speeches[0]
        # 'Lee (FL)': two Lees in the House, the state settles it.
        self.assertEqual((s["speaker"], s["person_id"], s["role"]), ("Rep. Lee (FL)", "L000597", "moved"))
        self.assertIn(6, s["areas"])
        self.assertEqual(client.asked, [US_URL])

    def test_area_11_alone_is_not_our_ground(self):
        client = FakeClient({US_URL: _fixture("us-floor-20260916.xml.gz")})
        speeches, _d, _g = cl.read_day("us", US_DAY, client, store=self.db, log=QUIET)
        self.assertNotIn("H.R. 5334", json.dumps(speeches))

    def test_no_sitting_is_not_a_gap(self):
        speeches, docs, gaps = cl.read_day("us", "2026-09-30", FakeClient({}), store=self.db, log=QUIET)
        self.assertEqual((speeches, docs, gaps), ([], 0, []))

    def test_wrong_day_file_is_a_gap(self):
        client = FakeClient({us_live.DAY_XML.format("20260917"): _fixture("us-floor-20260916.xml.gz")})
        _s, _d, gaps = cl.read_day("us", "2026-09-17", client, store=self.db, log=QUIET)
        self.assertEqual(len(gaps), 1)

    def test_qualifies_reads_previous_weekday_without_a_live_read(self):
        self.assertIn("us", cl.QUALIFYING)
        self.assertEqual(cl.OWN_READERS["us"], "src.us_live")
        self.assertNotIn("us", cl.LIVE_READ)
        self.assertEqual(cl.read_date("us", "2026-10-26"), "2026-10-23")

    def test_feed_record(self):
        client = FakeClient({US_URL: _fixture("us-floor-20260916.xml.gz")})
        read = cl.day_read("us", US_DAY, client, store=self.db, key=1, log=QUIET)
        self.assertTrue(read["published"])
        rec = cl.feed_record("us", US_DAY, read, key=1)
        self.assertEqual(rec["date"], US_DAY)


class AuLiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.tmp.name, "store.db")
        store(self.db)

    def tearDown(self):
        self.tmp.cleanup()

    def test_parse_vp_resolves_text_references(self):
        date, proof, items = au_live.parse_vp(_fixture("au-vp-2026-10-15.html.gz"))
        self.assertEqual((date, proof), (AU_DAY, True))
        by = {i["number"]: i for i in items}
        self.assertIn("presented a Bill", by[5]["text"])            # given as '$1d'
        self.assertEqual(by[5]["bills"], ["r7553"])
        self.assertEqual([m[0] for m in by[7]["movers"]], ["Mr Tehan", "Dr M Ryan"])
        self.assertTrue(by[7]["debated"])
        self.assertFalse(au_live.taken(by[1]))                       # the meeting of the House

    def test_day_read_bill_areas_from_the_store(self):
        client = FakeClient({AU_URL: _fixture("au-vp-2026-10-15.html.gz")})
        speeches, docs, gaps = cl.read_day("au", AU_DAY, client, store=self.db, log=QUIET)
        self.assertEqual((docs, gaps), (1, []))
        online = [s for s in speeches if s["debate_id"] == "house-vp/2026-10-15/r7553"]
        self.assertEqual(len(online), 1)
        self.assertEqual((online[0]["speaker"], online[0]["person_id"]), ("Ms Wells", "10931"))
        self.assertEqual(online[0]["chamber"], "House")

    def test_initial_settles_a_shared_surname(self):
        conn = sqlite3.connect(self.db)
        names = au_live.Members(conn)
        self.assertEqual(names.resolve("Ryan", "M"), "2")
        self.assertIsNone(names.resolve("Ryan"))
        conn.close()

    def test_no_record_yet_is_not_a_gap(self):
        speeches, docs, gaps = cl.read_day("au", AU_DAY, FakeClient({AU_URL: "<html>Not found</html>"}),
                                           store=self.db, log=QUIET)
        self.assertEqual((speeches, docs, gaps), ([], 0, []))

    def test_qualifies_on_the_london_date(self):
        self.assertIn("au", cl.QUALIFYING)
        self.assertEqual(cl.OWN_READERS["au"], "src.au_live")
        self.assertEqual(cl.read_date("au", "2026-10-26"), "2026-10-26")
        self.assertNotIn("mx", cl.QUALIFYING)
        self.assertIn("mx", cl.NOT_QUALIFYING)



if __name__ == "__main__":
    unittest.main()
