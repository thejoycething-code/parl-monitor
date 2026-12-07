"""The Hungarian National Assembly's clip route (src/hu_video.py, file_clips.hu_floor), against the sitting of 2
December 2026: felicitas's speech list and the Hungarian captions of the Assembly's stream (trimmed to the
stretches around each handover)."""

import datetime
import json
import os
import shutil
import tempfile
import unittest

from src import file_clips as fc
from src import hu_video as hv

HERE = os.path.join(os.path.dirname(__file__), "fixtures", "hu_video")
DAY = datetime.date(2026, 12, 2)
VIDEO = "267XI0odFW0"
LISTED = [("VRtR9nrBsqc", "2026. december 9. - A Végrehajtási Visszaéléseket Feltáró Vizsgálóbizottság ülése"),
          ("tIhCo7HvAEs", "2026. december 7. - Az Országgyűlés ülésének élő közvetítése"),
          ("rUTT81aQ3-Q", "2026. december 2. - A Művelődési Bizottság ülése"),
          (VIDEO, "2026. december 2. - Az Országgyűlés ülésének élő közvetítése")]


def _speeches():
    with open(os.path.join(HERE, "speeches-2026-12-02.json"), "rb") as fh:
        return fh.read()


def _words():
    with open(os.path.join(HERE, "captions-%s.json" % VIDEO), encoding="utf-8") as fh:
        return [tuple(w) for w in json.load(fh)]


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.raw, hv.RAW = hv.RAW, os.path.join(self.tmp, "raw")

    def tearDown(self):
        hv.RAW = self.raw
        shutil.rmtree(self.tmp)

    def find(self, name, listed=LISTED):
        return hv.find(DAY, name, post=lambda q, p, b: _speeches(), list_fn=lambda: listed,
                       captions_fn=lambda v: _words() if v == VIDEO else [])


class Sitting(Base):
    def test_the_speeches_come_in_order_with_their_lengths(self):
        got = hv.day_speeches(DAY, lambda q, p, b: _speeches())
        self.assertEqual(116, len(got))
        self.assertEqual(("2", "Toroczkai László", 337), (got[1]["seq"], got[1]["name"], got[1]["secs"]))
        self.assertTrue(os.path.exists(os.path.join(hv.RAW, "2026-12-02", "speeches.json")))

    def test_the_chair_is_left_off_the_clock(self):
        clock = hv.clocked(hv.day_speeches(DAY, lambda q, p, b: _speeches()))
        self.assertEqual((36, "Toroczkai László"), (clock[0][0], clock[0][1]["name"]))
        self.assertNotIn("Dr. Hallerné Dr. Nagy Anikó", {s["name"] for _a, s in clock})
        self.assertEqual(5159, next(a for a, s in clock if s["seq"] == "20"))

    def test_handovers_are_heard_in_the_captions(self):
        hands = hv.handovers(_words())
        self.assertEqual(54, len(hands))
        self.assertTrue(any(abs(h - 5923) < 3 for h in hands))       # "... vezérszónokának. Parancsoljon."

    def test_the_plenary_stream_is_found_by_its_hungarian_date(self):
        self.assertEqual([(VIDEO, LISTED[3][1])], hv.plenary_videos(DAY, lambda: LISTED))
        self.assertEqual("2026. december 2.", hv.date_title(DAY))


class Align(Base):
    def test_every_speech_lands_on_its_own_handover(self):
        clock = hv.clocked(hv.day_speeches(DAY, lambda q, p, b: _speeches()))
        placed = hv.align(clock, hv.handovers(_words()))
        self.assertEqual(51, len(placed))
        at = {clock[k][1]["seq"]: round(t) for k, t in placed.items()}
        # checked by ear against the captions' names: Toroczkai, Rétvári, Rápli, Szűcs, Simon
        self.assertEqual(792, at["2"])
        self.assertEqual(5923, at["20"])
        self.assertEqual(10931, at["54"])       # after a 42 s jump the speech lengths don't account for
        self.assertEqual(11414, at["56"])
        self.assertEqual(25008, at["112"])
        offsets = [t - clock[k][0] for k, t in sorted(placed.items())]
        self.assertTrue(all(b >= a - 5 for a, b in zip(offsets, offsets[1:])))     # the drift only grows

    def test_the_longest_speech_is_cut_for_its_own_length(self):
        got = self.find("Bence Rétvári")
        self.assertEqual(8, len(got))
        top = got[0]
        self.assertEqual((VIDEO, "20", 915), (top["video"], top["seq"], top["secs"]))
        self.assertAlmostEqual(5924.0, top["from"], delta=2)
        self.assertAlmostEqual(top["from"] + 915, top["to"])

    def test_a_speech_whose_handover_was_not_heard_takes_its_neighbours_offset(self):
        got = self.find("Gurzó Mária")
        self.assertEqual(1, len(got))
        self.assertFalse(got[0]["heard"])
        self.assertAlmostEqual(11414 - 10598 + 10648 + 1, got[0]["from"], delta=2)

    def test_no_stream_that_day_finds_nothing(self):
        self.assertEqual([], self.find("Rétvári Bence", listed=LISTED[:2]))
        self.assertEqual([], self.find("Nobody Here"))


class Speaker(Base):
    def test_the_speech_names_its_party(self):
        reply = json.dumps({"metadata": {"fields": [{"name": "felszolalo"}, {"name": "felszolalasSzovege"}]},
                            "rows": [["Rétvári Bence (KDNP)", "<p>Köszönöm szépen a szót.</p>"]]}).encode()
        self.assertEqual(("Rétvári Bence", "KDNP"),
                         hv.speaker("5af60b12", DAY, post=lambda q, p, b: reply, sleep=lambda s: None))


class Request(Base):
    def floor(self, text, **kw):
        found = lambda day, name: self.find(name)
        return fc.hu_floor({"text": text}, None, today=datetime.date(2026, 12, 5), src={"hu": {"credit": "Video: Országgyűlés"}},
                           find=kw.get("find", found), speaker=lambda i, d: ("Rétvári Bence", "KDNP"))

    def test_a_member_by_name_and_day(self):
        req = self.floor("<@U0CLE85KQEQ> clip Rétvári Bence in the Hungarian Parliament on 2 December")
        self.assertEqual(("es-youtube", "hu", VIDEO), (req["kind"], req["country"], req["video"]))
        self.assertEqual(("Rétvári Bence", "KDNP"), (req["name"], req["member"]["party"]))
        self.assertAlmostEqual(5924.0, req["from_s"], delta=2)
        self.assertEqual("2026-12-02", req["date"])
        self.assertIn("vezérszónoki felszólalás", req["found"])
        self.assertIn("the longest", req["found"])

    def test_not_about_hungary_is_left_to_others(self):
        self.assertIsNone(self.floor("clip Wouter Vermeersch in the Belgian Chamber on 3 December"))
        self.assertIsNone(self.floor("clip Hungary at the UN Security Council on 2 December"))

    def test_nobody_found_says_so(self):
        with self.assertRaises(ValueError) as e:
            self.floor("clip Nobody Here in the Hungarian Parliament on 2 December", find=lambda d, n: [])
        self.assertIn("Send the video file", str(e.exception))

    def test_a_range_asks_for_the_day(self):
        with self.assertRaises(ValueError):
            self.floor("clip Rétvári Bence in the Hungarian Parliament this week")

    def test_it_is_tried_before_the_un_and_ebs(self):
        order = list(fc.FETCHERS)
        self.assertLess(order.index("hu_floor"), order.index("un_floor"))
        self.assertLess(order.index("hu_floor"), order.index("ebs_floor"))


if __name__ == "__main__":
    unittest.main()
