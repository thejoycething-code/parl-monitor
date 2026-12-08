"""Washington's House and Senate from TVW by name and day (src/tvw_video.py, src/file_clips.wa_floor), on
replies read 8 December 2026. The player's key is read from its bundle at run time: here a stand-in."""

import datetime
import json
import os
import unittest

from src import file_clips as fc
from src import tvw_video as tv

FX = os.path.join(os.path.dirname(__file__), "fixtures", "tvw_video")
DAY = datetime.date(2026, 3, 12)
TODAY = datetime.date(2026, 12, 8)
BUNDLE = 'x={scaledrone:{},embedderAuth:{vendorName:"embedder",vendorKey:"stand-in-key"},polynet:{}}'


def read(name):
    with open(os.path.join(FX, name), encoding="utf-8") as fh:
        return fh.read()


def get(url, data=None, headers=None):
    if url == tv.PLAYER_JS:
        return BUNDLE
    if url == tv.day_url(DAY):
        return read("wp-20260312.json")
    if url == tv.EVENT_API:
        assert headers["wsc-api-key"] == "stand-in-key" and "Referer" not in headers and "X-Referer" not in headers
        eid = json.loads(data)["eventID"]
        if os.path.exists(os.path.join(FX, "event-%s.json" % eid)):
            return read("event-%s.json" % eid)
        return json.dumps({"data": {"eventID": eid, "captionPath": None, "downloadLinks": None}})
    if url.endswith(".vtt"):
        ev = {json.loads(read(f))["data"]["captionPath"]: f for f in ("event-2026031164.json", "event-2026031163.json")}
        return read("cap-%s.vtt" % ev[url][6:16])
    raise OSError("404 " + url)


class Parsing(unittest.TestCase):
    def setUp(self):
        tv._AUTH.clear()

    def test_key_from_the_player(self):
        self.assertEqual("stand-in-key", tv.auth(BUNDLE)["wsc-api-key"])
        with self.assertRaises(ValueError):
            tv.auth("no key here")

    def test_floor_sessions_of_the_day(self):
        posts = json.loads(read("wp-20260312.json"))
        self.assertEqual(["2026031179", "2026031162", "2026031164"], [e for e, _d in tv.sessions(posts, "us-wa-house")])
        self.assertEqual(["2026031183", "2026031161", "2026031163"], [e for e, _d in tv.sessions(posts, "us-wa-sen")])

    def test_roll_call_is_no_handover(self):
        from src import es_youtube as yt
        words = [(n * 0.5, w) for n, w in enumerate("Representative Santos, how do you vote? Representative Santos. "
                                                     "Thank you, Mr. Speaker. I rise in support .".split())]
        mark = tv.marker("Representative")
        self.assertIsNone(mark(words, 0))
        self.assertTrue(mark(words, 6))
        self.assertEqual(1, len(yt.turns_en(words + [(20.0 + n, "words") for n in range(20)], "Sharon Santos",
                                            marker=mark)))

    def test_captions_spelling(self):
        got = tv.heard_as([(0.0, "Senator"), (0.5, "Hanson."), (1.0, "Hancock")], "Drew Hansen")
        self.assertEqual(["Senator", "hansen.", "Hancock"], [w for _t, w in got])


class Floor(unittest.TestCase):
    def setUp(self):
        tv._AUTH.clear()
        self.find = lambda cc, day, name: tv.find(cc, day, name, get=get)

    def test_house_member(self):
        req = fc.wa_floor({"text": "clip Ed Orcutt in the Washington House on 12 March"}, None, today=TODAY, src={},
                          find=self.find)
        self.assertEqual(("tvw", "us-wa-house"), (req["kind"], req["country"]))
        self.assertTrue(req["source"]["mp4"].startswith("https://m-download.invintus.com/9375922947/"))
        self.assertTrue(req["to_s"] - req["from_s"] > 60)
        self.assertIn("(2 turns: the longest)", req["found"])

    def test_senator_spelt_otherwise_in_the_captions(self):
        req = fc.wa_floor({"text": "clip Drew Hansen in the Washington Senate on 12 March"}, None, today=TODAY,
                          src={}, find=self.find)
        self.assertEqual("us-wa-sen", req["country"])
        self.assertTrue(150 < req["from_s"] < 160)

    def test_no_session(self):
        with self.assertRaises(ValueError) as e:
            fc.wa_floor({"text": "clip Ed Orcutt in the Washington House on 14 March"}, None, today=TODAY, src={},
                        find=lambda cc, day, name: {"sat": False, "turns": []})
        self.assertIn("no Washington House of Representatives floor session on 14 March", str(e.exception))

    def test_other_states_left_alone(self):
        self.assertIsNone(fc.wa_floor({"text": "clip Smith in the Oregon Senate on 12 March"}, None))


if __name__ == "__main__":
    unittest.main()
