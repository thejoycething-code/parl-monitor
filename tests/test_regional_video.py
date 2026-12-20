"""The Bundesrat, the Hamburgische Bürgerschaft, the Assembleias of Madeira and the Azores, the Landtage of
Baden-Württemberg, Sachsen-Anhalt and Nordrhein-Westfalen and the Assemblea of Emilia-Romagna by name, from their own indexes (src/regional_video.py, src/file_clips.regional_floor), on pages
read 7 December 2026 (Baden-Württemberg's and Sachsen-Anhalt's 8 December 2026, cut to the parts used)."""

import datetime
import json
import os
import re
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
    if url == rv.SN_OVERVIEW.format(page=1):
        return read("sn-overview-1.html")
    if url == rv.SN_SITTING.format(sid="2551"):
        return read("sn-2551.html")
    if url == rv.SN_SPEECH.format(vid="202611053017"):
        return read("sn-speech-202611053017.html")
    if url.startswith(rv.SN_BASE):
        return ""
    if url == rv.AZ_SEARCH.format(page=1, day="2026-11-25"):
        return read("az-2026-11-25-1.html")
    if url == rv.AZ_SEARCH.format(page=2, day="2026-11-25"):
        return read("az-2026-11-25-2.html")
    if url.startswith(rv.AZ_BASE + "/Search"):
        return "<html></html>"
    if url == rv.NW_LIST.format(page=1):
        return read("nw-list-1.html")
    if url.startswith(rv.NW_BASE + "/home/mediathek/archivierte-aufzeichnungen.html"):
        return ""
    if url == rv.NW_VIDEO.format(kid="8f9d671d-243d-42cd-a7d4-8a5399a19535"):
        return read("nw-136.html")
    if url.startswith(rv.NW_VIDEO.format(kid="8f9d671d-243d-42cd-a7d4-8a5399a19535") + "&top-redner-id="):
        return read("nw-136-%s.html" % url.rsplit("=", 1)[1])
    if url == rv.ER_INDEX:
        return read("er-index.json")
    if url.startswith("https://media.concilium.tv/assemblea-emr/245_"):
        return read("er-245-transcription.json")
    if url.startswith("https://media.concilium.tv/assemblea-emr/"):
        return "[]"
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
    if url == rv.VB_API and data and data.get("getAllVideosOfUser"):
        return read("vb-list.json")
    if url == rv.VB_JSON.format(key="ck-2b2264a41b15394a85cfcc1bf"):
        return read("vb-2026-11-18.json")
    if url.endswith("/landtagvorarlberg/fc3902c6671df65700/playlist.m3u8"):
        return ("#EXTM3U\n#EXT-X-STREAM-INF:BANDWIDTH=2961200,RESOLUTION=1920x1080,CODECS=\"av01.0.31M.08\"\n1080p/index.m3u8\n\n"
                "#EXT-X-STREAM-INF:BANDWIDTH=2950200,RESOLUTION=1920x1080,CODECS=\"hvc1.1.4.L123.B01,mp4a.40.2\"\n1080p-hevc/index.m3u8\n\n"
                "#EXT-X-STREAM-INF:BANDWIDTH=1047200,RESOLUTION=640x360,CODECS=\"avc1.4d401f,mp4a.40.2\"\n360p/index.m3u8\n")
    if url == rv.TI_LIST.format(page=1):
        return read("ti-list.html")
    if url == rv.TI_BASE + "/landtag/live/archiv/video/05112026-vormittag/":
        return read("ti-05112026-vormittag.html")
    if url.startswith(rv.TI_BASE):
        return "<html></html>"
    if url == rv.PU_BASE + "/index.php":
        return read("pu-index.html")
    if url == rv.PU_BASE + "/play.php?flv=PUGLIA_121625_143005_001_20261124":
        return read("pu-20261124.html")
    if url.startswith(rv.PU_BASE):
        return "<html></html>"
    if url.startswith(rv.TN_PAGE.split("{")[0]):            # one page a day and a half apart, but for the real one
        n = int(re.search(r"id=(\d+)", url).group(1))
        if n == 1067:
            return read("tn-1067.html")
        if not 1 <= n <= 1069 or n == 534:
            return "<html></html>"
        day = datetime.date(2026, 12, 11) + datetime.timedelta(days=2 * (n - 1067))
        return ("<script type='application/ld+json'>{\"@type\": \"VideoObject\", \"uploadDate\": \"%sT00:00:00+01:00\", "
                "\"contentUrl\": \"https://x.test/a.m3u8\"}</script>" % day)
    if url == rv.GE_YEAR.format(year=2026):
        return read("ge-2026.html")
    if url == rv.GE_BASE + "/grandconseil/sessions/video/030406/28/":
        return read("ge-030406-28.html")
    if url.startswith(rv.GE_BASE):
        return ""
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

    def test_vorarlberg(self):                      # on screen at 11,310 + 856 s: "Klubobfrau Claudia Gamon — NEOS"
        req = self.clip("clip Claudia Gamon in the Landtag Vorarlberg on 18 November 2026")
        self.assertEqual(("at-vb", "Claudia Gamon", "NEOS"), (req["country"], req["name"], req["member"]["party"]))
        self.assertEqual(20173.0 + 856, req["from_s"])                # the longest of five
        self.assertTrue(req["source"]["mp4"].endswith("/1080p-hevc/index.m3u8"))         # the AV1 one has no sound
        with self.assertRaisesRegex(ValueError, "no plenary sitting"):
            self.clip("clip Claudia Gamon in Vorarlberg on 17 November 2026")

    def test_vorarlberg_waits_for_the_recording(self):
        with self.assertRaisesRegex(ValueError, "still sitting"):
            rv.vb_find("Claudia Gamon", datetime.date(2026, 12, 16), get=fake_get)

    def test_tirol(self):
        req = self.clip("clip Evelyn Achhorner in the Tiroler Landtag on 5 November 2026")
        self.assertEqual(("at-ti", "Evelyn Achhorner", 561.0, 1050.0), (req["country"], req["name"], req["from_s"], req["to_s"]))
        self.assertTrue(req["source"]["mp4"].startswith("https://www.tirol.gv.at/vod/Landtag/"))
        self.assertTrue(req["source"]["mp4"].endswith("/dash/playlist.m3u8"))
        self.assertEqual("de", (fc.sources().get("at-ti") or {}).get("language"))
        self.assertNotEqual("at-ti", fc.named_country("clip Arno Kompatscher in South Tyrol on 5 November 2026"))

    def test_puglia(self):
        req = self.clip("clip Giovanni De Leonardis in Puglia on 24 November 2026")
        self.assertEqual(("it-pu", 2751.0, 2825.0), (req["country"], req["from_s"], req["to_s"]))
        with self.assertRaisesRegex(ValueError, "no speech"):
            self.clip("clip Mario Rossi in Puglia on 24 November 2026")

    def test_puglia_the_chairs_aside_does_not_end_a_turn(self):
        turn = '<span class="speakerTitle">Speaker :</span> %s.</span> <span class="segment sec%d">a</span> <span class="segment sec%d">b</span>'
        page = "".join(turn % t for t in (("ROMITO", 10, 60), ("PRESIDENTE", 61, 63), ("ROMITO", 66, 200), ("PRESIDENTE", 201, 240)))
        self.assertEqual([["ROMITO", 10.0, 201.0], ["PRESIDENTE", 201.0, 245.0]], rv.pu_turns(page))

    def test_geneve(self):                          # the table of contents' clock, less the film's start
        req = fc.regional_floor({"text": "clip Léna Strasser in the Grand Conseil de Genève on 29 October 2026"}, None, today=TODAY,
                                src={}, get=fake_get, probe=lambda u: 8368.2)
        self.assertEqual(("ch-ge", "Léna Strasser", "S"), (req["country"], req["name"], req["member"]["party"]))
        self.assertEqual(3264.0 + 427, req["from_s"])
        self.assertEqual(235.0, req["to_s"] - req["from_s"])
        self.assertEqual("https://www.grandconseil-ge.ch/video/030406_28.m4v", req["source"]["mp4"])
        self.assertNotEqual("ch-ge", fc.named_country("clip the UK at the Human Rights Council in Geneva on 5 March"))

    def test_trento_is_found_by_halving(self):
        req = self.clip("clip Mariachiara Franzoia in the Consiglio provinciale di Trento on 11 December 2026")
        self.assertEqual(("it-tn", "Mariachiara Franzoia", 500.0, 2225.0), (req["country"], req["name"], req["from_s"], req["to_s"]))
        self.assertEqual("Partito Democratico del Trentino", req["member"]["party"])
        self.assertIsNone(rv.tn_find("Mariachiara Franzoia", datetime.date(2026, 12, 12), get=fake_get))
        self.assertIsNone(rv.tn_find("Mariachiara Franzoia", datetime.date(2026, 12, 30), get=fake_get))

    def test_emilia_romagna(self):
        req = self.clip("clip Simona Larghetti in the Emilia-Romagna assembly on 2 December 2026")
        self.assertEqual(("it-er", "isilive"), (req["country"], req["kind"]))
        self.assertEqual((816, 1151), (int(req["from_s"]), int(req["to_s"])))
        self.assertTrue(req["source"]["mp4"].endswith("/hls/index.m3u8"))
        self.assertEqual("https://assemblea-emr.concilium.tv/video/player/245/20261202171349", req["link"])
        self.assertIn("Emilia-Romagna", req["settings"]["post_credit"])

    def test_sachsen(self):
        req = self.clip("clip Thomas Löser in the Sächsischer Landtag on 5 November 2026")
        self.assertEqual(("de-sn", "isilive", "BÜNDNISGRÜNE"), (req["country"], req["kind"], req["member"]["party"]))
        self.assertEqual((3027.0, 3134.0), (req["from_s"], req["to_s"]))
        self.assertTrue(req["source"]["mp4"].endswith("smil:20261105.smil/playlist.m3u8"))
        self.assertTrue(req["link"].endswith("videoeinzelbeitrag/202611053017"))

    def test_sachsen_sittings_by_date(self):
        rows = rv.sn_sittings(read("sn-overview-1.html"))
        self.assertEqual((datetime.date(2026, 11, 4), "2552"), rows[1])

    def test_sachsen_is_not_sachsen_anhalt(self):
        self.assertEqual("de-st", fc.named_country("clip X in Sachsen-Anhalt"))
        self.assertEqual("de-sn", fc.named_country("clip X in Sachsen"))

    def test_azores(self):
        req = self.clip("clip Berto Messias in the Azores on 25 November 2026")
        self.assertEqual(("pt-az", "isilive", "PS"), (req["country"], req["kind"], req["member"]["party"]))
        self.assertEqual((0.0, 421.0), (req["from_s"], req["to_s"]))
        self.assertTrue(req["source"]["mp4"].endswith("/video.mp4"))
        self.assertIn("video.alra.pt/Asset/Details/", req["link"])

    def test_azores_reads_every_page(self):
        names = [i["name"] for n in (1, 2) for i in rv.az_items(read("az-2026-11-25-%d.html" % n))]
        self.assertEqual(11, len(names))

    def test_azores_nothing_that_day(self):
        with self.assertRaises(ValueError) as e:
            self.clip("clip Berto Messias in the Azores on 26 November 2026")
        self.assertIn("nothing dated 26 November", str(e.exception))

    def test_nordrhein_westfalen(self):
        req = self.clip("clip Markus Wagner in the Landtag NRW on 26 November 2026")
        self.assertEqual(("de-nw", "isilive", "AfD"), (req["country"], req["kind"], req["member"]["party"]))
        self.assertEqual((300.0, 683.0), (req["from_s"], req["to_s"]))
        self.assertIn("(2 speeches: the longest)", req["found"])
        self.assertTrue(req["source"]["mp4"].endswith("/videos/8f9d671d-243d-42cd-a7d4-8a5399a19535/playlist.m3u8"))
        self.assertTrue(req["link"].endswith("&top-redner-id=22624"))

    def test_nordrhein_westfalen_no_sitting(self):
        with self.assertRaises(ValueError) as e:
            self.clip("clip Markus Wagner in Nordrhein-Westfalen on 29 November 2026")
        self.assertIn("no plenary sitting on 29 November", str(e.exception))

    def test_nordrhein_westfalen_speakers(self):
        sp = rv.nw_speakers(read("nw-136.html"))
        self.assertEqual(("André Kuper", "Präsident"), (sp[0]["name"], sp[0]["role"]))
        self.assertGreater(len(sp), 100)

    def test_emilia_romagna_turns_run_together(self):
        sp = [s for s in rv.er_speeches(read("er-245-transcription.json"), {"hls": "h", "link": "l"})
              if s["name"] == "Giancarlo Tagliaferri"]
        self.assertGreater(sp[0]["to_s"] - sp[0]["from_s"], 700)

    def test_emilia_romagna_no_sitting(self):
        with self.assertRaises(ValueError) as e:
            self.clip("clip Simona Larghetti in Emilia-Romagna on 3 December 2026")
        self.assertIn("no plenary sitting on 3 December", str(e.exception))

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


class Salzburg(unittest.TestCase):          # 20 December 2026: the Landtag's Kavedo player names and times every speaker
    HLS = "//vie-media-1.kavedo.com/sbgltg-vod/mp4:16_12_2026_720p_0.mp4/playlist.m3u8"
    ROWS = [
        {"text": "Beginn der Übertragung", "option": "s", "start_sec": "0", "stop_sec": "16818", "empty": "false",
         "streaming_urls": {"720p": HLS}, "link": [""]},
        {"text": "Landtagspräsidentin Dr. Brigitta Pallauf (ÖVP)", "option": "s", "start_sec": "16", "stop_sec": "401",
         "empty": "false", "streaming_urls": {"720p": HLS}, "link": ["https://www.salzburg.gv.at/pol/landtag/abgeordnete/pallauf-brigitta"]},
        {"text": "3.2 Einlauf – Dringlicher Antrag der ÖVP", "option": "t", "start_sec": "421", "stop_sec": "2361",
         "empty": "false", "streaming_urls": {"720p": HLS}, "link": [""]},
        {"text": "Klubvorsitzender LAbg. Hofrat Dr. Markus Maurer MBA (SPÖ)", "option": "s", "start_sec": "1223",
         "stop_sec": "1408", "empty": "false", "streaming_urls": {"720p": HLS}, "link": [""]},
        {"text": "Zuweisungsdebatte Antrag Einforstungsrechtegesetz", "option": "t", "start_sec": "9000", "stop_sec": "9300",
         "empty": "false", "streaming_urls": {"720p": HLS}, "link": [""]},
        {"text": "Landeshauptfrau-Stellvertreterin Marlene Svazek BA (FPÖ)", "option": "s", "start_sec": "3000",
         "stop_sec": "3400", "empty": "false", "streaming_urls": {"720p": HLS}, "link": [""]},
        {"text": "walter", "option": "s", "start_sec": "4294", "stop_sec": "4297", "empty": "false",
         "streaming_urls": {"720p": HLS}, "link": [""]},
        {"text": "Klubvorsitzender LAbg. Hofrat Dr. Markus Maurer MBA (SPÖ)", "option": "s", "start_sec": "5000",
         "stop_sec": "5600", "empty": "false", "streaming_urls": {"720p": HLS}, "link": [""]},
    ]

    def get(self, url, data=None, **_):
        self.assertEqual(rv.SB_INFO, url)
        return json.dumps(self.ROWS) if data == {"date": "16_12_2026", "room": "plenar"} else "[]"

    def test_names_and_parties_without_titles(self):
        got = rv.sb_speeches(self.ROWS)
        self.assertEqual([("Brigitta Pallauf", "ÖVP"), ("Markus Maurer", "SPÖ"), ("Marlene Svazek", "FPÖ"),
                          ("Markus Maurer", "SPÖ")], [(s["name"], s["party"]) for s in got])
        self.assertEqual("https:" + self.HLS, got[0]["url"])

    def test_no_sitting(self):
        self.assertIsNone(rv.sb_find("Maurer", datetime.date(2026, 12, 10), get=self.get))

    def test_a_request(self):
        req = fc.regional_floor({"text": "clip Markus Maurer in the Salzburger Landtag on 16 December 2026"}, None,
                                today=datetime.date(2026, 12, 20), src={}, get=self.get)
        self.assertEqual(("at-sb", "Markus Maurer", "SPÖ"), (req["country"], req["name"], req["member"]["party"]))
        self.assertEqual((5000.0, 5600.0), (req["from_s"], req["to_s"]))
        self.assertIn("2 speeches: the longest", req["found"])
