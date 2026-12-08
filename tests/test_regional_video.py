"""The Bundesrat, the Hamburgische Bürgerschaft, the Assembleia Legislativa da Madeira and the Landtage of
Baden-Württemberg and Sachsen-Anhalt by name, from their own indexes (src/regional_video.py, src/file_clips.regional_floor), on pages
read 7 December 2026 (Baden-Württemberg's and Sachsen-Anhalt's 8 December 2026, cut to the parts used)."""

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
    if url == rv.ST_BASE + "/archiv":
        return read("st-archiv.html")
    if url == rv.ST_BASE + "/3-sitzungsperide":
        return read("st-3-sitzungsperide.html")
    if url == rv.ST_BASE + "/3-sitzungsperide?videoSessions=videoAjax&videoId=123988":
        return read("st-video-123988.html")
    if url.startswith(rv.ST_BASE + "/3-sitzungsperide?videoSessions="):
        return ""                                   # the other players: no MP4 here, so left out
    if url.startswith(rv.ST_BASE + "/"):
        return "<html></html>"                      # the other periods: no tab for the day
    if url == rv.BW_LIST.format(day="2026-11-05"):
        return read("bw-list-2026-11-05.html")
    if url.startswith(rv.BW_BASE + "/ajax/filterlist/"):
        return "<div></div>"
    if url == rv.BW_BASE + "/de/mediathek/videos/16-sitzung-vom-5-november-2026-663030":
        return read("bw-663030.html")
    if url == rv.BW_BASE + "/de/mediathek/videos/16-sitzung-vom-5-november-2026-663032":
        return read("bw-663032.html")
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


    def test_baden_wuerttemberg_chapters_end_at_the_next(self):
        sp = rv.bw_speeches(read("bw-663030.html"))
        self.assertEqual(33, len(sp))
        self.assertEqual(("Sandro Scheer", "AfD", 132.0, 304.0), (sp[1]["name"], sp[1]["party"], sp[1]["from_s"], sp[1]["to_s"]))
        self.assertEqual(("Thomas Strobl", "Präsident"), (sp[0]["name"], sp[0]["role"]))
        self.assertIsNone(sp[-1]["to_s"])                        # the part's end
        self.assertTrue(sp[1]["url"].endswith("/sitzung016_20261105/Aufzeichnung_016_1.mp4"))
        self.assertEqual(2, len(rv.bw_pages(read("bw-list-2026-11-05.html"))))


    def test_sachsen_anhalt_speeches_under_the_days_tab(self):
        page = read("st-3-sitzungsperide.html")
        self.assertEqual(4, len(rv.st_periods(read("st-archiv.html"))))
        self.assertIsNone(rv.st_day(page, datetime.date(2026, 11, 20)))
        day = rv.st_speeches(rv.st_day(page, datetime.date(2026, 11, 19)))
        self.assertEqual({"name": "Leonie Bronkalla", "party": "BÜNDNIS 90/DIE GRÜNEN", "id": "124025"}, day[0])
        self.assertEqual(36, len(day))
        url, secs = rv.st_media(read("st-video-123988.html"))
        self.assertEqual(127.0, secs)
        self.assertTrue(url.endswith("/0005/44/83ff9f2f4005c823c81b1ffd4afc94f727a5f914.mp4"))   # the 1080p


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

    def test_baden_wuerttemberg(self):
        req = self.clip("clip Sandro Scheer in the Landtag von Baden-Württemberg on 5 November 2026")
        self.assertEqual(("de-bw", "isilive", "AfD"), (req["country"], req["kind"], req["member"]["party"]))
        self.assertEqual((132.0, 304.0), (req["from_s"], req["to_s"]))
        self.assertTrue(req["source"]["mp4"].endswith("Aufzeichnung_016_1.mp4"))
        self.assertIn("663030", req["link"])

    def test_baden_wuerttemberg_longest_of_several(self):
        req = self.clip("clip Boris Weirauch in Baden-Württemberg on 5 November 2026")
        self.assertIn("1:37:01 to 1:47:46 (5 speeches: the longest)", req["found"])    # over both parts
        self.assertTrue(req["source"]["mp4"].endswith("Aufzeichnung_016_1.mp4"))

    def test_baden_wuerttemberg_no_sitting(self):
        with self.assertRaises(ValueError) as e:
            self.clip("clip Sandro Scheer in Baden-Württemberg on 6 November 2026")
        self.assertIn("no plenary sitting on 6 November", str(e.exception))

    def test_sachsen_anhalt(self):
        req = self.clip("clip Gordon Köhler in the Landtag von Sachsen-Anhalt on 18 November 2026")
        self.assertEqual(("de-st", "isilive", "AfD"), (req["country"], req["kind"], req["member"]["party"]))
        self.assertEqual((0.0, 127.0), (req["from_s"], req["to_s"]))           # the speech whole
        self.assertTrue(req["source"]["mp4"].startswith("https://app.vms.landtag-lsa.de/media/"))
        self.assertEqual(rv.ST_BASE + "/3-sitzungsperide", req["link"])

    def test_sachsen_anhalt_no_sitting(self):
        with self.assertRaises(ValueError) as e:
            self.clip("clip Gordon Köhler in Sachsen-Anhalt on 20 November 2026")
        self.assertIn("no plenary sitting on 20 November", str(e.exception))

    def test_portugal_itself_is_not_madeira(self):
        self.assertIsNone(self.clip("clip André Ventura in Portugal on 25 November 2026"))


if __name__ == "__main__":
    unittest.main()
