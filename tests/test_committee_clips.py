"""Committee speeches by name: the UK's and Ireland's (src/committee_clips.py, tools/live_clip.describe) and Canada's
(src/ca_committee_clips.py). Shapes read live on 15 December 2026."""

import base64
import datetime
import sqlite3
import unittest

from src import ca_committee_clips as cacc
from src import ca_parlvu as pv
from src import clip_describe as cd
from src import committee_clips as cc
from src import debatepack as dp
from src import file_clips as fc
from src import oireachtas_tv as otv
from tools import live_clip as lc

LONG = " ".join(["evidence"] * 60)
PAGE = """<html><body><p>Joint Committee on Human Rights</p>
<p>Members present: Alex Sobel (The Chair); Baroness Chakrabarti; Afzal Khan.</p><p>Also present: Tony Vaughan.</p>
<p><b>Chair:</b> Good afternoon and welcome. %s</p><p><b>Anna Turley:</b> Thank you very much. %s</p><p>This Bill. %s</p>
<li><span style="font-weight:bold">Tony Vaughan:</span> We have heard concerns that unqualified adjudicators %s</li>
<p><b>Dan Hobbs:</b> They are trained. %s</p><p><b>Tony Vaughan:</b> Is there an argument?</p><p><b>Dan Hobbs:</b> No.</p>
<p><b>Baroness Chakrabarti:</b> Mr Hobbs, I was interested. %s</p></body></html>""" % ((LONG,) * 6)
SEARCHED = """<div class="col-md-12 search-item"><a href="/Event/Index/18fec511-b2c5-4e38-8a2f-e5c376ff061d"></a>
<img alt="Human Rights (Joint Committee)"><h5>Start Time: Wednesday 2 December 2026 2.19pm</h5></div>"""
LOG = """<li class="logouter"><h4><span class="time-code" data-time="2026-12-02T14:19:49Z"> 14:19:49</span></h4>
<h4>Subject: Legislative Scrutiny</h4></li>"""


class Asked(unittest.TestCase):
    def test_the_committees_words(self):
        for said, words in (("clip Danny Kruger at the Health and Social Care Committee on 2 December", {"health", "social", "care"}),
                            ("clip X at the Joint Committee on Human Rights on 2 December", {"human", "rights"}),
                            ("clip X in committee on 3 May", set()), ("clip X on Tuesday", None)):
            self.assertEqual(cc.asked(said), words)

    def test_a_hyphenated_name_is_not_someone_elses_surname(self):
        people = [{"name": "Alex Davies-Jones"}, {"name": "Lord Jones"}]
        self.assertEqual(cd.find_member("clip Alex Davies-Jones on 3 April", people)["name"], "Alex Davies-Jones")


class Transcript(unittest.TestCase):
    def setUp(self):
        self.got = cc.transcript(PAGE)

    def test_a_questioner_gets_the_answers_until_another_member_speaks(self):
        one, = cc.exchanges(self.got, {"name": "Tony Vaughan"})
        self.assertTrue(one["asks"])
        self.assertIn("Is there an argument? No.", one["text"])
        self.assertNotIn("interested", one["text"])

    def test_a_witness_gets_their_answer_alone_and_the_chair_is_known(self):
        one, = cc.exchanges(self.got, {"name": "Anna Turley"})
        self.assertFalse(one["asks"])
        self.assertTrue(one["text"].startswith("Thank you very much."))
        self.assertEqual(len(cc.exchanges(self.got, {"name": "Alex Sobel"})), 1)

    def test_placed_by_the_words_since_the_log_says_it_opened(self):
        one, = cc.exchanges(self.got, {"name": "Tony Vaughan"})
        log = cc.log_times(LOG)
        lo, hi = cc.place(one, log, 0)
        at = log[0][0] + one["before"] / cc.PACE
        self.assertTrue(lo < at < hi and hi - lo < 20 * 60)


JUDGED = """<html><body><p>Members present: Lord Alli (The Chair); Baroness Prentis; Lord Isaac.</p>
<p><b>Chair:</b> Welcome. Please introduce yourselves. %s</p><p><b>Dr Stephenson:</b> I chair the Commission. %s</p>
<p><b>Lord Isaac:</b> Tell us about the definition of conversion practices.</p>
<p><b>Dr Stephenson:</b> The definition of conversion practices is broad. %s</p>
<p><b>Chair:</b> Thank you. Our next panel.</p><p><b>Bridget Phillipson:</b> I am Bridget Phillipson. %s</p>
<p><b>Baroness Prentis:</b> Do you accept that some parents will be prosecuted for conversion practices?</p>
<p><b>Bridget Phillipson:</b> My hope is that very few will be. But, yes, parents who commit an offence face the risk of
prosecution for conversion practices. %s</p></body></html>""" % ((LONG,) * 5)
TWO_PANELS = """<li class="logouter"><h4><span class="time-code" data-time="2026-12-14T16:18:21Z"> 16:18:21</span></h4>
<h4>Subject: Draft Conversion Practices Bill</h4></li>
<li class="logouter"><h4><span class="time-code" data-time="2026-12-14T16:18:22Z"> 16:18:22</span></h4>
<h4>Witness(es): Dr Mary-Ann Stephenson, Chair, EHRC</h4></li>
<li class="logouter"><h4><span class="time-code" data-time="2026-12-14T17:19:26Z"> 17:19:26</span></h4>
<h4>Witness(es): Rt Hon Bridget Phillipson MP, Minister for Women and Equalities</h4></li>"""


class Judged(unittest.TestCase):
    """No one named (Chris, 16 December 2026): the sharpest exchange of the session."""

    def test_the_pressed_question_with_a_yes_is_the_sharpest(self):
        got = cc.transcript(JUDGED)
        turns = cc.all_exchanges(got)
        self.assertEqual([t["who"] for t in turns], ["Chair", "Lord Isaac", "Chair", "Baroness Prentis"])
        best = cc.judge(turns, cc.judged_topics("the strongest exchange on conversion practices at the Joint Committee"))
        self.assertEqual((best["who"], best["answering"]), ("Baroness Prentis", "Bridget Phillipson"))

    def test_the_request_s_own_words_are_not_topics(self):
        self.assertEqual(cc.judged_topics("please clip the strongest exchange from the Joint Committee session on "
                                          "parents, with captions and our logo"), ["parents"])

    def test_a_second_panel_is_counted_from_its_own_log_line(self):
        got = cc.transcript(JUDGED)
        best = cc.all_exchanges(got)[-1]
        log = cc.log_times(TWO_PANELS)
        lo, hi = cc.place(best, log, 0, said=got["said"])
        panel = log[2][0]
        self.assertTrue(panel - cc.MOST_ROOM - 1 < lo < panel + 120 < hi)
        lo0, _hi0 = cc.place(best, log, 0)                  # without the turns: counted from the opening, as before
        self.assertLess(lo0, panel - 3000)


class JudgedDescribe(unittest.TestCase):
    def client(self):
        class Client:
            def get_json(self, url, *_a, **_k):
                if "/Document/" in url:
                    return {"data": base64.b64encode(JUDGED.encode()).decode()}
                return {"items": [{"id": 18498, "activityStartDate": "2026-12-14T17:15:00", "document": {"documentId": 1},
                                   "committees": [{"name": "Draft Conversion Practices Bill (Joint Committee)"}]},
                                  {"id": 1, "activityStartDate": "2026-12-14T10:00:00", "document": {"documentId": 1},
                                   "committees": [{"name": "Treasury Committee"}]}]}

            def get_text(self, url, *_a, **_k):
                return TWO_PANELS
        return Client()

    def test_a_link_and_no_name_is_judged(self):
        start = datetime.datetime(2026, 12, 14, 16, 18, 0, tzinfo=datetime.timezone.utc)
        old = lc.tools
        lc.tools = lambda: ("yt", "ff")
        try:
            got = lc.describe("<@U1> please clip the strongest exchange from Monday's Joint Committee session, with captions: "
                              "https://parliamentlive.tv/Event/Index/b0d93b02-e244-4625-957f-0f7b88cb1c07", None,
                              client=self.client(), today=datetime.date(2026, 12, 16), manifest=lambda *_a: ("m", start))
        finally:
            lc.tools = old
        self.assertEqual(got["name"], "")                   # no plate over the questioner; the reply names both
        self.assertIn("Bridget Phillipson's answer", got["found"])
        self.assertIn("b0d93b02", got["link"])
        self.assertTrue(got["found"].startswith("Baroness Prentis's question and Bridget Phillipson's answer, Draft Conversion"))
        self.assertIn("name a speaker", got["note"])

    def test_a_name_and_a_committee_with_no_subject_takes_their_sharpest(self):
        start = datetime.datetime(2026, 12, 14, 16, 18, 0, tzinfo=datetime.timezone.utc)
        day = datetime.date(2026, 12, 14)
        old = lc.tools
        lc.tools = lambda: ("yt", "ff")
        try:
            got = lc._describe_uk_committee({"id": 1, "name": "Bridget Phillipson"}, {"conversion", "practices"}, day, day,
                                            ["captions", "joint"], self.client(), manifest=lambda *_a: ("m", start),
                                            linked=("b0d93b02", cc.log_times(TWO_PANELS)))
        finally:
            lc.tools = old
        self.assertNotIn("nothing matched", got["note"])            # "captions" is about the clip, not a subject
        self.assertIn("risk of", got["speech_text"])                # the direct answer, not the opening thanks

    def test_no_name_and_no_committee_still_asks_for_one(self):
        with self.assertRaises(ValueError) as caught:
            lc.describe("<@U1> clip the best bit of yesterday", None, client=self.client(), today=datetime.date(2026, 12, 16))
        self.assertIn("couldn't tell whose speech", str(caught.exception))


class Westminster(unittest.TestCase):
    def client(self):
        outer = self

        class Client:
            def get_json(self, url, *_a, **_k):
                if "/Document/" in url:
                    return {"data": base64.b64encode(PAGE.encode()).decode()}
                outer.assertIn("EndDate=2026-12-23", url)      # the filter is on the day it was published
                return {"items": [{"id": 18435, "activityStartDate": "2026-12-02T14:15:00", "document": {"documentId": 1},
                                   "committees": [{"name": "Human Rights (Joint Committee)"}]},
                                  {"id": 1, "activityStartDate": "2026-12-03T14:15:00", "document": {"documentId": 1},
                                   "committees": [{"name": "Treasury Committee"}]}]}

            def get_text(self, url, *_a, **_k):
                return LOG if "/Logs/" in url else SEARCHED
        return Client()

    def test_found_in_the_transcript_and_on_parliament_tv(self):
        start = datetime.datetime(2026, 12, 2, 14, 19, 0, tzinfo=datetime.timezone.utc)
        day = datetime.date(2026, 12, 2)
        got = lc._describe_uk_committee({"id": 1, "name": "Tony Vaughan"}, {"human", "rights"}, day, day, [], self.client(),
                                        manifest=lambda *_a: ("m", start))
        self.assertIn("18fec511", got["link"])
        self.assertEqual(got["found"], "Tony Vaughan's question and the answers, Human Rights (Joint Committee) (Wednesday 2 December)")
        with self.assertRaises(lc.NotFound):
            lc._describe_uk_committee({"id": 1, "name": "Nigel Farage"}, {"human", "rights"}, day, day, [], self.client())

    def test_a_bill_committees_recording_is_the_sitting_already_running(self):
        listed = [("am", "Terminally Ill Adults (End of Life) Bill Start Time: Tuesday 11 March 2025 9.25am 9.25am"),
                  ("pm", "Terminally Ill Adults (End of Life) Bill Start Time: Tuesday 11 March 2025 2.00pm 2.00pm")]
        find = lambda at: cc.find_recording("Terminally Ill Adults (End of Life) Bill", "2025-03-11", at, lambda _u: "",
                                            lambda _p: listed, subject="Terminally Ill Adults (End of Life) Bill")[0]
        self.assertEqual((find(10 * 60), find(13 * 60), find(15 * 60)), ("am", "am", "pm"))


class Ireland(unittest.TestCase):
    def test_a_committees_page_is_a_link_and_has_a_name(self):
        link = "https://www.oireachtas.ie/en/oireachtas-tv/video-on-demand/joint-committee-on-foreign-affairs-and-trade/2026-11-24/"
        self.assertEqual(otv.parse_link(link), ("joint-committee-on-foreign-affairs-and-trade", "2026-11-24"))
        self.assertEqual(otv.committee_name("joint-committee-on-foreign-affairs-and-trade"),
                         "Joint Committee on Foreign Affairs and Trade")
        self.assertFalse(otv.is_committee("dail"))

    def test_the_days_meetings_from_the_api(self):
        uri = "https://data.oireachtas.ie/akn/ie/debateRecord/select_committee_on_health/2026-11-25/debate/main"
        rows = {"results": [{"debateRecord": {"uri": uri, "chamber": {"showAs": "Select Committee on Health"}}}] * 2}
        day = datetime.date(2026, 11, 25)
        self.assertEqual(cc.ie_meetings(day, day, lambda _u: rows),
                         [("2026-11-25", "select_committee_on_health", "Select Committee on Health")])


    def test_a_recording_without_a_clock_begins_when_the_page_says(self):
        page = '<a data-hls="https://video.oireachtas.ie/c/1/m.m3u8" data-time="15:10" data-title="Joint Committee">'
        master = "#EXT-X-STREAM-INF:BANDWIDTH=1,RESOLUTION=1280x720\nhls_1.m3u8\n"
        media = "".join("#EXTINF:10.0,\nhls_1_%d.ts\n" % n for n in range(600))
        fetch = lambda url: page if "video-on-demand" in url else master if url.endswith("m.m3u8") else media
        at = otv.clock("2026-11-24", "16:19:20")
        got = otv.source_for("joint-committee-on-foreign-affairs-and-trade", "2026-11-24", at, at + 60, fetch=fetch)
        uris, first = otv.pick_segments(got["segments"], at, at + 60)
        self.assertEqual((uris[0], otv.moment_text(first)), ("hls_1_416.ts", "16:19:20"))
        self.assertIsNone(otv.source_for("dail", "2025-11-24", at, at + 60, fetch=fetch))


    def test_a_committees_own_straps_are_blurred(self):
        from src import livewatch as lw
        self.assertEqual(lw.ie_graphics("Joint Committee on Health"), lw.IE_COMMITTEE_GRAPHICS)
        self.assertEqual(lw.ie_graphics("Dáil Éireann"), lw.IE_GRAPHICS)
        self.assertEqual(lw.ie_graphics(""), lw.IE_GRAPHICS)


class Republished(unittest.TestCase):
    def test_the_picture_is_named_by_the_master(self):
        from src import hlsfetch
        master = ('#EXT-X-MEDIA:TYPE=AUDIO,URI="vod-idx-2-audio_eng=64000.m3u8"\n#EXT-X-STREAM-INF:BANDWIDTH=3246000\n'
                  'vod-idx-2-video=3000000.m3u8\n#EXT-X-I-FRAME-STREAM-INF:URI="keyframes/vod-idx-2-video=3000000.m3u8"\n')
        self.assertEqual(hlsfetch.video_playlist(1080, master), "vod-idx-2-video=3000000.m3u8")
        self.assertEqual(hlsfetch.video_playlist(1080), "vod-idx-video=3000000.m3u8")


def canada():
    conn = sqlite3.connect(":memory:")
    conn.executescript("""
        CREATE TABLE ca_members (person_id, name, party, constituency, last_seen);
        CREATE TABLE ca_senators (person_id, name, affiliation, province, last_seen);
        INSERT INTO ca_members VALUES ('88316', 'Sean Fraser', 'Liberal', 'Central Nova', '2026-12-01');
        INSERT INTO ca_senators VALUES ('senator-217516', 'Simons, Paula', 'ISG', 'Alberta', '2026-12-01');
        CREATE TABLE ca_speeches (speech_id, sitting_key, date, time, text, person_id, chamber, forum);
        CREATE TABLE ca_committee_meetings (meeting_key, evidence_url);
        INSERT INTO ca_committee_meetings VALUES ('45-1-JUST-46', 'https://www.ourcommons.ca/x');
        INSERT INTO ca_speeches VALUES ('cmte-451-JUST-46-1', '45-1-JUST-46', '2026-11-19', '08:20',
            'Thank you, Madam Chair. I thank everyone.', '88316', 'commons', 'committee');
    """)
    return conn


def parlvu(url):
    if "GetContentEntityByYMD" in url:
        return b'{"ContentEntityDatas": [{"Id": 1, "Title": "JUST Meeting No. 4", "ActualStart": "x"}, ' \
               b'{"Id": 46158, "Title": "JUST Meeting No. 46", "ActualStart": "2026-11-19T08:17:34"}]}'
    return b'[{"Tag": "Floor Video", "AudioOnly": false, "Url": "https://v/2026-11-19/46158_JUST%20Meeting%20No.%2046_08-17-04_VL.mp4/playlist.m3u8"}]'


class Canada(unittest.TestCase):
    def test_a_minister_at_a_commons_committee(self):
        for said in ("clip Sean Fraser at the Justice committee on 19 November, Canada", "clip Sean Fraser on 19 November, Canada"):
            req = fc.ca_floor({"text": said}, canada(), today=datetime.date(2026, 12, 15), get=parlvu, src={})
            self.assertEqual((req["kind"], req["date"]), ("ca-parlvu", "2026-11-19"))
            self.assertEqual(req["start_s"], 176 - pv.BEFORE)      # 08:20 is 2:56 into a recording begun at 08:17:04
            self.assertIn("Justice and Human Rights committee", req["found"])

    def test_another_committee_that_day_is_not_it(self):
        with self.assertRaises(ValueError):
            fc.ca_floor({"text": "clip Sean Fraser at the Health committee on 19 November, Canada"}, canada(),
                        today=datetime.date(2026, 12, 15), get=parlvu, src={})

    def test_the_senates_is_placed_by_the_words_before_it_and_kept_to_twelve_minutes(self):
        got = pv.committee_window(datetime.date(2026, 11, 19), "JUST", 46, "08:20", 300, parlvu, spoken_before=4800)
        self.assertTrue(got["start_s"] < 176 + 4800 / pv.PACE < got["end_s"])
        self.assertLessEqual(got["end_s"] - got["start_s"], pv.CAP)

    def test_names_and_acronyms(self):
        self.assertEqual(cacc.wanted("at the Senate Legal and Constitutional Affairs committee"), (True, {"LCJC"}))
        self.assertEqual(cacc.wanted("at JUST on 2 May"), (True, {"JUST"}))
        self.assertEqual(cacc.wanted("in committee on 3 May"), (True, set()))
        self.assertEqual(cacc.wanted("on 3 May"), (False, set()))


if __name__ == "__main__":
    unittest.main()
