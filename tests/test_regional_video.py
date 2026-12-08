"""The Bundesrat, the Hamburgische Bürgerschaft and the Assembleia Legislativa da Madeira by name, from their own
indexes (src/regional_video.py, src/file_clips.regional_floor), on pages read 7 December 2026."""

import datetime
import os
import unittest

from src import file_clips as fc
from src import regional_video as rv

FX = os.path.join(os.path.dirname(__file__), "fixtures", "regional_video")


def read(name):
    with open(os.path.join(FX, name), encoding="utf-8") as fh:
        return fh.read()


def fake_get(url, data=None, multipart=False):
    if url.startswith(rv.BR_API + "?"):
        return read("br-plenary.json")
    if url.startswith(rv.BR_API + "/06a3e057"):
        return read("br-1070-speeches.json")
    if url == rv.HH_BASE + "/sitzungen/plenar":
        return read("hh-plenar.html")
    if url == rv.HH_BASE + "/sitzung/23/33/":
        return read("hh-sitzung-23-33.html")
    if url == rv.ALRAM_SEARCH and data and data.get("d6") == "20261203;20261203":
        return read("alram-2026-12-03.json")
    raise OSError("404 " + url)


TODAY = datetime.date(2026, 12, 7)


class Parsing(unittest.TestCase):
    def test_bundesrat(self):
        sp = rv.br_speeches(__import__("json").loads(read("br-1070-speeches.json")))
        self.assertEqual(len(sp), 48)
        rhein = rv.pick(sp, "Boris Rhein")
        self.assertEqual(len(rhein), 1)
        self.assertIn("/playManifest/entryId/", rhein[0]["url"])

    def test_hamburg_speech_is_cut_by_the_server(self):
        sp = rv.hh_speeches(read("hh-sitzung-23-33.html"))
        st = rv.pick(sp, "Birgit Stöver")[0]
        self.assertIn("/clipFrom/1036000/clipTo/1366000/", st["url"])
        self.assertEqual(st["seconds"], 330.0)
        self.assertEqual(st["party"], "CDU")
        self.assertEqual(rv.hh_day(read("hh-sitzung-23-33.html")), datetime.date(2026, 11, 25))

    def test_madeira_turns_end_at_the_next(self):
        sp = rv.ma_speeches(__import__("json").loads(read("alram-2026-12-03.json")))
        alves = [s for s in sp if s["name"] == "Paulo Alves"]
        self.assertEqual(alves[0]["from_s"], 6490.0)
        self.assertEqual(alves[0]["to_s"], 6696.0)
        self.assertTrue(alves[0]["url"].endswith("VR2120261203.mp4"))


class ByName(unittest.TestCase):
    def clip(self, text, **kw):
        return fc.regional_floor({"text": text}, None, today=TODAY, src={}, get=fake_get, probe=lambda u: 421.0, **kw)

    def test_bundesrat(self):
        req = self.clip("clip Boris Rhein in the Bundesrat on 20 November 2026")
        self.assertEqual((req["country"], req["name"], req["to_s"]), ("de-br", "Boris Rhein", 421.0))
        self.assertIn("Bundesrat", req["settings"]["post_credit"])

    def test_bundesrat_unknown_speech_is_left_to_youtube(self):
        self.assertIsNone(self.clip("clip Nobody Atall in the Bundesrat on 20 November 2026"))

    def test_hamburg(self):
        req = self.clip("clip Birgit Stöver in the Hamburgische Bürgerschaft on 25 November 2026")
        self.assertEqual(req["country"], "de-hh")
        self.assertEqual((req["from_s"], req["to_s"]), (0.0, 330.0))
        self.assertIn("clipFrom/1036000", req["source"]["mp4"])

    def test_madeira(self):
        req = self.clip("clip Paulo Alves in Madeira on 3 December 2026")
        self.assertEqual(req["country"], "pt-ma")
        self.assertEqual(req["member"]["party"], "JPP")
        self.assertGreater(req["to_s"], req["from_s"])

    def test_portugal_itself_is_not_madeira(self):
        self.assertIsNone(self.clip("clip André Ventura in Portugal on 25 November 2026"))


if __name__ == "__main__":
    unittest.main()
