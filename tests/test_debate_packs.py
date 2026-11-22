"""The Debate packs library (src/debate_packs.py, 20 October 2026)."""

import datetime
import json
import os
import re
import tempfile
import unittest

from src import debate_packs, home_page

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _pack(root, slug, meta, files=None):
    folder = os.path.join(root, slug)
    os.makedirs(folder)
    with open(os.path.join(folder, "pack.json"), "w", encoding="utf-8") as handle:
        json.dump(meta, handle)
    for name, text in (files or {}).items():
        with open(os.path.join(folder, name), "w", encoding="utf-8") as handle:
            handle.write(text)
    return folder


class Library(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        _pack(self.root, "2026-09-07-surrogacy", {"title": "Surrogacy Law", "house": "Commons", "date": "2026-09-07",
                                                   "areas": [10, 11], "speakers": [{}] * 15},
              {"roundup.md": "**Who spoke:** 15 members, 41 contributions; opened by X.",
               "checklist.md": "ONSIDE: yes\nONSIDE: no\nONSIDE: yes\n", "quotes.md": "", "social.md": "",
               "article.md": "", "social-cut.md": ""})
        _pack(self.root, "2026-10-12-rejoining", {"title": "Rejoining the EU", "house": "Commons", "date": "2026-10-12",
                                                  "areas": [], "speakers": []},
              {"checklist.md": "ONSIDE: yes\nONSIDE:\nONSIDE: \n"})
        _pack(self.root, "de-2026-09-24-transplant", {"title": "Transplantationsgesetz", "house": "Bundestag",
                                                      "date": "2026-09-24", "areas": [13]})

    def tearDown(self):
        self.tmp.cleanup()

    def test_uk_only_newest_first(self):
        rows = debate_packs.packs(self.root)
        self.assertEqual([p["title"] for p in rows], ["Rejoining the EU", "Surrogacy Law"])

    def test_what_a_pack_holds_and_its_check(self):
        rows = {p["title"]: p for p in debate_packs.packs(self.root)}
        s = rows["Surrogacy Law"]
        self.assertEqual(s["parts"], ["Round-up", "Report", "Videos", "Quotes", "Social"])
        self.assertEqual((s["speakers"], s["contributions"], s["yes"], s["no"], s["blank"]), (15, 41, 2, 1, 0))
        self.assertEqual(s["areas"], ["Surrogacy"])               # migration (11) never shown
        r = rows["Rejoining the EU"]
        self.assertEqual((r["yes"], r["blank"]), (1, 2))
        self.assertEqual(r["parts"], [])

    def test_page_is_wrapped_and_counts_what_needs_checking(self):
        with tempfile.TemporaryDirectory() as site:
            path = debate_packs.write(site, self.root)
            with open(path, encoding="utf-8") as handle:
                page = handle.read()
        self.assertIn('class="gbar"', page)
        self.assertIn('<header class="b-head">', page)
        self.assertNotIn('to check', page)                      # onside is scored, never a person's check
        self.assertIn('2 onside', page)
        self.assertNotIn("Transplantationsgesetz", page)
        self.assertEqual(page.count('<article class="pc"'), 2)            # 3A cards (24 October 2026)

    def test_long_issue_lists_are_capped(self):
        self.assertIn("+2 more", debate_packs._areas(["A", "B", "C", "D", "E"]))

    def test_sidebar_link_is_live(self):
        self.assertIn(("✦", "Debate packs", "/debate-packs.html", None, False), home_page.TOOLS)
        self.assertEqual(home_page.active_for("debate-packs.html"), "/debate-packs.html")

    def test_deploy_builds_it_before_wrapping(self):
        with open(os.path.join(ROOT, "jobs", "deploy-tracker.sh"), encoding="utf-8") as handle:
            wf = handle.read()
        self.assertLess(wf.index("tools/make_debate_packs.py"), wf.index("tools/wrap_site.py"))


SHOTS = ("speaker,party,seat,direction,onside_confirmed,rose_at_london,start_utc,end_utc,seconds,footage_link,hansard_link\n"
         "Ann Ally,Con,Seatown,With us,yes,16:30:00,,,120,https://parliamentlive.tv/Event/Index/ev1?in=00:00:00,https://h/#c-1\n"
         "Ann Ally,Con,Seatown,With us,yes,16:40:00,,,300,https://parliamentlive.tv/Event/Index/ev1?in=00:10:00,https://h/#c-1\n"
         "Bob Other,Lab,Elsewhere,Against us,no,16:50:00,,,60,https://parliamentlive.tv/Event/Index/ev1?in=00:20:00,https://h/#c-2\n"
         "The Minister,,,Neutral or unclear,no,17:00:00,,,90,https://parliamentlive.tv/Event/Index/ev1?in=00:30:00,https://h/#c-3\n")
QUOTES = ("# Quotes\n\n## Ann Ally (Con, Seatown)\n\n> Babies are not goods to be ordered.\n\n— [Hansard](https://h/#c-1)\n")
SPEECHES = ("## Ann Ally\n\n*16:30:00, 20 words · [Hansard](https://h/#c-1)*\n\nI rise to speak.\n\n"
            "*16:42:30, 40 words · [Hansard](https://h/#c-1)*\n\nAs I said, babies are not goods to be ordered. Thank you.\n")


class PackPage(unittest.TestCase):
    """Christopher, 20 October 2026: "B1 with B[2] as first tab video of B1"."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = _pack(self.tmp.name, "2026-09-07-test", {"title": "Test Debate", "house": "Commons", "date": "2026-09-07",
                                                                "event": "ev1", "ext_id": "X1", "areas": [10]},
                            {"shotlist.csv": SHOTS, "quotes.md": QUOTES, "speeches.md": SPEECHES,
                             "roundup.md": "# Test Debate\n\n*Commons. Generated 2026-09-07 22:11.*\n\n**Who spoke:** 3 members, 4 contributions.\n\n## Speakers\n\n| a |\n",
                             "article.md": "# Headline\n\nA paragraph with **bold** and a [link](https://x.test/).\n\n> A quote\n",
                             "checklist.md": "ONSIDE: yes\nONSIDE: no\n"})

    def tearDown(self):
        self.tmp.cleanup()

    def test_a_quote_is_cued_where_its_words_were_spoken(self):
        """Hansard gives both of Ann's contributions one link, so the words
        place the quote: 16:42:30 is 12m30s into footage that began at 16:30."""
        times = debate_packs.quote_times(self.folder, debate_packs.shotlist(self.folder))
        self.assertEqual(times, {"Babies are not goods to be ordered.": 750})

    def test_video_is_the_first_tab_and_plays_parliaments_footage(self):
        page = debate_packs.page(self.folder)
        tabs = re.findall(r'data-tab="(\w+)"', page)
        self.assertEqual(tabs, ["video", "summary", "report", "quotes", "who", "votes", "social", "followup", "files"])
        self.assertIn("videoplayback.parliamentlive.tv/Player/Index/ev1?", page)
        self.assertIn('data-at="750"', page)
        self.assertIn("Open on Parliament TV", page)
        self.assertIn('class="k-yes"', page)
        self.assertIn('class="k-min"', page)                    # the minister has no party: grey, not "not onside"

    def test_report_and_summary_render_from_the_pack(self):
        page = debate_packs.page(self.folder)
        self.assertIn("<b>bold</b>", page)
        self.assertIn('<a href="https://x.test/" target="_blank" rel="noopener">link</a>', page)
        self.assertIn("<blockquote><p>A quote</p></blockquote>", page)
        self.assertNotIn("| a |", page)                         # the round-up's speaker table stays out of Summary

    def test_pages_are_written_wrapped_and_linked_from_the_library(self):
        with tempfile.TemporaryDirectory() as site:
            done = debate_packs.write_pages(site, self.tmp.name)
            with open(os.path.join(site, "debate-packs", "2026-09-07-test.html"), encoding="utf-8") as handle:
                page = handle.read()
            debate_packs.write(site, self.tmp.name)
            with open(os.path.join(site, "debate-packs.html"), encoding="utf-8") as handle:
                lib = handle.read()
        self.assertEqual(done, ["2026-09-07-test"])
        self.assertIn('class="gbar"', page)
        self.assertIn('class="ptag"', page)
        self.assertIn('href="/debate-packs/2026-09-07-test.html"', lib)


class SecondRound(unittest.TestCase):
    """Christopher, 20 October 2026: "Build 1, 2, 3, 7, 9, 11"."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = _pack(self.tmp.name, "2026-09-07-test", {
            "title": "Test Debate", "house": "Commons", "location": "Westminster Hall", "date": "2026-09-07", "event": "ev1", "areas": [2],
            "speakers": [{"key": "4131", "name": "Ann Ally"}, {"key": "99", "name": "Bob Other"}],
            "drive": {"url": "https://drive.google.com/drive/folders/F", "files": [
                {"name": "speech-01-ann-ally-164000.mp4", "id": "V1", "bytes": 5000000}, {"name": "speech-01-ann-ally-164000.srt", "id": "S1"}],
                "report_doc": {"id": "D1", "url": "https://docs.google.com/document/d/D1/edit"}}},
            {"shotlist.csv": SHOTS, "quotes.md": QUOTES, "speeches.md": SPEECHES, "article.md": "# H\n\nText.",
             "checklist.md": "### speaker: 4131\n- Ann\nONSIDE:\n\n### speaker: 99\n- Bob\nONSIDE: yes\n"})

    def tearDown(self):
        self.tmp.cleanup()

    def test_9_where_it_sat(self):
        self.assertEqual(debate_packs.place("Commons", "Westminster Hall"), "Commons · Westminster Hall")
        self.assertEqual(debate_packs.place("Commons", "Commons Chamber"), "Commons Chamber")
        self.assertEqual(debate_packs.place("Lords", None), "Lords")
        self.assertIn("Debate pack · Commons · Westminster Hall", debate_packs.page(self.folder))

    def test_1_onside_is_scored_by_the_tools_not_clicked(self):
        """Christopher, 20 October 2026: "Onside or not shouldn't be my check
        but should be scored by monitor's suite of tools"."""
        from src import debatepack
        path = os.path.join(self.folder, "checklist.md")
        written = debatepack.score_checklist(path, {"4131": {"stance": 1}}, {"no": {"99"}})
        self.assertEqual(written, {"4131": "yes"})                  # Bob (99) had already been answered: kept
        with open(path) as handle:
            text = handle.read()
        self.assertIn("ONSIDE: yes\nSCORED BY: the stance pass (+1)", text)
        self.assertEqual(debatepack.score_checklist(path, {"4131": {"stance": -2}}), {})   # never rescored
        page = debate_packs.page(self.folder)
        self.assertNotIn('class="pk-oc"', page)
        self.assertNotIn("data-onside", page)
        self.assertIn("Onside (scored)", page)
        self.assertIn("<small>by the stance pass (+1)</small>", page)

    def test_a_tracked_vote_scores_before_the_stance_pass(self):
        from src import debatepack
        path = os.path.join(self.tmp.name, "c.md")
        with open(path, "w") as handle:
            handle.write("### speaker: 1\nONSIDE:\n\n### speaker: 2\nONSIDE: \n")
        self.assertEqual(debatepack.score_checklist(path, {"1": {"stance": 2}, "2": {"stance": 2}}, {"yes": set(), "no": {"1"}}),
                         {"1": "no", "2": "yes"})

    def test_2_standalone_no_content_engine_requests(self):
        """25 October 2026: the packs are a standalone app; no asks to the content engine."""
        page = debate_packs.page(self.folder)
        self.assertIn('"q": "Babies are not goods to be ordered."', page)          # the quote card studio's data (24 Oct 2026)
        self.assertNotIn('data-ask=', page)
        self.assertNotIn('/api/packs', page)

    def test_3_clips_play_here_and_download_with_captions(self):
        page = debate_packs.page(self.folder)
        self.assertIn('data-drive="V1"', page)
        self.assertIn("https://drive.google.com/uc?export=download&amp;id=V1", page)
        self.assertIn("https://drive.google.com/uc?export=download&amp;id=S1", page)       # its captions
        self.assertIn("drive.google.com/file/d/' + d.dataset.drive + '/preview", page)

    def test_no_link_into_the_private_repo(self):
        """The repo is private since 22 October 2026: a staff reader without
        access would land on a 404, so the Files tab links Drive, not GitHub."""
        page = debate_packs.page(self.folder)
        self.assertNotIn("github.com/thejoycething-code", page)

    def test_11_report_opens_as_a_google_doc(self):
        page = debate_packs.page(self.folder)
        self.assertIn('href="https://docs.google.com/document/d/D1/edit"', page)

    def test_7_coming_up_folds_repeat_sittings_and_skips_migration(self):
        site = tempfile.mkdtemp()
        os.makedirs(os.path.join(site, "tracker"))
        items = [
            {"type": "event", "date": "2026-10-28", "title": "Health Bill - committee stage (day 1)", "where": "Lords, Main Chamber",
             "areas": ["Gender medicine children"], "facts": [["House", "Lords"], ["Members", "Baroness Merron"]], "id": "w1", "url": "https://w/1"},
            {"type": "event", "date": "2026-11-03", "title": "Health Bill - committee stage (day 2)", "where": "Lords, Main Chamber",
             "areas": ["Gender medicine children"], "facts": [["House", "Lords"]], "id": "w2", "url": "https://w/2"},
            {"type": "event", "date": "2026-10-22", "title": "2.00pm, Commons Debate. Immigration and Asylum Bill", "where": "Commons",
             "areas": ["Migration"], "facts": [], "id": "w3"},
            {"type": "event", "date": "2026-09-01", "title": "Past debate", "areas": ["Abortion"], "facts": [], "id": "w4"}]
        with open(os.path.join(site, "tracker", "index.html"), "w") as handle:
            handle.write("<script>const DATA = " + json.dumps({"items": items}) + ";\n</script>")
        with open(os.path.join(site, "5ca-peers-matrix.html"), "w") as handle:
            handle.write("const DATA = " + json.dumps({"areas": ["Abortion", "Gender medicine children"], "members": [
                {"n": "Lord Ally", "p": "Crossbench", "c": [0, 0], "e": 9}, {"n": "Lady Against", "p": "Labour", "c": [0, 4], "e": 3}]}) + ";\n")
        up = debate_packs.upcoming(site, datetime.date(2026, 10, 20))
        self.assertEqual([(g["title"], g["dates"]) for g in up], [("Health Bill", ["2026-10-28", "2026-11-03"])])
        html_ = debate_packs.coming_up_html(site, self.tmp.name, datetime.date(2026, 10, 20))
        self.assertIn("Lord Ally", html_)
        self.assertIn("Strongest against", html_)
        self.assertIn("Lady Against", html_)


class ThirdRound(unittest.TestCase):
    """Christopher, 20 October 2026: 4C with surprises highlighted and the 5CA
    filters; 5C with collapsible, filterable divisions; quotes on MP profiles;
    8A, 8B and 8C."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.site = tempfile.mkdtemp()
        self.folder = _pack(self.tmp.name, "2026-09-07-test", {
            "title": "Surrogacy Test Debate", "house": "Commons", "date": "2026-09-07", "event": "ev1", "areas": [5, 10],
            "divisions": [{"number": "75", "time": "14:30"}],
            "speakers": [{"key": "1", "name": "Ann Ally"}, {"key": "2", "name": "Bob Other"}]},
            {"shotlist.csv": SHOTS, "quotes.md": QUOTES, "speeches.md": SPEECHES,
             "votes.json": json.dumps([{"id": 75, "number": "75", "time": "14:30", "title": "A Bill: Second Reading",
                                        "ayes": [["2", "Bob Other", "Lab", "Elsewhere"], ["7", "Cab Member", "Lab", "Town"]],
                                        "noes": [["1", "Ann Ally", "Con", "Seatown"]], "aye_count": 2, "no_count": 1}])})
        def page(name, data):
            with open(os.path.join(self.site, name), "w") as handle:
                handle.write("const DATA = " + json.dumps(data) + ";\n")
        page("5ca-matrix.html", {"areas": ["Sex based rights", "Surrogacy embryology"], "members": [
            {"i": 1, "n": "Ann Ally", "c": [0, 4]}, {"i": 2, "n": "Bob Other", "c": [0, 0]}]})
        page("5ca.html", {"groups": {"cabinet": ["7"], "shadow": ["1"], "ministers": ["7"], "marginal": []}})
        # uk-votes.html since 23 October 2026 (Chris, "Remove the partner vote trackers").
        page("uk-votes.html", {"divisions": [{"k": "c75", "v": {"s": "no", "auto": False}},
                                             {"k": "c76", "v": {"s": "yes", "auto": True}}]})

    def tearDown(self):
        self.tmp.cleanup()

    def test_the_debate_is_compared_on_the_issue_its_title_names(self):
        names = {5: "Sex based rights", 10: "Surrogacy embryology"}
        self.assertEqual(debate_packs.primary_area({"title": "Surrogacy Law", "areas": [5, 10]}, names), "Surrogacy embryology")
        self.assertIsNone(debate_packs.primary_area({"title": "Rejoining the EU", "areas": [1, 2, 3, 4, 5]}, {i: "Issue %d" % i for i in range(1, 6)}))

    def test_4c_surprises_are_boxed_highlighted_and_filterable(self):
        page = debate_packs.page(self.folder, {5: "Sex based rights", 10: "Surrogacy embryology"}, self.site)
        self.assertIn('class="pk-sur"', page)
        self.assertIn('<tr class="pk-hot" data-g="shadow surprise">', page)       # Ann: spoke with us, 5CA has her against
        self.assertIn("Spoke with us; the 5CA has them against us on surrogacy", page)
        self.assertIn('data-f="shadow">Shadow Cabinet<em>1</em>', page)
        self.assertIn('data-f="surprise">Surprises<em>2</em>', page)
        self.assertIn("Spoke against us; the 5CA has them with us on surrogacy", page)       # Bob

    def test_5c_result_under_the_title_and_every_division_folds_open(self):
        page = debate_packs.page(self.folder, {5: "Sex based rights", 10: "Surrogacy embryology"}, self.site)
        self.assertIn('<div class="pk-res"><div class="loss"><b class="t">A loss</b>', page)       # ayes won, we wanted no
        self.assertIn('<details class="pk-div" open>', page)
        self.assertIn('<li class="" data-g="cabinet ministers">', page)
        self.assertIn('<span class="v-good">No · with us</span>', page)

    def test_quotes_go_on_mp_profiles(self):
        said = debate_packs.quotes_by_member(self.tmp.name)
        self.assertEqual(said["1"][0][0], "Babies are not goods to be ordered.")

    def test_good_sides_reads_signed_verdicts_from_westminsters_page(self):
        # 23 October 2026 (Chris, "Remove the partner vote trackers"): from
        # uk-votes.html, signed only (an automatic one has no label in a pack).
        self.assertEqual(debate_packs.good_sides(self.site), {"75": "no"})

    def test_8_today_data_box_badge_and_debate_day_page(self):
        data = debate_packs.today_data(self.site, self.tmp.name, datetime.date(2026, 9, 7))
        self.assertEqual([p["slug"] for p in data["packs"]], ["2026-09-07-test"])
        self.assertIn('document.querySelector(\'#side a[href="/debate-packs.html"]\')', debate_packs.TODAY_JS)
        self.assertIn("pkToday(", home_page.sidebar())
        self.assertNotIn("pkToday(", home_page.sidebar(edition={"code": "ca", "name": "Canada", "base": "/ca/", "tools": ()}))
        page = debate_packs.today_page(self.site, self.tmp.name, datetime.date(2026, 9, 7))
        self.assertIn("fetch('/api/today?date='", page)
        with open(os.path.join(ROOT, "partner_site", "api", "today.js"), encoding="utf-8") as handle:
            api = handle.read()
        self.assertIn('pack: `${date}-${slug(title)}`', api)                     # the evening pack's own name


if __name__ == "__main__":
    unittest.main()


class RoundThree(unittest.TestCase):
    """Christopher, 24 October 2026: the library and pack page picks."""

    def test_calendar_is_five_days_unless_a_weekend_sits(self):
        import datetime as _dt
        from unittest import mock
        g = {"title": "Health Bill", "where": "Lords, Main Chamber", "house": "Lords", "areas": ["Assisted dying"], "lead": None,
             "category": None, "dates": ["2026-10-27"], "url": None, "id": "x", "why": None}
        sat = dict(g, title="Emergency sitting", dates=["2026-11-07"])
        with mock.patch.object(debate_packs, "upcoming", return_value=[g, sat]):
            cal = debate_packs.calendar_html("/nonexistent", _dt.date(2026, 10, 26), weeks=3)
        weeks = re.findall(r'repeat\((\d)', cal)
        self.assertEqual(weeks, ["5", "6", "5"])                  # the week with a Saturday sitting shows it
        self.assertIn('href="/debate-packs/prep/2026-10-27-health-bill.html"', cal)
        self.assertNotIn("Sun 1 Nov", cal)

    def test_social_drafts_by_platform(self):
        got = debate_packs.social_drafts("## Lead post\nA lead.\n\n### X\nShort post.\n\n### Facebook\nLonger post.\n")
        self.assertEqual([p for p, _ in got], ["Lead post", "X", "Facebook"])

    def test_prep_pages_and_quote_search(self):
        from unittest import mock
        g = {"title": "Health Bill", "where": "Lords, Main Chamber", "house": "Lords", "areas": ["Assisted dying"], "lead": "Baroness Merron",
             "category": None, "dates": ["2026-10-28"], "url": "https://w", "id": "x", "why": "Clauses on assisted dying."}
        with tempfile.TemporaryDirectory() as site, mock.patch.object(debate_packs, "upcoming", return_value=[g]):
            self.assertEqual(debate_packs.write_prep_pages(site, self.root if hasattr(self, "root") else debate_packs.PACKS), 1)
            with open(os.path.join(site, "debate-packs", "prep", "2026-10-28-health-bill.html"), encoding="utf-8") as h:
                page = h.read()
        self.assertIn("Clauses on assisted dying.", page)
        self.assertIn("Video and quotes (after the debate)", page)
