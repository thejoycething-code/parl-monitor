"""The Italian Chamber's committees by name and day, heard on the Mini (src/it_camera_committees.py), against the
archive service's first page of committee recordings (16 and 17 December 2026)."""

import datetime
import os
import shutil
import tempfile
import unittest
from unittest import mock

from src import file_clips as fc
from src import heard
from src import it_camera_committees as icc
from src import us_floor_video as uv

HERE = os.path.join(os.path.dirname(__file__), "fixtures", "it_camera_committees")
DAY = datetime.date(2026, 12, 16)


def get(url, data=None):
    assert url == icc.WS, url
    if "page=1" in data:
        with open(os.path.join(HERE, "archivio-1.xml"), encoding="utf-8") as fh:
            return fh.read()
    return "<result><tot_records>0</tot_records><list></list></result>"


def said(text, at, step=0.4):
    return [(at + i * step, w) for i, w in enumerate(text.split())]


WORDS = (said("Grazie. Ha la parola l'onorevole Rossi. " + "Grazie presidente, il codice della protezione civile " * 40, 600)
         + said("Grazie. Ha la parola l'onorevole Bianchi. " + "Signor presidente " * 30, 760))


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        patcher = mock.patch.object(icc, "RAW", self.tmp)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(shutil.rmtree, self.tmp, True)


class Archive(Base):
    def test_the_committee_named(self):
        got = icc.sitting("it-cam-com", DAY, get=get, text="at the Camera's environment committee")
        self.assertEqual([icc.SITE + "/download/flash_7/2026/AI_20261216_ch28_33212.mp4",
                          icc.SITE + "/download/flash_7/2026/AI_20261216_ch28_33213.mp4",
                          icc.SITE + "/download/flash_7/2026/AI_20261216_ch28_33218.mp4"], sorted(u for u, _s, _t in got))
        self.assertTrue(all(t.startswith("VIII Ambiente: ") for _u, _s, t in got))

    def test_not_its_signed_copy(self):
        got = icc.sitting("it-cam-com", DAY, get=get, text="the defence committee")
        self.assertEqual(["33177"], [icc.key_of("x", u).split("-")[-1] for u, _s, _t in got])

    def test_no_committee_named_lists_the_days(self):
        with self.assertRaises(uv.Told) as e:
            icc.sitting("it-cam-com", DAY, get=get, text="at the Camera")
        self.assertIn("VIII Ambiente", str(e.exception))
        self.assertIn("XII Affari sociali", str(e.exception))


class Request(Base):
    def ask(self, text, words=WORDS, **kw):
        return fc.us_heard_floor({"text": text}, None, today=datetime.date(2026, 12, 20), src={}, get=get,
                                 heard_words=lambda _k: words, **kw)

    def test_a_turn_by_the_chairs_handover(self):
        req = self.ask("clip Mario Rossi at the Italian Camera dei deputati transport committee on 16 December")
        self.assertEqual(("it-cam-com", "isilive"), (req["country"], req["kind"]))
        self.assertTrue(600 < req["from_s"] < 606, req["from_s"])
        self.assertIn("the end may run into the next speaker", req["found"])

    def test_the_plenary_route_steps_aside(self):
        self.assertIsNone(fc.it_floor({"text": "clip Mario Rossi at the Italian Camera dei deputati transport committee on 16 December"}, None))

    def test_unheard_is_queued(self):
        asked = []
        with self.assertRaises(heard.Queued):
            self.ask("clip Mario Rossi at the Italian Camera dei deputati transport committee on 16 December", words=None,
                     ask=lambda k, *a, **kw: asked.append(k) or (_ for _ in ()).throw(heard.Queued("q")))
        self.assertEqual(["it-cam-com-33220"], asked)


class Json(Base):
    def test_the_json_answer_reads_as_the_xml(self):
        with open(os.path.join(HERE, "archivio-1.json"), encoding="utf-8") as fh:
            js = icc.items(fh.read())
        with open(os.path.join(HERE, "archivio-1.xml"), encoding="utf-8") as fh:
            xml = icc.items(fh.read())
        self.assertEqual(sorted((r["id"], r["at"], r["section"], icc.mp4(r)) for r in xml),
                         sorted((r["id"], r["at"], r["section"], icc.mp4(r)) for r in js))
