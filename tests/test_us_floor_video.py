"""Colorado's House and Senate (Sliq Harmony) and the Texas Senate (its own archive) by name and day
(src/us_floor_video.py, src/file_clips.us_heard_floor), on replies read 7 December 2026."""

import datetime
import json
import os
import unittest

from src import file_clips as fc
from src import heard
from src import us_floor_video as uv

FX = os.path.join(os.path.dirname(__file__), "fixtures", "us_floor_video")
TODAY = datetime.date(2026, 12, 7)


def read(name):
    with open(os.path.join(FX, name), encoding="utf-8") as fh:
        return fh.read()


def get(url):
    if url == uv.day_url("us-co-house", datetime.date(2026, 5, 12)):
        return read("co-20260512.json")
    if url.endswith("GetStreamData?id=18877"):
        return read("co-stream-18877.json")
    if url.endswith("GetStreamData?id=18876") or url.endswith("GetStreamData?id=18878"):
        return read("co-stream-18877.json").replace("18877", url[-5:])
    if url == uv.tx_month_url(datetime.date(2025, 8, 27)):
        return read("tx-arch-2025-08.html")
    if url.startswith(uv.TX_SEN + "videoplayer.php?vid="):
        vid = url.split("vid=")[1].split("&")[0]
        return read("tx-player-22548.html").replace("22548", vid)
    raise OSError("404 " + url)


def said(text, at=0.0, step=0.5):
    return [(at + n * step, w) for n, w in enumerate(text.split())]


FLOOR = said("the house will come to order the chair recognizes representative smith thank you madam speaker "
             + "this bill protects families " * 30 + "the chair recognizes representative jones")


class Colorado(unittest.TestCase):
    def test_floor_sessions_only(self):
        doc = __import__("json").loads(read("co-20260512.json"))
        self.assertEqual([(18877, "Colorado House 2026 Legislative Day 119")], uv.floor_events("us-co-house", doc))
        self.assertEqual([18876, 18878], [i for i, _t in uv.floor_events("us-co-sen", doc)])

    def test_sitting(self):
        got = uv.sitting("us-co-house", datetime.date(2026, 5, 12), get=get)
        self.assertEqual(1, len(got))
        self.assertTrue(got[0][0].endswith("_18877_20.mp4/playlist.m3u8"))
        self.assertEqual(34220.0, got[0][1])

    def test_queued_then_found(self):
        asked = []

        def ask(key, source, label, tag=None, seconds=None):
            asked.append((key, source["url"], seconds))
            raise heard.Queued("Queued: %s" % label)
        text = "clip Jane Smith in the Colorado House on 12 May"
        with self.assertRaises(heard.Queued):
            fc.us_heard_floor({"text": text}, None, today=TODAY, get=get, heard_words=lambda k: None, ask=ask)
        self.assertEqual([("us-co-house-2026-05-12-0", 34220.0)], [(k, s) for k, _u, s in asked])
        req = fc.us_heard_floor({"text": text}, None, today=TODAY, get=get, src={},
                                heard_words={"us-co-house-2026-05-12-0": FLOOR}.get)
        self.assertEqual(("isilive", "us-co-house"), (req["kind"], req["country"]))
        self.assertTrue(req["source"]["mp4"].endswith("playlist.m3u8"))
        self.assertTrue(req["to_s"] > req["from_s"] + 30)
        self.assertIn("Colorado House of Representatives, 12 May 2026", req["found"])

    def test_not_heard_by_name(self):
        with self.assertRaises(ValueError) as e:
            fc.us_heard_floor({"text": "clip Ann Brown in the Colorado House on 12 May"}, None, today=TODAY,
                              get=get, src={}, heard_words={"us-co-house-2026-05-12-0": FLOOR}.get)
        self.assertIn("couldn't hear Ann Brown", str(e.exception))


class TexasHouse(unittest.TestCase):
    """Its list of floor videos as GitHub's US runner read it, 14 December 2026 (tx-house-events.json, cut)."""

    def get(self, url):
        called = url.split("/")[6]
        rows = json.loads(read("tx-house-events.json"))
        self.assertTrue(url.startswith("https://www.house.texas.gov/api/GetVideoEvents/89/"), url)
        if called not in rows:
            raise OSError("HTTP Error 400: Bad Request")
        return json.dumps(rows[called])

    def test_two_sittings_in_a_day_by_the_clock(self):
        got = uv.sitting("us-tx-house", datetime.date(2025, 5, 30), get=self.get)
        self.assertEqual(2, len(got))
        self.assertTrue(all(u.startswith("https://d1dy8tgr1yfs03.cloudfront.net/") and s > 0 for u, s, _t in got))

    def test_a_day_in_two_special_sessions(self):
        self.assertEqual(2, len(uv.sitting("us-tx-house", datetime.date(2025, 8, 15), get=self.get)))

    def test_no_sitting_and_no_answer(self):
        self.assertEqual([], uv.sitting("us-tx-house", datetime.date(2025, 8, 2), get=self.get))

        def refused(_url):
            raise OSError("not read")
        with self.assertRaises(OSError):
            uv.sitting("us-tx-house", datetime.date(2025, 8, 15), get=refused)

    def floor(self, name, *calls):
        """The chair's words of 31 May 2025, as the Mini heard them, round the calls given."""
        words, t = [], 0.0
        for said in calls + ("Page one. The chair recognizes Representative Barry.",):
            for w in said.split() + ["Members,", "I", "move", "adoption."] * 12:
                words.append((t, w))
                t += 0.4
        return fc.us_heard_floor({"text": "clip %s in the Texas House on 31 May 2025" % name}, None, today=TODAY,
                                 get=self.get, src={}, heard_words=lambda _k: words)

    MONTGOMERY = "The chair recognizes Representative Bell of Montgomery to explain the report."
    BARRY = "The chair recognizes Representative Barry."
    KAUFMAN = "The chair recognizes Mr. Bell of Kaufman for a motion."

    def test_by_name(self):
        req = self.floor("Ryan Guillen", "The chair recognizes Representative Guillen to explain the report.")
        self.assertIn("Texas House of Representatives, 31 May 2025", req["found"])
        self.assertTrue(req["source"]["mp4"].endswith("/22353/index.m3u8"))
        self.assertNotIn("another member", req["found"])

    def test_two_members_of_one_surname(self):
        self.assertIn('"Bell of Montgomery"', self.floor("Keith Bell", self.MONTGOMERY)["found"])
        with self.assertRaises(ValueError) as e:
            self.floor("Keith Bell", self.MONTGOMERY, self.BARRY, self.KAUFMAN)
        self.assertIn("Bell of Kaufman, Bell of Montgomery", str(e.exception))
        req = self.floor("Keith Bell of Kaufman", self.MONTGOMERY, self.BARRY, self.KAUFMAN)
        self.assertGreater(req["from_s"], 20)
        self.assertEqual("Keith Bell", req["name"])
        with self.assertRaises(ValueError):
            self.floor("Keith Bell of Kaufman", self.MONTGOMERY)

    def test_the_relay_may_read_its_list_and_nothing_else_of_it(self):
        from src import us_relay
        self.assertTrue(us_relay.allowed(uv.TXH_LIST % (89, "R")))
        self.assertFalse(us_relay.allowed("https://d1dy8tgr1yfs03.cloudfront.net/22353/index.m3u8"))


class TexasSenate(unittest.TestCase):
    def test_legislature(self):
        self.assertEqual(89, uv.tx_legislature(datetime.date(2025, 8, 27)))
        self.assertEqual(89, uv.tx_legislature(datetime.date(2026, 3, 1)))
        self.assertEqual(90, uv.tx_legislature(datetime.date(2027, 1, 12)))

    def test_parts_in_order_hearings_left_out(self):
        got = uv.tx_sessions(read("tx-arch-2025-08.html"), datetime.date(2025, 8, 27))
        self.assertEqual(["Senate Session (Part I)", "Senate Session (Part II)", "Senate Session (Part III)"],
                         [p for _v, p in got])

    def test_sitting(self):
        got = uv.sitting("us-tx-sen", datetime.date(2025, 8, 27), get=get)
        self.assertEqual(["https://dattbya41tgue.cloudfront.net/%s/index.m3u8" % v for v in (22538, 22542, 22543)],
                         [u for u, _s, _t in got])

    def test_no_session_that_day(self):
        with self.assertRaises(ValueError) as e:
            fc.us_heard_floor({"text": "clip Joan Huffman in the Texas Senate on 2 August 2025"}, None,
                              today=TODAY, get=get, src={}, heard_words=lambda k: None)
        self.assertIn("no floor session on 2 August", str(e.exception))

    def test_other_chambers_left_alone(self):
        self.assertIsNone(fc.us_heard_floor({"text": "clip Smith in the Indiana House on 27 August"}, None))
        self.assertIsNone(fc.us_heard_floor({"text": "clip Smith in the Louisiana Senate on 28 May"}, None))


class MissouriAndDelaware(unittest.TestCase):
    """house.mo.gov's and legis.delaware.gov's Harmony sites, measured 8 December 2026: floor sessions only."""

    def test_floor_sessions_only(self):
        mo = __import__("json").loads(read("mo-20260312.json"))
        self.assertEqual([14592], [i for i, _t in uv.floor_events("us-mo-house", mo)])
        de = __import__("json").loads(read("de-20260312.json"))
        self.assertEqual([5952], [i for i, _t in uv.floor_events("us-de-house", de)])
        self.assertEqual([5954], [i for i, _t in uv.floor_events("us-de-sen", de)])

    def test_named(self):
        from src import file_clips as fc
        self.assertEqual("us-mo-house", fc.named_country("clip Jo Smith in the Missouri House on 12 March"))
        self.assertEqual("us-de-sen", fc.named_country("clip Jo Smith in the Delaware Senate on 12 March"))
        self.assertIn("us-de-house", uv.HOUSES)

    def test_west_virginia_senate(self):
        wv = __import__("json").loads(read("wv-20260312.json"))
        self.assertEqual([59033, 59035, 59036], [i for i, _t in uv.floor_events("us-wv-sen", wv)])
        from src import file_clips as fc
        self.assertEqual("us-wv-sen", fc.named_country("clip Jo Smith in the West Virginia Senate on 12 March"))

    def test_pennsylvania(self):
        pa = __import__("json").loads(read("pa-20260505.json"))
        self.assertEqual([1001], [i for i, _t in uv.floor_events("us-pa-house", pa)])
        self.assertEqual([1002], [i for i, _t in uv.floor_events("us-pa-sen", pa)])

    def test_maine_iowa_arkansas_new_mexico(self):
        js = lambda f: __import__("json").loads(read(f))
        self.assertEqual([28239], [i for i, _t in uv.floor_events("us-me-house", js("me-20260310.json"))])
        self.assertEqual([28238], [i for i, _t in uv.floor_events("us-me-sen", js("me-20260310.json"))])
        self.assertEqual([37808, 37812], [i for i, _t in uv.floor_events("us-ia-house", js("ia-20260310.json"))])
        self.assertEqual(5, len(uv.floor_events("us-ia-sen", js("ia-20260310.json"))))
        self.assertEqual([31357], [i for i, _t in uv.floor_events("us-ar-sen", js("ar-20260415.json"))])
        self.assertEqual(3, len(uv.floor_events("us-nm-house", js("nm-20260212.json"))))
        self.assertEqual(2, len(uv.floor_events("us-nm-sen", js("nm-20260212.json"))))

    def test_north_dakota_on_its_own_domain(self):
        nd = __import__("json").loads(read("nd-20250415.json"))
        self.assertEqual([34069], [i for i, _t in uv.floor_events("us-nd-house", nd)])
        self.assertEqual([34077], [i for i, _t in uv.floor_events("us-nd-sen", nd)])
        self.assertEqual("https://video.ndlegis.gov/en/api/PowerBrowserData/GetStreamData?id=34069",
                         uv.stream_url("us-nd-house", 34069))

    def test_arizona_archive(self):
        day = datetime.date(2026, 3, 11)
        posted = []

        def get(url, data=None):
            posted.append((url, data))
            return read("az-%s-20260311.html" % ("house" if b"6656" in data else "sen"))
        got = uv.sitting("us-az-house", day, get=get)
        self.assertEqual(1, len(got))
        self.assertTrue(got[0][0].startswith("https://m-download.invintus.com/6361162879/"))
        self.assertIn(b"trip-start=2026-03-11", posted[0][1])
        self.assertEqual("03/11/2026 - Senate Floor Session", uv.sitting("us-az-sen", day, get=get)[0][2])
        self.assertEqual([], uv.az_sessions(read("az-sen-20260311.html"), "us-az-sen", datetime.date(2026, 3, 10)))

    def test_wisconsin_eye(self):
        day = datetime.date(2026, 3, 17)
        asked = []

        def event(body):
            asked.append(__import__("json").loads(body))
            return __import__("json").dumps({"data": {"private": False, "title": "Wisconsin State Senate Floor Session",
                                                      "downloadLinks": {"videoDownloadURI": "https://m-download.invintus"
                                                                        ".com/2789595964/x.mp4"}}})
        get = lambda url: read("wi-20260317.json")
        self.assertEqual(["https://m-download.invintus.com/2789595964/x.mp4"],
                         [u for u, _s, _t in uv.wi_sitting("us-wi-sen", day, get, event=event)])
        self.assertEqual([{"clientID": "2789595964", "eventID": "2026031039", "showDownloadLinks": True}], asked)
        self.assertEqual([], uv.wi_sitting("us-wi-asm", day, get, event=event))

    def test_a_states_house_of_representatives_is_not_canberras(self):
        from src import file_clips as fc
        self.assertEqual("us-me-house", fc.named_country("clip Jo Smith in the Maine House of Representatives on 12 March"))
        self.assertEqual("au", fc.named_country("clip Jo Smith in the House of Representatives on 12 March"))
        self.assertEqual("au", fc.named_country("clip Jo Smith in the Australian House of Representatives"))


class ConnecticutRhodeIslandArkansasHouse(unittest.TestCase):
    """CT-N's player pages, Capitol TV's show list and the Arkansas House on Sliq (8 December 2026)."""

    def test_ct_page(self):
        got = uv.ct_page(read("ct-player-26421.html"))
        self.assertEqual((datetime.date(2026, 4, 29), "Connecticut House of Representatives April 29th Session"), got[:2])
        self.assertTrue(got[2].startswith("https://video.ct-n.com/vod/_definst_/OD2026APR27/mp4:HOUSE"))
        self.assertIsNone(uv.ct_page("<title>CT-N Video Player: </title>"))

    def test_ct_steps_to_the_day_and_reads_around_it(self):
        pages = {n: read("ct-player-%d.html" % n) for n in (26421, 26422, 26423)}
        other = read("ct-player-26423.html")      # a committee page: its date moved by the id

        def page(n):
            if n in pages:
                return pages[n]
            day = datetime.date(2026, 4, 29) + datetime.timedelta(days=(n - 26421) // 8)
            return other.replace("4/30/2026", "%d/%d/%d" % (day.month, day.day, day.year))
        asked = []

        def get(url):
            n = int(url.rsplit("=", 1)[1])
            asked.append(n)
            return page(n)
        self.assertEqual(26421, uv.ct_guess(datetime.date(2026, 4, 29)))
        got = uv.sitting("us-ct-sen", datetime.date(2026, 4, 29), get=get)
        self.assertEqual(["Connecticut State Senate April 29th Session"], [t for _u, _s, t in got])
        self.assertIn("SENATE", got[0][0])
        self.assertEqual(["Connecticut House of Representatives April 29th Session"],
                         [t for _u, _s, t in uv.sitting("us-ct-house", datetime.date(2026, 4, 29), get=get)])
        self.assertLess(len(set(asked)), 40)

    def test_ct_guess_beyond_the_anchors(self):
        self.assertEqual(26500 + 80, uv.ct_guess(datetime.date(2026, 5, 25)))
        self.assertEqual(25900 - 80, uv.ct_guess(datetime.date(2026, 1, 31)))

    def test_rhode_island_show_list(self):
        page = read("ri-home-excerpt.html")
        self.assertEqual([("12318", "Rhode Island Senate: 6-9-2026")], uv.ri_shows(page, "us-ri-sen", datetime.date(2026, 6, 9)))
        self.assertEqual([("12465", "House of Representatives: 12-1-2026")],
                         uv.ri_shows(page, "us-ri-house", datetime.date(2026, 12, 1)))
        self.assertEqual([], uv.ri_shows(page, "us-ri-house", datetime.date(2026, 6, 10)))   # Finance only
        self.assertEqual("https://capitoltvri.cablecast.tv/vod/12317-v2/vod.m3u8",
                         uv.sitting("us-ri-house", datetime.date(2026, 6, 9), get=lambda u: page)[0][0])

    def test_rhode_island_heard_from_its_audio_file(self):
        self.assertEqual("https://capitoltvri.cablecast.tv/vod/12317-v2/1080p_audio.mp4",
                         uv.hear_url("https://capitoltvri.cablecast.tv/vod/12317-v2/vod.m3u8"))
        self.assertEqual("https://x.sliq.net/a/playlist.m3u8", uv.hear_url("https://x.sliq.net/a/playlist.m3u8"))

    def test_connecticut_chair_calls_by_title_alone(self):   # CT-N, Senate, 29 April 2026
        from src import es_youtube as yt
        ws = said("Through you Madam President. Thank you, Senator Wong. Senator Cohen. Thank you, Madam President. "
                  + "Sections 1 and 2 deal with accessible parking placards. " * 20
                  + "Thank you, Senator Cohen. Senator Hwang. Thank you, Madam President.")
        got = yt.turns_en(ws, "Christine Cohen", marker=uv.marker("us-ct-sen"))
        self.assertEqual(1, len(got))
        self.assertEqual([], yt.turns_en(ws, "Tony Wong", marker=uv.marker("us-ct-sen")))   # thanked, not called
        self.assertEqual(1, len(yt.turns_en(ws, "Tony Hwang", marker=uv.marker("us-ct-sen"))))
        self.assertIsNone(uv.marker("us-ar-house"))

    def test_rhode_island_speaker_says_please(self):           # Capitol TV, House, 9 June 2026
        from src import es_youtube as yt
        ws = said("Thank you, Chair McIntyre. Representative Knight, please. Thank you, Mr. Speaker. I rise in strong "
                  + "opposition to this amendment. " * 20 + "Any opposed, please vote red. Representative Sanchez, "
                  + "please vote. Thank you, Representative Knight. Representative Dawson, please. Thank you, Mr. Speaker.")
        mark = uv.marker("us-ri-house")
        self.assertEqual(1, len(yt.turns_en(ws, "Brian Knight", marker=mark)))
        self.assertEqual([], yt.turns_en(ws, "Anthony Sanchez", marker=mark))
        self.assertEqual(1, len(yt.turns_en(ws, "Brian Dawson", marker=mark)))

    def test_arkansas_house_meeting(self):
        ar = __import__("json").loads(read("ar-20260415.json"))
        self.assertEqual(["House Meeting"], [t for _i, t in uv.floor_events("us-ar-house", ar)])

    def test_named(self):
        self.assertEqual("us-ct-sen", fc.named_country("clip Martin Looney in the Connecticut Senate on 29 April"))
        self.assertEqual("us-ri-house", fc.named_country("clip Joe Shekarchi in the Rhode Island House on 9 June"))
        self.assertEqual("us-ar-house", fc.named_country("clip Jo Smith in the Arkansas House on 14 April"))
        for cc in ("us-ct-sen", "us-ct-house", "us-ri-sen", "us-ri-house", "us-ar-house"):
            self.assertIn(cc, uv.HOUSES)


class MassachusettsNebraska(unittest.TestCase):
    """Session lists read through a GitHub runner (src/us_relay.py); pages of 10 December 2026."""

    def ma(self, url):
        if url.startswith("https://malegislature.gov/Events/Sessions/List/"):
            return read("ma-list-excerpt.html")
        if url.endswith("/Detail/7751"):
            return read("ma-session-7751.html")
        raise OSError("404 " + url)

    def test_ma_sessions_by_chamber(self):
        page = read("ma-list-excerpt.html")
        self.assertEqual(["/Events/Sessions/Detail/7751"], uv.ma_events(page, "us-ma-sen"))
        self.assertEqual(["/Events/Sessions/Detail/7752", "/Events/Sessions/Detail/7753"],
                         uv.ma_events(page, "us-ma-house"))

    def test_ma_parts_in_order(self):
        got = uv.sitting("us-ma-sen", datetime.date(2026, 7, 23), get=self.ma)
        self.assertEqual(["Senate Session of July 23, 2026 (Part %d)" % n for n in range(1, 6)], [t for _u, _s, t in got])
        self.assertTrue(got[0][0].endswith("/Senate/July/23Session%20072326%20%28Caption%29%20PT-1.mp4"))
        self.assertEqual(5671.0, got[0][1])

    def test_ma_a_day_on_a_later_days_page(self):
        self.assertIn("/07-22-2026/07-24-2026", uv.ma_list_url(datetime.date(2026, 7, 22)))
        self.assertEqual(["Senate Session of July 22, 2026"],
                         [t for _u, _s, t in uv.sitting("us-ma-sen", datetime.date(2026, 7, 22), get=self.ma)])

    def test_nebraska(self):
        got = uv.sitting("us-ne", datetime.date(2026, 4, 9), get=lambda u: read("ne-20260409.json"))
        self.assertEqual(["Legislative Morning Session", "Legislative Afternoon Session"], [t for _u, _s, t in got])
        self.assertTrue(got[0][0].endswith("/50030201/master.m3u8"))
        self.assertEqual([], uv.sitting("us-ne", datetime.date(2026, 4, 8), get=lambda u: read("ne-20260409.json")))

    def test_nebraska_the_thanked_senator_is_not_the_one_called(self):      # 9 April 2026
        from src import es_youtube as yt
        ws = said("Thank you, Mr. President. Thank you, Senator Storm. Senator Kauth, you're recognized to speak. "
                  + "I rise in support of this bill. " * 20 + "Thank you, Senator Kauth. Senator Von Gillern, "
                  + "you are recognized to speak. " + "I do too. " * 20)
        mark = uv.marker("us-ne")
        self.assertEqual([], yt.turns_en(ws, "Jared Storm", marker=mark))
        self.assertEqual(1, len(yt.turns_en(ws, "Kathleen Kauth", marker=mark)))
        self.assertEqual(1, len(yt.turns_en(ws, "Brad von Gillern", marker=mark)))

    def test_massachusetts_and_new_jersey_chairs(self):       # heard 11 December 2026
        from src import es_youtube as yt
        for cc, text, yes, no in (
                ("us-ma-house", "Court officers will clear the aisles. Mr. Cusack of Braintree. Thank you, Madam "
                 "Speaker, and through you. " + "This measure recognizes the need. " * 20 + "Thank you, Madam Speaker. "
                 "Thank you, Mr. Cusack. The chair recognizes Ms. Gregoire of Marlboro. Thank you, Madam Speaker. "
                 + "This is a good bill. " * 20, ("Mark Cusack", "Danielle Gregoire"), ("Anne Need",)),
                ("us-ma-sen", "Thank you, Senator Brady. Senator Fattman. Thank you, Madam President. "
                 + "I rise to oppose it. " * 20, ("Ryan Fattman",), ("Michael Brady",)),
                ("us-nj-sen", "Senator Stack, why do you rise? Thank you, Senate President. " + "On the desk is a list. "
                 * 20 + "Thank you, Senator Stack. Senator Johnson. Thank you, Senate President. " + "It is good. " * 20,
                 ("Brian Stack", "Gordon Johnson"), ("Nicholas Scutari",))):
            ws, mark = said(text), uv.marker(cc)
            for name in yes:
                self.assertEqual(1, len(yt.turns_en(ws, name, marker=mark)), name)
            for name in no:
                self.assertEqual([], yt.turns_en(ws, name, marker=mark), name)

    def test_colorado_and_new_mexico_chairs(self):       # heard 11 December 2026
        from src import es_youtube as yt
        for cc, text, yes, no in (
                ("us-co-sen", "The ayes have it. Senator Bridges. Thank you, Madam Chair. " + "The bill says no loans. " * 20
                 + "Senator Wallace. Thank you Mr. President. " + "The committee had a bill. " * 20,
                 ("Jeff Bridges", "Angela Wallace"), ()),
                ("us-nm-sen", "Thank you, Senator Pope. Senator Figueroa. Thank you, Mr. President. " + "I also rise. " * 20
                 + "Let's please welcome them. Senator Padilla. I thank you very much, Mr. President. " + "It is good. " * 20,
                 ("Natalie Figueroa", "Michael Padilla"), ("Harold Pope",))):
            ws, mark = said(text), uv.marker(cc)
            for name in yes:
                self.assertEqual(1, len(yt.turns_en(ws, name, marker=mark)), name)
            for name in no:
                self.assertEqual([], yt.turns_en(ws, name, marker=mark), name)

    def test_new_mexico_house(self):        # heard 11 December 2026 (the House of 12 February)
        from src import es_youtube as yt
        rest = "Mr. Speaker, gentlelady, it helps the small communities. Thank you, Mr. Speaker. " * 12
        ws = said("Let's go next, the gentleman from Bernalillo, Representative De La Cruz. Are you ready on item number 22? "
                  "Thank you, Mr. Speaker. Would you get me to that point? The gentleman to explain the bill. " + rest
                  + "The gentleman from Otero, Representative Block. Thank you, Mr. Speaker. Would the kind gentle lady from "
                  "Bernalillo please yield? " + rest + "House Bill 285 has duly passed this House. Gentlemen from Dona Ana, "
                  "are you ready on item number 11? " + rest)
        mk = uv.marker("us-nm-house")
        cruz, block = [yt.turns_en(ws, n, marker=mk) for n in ("Art De La Cruz", "John Block")]
        self.assertEqual((1, 1), (len(cruz), len(block)))
        self.assertLess(cruz[0][1], block[0][0])
        self.assertLess(block[0][1], ws[-1][0] * 0.75)

    def test_pennsylvania_house_names_the_member_last(self):     # heard 11 December 2026 (the House of 9 June)
        from src import es_youtube as yt
        rest = "Over the past few years many have asked. " * 20
        ws = said("On that question, Chair recognizes the maker of the bill, the gentle lady from Delaware County, "
                  "Representative O'Mara. Thank you, Madam Speaker. " + rest + "Chair, thanks to the maker of the bill. On that "
                  "question, Chair recognizes the gentlelady from Fayette, Representative Krupa. Thank you. " + rest)
        for name in ("Jennifer O'Mara", "Charity Grimm Krupa"):
            self.assertEqual(1, len(yt.turns_en(ws, name, marker=uv.marker("us-pa-house"))), name)

    def test_the_member_thanked_is_not_the_one_called(self):
        from src import es_youtube as yt
        rest = "This bill is a good one. " * 20
        for text, yes, no in (
                ("Thank you, Senator Storm. Senator Kauth, you're recognized. " + rest, ("Kathleen Kauth",), ("Jared Storm",)),
                ("thank you senator storm senator kauth you're recognized " + rest, ("Kathleen Kauth",), ("Jared Storm",)),
                ("Thank you. Senator Kauth, you're recognized. " + rest, ("Kathleen Kauth",), ()),
                ("thank you senator kauth you're recognized " + rest, ("Kathleen Kauth",), ()),
                ("Thank you, Senator Storm. The chair recognizes Senator Kauth. " + rest, ("Kathleen Kauth",), ("Jared Storm",)),
                ("Senator Kauth, you're recognized. Thank you, Senator Storm. " + rest, ("Kathleen Kauth",), ("Jared Storm",)),
                # Arkansas and Iowa, as heard
                ("Representative Shad Pierce, what purpose? Announcement. You're recognized. " + rest, ("Shad Pierce",), ()),
                ("Welcome to the Senate, Calla. Chair recognizes the Senator from Hardin, Senator Sweeney. " + rest,
                 ("Annette Sweeney",), ())):
            ws = said(text)
            for name in yes:
                self.assertEqual(1, len(yt.turns_en(ws, name)), text[:60])
            for name in no:
                self.assertEqual([], yt.turns_en(ws, name), text[:60])

    def test_oregon(self):
        from src import es_youtube as yt
        rows = [{"title": t, "startDateTime": "2026-02-18 " + h, "status": st, "videoDownload": "https://m/%s.mp4" % n}
                for n, (t, h, st) in enumerate((("House Chamber Convenes 02/18/2026 1:00 PM", "13:00:00", "published"),
                                                ("House Chamber Convenes 02/18/2026 10:00 AM", "10:00:00", "published"),
                                                ("House Chamber Convenes 02/18/2026 4:00 PM", "16:00:00", "upcoming"),
                                                ("House Committee On Rules 02/18/2026", "08:00:00", "published")))]
        asked = []

        def search(body):
            asked.append(json.loads(body))
            return json.dumps({"errors": {"hasError": False}, "data": rows})
        day = datetime.date(2026, 2, 18)
        self.assertEqual(["https://m/1.mp4", "https://m/0.mp4"], [u for u, _s, _t in uv.or_sitting("us-or-house", day, search)])
        self.assertEqual([], uv.or_sitting("us-or-sen", day, search))
        self.assertEqual("2026-02-18 00:00:00", asked[0]["startDateTime"])
        with self.assertRaises(OSError):
            uv.or_sitting("us-or-sen", day, lambda b: '{"errors": {"hasError": true, "message": "no"}}')
        self.assertEqual("https://m-download.invintus.com/4879615486/ab12_audio.mp3",
                         uv.hear_url("https://m-download.invintus.com/4879615486/ab12.mp4"))
        for client in (uv.WI_CLIENT, "6361162879"):      # Wisconsin's and Arizona's archives keep the sound too
            self.assertEqual("https://m-download.invintus.com/%s/ab12_audio.mp3" % client,
                             uv.hear_url("https://m-download.invintus.com/%s/ab12.mp4" % client))
        ws = said("Thank you, Representative Wise. Further courtesies, Representative Scharf. Thank you, Mr. Speaker. "
                  + "I rise today to recognize it. " * 20)
        self.assertEqual(1, len(yt.turns_en(ws, "Anna Scharf", marker=uv.marker("us-or-house"))))
        self.assertEqual([], yt.turns_en(ws, "Gina Wise", marker=uv.marker("us-or-house")))
        ws = said("Additional courtesies recognized. Senator Weber. Good morning and thank you, Mr. President. "
                  + "February is a month. " * 20)
        self.assertEqual(1, len(yt.turns_en(ws, "Suzanne Weber", marker=uv.marker("us-or-sen"))))
        self.assertEqual("us-or-sen", fc.named_country("clip Jo Smith in the Oregon Senate on 18 February"))

    def test_new_jersey(self):
        asked = []

        def get(url):
            asked.append(url)
            return read("nj-assembly-2026.json")
        got = uv.sitting("us-nj-asm", datetime.date(2026, 10, 29), get=get)
        self.assertEqual([uv.NJ_MEDIA + "2026/A/1029-0100PM-S0-1.mp4/playlist.m3u8"], [u for u, _s, _t in got])
        self.assertTrue(asked[0].endswith("/getCommitteeParams/A/2026"))
        self.assertTrue(uv.nj_list_url("us-nj-sen", datetime.date(2027, 1, 9)).endswith("/S/2026"))
        self.assertEqual([], uv.sitting("us-nj-asm", datetime.date(2026, 2, 24), get=get))     # sound only that day
        self.assertIn("S0-1_360p.mp4/", uv.hear_url(got[0][0]))
        self.assertEqual("us-nj-asm", fc.named_country("clip Jo Smith in the New Jersey Assembly on 29 October"))

    def test_listed_through_the_relay(self):
        from unittest import mock
        from src import us_relay
        url = uv.ne_day_url(datetime.date(2026, 4, 9))
        with mock.patch.object(us_relay, "fetch", return_value={url: read("ne-20260409.json")}) as f:
            self.assertEqual(2, len(uv.sitting("us-ne", datetime.date(2026, 4, 9))))
        f.assert_called_once_with([url], "")

    def test_named_and_warned(self):
        self.assertEqual("us-ma-sen", fc.named_country("clip Cindy Friedman in the Massachusetts Senate on 23 July"))
        self.assertEqual("us-ma-house", fc.named_country("clip Aaron Michlewitz in the Massachusetts House on 29 July"))
        self.assertEqual("us-ne", fc.named_country("clip John Cavanaugh in the Nebraska Legislature on 9 April"))
        self.assertIn("political", fc.terms_warning(fc.sources()["us-ne"]))


class Montana(unittest.TestCase):
    """The Legislature's keyless API as it answered on 14 December 2026, cut to the rows used here."""
    FLOOR = "2abe7a7a-93e5-4f39-a0c6-343c9fedf993"
    PM = "0b0f5c1e-93e5-4f39-a0c6-343c9fedf993"
    JUS = "bd55ad3d-1c7b-40fd-9e5a-affdafaaa2bb"
    RULES = "fc89e9bb-70d8-42c7-9134-b21ace47b35d"

    def call(self, path, body=None):
        c = lambda i, ch, code, name: {"id": i, "chamber": ch, "committeeDetails": {"committeeCode": {"code": code, "name": name}}}
        if path == "/legislators/v1/sessions":
            return [{"id": 2, "startDate": "2025-01-06T00:00:00", "legislature": {"id": 2, "startDate": "2025-01-06"}},
                    {"id": 3, "startDate": "2027-01-04T07:00:00", "legislature": {"id": 3, "startDate": "2027-01-04"}}]
        if "findBySessionId?sessionId=2" in path:
            return [c(35, "HOUSE", "CWH", "(H) Committee of the Whole"), c(37, "SENATE", "CWS", "(S) Committee of the Whole"),
                    c(31, "SENATE", "JUS", "(S) Judiciary"), c(11, "HOUSE", "JUH", "(H) Judiciary"),
                    c(6, "HOUSE", "EDH", "(H) Education"),
                    c(43, "JOINT", "JEH", "Joint Appropriations Subcommittee on Education (E)")]
        if "findBySessionId?sessionId=3" in path:
            return [c(101, "SENATE", "RUS", "(S) Rules"), c(102, "JOINT", "JRS", "Joint Rules Committee")]
        if "findByLegislatureId?legislatureId=2" in path:
            return [c(4, None, "EIC", "Education Interim Committee"), c(10, None, "EIB", "Education Interim Budget Committee")]
        if "CommitteeMeetings/search" in path:
            rows = {35: [(1531, "2025-03-03T13:00:00"), (1532, "2025-03-03T16:45:00"), (1540, "2025-03-04T13:00:00")],
                    31: [(507, "2025-02-11T08:00:00")], 101: [(900, "2026-12-07T11:00:00")]}.get(list(body.values())[0][0], [])
            return {"totalPages": 1, "content": [{"id": i, "meetingTime": t} for i, t in rows]}
        if "meetingMediaLinks/search" in path:
            have = {1532: ("2025-03-03T16:45:00", self.PM), 1531: ("2025-03-03T13:00:00", self.FLOOR),
                    507: ("2025-02-11T08:00:00", self.JUS), 900: ("2026-12-07T11:00:00", self.RULES)}
            return {"totalPages": 1, "content": [{"id": i, "captureType": "VIDEO", "actualStartDate": have[i][0], "nomadAssetUuid": have[i][1]}
                                                 for i in sorted(list(body.values())[0], reverse=True)]}
        uid = path.rsplit("/", 1)[1]
        self.assertTrue(path.startswith(uv.MT_ITEM))
        if uid == self.RULES:
            return {"title": "room317", "video": {"fullHlsUrl": "https://streaming-content.legmt.gov/mc/fc/%s/bitmovin-hls/r.m3u8?Policy=x" % uid}}
        return {"title": "Session", "duration": 6698,
                "video": {"fullHlsUrl": "https://streaming-content.legmt.gov/pmc/2a/be/7a/%s/bitmovin-hls/s.m3u8" % uid}}

    def test_the_floor_of_a_day_in_order(self):
        where, code, parts = uv.mt_sitting("us-mt-house", datetime.date(2025, 3, 3), "clip  in the Montana House", self.call)
        self.assertEqual(("", ""), (where, code))
        self.assertEqual([self.FLOOR, self.PM], [u.split("/")[-3] for u, _s, _t in parts])
        self.assertEqual(6698.0, parts[0][1])
        self.assertTrue(uv.hear_url(parts[0][0]).endswith("/bitmovin-hls/audio-eng-64kbps.m3u8"))
        self.assertEqual("https://streaming-video.legmt.gov/browse/item/%s?videoPlayback=true" % self.FLOOR, uv.mt_page(parts[0][0]))
        self.assertEqual([], uv.mt_sitting("us-mt-house", datetime.date(2025, 3, 5), "", self.call)[2])

    def test_a_committee_by_its_name(self):
        day = datetime.date(2025, 2, 11)
        where, code, parts = uv.mt_sitting("us-mt-sen", day, "in the Montana Senate Judiciary committee", self.call)
        self.assertEqual(("Senate Judiciary committee", "jus", 1), (where, code, len(parts)))
        rows = uv.mt_committees(day, self.call)
        for text, want in (("Montana House Education committee", "Education"),
                           ("Montana Education Interim Committee", "Education Interim Committee"),
                           ("Montana Education Interim Budget Committee", "Education Interim Budget Committee"),
                           ("Montana Joint Appropriations Subcommittee on Education",
                            "Joint Appropriations Subcommittee on Education (E)")):
            self.assertEqual(want, uv._mt_name(uv.mt_pick("us-mt-house", text, rows)[0][0]), text)
        with self.assertRaises(uv.Told):
            uv.mt_pick("us-mt-house", "Montana House committee", rows)

    def test_before_a_session_and_a_recording_not_among_the_open_files(self):
        with self.assertRaises(uv.Told) as e:
            uv.mt_sitting("us-mt-sen", datetime.date(2026, 12, 7), "Montana Senate Rules committee", self.call)
        self.assertIn("open files", str(e.exception))

    def test_named(self):
        self.assertEqual("us-mt-sen", fc.named_country("clip Barry Usher in the Montana Senate on 11 February 2025"))
        self.assertEqual("us-mt-house", fc.named_country("clip Jo Smith in Montana's Economic Affairs Interim Committee on 3 May"))
        self.assertIsNone(fc.us_chamber("Montana on 3 May"))


if __name__ == "__main__":
    unittest.main()
