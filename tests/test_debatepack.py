"""The debate pack (Christopher, 2026-09-07)."""

import datetime
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import debatepack as dp  # noqa: E402

PAYLOAD = {"Items": [
    {"ItemType": "Timestamp", "Value": "16:30:00"},
    {"ItemType": "Contribution", "AttributedTo": "Sir Roger Gale (in the Chair)", "Value": "Order.", "MemberId": 1, "ExternalId": "c0"},
    {"ItemType": "Contribution", "AttributedTo": "Dave Robertson (Lichfield) (Lab)", "MemberId": 5001, "ExternalId": "c1",
     "Timecode": "2026-09-07T16:31:10", "Value": "I beg to move that this House has considered e-petition 763161. Surrogacy law is outdated. Intended parents should be recognised from birth."},
    {"ItemType": "Contribution", "AttributedTo": "Sir Roger Gale (in the Chair)", "Value": "I call Danny Kruger.", "MemberId": 1, "ExternalId": "c2"},
    {"ItemType": "Contribution", "AttributedTo": "Danny Kruger (East Wiltshire) (Con)", "MemberId": 4858, "ExternalId": "c3",
     "Timecode": "2026-09-07T16:40:02", "Value": "Commercial surrogacy treats children as commodities. The law must protect the child first."},
    {"ItemType": "Timestamp", "Value": "16:52:00"},
    {"ItemType": "Contribution", "AttributedTo": "The Minister of State, Ministry of Justice (Sarah Sackman)", "MemberId": 9, "ExternalId": "c4",
     "Value": "The Government has no plans to legislate on surrogacy in this Session."},
    {"ItemType": "Contribution", "AttributedTo": "Danny Kruger (East Wiltshire) (Con)", "MemberId": 4858, "ExternalId": "c5",
     "Timecode": "2026-09-07T17:05:00", "Value": "Will the Minister rule out commercial surrogacy?"},
]}


class OwnWordsTests(unittest.TestCase):
    """Oral evidence (17 Sept 2026): Hansard files the witnesses' answers inside the
    member's "Q" item, so a barrister's tribunal anecdote read as Matt Vickers."""

    def test_an_evidence_item_stops_where_the_first_witness_answers(self):
        value = ("<p>Q       Good afternoon. Which single policy would you add? "
                 "<em><strong>Alp Mehmet:</strong></em> Needless to say, I agree. <strong>Peter Walsh:</strong> Also.</p>")
        self.assertEqual(dp._own_words(value), ("Good afternoon. Which single policy would you add?", True))
        self.assertEqual(dp._own_words("<p>I beg to move, That the Bill be now read a Second time.</p>"),
                         ("I beg to move, That the Bill be now read a Second time.", False))
        self.assertEqual(dp._own_words("<p>Q <strong>Tony Smith:</strong> an answer with no question first</p>"), ("", True))
        # "Q" inside a normal speech is not an evidence marker
        self.assertEqual(dp._own_words("<p>The Q and A session was useful.</p>")[1], False)

    def test_contributions_carry_own_words_only_and_size_the_clip_on_them(self):
        witness = " ".join(["answer"] * 500)
        payload = {"Items": [
            {"ItemType": "Timestamp", "Value": "14:15:00"},
            {"ItemType": "Contribution", "AttributedTo": "Mr Paul Foster (South Ribble) (Lab)", "MemberId": 5074, "ExternalId": "q1",
             "Value": "<p>Q Which single policy would you like to see in the Bill that is not there now? "
                      "<em><strong>Alp Mehmet:</strong></em> %s</p>" % witness},
            {"ItemType": "Contribution", "AttributedTo": "Blake Stephenson (Mid Bedfordshire) (Con)", "MemberId": 5100, "ExternalId": "q2",
             "Value": "<p>Q <strong>Peter Walsh:</strong> %s</p>" % witness},
            {"ItemType": "Timestamp", "Value": "14:25:00"},
            {"ItemType": "Contribution", "AttributedTo": "Dr Zubir Ahmed (Glasgow South West) (Lab)", "MemberId": 5213, "ExternalId": "q3",
             "Value": "<p>Q Why is the Bill necessary?</p>"}]}
        rows = dp.contributions(payload, "2026-09-15")
        self.assertEqual([r["ext_id"] for r in rows], ["q1", "q3"])                  # q2 had no words of the member's own
        self.assertEqual(rows[0]["text"], "Which single policy would you like to see in the Bill that is not there now?")
        self.assertTrue(rows[0]["evidence"]); self.assertTrue(rows[1]["evidence"])
        self.assertLess(rows[0]["est_seconds"], 60)                                  # sized on 15 words, not 515


class ContributionTests(unittest.TestCase):
    def test_clocks_interpolate_from_timestamps_and_timecodes(self):
        rows = dp.contributions(PAYLOAD, "2026-09-07")
        by = {r["ext_id"]: r for r in rows}
        self.assertEqual(by["c0"]["start"].strftime("%H:%M:%S"), "16:30:00")      # from the Timestamp item
        self.assertEqual(by["c1"]["start"].strftime("%H:%M:%S"), "16:31:10")      # its own Timecode
        # c2 (the Chair, no clock) starts when c1 is estimated to end: 22 words -> 8s + 6s room after 16:31:10
        self.assertEqual(by["c2"]["start"].strftime("%H:%M:%S"), "16:31:24")
        self.assertEqual(by["c4"]["start"].strftime("%H:%M:%S"), "16:52:00")
        # c1 is 22 words: ~8s + 6s room -> ends 16:31:24, well before the next clock (16:40:02)
        self.assertEqual(by["c1"]["end"].strftime("%H:%M:%S"), "16:31:24")
        # a long speech is capped by the next clock, never credited with the gap
        long_row = dict(PAYLOAD["Items"][2], Value=" ".join(["word"] * 5000), ExternalId="cL")
        rows2 = dp.contributions({"Items": [PAYLOAD["Items"][0], long_row, PAYLOAD["Items"][4]]}, "2026-09-07")
        self.assertEqual(rows2[0]["end"].strftime("%H:%M:%S"), "16:40:02")
        self.assertEqual(by["c1"]["start"].tzinfo.key, "Europe/London")

    def test_dense_speech_between_two_timestamps_is_interpolated_not_run_past_the_next(self):
        """11 September 2026: 43 timestamps for 316 items, no timecodes. Running on at
        spoken pace placed Zubir Ahmed's 10:36 contribution at 10:50, seven minutes past
        the 10:43 timestamp, and fetched Ashley Dalton's footage for his speech."""
        def c(ext, words, who="A Member (Seat) (Lab)"):
            return {"ItemType": "Contribution", "AttributedTo": who, "MemberId": 1, "ExternalId": ext, "Value": " ".join(["word"] * words)}
        payload = {"Items": [{"ItemType": "Timestamp", "Value": "10:33:00"}, c("a", 200), c("b", 900), c("c", 300), c("d", 400),
                             {"ItemType": "Timestamp", "Value": "10:43:00"}, c("e", 100)]}
        rows = {r["ext_id"]: r for r in dp.contributions(payload, "2026-09-11")}
        starts = [rows[k]["start"] for k in "abcd"]
        self.assertEqual(starts[0].strftime("%H:%M:%S"), "10:33:00")
        self.assertTrue(all(starts[i] < starts[i + 1] for i in range(3)))
        # 1,800 words at the assumed pace would run to 10:45+; every start stays before the next clock
        self.assertLess(rows["d"]["start"].strftime("%H:%M:%S"), "10:43:00")
        self.assertEqual(rows["e"]["start"].strftime("%H:%M:%S"), "10:43:00")
        # and no contribution overruns the next one's start
        self.assertLess(rows["c"]["end"], rows["d"]["start"] + __import__("datetime").timedelta(seconds=1))

    def test_a_midnight_timecode_is_no_clock_and_the_chairs_printed_list_is_not_spoken(self):
        """17 November 2026, Immigration and Asylum Bill (Report): the Deputy Speaker's
        selection list carried Timecode 00:00:00 and 20,330 printed words between the
        15:03 "I beg to move" and Anna Turley's opening speech, which was placed hours
        away; the footage clock check never heard the opener."""
        def c(ext, words, who="Anna Turley", tc=None):
            d = {"ItemType": "Contribution", "AttributedTo": who, "MemberId": 1, "ExternalId": ext, "Value": " ".join(["word"] * words)}
            if tc:
                d["Timecode"] = tc
            return d
        payload = {"Items": [
            {"ItemType": "Timestamp", "Value": "15:03:00"}, c("move", 12),
            c("chair", 20330, who="Madam Deputy Speaker (Ms Nusrat Ghani)", tc="2026-11-17T00:00:00"),
            c("open", 271), c("intervene", 81, who="Deirdre Costigan (Ealing Southall) (Lab)"),
            c("reply", 732, tc="2026-11-17T15:09:50")]}
        rows = {r["ext_id"]: r for r in dp.contributions(payload, "2026-11-17")}
        self.assertFalse(rows["chair"]["anchored"])
        self.assertTrue(all(r["start"].strftime("%H:%M") >= "15:03" for r in rows.values()))
        # the opener follows the move and the Chair's call within a minute, not at the next clock
        self.assertLess(rows["open"]["start"].strftime("%H:%M:%S"), "15:04:00")
        self.assertEqual(rows["reply"]["start"].strftime("%H:%M:%S"), "15:09:50")
        self.assertEqual((rows["move"]["clock"], rows["reply"]["clock"], rows["open"]["clock"]), ("printed", "timecode", None))

    def test_a_copied_or_out_of_order_timecode_is_no_clock(self):
        """17 November 2026: "15:28:15" sat on three speeches between the 16:30 and
        17:30 Timestamps, and "18:58:33" on the Third Reading and on a Timestamp
        misprinted "17:58:00". The printed quarter-hours were right."""
        def c(ext, words=100, tc=None):
            d = {"ItemType": "Contribution", "AttributedTo": "A Member (Seat) (Lab)", "MemberId": 1, "ExternalId": ext, "Value": " ".join(["word"] * words)}
            if tc:
                d["Timecode"] = tc
            return d
        payload = {"Items": [
            {"ItemType": "Timestamp", "Value": "16:30:00"}, c("a"), c("b", tc="2026-11-17T15:28:15"),
            c("c", tc="2026-11-17T15:28:15"), {"ItemType": "Timestamp", "Value": "16:45:00"}, c("d"),
            {"ItemType": "Timestamp", "Value": "18:55:00"}, c("third", tc="2026-11-17T18:58:33"),
            {"ItemType": "Timestamp", "Value": "17:58:00", "Timecode": "2026-11-17T18:58:33"}, c("reply", 50),
            c("late", tc="2026-11-17T19:40:00"), {"ItemType": "Timestamp", "Value": "19:00:00"}, c("after")]}
        rows = {r["ext_id"]: r for r in dp.contributions(payload, "2026-11-17")}
        hms = {k: r["start"].strftime("%H:%M:%S") for k, r in rows.items()}
        self.assertFalse(rows["b"]["anchored"] or rows["c"]["anchored"])
        self.assertTrue("16:30:00" < hms["b"] < hms["c"] < "16:45:00")
        self.assertEqual(hms["d"], "16:45:00")
        self.assertEqual(hms["third"], "18:55:00")                 # the printed clock, not the copied timecode
        self.assertEqual(rows["third"]["clock"], "printed")
        self.assertGreater(hms["reply"], "18:55:00")                # not sent back an hour by the misprint
        self.assertFalse(rows["late"]["anchored"])                  # past the next printed clock
        self.assertEqual(hms["after"], "19:00:00")

    def test_a_second_contribution_without_a_clock_follows_the_first_not_overlaps_it(self):
        """Jonathan Hinder spoke twice from 17:22 with one clock; his second
        contribution began after his first ended, not at the same instant."""
        payload = {"Items": [
            {"ItemType": "Contribution", "AttributedTo": "Jonathan Hinder (Pendle) (Lab)", "MemberId": 1, "ExternalId": "h1",
             "Timecode": "2026-09-07T17:22:00", "Value": " ".join(["word"] * 250)},
            {"ItemType": "Contribution", "AttributedTo": "Someone Else (Here) (Con)", "MemberId": 2, "ExternalId": "x1",
             "Value": " ".join(["word"] * 50)},
            {"ItemType": "Contribution", "AttributedTo": "Jonathan Hinder (Pendle) (Lab)", "MemberId": 1, "ExternalId": "h2",
             "Value": " ".join(["word"] * 300)}]}
        rows = {r["ext_id"]: r for r in dp.contributions(payload, "2026-09-07")}
        self.assertEqual(rows["h1"]["start"].strftime("%H:%M:%S"), "17:22:00")
        self.assertEqual(rows["x1"]["start"].strftime("%H:%M:%S"), "17:23:46")   # 250 words / 2.5 = 100s, +6 room
        self.assertEqual(rows["h2"]["start"].strftime("%H:%M:%S"), "17:24:12")   # 50 words = 20s, +6
        self.assertLess(rows["h1"]["end"], rows["h2"]["start"])

    def test_attributed_parses_name_seat_party_and_flags_the_chair(self):
        rows = dp.contributions(PAYLOAD, "2026-09-07")
        k = next(r for r in rows if r["ext_id"] == "c3")
        self.assertEqual((k["name"], k["seat"], k["party"], k["chair"]), ("Danny Kruger", "East Wiltshire", "Con", False))
        self.assertTrue(next(r for r in rows if r["ext_id"] == "c0")["chair"])

    def test_speakers_group_by_member_and_exclude_the_chair(self):
        sp = dp.speakers(dp.contributions(PAYLOAD, "2026-09-07"))
        names = {s["name"]: s for s in sp}
        self.assertNotIn("Sir Roger Gale", names)
        self.assertEqual(names["Danny Kruger"]["count"], 2)
        self.assertEqual(len(names["Danny Kruger"]["spans"]), 2)                  # both contributions carry a clock
        self.assertEqual(names["Danny Kruger"]["seconds"], (5 + 6) + (2 + 6))       # 13 and 7 words at 2.5/s, +6s room each
        self.assertEqual(dp.minister(dp.contributions(PAYLOAD, "2026-09-07"))["ext_id"], "c4")


class ApplyReadsNewSpeakersTests(unittest.TestCase):
    def test_a_reading_is_cached_against_the_words_it_saw(self):
        """Jim Shannon: read on a 53-word intervention, kept when his 1,000-word speech landed."""
        src = open(os.path.join(ROOT, "tools", "debate_pack.py"), encoding="utf-8").read()
        self.assertIn('s["words"] > d["words"] * 1.5 + 40', src)
        self.assertIn('got[key_]["words"] = s["words"]', src)

    def test_apply_does_not_force_no_read(self):
        src = open(os.path.join(ROOT, "tools", "debate_pack.py"), encoding="utf-8").read()
        block = src[src.index("def apply(args):"):src.index("def download(args):")]
        self.assertIn("no_read=args.no_read", block)
        self.assertNotIn("no_read=True", block)


class FindDebateRetryTests(unittest.TestCase):
    def test_an_empty_tree_is_retried_before_it_is_believed(self):
        """Hansard answered with and without the new section within a minute."""
        calls = {"n": 0}

        class Client:
            def get_json(self, url, feed, slug, archive=True):
                if "sectionsforday" in url:
                    return ["WestHall"]
                calls["n"] += 1
                if calls["n"] < 2:
                    return [{"Title": "Westminster Hall", "SectionTreeItems": []}]
                return [{"Title": "Westminster Hall", "SectionTreeItems": [
                    {"Title": "Surrogacy Law and Legal Parenthood", "ExternalId": "1DE0", "HRSTag": "hs_2WestHallDebate"}]}]
        slept = []
        out = dp.find_debate(Client(), "2026-09-07", "surrogacy", "Commons", attempts=3, pause=1, sleep=slept.append)
        self.assertEqual(out, [("Surrogacy Law and Legal Parenthood", "WestHall", "1DE0")])
        self.assertEqual(slept, [1])


class ChecklistTests(unittest.TestCase):
    def test_parse_yes_no_and_blank(self):
        path = os.path.join(tempfile.mkdtemp(), "checklist.md")
        open(path, "w").write("### speaker: 4858\n- x\nONSIDE: yes\n\n### speaker: 5001\nONSIDE: No\n\n### speaker: 9\nONSIDE: \n")
        self.assertEqual(dp.parse_checklist(path), {"4858": "yes", "5001": "no"})


class FootageTests(unittest.TestCase):
    def test_window_url_is_utc_with_padding_applied_by_download(self):
        start = datetime.datetime(2026, 9, 7, 16, 31, 10, tzinfo=dp.LONDON)      # BST
        end = datetime.datetime(2026, 9, 7, 16, 40, 2, tzinfo=dp.LONDON)
        url = dp.window_url("https://x/index.m3u8", start, end)
        self.assertEqual(url, "https://x/index.m3u8?start=2026-09-07T15:31:10Z&end=2026-09-07T15:40:02Z")

    def test_event_discovery_and_offset_link(self):
        html = ('<a href="/Event/Index/0b25fa79-40b6-40c2-8daf-39c8c660a065">x</a> Monday 7 September 2026 2.33 pm BSL - House of Commons'
                '<a href="/Event/Index/298d5452-e524-4de5-b556-9ef1a433f8f0">y</a> Monday 7 September 2026 4.30 pm Westminster Hall')
        ev = dp.todays_events(html)
        self.assertEqual(dp.pick_event(ev, "Westminster Hall"), "298d5452-e524-4de5-b556-9ef1a433f8f0")
        self.assertIsNone(dp.pick_event(ev, "House of Commons"))                  # BSL feed excluded
        es = datetime.datetime(2026, 9, 7, 15, 15, tzinfo=datetime.timezone.utc)
        start = datetime.datetime(2026, 9, 7, 16, 31, 10, tzinfo=dp.LONDON)
        self.assertTrue(dp.offset_link("g", start, es).endswith("?in=00:16:10"))
        self.assertEqual(dp.event_guid("https://parliamentlive.tv/Event/Index/298d5452-e524-4de5-b556-9ef1a433f8f0?in=1"),
                         "298d5452-e524-4de5-b556-9ef1a433f8f0")


class ClipRouteTests(unittest.TestCase):
    """The live stream honours a time window; the archive recording ignores it."""

    def test_format_selector_is_a_height_cap_whatever_was_written(self):
        self.assertEqual(dp.format_selector("1300"), "bv*[height<=576]+ba/b[height<=576]/b")
        self.assertEqual(dp.format_selector("576p"), "bv*[height<=576]+ba/b[height<=576]/b")
        self.assertEqual(dp.format_selector("1080"), "bv*[height<=1080]+ba/b[height<=1080]/b")

    def test_window_probe_tells_live_from_archive(self):
        start = datetime.datetime(2026, 9, 7, 15, 41, tzinfo=datetime.timezone.utc); end = start + datetime.timedelta(seconds=30)
        live = {"m": "v.m3u8", "v": "#EXTINF:6.0,\nseg1\n#EXTINF:6.0,\nseg2\n#EXTINF:6.0,\nseg3\n#EXTINF:6.0,\nseg4\n#EXTINF:6.0,\nseg5\n"}
        archive = {"m": "v.m3u8", "v": "".join("#EXTINF:6.0,\nseg\n" for _ in range(1600))}
        fetch_live = lambda u: live["v"] if u.endswith("v.m3u8") else live["m"]
        fetch_arch = lambda u: archive["v"] if u.endswith("v.m3u8") else archive["m"]
        self.assertTrue(dp.window_is_honoured("https://x/index.m3u8", start, end, fetch=fetch_live))
        self.assertFalse(dp.window_is_honoured("https://x/index.m3u8", start, end, fetch=fetch_arch))

    def test_archive_route_cuts_by_offset_from_the_recording_start(self):
        """Through our own segment fetch, not yt-dlp's --download-sections, which put the
        sound up to a segment behind the picture (3 December 2026)."""
        from src import hlsfetch
        calls = []
        real = hlsfetch.cut_window
        hlsfetch.cut_window = lambda *a, **k: calls.append((a, k)) or a[3]
        try:
            es = datetime.datetime(2026, 9, 7, 15, 30, tzinfo=datetime.timezone.utc)
            start = datetime.datetime(2026, 9, 7, 16, 41, 0, tzinfo=dp.LONDON); end = start + datetime.timedelta(seconds=100)
            dp.download_clip("https://x/vod.m3u8", start, end, "out.mp4", "yt-dlp", None, "576", guid="G", event_start=es, windowed=False)
        finally:
            hlsfetch.cut_window = real
        (manifest, a, b, out, ff), kw = calls[0]
        self.assertEqual((manifest, a, b, out), ("https://x/vod.m3u8", 655.0, 764.0, "out.mp4"))  # 660s after 15:30Z; -5s pad, +4s pad
        self.assertEqual(kw["height"], "576")


class ArchiveSearchTests(unittest.TestCase):
    """Christopher, 2026-09-07: "Build the parliamentlive.tv date lookup for archived sittings." """

    HTML = ('<div class="col-md-12 search-item"><a href="https://parliamentlive.tv/Event/Index/c2efa0c9-da5f-4018-b0c0-1a974c5b8286">'
            '<img alt="House of Commons"></a><h5>House of Commons</h5> Friday 20 June 2025 9.34am</div>'
            '<div class="col-md-12 search-item"><a href="/Event/Index/11111111-2222-3333-4444-555555555555"><img alt="Westminster Hall"></a>'
            '<h5>Westminster Hall</h5> 9.30am</div>')

    def test_results_parse_to_guid_and_venue(self):
        ev = dp.search_events_html(self.HTML)
        self.assertEqual([g for g, _ in ev], ["c2efa0c9-da5f-4018-b0c0-1a974c5b8286", "11111111-2222-3333-4444-555555555555"])
        self.assertEqual(dp.pick_event(ev, "House of Commons"), "c2efa0c9-da5f-4018-b0c0-1a974c5b8286")
        self.assertEqual(dp.pick_event(ev, "Westminster Hall"), "11111111-2222-3333-4444-555555555555")

    def test_search_url_carries_the_date_twice_and_the_house(self):
        seen = []
        dp.search_events("2025-06-20", "Commons", fetch=lambda u: seen.append(u) or "")
        self.assertIn("Start=2025-06-20&End=2025-06-20", seen[0])
        self.assertIn("House=Commons", seen[0])


class PackTests(unittest.TestCase):
    def test_pack_files_and_the_check_gates_the_quotes(self):
        rows = dp.contributions(PAYLOAD, "2026-09-07")
        sp = dp.speakers(rows)
        folder = tempfile.mkdtemp()
        directions = {"4858": {"stance": 2, "why": "Opposes commercial surrogacy."}, "5001": {"stance": -1, "why": "Wants recognition from birth."}}
        import re
        patterns = [re.compile(r"surrogac", re.I)]
        meta = {"title": "Surrogacy", "house": "Commons", "date": "2026-09-07", "ext_id": "E1"}
        dp.write_pack(folder, meta, sp, directions, {}, dp.minister(rows), patterns, guid="g",
                      event_start=datetime.datetime(2026, 9, 7, 15, 15, tzinfo=datetime.timezone.utc))
        speeches = open(os.path.join(folder, "speeches.md")).read()
        self.assertIn("## Danny Kruger (Con, East Wiltshire)", speeches)
        self.assertIn("Commercial surrogacy treats children as commodities.", speeches)   # the words, in full
        self.assertIn("**Pass read:** With us, strongly", speeches)
        for name in ("roundup.md", "checklist.md", "speeches.md", "quotes.md", "shotlist.csv", "README.md"):
            self.assertTrue(os.path.exists(os.path.join(folder, name)), name)
        roundup = open(os.path.join(folder, "roundup.md")).read()
        self.assertIn("**The minister's line**", roundup)
        self.assertIn("| [Danny Kruger (Con, East Wiltshire)]", roundup)
        self.assertIn("With us, strongly", roundup)
        quotes = open(os.path.join(folder, "quotes.md")).read()
        self.assertIn("UNCONFIRMED", quotes)
        self.assertIn("Danny Kruger", quotes)
        self.assertNotIn("## Dave Robertson", quotes)                             # the pass read him against
        checklist = open(os.path.join(folder, "checklist.md")).read()
        self.assertIn("### speaker: 4858", checklist)
        self.assertIn("ONSIDE: ", checklist)
        # a human confirms Robertson and rejects Kruger: the quotes follow the human, not the pass
        open(os.path.join(folder, "checklist.md"), "w").write("### speaker: 5001\nONSIDE: yes\n\n### speaker: 4858\nONSIDE: no\n")
        conf = dp.parse_checklist(os.path.join(folder, "checklist.md"))
        dp.write_pack(folder, meta, sp, directions, conf, dp.minister(rows), patterns, guid="g",
                      event_start=datetime.datetime(2026, 9, 7, 15, 15, tzinfo=datetime.timezone.utc))
        quotes = open(os.path.join(folder, "quotes.md")).read()
        self.assertIn("## Dave Robertson", quotes)
        self.assertNotIn("## Danny Kruger", quotes)
        shot = open(os.path.join(folder, "shotlist.csv")).read()
        self.assertIn('Danny Kruger,Con,East Wiltshire,"With us, strongly",no,16:40:02,2026-09-07T15:40:02Z,2026-09-07T15:40:13Z,11', shot)
        self.assertIn("Sarah Sackman,,,Not read", shot)                              # the minister by name, not by office
        self.assertIn("?in=00:25:02", shot)
        self.assertIn("checklist.md", open(os.path.join(folder, "README.md")).read())
        self.assertIn("Parliamentary Recording Unit", open(os.path.join(folder, "README.md")).read())

    def test_new_speakers_are_appended_to_an_existing_checklist_without_losing_answers(self):
        rows = dp.contributions(PAYLOAD, "2026-09-07")
        sp = dp.speakers(rows)
        folder = tempfile.mkdtemp()
        meta = {"title": "Surrogacy", "house": "Commons", "date": "2026-09-07", "ext_id": "E1"}
        dp.write_pack(folder, meta, sp[:1], {}, {}, None, [])                # first tranche: one speaker
        path = os.path.join(folder, "checklist.md")
        text = open(path).read().replace("ONSIDE: \n", "ONSIDE: yes\n", 1)
        open(path, "w").write(text)                                          # a human answers
        dp.write_pack(folder, meta, sp, {}, dp.parse_checklist(path), None, [])   # second tranche: everyone
        text = open(path).read()
        import re
        self.assertEqual(len(re.findall(r"^### speaker: ", text, re.M)), len(sp))   # the header text mentions the marker too
        self.assertIn("ONSIDE: yes", text)                                   # the answer survived

    def test_footage_is_ignored_by_git(self):
        self.assertIn("data/packs/*/clips/", open(os.path.join(ROOT, ".gitignore")).read())



class SessionRouteTests(unittest.TestCase):
    """10 November 2026: paid AI off left the 9 Nov Health Bill pack with all
    28 speakers scored "no" as unread zeros, and no free route to read them."""

    SPEAKS = [{"member_id": 101, "name": "A", "text": "words one"}, {"member_id": 202, "name": "B", "text": "words two"}]

    def test_unread_speakers_stay_blank(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "checklist.md")
            open(path, "w").write("### speaker: 101\nONSIDE:\n\n### speaker: 202\nONSIDE:\n")
            self.assertEqual(dp.score_checklist(path, {"101": {"stance": 2}}), {"101": "yes"})
            self.assertIn("### speaker: 202\nONSIDE:\n", open(path).read())

    def test_an_unread_zero_is_rescored_or_cleared(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "checklist.md")
            zero = "ONSIDE: no\nSCORED BY: the stance pass (+0)\n"
            open(path, "w").write("### speaker: 101\n" + zero + "\n### speaker: 202\n" + zero +
                                  "\n### speaker: 303\nONSIDE: no\nSCORED BY: the stance pass (-1)\n")
            out = dp.score_checklist(path, {"101": {"stance": 1}, "303": {"stance": 2}})
            self.assertEqual(out, {"101": "yes", "202": ""})
            text = open(path).read()
            self.assertIn("### speaker: 101\nONSIDE: yes\nSCORED BY: the stance pass (+1)\n", text)
            self.assertIn("### speaker: 202\nONSIDE:\n", text)
            self.assertNotIn("(+0)", text)
            self.assertIn("### speaker: 303\nONSIDE: no\nSCORED BY: the stance pass (-1)", text)   # a real reading: kept

    def test_the_reply_is_read_strictly(self):
        reply = ('Here: [{"ref": "pack:101", "stance": 2, "why": "Argues for single-sex spaces."},'
                 ' {"ref": "pack:999", "stance": 1, "why": "x"}, {"ref": "pack:202", "stance": 5, "why": "y"}]')
        got, problems = dp.read_direction_reply(reply, self.SPEAKS)
        self.assertEqual(got, {"101": {"stance": 2, "why": "Argues for single-sex spaces."}})
        self.assertTrue(any("999" in p for p in problems))
        self.assertTrue(any(p.startswith("202:") for p in problems))
        self.assertEqual(dp.read_direction_reply("no json here", self.SPEAKS)[0], {})

    def test_the_prompt_carries_every_unread_speaker(self):
        text = dp.direction_prompt(self.SPEAKS, "Health Bill", [3])
        self.assertTrue(text.startswith("SYSTEM:\n"))
        self.assertIn("pack:101", text)
        self.assertIn("pack:202", text)
        self.assertIn(dp.DIRECTION_REPLY_NOTE, text)

if __name__ == "__main__":
    unittest.main()


class DivisionTests(unittest.TestCase):
    def test_the_result_leads_the_roundup(self):
        rows = dp.contributions(PAYLOAD, "2026-09-07")
        sp = dp.speakers(rows)
        folder = tempfile.mkdtemp()
        meta = {"title": "Surrogacy", "house": "Commons", "date": "2026-09-07", "ext_id": "E1",
                "divisions": [{"number": "75", "time": "14:30", "ayes": 270, "noes": 286,
                               "result": "Question accordingly negatived.",
                               "question": "Question put accordingly, That the Bill now be read a Second time."}]}
        dp.write_pack(folder, meta, sp, {}, {}, None, [])
        roundup = open(os.path.join(folder, "roundup.md")).read()
        self.assertIn("**The House divided** (division 75, 14:30): Question put accordingly, That the Bill now be read a Second time. Ayes 270, Noes 286. Question accordingly negatived.", roundup)
        self.assertLess(roundup.index("The House divided"), roundup.index("## Speakers"))

    def test_divisions_parse_from_the_payload(self):
        payload = {"Items": [
            {"ItemType": "Contribution", "Value": "Question put accordingly, That the Bill now be read a Second time."},
            {"ItemType": "Division", "Value": "75|14:30|270|286|<em>The House divided:</em>|\tQuestion accordingly negatived.  ||0|0"}]}
        got = dp.divisions(payload, "2026-09-11")
        self.assertEqual(got[0]["ayes"], 270)
        self.assertEqual(got[0]["noes"], 286)
        self.assertIn("negatived", got[0]["result"])
        self.assertIn("Second time", got[0]["question"])


class ChecklistFromVoteTests(unittest.TestCase):
    def test_onside_comes_from_the_lobbies_and_both_lobbies_is_left_to_a_person(self):
        import tempfile
        tmp = tempfile.mkdtemp()
        path = os.path.join(tmp, "checklist.md")
        open(path, "w").write("# Checklist\n\n### speaker: 101\nONSIDE: \n\n### speaker: 202\nONSIDE: \n\n### speaker: 303\nONSIDE: \n\n### speaker: 404\nONSIDE: \n")
        payload = {"DivisionId": 2428, "Ayes": [{"MemberId": 101}, {"MemberId": 303}], "Noes": [{"MemberId": 202}, {"MemberId": 303}],
                   "AyeTellers": [], "NoTellers": []}
        out = dp.fill_checklist_from_vote(path, payload, "no")
        self.assertEqual(out, {"101": "no", "202": "yes"})
        text = open(path).read()
        self.assertRegex(text, r"### speaker: 303\nONSIDE:\s+<- voted in both lobbies")
        self.assertIn("### speaker: 404\nONSIDE: \n", text)          # absent: untouched
        self.assertIn("ONSIDE filled from the vote record: division 2428, our side no (1 yes / 1 no)", text)
