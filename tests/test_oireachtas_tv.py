"""Oireachtas TV as a clip source (src/oireachtas_tv.py), 1 December 2026.

The playlists and page fragments below are cut down from what Oireachtas TV
served on 1 December 2026 (the Dail, 26 November 2026)."""

import datetime
import sqlite3
import unittest

from src import country_clips as cc
from src import livewatch as lw
from src import oireachtas_tv as otv

DAIL_MASTER = """#EXTM3U
#EXT-X-VERSION:3
#EXT-X-INDEPENDENT-SEGMENTS
#EXT-X-STREAM-INF:BANDWIDTH=7153260,AVERAGE-BANDWIDTH=4541575,RESOLUTION=1280x720,FRAME-RATE=25.000,CODECS="avc1.64001F,mp4a.40.2"
hls_1.m3u8{q}
#EXT-X-STREAM-INF:BANDWIDTH=2809505,AVERAGE-BANDWIDTH=1861882,RESOLUTION=854x480,FRAME-RATE=21.000,CODECS="avc1.4D401E,mp4a.40.2"
hls_4.m3u8{q}
#EXT-X-STREAM-INF:BANDWIDTH=1929580,AVERAGE-BANDWIDTH=1311977,RESOLUTION=640x360,FRAME-RATE=21.000,CODECS="avc1.4D4016,mp4a.40.2"
hls_2.m3u8{q}
#EXT-X-STREAM-INF:BANDWIDTH=141575,AVERAGE-BANDWIDTH=141575,CODECS="mp4a.40.2"
hls_3.m3u8{q}
"""

VOD_PLAYLIST = """#EXTM3U
#EXT-X-VERSION:3
#EXT-X-TARGETDURATION:10
#EXT-X-PLAYLIST-TYPE:VOD
#EXT-X-MEDIA-SEQUENCE:107437
#EXT-X-PROGRAM-DATE-TIME:2026-11-26T12:02:51.381Z
#EXTINF:10.000,
hls_1_107437.ts
#EXT-X-PROGRAM-DATE-TIME:2026-11-26T12:03:01.381Z
#EXTINF:10.000,
hls_1_107438.ts
#EXT-X-PROGRAM-DATE-TIME:2026-11-26T12:03:11.381Z
#EXTINF:10.000,
hls_1_107439.ts
#EXTINF:10.000,
hls_1_107440.ts
#EXT-X-ENDLIST
"""

DAY_PAGE = """
<li data-item="" data-mp4="https://video.oireachtas.ie/dail/34/2026-11-26/leaders-questions_1202/video.mp4"
    data-hls="https://video.oireachtas.ie/dail/34/2026-11-26/leaders-questions_1202/hls.m3u8"
    data-title="Leaders&#39; Questions" data-time="12:02" data-download-link="en/x?video=1&amp;download=1">
<button data-hls="https://video.oireachtas.ie/dail/34/2026-11-26/leaders-questions_1202/hls.m3u8"
    data-mp4="https://video.oireachtas.ie/dail/34/2026-11-26/leaders-questions_1202/video.mp4"
    data-title="Leaders&#39; Questions (Sinn Féin)" data-time="12:02"></button>
<li data-item="" data-hls="https://video.oireachtas.ie/dail/34/2026-11-26/other-members-questions_1238/hls.m3u8"
    data-title="Other Members’ Questions" data-time="12:38">
<li data-hls="https://elsewhere.example/x/hls.m3u8" data-title="not Oireachtas TV" data-time="13:00">
"""

AKN = """<akomaNtoso xmlns="http://docs.oasis-open.org/legaldocml/ns/akn/3.0/CSD13"><debate><meta><references>
<TLCPerson eId="ThomasGould" href="/ie/oireachtas/member/id/Thomas-Gould.D.2016-10-03" showAs="Thomas Gould"/>
<TLCPerson eId="JamesLawless" href="/ie/oireachtas/member/id/James-Lawless.D.2016-10-03" showAs="James Lawless"/>
</references></meta><debateBody>
<debateSection name="question" eId="dbsect_9">
 <speech by="#ThomasGould" eId="spk_1"><from>Deputy Thomas Gould<recordedTime time="2026-11-26T11:50:00+00:00"/></from><p>a</p></speech>
 <speech by="#JamesLawless" eId="spk_2"><from>Deputy James Lawless<recordedTime time="2026-11-26T11:50:00+00:00"/></from><p>b</p></speech>
 <speech by="#ThomasGould" eId="spk_3"><from>Deputy Thomas Gould<recordedTime time="2026-11-26T11:53:00+00:00"/></from><p>c</p></speech>
 <speech by="#JamesLawless" eId="spk_4"><from>Deputy James Lawless<recordedTime time="2026-11-26T11:55:00+00:00"/></from><p>d</p></speech>
</debateSection></debateBody></debate></akomaNtoso>"""


def ts(text):
    return datetime.datetime.fromisoformat(text).timestamp()


class Playlists(unittest.TestCase):
    def test_best_variant_reads_the_master(self):
        master = DAIL_MASTER.format(q="")
        self.assertEqual(otv.best_variant(master), "hls_1.m3u8")
        self.assertEqual(otv.best_variant(master, 480), "hls_4.m3u8")
        self.assertEqual([h for h, _u in otv.variants(master)], [720, 480, 360])   # audio-only left out

    def test_window_honoured(self):
        inside = DAIL_MASTER.format(q="?start=2026-11-26T12:02:00+00:00")
        self.assertTrue(otv.window_honoured(inside))
        self.assertFalse(otv.window_honoured(DAIL_MASTER.format(q="")))     # outside the week: bare
        self.assertFalse(otv.window_honoured(""))

    def test_clock_segments_and_pick(self):
        segs = otv.clock_segments(VOD_PLAYLIST)
        self.assertEqual(len(segs), 4)
        self.assertAlmostEqual(segs[0][0], ts("2026-11-26T12:02:51.381+00:00"))
        self.assertAlmostEqual(segs[3][0], ts("2026-11-26T12:03:21.381+00:00"))   # follows the one before
        lo, hi = otv.span_of(segs)
        self.assertAlmostEqual(hi - lo, 40.0)
        uris, first = otv.pick_segments(segs, ts("2026-11-26T12:03:05+00:00"), ts("2026-11-26T12:03:12+00:00"))
        self.assertEqual(uris, ["hls_1_107438.ts", "hls_1_107439.ts"])
        self.assertAlmostEqual(first, ts("2026-11-26T12:03:01.381+00:00"))

    def test_window_url(self):
        a = datetime.datetime(2026, 11, 26, 12, 2, tzinfo=datetime.timezone.utc)
        b = a + datetime.timedelta(minutes=1)
        self.assertEqual(otv.window_url(otv.live_manifest("dail"), a, b),
                         "https://dail.oireachtas.ie/hls.m3u8?start=2026-11-26T12:02:00Z&end=2026-11-26T12:03:00Z")
        with self.assertRaises(ValueError):
            otv.live_manifest("cr9")


class DayPage(unittest.TestCase):
    def test_items_once_each_from_oireachtas_tv_only(self):
        items = otv.day_items(DAY_PAGE)
        self.assertEqual([i["time"] for i in items], ["12:02", "12:38"])
        self.assertEqual(items[0]["title"], "Leaders' Questions")
        self.assertTrue(items[0]["mp4"].endswith("/video.mp4"))

    def test_links_and_clock(self):
        self.assertEqual(otv.parse_link("https://www.oireachtas.ie/en/oireachtas-tv/video-on-demand/dail/2026-11-26/"),
                         ("dail", "2026-11-26"))
        self.assertEqual(otv.parse_link("https://www.oireachtas.ie/en/oireachtas-tv/video-on-demand/seanad/2026-11-26"),
                         ("seanad", "2026-11-26"))
        self.assertEqual(otv.parse_link("https://parliamentlive.tv/Event/Index/x"), (None, None))
        # Irish time: GMT in winter, IST (UTC+1) in summer.
        self.assertEqual(otv.clock("2026-11-26", "12:03:10"), ts("2026-11-26T12:03:10+00:00"))
        self.assertEqual(otv.clock("2026-07-01", "12:03"), ts("2026-07-01T11:03:00+00:00"))
        self.assertIsNone(otv.clock("2026-11-26", "noon"))
        self.assertEqual(otv.post_link("dail", ts("2026-11-26T12:03:10+00:00")),
                         "https://www.oireachtas.ie/en/oireachtas-tv/video-on-demand/dail/2026-11-26/")
        # The day page: no query string, which www.oireachtas.ie's robots.txt refuses.
        self.assertNotIn("?", otv.vod_day_url("dail", "2026-11-26"))


def fake_fetch(pages):
    def fetch(url):
        for key, text in pages.items():
            if url.startswith(key):
                return text
        raise AssertionError("unexpected fetch " + url)
    return fetch


ITEM = "https://video.oireachtas.ie/dail/34/2026-11-26/leaders-questions_1202/"
PAGES = {
    otv.vod_day_url("dail", "2026-11-26"): DAY_PAGE,
    ITEM + "hls.m3u8": DAIL_MASTER.format(q=""),
    ITEM + "hls_1.m3u8": VOD_PLAYLIST,
    "https://video.oireachtas.ie/dail/34/2026-11-26/other-members-questions_1238/hls.m3u8": DAIL_MASTER.format(q=""),
    "https://video.oireachtas.ie/dail/34/2026-11-26/other-members-questions_1238/hls_1.m3u8": "#EXTM3U\n",
}


class Sources(unittest.TestCase):
    def test_the_archive_item_that_holds_the_time(self):
        t = ts("2026-11-26T12:03:05+00:00")
        src = otv.source_for("dail", "2026-11-26", t, t + 5, fetch=fake_fetch(PAGES))
        self.assertEqual(src["kind"], "vod")
        self.assertEqual(src["playlist"], ITEM + "hls_1.m3u8")

    def test_a_window_opened_just_before_an_item_gets_that_item(self):
        # 3 December 2026: a speech found in words opens its window a margin
        # before the item's start; the item holding most of it is the one wanted,
        # not the debate before (or nothing).
        a, b = ts("2026-11-26T12:02:40+00:00"), ts("2026-11-26T12:03:20+00:00")
        src = otv.source_for("dail", "2026-11-26", a, b, fetch=fake_fetch(PAGES), now=b + 30 * 86400)
        self.assertEqual(src["kind"], "vod")
        self.assertEqual(src["playlist"], ITEM + "hls_1.m3u8")

    def test_the_live_window_when_the_archive_has_nothing(self):
        t = ts("2026-11-26T15:00:00+00:00")
        pages = dict(PAGES, **{"https://dail.oireachtas.ie/hls.m3u8?start=": DAIL_MASTER.format(q="?start=x")})
        src = otv.source_for("dail", "2026-11-26", t, t + 60, fetch=fake_fetch(pages), now=t + 3600)
        self.assertEqual(src["kind"], "live")
        self.assertTrue(src["url"].startswith("https://dail.oireachtas.ie/hls.m3u8?start=2026-11-26T15:00:00Z"))
        # More than a week back the live window is not asked at all.
        self.assertIsNone(otv.source_for("dail", "2026-11-26", t, t + 60, fetch=fake_fetch(PAGES),
                                         now=t + 30 * 86400))

    def test_speech_times_and_windows(self):
        got = otv.speech_times(AKN)
        gould = got[("dbsect_9", "Thomas-Gould.D.2016-10-03")]
        # each turn ends at the next LATER recorded time, not the repeated 11:50
        self.assertEqual(gould, [(ts("2026-11-26T11:50:00+00:00"), ts("2026-11-26T11:53:00+00:00")),
                                 (ts("2026-11-26T11:53:00+00:00"), ts("2026-11-26T11:55:00+00:00"))])
        wins = otv.turn_windows(gould)
        self.assertEqual(len(wins), 1)                      # the two turns' windows overlap: one fetch
        self.assertEqual(wins[0][0], ts("2026-11-26T11:49:00+00:00"))
        self.assertEqual(wins[0][1], ts("2026-11-26T11:57:00+00:00"))
        long = otv.turn_windows([(0.0, 5000.0)])
        self.assertEqual(long[0][1] - long[0][0], otv.MAX_WINDOW_S)


class Fetch(unittest.TestCase):
    def test_archive_window_is_copied_by_its_clock(self):
        import os
        import shutil
        import subprocess
        import tempfile
        ff = shutil.which("ffmpeg")
        if not ff:
            self.skipTest("no ffmpeg")
        tmp = tempfile.mkdtemp()
        try:
            segs = {}
            for n in range(3):                              # three 2-second muxed segments, as Oireachtas TV's
                path = os.path.join(tmp, "s%d.ts" % n)
                subprocess.run([ff, "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=size=320x180:rate=25",
                                "-f", "lavfi", "-i", "sine=frequency=440", "-t", "2", "-c:v", "libx264",
                                "-c:a", "aac", "-output_ts_offset", str(n * 2), path], check=True)
                segs["https://video.oireachtas.ie/x/s%d.ts" % n] = open(path, "rb").read()
            t0 = ts("2026-11-26T12:00:00+00:00")
            src = {"kind": "vod", "playlist": "https://video.oireachtas.ie/x/hls_1.m3u8",
                   "segments": [(t0 + 2 * n, 2.0, "s%d.ts" % n) for n in range(3)]}
            out = os.path.join(tmp, "w.mp4")
            first = otv.fetch_clock_window(src, t0 + 2.5, t0 + 3.0, out, ff, margin=0.0,
                                           fetch_bytes=lambda u: segs[u])
            self.assertEqual(first, t0 + 2)                 # the file starts on its first segment's clock
            self.assertTrue(os.path.getsize(out) > 0)
            with self.assertRaises(RuntimeError):
                otv.fetch_clock_window(src, t0 + 60, t0 + 61, out, ff, margin=0.0, fetch_bytes=lambda u: segs[u])
        finally:
            shutil.rmtree(tmp)


class Locator(unittest.TestCase):
    def test_locate_ie_gives_the_item_and_offset(self):
        class Client:
            def get_text(self, url, feed, slug, archive=True):
                return fake_fetch(PAGES)(url)
        t = ts("2026-11-26T12:04:00+00:00")
        row = {"speech_id": "dail/2026-11-26/dbsect_9/X", "date": "2026-11-26", "house": "dail",
               "time": [[t, t + 120]]}
        spans = cc.locate("ie", row, Client())
        self.assertEqual(spans[0]["media"], ITEM + "hls_1.m3u8")
        first = ts("2026-11-26T12:02:51.381+00:00")
        self.assertAlmostEqual(spans[0]["start"], t - otv.LEAD_S - first)
        with self.assertRaises(LookupError):
            cc.locate("ie", dict(row, time=[]), Client())

    def test_day_rows_keep_text_and_times(self):
        akn = AKN.replace('name="question"', 'name="debate"').replace(
            "<p>a</p>", "<p>" + "We must protect the unborn child and oppose abortion in every case. " * 12 + "</p>")

        class Client:
            def get_text(self, url, feed, slug, archive=True):
                if "/dail/" in url:
                    return akn
                raise OSError("HTTP Error 403")             # no Seanad record that day
        rows = otv.day_rows("2026-11-26", Client(), log=lambda *a: None)
        self.assertEqual([r["speaker"] for r in rows], ["Thomas Gould"])  # on our ground; Lawless's "b, d" is not
        self.assertEqual(rows[0]["house"], "dail")
        self.assertEqual(len(rows[0]["time"]), 2)
        self.assertTrue(cc.candidates(rows)[0]["passage"])

    def test_ireland_is_open_with_its_credit(self):
        src = cc.load_sources()
        self.assertIsNone(cc.gate(src, "ie"))
        self.assertIn("reproduced under licence", src["ie"]["credit"])
        with self.assertRaises(ValueError):
            cc.store_rows(sqlite3.connect(":memory:"), "ie", date="2026-11-26")   # no text stored: --live


class Speakers(unittest.TestCase):
    PEOPLE = [{"id": "Mary-Lou-McDonald.D.2011-03-09", "name": "Mary Lou McDonald", "last": "McDonald",
               "party": "Sinn Féin", "house": "dail", "seat": ""},
              {"id": "Aodhan-ORiordain.D.2011-03-09", "name": "Aodhán Ó Ríordáin", "last": "Ó Ríordáin",
               "party": "Labour Party", "house": "dail", "seat": ""},
              {"id": "A", "name": "Michael Murphy", "last": "Murphy", "party": "Fine Gael", "house": "dail", "seat": ""},
              {"id": "B", "name": "Catherine Murphy", "last": "Murphy", "party": "Social Democrats", "house": "dail",
               "seat": ""}]

    def test_ceann_comhairle_calls(self):
        m = lw.match_member("Deputy McDonald.".split(), self.PEOPLE)
        self.assertEqual(m["id"], "Mary-Lou-McDonald.D.2011-03-09")
        m = lw.match_member("Deputy Aodhan O Riordain".split(), self.PEOPLE)     # Whisper drops the fadas
        self.assertEqual(m["id"], "Aodhan-ORiordain.D.2011-03-09")
        self.assertIsNone(lw.match_member("Deputy Murphy.".split(), self.PEOPLE))  # two Murphys: no guess
        self.assertEqual(lw.match_member("Deputy Catherine Murphy".split(), self.PEOPLE)["id"], "B")
        self.assertEqual(lw.match_member("the Minister of State, Deputy McDonald".split(), self.PEOPLE)["id"],
                         "Mary-Lou-McDonald.D.2011-03-09")

    def test_who_and_post(self):
        self.assertEqual(lw.who_of(self.PEOPLE[0]), "Sinn Féin TD Mary Lou McDonald")
        self.assertEqual(lw.who_of(dict(self.PEOPLE[0], house="seanad")), "Sinn Féin Senator Mary Lou McDonald")
        text = lw.post_text(self.PEOPLE[0], "dail", "Health Bill", "Words as spoken.", "https://x",
                            credit="Video: Oireachtas TV")
        self.assertIn("in the Dáil today", text)
        self.assertTrue(text.endswith("Video: Oireachtas TV"))


class LiveConfig(unittest.TestCase):
    def test_irish_settings_and_members(self):
        import importlib.util
        import os
        spec = importlib.util.spec_from_file_location(
            "live_clip", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools", "live_clip.py"))
        lc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(lc)
        cfg = lc.settings("ie")
        self.assertEqual(cfg["posts"], "plain")
        self.assertIn("reproduced under licence", cfg["credit"])
        self.assertEqual(lc.ie_watches("2026-12-02", {"watches": [{"date": "2026-12-02", "house": "Seanad"},
                                                                  {"date": "2026-12-03"}]}),
                         [{"date": "2026-12-02", "house": "seanad"}])
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE ie_members (member_code TEXT, name TEXT, party TEXT, represents TEXT, "
                     "last_name TEXT, house TEXT, end_date TEXT)")
        conn.execute("INSERT INTO ie_members VALUES ('X.D', 'Mary Lou McDonald', 'Sinn Féin', 'Dublin Central', "
                     "'McDonald', 'dail', NULL)")
        conn.execute("INSERT INTO ie_members VALUES ('Y.D', 'Gone Member', 'Fianna Fáil', 'Cork', 'Member', 'dail', "
                     "'2024-11-08')")
        got = lc.people_for(conn, "dail")
        self.assertEqual([p["id"] for p in got], ["X.D"])
        self.assertEqual(got[0]["last"], "McDonald")
        self.assertEqual(lc.score_of(conn, got[0], 1), {})          # no Irish placements yet


if __name__ == "__main__":
    unittest.main()
