"""The Debate packs library (src/debate_packs.py, 20 October 2026)."""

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
        self.assertIn('2 to check', page)
        self.assertIn('2 onside', page)
        self.assertNotIn("Transplantationsgesetz", page)
        self.assertEqual(page.count("<tr data-check="), 2)

    def test_long_issue_lists_are_capped(self):
        self.assertIn("+2 more", debate_packs._areas(["A", "B", "C", "D", "E"]))

    def test_sidebar_link_is_live(self):
        self.assertIn(("✦", "Debate packs", "/debate-packs.html", None, False), home_page.TOOLS)
        self.assertEqual(home_page.active_for("debate-packs.html"), "/debate-packs.html")

    def test_deploy_builds_it_before_wrapping(self):
        with open(os.path.join(ROOT, ".github", "workflows", "deploy-tracker.yml"), encoding="utf-8") as handle:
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
        self.assertEqual(tabs, ["video", "summary", "report", "quotes", "who", "social", "files"])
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


if __name__ == "__main__":
    unittest.main()
