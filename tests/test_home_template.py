"""The UK dashboard is the template every country home copies (src/home_template.py).

(23 October 2026: Chris, the UK dashboard as the template) "make this
dashboard page specifically the UK version. We then need to ensure other
country variants copy its template." The root page is the United Kingdom
edition; every country home has its skeleton: the same sections, in the
same order, with the same headings, a section with no data drawn as the
same card with an honest line."""

import datetime
import os
import re
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_home, country_site, home_page, home_template, intel, partner  # noqa: E402

SITE = os.path.join(ROOT, "partner_site")
FIX = os.path.join(ROOT, "tests", "fixtures", "country_site")
TODAY = datetime.date(2026, 10, 19)
UK_EDITION = os.path.join(ROOT, "editions", "parliamentary-monitor-2026-10-19.md")


def _labels():
    return intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml"))


def _headings(page):
    """{id: its card's h2 text (link text left out)}."""
    out = {}
    for sid, h2 in re.findall(r'data-sec="([a-z0-9-]+)" class="(?:card|decide)[^"]*"><h2>(.*?)</h2>', page):
        out[sid] = re.sub(r"\s*<a .*", "", h2).strip()
    return out


def _uk_page():
    with open(UK_EDITION, encoding="utf-8") as h:
        doc = home_page.parse(partner.redact(h.read()))
    return home_page.render(doc, {"tracked": 1}, "Mon 19 Oct 2026", home_page.enrich(None, doc))


def _country_page(code, editions_dir=None):
    """A country home as country_site.build_edition draws it, without a store
    (every adapter section then has to fall back to its empty state)."""
    date, markdown = country_site.latest_edition(code, editions_dir)
    if not markdown:
        return None
    markdown = country_site.no_slack(markdown)
    doc = country_site.rewindow(country_site.doc_for(markdown, date, [], TODAY), TODAY)
    doc, extra, _report = country_home.enrich(doc, None, code, TODAY, _labels(), [], [], None,
                                              fiveca_dir=os.path.join(FIX, "no-5ca"))
    return country_site.home(code, doc, {"tracked": 0}, "Mon 19 Oct 2026", extra)


class TheUKIsTheTemplate(unittest.TestCase):
    def test_the_committed_root_is_the_uk_edition(self):
        with open(os.path.join(SITE, "index.html"), encoding="utf-8") as h:
            page = h.read()
        self.assertEqual(home_template.skeleton_of(page), list(home_template.IDS))
        self.assertIn("<title>United Kingdom · Parliamentary Monitor · CitizenGO</title>", page)
        self.assertIn('data-edition="gb"', page)
        self.assertIn('<div class="ed">United Kingdom · UK Parliament, Scottish Parliament, Senedd and '
                      'Northern Ireland Assembly · Week of ', page)
        # United Kingdom is the switcher's selected edition at the root.
        self.assertIn('<a href="/" class="cur" aria-current="page">\U0001F1EC\U0001F1E7 United Kingdom', page)
        self.assertIn("<b>United Kingdom</b>", page)

    def test_a_fresh_uk_render_has_the_skeleton_and_headings(self):
        page = _uk_page()
        self.assertEqual(home_template.skeleton_of(page), list(home_template.IDS))
        heads = _headings(page)
        for sid, heading in home_template.SKELETON:
            if heading:
                self.assertTrue(heads[sid].startswith(heading), (sid, heads[sid]))
        self.assertNotIn('class="gap"', page)            # the UK's week has every section

    def test_uk_alias(self):
        conf = partner.vercel_json()
        self.assertIn('"source": "/uk"', conf)
        self.assertIn('"source": "/uk/:path*"', conf)

    def test_switcher_marks_the_edition_being_read(self):
        with mock.patch.dict(os.environ, {country_site.SWITCH: "all"}):
            uk = home_page.side_head()
            ca = home_page.side_head(country_site.edition("ca"))
        self.assertIn('href="/" class="cur" aria-current="page"', uk)
        self.assertEqual(uk.count('aria-current="page"'), 1)
        self.assertIn('href="/ca/" class="cur" aria-current="page"', ca)
        self.assertNotIn('href="/" class="cur"', ca)
        self.assertEqual(ca.count('aria-current="page"'), 1)


class EveryCountryCopiesIt(unittest.TestCase):
    """Every country home: the UK's skeleton, in the UK's order, the UK's headings."""

    @classmethod
    def setUpClass(cls):
        cls.uk = _uk_page()
        cls.pages = {}
        with mock.patch.dict(os.environ, {country_site.SWITCH: "all"}):
            for code in country_site.codes():
                page = _country_page(code)
                if page is not None:
                    cls.pages[code] = page

    def test_every_country_with_an_edition_is_checked(self):
        self.assertGreaterEqual(len(self.pages), 20, sorted(self.pages))

    def test_same_skeleton_as_the_uk(self):
        uk = home_template.skeleton_of(self.uk)
        for code, page in self.pages.items():
            self.assertEqual(home_template.skeleton_of(page), uk, code)
            self.assertEqual(re.findall(r'data-sec="(x-[a-z0-9-]+)"', page), [], code)   # nothing the UK lacks

    def test_same_headings_as_the_uk(self):
        uk = _headings(self.uk)
        for code, page in self.pages.items():
            heads = _headings(page)
            for sid, heading in home_template.SKELETON:
                if heading:
                    self.assertTrue(heads[sid].startswith(heading), (code, sid, heads[sid]))
                    if sid != "this-week":                           # its dates are the week's own
                        self.assertEqual(heads[sid], uk[sid], (code, sid))

    def test_own_name_and_legislature(self):
        for code, page in self.pages.items():
            name, legislature = home_template.EDITIONS[code]
            self.assertIn("<title>{0} · Parliamentary Monitor · CitizenGO</title>".format(
                home_page.e(name)), page, code)
            self.assertIn('<div class="ed">{0} · {1} · '.format(home_page.e(name), home_page.e(legislature)), page, code)
            self.assertIn('data-edition="{0}"'.format(code), page, code)
            self.assertNotIn("UK Parliament, Scottish Parliament", page, code)

    def test_empty_sections_say_so(self):
        # Without a store nothing places anyone on the 5CA, so every home
        # shows the card with its line; Early day motions are the Commons'.
        for code, page in self.pages.items():
            self.assertRegex(page, r'data-sec="parliamentarians" class="card"><h2>Parliamentarians on our issues'
                                   r'.*?<p class="gap">Nobody is placed on the 5CA', code)
            self.assertIn("Early day motions are a House of Commons procedure, with no equivalent collected for "
                          "{0}.".format(home_page.e(home_template.EDITIONS[code][0])), page, code)


class EmptyStates(unittest.TestCase):
    def test_a_bare_edition_still_draws_every_card(self):
        doc = home_page.parse("# Monitor\n\n### Edition 1 · Monday 19 October 2026\n")
        page = home_page.render(doc, {}, None, {"uk_layout": True, "edition": home_template.edition_words("ie")})
        self.assertEqual(home_template.skeleton_of(page), list(home_template.IDS))
        self.assertEqual(page.count('<p class="gap">'), len(home_template.IDS) - 1)
        self.assertIn("No sitting calendar for the Houses of the Oireachtas in this monitor yet", page)
        self.assertIn("<h1>This week in the Houses of the Oireachtas</h1>", page)

    def test_adapter_lines_win(self):
        doc = home_page.parse("# Monitor\n\n### Edition 1 · Monday 19 October 2026\n")
        extra = {"uk_layout": True, "edition": home_template.edition_words("ca"),
                 "gaps": {"courts": "No court is collected for {name} yet."}}
        page = home_page.render(doc, {}, None, extra)
        self.assertIn('<p class="gap">No court is collected for Canada yet.</p>', page)

    def test_key_questions_without_answers_keep_the_card_but_are_not_drawn(self):
        md = ("# Monitor\n\n### Edition 1 · Monday 19 October 2026\n\n## Key questions\n\n"
              "| Member | House | Question | Why it matters |\n|---|---|---|---|\n"
              "| A Member | Dáil | [On X](https://example.org/q1) | Because |\n")
        page = home_page.render(home_page.parse(md), {}, None,
                                {"uk_layout": True, "edition": home_template.edition_words("ie")})
        self.assertEqual(home_template.skeleton_of(page), list(home_template.IDS))
        self.assertRegex(page, r'data-sec="ministers" class="card"><h2>What ministers were asked, and what they said')
        self.assertNotIn("On X", page)          # no answer to show (23 October 2026)

    def test_gap_lines_from_the_adapter_report(self):
        report = {"courts": (None, "no court collector for this edition"), "publications": (None, "x"),
                  "ministers": (None, "x"), "what changed": (None, "x"), "bills": (None, "x")}
        gaps = country_home.gap_lines("hr", report, "2026-10-12")
        self.assertEqual(gaps["courts"], "No court is collected for {name} yet.")
        self.assertEqual(gaps["ministers"], "No question to the government on our issues in the last three weeks.")
        self.assertEqual(gaps["what-changed"], "Nothing on the tracker moved since its snapshot of 12 Oct.")
        self.assertEqual(home_template.gap_line("bills", home_template.edition_words("hr"), gaps),
                         "No bill on our issues in passage in the Hrvatski sabor.")
        self.assertEqual(country_home.gap_lines("hr", {"courts": (2, "x"), "publications": (3, None),
                                                       "ministers": (4, None), "what changed": (1, ""),
                                                       "bills": (5, "")}), {})


if __name__ == "__main__":
    unittest.main()
