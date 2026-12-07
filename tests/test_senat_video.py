"""The Sénat by name from videos.senat.fr (src/senat_video.py, src/file_clips.fr_sen_floor), on pages read
7 December 2026 (tests/fixtures/senat_video/)."""

import datetime
import os
import unittest

from src import file_clips as fc
from src import senat_video as sv

FX = os.path.join(os.path.dirname(__file__), "fixtures", "senat_video")


def read(name):
    with open(os.path.join(FX, name), encoding="utf-8") as fh:
        return fh.read()


ROOT = sv.BASE + "/Datas/senat/6017316_6b06e2dc9fb94/content/"
PAGES = {
    sv.BASE + "/senat_function.php": "parametric_all.json",
    sv.search_url("IACOVELLI Xavier", datetime.date(2026, 11, 25)): "search_iacovelli_2511.html",
    ROOT + "data.nvs": "data_6017316.nvs",
    ROOT + "finalplayer.nvs": "finalplayer_6017316.nvs",
}


def fake_get(url, data=None):
    if url not in PAGES:
        return "<h2>0 résultat</h2>"
    return read(PAGES[url])


class Parsing(unittest.TestCase):
    def test_the_tagged_question(self):
        mp4, ts = sv.turns(read("data_6017316.nvs"), read("finalplayer_6017316.nvs"), "Xavier Iacovelli")
        self.assertEqual(mp4, "https://videos.senat.fr/senat/2026/11/encoder1_20261125144518_1.mp4")
        self.assertEqual([(t[0], t[1]) for t in ts], [(1001.0, 1125.0)])
        self.assertEqual(ts[0][2], "IACOVELLI Xavier")

    def test_an_untagged_sitting_has_no_turns(self):
        _mp4, ts = sv.turns(read("data_6040743.nvs"), read("finalplayer_6040743.nvs"), "Xavier Iacovelli")
        self.assertEqual(ts, [])

    def test_search_links_and_names(self):
        self.assertEqual(sv.videos(read("search_iacovelli_2511.html")), [("6017316", "6b06e2dc9fb94")])
        self.assertEqual(sv.name_of("IACOVELLI Xavier"), "Xavier Iacovelli")
        self.assertEqual(sv.name_of("ABI-AAD Edmond"), "Edmond Abi-Aad")


class ByName(unittest.TestCase):
    def test_the_senators_turn(self):
        req = fc.fr_sen_floor({"text": "clip Xavier Iacovelli in the French Senate on 25 November 2026"}, None,
                              today=datetime.date(2026, 12, 7), src={}, get=fake_get)
        self.assertEqual(req["name"], "Xavier Iacovelli")
        self.assertEqual((req["from_s"], req["to_s"]), (1001.0, 1125.0))
        self.assertTrue(req["source"]["mp4"].endswith("encoder1_20261125144518_1.mp4"))
        self.assertIn("Sénat français", req["settings"]["post_credit"])
        self.assertNotIn("YouTube", req["settings"]["post_credit"])

    def test_no_tagged_turn_is_left_to_youtube(self):
        self.assertIsNone(fc.fr_sen_floor({"text": "clip Xavier Iacovelli in the French Senate on 6 December 2026"},
                                          None, today=datetime.date(2026, 12, 7), src={}, get=fake_get))


if __name__ == "__main__":
    unittest.main()
