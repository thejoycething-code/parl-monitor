"""The old member pages retire (19 November 2026, Chris: "remove old pages
entirely and fix all links", "Port 3 sections, then remove"):
src/country_politicians.record_html, src/country_pages.retire_member_pages,
tools/wrap_site.fix_member_links. No store, no network."""

import datetime
import json
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_pages, country_politicians as cpol, politicians  # noqa: E402
from tools import wrap_site  # noqa: E402

PROFILE = """# Ann Ally

Canada, House of Commons.

- **Party:** Conservative

## Length of service

- **Serving since:** 28 April 2025 (House of Commons)

## 5CA placement

- Assisted dying: **++**

## Party history

- Conservative: 28 April 2025 to now (member list)

## Votes on our ground (3)

- a vote

## Attendance

- **Plenary**: 40 of 42 sittings.

## Notes

- Party: as listed.
"""


class Record(unittest.TestCase):
    def test_the_three_sections_and_nothing_else(self):
        got = cpol.record_html(PROFILE)
        for word in ("Length of service", "Serving since", "Party history", "28 April 2025 to now",
                     "Attendance", "40 of 42 sittings"):
            self.assertIn(word, got)
        for word in ("5CA placement", "a vote", "Notes", "Ann Ally", "masthead"):
            self.assertNotIn(word, got)
        self.assertEqual(cpol.record_html("# X\n\n## Votes on our ground (1)\n\n- v\n"), "")

    def test_the_biography_tab_shows_them(self):
        tab = politicians._bio_tab({"record": cpol.record_html(PROFILE), "facts": {}})
        self.assertIn("From the member&#x27;s record", tab.replace("'", "&#x27;"))
        self.assertIn("40 of 42 sittings", tab)
        self.assertNotIn("pp-rec", politicians._bio_tab({"facts": {}}))


class Retire(unittest.TestCase):
    def setUp(self):
        self.top = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.top, True)
        self.profiles = os.path.join(self.top, "profiles", "fr")
        os.makedirs(self.profiles)
        for stem in ("index", "ann-ally-1", "old-member-2"):
            with open(os.path.join(self.profiles, stem + ".md"), "w", encoding="utf-8") as h:
                h.write("# " + stem + "\n")
        self.site = os.path.join(self.top, "site")
        os.makedirs(os.path.join(self.site, "fr", "members"))
        os.makedirs(os.path.join(self.site, "fr", "politicians", "an"))
        for stem in ("index", "ann-ally-1", "old-member-2"):
            with open(os.path.join(self.site, "fr", "members", stem + ".html"), "w", encoding="utf-8") as h:
                h.write("<p>old</p>")
        with open(os.path.join(self.site, "fr", "search.json"), "w", encoding="utf-8") as h:
            json.dump([{"k": "Member", "t": "Ann", "u": "/fr/members/ann-ally-1.html"},
                       {"k": "Member", "t": "Old", "u": "/fr/members/old-member-2.html"},
                       {"k": "Bill", "t": "B", "u": "/fr/bills.html"}], h)
        self.page = os.path.join(self.site, "fr", "constituencies.html")
        with open(self.page, "w", encoding="utf-8") as h:
            h.write('<p><a href="/fr/members/ann-ally-1.html#votes">Ann Ally</a> and '
                    '<a class="x" href="/fr/members/old-member-2.html">Old Member</a>; '
                    '<a href="/fr/members/index.html">all</a>; <a href="/ca/members/on/bob.html">Bob</a></p>'
                    '<script>var C={"pf":"/fr/members/old-member-2.html","q":"/fr/members/ann-ally-1.html"};</script>')

    def test_pages_go_links_follow_and_the_rest_stay(self):
        moved = {"/fr/members/ann-ally-1.html": "/fr/politicians/an/1.html"}
        removed, mapped = country_pages.retire_member_pages(self.site, moved, {"fr"}, directory=os.path.dirname(self.profiles))
        self.assertEqual(removed, 3)
        self.assertEqual(os.listdir(os.path.join(self.site, "fr", "members")), [])
        self.assertTrue(os.path.exists(os.path.join(self.profiles, "ann-ally-1.md")))      # the Markdown stays
        rows = json.load(open(os.path.join(self.site, "fr", "search.json"), encoding="utf-8"))
        self.assertEqual([r["u"] for r in rows], ["/fr/politicians/an/1.html", "/fr/bills.html"])
        self.assertEqual(wrap_site.fix_member_links(self.site), 1)
        page = open(self.page, encoding="utf-8").read()
        self.assertIn('<a href="/fr/politicians/an/1.html">Ann Ally</a>', page)
        self.assertIn(" and Old Member;", page)                                         # no profile: plain text
        self.assertIn('<a href="/fr/politicians.html">all</a>', page)
        self.assertIn('<a href="/ca/members/on/bob.html">Bob</a>', page)               # a province's page stays
        self.assertIn('"pf":""', page)
        self.assertIn('"q":"/fr/politicians/an/1.html"', page)
        self.assertEqual(wrap_site.fix_member_links(self.site), 0)                      # a second run changes nothing

    def test_a_country_without_profiles_keeps_its_pages(self):
        self.assertEqual(country_pages.retire_member_pages(self.site, {}, set(), directory=os.path.dirname(self.profiles))[0], 0)
        self.assertEqual(len(os.listdir(os.path.join(self.site, "fr", "members"))), 3)
        self.assertEqual(wrap_site.fix_member_links(self.site), 0)


class FormerMembers(unittest.TestCase):
    """A member with an old profile whom no vote page shows still gets a page
    (19 November 2026, Chris: "do all four")."""

    def test_a_former_member_gets_a_page_with_their_record(self):
        from unittest import mock
        from tests.test_country_politicians import store
        top = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, top, True)
        os.makedirs(os.path.join(top, "profiles", "ca"))
        with open(os.path.join(top, "profiles", "ca", "gone-member-1.md"), "w", encoding="utf-8") as h:
            h.write("# Gone Member\n\n- **Source id:** `1`\n\n## Votes on our ground (2)\n\n- 7 Oct 2026: C-218, Yea, with us. "
                    "See [the index](index.md).\n\n## Party history\n\n- Liberal: 2015 to 2025\n")
        site = os.path.join(top, "site")
        os.makedirs(site)
        cpol._OLD.clear()
        self.addCleanup(cpol._OLD.clear)
        moved = {}
        with mock.patch.object(cpol, "PROFILES_DIR", os.path.join(top, "profiles")):
            cpol.write(site, store(), datetime.date(2026, 11, 8), only=("ca",), moved=moved)
        self.assertIn("/ca/members/gone-member-1.html", moved)
        page = politicians.read_page(os.path.join(site, moved["/ca/members/gone-member-1.html"].lstrip("/")))
        self.assertIn("Their record on our issues", page)
        self.assertIn("C-218, Yea, with us", page)
        self.assertIn("See the index.", page)                           # the old relative link is text now
        self.assertNotIn("Gone Member", open(os.path.join(site, "ca", "politicians.html"), encoding="utf-8").read())


if __name__ == "__main__":
    unittest.main()
