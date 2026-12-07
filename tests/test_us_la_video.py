"""Louisiana's House and Senate floor sessions by name and day (src/us_la_video.py), from the chambers' own
month pages (fixtures trimmed from the May 2026 pages, fetched 7 December 2026)."""

import datetime
import os
import unittest

from src import file_clips as fc
from src import heard
from src import us_la_video as la

HERE = os.path.join(os.path.dirname(__file__), "fixtures", "us_la")


def page(name):
    with open(os.path.join(HERE, name), "rb") as fh:
        return fh.read()


def get(url):
    if url == "https://house.louisiana.gov/H_Video/2026/May2026.aspx":
        return page("house-May2026.html")
    if url == "https://senate.la.gov/s_video/2026/may.aspx":
        return page("senate-may2026.html")
    raise AssertionError(url)


def said(text, at=0.0, step=0.5):
    return [(at + n * step, w) for n, w in enumerate(text.split())]


# the Senate's 28 May in two parts: the chair recognises Senator Fesi in the second
PART1 = said("the senate will come to order the chair recognizes senator mizell thank you mr president "
             + "members this bill is about roads " * 20 + "the chair recognizes senator hodges")
PART2 = said("the chair recognizes senator fesi thank you mr president " + "this amendment protects families " * 30
             + "the chair recognizes senator price", at=100.0)


class MonthPageTests(unittest.TestCase):

    def test_house_floor_is_the_chamber_row(self):
        p = page("house-May2026.html").decode()
        self.assertEqual(["house/2026/May/0505_26_26RS"], la.floor("us-la-house", p, datetime.date(2026, 5, 5)))
        self.assertEqual([], la.floor("us-la-house", p, datetime.date(2026, 5, 6)))     # committee rooms only

    def test_senate_floor_in_parts(self):
        p = page("senate-may2026.html").decode()
        self.assertEqual(["senate/2026/05/0528_26_26RS", "senate/2026/05/0528_26_26RS2"],
                         la.floor("us-la-sen", p, datetime.date(2026, 5, 28)))

    def test_urls(self):
        self.assertEqual("https://house.louisiana.gov/H_Video/2026/Sep2026.aspx",
                         la.month_page("us-la-house", datetime.date(2026, 9, 3)))
        self.assertEqual("https://house.louisiana.gov/VOD/house/2026/may/0505_26_26rs.mp4",
                         la.mp4("us-la-house", "house/2026/May/0505_26_26RS"))
        self.assertEqual("https://senate.la.gov/VOD/senate/2026/05/0528_26_26rs2.mp4",
                         la.sitting("us-la-sen", datetime.date(2026, 5, 28), get=get)[1])


class FloorTests(unittest.TestCase):
    TEXT = "clip Beth Mizell in the Louisiana Senate on 28 May"

    def test_every_part_queued_at_once(self):
        asked = []

        def ask(key, source, label, tag=None, seconds=None):
            asked.append((key, source["url"]))
            raise heard.Queued("Queued: %s" % label)
        with self.assertRaises(heard.Queued):
            fc.us_la_floor({"text": self.TEXT}, None, today=datetime.date(2026, 12, 7), get=get,
                           heard_words=lambda k: None, ask=ask)
        self.assertEqual([("us-la-sen-2026-05-28", "https://senate.la.gov/VOD/senate/2026/05/0528_26_26rs.mp4"),
                          ("us-la-sen-2026-05-28-2", "https://senate.la.gov/VOD/senate/2026/05/0528_26_26rs2.mp4")],
                         asked)

    def test_found_in_its_part_once_heard(self):
        words = {"us-la-sen-2026-05-28": PART1, "us-la-sen-2026-05-28-2": PART2}
        req = fc.us_la_floor({"text": "clip Patrick Fesi in the Louisiana Senate on 28 May"}, None,
                             today=datetime.date(2026, 12, 7), get=get, heard_words=words.get)
        self.assertEqual(("isilive", "us-la-sen"), (req["kind"], req["country"]))
        self.assertTrue(req["source"]["mp4"].endswith("0528_26_26rs2.mp4"))
        self.assertTrue(100 < req["from_s"] < 110 and req["to_s"] > req["from_s"] + 30)
        self.assertIn("session's part 2", req["found"])

    def test_no_floor_that_day(self):
        with self.assertRaises(ValueError) as e:
            fc.us_la_floor({"text": "clip Beth Mizell in the Louisiana Senate on 3 May"}, None,
                           today=datetime.date(2026, 12, 7), get=get, heard_words=lambda k: None)
        self.assertIn("no floor session on 3 May", str(e.exception))

    def test_not_about_louisiana(self):
        self.assertIsNone(fc.us_la_floor({"text": "clip Smith in the Texas Senate on 28 May"}, None))


if __name__ == "__main__":
    unittest.main()
