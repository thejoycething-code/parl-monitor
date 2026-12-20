"""The Sejm's committees by name and day, heard on the Mini (src/pl_sejm_committees.py), against the API's
recordings of 16 December 2026 and the Health Committee's members (ZDR)."""

import datetime
import os
import shutil
import tempfile
import unittest
from unittest import mock

from src import file_clips as fc
from src import heard
from src import pl_sejm_committees as pk

HERE = os.path.join(os.path.dirname(__file__), "fixtures", "pl_sejm_committees")
DAY = datetime.date(2026, 12, 16)
ZDR = "https://sejm.c.blueonline.tv/stream/ENC08/2EE1ADDEC7E9D431C1258EC6003863A0/playlist.m3u8?start=1797425754000&stop=1797446846000"


def _read(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as fh:
        return fh.read()


def get(url, data=None):
    if url == pk.API + "/videos?since=2026-12-16&till=2026-12-17&limit=200":
        return _read("videos-2026-12-16.json")
    if url == pk.API + "/committees/ZDR":
        return _read("committee-ZDR.json")
    if url.startswith(pk.API + "/committees/"):
        return '{"members": []}'
    raise AssertionError("not fetched in these tests: %s" % url)


def said(text, at, step=0.4):
    return [(at + i * step, w) for i, w in enumerate(text.split())]


WORDS = (said("Dziękuję bardzo. Proszę, pani poseł Katarzyna Sójka. " + "Szanowni państwo, ustawa o zdrowiu publicznym " * 40, 1200)
         + said("Dziękuję. Głos ma pan minister Kowalski. " + "Odpowiadając na pytania " * 30, 1350))


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        patcher = mock.patch.object(pk, "RAW", self.tmp)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(shutil.rmtree, self.tmp, True)


class Recordings(Base):
    def test_only_the_members_committees(self):
        self.assertEqual([(ZDR, 21092.0, "Komisja Zdrowia (ZDR)")], pk.sitting("pl-kom", DAY, get=get, asked="Katarzyna Sójka"))
        self.assertEqual([], pk.sitting("pl-kom", DAY, get=get, asked="Jan Nowak"))

    def test_a_meeting_is_keyed_by_its_own_id(self):
        self.assertEqual("pl-kom-2EE1ADDEC7E9D431C1258EC6003863A0", pk.key_of("pl-kom", ZDR))

    def test_the_chairs_handover(self):
        ws = said("Proszę, pani poseł Sójka. Proszę państwa, Głos ma pan poseł Lorek.", 0)
        hits = [i for i in range(len(ws)) if pk.mark_glos(ws, i)]
        self.assertEqual(["Proszę,", "Głos"], [ws[i][1] for i in hits])


class Request(Base):
    def ask(self, text, words=WORDS, **kw):
        return fc.us_heard_floor({"text": text}, None, today=datetime.date(2026, 12, 20), src={}, get=get,
                                 heard_words=lambda _k: words, **kw)

    def test_a_committee_turn_by_name(self):
        req = self.ask("clip Katarzyna Sójka at the Sejm health committee on 16 December")
        self.assertEqual(("pl-kom", ZDR), (req["country"], req["source"]["mp4"]))
        self.assertTrue(1200 < req["from_s"] < 1206, req["from_s"])
        self.assertTrue(1340 < req["to_s"] < 1352, req["to_s"])

    def test_unheard_is_queued(self):
        asked = []
        with self.assertRaises(heard.Queued):
            self.ask("clip Katarzyna Sójka at the Sejm health committee on 16 December", words=None,
                     ask=lambda k, *a, **kw: asked.append(k) or (_ for _ in ()).throw(heard.Queued("queued")))
        self.assertEqual(["pl-kom-2EE1ADDEC7E9D431C1258EC6003863A0"], asked)

    def test_the_plenary_is_left_to_its_own_route(self):
        self.assertIsNone(fc.pl_floor({"text": "clip Katarzyna Sójka at the Sejm health committee on 16 December"}, None))


class Named(Base):
    def test_only_the_committee_named(self):
        rows = [{"type": "komisja", "videoLink": "https://x/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA/p.m3u8", "committee": "ZDR",
                 "startDateTime": "2026-12-16T09:00:00", "endDateTime": "2026-12-16T10:00:00", "title": "Komisja Zdrowia (ZDR)"},
                {"type": "komisja", "videoLink": "https://x/BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB/p.m3u8", "committee": "ZDR, FPB",
                 "startDateTime": "2026-12-16T11:00:00", "endDateTime": "2026-12-16T12:00:00",
                 "title": "Komisja Finansów Publicznych (FPB)"}]
        with mock.patch.object(pk, "recordings", lambda day, get: rows), \
                mock.patch.object(pk, "committees_of", lambda name, codes, day, get: (["ZDR"], (name, ""))):
            self.assertEqual(["Komisja Zdrowia (ZDR)"], [t for _u, _s, t in pk.sitting("pl-kom", DAY, asked="X", text="the health committee")])
            self.assertEqual(2, len(pk.sitting("pl-kom", DAY, asked="X", text="a Sejm committee")))
