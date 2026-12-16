"""US state committees by name (src/us_committees.py). Titles and words as the archives gave them, 15 December 2026."""

import datetime
import json
import sqlite3
import unittest

from src import clip_describe as cd
from src import file_clips as fc
from src import heard
from src import us_committees as uc
from src import us_floor_video as uv
from src import us_mt_turns as mt

DAY = datetime.date(2026, 3, 4)
WHERE = "clip Janice Benavidez in the Colorado Senate Education committee on 4 March 2026"


def colorado(url, *_a):
    if "GetContentEntityByYMD" in url or "YMD" in url or "Month" in url:
        rows = [(1, "Senate in Session"), (2, "Senate Education"), (3, "House Education"), (4, "Senate Judiciary")]
        return json.dumps({"ContentEntityDatas": [{"Id": i, "Title": t, "ActualStart": "2026-03-04T13:%02d:00" % i}
                                                  for i, t in rows]})
    return json.dumps([{"Url": "https://sg001.example/%s.m3u8" % url[-12:], "AudioOnly": False}])


def store():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE uss_people (name, party, state, chamber)")
    conn.executemany("INSERT INTO uss_people VALUES (?, ?, ?, ?)", [
        ("Janice Benavidez", "Democratic", "co", "upper"), ("Scott Bright", "Republican", "co", "upper"),
        ("Cathy Kipp", "Democratic", "co", "upper")])
    return conn


def words(text, step=0.4):
    return [[i * step, w] for i, w in enumerate(text.split())]


class Asked(unittest.TestCase):
    def test_a_committee_and_not_the_floor(self):
        self.assertTrue(uc.asked(WHERE))
        self.assertFalse(uc.asked("clip Janice Benavidez in the Colorado Senate on 4 March 2026"))
        self.assertFalse(uc.asked("clip X in the Maine Senate in the Committee of the Whole on 4 March"))

    def test_the_state_of_a_joint_committee(self):
        self.assertTrue((fc.named_country("clip X at the Maine Judiciary committee on 4 March") or "").startswith("us-me"))

    def test_a_number_in_a_committees_name_is_not_the_day(self):
        self.assertEqual(cd.when("clip Donna Campbell in the Texas Senate Education K-16 committee on 4 March 2026",
                                 datetime.date(2026, 12, 15)), (DAY, DAY))


class Pick(unittest.TestCase):
    ROWS = [("Senate Education", 1), ("House Education", 2), ("Senate Judiciary", 3), ("House Judiciary [Mar 04, 2026 - 1:30 PM]", 4)]

    def test_by_chamber_and_name(self):
        got = uc.pick("us-co-sen", "in the Colorado Senate Education committee", self.ROWS)
        self.assertEqual([r for _t, r in got], [1])
        got = uc.pick("us-co-house", "in the Colorado House Judiciary committee", self.ROWS)
        self.assertEqual([r for _t, r in got], [4])

    def test_one_that_did_not_meet_lists_those_that_did(self):
        with self.assertRaises(uv.Told) as e:
            uc.pick("us-co-sen", "in the Colorado Senate Agriculture committee", self.ROWS)
        self.assertIn("Senate Education; Senate Judiciary", str(e.exception))


class RhodeIsland(unittest.TestCase):
    def test_titles_typed_by_hand(self):
        page = ('{"showId":"11","title":"House of Representative: 5-12-2026"}{"showId":"12","title":"House Of Representatives: '
                '5-12-2026"}{"showId":"13","title":"House of Representatives: 5-1-2026"}')
        self.assertEqual([i for i, _t in uv.ri_shows(page, "us-ri-house", datetime.date(2026, 5, 12))], ["11", "12"])


class ByName(unittest.TestCase):
    FILL = "I have read the fiscal note and the number in it does not match what we were told last week . " * 8

    def ask(self, said, cc="us-co-sen", text=WHERE, conn=None):
        real, uc.sitting = uc.sitting, lambda *_a: ("Colorado Senate Education committee", "senate-education",
                                                    [("https://v/1.m3u8", 3600, "Senate Education")])
        try:
            return fc.us_heard_floor({"text": text}, conn or store(), today=datetime.date(2026, 12, 15), src={},
                                     get=lambda *_a: "", heard_words=lambda _k: words(said))
        finally:
            uc.sitting = real

    def test_the_chair_calls_the_senator(self):
        req = self.ask("Do we have any questions ? Senator Benavides. Thank you to the sponsors. " + self.FILL +
                       " Senator Bright. Thank you, Mr. Chair. " + self.FILL)
        self.assertEqual(req["member"]["name"], "Janice Benavidez")
        self.assertEqual(req["member"]["party"], "Democratic")
        self.assertIn("Colorado Senate Education committee", req["found"])
        self.assertTrue(4 < req["to_s"] - req["from_s"] < 90)

    def test_witnesses_nobody_calls_do_not_lengthen_a_senators_turn(self):
        call, thanks = " Senator Kipp. ", " Senator Bright. Thank you, Mr. Chair. "
        ask = "clip Cathy Kipp in the Colorado Senate Education committee on 4 March 2026"
        req = self.ask("Questions? " + call + self.FILL + thanks + self.FILL + call + self.FILL * 12, text=ask)
        self.assertLess(req["to_s"], 70)                    # the one the chair ended, not the long one after it
        req = self.ask("Questions? " + call + self.FILL * 12, text=ask)
        self.assertEqual(req["to_s"] - req["from_s"], uc.LONGEST)
        self.assertIn("held to 4 minutes", req["found"])

    def test_a_chamber_without_a_committee_list_says_so(self):
        with self.assertRaises(ValueError) as e:
            fc.us_heard_floor({"text": "clip Jane Doe in the North Carolina House Education committee on 4 March 2025"}, store(),
                              today=datetime.date(2026, 12, 15), src={}, get=lambda *_a: "")
        self.assertIn("not its committees", str(e.exception))


class Relayed(unittest.TestCase):
    """Nebraska's and Massachusetts's lists, as their sites gave them on 15 December 2026, cut down."""

    def test_nebraskas_hearing_and_not_its_floor(self):
        row = {"start_date": "2026-02-04T19:30:00Z", "url": "https://x.test/judiciary.m3u8"}
        doc = json.dumps({"sessions": [dict(row, series_title="Legislative Hearing", title="Judiciary Committee  - Room 1525"),
                                       dict(row, series_title="Unicameral", title="Legislative Morning Session")]})
        where, _key, parts = uc.sitting("us-ne", datetime.date(2026, 2, 4), "in the Nebraska Judiciary committee", lambda _u: doc)
        self.assertEqual((where, len(parts)), ("Nebraska Judiciary Committee", 1))

    def test_a_massachusetts_hearing_is_opened_for_its_recording(self):
        def row(n, name, video):
            return '<tr><td>1:00 pm</td><td><a href="/Events/Hearings/Detail/%d"><span>%s</span></a></td><td>%s</td></tr>' % (
                n, name, video)
        page = row(1, "Joint Committee on Transportation", "Archived video") + row(2, "Joint Committee on Health", "No video")
        detail = ("<td>Transport.mp4</td> <td>3/3/2026 1:00 PM</td> <td> 01:34:34 </td> <td class=\"x\"> <button onclick=\""
                  "switchVideo('https://x.test/t.mp4', '1')\">")
        asked = []

        def get(url):
            asked.append(url)
            return detail if "Detail" in url else page
        day = datetime.date(2026, 3, 3)
        where, _key, parts = uc.sitting("us-ma-house", day, "in the Massachusetts Joint Committee on Transportation", get)
        self.assertEqual(parts[0][:2], ("https://x.test/t.mp4", 5674.0))
        self.assertEqual([t for t, _f in uc.listing("us-ma-sen", day, get)], ["Joint Committee on Transportation"])
        self.assertTrue(asked[0].endswith("/03-03-2026/03-03-2026"))


class MoreStates(unittest.TestCase):
    """Connecticut, Washington and Idaho (15 December 2026)."""

    def test_connecticuts_committees_and_not_its_floor_or_task_forces(self):
        day = datetime.date(2026, 3, 19)
        titles = ["Labor and Public Employees Committee March 19th Meeting", "Judiciary Committee March 19th Public Hearing",
                  "Juvenile Justice Policy and Oversight Committee March 19th Meeting",
                  "Connecticut House of Representatives March 19th Session"]

        def get(url):
            n = int(url.rsplit("=", 1)[-1]) - uv.ct_guess(day)
            if not 0 <= n < len(titles):
                return ""
            return ("<title>CT-N Video Player: %s</title> Recorded On:&nbsp;3/19/2026 file: 'https://video.ct-n.com/%d.m3u8'" % (titles[n], n))
        self.assertEqual([t for t, _f in uc.listing("us-ct-sen", day, get)],
                         ["Labor and Public Employees Committee Meeting", "Judiciary Committee Public Hearing"])
        where, _key, parts = uc.sitting("us-ct-house", day, "in the Connecticut House Judiciary committee", get)
        self.assertEqual((where, parts[0][0]), ("Connecticut Judiciary Committee", "https://video.ct-n.com/1.m3u8"))

    def test_washingtons_committee_is_read_from_tvws_captions(self):
        def post(title, eid):
            return {"title": {"rendered": title}, "date": "2026-02-04T13:30:00",
                    "content": {"rendered": '<div data-eventid="%d">' % eid}}
        said = "Any remarks Representative Marshall Thank you, Mr. Chair. " + "so I agree with the sponsor " * 8
        vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:40.000\n%s\n\n" % said

        def get(url, data=None, headers=None):
            if "player" in url:
                return 'embedderAuth:{vendorName:"a",vendorKey:"b"}'
            if data:
                return json.dumps({"data": {"downloadLinks": {"videoDownloadURI": "https://x.test/v.mp4"}, "captionPath": "https://x.test/c.vtt"}})
            if url.endswith(".vtt"):
                return vtt
            return json.dumps([post("House Health Care &#038; Wellness", 1), post("House Floor Session", 2), post("Inside Olympia", 3)])
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE uss_people (name TEXT, party TEXT, state TEXT, chamber TEXT)")
        conn.execute("INSERT INTO uss_people VALUES ('Matt Marshall', 'Republican', 'wa', 'lower')")
        req = fc.us_heard_floor({"text": "clip Matt Marshall in the Washington House Health Care & Wellness committee on 4 February 2026"},
                                conn, today=datetime.date(2026, 12, 15), src={}, get=get)
        self.assertEqual((req["name"], req["member"]["party"], req["source"]["mp4"]), ("Matt Marshall", "Republican", "https://x.test/v.mp4"))

    def test_washingtons_floor_and_committees_are_told_apart(self):
        self.assertIsNone(fc.us_heard_floor({"text": "clip Drew Hansen in the Washington House on 12 March 2026"}, None))
        self.assertIsNone(fc.wa_floor({"text": "clip Matt Marshall in the Washington House Housing committee on 4 February 2026"}, None))

    def test_idahos_committee_is_opened_for_the_day(self):
        row = ('<tr><td> January 15, 2026 </td><td><a href="https://insession.idaho.gov/IIS/2026/House/Committee/Judiciary, '
               'Rules & Administration/260115.mp4">Download</a></td></tr>')
        day = datetime.date(2026, 1, 15)
        _w, _k, parts = uc.sitting("us-id-house", day, "in the Idaho House Judiciary, Rules and Administration committee", lambda _u: row)
        self.assertEqual(parts[0][0], "https://insession.idaho.gov/IIS/2026/House/Committee/Judiciary,%20Rules%20&%20Administration/260115.mp4")
        with self.assertRaisesRegex(uv.Told, "no recording in the archive"):
            uc.sitting("us-id-house", datetime.date(2026, 1, 16), "in the Idaho House Judiciary committee", lambda _u: row)


class Pennsylvania(unittest.TestCase):
    """palegis.us lists every committee meeting since 2019; the House's are on YouTube, the Senate's on Vimeo."""
    DAY = datetime.date(2026, 10, 20)

    def page(self, who, mid, day="2026-10-20"):
        return '<div class="row meetingRow" data-attendees="%s" data-location="Room 1" data-date="%s"><a href="/x?MeetingId=%d">' % (
            who, day, mid)

    def test_the_house_is_heard_from_youtube(self):
        def get(url):
            if "archive-results" in url:
                return self.page("HOUSE&nbsp;AGING AND OLDER ADULT SERVICES", 7) + self.page("HOUSE JUDICIARY", 8, "2026-10-19")
            return '<iframe src="https://www.youtube.com/embed/FEC6YwNewUU?si=x">'
        self.assertEqual([t for t, _f in uc.listing("us-pa-house", self.DAY, get)], ["House Aging and Older Adult Services"])
        asked = {}

        def ask(key, source, label, tag=None, seconds=None):
            asked.update(source)
            raise heard.Queued("queued")
        with self.assertRaises(heard.Queued):
            fc.us_heard_floor({"text": "clip Tim Briggs in the Pennsylvania House Aging and Older Adult Services committee on 20 October 2026"},
                              store(), today=datetime.date(2026, 12, 15), src={}, get=get, heard_words=lambda _k: None, ask=ask)
        self.assertEqual((asked["youtube"], "url" in asked), ("FEC6YwNewUU", False))

    def test_the_senate_is_read_from_vimeos_captions(self):
        said = "Thank you. Senator Argall. Thank you, Madam Chair. " + "so I agree with the sponsor " * 8

        def get(url):
            if "archive-results" in url:
                return self.page("SENATE EDUCATION", 7)
            if "/config" in url:
                return json.dumps({"request": {"files": {"hls": {"default_cdn": "a", "cdns": {"a": {"url": "https://x.test/v.m3u8"}}}},
                                               "text_tracks": [{"lang": "en-x-autogen", "url": "https://x.test/c.vtt"}]}})
            if url.endswith(".vtt"):
                return "WEBVTT\n\n00:00:01.000 --> 00:00:40.000\n%s\n\n" % said
            return '<iframe src="https://player.vimeo.com/video/1237692054?h=23f50eaed6&amp;badge=0">'
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE uss_people (name TEXT, party TEXT, state TEXT, chamber TEXT)")
        conn.execute("INSERT INTO uss_people VALUES ('Dave Argall', 'Republican', 'pa', 'upper')")
        req = fc.us_heard_floor({"text": "clip Dave Argall in the Pennsylvania Senate Education committee on 20 October 2026"},
                                conn, today=datetime.date(2026, 12, 15), src={}, get=get)
        self.assertEqual((req["kind"], req["source"]), ("utleg", {"vimeo": "https://player.vimeo.com/video/1237692054?h=23f50eaed6"}))


class Iowa(unittest.TestCase):
    def test_a_senate_room_makes_it_the_senates(self):
        doc = json.dumps({"ContentEntityDatas": [{"Id": 1, "Title": "Commerce", "Location": "SCR116"},
                                                 {"Id": 2, "Title": "House in Session", "Location": "House"}]})
        day = datetime.date(2026, 3, 3)
        self.assertEqual([t for t, _f in uc.listing("us-ia-sen", day, lambda _u: doc)], ["Senate Commerce"])
        with self.assertRaises(uv.Told):        # not handed the Senate's
            uc.pick("us-ia-house", "in the Iowa House Commerce committee", uc.listing("us-ia-house", day, lambda _u: doc))


class OtherLanesStates(unittest.TestCase):
    """California, Louisiana and the Texas House: the floor has its own lane, the committees are read here."""
    DAY = datetime.date(2026, 4, 14)

    def test_californias_hearing_comes_with_its_captions(self):
        row = ('<tr><td headers="x" class="views-field views-field-title">%s </td><td><a href="/media/%s-20260414">watch</a></td></tr>')

        def get(url):
            if "events/past" in url:
                return ('<th class="views-field views-field-title">Title</th>' + row % ("Assembly Judiciary Committee", "assembly-judiciary-committee")
                        + row % ("Assembly Floor Session", "assembly-floor-session")) if url.endswith("page=0") else ""
            if "/media/" in url:
                return ('<a href="https://vod.assembly.ca.gov/videos/2026/20260414_Judiciary_audio.mp4">'
                        '<a href="https://vod.assembly.ca.gov/videos/2026/20260414_Judiciary.mp4">')
            return "WEBVTT\n\n00:00:10.000 --> 00:00:50.000\nANY QUESTIONS? ASSEMBLY MEMBER DIXON. THANK YOU, MR. CHAIR. " + "I SUPPORT THIS BILL " * 9 + "\n\n"
        self.assertEqual([t for t, _f in uc.listing("us-ca-asm", self.DAY, get)], ["Assembly Judiciary Committee"])
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE uss_people (name TEXT, party TEXT, state TEXT, chamber TEXT)")
        conn.execute("INSERT INTO uss_people VALUES ('Diane Dixon', 'Republican', 'ca', 'lower')")
        text = "clip Diane Dixon in the California Assembly Judiciary committee on 14 April 2026"
        self.assertIsNone(fc.us_ca_floor({"text": text}, conn))
        req = fc.us_heard_floor({"text": text}, conn, today=datetime.date(2026, 12, 15), src={}, get=get)
        self.assertEqual((req["name"], req["member"]["party"], req["source"]["mp4"]),
                         ("Diane Dixon", "Republican", "https://vod.assembly.ca.gov/videos/2026/20260414_Judiciary.mp4"))
        self.assertAlmostEqual(req["from_s"], 6, delta=8)       # the captioner runs four seconds behind

    def test_a_senator_spoken_to_is_not_given_the_floor(self):
        own = [(1.0, "THANK"), (1.3, "YOU,"), (1.6, "COMMITTEE"), (2.0, "CHAIR")]
        spoken_to = [(1.0, "I"), (1.3, "JUST"), (1.6, "UNFORTUNATELY"), (2.0, "FEEL")]
        self.assertEqual((uc.opens(own, 1.0), uc.opens(spoken_to, 1.0)), (True, False))
        for said, want in (("Uh, yes, um, thank you, Madam Chair.", True), ("Any with reservations? The recommendation is", False),
                           ("All those in favor of the amendment", False)):
            self.assertEqual(uc.opens([(1.0 + n * 0.3, w) for n, w in enumerate(said.split())], 1.0), want)

    def test_louisianas_rows_are_named_and_the_floor_left_out(self):
        row = ('<span id="r_dtlLabel1_0">%s</span><span id="r_dtlLabel_0">%s</span>'
               "<a href='/H_Video/VideoArchivePlayer.aspx?v=house/2026/apr/%s'></a>")
        page = (row % ("House of Representatives", "Apr 14, 1:00 PM, HCHAM", "0414_26_26RS")
                + row % ("Health and Welfare", "Apr 14, 9:00 AM, HCR-5", "0414_26_HW")
                + row % ("Education", "Apr 15, 9:00 AM, HCR-1", "0415_26_ED"))
        got = uc.listing("us-la-house", self.DAY, lambda _u: page.encode())
        self.assertEqual([(t, f()) for t, f in got],
                         [("Health and Welfare", ("https://house.louisiana.gov/VOD/house/2026/apr/0414_26_hw.mp4", None))])
        self.assertIsNone(fc.us_la_floor({"text": "clip Jane Doe in the Louisiana House Education committee on 14 April 2026"}, None))

    def test_the_texas_houses_committees_are_asked_for_by_type(self):
        seen = []

        def get(url):
            seen.append(url)
            return json.dumps([{"id": 1, "date": "04/14/26", "time": "9:00AM", "name": "Insurance", "duration": "02:51:04",
                                "videoUrl": "https://x.test/1/index.m3u8"}])
        _w, _k, parts = uc.sitting("us-tx-house", self.DAY, "in the Texas House Insurance committee", get)
        self.assertEqual(parts, [("https://x.test/1/index.m3u8", 10264.0, "Insurance")])
        self.assertTrue(all(u.endswith("/published/committee") for u in seen))


class Florida(unittest.TestCase):
    """The Florida Channel's pages are named by day and committee; its captions mark speakers with ">>"."""

    def test_the_page_is_found_by_name_and_read_from_its_captions(self):
        asked = []

        def get(url):
            asked.append(url)
            if "/videos/1-21-26-house-health-human-services-committee/" in url:
                return "entry_id/1_cizo6hhr"
            if "/videos/" in url:
                raise OSError("404")
            if "playManifest" in url:
                return ('#EXT-X-MEDIA:TYPE=SUBTITLES,LANGUAGE="en",URI="https://x.test/s/c.m3u8"\n'
                        "#EXT-X-STREAM-INF:RESOLUTION=1280x720\nhttps://x.test/v.m3u8\n")
            if url.endswith("c.m3u8"):
                return "#EXTM3U\n1.vtt\n"
            return ("WEBVTT\n\n00:00:10.000 --> 00:00:50.000\n&gt;&gt; HERE. &gt;&gt; REPRESENTATIVE KENDALL&nbsp; IN DEBATE. "
                    "&gt;&gt; THANK YOU, CHAIR. " + "I SUPPORT THIS BILL " * 9 + "\n\n")
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE uss_people (name TEXT, party TEXT, state TEXT, chamber TEXT)")
        conn.execute("INSERT INTO uss_people VALUES ('Kim Kendall', 'Republican', 'fl', 'lower')")
        text = "clip Kim Kendall in the Florida House Health and Human Services committee on 21 January 2026"
        self.assertIsNone(fc.fl_floor({"text": text}, conn))
        req = fc.us_heard_floor({"text": text}, conn, today=datetime.date(2026, 12, 15), src={}, get=get)
        self.assertEqual((req["kind"], req["source"], req["name"]), ("flchannel", {"entry": "1_cizo6hhr"}, "Kim Kendall"))

    def test_the_senates_committees_are_called_committee_on(self):
        tried = []

        def get(url):
            tried.append(url)
            raise OSError("404")
        with self.assertRaisesRegex(uv.Told, "has no page for that committee"):
            uc.sitting("us-fl-sen", datetime.date(2026, 2, 3), "clip X in the Florida Senate Committee on Judiciary on 3 February 2026", get)
        self.assertIn("https://thefloridachannel.org/videos/2-3-26-senate-committee-on-judiciary/", tried)


class Captions(unittest.TestCase):
    def test_marks_and_entities_are_dropped(self):
        got = uc._clean([(0, "&gt;&gt;"), (1, "SENATOR"), (2, "BERMAN?"), (3, "&gt;&gt;"), (4, "YES.&nbsp;"), (5, ">>"), (6, "you\u2019re")])
        self.assertEqual([w for _t, w in got], ["SENATOR", "BERMAN?", "YES.", "you"])


class Utah(unittest.TestCase):
    def test_the_committees_meeting_that_day_is_opened(self):
        def get(url):
            if "ajaxLoadCommittees" in url:
                return json.dumps({"committees": [{"ownerid": "INTJUD", "description": "Judiciary Interim Committee"},
                                                  {"ownerid": "HSTJUD", "description": "House Judiciary Committee"}]})
            if "getMeetingInfo" in url:
                self.assertIn("com=HSTJUD&yr=2026", url)
                return json.dumps({"meetings": [{"mtgid": "1", "mtgTimeStr": "Tue. Mar 24, 4:00 PM", "status": "O"},
                                                {"mtgid": "2", "mtgTimeStr": "Mon. Mar 2, 8:40 AM", "status": "O"}]})
            if "event-streaming/committee/2" in url:
                return '<a data-vodurl="https://player.vimeo.com/video/11?h=ab">'
            if "/config" in url:
                return json.dumps({"request": {"files": {"hls": {"default_cdn": "a", "cdns": {"a": {"url": "https://x.test/v.m3u8"}}}}}})
            raise AssertionError(url)
        where, _k, parts = uc.sitting("us-ut-house", datetime.date(2026, 3, 2), "in the Utah House Judiciary committee", get)
        self.assertEqual((where, parts[0][0]), ("Utah House Judiciary Committee", "https://player.vimeo.com/video/11?h=ab"))
        self.assertEqual(uc.HEAR[parts[0][0]], {"url": "https://x.test/v.m3u8"})        # no captions: the Mini hears it


class TexasSenate(unittest.TestCase):
    def test_the_chair_lays_out_a_bill_and_recognizes_its_author(self):
        from src import us_mt_turns as mt
        said = ("The chair lays out the bill and recognizes Senator Parker to explain the substitute. Well Mr. Chairman members "
                + "this bill is a good one " * 10).split()
        got, who, _o = mt.turns([(float(n), w) for n, w in enumerate(said)], "Tan Parker", ["Tan Parker", "Judith Zaffirini"])
        self.assertEqual((who, round(got[0][0])), ("Tan Parker", 14))


class OnYouTube(unittest.TestCase):
    DAY = datetime.date(2026, 3, 17)

    def test_the_channels_titles_are_read_as_committees(self):
        for cc, title, want in (
                ("us-ks-house", "House Committee on K-12 Education Budget 03/17/2026", "House Committee on K-12 Education Budget"),
                ("us-ky-house", "2026 RS House Impeachment Committee (2-26-26) - Part 2", "House Impeachment Committee"),
                ("us-nv-sen", "5/22/2025 - Senate Committee on Commerce and Labor", "Senate Committee on Commerce and Labor"),
                ("us-nv-asm", "5/23/2025 - Assembly Committee on Ways and Means, Pt. 2", "Assembly Committee on Ways and Means"),
                ("us-hi-house", "JHA Public Hearing - Tue Mar 3, 2026 @ 2:00 PM HST", "Judiciary and Hawaiian Affairs"),
                ("us-ms-house", "Judiciary, Division A - Room 409, 3 February, 2026; 2:00 P.M.", "Judiciary, Division A"),
                ("us-ga-house", "Judiciary Non-Civil 3.5.26 (Part 2)", "Judiciary Non-Civil"),
                ("us-sd-sen", "Senate Judiciary | 2026-03-03", "Senate Judiciary"),
                ("us-va-sen", "Senate of Virginia: Health Professions Subcommittee on 2026-01-30 [Finished]", "Health Professions Subcommittee"),
                ("us-wy-house", "Joint Minerals Committee, April 27, 2026 - AM", "Joint Minerals Committee")):
            self.assertEqual(uc.tube_title(cc, title), want)

    def test_a_committee_is_found_by_its_day_and_the_floor_left_alone(self):
        from unittest import mock
        from src import es_youtube as yt
        shown = [("a" * 11, "House Chamber Proceedings 03/17/2026"), ("b" * 11, "House Committee on Judiciary 03/17/2026"),
                 ("c" * 11, "Senate Committee on Judiciary 03/17/2026"),
                 ("h" * 11, "House Chamber - Tue Mar 17, 2026 - Day 14"), ("d" * 11, "House Committee on Judiciary 03/16/2026")]
        with mock.patch.object(yt, "listing", lambda *_a: shown), \
                mock.patch.object(yt, "captions", lambda *_a: [(1.0, "Representative"), (2.0, "Osman.")]):
            where, _k, parts = uc.sitting("us-ks-house", self.DAY, "in the Kansas House Judiciary committee")
            url = "https://www.youtube.com/watch?v=" + "b" * 11
            self.assertEqual((where, [p[0] for p in parts]), ("Kansas House Committee on Judiciary", [url]))
            self.assertEqual(uc.CAPTIONED.pop(url)[0][1], "Representative")
            self.assertEqual(len(uc.listing("us-ks-house", self.DAY, None)), 2)
        with mock.patch.object(yt, "listing", lambda *_a: shown), mock.patch.object(yt, "captions", mock.Mock(side_effect=OSError)):
            uc.sitting("us-ks-house", self.DAY, "in the Kansas House Judiciary committee")
            self.assertNotIn(url, uc.CAPTIONED)                 # refused: the Mini hears it
            self.assertEqual(uc.HEAR[url], {"youtube": "b" * 11})

    def test_a_shared_channel_gives_its_committees_too(self):
        from unittest import mock
        from src import es_youtube as yt
        shown = [("e" * 11, "SD House of Representatives | 2026-03-03"), ("f" * 11, "Senate Judiciary | 2026-03-03"),
                 ("g" * 11, "Judiciary, Division A - Room 409, 3 March, 2026; 2:00 P.M.")]
        with mock.patch.object(yt, "listing", lambda *_a: shown):
            self.assertEqual([t for t, _f in uc.listing("us-sd-sen", datetime.date(2026, 3, 3), None)],
                             ["Senate Judiciary", "Judiciary, Division A"])

    def test_a_surname_in_both_chambers_is_read_in_the_committees_own(self):
        all_ = [{"name": "Jaha Howard", "chamber": "senate"}, {"name": "Karlton Howard", "chamber": "house"}]
        read = lambda cc, where, name: [m["name"] for m in uc.sitting_members(all_, cc, where, name)]
        self.assertEqual(read("us-ga-sen", "Georgia Senate Committee on Rules", "Jaha Howard"), ["Jaha Howard"])
        self.assertEqual(len(read("us-ga-sen", "Georgia Senate Committee on Rules", "Karlton Howard")), 2)
        self.assertEqual(len(read("us-ky-sen", "Kentucky Interim Joint Committee on Education", "Jaha Howard")), 2)

    def test_the_end_of_a_roll_is_not_a_turn(self):
        roll = words("Representative Garrett. Aye. Representative Kila. Aye. Representative Olds. Aye. Representative Souza. Aye. "
                     "Thank you, chair. Recommendation's adopted. " + "Next bill is House Bill 1778 today " * 8)
        at = next(t for t, w in roll if w == "Thank")
        self.assertTrue(uc.in_roll(roll, at))
        slow = [(t * 5, w) for t, w in roll]
        self.assertTrue(uc.in_roll(slow, at * 5))
        explained = words("Senator Gallin? Aye. Senator Hathaway? Aye. Senator Schiff? Aye. Senator Sundareshan? Mr. Chair, explain.")
        self.assertFalse(uc.in_roll(explained, next(t for t, w in explained if w == "Mr.")))
        asked = words("That is how it works. Representative Souza. Thank you, chair. My question is about the fiscal note. " * 2)
        self.assertFalse(uc.in_roll(asked, next(t for t, w in asked if w == "Thank")))

    def test_mississippis_chamber_is_told_by_its_titles(self):
        self.assertEqual(uc.sat_as(words("Senator Barrett. Senator Hopson. Thank you, Senator. The Representative is here.")), "senate")
        self.assertEqual(uc.sat_as(words("Thank you. Any questions?")), "")

    def test_a_name_with_initials_is_read_whole(self):
        for name in ("D.J. Johnson", "D. J. Johnson", "John Q. Smith", "C. Ed Massey", "Dan Osman", "Ria Oomen-Ruijten", "Jan van der Berg"):
            self.assertEqual(fc._asked_name("clip %s in the Kentucky House on 26 February 2026" % name), name)
        self.assertEqual(fc._asked_name("clip Rep. Jane Doe, then post it"), "Jane Doe")

    def test_the_floor_lane_leaves_committees_alone(self):
        self.assertIsNone(fc.es_yt_floor({"text": "clip Dan Osman in the Kansas House Judiciary committee on 17 March 2026"}, None))


class OwnArchives(unittest.TestCase):
    """Oklahoma's House, Maryland and Virginia's House: floors on YouTube, committees in a list of their own."""
    OK = [(5, "House of Representatives Second Regular Session of the 60th Legislature Day 18", "House"),
          (1, "Government Oversight", "Room 206"), (2, "Rules REVISED: HJR1040 - Removed | HJR1084 - Added", "Room 206"),
          (3, "Appropriations and Budget 2nd Revision: HB1782 (Moore) laid over. Added to 3/4 A and B Full agenda", "Room 450"),
          (4, "Administrative Rules REVISED: Link added", "Room 450")]

    def oklahoma(self, url, *_a):
        if "YMD/20260303" in url:
            return json.dumps({"ContentEntityDatas": [{"Id": i, "Title": t, "Location": r, "ActualStart": "2026-03-03T1%d" % i}
                                                      for i, t, r in self.OK]})
        return json.dumps([{"Url": "https://ok.example/%s.m3u8" % url[-1], "AudioOnly": False, "Duration": 60}])

    def test_oklahomas_house(self):
        day = datetime.date(2026, 3, 3)
        self.assertEqual([t for t, _f in uc.listing("us-ok-house", day, self.oklahoma)],
                         ["Government Oversight", "Rules", "Appropriations and Budget", "Administrative Rules"])
        where, _code, parts = uc.sitting("us-ok-house", day, "clip X in the Oklahoma House Rules committee", self.oklahoma)
        self.assertEqual((where, parts[0][0]), ("Oklahoma Rules committee", "https://ok.example/2.m3u8"))

    def maryland(self, url, *_a):
        if "GetMediaResult" in url:
            hear = lambda *v: [{"DisplayText": "", "Value": x} for x in v]
            return json.dumps({"Senate": [{"Title": "Budget and Taxation Committee", "Id": "b&t", "SubCommittees": None, "Hearings": None}],
                               "House": [{"Title": "Judiciary Committee", "Id": "jud", "Hearings": hear(
                                   "JUD_3_12_2026_meeting_2", "JUD_3_12_2026_meeting_1", "JUD_3_1_2026_meeting_1"),
                                   "SubCommittees": [{"Title": "Civil Subcommittee", "Id": "clp", "Hearings": hear("CLP_3_12_2026_meeting_1")}]}],
                               "Other": [{"Title": "Cecil", "Id": "cec", "Hearings": hear("CEC_3_12_2026_meeting_1")}]})
        part = url.split("meeting_")[1][0]
        return '<iframe class="embed-responsive-item" src="/MediaContent/aa-%s.mp4" allowfullscreen>' % part

    def test_marylands_meetings_are_its_own_films_in_order(self):
        day = datetime.date(2026, 3, 12)
        self.assertEqual([t for t, _f in uc.listing("us-md-house", day, self.maryland)],
                         ["Judiciary Committee", "Judiciary Committee", "Civil Subcommittee"])
        where, _code, parts = uc.sitting("us-md-house", day, "clip X in the Maryland House Judiciary committee", self.maryland)
        self.assertEqual([u for u, _s, _t in parts], ["https://mgaleg.maryland.gov/MediaContent/aa-%d.mp4" % n for n in (1, 2)])
        self.assertEqual(uc.listing("us-md-sen", day, self.maryland), [])

    def test_virginias_house_is_found_by_halving(self):
        from unittest import mock
        days = [datetime.date(2026, 3, 20) - datetime.timedelta(days=n // 3) for n in range(80)]       # newest first
        asked = []

        def get(url, *_a):
            n = int(url.rsplit("=", 1)[1])
            asked.append(n)
            rows = list(enumerate(days))[(n - 1) * 8:n * 8]
            return "".join('<article><a aria-label="%s" href="/videos/%s"></a>%s %s</article>' % (
                "General Laws &amp; Rules" if i % 3 else d.strftime("%B %-d, %Y - Regular Session"), "v%010d" % i,
                d.strftime("%B %-d, %Y"), "Committees" if i % 3 else "Floor Sessions") for i, d in rows) + '<a href="/videos?page=10&amp;x">'
        day = datetime.date(2026, 3, 10)
        rows = uc.listing("us-va-house", day, get)
        self.assertEqual([t for t, _f in rows], ["General Laws & Rules"] * 2)
        self.assertLess(len(asked), 8)
        self.assertEqual(uc.listing("us-va-house", datetime.date(2026, 4, 1), get), [])
        self.assertEqual(uc.listing("us-va-house", datetime.date(2026, 1, 1), get), [])
        with mock.patch.object(uc, "_watch", lambda cc, v: (v, None)):
            self.assertEqual([f()[0] for _t, f in rows], ["v%010d" % 32, "v%010d" % 31])

    def test_one_surname_heard_as_two_words(self):             # Oklahoma, Common Education, 11 February 2026
        roster = ["Ellen Pogemiller", "Nicole Miller", "Jane Seekins-Crow", "Steve Fitzpatrick"]
        for heard in ("Polk -Miller.", "Pope Miller."):
            w = words("Any further question? Representative %s Thank you. So, students can opt out, " % heard + "but not districts " * 12 +
                      ". Representative Fitzpatrick. Thank you, Mr. Chair. I move the bill.")
            self.assertEqual(mt.turns(w, "Nicole Miller", roster)[0], [])
            self.assertEqual(len(mt.turns(w, "Ellen Pogemiller", roster)[0]), 1)
        for heard, who in (("Nicole Miller", "Nicole Miller"), ("Miller", "Nicole Miller"), ("Seekins Crow", "Jane Seekins-Crow"),
                           ("S. Fitzpatrick", "Steve Fitzpatrick")):
            w = words("Any further question? Representative %s. Thank you, Mr. Chair. " % heard + "It matters to us " * 12)
            self.assertEqual(len(mt.turns(w, who, roster)[0]), 1, heard)

    def test_an_aye_before_the_result_is_no_turn(self):      # Hawaii House Education, 12 February 2026
        w = words("Representative Moroka. Hi. Representative Souza. I. Thank you chair. Recommendations adopted. Thank you members. "
                  "Going on to the next bill " + "which is the one " * 20)
        for at, _end, _h in mt.turns(w, "Kanani Souza", ["Kanani Souza"])[0]:
            self.assertTrue(uc.in_roll(w, at))
        w = words("Representative Souza. Thank you chair. I have a question on the motion " + "for the department " * 20)
        self.assertFalse(uc.in_roll(w, mt.turns(w, "Kanani Souza", ["Kanani Souza"])[0][0][0]))

    def test_a_senator_called_is_not_a_representative(self):   # Georgia Senate Judicial, 25 February 2026
        w = words("You do have some questions from the committee. Senator Steel. Thank you, Chairman. I know where " + "this is going " * 20)
        (at, _end, _h), = mt.turns(w, "Angie O'Steen", ["Angie O'Steen"])[0]
        self.assertTrue(uc.other_house(w, at, "house"))
        self.assertFalse(uc.other_house(w, at, "senate"))
        self.assertFalse(uc.other_house(words("Any questions? Representative Olds. Thank you."), 4.0, "house"))

    def test_virginias_chair_says_delegate(self):              # General Laws, 10 February 2026
        w = words("It was reported and referred to appropriations. >> All right, >> Delegate Delaney. >> Uh thank you, Mr. Chair. "
                  "This provides that the director of the department shall report. " + "It matters to every locality here. " * 12 +
                  "Delegate Simon. Thank you, Mr. Chair. I move the bill.")
        got = mt.turns(w, "Karrie Delaney", ["Karrie Delaney", "Marcus Simon"])[0]
        self.assertEqual(len(got), 1)
        self.assertTrue(uc.opens(w, got[0][0]))

    def test_their_floors_stay_where_they_were(self):
        for cc in ("us-ok-house", "us-md-house", "us-md-sen", "us-va-house"):
            self.assertTrue(uc.covers(cc))
            self.assertNotIn(cc, uv.SLIQ)
        self.assertEqual(uc.state("us-md-house"), "Maryland")
        self.assertIsNone(fc.es_yt_floor({"text": "clip Jane Doe in the Maryland House Judiciary committee on 12 March 2026"}, None))


class NotAName(unittest.TestCase):
    TALK = "this bill would change the rule for every county and it needs another look before we vote on it " * 4

    def test_a_county_is_not_a_surname(self):
        w = words("The chair recognizes the senator from Brooke. Thank you, Mr. Chairman. " + self.TALK +
                  " The chair recognizes the senator from Wood. Thank you, Mr. Chairman. " + self.TALK)
        for name in ("Eric Brooks", "Jack Woodrum"):
            self.assertEqual(mt.turns(w, name, ["Eric Brooks", "Jack Woodrum"])[0], [])

    def test_a_member_spoken_to_is_not_called(self):
        w = words("Thank you, Madam Chair. Madam Chair, Representative Ortez, thank you for your changes. " + self.TALK)
        self.assertEqual(mt.turns(w, "Kristina Ortez", ["Kristina Ortez"])[0], [])


if __name__ == "__main__":
    unittest.main()
