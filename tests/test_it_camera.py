"""The Italian Chamber's WebTV (src/it_camera.py), against its own pages of 5 December 2026: the Assemblea
page (the latest sittings) and sitting 757 of 4 December 2026 (/evento/33115) with its index of speeches."""

import datetime
import os
import shutil
import tempfile
import unittest
from unittest import mock

from src import file_clips as fc
from src import it_camera as ic

HERE = os.path.join(os.path.dirname(__file__), "fixtures", "it_camera")
DAY = datetime.date(2026, 12, 4)
MP4 = "https://webtv.camera.it/download/flash/assemblea19/L19_S0757_20261204090022.mp4"


def webtv(url):
    if url == ic.SITE + "/assemblea":
        name = "assemblea-20261205.html"
    elif url == ic.SITE + "/evento/33115":
        name = "evento-33115.html"
    else:
        raise AssertionError("not fetched in these tests: %s" % url)
    with open(os.path.join(HERE, name), "rb") as fh:
        return fh.read()


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        patcher = mock.patch.object(ic, "RAW", self.tmp)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(shutil.rmtree, self.tmp, True)


class WebTV(Base):
    def test_the_days_sitting(self):
        self.assertEqual(ic.sittings(DAY, webtv), [(33115, "AULA, Seduta 757 - Interpellanze e decreto sicurezza")])
        self.assertEqual(ic.sittings(datetime.date(2026, 12, 3), webtv), [])      # no sitting that day
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "2026-12-04", "assemblea.html")))

    def test_the_sittings_file_and_speeches(self):
        s = ic.sitting(33115, DAY, webtv)
        self.assertEqual(s["files"], [(MP4, datetime.datetime(2026, 12, 4, 9, 0, 22))])
        scarpa = [x for x in s["speeches"] if x[0] == "SCARPA Rachele"]
        self.assertEqual(scarpa[0][1], "Deputata")
        self.assertEqual(scarpa[0][4], "PARTITO DEMOCRATICO - ITALIA DEMOCRATICA E PROGRESSISTA")

    def test_a_deputys_turn_from_the_files_start(self):
        got = ic.turns(ic.sitting(33115, DAY, webtv), "Rachele Scarpa")
        url, lo, hi, who, role, _group = max(got, key=lambda t: t[2] - t[1])
        self.assertEqual((url, who, role), (MP4, "Rachele Scarpa", "Deputata"))
        self.assertEqual(lo, 7237.0)                     # 11:01:00 less the file's 09:00:22, a second early
        self.assertEqual(hi - lo, 1.0 + ic.LONGEST)      # capped

    def test_never_the_chair(self):
        self.assertEqual(ic.turns(ic.sitting(33115, DAY, webtv), "Fabio Rampelli"), [])

    def test_names(self):
        self.assertEqual(ic.speaker_name("RAMPELLI Fabio"), "Fabio Rampelli")
        self.assertEqual(ic.speaker_name("BERNINI Anna Maria"), "Anna Maria Bernini")


class Request(Base):
    def test_a_deputy_by_day(self):
        tag = {"text": "<@U0CLE85KQEQ> clip Rachele Scarpa in the Italian Chamber on 4 December"}
        req = fc.it_floor(tag, None, today=datetime.date(2026, 12, 5),
                          find=lambda d, n: ic.find(d, n, get=webtv, sleep=lambda _s: None))
        self.assertEqual((req["kind"], req["country"], req["date"]), ("it-camera", "it", "2026-12-04"))
        self.assertEqual(req["source"], {"mp4": MP4})
        self.assertEqual(req["link"], "https://webtv.camera.it/evento/33115")
        self.assertEqual(req["member"]["party"], "Partito Democratico - Italia Democratica e Progressista")

    def test_italy_at_the_un_is_not_the_chamber(self):
        self.assertIsNone(fc.it_floor({"text": "clip Italy at the UN General Assembly on 2 December"}, None))
        self.assertIsNone(fc.be_floor({"text": "clip Belgium at the UN General Assembly on 2 December"}, None))
        self.assertIsNone(fc.it_floor({"text": "clip Lucio Malan in the Italian Senate on 4 December"}, None))

    def test_the_council_before_the_countries(self):
        # "Poland" would otherwise be read as the Sejm
        seen = []
        with mock.patch("src.consilium.find", side_effect=lambda *a, **k: seen.append(a) or []):
            fc.council_floor({"text": "clip Poland at the Competitiveness Council on 4 December"}, None,
                             today=datetime.date(2026, 12, 5))
        self.assertTrue(seen)
        self.assertLess(fc.FETCHERS.index("council_floor"), fc.FETCHERS.index("pl_floor"))

    def test_the_lane_fetches_it(self):
        from tools import live_clip
        self.assertIn("it-camera", live_clip.FETCHED)


if __name__ == "__main__":
    unittest.main()
