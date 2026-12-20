"""The Assemblée nationale's committees by name and day (src/fr_an_committees.py), against the portal's committee
list of 20 December 2026 (trimmed to its links) and the Commission des lois of 17 December 2026 (19888620)."""

import datetime
import os
import shutil
import tempfile
import unittest
from unittest import mock

from src import file_clips as fc
from src import fr_an_committees as fa

HERE = os.path.join(os.path.dirname(__file__), "fixtures", "fr_an_committees")
DAY = datetime.date(2026, 12, 17)
UID = "19888620_6b23efb6af103"


def _read(name):
    with open(os.path.join(HERE, name), "rb") as fh:
        return fh.read()


def get(url):
    if url == fa.PORTAL + "commissions":
        return _read("list-1.html")
    if url == fa.PORTAL + "Datas/an/%s/content/data.nvs" % UID:
        return _read(UID + "-data.nvs")
    if url == fa.PORTAL + "Datas/an/%s/content/finalplayer.nvs" % UID:
        return _read(UID + "-player.nvs")
    if url.startswith(fa.PORTAL + "video.%s." % UID):
        return _read(UID + ".html")
    raise AssertionError("not fetched in these tests: %s" % url)


def find(day, name):
    return fa.find(day, name, get=get, sleep=lambda _s: None)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        patcher = mock.patch.object(fa, "RAW", self.tmp)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(shutil.rmtree, self.tmp, True)


class Portal(Base):
    def test_the_days_meetings_and_the_list_stops_past_it(self):
        self.assertEqual([UID], [u for u, _s in fa.meetings(DAY, get, lambda _s: None)])

    def test_names_and_roles(self):
        self.assertEqual(("Pouria Amirshahi", "rapporteur"), fa.who("M. Pouria Amirshahi, rapporteur"))
        self.assertTrue(fa.is_them("Mme Gaëlle James, secrétaire générale adj.", "Gaelle James"))
        self.assertFalse(fa.is_them("M. Roger Vicot, rapporteur", "Pouria Amirshahi"))

    def test_a_deputys_turns_by_chapter(self):
        got = find(DAY, "Pouria Amirshahi")
        self.assertEqual("https://anorigin.vodalys.com/vod/mp4/ida/domain1/2026/12/lama_20261217152039_1.mp4", got[0]["mp4"])
        a, b, label = got[0]["turns"][0]
        self.assertEqual((2764, 3281), (round(a), round(b)))
        self.assertEqual("M. Pouria Amirshahi, rapporteur", label)
        self.assertEqual(5, len(got[0]["turns"]))


class Request(Base):
    def ask(self, text):
        return fc.fr_an_com_floor({"text": text}, None, today=datetime.date(2026, 12, 20), src={}, find=find)

    def test_by_name_and_day(self):
        req = self.ask("clip Pouria Amirshahi at the Assemblée nationale's commission des lois on 17 December")
        self.assertEqual(("fr-an-com", "Pouria Amirshahi"), (req["kind"], req["name"]))
        self.assertEqual((2764, 3281), (round(req["from_s"]), round(req["to_s"])))
        self.assertIn("Pouria Amirshahi, rapporteur in the Assemblée nationale, 17 December 2026", req["found"])
        self.assertIn("names plenary clips", req["found"])

    def test_the_plenary_and_quebec_are_left_alone(self):
        self.assertIsNone(self.ask("clip Pouria Amirshahi in the Assemblée nationale on 17 December"))
        self.assertIsNone(self.ask("clip Paul St-Pierre Plamondon at the Assemblée nationale du Québec committee on 17 December"))

    def test_not_there_says_so(self):
        with self.assertRaisesRegex(ValueError, "couldn't find"):
            self.ask("clip Jean Dupont at the Assemblée nationale's commission des lois on 17 December")
