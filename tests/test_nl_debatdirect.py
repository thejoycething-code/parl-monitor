"""The Tweede Kamer by name and day from Debat Direct (src/nl_debatdirect.py), against its API on 16 December 2026:
the day's agenda and politicians, and the committee debate on road safety (Verkeersveiligheid, 167ca148)."""

import datetime
import os
import shutil
import tempfile
import unittest
from unittest import mock

from src import file_clips as fc
from src import nl_debatdirect as nd

HERE = os.path.join(os.path.dirname(__file__), "fixtures", "nl_debatdirect")
DAY = datetime.date(2026, 12, 16)


def _read(name):
    with open(os.path.join(HERE, name), "rb") as fh:
        return fh.read()


def get(url):
    if url == nd.API + "/agenda/2026-12-16":
        return _read("agenda-2026-12-16.json")
    if url == nd.API + "/actors/2026-12-16":
        return _read("actors-2026-12-16.json")
    if url == nd.API + "/debates/167ca148-125a-4299-bbc1-05f4ca28e6de":
        return _read("debate-167ca148.json")
    if url.startswith(nd.API + "/debates/"):
        return b'{"events": [], "politicianIds": []}'            # the day's other debates: not them
    raise AssertionError("not fetched in these tests: %s" % url)


def find(day, name, committees_first=False):
    return nd.find(day, name, committees_first, get=get, sleep=lambda _s: None)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        patcher = mock.patch.object(nd, "RAW", self.tmp)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(shutil.rmtree, self.tmp, True)


class DebatDirect(Base):
    def test_the_days_rooms(self):
        got = nd.debates(DAY, get)
        self.assertTrue(any(nd.plenary(d) for d in got))
        self.assertIn("Verkeersveiligheid", [d["name"] for d in got if not nd.plenary(d)])

    def test_a_name_full_or_by_surname(self):
        self.assertEqual(["Habtamu de Hoop"], [p["name"] for p in nd.politicians(DAY, "Habtamu de Hoop", get)])
        self.assertEqual(["Habtamu de Hoop"], [p["name"] for p in nd.politicians(DAY, "de Hoop", get)])
        self.assertEqual([], nd.politicians(DAY, "Pieter de Hoop", get))

    def test_turns_run_to_the_next_speaker(self):
        got = find(DAY, "Habtamu de Hoop", committees_first=True)
        self.assertEqual(1, len(got))
        a, b = got[0]["turns"][0]
        self.assertEqual(("13:49:55", "13:59:14"), (a.strftime("%H:%M:%S"), b.strftime("%H:%M:%S")))

    def test_the_window_asked_by_utc_time(self):
        d = find(DAY, "Habtamu de Hoop", committees_first=True)[0]
        url, lo, hi = nd.window(d["debate"], *d["turns"][0])
        self.assertTrue(url.startswith("https://livestreaming.b67v2.tweedekamer.nl/2026-12-16/groenvanprinstererzaal/"))
        self.assertIn("start=2026-12-16T12%3A49%3A35Z&end=2026-12-16T12%3A59%3A36Z", url)
        self.assertEqual((22.0, 581.0), (lo, hi))                    # twenty seconds before, the two-second lag


class Request(Base):
    def ask(self, text):
        return fc.nl_dd_floor({"text": text}, None, today=datetime.date(2026, 12, 20), src={}, find=find)

    def test_a_committee_by_name_and_day(self):
        req = self.ask("clip Habtamu de Hoop at the Tweede Kamer's committee on 16 December")
        self.assertEqual(("nl-dd", "nl", "Habtamu de Hoop"), (req["kind"], req["country"], req["name"]))
        self.assertIn("Commissiedebat, Groen van Prinstererzaal: Verkeersveiligheid", req["found"])
        self.assertEqual("https://debatdirect.tweedekamer.nl/2026-12-16/infrastructuur-waterstaat/groen-van-prinstererzaal/"
                         "verkeersveiligheid-13-00", req["link"])

    def test_not_there_falls_to_the_relay(self):
        self.assertIsNone(self.ask("clip Pieter Omtzigt in the Tweede Kamer on 16 December"))

    def test_not_the_tweede_kamer(self):
        self.assertIsNone(fc.nl_dd_floor({"text": "clip Kemi Badenoch at PMQs yesterday"}, None))
