"""The live clip's pure parts (src/livewatch.py)."""
import datetime
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import livewatch as lw  # noqa: E402

UTC = datetime.timezone.utc
MEMBERS = [
    {"id": 1, "name": "Jim Shannon", "party": "DUP", "seat": "Strangford"},
    {"id": 2, "name": "Danny Kruger", "party": "Reform UK", "seat": "East Wiltshire"},
    {"id": 3, "name": "Kim Leadbeater", "party": "Labour", "seat": "Spen Valley"},
    {"id": 4, "name": "Kim Johnson", "party": "Labour", "seat": "Liverpool Riverside"},
]


def spoken(text, start=0.0, pace=0.4):
    out, t = [], start
    for w in text.split():
        out.append((w, t, t + pace * 0.9))
        t += pace
    return out


class ChunkTests(unittest.TestCase):
    def test_first_chunk_is_one_chunk_behind_live(self):
        now = datetime.datetime(2026, 12, 1, 12, 0, 0, tzinfo=UTC)
        a, b = lw.next_chunk(None, now)
        self.assertEqual(b, now - datetime.timedelta(seconds=lw.LAG_S))
        self.assertEqual((b - a).total_seconds(), lw.CHUNK_S)

    def test_chunks_follow_on_and_wait_when_too_short(self):
        now = datetime.datetime(2026, 12, 1, 12, 0, 0, tzinfo=UTC)
        last = now - datetime.timedelta(seconds=lw.LAG_S + 5)
        self.assertIsNone(lw.next_chunk(last, now))
        last = now - datetime.timedelta(seconds=lw.LAG_S + 200)
        a, b = lw.next_chunk(last, now)
        self.assertEqual(a, last)
        self.assertEqual((b - a).total_seconds(), lw.CHUNK_S)

    def test_overlapping_words_are_dropped(self):
        t = [("a", 10.0, 10.3), ("b", 10.4, 10.7)]
        got = lw.append_words(t, [("b", 10.4, 10.7), ("c", 11.0, 11.2)])
        self.assertEqual([w for w, _a, _b in got], ["a", "b", "c"])


class SpeakerTests(unittest.TestCase):
    def test_called_by_name(self):
        self.assertEqual(lw.match_member(["Jim", "Shannon."], MEMBERS)["id"], 1)

    def test_called_by_seat(self):
        got = lw.match_member("the hon. Member for Spen Valley.".split(), MEMBERS)
        self.assertEqual(got["id"], 3)

    def test_whisper_misspelling_still_matches(self):
        self.assertEqual(lw.match_member(["Danny", "Kruga."], MEMBERS)["id"], 2)

    def test_first_name_alone_is_refused(self):
        # "Kim" fits two members: no name plate rather than a wrong one
        self.assertIsNone(lw.match_member(["Kim."], MEMBERS))

    def test_turns_split_at_the_chairs_calls(self):
        words = spoken("Order. I call Jim Shannon. Thank you Madam Deputy Speaker. "
                       "I call Danny Kruger. I rise to speak.")
        calls = lw.chair_calls(words, MEMBERS)
        self.assertEqual([m["id"] for _i, m in calls], [1, 2])
        ts = lw.turns(words, calls)
        named = [t for t in ts if t["member"]]
        self.assertEqual(lw.text_of(words, named[0]["start_i"], named[0]["end_i"]),
                         "Thank you Madam Deputy Speaker.")
        self.assertTrue(named[0]["closed"])
        self.assertFalse(named[1]["closed"])
        self.assertIsNone(ts[0]["member"])          # "Order." before the first call


class CandidateTests(unittest.TestCase):
    SPEECH = ("Thank you. Assisted suicide would put pressure on the most vulnerable people in our country "
              "to end their lives early, and that is why I cannot support this Bill. Disabled people have told "
              "me again and again that they fear assisted suicide will be seen as a duty rather than a choice. "
              "The safeguards in this Bill are not strong enough to protect them from coercion by relatives. "
              "Palliative care across the country is patchy and underfunded, and people should be offered "
              "real care before anyone offers them assisted suicide. I urge every Member to vote against it.")

    def setUp(self):
        self.pats = [re.compile(r"assisted suicide", re.I)]

    def test_open_turn_waits_until_the_passage_settles(self):
        words = spoken("I call Jim Shannon. " + self.SPEECH)
        turn = lw.turns(words, lw.chair_calls(words, MEMBERS))[-1]
        c = lw.candidate(words, turn, self.pats, transcript_end=words[-1][2])
        self.assertIsNotNone(c)
        self.assertIn("assisted suicide", c["passage"].lower())
        late = lw.candidate(words, turn, self.pats, transcript_end=c["end"] + lw.SETTLE_S + 1)
        self.assertTrue(late["ready"])

    def test_off_topic_turn_has_no_clip(self):
        words = spoken("I call Jim Shannon. The bus services in my constituency are a disgrace and I want "
                       "the Minister to meet me to discuss the timetable and the fares as soon as possible.")
        turn = lw.turns(words, lw.chair_calls(words, MEMBERS))[-1]
        self.assertIsNone(lw.candidate(words, turn, self.pats, transcript_end=999))

    def test_clip_id_is_stable_across_listens(self):
        a = lw.clip_id("g", 1000.0, "Assisted suicide would put pressure")
        self.assertEqual(a, lw.clip_id("g", 1010.0, "Assisted suicide would put pressure"))


class PostTests(unittest.TestCase):
    LINK = "https://parliamentlive.tv/Event/Index/x?in=01:02:03"

    def test_post_is_a_factual_report_with_source(self):
        p = lw.post_text(MEMBERS[0], "Commons", "Terminally Ill Adults Bill", "It is wrong.", self.LINK)
        self.assertIn("DUP MP Jim Shannon in the House of Commons", p)
        self.assertNotIn("Strangford", p)
        self.assertIn(self.LINK, p)
        self.assertIn("parliamentlive.tv", p)
        self.assertEqual(lw.post_problems(p, self.LINK), [])
        self.assertNotIn("—", p)

    def test_money_asks_are_refused(self):
        p = lw.post_text(None, "Commons", "", "Words.", self.LINK) + "\nDonate today to stop it"
        self.assertTrue(lw.post_problems(p, self.LINK))
        self.assertTrue(lw.post_problems("Chip in £5 " + self.LINK, self.LINK))

    def test_long_passage_is_shortened_on_a_word(self):
        p = lw.post_text(None, "Lords", "", "word " * 200, self.LINK)
        self.assertIn("House of Lords", p)
        self.assertIn("word...", p)


class XTextTests(unittest.TestCase):
    LINK = "https://parliamentlive.tv/Event/Index/0d4a7a2e-0000-0000-0000-000000000000?in=02:13:45"

    def test_fits_280_with_links_counted_as_23(self):
        t = lw.x_text("Jim Shannon (DUP, Strangford)", "word " * 300, self.LINK)
        self.assertLessEqual(lw.weighted_length(t), 280)
        self.assertIn(self.LINK, t)
        self.assertEqual(lw.post_problems(t, self.LINK), [])

    def test_short_passage_is_whole(self):
        self.assertIn("\u201cIt is wrong.\u201d", lw.x_text("Jim Shannon", "It is wrong.", self.LINK))

    def test_no_footage_credit(self):
        t = lw.x_text("Jim Shannon", "It is wrong.", self.LINK)
        p = lw.post_text(MEMBERS[0], "Commons", "Assisted Dying", "It is wrong.", self.LINK)
        for text in (t, p):
            self.assertNotIn("Footage", text)
            self.assertIn(self.LINK, text)

    def test_an_opponent_claims_and_is_quoted_exactly(self):
        t = lw.x_text("Kim Leadbeater (Labour)", "There are multiple checks for coercion.", self.LINK, side="opponent")
        self.assertTrue(t.startswith("Kim Leadbeater (Labour) claims:"))
        self.assertIn("\u201cThere are multiple checks for coercion.\u201d", t)
        self.assertTrue(lw.x_text("Jim Shannon", "Words.", self.LINK, side="ally").startswith("Jim Shannon:"))
        p = lw.post_text(MEMBERS[2], "Commons", "Assisted Dying", "Words.", self.LINK, side="opponent")
        self.assertIn("Labour MP Kim Leadbeater claimed in the House of Commons today", p)

    def test_no_hashtags(self):
        """Chris, 29 November 2026: "No hash tags are necessary on X. In fact,
        they're actively punished now"."""
        self.assertFalse(hasattr(lw, "hashtag"))
        t = lw.thread_opener("the Terminally Ill Adults (End of Life) Bill", "Commons", "https://x.example/a")
        self.assertNotIn("#", t)


class NamingTests(unittest.TestCase):
    """Chris, 29 November 2026: "include the MPs X handle for where one exists.
    Where it doesn't we don't need to state their constituency. Go with
    something like Labour MP Dr Simon Opher"."""

    def test_party_and_role_no_seat(self):
        self.assertEqual(lw.who_of({"name": "Dr Simon Opher", "party": "Labour", "seat": "Stroud",
                                    "house": "Commons"}), "Labour MP Dr Simon Opher")
        self.assertEqual(lw.who_of({"name": "Baroness Finlay of Llandaff", "party": "Crossbench",
                                    "house": "Lords"}), "Crossbench peer Baroness Finlay of Llandaff")
        self.assertEqual(lw.who_of({"name": "Lord Bishop of Newcastle", "party": "Bishops", "house": "Lords"}),
                         "Lord Bishop of Newcastle")
        # the Sejm's unaffiliated MPs carry "niez." (niezrzeszony) as their club: no party in the title
        self.assertEqual(lw.who_of({"name": "Łukasz Mejza", "party": "niez.", "house": "Sejm"}), "Łukasz Mejza")

    def test_handle_where_we_hold_one(self):
        m = {"name": "Jim Shannon", "party": "Democratic Unionist Party", "house": "Commons",
             "x": "https://twitter.com/jimshannonmp"}
        self.assertEqual(lw.who_of(m), "DUP MP Jim Shannon (@jimshannonmp)")
        self.assertEqual(lw.x_handle("https://x.com/Kim_Leadbeater/"), "@Kim_Leadbeater")
        self.assertEqual(lw.x_handle("https://twitter.com/intent/user?id=1"), "")


class FrameTests(unittest.TestCase):
    """Chris, 29 November 2026: "interpret what they say more and spin it for
    our side"."""
    OPHER = {"name": "Dr Simon Opher", "party": "Labour", "house": "Commons"}

    def test_every_frame_fits_with_a_long_name_and_names_who(self):
        lw.rebuttals()
        for r in lw.rebuttals() + lw._FRAMES["ally"]:
            self.assertIn("{who}", r["frame"], r["id"])
            self.assertLessEqual(len(r["frame"]), 115, r["id"])
            self.assertNotIn("#", r["frame"])
            self.assertIsNone(lw.FORBIDDEN.search(r["frame"]), r["id"])

    def test_an_opponents_claim_is_framed_and_quoted_exactly(self):
        q = "These are the most robust safeguards anywhere, with two doctors and a panel."
        head = lw.frame(self.OPHER, q, "opponent", q)
        self.assertTrue(head.startswith("Labour MP Dr Simon Opher claims "), head)
        link = "https://parliamentlive.tv/Event/Index/x?in=00:14:42"
        t = lw.x_text(lw.who_of(self.OPHER), q, link, side="opponent", head=head)
        self.assertIn("\u201c%s\u201d" % q, t)
        self.assertLessEqual(lw.weighted_length(t), lw.X_LIMIT)

    def test_a_thread_does_not_repeat_a_frame_while_another_fits(self):
        used = set()
        a = lw.frame(self.OPHER, "Two doctors and a panel will check for coercion.", "opponent", used=used)
        b = lw.frame(self.OPHER, "Two doctors and a panel will check for coercion.", "opponent", used=used)
        self.assertNotEqual(a, b)
        self.assertEqual(len(used), 2)

    def test_an_ally_frame_and_plain_fallbacks(self):
        m = {"name": "Jim Shannon", "party": "Democratic Unionist Party", "house": "Commons"}
        self.assertIn("palliative care", lw.frame(m, "Fund palliative care.", "ally"))
        self.assertEqual(lw.frame(m, "Fisheries quotas.", "ally"), "")
        self.assertEqual(lw.frame(m, "Palliative care.", "open"), "")
        self.assertEqual(lw.frame(None, "Palliative care.", "ally"), "")


class CounterTests(unittest.TestCase):
    """Chris, 29 November 2026: "when an opponent makes a claim we can add in
    responses that counter it either from UK evidence or jurisdictions around
    the world"."""

    def test_every_answer_is_sourced_and_fits_one_post(self):
        for r in lw.rebuttals():
            text = "%s\n\n%s" % (r["reply"].strip(), r["url"])
            self.assertLessEqual(lw.weighted_length(text), lw.X_LIMIT, r["id"])
            self.assertTrue(r["url"].startswith("https://www.oregon.gov/") or r["url"].startswith("https://www.canada.ca/"))
            self.assertEqual(lw.post_problems(text, r["url"]), [], r["id"])

    def test_opponents_get_answers_and_no_one_else(self):
        words = ("There are multiple checks for coercion throughout the process, and it is for people "
                 "with six months or less to live.")
        got = [c["id"] for c in lw.counters(words, "opponent")]
        self.assertEqual(len(got), 2)
        self.assertIn("burden", got)
        self.assertEqual(lw.counters(words, "ally"), [])
        self.assertEqual(lw.counters("Fisheries quotas.", "opponent"), [])

    def test_thread_opener_fits(self):
        t = lw.thread_opener("the Terminally Ill Adults (End of Life) Bill", "Commons",
                             "https://parliamentlive.tv/Event/Index/x")
        self.assertLessEqual(lw.weighted_length(t), lw.X_LIMIT)
        self.assertTrue(t.startswith("LIVE: MPs are debating"))


class SitePageTests(unittest.TestCase):
    """What the Key debate today page is given (partner_site/api/live.js)."""

    def setUp(self):
        self.words = spoken("Order. I call Jim Shannon. " + CandidateTests.SPEECH + " I call Danny Kruger. I rise.",
                            start=1764590400.0)
        self.turns = lw.turns(self.words, lw.chair_calls(self.words, MEMBERS))
        self.pats = [re.compile(r"assisted suicide", re.I)]
        self.meta = {"sitting": "abcd1234", "title": "Assisted Dying", "house": "Commons", "venue": "House of Commons"}

    def test_speakers_newest_first_with_scores(self):
        st = lw.site_state(self.meta, self.words, self.turns, self.pats,
                           {1: {"placement": "++", "record": "Last vote on this issue: with us (2025-06-20)."}},
                           [], "live", datetime.datetime(2026, 12, 1, 12, 0, tzinfo=UTC))
        names = [s["name"] for s in st["speakers"]]
        self.assertEqual(names, ["Danny Kruger", "Jim Shannon"])
        jim = st["speakers"][1]
        self.assertEqual(jim["placement"], "++")
        self.assertEqual(jim["mentions"], 3)
        self.assertFalse(jim["speaking"])
        self.assertTrue(st["speakers"][0]["speaking"])

    def test_only_clips_on_the_site_are_listed(self):
        clips = [{"id": "c1", "start": 1764590500.0, "passage": "P", "member": MEMBERS[0], "site": None},
                 {"id": "c2", "start": 1764590600.0, "passage": "Q", "member": MEMBERS[1],
                  "site": {"landscape": "live/2026-12-01/abcd1234/c2-landscape.mp4"}}]
        st = lw.site_state(self.meta, self.words, self.turns, self.pats, {}, clips, "live",
                           datetime.datetime(2026, 12, 1, 12, 0, tzinfo=UTC))
        self.assertEqual([c["id"] for c in st["clips"]], ["c2"])

    def test_the_api_serves_every_path_the_mini_writes(self):
        src = open(os.path.join(ROOT, "partner_site", "api", "live.js")).read()
        rx = re.search(r"const FILE = /(.+)/;", src).group(1)
        cid = lw.clip_id("0d4a7a2e-1111", 1764590500.0, "Assisted suicide")
        for c in (cid, "full-" + cid, "own-2611292215ab"):
            for key in lw.FORMAT_KEYS + ("srt",):
                self.assertRegex(lw.site_path("2026-12-01", "0d4a7a2e", c, key), rx)
        self.assertRegex("live/2026-12-01/0d4a7a2e/%s" % lw.proxy_name(42), rx)
        self.assertRegex("live/2026-12-01/arc-0d4a7a2e/own-x1-raw.mp4", rx)
        self.assertNotRegex("live/2026-12-01/0d4a7a2e/../../packs/x.json", rx)

    def test_page_gets_the_stream_and_the_formats(self):
        meta = dict(self.meta, stream="https://example.test/live.m3u8")
        st = lw.site_state(meta, self.words, self.turns, self.pats, {}, [], "live",
                           datetime.datetime(2026, 12, 1, 12, 0, tzinfo=UTC))
        self.assertEqual(st["stream"], "https://example.test/live.m3u8")
        self.assertEqual([f["key"] for f in st["formats"]], list(lw.FORMAT_KEYS))
        self.assertTrue(all(f["label"] and f["for"] for f in st["formats"]))


class FormatTests(unittest.TestCase):
    def test_raw_and_every_social_shape(self):
        sizes = {f[0]: (f[3], f[4]) for f in lw.FORMATS}
        self.assertEqual(sizes, {"raw": (1920, 1080), "landscape": (1920, 1080), "vertical": (1080, 1920),
                                 "square": (1080, 1080), "portrait": (1080, 1350)})

    def test_letterbox_keeps_the_whole_picture(self):
        vf = lw.letterbox(1080, 1920)
        self.assertIn("scale=1080:1920:force_original_aspect_ratio=decrease", vf)
        self.assertIn("pad=1080:1920", vf)
        self.assertNotIn("crop", vf)

    def test_site_paths(self):
        self.assertEqual(lw.site_path("2026-12-01", "s1", "c1", "square"), "live/2026-12-01/s1/c1-square.mp4")
        self.assertEqual(lw.site_path("2026-12-01", "s1", "c1", "srt"), "live/2026-12-01/s1/c1.srt")


class SuggestTests(unittest.TestCase):
    """What to post, and the quote for X (Chris, 29 November 2026)."""

    def setUp(self):
        self.pats = [re.compile(r"assisted suicide", re.I)]
        self.passage = CandidateTests.SPEECH

    def test_quote_is_whole_sentences_word_for_word_and_fits_x(self):
        q = lw.best_quote(self.passage, self.pats)
        self.assertTrue(q)
        self.assertIn(q, " ".join(self.passage.split()))
        self.assertLessEqual(len(q), lw.QUOTE_ROOM)
        self.assertTrue(q[0].isupper() and q.rstrip()[-1] in ".!")
        self.assertRegex(q, r"(?i)assisted suicide")

    def test_no_quote_when_nothing_stands_alone(self):
        self.assertEqual(lw.best_quote("Will the Minister tell us when?", self.pats), "")

    def test_x_post_built_on_the_quote_fits_280(self):
        q = lw.best_quote(self.passage, self.pats)
        text = lw.x_text("Jim Shannon (DUP, Strangford)", q, "https://parliamentlive.tv/Event/Index/x?in=12:00:00")
        self.assertLessEqual(lw.weighted_length(text), lw.X_LIMIT)
        self.assertIn("\u201c%s\u201d" % q, text)
        self.assertEqual(lw.post_problems(text, "https://parliamentlive.tv/Event/Index/x?in=12:00:00"), [])

    def test_ally_on_the_issue_is_post_now(self):
        g = lw.suggest(MEMBERS[0], {"placement": "++", "record": "Last vote on this issue: with us (2025-06-20)."},
                       self.passage, self.pats, "A line.")
        self.assertEqual(g["verdict"], "Post now")
        self.assertIn("with us", g["why"])

    def test_opponent_is_cast_as_a_claim_and_answered(self):
        g = lw.suggest(MEMBERS[2], {"placement": "--"}, self.passage, self.pats, "A line.")
        self.assertEqual(g["verdict"], "Worth posting")
        self.assertIn("claim", g["why"])

    def test_unnamed_speaker_or_no_line_is_held(self):
        self.assertEqual(lw.suggest(None, {}, self.passage, self.pats, "A line.")["verdict"], "Hold")
        self.assertEqual(lw.suggest(MEMBERS[0], {"placement": "+"}, self.passage, self.pats, "")["verdict"], "Hold")

    def test_post_next_is_the_best_clip_on_the_site(self):
        mk = lambda cid, start, verdict, site=True: {
            "id": cid, "start": start, "site": {"raw": "x"} if site else None,
            "suggest": {"verdict": verdict, "rank": lw._ORDER[verdict] * 100}}
        clips = [mk("a", 1, "Worth posting"), mk("b", 2, "Post now", site=False), mk("c", 3, "Post now"),
                 mk("d", 4, "Optional")]
        self.assertEqual(lw.post_next(clips), "c")
        self.assertIsNone(lw.post_next([mk("e", 1, "Hold")]))


class FullSpeechTests(unittest.TestCase):
    def setUp(self):
        self.words = spoken("Order. I call Jim Shannon. " + CandidateTests.SPEECH + " Order. I call Danny Kruger. I rise.")
        self.turns = lw.turns(self.words, lw.chair_calls(self.words, MEMBERS))
        self.pats = [re.compile(r"assisted suicide", re.I)]

    def test_whole_turn_without_the_chair(self):
        got = lw.full_speech(self.words, self.turns[1], self.pats)
        self.assertEqual(got["kind"], "full")
        self.assertTrue(got["passage"].startswith("Thank you."))
        self.assertTrue(got["passage"].endswith("vote against it."))
        self.assertNotIn("Order", got["passage"])

    def test_not_while_speaking_or_off_the_issue(self):
        self.assertIsNone(lw.full_speech(self.words, self.turns[-1], self.pats))      # still open
        other = [re.compile(r"fisheries", re.I)]
        self.assertIsNone(lw.full_speech(self.words, self.turns[1], other))


class CutTests(unittest.TestCase):
    def test_house_style_fills_each_frame(self):
        self.assertEqual(lw.frame_filter("landscape"), "scale=1920:1080:flags=lanczos,setsar=1")
        self.assertIn("crop=608:1080:656:0,scale=1080:1920", lw.frame_filter("vertical"))
        self.assertIn("crop=1080:1080:420:0,scale=1080:1080", lw.frame_filter("square"))
        self.assertIn("crop=864:1080:528:0,scale=1080:1350", lw.frame_filter("portrait"))
        self.assertEqual(set(lw.HOUSE), set(lw.FORMAT_KEYS) - {"raw"})

    def test_hardware_encoder_when_there(self):
        self.assertIn("h264_videotoolbox", lw.encoder(True, "square"))
        # the House stream carries caption SEI that VideoToolbox would pass through broken
        self.assertEqual(lw.encoder(True, "raw")[-2:], ["-a53cc", "0"])
        self.assertIn("libx264", lw.encoder(False, "raw"))

    def test_concat_plan_from_the_recording(self):
        chunks = [[100.0, 130.0, "a.mp4"], [130.0, 160.0, "b.mp4"], [160.0, 190.0, "c.mp4"]]
        parts, offset = lw.concat_plan(chunks, 125.0, 170.0)
        self.assertEqual([p for p, _k in parts], ["a.mp4", "b.mp4", "c.mp4"])
        self.assertAlmostEqual(offset, 25.0)
        self.assertIsNone(lw.concat_plan(chunks, 150.0, 200.0))                    # not recorded yet
        self.assertIsNone(lw.concat_plan([chunks[0], chunks[2]], 125.0, 170.0))   # a hole

    def test_custom_limits(self):
        self.assertEqual(lw.custom_problem(100, 160, 50, 500), "")
        self.assertIn("before the end", lw.custom_problem(160, 100, 50, 500))
        self.assertIn("20 minutes", lw.custom_problem(100, 100 + 21 * 60, 50, 5000))
        self.assertIn("recorded", lw.custom_problem(400, 600, 50, 500))

    def test_player_segment_follows_on(self):
        cmd = lw.proxy_command("ffmpeg", "c.mp4", "p.ts", 60.0, False)
        self.assertIn("scale=-2:360,format=yuv420p", cmd)
        self.assertEqual(cmd[cmd.index("-output_ts_offset") + 1], "60.000")
        self.assertEqual(cmd[-3:], ["-f", "mpegts", "p.ts"])


class ArchiveTests(unittest.TestCase):
    def test_parliament_tv_links(self):
        g = "c8deb0ac-e6c8-4105-bfbc-92c97d5705f7"
        self.assertEqual(lw.parse_link("https://parliamentlive.tv/Event/Index/%s?in=01:02:03" % g), (g, 3723))
        self.assertEqual(lw.parse_link("https://parliamentlive.tv/Event/Index/%s" % g), (g, None))
        self.assertEqual(lw.parse_link("https://example.com/%s" % g), (None, None))
        self.assertEqual(lw.parse_in("62:03"), 3723)
        self.assertIsNone(lw.parse_in("soon"))

    def test_archive_limits(self):
        self.assertEqual(lw.archive_problem("g", 60, 120), "")
        self.assertIn("link", lw.archive_problem(None, 60, 120))
        self.assertIn("start and an end", lw.archive_problem("g", None, 120))


class XThreadTests(unittest.TestCase):
    """Chris, 29 November 2026: "it should all fit within the X's character
    allowance in one post as we'll thread many videos after one another"."""

    def test_every_kind_fits_one_post(self):
        link = "https://parliamentlive.tv/Event/Index/c8deb0ac-e6c8-4105-bfbc-92c97d5705f7?in=01:02:03"
        long_speech = " ".join([CandidateTests.SPEECH] * 6)
        for passage in (CandidateTests.SPEECH, long_speech, "Short.", ""):
            q = lw.best_quote(passage, [re.compile(r"assisted suicide", re.I)])
            text = lw.x_text("The Rt Hon. Member With A Very Long Name Indeed (Conservative, Somewhere-upon-Thames)",
                             q or passage, link)
            self.assertLessEqual(lw.weighted_length(text), lw.X_LIMIT, text)

    def test_long_clips_are_flagged_for_x(self):
        st = lw.site_state({"sitting": "s"}, [], [], [], {}, [
            {"id": "a", "start": 1.0, "passage": "P", "seconds": 300.0, "site": {"raw": "x"}},
            {"id": "b", "start": 2.0, "passage": "P", "seconds": 50.0, "site": {"raw": "x"}}], "live",
            datetime.datetime(2026, 12, 1, 12, 0, tzinfo=UTC))
        ok = {c["id"]: c["x_video_ok"] for c in st["clips"]}
        self.assertEqual(ok, {"a": False, "b": True})


class ConfigTests(unittest.TestCase):
    def test_uk_cuts_take_the_house_style(self):
        import yaml
        cfg = yaml.safe_load(open(os.path.join(ROOT, "config", "live-clip.yaml")))
        self.assertEqual(cfg["uk"]["edits"], "full")          # Chris, 29 November 2026, card


if __name__ == "__main__":
    unittest.main()
