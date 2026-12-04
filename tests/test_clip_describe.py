"""Clip requests in words (src/clip_describe.py, tools/live_clip.py describe), 3 December 2026."""

import datetime
import importlib.util
import os
import sqlite3
import tempfile
import unittest

from src import clip_describe as cd
from src import slack_clips as sc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = datetime.date(2026, 12, 3)          # a Thursday
LONDON = datetime.timezone.utc              # December: London is on UTC


def live_clip():
    spec = importlib.util.spec_from_file_location("live_clip", os.path.join(ROOT, "tools", "live_clip.py"))
    lc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lc)
    return lc


PEOPLE = [{"id": 4858, "name": "Danny Kruger", "party": "Reform UK"},
          {"id": 5227, "name": "Jas Athwal", "party": "Labour"},
          {"id": 1, "name": "Sir Edward Leigh", "party": "Conservative"},
          {"id": 2, "name": "Baroness Finlay of Llandaff", "party": "Crossbench"},
          {"id": 3, "name": "Anna Kruger", "party": "Labour"}]


class Shapes(unittest.TestCase):
    def test_four_five_unless_another_is_asked_for(self):
        self.assertEqual(cd.shapes("Danny Kruger's speech yesterday"), ["portrait"])
        self.assertEqual(cd.shapes("as a 9:16 please"), ["vertical"])
        self.assertEqual(cd.shapes("16x9 and square"), ["landscape", "square"])
        self.assertEqual(cd.shapes("one for Reels and one for YouTube"), ["landscape", "vertical"])
        self.assertEqual(cd.shapes("all the shapes"), ["portrait", "landscape", "square", "vertical"])
        self.assertEqual(cd.shapes("a variety of cuts"), ["portrait", "landscape", "square", "vertical"])

    def test_whole_speech(self):
        self.assertTrue(cd.whole("the whole of his speech"))
        self.assertTrue(cd.whole("her full speech please"))
        self.assertFalse(cd.whole("the bit about schools"))


class When(unittest.TestCase):
    def test_days_in_words(self):
        y = datetime.date(2026, 12, 2)
        self.assertEqual(cd.when("yesterday", TODAY), (y, y))
        self.assertEqual(cd.when("this afternoon", TODAY), (TODAY, TODAY))
        self.assertEqual(cd.when("on Tuesday", TODAY), (datetime.date(2026, 12, 1),) * 2)
        self.assertEqual(cd.when("last Thursday", TODAY), (datetime.date(2026, 11, 26),) * 2)
        self.assertEqual(cd.when("on 26 November", TODAY), (datetime.date(2026, 11, 26),) * 2)
        self.assertEqual(cd.when("November 26th", TODAY), (datetime.date(2026, 11, 26),) * 2)
        self.assertEqual(cd.when("2026-11-25", TODAY), (datetime.date(2026, 11, 25),) * 2)
        self.assertEqual(cd.when("on 2/12", TODAY), (y, y))

    def test_this_week(self):
        self.assertEqual(cd.when("this week", TODAY), (datetime.date(2026, 11, 30), TODAY))

    def test_no_day_looks_back_a_fortnight(self):
        self.assertEqual(cd.when("Danny Kruger on assisted dying", TODAY),
                         (TODAY - datetime.timedelta(days=cd.LOOK_BACK_DAYS), TODAY))

    def test_a_future_date_is_last_year(self):
        self.assertEqual(cd.when("on 25 December", TODAY), (datetime.date(2025, 12, 25),) * 2)


class Member(unittest.TestCase):
    def test_full_name_possessive_and_honorific(self):
        self.assertEqual(cd.find_member("<@U0CLE85KQEQ> Danny Kruger's speech", PEOPLE)["id"], 4858)
        self.assertEqual(cd.find_member("clip Edward Leigh on the Bill", PEOPLE)["id"], 1)
        self.assertEqual(cd.find_member("Baroness Finlay of Llandaff yesterday", PEOPLE)["id"], 2)

    def test_a_middle_name_may_be_left_out(self):
        # the Sejm has two Bosaks, so the surname alone names no one; first name and surname do
        sejm = [{"id": "10/30", "name": "Karina Anna Bosak"}, {"id": "10/29", "name": "Krzysztof Bosak"}]
        self.assertEqual(cd.find_member("clip Karina Bosak on 20 October, Sejm", sejm)["id"], "10/30")
        self.assertIsNone(cd.find_member("clip Bosak on 20 October, Sejm", sejm))

    def test_a_surname_only_when_no_one_shares_it(self):
        self.assertEqual(cd.find_member("Athwal's speech", PEOPLE)["id"], 5227)
        self.assertIsNone(cd.find_member("Kruger's speech", PEOPLE))
        self.assertIsNone(cd.find_member("the minister's answer", PEOPLE))

    def test_accents_fold(self):
        people = [{"id": "x", "name": "Pádraig Mac Lochlainn", "last_name": "Mac Lochlainn"}]
        self.assertEqual(cd.find_member("Padraig Mac Lochlainn at Leaders' Questions", people)["id"], "x")


class Words(unittest.TestCase):
    def test_topic_words_leave_out_the_person_day_and_shapes(self):
        member = {"name": "Danny Kruger"}
        self.assertEqual(cd.topic_words("<@U0CLE85KQEQ> can you clip Danny Kruger's speech on assisted dying "
                                        "yesterday, 9:16 please", member), ["assisted", "dying"])

    def test_is_request(self):
        self.assertTrue(cd.is_request("Can you clip Danny Kruger's speech yesterday?"))
        self.assertTrue(cd.is_request("a video of Mary Lou McDonald at Leaders' Questions"))
        self.assertFalse(cd.is_request("How many signatures has the petition got?"))
        self.assertFalse(cd.is_request("What did Danny Kruger say?"))

    def test_topics_score_on_stems(self):
        self.assertEqual(cd.score_text("Funding for public libraries in Ilford", ["library", "funding"]), 2)


def heard(text, start=1000.0, pace=0.4):
    out, t = [], start
    for w in text.split():
        out.append((w, t, t + pace - 0.05))
        t += pace
    return out


class Span(unittest.TestCase):
    def test_a_short_speech_is_cut_whole(self):
        self.assertEqual(cd.choose_span([], 1000.0, 1100.0), (1000.0, 1100.0))

    def test_whole_when_asked(self):
        self.assertEqual(cd.choose_span([], 1000.0, 1600.0, whole_speech=True), (1000.0, 1600.0))

    def test_a_long_speech_gives_about_a_minute_around_the_topic(self):
        filler = " ".join(["Members will know this matters a great deal."] * 60)
        words = heard(filler + " Libraries are closing across Ilford. " + filler)
        a, b = cd.choose_span(words, words[0][1], words[-1][2], topics=["libraries"])
        lib = next(w[1] for w in words if w[0].lower().startswith("libraries"))
        self.assertLessEqual(a, lib)
        self.assertGreater(b, lib)
        self.assertTrue(cd.PART_MIN_S - 1 <= b - a <= cd.PART_MAX_S + 1, b - a)

    def test_a_long_speech_with_no_topic_opens(self):
        words = heard(" ".join(["This is one sentence of the speech."] * 80))
        a, b = cd.choose_span(words, words[0][1], words[-1][2])
        self.assertAlmostEqual(a, words[0][1], delta=0.5)
        self.assertTrue(cd.PART_MIN_S - 1 <= b - a <= cd.PART_MAX_S + 1)


class Speeches(unittest.TestCase):
    def test_a_speech_is_joined_across_short_interventions(self):
        lc = live_clip()
        t = lambda m: datetime.datetime(2026, 12, 2, 14, m, tzinfo=datetime.timezone.utc)
        rows = [{"member_id": 1, "text": "opening " * 300, "start": t(30), "end": t(32), "est_seconds": 120},
                {"member_id": 2, "text": "Will he give way?", "start": t(32), "end": t(33), "est_seconds": 8},
                {"member_id": 1, "text": "I will. " * 200, "start": t(33), "end": t(36), "est_seconds": 80},
                {"member_id": 3, "text": "A long reply " * 100, "start": t(36), "end": t(40), "est_seconds": 120},
                {"member_id": 1, "text": "Winding up.", "start": t(50), "end": t(51), "est_seconds": 6}]
        out = lc._speeches(rows, 1)
        self.assertEqual(len(out), 2)
        self.assertEqual((out[0]["start"], out[0]["end"]), (t(30), t(36)))
        self.assertIn("I will.", out[0]["text"])


class FakeClient:
    def __init__(self, json_answers=None, texts=None):
        self.json_answers, self.texts, self.asked = list(json_answers or []), dict(texts or {}), []

    def get_json(self, url, feed, name, archive=True):
        self.asked.append(url)
        return self.json_answers.pop(0)

    def get_text(self, url, feed, name):
        self.asked.append(url)
        if url not in self.texts:
            raise OSError("404")
        return self.texts[url]


def store():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE members (id, name, party, seat, house)")
    conn.execute("CREATE TABLE member_contact (member_id, kind, value)")
    conn.execute("CREATE TABLE ie_members (member_code, name, party, represents, last_name, house, end_date)")
    conn.execute("INSERT INTO members VALUES (5227, 'Jas Athwal', 'Labour', 'Ilford South', 'Commons')")
    conn.execute("INSERT INTO ie_members VALUES ('Mary-Lou-McDonald.D.2011-03-09', 'Mary Lou McDonald', "
                 "'Sinn Féin', 'Dublin Central', 'McDonald', 'dail', NULL)")
    return conn


SPEECH = ("I beg to move that this House has considered digital exclusion. " +
          "Libraries in Ilford are where people go online. " * 40)


class DescribeUK(unittest.TestCase):
    def test_finds_the_speech_its_recording_and_the_offsets(self):
        lc = live_clip()
        lc.tools = lambda: ("yt-dlp", "ffmpeg")
        search = {"Results": [
            {"DebateSectionExtId": "DEB1", "DebateSection": " Digital Exclusion", "Section": "Westminster Hall",
             "SittingDate": "2026-12-02T00:00:00", "ContributionText": "I beg to move that this House"},
            {"DebateSectionExtId": "DEB2", "DebateSection": "Engagements", "Section": "Commons Chamber",
             "SittingDate": "2026-12-02T00:00:00", "ContributionText": "Will the Prime Minister meet me"}]}
        debate = {"Items": [
            {"ItemType": "Contribution", "AttributedTo": "Jas Athwal (Ilford South) (Lab)", "MemberId": 5227,
             "Value": SPEECH, "Timecode": "2026-12-02T14:30:20", "OrderInSection": 1, "ExternalId": "c1"},
            {"ItemType": "Contribution", "AttributedTo": "Adam Dance (Yeovil) (LD)", "MemberId": 9,
             "Value": "Will the hon. Member give way?", "Timecode": "2026-12-02T14:34:00", "OrderInSection": 2,
             "ExternalId": "c2"}]}
        client = FakeClient([search, debate])
        event_start = datetime.datetime(2026, 12, 2, 14, 29, 56, tzinfo=datetime.timezone.utc)
        req = lc.describe("<@U0CLE85KQEQ> Jas Athwal's speech on libraries yesterday, square", store(),
                          client=client, today=TODAY,
                          events=lambda day, house: [("guid-bsl", "BSL - Westminster Hall"),
                                                     ("b4c434ff-230c-4084-9062-6a600fb4794d", "Westminster Hall")],
                          manifest=lambda guid, yt: ("m3u8", event_start))
        self.assertIn("memberId=5227", client.asked[0])
        self.assertIn("DEB1", client.asked[1])
        self.assertEqual(req["link"], "https://parliamentlive.tv/Event/Index/b4c434ff-230c-4084-9062-6a600fb4794d")
        # 14:30:20 is 24s in; less the window margin, from the start of the recording
        self.assertEqual(req["start_in"], cd.clock(max(0, 24 - cd.WINDOW_MARGIN_S)))
        self.assertEqual(req["shapes"], ["square"])
        self.assertEqual(req["name"], "Jas Athwal")
        self.assertIn("Libraries in Ilford", req["speech_text"])
        self.assertIn("Digital Exclusion (Westminster Hall, Wednesday 2 December)", req["found"])

    def test_nobody_named_is_said_plainly(self):
        lc = live_clip()
        with self.assertRaises(ValueError) as ctx:
            lc.describe("clip the minister's speech yesterday", store(), client=FakeClient(), today=TODAY)
        self.assertIn("whose speech", str(ctx.exception))


IE_RECORD = """<akomaNtoso xmlns="http://docs.oasis-open.org/legaldocml/ns/akn/3.0/CSD13">
<debate><meta><references>
<TLCPerson eId="MaryLouMcDonald" href="/ie/oireachtas/member/id/Mary-Lou-McDonald.D.2011-03-09"/>
<TLCPerson eId="MichealMartin" href="/ie/oireachtas/member/id/Micheal-Martin.D.1989-06-29"/>
</references></meta><debateBody>
<debateSection eId="dbsect_11"><heading>Leaders' Questions</heading>
<speech by="#MaryLouMcDonald"><from>Deputy Mary Lou McDonald</from><recordedTime time="2026-12-02T12:02:00"/>
<p>%s</p></speech>
<speech by="#MichealMartin"><from>The Taoiseach</from><recordedTime time="2026-12-02T12:06:00"/>
<p>I thank the Deputy for raising the issue of housing and I will answer it properly today.</p></speech>
</debateSection></debateBody></debate></akomaNtoso>""" % ("The housing crisis is getting worse every month. " * 50)


class DescribeIE(unittest.TestCase):
    def test_finds_the_turn_in_the_days_record(self):
        lc = live_clip()
        from src import ie_live
        url = ie_live.RECORD.format("dail", "2026-12-02")
        req = lc.describe("<@U0CLE85KQEQ> Mary Lou McDonald at Leaders' Questions yesterday, all shapes", store(),
                          client=FakeClient(texts={url: IE_RECORD}), today=TODAY)
        self.assertEqual(req["link"], "https://www.oireachtas.ie/en/oireachtas-tv/video-on-demand/dail/2026-12-02/")
        self.assertEqual(req["start_in"], "12:01:%02d" % (60 - cd.WINDOW_MARGIN_S))
        self.assertEqual(req["shapes"], ["portrait", "landscape", "square", "vertical"])
        self.assertIn("housing crisis", req["speech_text"])
        self.assertIn("Leaders' Questions (the Dáil, Wednesday 2 December)", req["found"])


class SlackFlow(unittest.TestCase):
    def test_a_request_in_words_is_found_cut_and_attached(self):
        lc = live_clip()
        with tempfile.TemporaryDirectory() as tmp:
            lc.LIVE = tmp
            lc.publish = lambda *a: False
            inbox = os.path.join(tmp, "inbox")
            os.makedirs(inbox)
            with open(os.path.join(inbox, "1.json"), "w") as fh:
                fh.write('{"channel": "C9RH217PZ", "ts": "300.0", "text": "<@U0CLE85KQEQ> Jas Athwal yesterday, '
                         'the bit about libraries, 16:9"}')
            sent, attached = [], []
            found = {"kind": "archive", "link": "https://parliamentlive.tv/Event/Index/x", "start_in": "0:00:00",
                     "end_in": "0:05:00", "name": "Jas Athwal", "shapes": ["landscape"], "topics": ["libraries"],
                     "speech_text": "...", "found": "Jas Athwal, Digital Exclusion (Westminster Hall, Wednesday 2 December)"}

            def cut(req, *a):
                req["speech_seconds"] = 260.0
                return {"seconds": 75, "files": {"landscape": __file__}, "link": "https://parliamentlive.tv/x"}

            done = lc.slack_requests({"inbox": inbox}, {}, None, None, None,
                                     send=lambda ch, ts, text: sent.append(text), cut=cut,
                                     find=lambda text: dict(found),
                                     attach=lambda ch, ts, text, paths: attached.append((text, paths)) or True,
                                     log=lambda *a: None)
            self.assertEqual(done, [("300.0", "ready")])
            self.assertEqual(sent[0], "Looking for it now.")
            self.assertTrue(sent[1].startswith("Found it: Jas Athwal, Digital Exclusion"))
            text, paths = attached[0]
            self.assertEqual(paths, [__file__])
            self.assertIn("(1:15, 16:9, with captions and our logo)", text)
            self.assertIn("best 1:15 of a 4:20 speech", text)
            self.assertIn("4:5, square, 9:16 too", text)


PREV_IE = {"kind": "archive", "link": "https://www.oireachtas.ie/en/oireachtas-tv/video-on-demand/dail/2026-12-02/",
           "start_in": "12:01:30", "end_in": "12:06:24", "name": "Mary Lou McDonald", "topics": [],
           "whole": False, "shapes": ["portrait"], "speech_text": "...",
           "found": "Mary Lou McDonald, Leaders' Questions (the Dáil, Wednesday 2 December)"}


class FollowUps(unittest.TestCase):
    """A reply in a clip thread changes the thread's request (3 December 2026)."""

    def test_try_again_is_the_same_request(self):
        req, change = sc.follow_up("<@U0CLE85KQEQ> While I retool you. Try again", PREV_IE)
        self.assertEqual(change, "again")
        self.assertEqual(req["speech_text"], "...")
        self.assertEqual(req["shapes"], ["portrait"])

    def test_shapes_length_and_times(self):
        req, change = sc.follow_up("now as 16:9", PREV_IE)
        self.assertEqual(req["shapes"], ["landscape"])
        self.assertEqual(change, "16:9")
        req, change = sc.follow_up("make it longer", PREV_IE)
        self.assertTrue(req["whole"])
        self.assertEqual(change, "the whole speech")
        self.assertFalse(sc.follow_up("shorter please", dict(PREV_IE, whole=True))[0]["whole"])
        self.assertEqual(sc.follow_up("all shapes", PREV_IE)[0]["shapes"], list(cd.ALL_SHAPES))
        # Irish clock times; one time with "start" takes PART_S from it; exact times drop the speech search
        req, change = sc.follow_up("start at 12:03:10", PREV_IE)
        self.assertEqual((req["start_in"], req["end_in"]), ("12:03:10", "12:04:25"))
        self.assertNotIn("speech_text", req)
        req, _ = sc.follow_up("from 12:03 to 12:04:30, square", PREV_IE)
        self.assertEqual((req["start_in"], req["end_in"], req["shapes"]), ("12:03:00", "12:04:30", ["square"]))
        uk = dict(PREV_IE, link="https://parliamentlive.tv/Event/Index/x")
        req, _ = sc.follow_up("start at 1:12:40", uk)
        self.assertEqual((req["start_in"], req["end_in"]), ("1:12:40", "1:13:55"))

    def test_new_requests_and_chat(self):
        self.assertEqual(sc.follow_up("can you clip Danny Kruger's speech yesterday?", PREV_IE), (None, None))
        self.assertEqual(sc.follow_up("https://parliamentlive.tv/Event/Index/1b2c3d4e-0000-4000-8000-1234567890ab 1:00 2:00", PREV_IE), (None, None))
        req, text = sc.follow_up("what a speech", PREV_IE)
        self.assertIsNone(req)
        self.assertEqual(text, sc.FOLLOW_HELP)

    def test_a_reply_in_the_thread_is_cut_from_its_request(self):
        lc = live_clip()
        with tempfile.TemporaryDirectory() as tmp:
            lc.LIVE = tmp
            lc.publish = lambda *a: False
            inbox = os.path.join(tmp, "inbox")
            os.makedirs(inbox)
            lc.remember_request("C9RH217PZ/100.0", PREV_IE)
            with open(os.path.join(inbox, "1.json"), "w") as fh:
                fh.write('{"channel": "C9RH217PZ", "ts": "200.0", "thread_ts": "100.0", '
                         '"text": "<@U0CLE85KQEQ> now as 16:9 and the whole speech"}')
            sent, cuts, attached = [], [], []

            def cut(req, *a):
                cuts.append(dict(req))
                return {"seconds": 213, "files": {"landscape": __file__}}

            def find(text):
                raise AssertionError("a follow-up is not looked up again")

            done = lc.slack_requests({"inbox": inbox}, {}, None, None, None,
                                     send=lambda ch, ts, text: sent.append((ts, text)), cut=cut, find=find,
                                     attach=lambda ch, ts, text, paths: attached.append((ts, text)) or True,
                                     log=lambda *a: None)
            self.assertEqual(done, [("200.0", "ready")])
            self.assertEqual(sent, [("100.0", "Cutting it again with 16:9; the whole speech now. "
                                              "It takes a few minutes.")])
            self.assertEqual(cuts[0]["shapes"], ["landscape"])
            self.assertTrue(cuts[0]["whole"])
            self.assertEqual(cuts[0]["speech_text"], "...")
            self.assertEqual(attached[0][0], "100.0")
            self.assertIn("Found: Mary Lou McDonald", attached[0][1])
            # the thread now remembers the changed request: "square" next keeps the whole speech
            self.assertTrue(lc.thread_requests()["C9RH217PZ/100.0"]["whole"])

    def test_a_first_request_is_remembered_for_its_thread(self):
        lc = live_clip()
        with tempfile.TemporaryDirectory() as tmp:
            lc.LIVE = tmp
            lc.publish = lambda *a: False
            inbox = os.path.join(tmp, "inbox")
            os.makedirs(inbox)
            with open(os.path.join(inbox, "1.json"), "w") as fh:
                fh.write('{"channel": "D1", "ts": "100.0", "text": "clip Mary Lou McDonald at Leaders\' Questions"}')
            lc.slack_requests({"inbox": inbox}, {}, None, None, None, send=lambda *a: None,
                              cut=lambda req, *a: (_ for _ in ()).throw(ValueError("no video")),
                              find=lambda text: dict(PREV_IE), attach=lambda *a: True, log=lambda *a: None)
            # remembered before the cut, so "try again" works after a failure
            self.assertEqual(lc.thread_requests()["D1/100.0"]["found"], PREV_IE["found"])


class Clean(unittest.TestCase):
    """A clean clip by request only: no logo, name plate or captions (3 December 2026)."""

    def test_words(self):
        for text in ("Mary Lou McDonald at Leaders' Questions, clean please", "no logo", "without captions",
                     "unbranded 9:16", "a raw cut", "no subs"):
            self.assertTrue(cd.clean(text), text)
        self.assertFalse(cd.clean("Danny Kruger's speech yesterday, 9:16"))
        self.assertTrue(cd.branded("with our logo please"))
        req, _ = sc.parse("<@U0CLE85KQEQ> https://parliamentlive.tv/Event/Index/1b2c3d4e-0000-4000-8000-1234567890ab "
                          "1:00 2:00 clean, 9:16")
        self.assertTrue(req["clean"])
        self.assertEqual(req["shapes"], ["vertical"])
        self.assertFalse(sc.parse("https://parliamentlive.tv/Event/Index/1b2c3d4e-0000-4000-8000-1234567890ab "
                                  "1:00 2:00")[0]["clean"])

    def test_follow_up_and_answer(self):
        req, change = sc.follow_up("same again but clean", PREV_IE)
        self.assertTrue(req["clean"])
        self.assertEqual(change, "no logo, name or captions")
        self.assertFalse(sc.follow_up("now with our logo", dict(PREV_IE, clean=True))[0]["clean"])
        text = sc.answer({"seconds": 60, "clean": True, "link": "https://x",
                          "post_credit": "Video: Oireachtas TV, (c) Houses of the Oireachtas"},
                         "https://page", ["portrait"], attached=True)
        self.assertIn("(1:00, 4:5, clean: no logo, name or captions)", text)
        self.assertIn("Video: Oireachtas TV", text)
        self.assertIn("with captions and our logo", sc.answer({"seconds": 60}, "https://page"))

    def test_the_render_leaves_out_logo_name_and_captions(self):
        lc = live_clip()
        graphs = []

        def run(cmd, timeout=None):
            graphs.append(cmd)
            return None

        lc.run = run
        lc.has_videotoolbox = lambda ff: False
        words = [("Hello", 100.5, 101.0), ("there", 101.1, 101.6)]
        member = {"name": "Mary Lou McDonald", "party": "Sinn Féin"}
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "w.mp4")
            open(src, "wb").close()
            for clean, credit in ((True, ""), (True, "Oireachtas TV"), (False, "")):
                graphs.clear()
                clip = {"id": "own-1", "start": 100.0, "end": 102.0, "passage": "Hello there", "clean": clean}
                lc.render(tmp, clip, member, {"edits": "full", "credit": credit}, "ffmpeg", words,
                          [(90.0, 120.0, src)], log=lambda *a: None)
                cmd = " ".join(graphs[-1])             # the render; the chunks are joined first
                ass_files = [n for n in os.listdir(os.path.join(tmp, "windows")) if n.endswith(".ass")]
                if clean and not credit:
                    self.assertNotIn("ass=", cmd)
                    self.assertNotIn("overlay", cmd)
                elif clean:
                    self.assertIn("ass=", cmd)              # the licence's credit only
                    self.assertNotIn("overlay", cmd)
                    with open(os.path.join(tmp, "windows", "own-1-portrait.ass"), encoding="utf-8") as fh:
                        doc = fh.read()
                    self.assertIn("Oireachtas TV", doc)
                    self.assertNotIn("Mary Lou McDonald", doc)
                    self.assertNotIn("Hello", doc)
                else:
                    self.assertIn("ass=", cmd)
                    with open(os.path.join(tmp, "windows", "own-1-portrait.ass"), encoding="utf-8") as fh:
                        self.assertIn("Hello", fh.read())
                for n in ass_files:
                    os.remove(os.path.join(tmp, "windows", n))


class IrishLayout(unittest.TestCase):
    """Oireachtas TV's burned-in graphics: picture above their straps, our panel below (3 December 2026)."""

    def test_a_long_credit_breaks_onto_two_lines_in_narrow_frames(self):
        from src import country_clips as cc
        credit = "Oireachtas TV, Dáil Éireann, 2 December 2026. © Houses of the Oireachtas, reproduced under licence"
        self.assertEqual(cc.credit_lines(credit, 34, 1080),
                         r"Oireachtas TV, Dáil Éireann, 2 December 2026.\N© Houses of the Oireachtas, reproduced under licence")
        self.assertEqual(cc.credit_lines(credit, 30, 1920), credit)
        self.assertEqual(cc.credit_lines("Parliamentlive.tv", 34, 1080), "Parliamentlive.tv")

    def test_the_panel_shapes(self):
        from src import livewatch as lw
        self.assertEqual(lw.panel_height("portrait"), 840)
        self.assertIn("crop=864:672:528:0", lw.panel_filter("portrait"))
        self.assertIn("pad=1080:1350:0:0", lw.panel_filter("portrait"))
        for k in ("vertical", "square", "portrait"):
            frame, _c, pos, _s, _ch, _w, (px, py), _l = lw.HOUSE[k]
            self.assertGreater(py, lw.panel_height(k), k)              # the name plate is on the panel
            self.assertGreater(pos[1] - 60, lw.panel_height(k), k)     # and so are the captions

    def test_the_credit_carries_the_house_and_date(self):
        lc = live_clip()
        t = "Oireachtas TV, {house}, {date}. © Houses of the Oireachtas, reproduced under licence"
        start = datetime.datetime(2026, 12, 2, 12, 3, tzinfo=datetime.timezone.utc).timestamp()
        self.assertEqual(lc.credit_text(t, {"start": start, "house_name": "Dáil Éireann"}),
                         "Oireachtas TV, Dáil Éireann, 2 December 2026. © Houses of the Oireachtas, "
                         "reproduced under licence")
        self.assertEqual(lc.credit_text(t, {"start": start}),
                         "Oireachtas TV, 2 December 2026. © Houses of the Oireachtas, reproduced under licence")
        self.assertEqual(lc.credit_text("", {"start": start}), "")
        self.assertIn("{date}", lc.settings("ie")["credit"])
        self.assertEqual(lc.settings("ie").get("layout"), "blur")
        self.assertFalse(lc.settings("uk").get("layout"))

    def test_render_uses_the_panel_and_no_plate_on_16_9(self):
        lc = live_clip()
        cmds = []
        lc.run = lambda cmd, timeout=None: cmds.append(" ".join(cmd))
        lc.has_videotoolbox = lambda ff: False
        words = [("Hello.", 100.5, 101.0), ("There.", 101.1, 101.6)]
        member = {"name": "Mary Lou McDonald", "party": "Sinn Féin"}
        cfg = {"edits": "full", "layout": "panel", "credit": "Oireachtas TV, {house}, {date}."}
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "w.mp4")
            open(src, "wb").close()
            clip = {"id": "own-2", "start": 1796220000.0, "end": 1796220002.0, "passage": "Hello. There.",
                    "house_name": "Dáil Éireann"}
            lc.render(tmp, clip, member, cfg, "ffmpeg", [(w, 1796219900 + a, 1796219900 + b) for w, a, b in words],
                      [(1796219990.0, 1796220020.0, src)], log=lambda *a: None)
            cmd = cmds[-1]                          # the render; the chunks are joined first
            # the recorded chunks joined by the concat filter, each to its own length (sound on picture)
            self.assertIn("atrim=end=30.000000,apad=whole_dur=30.000000", cmds[0])
            self.assertNotIn("-f concat", cmds[0])
            self.assertIn("pad=1080:1350:0:0:color=0x52575C", cmd)              # 4:5, 1:1, 9:16 on the panel
            self.assertIn("pad=1080:1920:0:0", cmd)
            self.assertIn("scale=1920:1080:flags=lanczos,setsar=1", cmd)        # 16:9 as broadcast
            w = os.path.join(tmp, "windows")
            with open(os.path.join(w, "own-2-landscape.ass"), encoding="utf-8") as fh:
                land = fh.read()
            with open(os.path.join(w, "own-2-portrait.ass"), encoding="utf-8") as fh:
                port = fh.read()
            self.assertNotIn("Mary Lou McDonald", land)                          # their strap names her
            self.assertIn("\\pos(960,610)", land)                               # captions above their strap
            self.assertIn("Mary Lou McDonald", port)
            self.assertIn("Oireachtas TV, Dáil Éireann, 2 December 2026.", port)


    def test_render_blurs_their_graphics_in_every_social_shape(self):
        """Chris, 3 December 2026: "The top third zoom isn't working ... Maybe add a blur to the burned on
        Dail menu?" Full frame, cropped as for Westminster, their graphics blurred; raw as broadcast."""
        from src import livewatch as lw
        lc = live_clip()
        cmds = []
        lc.run = lambda cmd, timeout=None: cmds.append(cmd)
        lc.has_videotoolbox = lambda ff: False
        words = [("Hello.", 100.5, 101.0), ("There.", 101.1, 101.6)]
        member = {"name": "Mary Lou McDonald", "party": "Sinn Féin"}
        cfg = {"edits": "full", "layout": "blur", "credit": "Oireachtas TV, {house}, {date}."}
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "w.mp4")
            open(src, "wb").close()
            clip = {"id": "own-3", "start": 1796220000.0, "end": 1796220002.0, "passage": "Hello. There.",
                    "house_name": "Dáil Éireann"}
            lc.render(tmp, clip, member, cfg, "ffmpeg", [(w, 1796219900 + a, 1796219900 + b) for w, a, b in words],
                      [(1796219990.0, 1796220020.0, src)], log=lambda *a: None)
            graph = cmds[-1][cmds[-1].index("-filter_complex") + 1]
            self.assertIn("split=2[sraw][pre]", graph)                       # raw leaves before the blur
            self.assertIn("[pre]" + lw.graphics_blur(), graph)
            self.assertNotIn("color=0x52575C", graph)                       # no panel
            for x, y, w, h in lw.IE_GRAPHICS:
                self.assertIn("drawbox=x=%d:y=%d:w=%d:h=%d:color=white" % (x, y, w, h), graph)
            with open(os.path.join(tmp, "windows", "own-3-landscape.ass"), encoding="utf-8") as fh:
                land = fh.read()
            self.assertIn("Mary Lou McDonald", land)                         # our plate, over the blurred band
            self.assertIn("Oireachtas TV, Dáil Éireann, 2 December 2026.", land)

    def test_the_blur_covers_every_strap_measured(self):
        from src import livewatch as lw
        def covered(x0, y0, x1, y1):
            return any(bx <= x0 * 1.5 and by <= y0 * 1.5 and bx + bw >= x1 * 1.5 and by + bh >= y1 * 1.5
                       for bx, by, bw, bh in lw.IE_GRAPHICS)
        for strap in ((72, 48, 184, 164), (128, 559, 1152, 664), (167, 517, 1152, 558), (675, 449, 1152, 558)):
            self.assertTrue(covered(*strap) or (covered(strap[0], 506, strap[2], strap[3])
                                                and covered(strap[0], strap[1], strap[2], 506)), strap)


class Failures(unittest.TestCase):
    def test_commands_and_timeouts_stay_out_of_slack(self):
        lc = live_clip()
        import subprocess
        text = lc.failure_text(subprocess.TimeoutExpired(["/Users/x/.local/bin/yt-dlp", "--no-warnings"], 600))
        self.assertNotIn("yt-dlp", text)
        self.assertIn("something went wrong on my side", text)
        self.assertNotIn("filter", lc.failure_text(RuntimeError("[AVFilterGraph] Error parsing filterchain")))
        self.assertEqual(lc.failure_text(ValueError("A clip can be at most 20 minutes.")),
                         "I couldn't cut that: A clip can be at most 20 minutes.")


class Escaping(unittest.TestCase):
    """Caption files and fonts under a path with spaces, a colon, a quote and a comma
    (the Mini's runner sits on "/Volumes/M6 Mini SSD/")."""

    def test_the_caption_burn_reads_an_awkward_path(self):
        import shutil
        import subprocess
        from src.ffmpegpick import find_ffmpeg, _has_libass
        ff = find_ffmpeg()
        if not ff or not _has_libass(ff):
            self.skipTest("no ffmpeg with libass here")
        lc = live_clip()
        with tempfile.TemporaryDirectory() as tmp:
            folder = os.path.join(tmp, "M6 Mini SSD", "it's: a, test")
            os.makedirs(os.path.join(folder, "fonts"))
            ass = os.path.join(folder, "own-1-portrait.ass")
            with open(ass, "w") as fh:
                fh.write("[Script Info]\nScriptType: v4.00+\nPlayResX: 320\nPlayResY: 240\n\n[V4+ Styles]\n"
                         "Format: Name, Fontname, Fontsize, PrimaryColour, Alignment\n"
                         "Style: Default,Arial,20,&H00FFFFFF,2\n\n[Events]\n"
                         "Format: Layer, Start, End, Style, Text\n"
                         "Dialogue: 0,0:00:00.00,0:00:01.00,Default,Hello\n")
            out = os.path.join(tmp, "o.mp4")
            graph = "color=c=black:s=320x240:d=1[b];[b]ass='%s':fontsdir='%s',format=yuv420p[v]" % (
                lc._esc(ass), lc._esc(os.path.join(folder, "fonts")))
            r = subprocess.run([ff, "-y", "-loglevel", "error", "-filter_complex", graph, "-map", "[v]", "-t", "0.5",
                                out], capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr[-300:])
            self.assertTrue(os.path.getsize(out) > 0)


if __name__ == "__main__":
    unittest.main()
