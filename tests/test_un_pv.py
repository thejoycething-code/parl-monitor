"""Who spoke for whom at a UN meeting, from its verbatim record (src/un_pv.py), and a person the chair calls
only by country found through it (src/un_webtv.speeches, src/file_clips.un_floor). The record of S/PV.10280
(30 November 2026) as pypdf reads it, 7 December 2026."""

import datetime
import os
import sqlite3
import unittest

from src import file_clips as fc
from src import un_pv as pv
from src import un_webtv as un

FX = os.path.join(os.path.dirname(__file__), "fixtures", "un_pv")
with open(os.path.join(FX, "S-PV.10280.txt"), encoding="utf-8") as fh:
    RECORD = fh.read()
DAY = datetime.date(2026, 11, 30)
SCHEDULE = '<a href="/en/asset/k1y/k1yabc123"><h4>Peace and security in Africa - Security Council, 10280th meeting</h4></a>'
PAGE = """<title>Peace and security in Africa - Security Council, 10280th meeting | UN Web TV</title>
  const kentryID = '1_yabc123';"""


def said(text, t0=0.0, step=0.5):
    return [(t0 + k * step, w) for k, w in enumerate(text.split())]


WORDS = said("I now give the floor to the representative of China. " + "China welcomes the resolution today " * 40
             + "I now give the floor to the representative of the Russian Federation. " + "we abstained " * 30)


def get(url):
    return SCHEDULE if "/schedule/" in url else PAGE


class Record(unittest.TestCase):
    def test_speakers_in_order(self):
        got = pv.speakers(RECORD)
        self.assertEqual(("Ms. Foster", "United Kingdom"), got[0])
        self.assertIn(("Mr. Fu Cong", "China"), got)
        self.assertIn(("Ms. Evstigneeva", "Russian Federation"), got)

    def test_person_and_country(self):
        self.assertEqual("China", pv.country_of(RECORD, "Fu Cong"))
        self.assertEqual("United States of America", pv.country_of(RECORD, "Tammy Bruce"))
        self.assertIsNone(pv.country_of(RECORD, "Nobody Known"))
        self.assertEqual({"name": "Fu Cong", "title": "Representative, China"}, pv.person_for(RECORD, "China"))
        self.assertEqual("Bruce", pv.person_for(RECORD, "the United States")["name"])

    def test_symbols(self):
        self.assertEqual("S/PV.10280", pv.symbol("sc", "Peace and security in Africa - Security Council, 10280th "
                                                       "meeting", DAY))
        self.assertEqual("A/81/PV.46", pv.symbol("ga", "General Assembly: 46th plenary meeting, 81st session", DAY))
        self.assertEqual(80, pv.ga_session(datetime.date(2026, 8, 31)))
        self.assertIsNone(pv.symbol("hrc", "Human Rights Council, 61st session", DAY))


class ByPerson(unittest.TestCase):
    def test_person_called_by_country(self):
        asked = []
        got = un.speeches("sc", DAY, "Fu Cong", "/tmp", "ffmpeg", get=get, words_fn=lambda *a, **k: WORDS,
                          record=lambda sym: asked.append(sym) or RECORD)
        self.assertEqual(["S/PV.10280"], asked)
        self.assertEqual("China", got[0]["country"])
        self.assertTrue(got[0]["at"] < 10 and got[0]["end"] > 60)

    def test_request_names_both(self):
        turn = {"asset": "https://webtv.un.org/en/asset/k1y/k1yabc123", "entry": "1_yabc123", "title": "Peace and "
                "security in Africa", "at": 5.0, "end": 120.0, "country": "China"}
        req = fc.un_floor({"text": "clip Fu Cong at the Security Council on 30 November"}, sqlite3.connect(":memory:"),
                          today=datetime.date(2026, 12, 8), ffmpeg="ffmpeg", speeches=lambda *a: [turn],
                          speaker=lambda *a: self.fail("asked for the person by country"))
        self.assertEqual("Representative, China", req["member"]["title"])
        self.assertIn("Fu Cong (China) at the Security Council", req["found"])

    def test_country_gives_its_speaker(self):
        got = un.speaker_for("China", "sc", DAY, "Peace and security in Africa - Security Council, 10280th meeting",
                             record=lambda sym: RECORD)
        self.assertEqual("Fu Cong", got["name"])
        self.assertTrue(got["link"].startswith("https://docs.un.org/en/S/PV.10280"))


if __name__ == "__main__":
    unittest.main()
