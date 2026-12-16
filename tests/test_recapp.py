"""The Swiss cantons on Recapp's shareparl archive (src/recapp.py), against Zürich's Kantonsrat as its API answered
on 6 December 2026: the November sittings, the morning sitting of 30 November 2026 and its Sozialhilfegesetz item."""

import datetime
import os
import shutil
import tempfile
import unittest
from unittest import mock
from urllib.parse import parse_qs, urlparse

from src import file_clips as fc
from src import recapp as rc

HERE = os.path.join(os.path.dirname(__file__), "fixtures", "recapp")
DAY = datetime.date(2026, 11, 30)
ITEM = "e6bb0874-4d88-4d7f-b1bb-4afaed79ad41"


def _read(name):
    with open(os.path.join(HERE, name), "rb") as fh:
        return fh.read()


def archive(url):
    u = urlparse(url)
    assert u.netloc == "zh.recapp.ch" and "/editor" not in u.path, url
    q = {k: v[0] for k, v in parse_qs(u.query).items()}
    path = u.path.replace("/viewer/api/shareparl/", "")
    if path == "navigation/entry":
        assert q == {"entryYear": "2026", "entryMonth": "11"}, q
        return _read("zh-entries-2026-11.json")
    if path == "navigation/object":
        if q["entryKey"] == "6b0c5005c5ef3abd7ac0ae06":
            assert q["entryTitle"] == "180. KR-Sitzung vom 30.11.2026, Vormittag"
            return _read("zh-object-6b0c5005c5ef3abd7ac0ae06.json")
        return b"[]"
    if path == "segments":
        return _read("zh-segments-%s.json" % ITEM) if q["agendaItemUid"] == ITEM else b"[]"
    raise AssertionError("not fetched in these tests: %s" % url)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        patcher = mock.patch.object(rc, "RAW", self.tmp)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(shutil.rmtree, self.tmp, True)


class OtherCantons(Base):                                # 16 December 2026: the same archive, seven weeks of sittings
    def test_named_and_surname_first(self):
        for text, cc in (("clip Tanja Zschokke in the Kantonsrat St. Gallen on 2 December 2026", "ch-sg"),
                         ("clip Peter Bühler in the Grosser Rat Thurgau on 4 November 2026", "ch-tg"),
                         ("clip Matthias Hildbrand in the Grand Conseil du Valais on 9 November 2026", "ch-vs"),
                         ("clip Boris Beuret in the Parlement jurassien on 28 October 2026", "ch-ju"),
                         ("clip Priska Grünenfelder in the Landrat Glarus on 18 November 2026", "ch-gl")):
            self.assertEqual(cc, fc.named_country(text))
            self.assertTrue(fc.sources()[cc]["credit"])
        self.assertEqual("Matthias Hildbrand", rc.shown("ch-vs", "Hildbrand Matthias"))
        self.assertEqual("Tanja Zschokke", rc.shown("ch-sg", "Tanja Zschokke"))
        self.assertTrue(rc.matches("Hildbrand", rc.shown("ch-vs", "Hildbrand Matthias")))

    def test_the_request_names_the_member_in_the_usual_order(self):
        seg = {"deputyFullname": "Hildbrand Matthias", "politicalGroup": "Die Mitte Oberwallis", "segmentStartTime": 4898.3,
               "segmentEndTime": 5073.6, "mediaURL": "https://x.test/v.mp4", "agendaItemUid": "u"}
        req = fc.recapp_floor({"text": "clip Matthias Hildbrand in the Grand Conseil du Valais on 9 November 2026"}, None,
                              today=datetime.date(2026, 12, 16), find=lambda *a: {"sat": True, "turns": [seg]})
        self.assertEqual(("ch-vs", "Matthias Hildbrand", "Die Mitte Oberwallis"), (req["country"], req["name"], req["member"]["party"]))


class Archive(Base):
    def test_both_sittings_that_day_earliest_first(self):
        got = rc.sittings("ch-zh", DAY, get=archive)
        self.assertEqual([e["entryTitle"] for e in got], ["180. KR-Sitzung vom 30.11.2026, Vormittag",
                                                          "181. KR-Sitzung vom 30.11.26, Nachmittag"])
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "ch-zh", "2026-11-30", "entries.json")))

    def test_a_members_turns_by_name(self):
        got = rc.find("ch-zh", DAY, "Alan David Sangines", get=archive, sleep=lambda s: None)
        self.assertTrue(got["sat"])
        self.assertEqual([round(s["segmentStartTime"]) for s in got["turns"]], [4009, 7096])
        self.assertEqual(rc.item_title(got["turns"][0]), "Sozialhilfegesetz, Änderung, Hilfe für Schutzbedürftige")

    def test_surname_alone_and_accents_folded(self):
        got = rc.find("ch-zh", DAY, "Dauru", get=archive, sleep=lambda s: None)
        self.assertEqual([round(s["segmentStartTime"]) for s in got["turns"]], [3658])
        self.assertEqual(got["turns"][0]["deputyFullname"], "Andreas Daurù")

    def test_no_sitting(self):
        got = rc.find("ch-zh", datetime.date(2026, 11, 29), "Daurù", get=archive, sleep=lambda s: None)
        self.assertEqual(got, {"sat": False, "turns": []})

    def test_stretch_pads_a_breath(self):
        lo, hi = rc.stretch({"segmentStartTime": 3658.2, "segmentEndTime": 4004.0})
        self.assertAlmostEqual(lo, 3657.7)
        self.assertAlmostEqual(hi, 4004.5)


class Request(Base):
    def test_named_cantons(self):
        self.assertEqual(fc.named_country("clip Andreas Daurù in the Kantonsrat Zürich on 30 November"), "ch-zh")
        self.assertEqual(fc.named_country("clip Tanja Bauer in the Grosser Rat Bern on 30 November"), "ch-be")
        self.assertEqual(fc.named_country("clip Tanja Bauer, Grand Conseil bernois, 30 November"), "ch-be")
        self.assertEqual(fc.named_country("clip Gianna Hablützel in the Grosser Rat Basel-Stadt on 18 November"),
                         "ch-bs")
        self.assertIsNone(fc.recapp_floor({"text": "clip Kemi Badenoch at PMQs yesterday"}, None))

    def test_the_longest_turn_from_the_sittings_mp4(self):
        tag = {"text": "clip Alan David Sangines in the Kantonsrat Zürich on 30 November"}
        req = fc.recapp_floor(tag, None, today=datetime.date(2026, 12, 6),
                              find=lambda cc, d, n: rc.find(cc, d, n, get=archive, sleep=lambda s: None))
        self.assertEqual(req["kind"], "recapp")
        self.assertEqual(req["country"], "ch-zh")
        self.assertEqual(req["member"]["party"], "SP")
        self.assertTrue(req["source"]["mp4"].startswith("https://recapp-prod-zh-viewer.s3.ewstorage.ch/mediaDash/"))
        self.assertAlmostEqual(req["from_s"], 4009.0, delta=1)
        self.assertAlmostEqual(req["to_s"], 4522.5, delta=1)
        self.assertIn("2 turns: the longest", req["found"])
        self.assertNotIn("Warning", req["found"])        # fair dealing, Chris 7 December 2026
        self.assertEqual(req["settings"]["credit"], "Kantonsrat Zürich")
        self.assertFalse(req["settings"]["logo"])

    def test_asks_for_the_day_and_says_when_absent(self):
        with self.assertRaises(ValueError):
            fc.recapp_floor({"text": "clip Alan David Sangines in the Kantonsrat Zürich"}, None,
                            today=datetime.date(2026, 12, 6), find=lambda cc, d, n: {"sat": True, "turns": []})
        with self.assertRaisesRegex(ValueError, "couldn't find"):
            fc.recapp_floor({"text": "clip Jane Doe in the Kantonsrat Zürich on 30 November"}, None,
                            today=datetime.date(2026, 12, 6), find=lambda cc, d, n: {"sat": True, "turns": []})

    def test_basel_has_no_warning(self):
        seg = {"segmentStartTime": 831, "segmentEndTime": 857, "deputyFullname": "Gianna Hablützel-Bürki",
               "politicalGroup": "SVP", "mediaURL": "https://x/y.mp4", "agendaItemUid": "u", "objectTitle": {}}
        req = fc.recapp_floor({"text": "clip Gianna Hablützel-Bürki in the Grosser Rat Basel-Stadt on 18 November"},
                              None, today=datetime.date(2026, 12, 6), find=lambda cc, d, n: {"sat": True, "turns": [seg]})
        self.assertNotIn("Warning", req["found"])
        self.assertEqual(req["settings"]["credit"], "Grosser Rat Basel-Stadt")


if __name__ == "__main__":
    unittest.main()
