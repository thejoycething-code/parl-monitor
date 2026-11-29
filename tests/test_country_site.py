"""Country editions on the staff site, behind TRACKER_COUNTRIES (src/country_site.py).

Christopher, 19 October 2026: build the country equivalents of the UK
tracker pages, but nothing live until he turns them on. The first class is
the promise: with the switch off, every hook is a no-op and the site is byte
for byte what it was. The rest check the pages with it on."""

import datetime
import hashlib
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import country_site, home_page, intel, tracker_app  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "country_site")
SITE = os.path.join(ROOT, "partner_site")
TODAY = datetime.date(2026, 10, 19)


def _off():
    env = dict(os.environ)
    env.pop(country_site.SWITCH, None)
    return mock.patch.dict(os.environ, env, clear=True)


def _on(value):
    return mock.patch.dict(os.environ, {country_site.SWITCH: value})


def _without_hooks():
    """home_page as it was before the country hooks: the switcher's groups as
    given, every page the UK sidebar."""
    return mock.patch.multiple(country_site, switcher_groups=lambda groups, value=None: groups,
                               page_edition=lambda path, active=None, value=None: (active, None))


def _tree(path):
    out = {}
    for base, _dirs, files in os.walk(path):
        for name in files:
            p = os.path.join(base, name)
            with open(p, "rb") as handle:
                out[os.path.relpath(p, path)] = hashlib.sha256(handle.read()).hexdigest()
    return out


def _labels():
    return intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml"))


class SwitchedOff(unittest.TestCase):
    """Off (the default) the deployed site is byte for byte today's."""

    def test_off_values(self):
        with _off():
            self.assertEqual(country_site.selected(), ())
        for v in ("", "0", "off", "OFF", "no", "false", "none", "  "):
            self.assertEqual(country_site.selected(v), (), v)

    def test_every_committed_page_wraps_exactly_as_without_the_hooks(self):
        pages = []
        for base, _dirs, files in os.walk(SITE):
            if os.path.relpath(base, SITE).startswith((".vercel", "logos", "brand", "portraits")):
                continue
            pages += [os.path.join(base, f) for f in files if f.endswith(".html")]
        self.assertGreater(len(pages), 50)
        with _off():
            for p in pages:
                rel = os.path.relpath(p, SITE).replace(os.sep, "/")
                with open(p, encoding="utf-8") as handle:
                    page = handle.read()
                now = home_page.wrap(page, rel)
                with _without_hooks():
                    before = home_page.wrap(page, rel)
                self.assertEqual(now, before, rel)

    def test_sidebars_and_pages_unchanged(self):
        with open(os.path.join(ROOT, "tests", "fixtures", "home", "edition-2026-10-19.md"), encoding="utf-8") as h:
            md = h.read()
        items = [{"id": "x", "type": "bill", "cc": "uk", "title": "T", "areas": [], "flag": "", "facts": [], "moved": "same"}]
        meta = {"built": "2026-10-19", "since": None, "areas": [], "countries": []}

        def draw():
            return (home_page.side_head(), home_page.sidebar(),
                    home_page.sidebar("/tracker/#tracker/all", {"tracked": 3}, "Mon 19 Oct 2026"),
                    "".join(home_page.shell("/mp-votes.html")),
                    home_page.render(home_page.parse(md), {"tracked": 4}, "Mon 19 Oct 2026", {}),
                    tracker_app.render(items, [], meta))
        with _off():
            now = draw()
            with _without_hooks():
                before = draw()
        self.assertEqual(now, before)
        self.assertNotIn('href="/ca/"', now[0])
        self.assertIn("<b>United Kingdom</b>", now[0])

    def test_build_writes_nothing(self):
        tmp = tempfile.mkdtemp()
        try:
            site = os.path.join(tmp, "site")
            os.makedirs(os.path.join(site, "tracker"))
            for rel in ("index.html", "home.html", os.path.join("tracker", "index.html")):
                with open(os.path.join(site, rel), "w", encoding="utf-8") as h:
                    h.write(home_page.sidebar())
            before = _tree(tmp)
            with _off():
                self.assertEqual(country_site.build_all(site, None, TODAY, _labels(),
                                                        snap_root=os.path.join(tmp, "snap"), editions_dir=FIX), [])
                self.assertEqual(country_site.refresh_switcher(site), [])
                res = country_site.build_edition(site, None, "ca", TODAY, _labels(),
                                                 snap_dir=os.path.join(tmp, "snap"), editions_dir=FIX)
            self.assertEqual(res["files"], [])
            self.assertEqual(_tree(tmp), before)
        finally:
            shutil.rmtree(tmp)

    def test_monday_publish_calls_it_after_the_home_page(self):
        with open(os.path.join(ROOT, "run_monday.py"), encoding="utf-8") as h:
            run = h.read()
        self.assertLess(run.index("_home.build("), run.index("_country_site.build_all("))
        self.assertLess(run.index("_country_site.build_all("), run.index('"wrap_site.py"'))


class Switch(unittest.TestCase):
    def test_all_and_lists(self):
        everything = country_site.codes()
        self.assertEqual(len(everything), 22)
        self.assertEqual(country_site.selected("all"), everything)
        self.assertEqual(country_site.selected("ie, ca,de,xx,gb"), ("ie", "ca", "de"))   # switcher order

    def test_switcher(self):
        groups = country_site.switcher_groups(home_page.COUNTRIES, "ca,de")
        full = groups[0][1]
        self.assertEqual([r[0] for r in full], ["gb", "ca", "de"])
        self.assertEqual(full[1][2:], ("live", "/ca/"))
        self.assertNotIn("ca", [r[0] for _t, rows in groups[1:] for r in rows])
        self.assertIs(country_site.switcher_groups(home_page.COUNTRIES, "off"), home_page.COUNTRIES)

    def test_page_edition(self):
        pe = country_site.page_edition
        self.assertEqual(pe("ca-votes.html", None, "off"), (None, None))
        active, ed = pe("ca-votes.html", None, "ca")
        self.assertEqual((active, ed["code"]), ("/ca-votes.html", "ca"))
        self.assertEqual(pe("cl-votes.html", None, "latam")[1]["code"], "latam")
        # The older German issue pages are gone (20 October 2026): their
        # addresses redirect to /de/ and carry no edition of their own.
        self.assertEqual(pe("de-issue-abortion.html", "/issues.html", "de"), ("/issues.html", None))
        self.assertEqual(pe("ca/edition.html", None, "ca")[0], "/ca/edition.html")
        self.assertEqual(pe("fr-votes.html", "x", "ca"), ("x", None))

    def test_country_sidebar(self):
        with _on("ca"):
            side = home_page.sidebar("home", {"tracked": 25}, None, country_site.edition("ca"))
        self.assertIn("<b>Canada</b>", side)
        self.assertNotIn('href="/ca/tracker/#tracker/all"', side)     # Everything we track left the menu (25 Oct 2026)
        for href in ('href="/ca/"', 'href="/ca/tracker/#calendar"', 'href="/site-index.html"',
                     'href="/ca-votes.html"', 'href="/ca/edition.html"'):
            self.assertIn(href, side)
        self.assertNotIn('href="/mp-votes.html"', side)


class Pages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.site = os.path.join(cls.tmp, "site")
        os.makedirs(os.path.join(cls.site, "tracker"))
        with open(os.path.join(cls.site, "index.html"), "w", encoding="utf-8") as h:
            h.write("<html>" + home_page.sidebar() + "</html>")
        sidecar = {"ca": ("Canada", [{"key": "C-218", "title": "An Act to amend the Criminal Code (medical assistance in dying)",
                                     "url": "https://www.parl.ca/legisinfo/en/bill/45-1/c-218", "areas": [2],
                                     "introduced": "2025-06-01", "stage": "Second reading", "last": "2026-10-07",
                                     "events": [["2026-10-07", "vote", "Negatived 141-187", None],
                                                ["2026-10-28", "agenda", "House: report stage", None]]}])}
        with _on("ca,es"):
            cls.ca = country_site.build_edition(cls.site, None, "ca", TODAY, _labels(), sidecar,
                                                os.path.join(cls.tmp, "snap", "ca"), "Mon 19 Oct 2026", FIX)
            cls.es = country_site.build_edition(cls.site, None, "es", TODAY, _labels(), {},
                                                os.path.join(cls.tmp, "snap", "es"), "Mon 19 Oct 2026", FIX)
            cls.changed = country_site.refresh_switcher(cls.site)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def read(self, *rel):
        with open(os.path.join(self.site, *rel), encoding="utf-8") as h:
            return h.read()

    def test_files(self):
        for code in ("ca", "es"):
            for rel in ("index.html", "edition.html", "tracker/index.html", "tracker/calendar.ics",
                        "tracker/feed.xml", "tracker/items.csv"):
                self.assertTrue(os.path.exists(os.path.join(self.site, code, rel)), (code, rel))
        self.assertEqual(self.changed, ["index.html"])
        self.assertIn('href="/ca/"', self.read("index.html"))

    def test_home_is_the_uk_dashboard(self):
        page = self.read("es", "index.html")
        # The UK home's week, Monday to Sunday (rewindow, 22 October 2026), not
        # the Saturday edition's own "Sat 17 to Sun 25 October".
        self.assertIn("This week · Mon 19 to Sun 25 October", page)
        self.assertNotIn("Sat 17 to Sun 25", page)
        self.assertIn('class="card cal"', page)                       # the calendar, from the countdown rows
        self.assertIn("<b>Spain</b>", page)
        self.assertNotRegex(page, r"[\"'`]/tracker/")
        self.assertIn('href="/es/tracker/#calendar"', page)
        self.assertIn("Bills we track", page)

    def test_older_layout_gets_the_tables_and_the_board(self):
        page = self.read("ca", "index.html")
        self.assertIn("This week · Mon 19 to Sun 25 October", page)
        self.assertIn("Further afield", page)
        self.assertIn("House: report stage", page)                     # an upcoming event of a watched bill
        self.assertIn("Bills we track, all legislatures", page)       # "Live bills" as the UK board
        self.assertIn("Week of Monday 19 October 2026", page)      # the home's week, as the UK's

    def test_the_home_search_uses_the_countrys_own_index(self):
        page = self.read("ca", "index.html")
        self.assertIn("fetch('/ca/search.json')", page)
        rows = json.loads(self.read("ca", "search.json"))
        self.assertTrue(rows and all(r["u"].startswith("/ca/") for r in rows))
        self.assertTrue(any(r["u"].startswith("/ca/tracker/#item/") for r in rows))
        self.assertFalse(any(r["k"] == "Issue" for r in rows))          # issue pages removed 23 Oct 2026

    def test_tracker(self):
        page = self.read("ca", "tracker", "index.html")
        for old, _new in country_site.TRACKER_SWAPS:
            self.assertNotIn(old, page)
        self.assertNotRegex(page, r"[\"'`]/tracker/")
        self.assertIn("/ca/tracker/calendar.ics", page)
        self.assertIn("<b>Canada</b>", page)
        self.assertEqual(self.ca["items"], 1)
        self.assertIn("An Act to amend the Criminal Code", self.read("ca", "tracker", "items.csv"))
        self.assertIn("20261028", self.read("ca", "tracker", "calendar.ics"))
        self.assertIn("https://parliamentary-monitor.vercel.app/ca/tracker/", self.read("ca", "tracker", "feed.xml"))

    def test_edition_bills_stand_in(self):
        self.assertGreaterEqual(self.es["items"], 1)
        self.assertTrue(any("edition's own bills table" in g for g in self.es["gaps"]))

    def test_edition_page(self):
        page = self.read("ca", "edition.html")
        self.assertIn("Canada Federal Monitor", page)
        self.assertIn("<b>Canada</b>", page)
        self.assertIn('href="/ca/edition.html" class="on"', page)

    def test_no_slack(self):
        for code in ("ca", "es"):
            for rel in ("index.html", "edition.html", "tracker/index.html"):
                self.assertNotRegex(self.read(code, rel).lower(), r"\bslack\b", (code, rel))
        self.assertEqual(country_site.no_slack("A. No Top lines, no Slack (C, 2026). B.\n"), "A. B.\n")


class GroundItems(unittest.TestCase):
    """20 October 2026: the deploy of that night drew Australia's tracker
    with 1 item, the EU's with 3 and Slovakia's with 1, over stores holding
    their editions' votes, bills, questions and debates on our ground. The
    tracker now carries the items the country's edition is made from, over
    the tracker's window, as the UK's carries its own."""

    def _item(self, cc, kind, key, date, title, areas, **kw):
        it = {"cc": cc, "kind": kind, "key": key, "date": date, "title": title, "areas": areas,
              "tier": 1, "watched": False, "status": None, "url": "https://example.org/" + key,
              "lines": ["Tally: 10 for, 2 against"] if kind == "vote" else [], "refs": [],
              "takeaway": None, "group": None, "group_title": None, "watch_key": None}
        it.update(kw)
        return it

    def _ground(self, code, got):
        conn = sqlite3.connect(":memory:")
        gaps = []
        with mock.patch.object(country_site, "_ground_raw", lambda c, cc, since, until: got.get(cc, [])):
            return country_site.ground_items(conn, code, TODAY, _labels(), gaps), gaps

    def test_kinds_become_tracker_types(self):
        got = {"sk": [self._item("sk", "new", "9/1568", "2026-10-16", "Návrh zákona o rodine", [9]),
                      self._item("sk", "question", "int:4016", "2026-10-01", "Otázka", [7]),
                      self._item("sk", "speech", "debate-1", "2026-10-14", "Tlač 1533", [7, 6]),
                      self._item("sk", "agenda", "a-1", "2026-10-21", "Schôdza", [7]),
                      self._item("sk", "new", "9/1", "2026-10-02", "Migration only", [11])]}
        items, gaps = self._ground("sk", got)
        self.assertEqual(gaps, [])
        by = {i["id"]: i for i in items}
        self.assertEqual(by["sk-9-1568"]["type"], "bill")            # the watched bills' id: one row each
        self.assertEqual(sorted(i["type"] for i in items), ["bill", "event", "pq"])
        self.assertTrue(all("Migration" not in a for i in items for a in i["areas"]))
        for it in items:
            self.assertIn(it["type"], ("bill", "vote", "pq", "event", "pet", "report", "judgment", "statement"))

    def test_votes_on_one_text_are_one_item(self):
        t = "The need for an EU strategy to counter Islamist entryism"
        got = {"eu": [self._item("eu", "vote", "D-1", "2026-10-08", t + " - B10-0424/2026 - § 6 - Am 10", [7]),
                      self._item("eu", "vote", "D-2", "2026-10-08", t + " - Recital E", [7, 4]),
                      self._item("eu", "vote", "D-3", "2026-10-08", t, [7]),
                      self._item("eu", "vote", "D-4", "2026-09-17", "Gender inequalities in health - Before § 1", [1])]}
        items, _gaps = self._ground("eu", got)
        self.assertEqual(len(items), 2)
        first = next(i for i in items if i["title"] == t)
        self.assertEqual(first["type"], "vote")
        self.assertEqual(len(first["events"]), 3)
        self.assertEqual(first["stage"], "3 vote(s) on our ground")
        self.assertEqual(len(first["areas"]), 2)

    def test_a_failing_country_is_a_gap_not_a_crash(self):
        conn = sqlite3.connect(":memory:")
        gaps = []

        def boom(*_a):
            raise sqlite3.OperationalError("no such table")
        with mock.patch.object(country_site, "_ground_raw", boom):
            self.assertEqual(country_site.ground_items(conn, "sk", TODAY, _labels(), gaps), [])
        self.assertTrue(gaps and "not read" in gaps[0])

    def test_a_watched_bill_is_not_drawn_twice(self):
        sidecar = {"sk": ("Slovakia", [{"key": "9/1568", "title": "Návrh zákona o rodine", "url": None,
                                        "areas": [9], "introduced": "2026-10-16", "stage": "Delivered",
                                        "last": "2026-10-16", "events": []}])}
        got = {"sk": [self._item("sk", "new", "9/1568", "2026-10-16", "Návrh zákona o rodine", [9])]}
        conn = sqlite3.connect(":memory:")
        with mock.patch.object(country_site, "_ground_raw", lambda c, cc, since, until: got.get(cc, [])), \
                mock.patch.object(country_site, "countdown_items", lambda *a: []):
            items = country_site.collect(conn, "sk", TODAY, _labels(), sidecar)
        self.assertEqual([i["id"] for i in items], ["sk-9-1568"])
        self.assertEqual(items[0]["stage"], "Delivered")              # the watched bill's own row wins


    def test_title_fold_is_linear(self):
        import time
        t = time.time()
        self.assertEqual(country_site._fold("H.R. 1744 Religious Freedom Act"), "religious freedom act")
        self.assertEqual(country_site._fold("r7553 Online Safety Bill 2026"), "online safety bill 2026")
        country_site._fold("PRIJEDLOG ZAKONA O IZMJENAMA I DOPUNAMA " * 40 + "x")
        self.assertLess(time.time() - t, 1)


class OlderLayoutBoards(unittest.TestCase):
    """Australia's "Before Parliament" and the US's "Live beyond committee" are
    bills boards too (20 October 2026); the score mark is not the title."""

    MD = """# Australian Parliament Monitor

## New bills this week (1)

| Bill | Areas | Stage | Why it matters, or where it stands |
|---|---|---|---|
| **[3]** [r7553](https://www.aph.gov.au/x?bId=r7553) Online Safety Amendment (Digital Duty of Care) Bill 2026 | Free speech, privacy and civil liberties | Second Reading | x |

## Before Parliament (2)

*Bills of the 48th Parliament on our ground that are not yet Acts.*

| Bill | Areas | Stage | Why it matters, or where it stands |
|---|---|---|---|
| **[3]** [r7553](https://www.aph.gov.au/x?bId=r7553) Online Safety Amendment (Digital Duty of Care) Bill 2026 | Free speech, privacy and civil liberties | Second Reading | x |
| **[2]** [r7551](https://www.aph.gov.au/x?bId=r7551) Sex Discrimination and Fair Work Amendment Bill 2026 | Freedom of religion | First Reading | y |

## Enacted this Parliament (1)

| Bill | Areas | Stage | Why it matters, or where it stands |
|---|---|---|---|
| **[2]** [r7512](https://www.aph.gov.au/x?bId=r7512) Online Safety Amendment (Social Media Minimum Age) Bill 2026 | Parental rights education | Act | z |
"""

    def test_boards(self):
        doc = home_page.parse(self.MD)
        items = country_site.edition_bill_items(doc, "au", {})
        self.assertEqual([i["title"] for i in items], [
            "r7553 Online Safety Amendment (Digital Duty of Care) Bill 2026",
            "r7551 Sex Discrimination and Fair Work Amendment Bill 2026",
            "r7512 Online Safety Amendment (Social Media Minimum Age) Bill 2026"])
        self.assertEqual(items[2]["stage"], "Act")


class TemplateAnchors(unittest.TestCase):
    """The strings a country page rewrites must still be in the UK template;
    if the template moves them, this fails instead of a country page
    quietly carrying UK links."""

    def test_tracker_template(self):
        with open(tracker_app.TEMPLATE, encoding="utf-8") as h:
            t = h.read()
        for old, _new in country_site.TRACKER_SWAPS:
            self.assertIn(old, t)
        self.assertIn("'/tracker/#calendar'", t)




class TimelinesLink(unittest.TestCase):
    """The sidebar's Bill timelines link goes to the edition's own section
    (21 October 2026), and Argentina's links its vote page."""

    def setUp(self):
        self.site = tempfile.mkdtemp()
        with open(os.path.join(self.site, "bill-timelines.html"), "w", encoding="utf-8") as fh:
            fh.write('<h2 id="us">United States</h2><h2 id="cl">Chile</h2>')
        self.addCleanup(country_site.use_site, country_site.SITE_DIR)
        country_site.use_site(self.site)

    def test_anchors(self):
        self.assertEqual(country_site.timelines_page("us"), "/bill-timelines.html#us")
        self.assertEqual(country_site.timelines_page("latam"), "/bill-timelines.html#cl")
        self.assertEqual(country_site.timelines_page("ar"), "/bill-timelines.html")
        gov = dict((t[1], t[2]) for t in country_site.edition("us")["government"])
        self.assertEqual(gov["Bill timelines"], "/bill-timelines.html#us")
        self.assertEqual(country_site.edition("ar")["tools"][0][2], "/ar-votes.html")


class UkSidebarStructure(unittest.TestCase):
    """28 October 2026: a country sidebar has the UK's two groups, in the UK's order."""

    def test_groups_and_order(self):
        import tempfile
        from src import home_page
        with tempfile.TemporaryDirectory() as site:
            os.makedirs(os.path.join(site, "pl", "members"))
            for f in ("bills.html", "courts.html", "sittings.html", "committees.html", "petitions.html",
                      "questions.html", "members/index.html"):
                open(os.path.join(site, "pl", f), "w").close()
            with mock.patch.object(country_site, "_has", lambda code, f: os.path.exists(os.path.join(site, code, f))):
                ed = country_site.edition("pl")
        tools = [t[1] for t in ed["tools"]]
        gov = [t[1] for t in ed["government"]]
        self.assertEqual(tools[:2], ["How did they vote?", "Member profiles"])
        self.assertLess(tools.index("Petitions"), tools.index("Questions and answers"))
        self.assertEqual(gov, ["Bills", "Bill timelines", "Committees", "Courts & judgments", "Sitting calendar"])
        self.assertNotIn("Bills", tools)
        side = home_page.sidebar("/pl/courts.html", edition=ed)
        self.assertLess(side.index("<h6>Tools</h6>"), side.index("<h6>Parliament &amp; Government</h6>"))
        self.assertLess(side.index("Parliament &amp; Government"), side.index("Courts &amp; judgments"))
        self.assertEqual(country_site.country_active(ed, "courts.html"), "/pl/courts.html")

    def test_markdown_page_header(self):
        from src import brand, partner
        page = brand.lift(partner.to_html("# Questions and answers: Spain\n\nText.", "x"),
                          "Questions and answers · Spain", "Questions to the government on our issues")
        self.assertIn('<div class="b-ey">Questions and answers · Spain</div><h1 class="b-h1">Questions to the government '
                      'on our issues</h1>', page)
        self.assertEqual(page.count("<h1"), 1)
        self.assertEqual(brand.lift(page, "again"), page)

    def test_cards_ride_above_the_hero(self):
        from src import home_page
        with open(home_page.TEMPLATE, encoding="utf-8") as h:
            css = h.read()
        hero = next(ln for ln in css.splitlines() if ln.startswith(".hero {"))
        wrap = next(ln for ln in css.splitlines() if ln.startswith(".wrap {"))
        self.assertNotIn("z-index", hero)
        self.assertIn("z-index:1", wrap)


if __name__ == "__main__":
    unittest.main()


def test_sheet_keys_see_a_sheet_written_after_the_first_ask(tmp_path, monkeypatch):
    # 29 November 2026: the listing is kept until the folder changes.
    from src import country_site
    monkeypatch.setattr(country_site, "SITE_DIR", str(tmp_path))
    (tmp_path / "pl").mkdir()
    (tmp_path / "pl" / "5ca-sheets-pl-sejm.html").write_text("x")
    assert country_site._sheet_keys("pl") == ["pl-sejm"]
    import os
    st = os.stat(tmp_path / "pl")
    (tmp_path / "pl" / "5ca-sheets-pl-senat.html").write_text("x")
    os.utime(tmp_path / "pl", ns=(st.st_atime_ns, st.st_mtime_ns + 1000))   # however coarse the clock
    assert sorted(country_site._sheet_keys("pl")) == ["pl-sejm", "pl-senat"]
    assert country_site._sheet_keys("xx") == []
