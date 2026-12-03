"""Clip requests in words (src/clip_describe.py, tools/live_clip.py describe), 3 December 2026."""

import datetime
import importlib.util
import os
import sqlite3
import tempfile
import unittest

from src import clip_describe as cd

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
