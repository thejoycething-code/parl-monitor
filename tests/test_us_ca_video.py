"""The California Senate's and Assembly's floor sessions by name (src/us_ca_video.py, file_clips.us_ca_floor).
The fixtures are stretches of the houses' own CART captions for 28 August 2026, read on 6 December 2026."""

import datetime
import os
import shutil
import tempfile
import unittest

from src import file_clips as fc
from src import us_ca_video as cv

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "us-ca")
DAY = datetime.date(2026, 8, 28)


def vtt(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as fh:
        return fh.read()


class Captions(unittest.TestCase):
    def test_the_chairs_recognitions(self):
        heard = [" ".join(h) for _i, h, _c in cv.recognitions(cv.words(vtt("asm-20260828.vtt")))]
        self.assertIn("PELLERIN", heard)
        self.assertIn("DIMAIO", heard)
        sen = [" ".join(h) for _i, h, _c in cv.recognitions(cv.words(vtt("sen-20260828.vtt")))]
        self.assertIn("LAIRD", sen)

    def test_a_turn_runs_to_the_next_member(self):
        ws = cv.words(vtt("asm-20260828.vtt"))
        (a, b), = cv.turns(ws, "Gail Pellerin")
        said = " ".join(w for t, w in ws if a + cv.LAG <= t <= b + cv.LAG - 1.5)   # in the captions' own time
        self.assertIn("THANK YOU, SPEAKER AND COLLEAGUES, I RISE TO PRESENT SB 259", said)
        self.assertIn("I RESPECTFULLY ASK FOR YOUR VOTE", said)
        self.assertNotIn("DIMAIO", said)

    def test_the_captioners_spelling(self):
        ws = cv.words(vtt("asm-20260828.vtt"))
        self.assertEqual(1, len(cv.turns(ws, "Carl DeMaio")))
        self.assertEqual([], cv.turns(ws, "Mike Fong"))

    def test_senate_recognition_without_the_words(self):
        ws = cv.words(vtt("sen-20260828.vtt"))
        got = cv.turns(ws, "John Laird")
        self.assertEqual(2, len(got))
        self.assertTrue(3240 < got[0][0] < 3246)   # 'Thank you, Mr. President' heard at 3245.7 s


class Request(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.raw, cv.RAW = cv.RAW, self.tmp

    def tearDown(self):
        cv.RAW = self.raw
        shutil.rmtree(self.tmp)

    def test_found_and_archived(self):
        calls = []

        def get(url):
            calls.append(url)
            return vtt("asm-20260828.vtt").encode()
        got = cv.find("us-ca-asm", DAY, "Gail Pellerin", get=get)
        self.assertEqual(["https://vod.assembly.ca.gov/videos/2026/20260828_Floor.vtt"], calls)
        self.assertEqual("https://vod.assembly.ca.gov/videos/2026/20260828_Floor.mp4", got["mp4"])
        cv.find("us-ca-asm", DAY, "Gail Pellerin", get=get)
        self.assertEqual(1, len(calls))
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "2026-08-28", "us-ca-asm.vtt")))

    def test_no_session_that_day(self):
        def get(url):
            raise OSError("302")
        self.assertFalse(cv.find("us-ca-sen", datetime.date(2026, 8, 31), "John Laird", get=get)["sat"])

    def test_the_request(self):
        text = "clip John Laird in the California Senate on 28 August"
        self.assertEqual("us-ca-sen", fc.named_country(text))
        req = fc.us_ca_floor({"text": text}, None, today=datetime.date(2026, 12, 6),
                             find=lambda cc, d, n: cv.find(cc, d, n, get=lambda u: vtt("sen-20260828.vtt").encode()))
        self.assertEqual(("us-ca-floor", "us-ca-sen"), (req["kind"], req["country"]))
        self.assertEqual("https://vod.senate.ca.gov/videos/2026/20260828_Floor.mp4", req["source"]["mp4"])
        self.assertLess(req["from_s"], req["to_s"])
        self.assertIn("John Laird in the California Senate's floor session, 28 August 2026", req["found"])
        with self.assertRaises(ValueError):
            fc.us_ca_floor({"text": "clip Mike Fong in the California Assembly on 28 August"}, None,
                           today=datetime.date(2026, 12, 6),
                           find=lambda cc, d, n: cv.find(cc, d, n, get=lambda u: vtt("asm-20260828.vtt").encode()))
        self.assertIsNone(fc.us_ca_floor({"text": "clip Ted Cruz in the Texas Senate on 2 May"}, None))


if __name__ == "__main__":
    unittest.main()
