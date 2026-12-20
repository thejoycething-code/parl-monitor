"""Tasmania's sitting video for clips (src/au_tas_video.py, file_clips.tas_floor), 20 December 2026."""

import datetime
import unittest

from src import au_tas_video as tv
from src import file_clips as fc
from src import heard

DAY = datetime.date(2026, 11, 26)
TODAY = datetime.date(2026, 12, 20)
HA1 = "https://media.parliament.tas.gov.au/havod/2026/26112026/26-11-2026-HA-P1.mp4"
HA2 = "https://media.parliament.tas.gov.au/havod/2026/26112026/26-11-2026-HA-P2.mp4"
ON_HOST = {HA1, HA2, "https://media.parliament.tas.gov.au/lcvod/2026/26112026/26-11-2026-LC-P1.mp4"}


def exists(url):
    return url in ON_HOST


def said(text, start=0.0, step=0.5):
    return [(start + n * step, w) for n, w in enumerate(text.split())]


PART1 = said("Order. Question time. I call the Leader of the Opposition. Mr Winter. Thank you, Speaker. My question "
             "is to the Premier about the stadium and its cost to every family in this state today.", step=1.0)
PART2 = said("Thank you. I call the member for Clark, Ms Haddad. Thank you, Speaker. " + "the bill matters to "
             "families " * 20 + "Order. I call the member for Bass, Mrs Archer. Thank you.", start=100.0, step=1.0)


class FilesTests(unittest.TestCase):
    def test_names_each_houses_parts(self):
        self.assertEqual(HA1, tv.mp4("ha", DAY, 1))
        self.assertEqual("https://media.parliament.tas.gov.au/lcvod/2026/05032026/05-03-2026-LC-P2.mp4",
                         tv.mp4("lc", datetime.date(2026, 3, 5), 2))

    def test_a_sitting_is_its_parts_until_one_is_missing(self):
        self.assertEqual([HA1, HA2], tv.sitting("ha", DAY, exists=exists))
        self.assertEqual(1, len(tv.sitting("lc", DAY, exists=exists)))
        self.assertEqual([], tv.sitting("ha", datetime.date(2026, 11, 27), exists=exists))


class FloorTests(unittest.TestCase):
    TEXT = "clip Ella Haddad in the Tasmanian House of Assembly on 26 November"

    def test_every_part_queued_at_once(self):
        asked = []

        def ask(key, source, label, tag=None, seconds=None):
            asked.append((key, source["url"]))
            raise heard.Queued("Queued: %s" % label)
        with self.assertRaises(heard.Queued):
            fc.tas_floor({"text": self.TEXT}, None, today=TODAY, exists=exists, heard_words=lambda k: None, ask=ask)
        self.assertEqual([("au-tas-ha-2026-11-26", HA1), ("au-tas-ha-2026-11-26-2", HA2)], asked)

    def test_found_by_the_chairs_call_once_heard(self):
        words = {"au-tas-ha-2026-11-26": PART1, "au-tas-ha-2026-11-26-2": PART2}
        req = fc.tas_floor({"text": self.TEXT}, None, today=TODAY, exists=exists, heard_words=words.get)
        self.assertEqual(("isilive", "au-tas", HA2), (req["kind"], req["country"], req["source"]["mp4"]))
        self.assertTrue(108 < req["from_s"] < 115 and req["to_s"] > req["from_s"] + 30)
        self.assertIn("sitting's part 2", req["found"])
        self.assertIn("misrepresents", req["found"])          # the Clerk's privilege warning travels with it
        self.assertEqual("playback", req["settings"]["edits"])

    def test_the_council_when_asked(self):
        asked = []

        def ask(key, source, label, tag=None, seconds=None):
            asked.append(key)
            raise heard.Queued("Queued")
        with self.assertRaises(heard.Queued):
            fc.tas_floor({"text": "clip Ruth Forrest in the Tasmanian Legislative Council on 26 November"}, None,
                         today=TODAY, exists=exists, heard_words=lambda k: None, ask=ask)
        self.assertEqual(["au-tas-lc-2026-11-26"], asked)

    def test_no_video_that_day(self):
        with self.assertRaises(ValueError) as e:
            fc.tas_floor({"text": "clip Ella Haddad in the Tasmanian House of Assembly on 27 November"}, None,
                         today=TODAY, exists=exists, heard_words=lambda k: None)
        self.assertIn("no video for 27 November", str(e.exception))

    def test_not_about_tasmania(self):
        self.assertIsNone(fc.tas_floor({"text": "clip Smith in the South Australian House of Assembly on 5 May"}, None))
        self.assertEqual("au-tas", fc.named_country(self.TEXT))


if __name__ == "__main__":
    unittest.main()
