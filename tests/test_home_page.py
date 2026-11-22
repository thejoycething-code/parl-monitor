"""The staff site's home page (Christopher, 19 October 2026): the week's
edition as a dashboard, Campaign styling, tools sidebar, UK edition switcher."""

import datetime
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import home_page, partner  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "home")


def _edition(week):
    with open(os.path.join(FIX, "edition-{0}.md".format(week)), encoding="utf-8") as handle:
        return handle.read()


class Parse(unittest.TestCase):
    def setUp(self):
        self.doc = home_page.parse(_edition("2026-10-19"))

    def test_header(self):
        self.assertEqual(self.doc["edition"], 10)
        self.assertEqual(self.doc["date"], "Monday 19 October 2026")
        self.assertEqual(len(self.doc["sitting"]), 4)
        self.assertIn("Holyrood in recess until Sun 25 Oct", self.doc["sitting"])

    def test_big_dates(self):
        sec = next(s for s in self.doc["sections"] if s["name"] == "Big dates")
        bigs = home_page.big_dates(sec)
        self.assertEqual(len(bigs), 3)
        self.assertEqual(bigs[1]["when"], "Thursday 22 October")
        self.assertEqual(bigs[1]["where"], "LORDS")
        self.assertIn("puberty blockers", bigs[1]["body"])
        self.assertIn("108 to 357", bigs[1]["context"])

    def test_tables(self):
        sec = next(s for s in self.doc["sections"] if s["name"].startswith("This week"))
        self.assertEqual(sec["tables"][0]["head"][:3], ["When", "Where", "What"])
        self.assertGreaterEqual(len(sec["tables"][0]["rows"]), 9)


class Render(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        # The Campaign briefs card reads briefs/: keep the repo's own briefs
        # (which change every Monday) out of these pages.
        from src import campaign_brief_pages
        self._briefs_dir = campaign_brief_pages.BRIEFS_DIR
        campaign_brief_pages.BRIEFS_DIR = os.path.join(self.dir, "no-briefs")

    def tearDown(self):
        from src import campaign_brief_pages
        campaign_brief_pages.BRIEFS_DIR = self._briefs_dir
        shutil.rmtree(self.dir)

    def test_campaign_briefs_card(self):
        """The UK Home carries the RF4 campaign briefs card when there are briefs
        (Chris, 18 November 2026), and no card when there are none."""
        self.assertNotIn("/campaign-briefs.html\">All", self._page("2026-10-19"))
        from src import campaign_brief_pages
        d = campaign_brief_pages.BRIEFS_DIR
        os.makedirs(d)
        with open(os.path.join(d, "bill-x.md"), "w", encoding="utf-8") as handle:
            handle.write("# Campaigns Brief (DRAFT): Tell MPs: Test\n\n| Field | Value |\n|---|---|\n"
                         "| List | EN GB |\n| Date of Submission | 2026-11-16 |\n")
        page = self._page("2026-10-19")
        self.assertIn('data-sec="x-campaign-briefs"', page)
        self.assertIn("Tell MPs: Test", page)

    def _page(self, week, counts=None):
        path = home_page.build(self.dir, partner.redact(_edition(week)), counts or {"tracked": 456, "archive": 14}, "Mon 19 Oct 2026")
        with open(path, encoding="utf-8") as handle:
            return handle.read()

    def test_this_weeks_edition(self):
        page = self._page("2026-10-19")
        self.assertNotIn("{{", page)
        self.assertIn("Three big dates this week", page)
        self.assertIn("Week of Monday 19 October 2026", page)
        for title in ("This week · Mon 19 to Sun 25 October", "Further afield",
                      "What ministers were asked, and what they said", "Courts", "Early day motions",
                      "What changed since last Monday", "Statements and publications",
                      "Parliamentarians on our issues", "Bills we track, all legislatures"):
            self.assertIn(title, page, title)
        # Left off the home page since Christopher's markup, 19 October 2026.
        for gone in ("<h2>Recorded votes", "<h2>Amendments to watched", "<h2>Secondary legislation",
                     "<h2>Petitions", "<h2>Government publications", "<h2>Statements and announcements"):
            self.assertNotIn(gone, page, gone)
        order = lambda *hs: [page.index(h) for h in hs]
        # One section of two columns (25 October 2026): This week leads the left,
        # the calendar the right; Bills full width at the bottom. No big-date
        # cards: they repeated This week.
        a = order('<div class="grid">', "<h2>This week", 'class="card cal"', "<h2>Bills we track")
        self.assertNotIn('<div class="wk2">', page)
        self.assertEqual(a, sorted(a))
        self.assertNotIn("<h2>Big dates", page)
        self.assertNotIn("BIG DATE", page)
        # Columns balanced (proposal 3): parliamentarians on the left under the
        # written answers; statements above decisions; key questions folded in.
        cols = page.split('<div class="grid">', 1)[1].split('<div class="col">')
        left, right = cols[1], cols[2]
        self.assertEqual(re.findall(r"<h2>([^<]+?)\s*(?:<a|</h2>)", left)[:3],
                         ["This week · Mon 19 to Sun 25 October", "What ministers were asked, and what they said", "Parliamentarians on our issues"])
        side = [right.index(h) for h in ("<h2>Statements and publications", "<h2>Early day motions", "<h2>Courts")]
        # What changed sits under the calendar, at the head of the right column (25 October 2026).
        self.assertLess(right.index('class="card cal"'), right.index("<h2>What changed"))
        self.assertLess(right.index("<h2>What changed"), right.index("<h2>Statements and publications"))
        self.assertEqual(page.count("<h2>What changed"), 1)
        self.assertEqual(side, sorted(side))
        self.assertNotIn("<h2>Key questions", page)
        self.assertIn("Coverage notes", page)

    def test_further_afield_folds_under_this_week(self):
        """Option F1 (20 October 2026): one line, leading with the biggest
        upcoming item -- the key date itself, not the first item on its day."""
        page = self._page("2026-10-19")
        week = page.split('<div class="grid">', 1)[1].split('class="card cal"', 1)[0]
        self.assertIn('<details class="fa"><summary><b>Further afield</b><span>Next key date: <b>Tue 27 Oct</b>, '
                      'Courts and Tribunals Bill - second reading (Lords) · 9 items to Fri 4 Dec</span>', week)
        self.assertNotIn("<h2>Further afield", page)

    def test_important_dates_are_red_tiles(self):
        """Option M4: the day tile turns red; every day carries an id the
        calendar jumps to."""
        page = self._page("2026-10-19")
        for day in ("2026-10-19", "2026-10-22", "2026-10-27"):
            self.assertRegex(page, r'<div class="day" id="day-{0}"><span class="dt bigd">'.format(day))
        self.assertIn('<div class="day" id="day-2026-10-21"><span class="dt">', page)

    def test_written_answers_are_grouped_and_expanded(self):
        page = self._page("2026-10-19")
        # 8 replies; the 3 key questions with no answer in the edition are left off (23 October 2026)
        self.assertEqual(len(re.findall(r'class="qa(?: is-key)?"', page)), 8)
        self.assertIn("<b>Migration</b><span>4 questions</span>", page)
        self.assertIn("<b>Sex based rights</b><span>1 question · 1 key</span>", page)
        self.assertIn('<b>Suella Braverman</b> <span class="ptag" style="background:#1EB8D0;color:#2B2F33" title="Reform UK">Reform</span>Fareham and Waterlooville asked <b>Home Office</b>', page)
        self.assertIn("<span>Answered (one reply to all 6)</span>", page)
        self.assertIn("Surrogacy: Reform, Child Rearing: Surrogacy, Surrogacy", page)

    def test_question_topics_follow_the_breakfast_briefing_with_migration_last(self):
        page = self._page("2026-10-19")
        topics = re.findall(r'<details class="qg"[^>]*><summary><b>([^<]+)</b>', page)
        self.assertEqual(topics, ["Free speech, privacy and civil liberties", "Sex based rights",
                                  "Surrogacy embryology", "Migration"])
        self.assertIn('<details class="qg" open><summary><b>Free speech', page)   # the first group opens

    def test_calendar_sits_beside_this_week(self):
        page = self._page("2026-10-19")
        right = page.split('<div class="grid">', 1)[1].split('<div class="col">')[2]
        # Since 23 October 2026 every card carries its template id (Chris, the
        # UK dashboard as the template: src/home_template.py).
        self.assertTrue(right.lstrip().startswith('<div data-sec="calendar" class="card cal">'))   # heads the right column
        self.assertNotIn("cal-ev", page)                          # it marks days; it does not list them again
        self.assertIn("<b>October 2026</b>", page)
        self.assertIn("<b>December 2026</b>", page)            # the furthest date (Fri 4 Dec)
        self.assertEqual(page.count('class="cal-m"'), 3)
        # Big dates are red days; other business is a dot; quiet days are not buttons.
        for day in ("2026-10-19", "2026-10-22", "2026-10-27"):
            self.assertIn('class="cal-d hot" data-date="{0}"'.format(day), page)
        self.assertIn('class="cal-d has" data-date="2026-10-21"', page)
        self.assertIn('<span class="cal-d" data-date="2026-10-20">20</span>', page)
        self.assertIn('<a href="/tracker/#calendar">Full calendar →</a>', page)

    def test_calendar_events_merge_big_dates_with_table_rows(self):
        doc = home_page.parse(partner.redact(_edition("2026-10-19")))
        evs = home_page.calendar_events(doc, home_page.edition_day(doc["date"]))
        days = [ev["date"].isoformat() for ev in evs]
        self.assertEqual(days, sorted(days))
        self.assertEqual(sum(ev["big"] for ev in evs), 3)        # one row per big date, not two
        ofcom = next(ev for ev in evs if ev["where"] == "OFCOM")
        self.assertTrue(ofcom["title"].startswith("Call for Evidence"))   # the linked thing, not "Ofcom"
        self.assertTrue(ofcom["url"].startswith("https://"))
        self.assertFalse(any(ev["title"].lower().startswith("all week") for ev in evs))

    def test_key_questions_without_an_answer_are_left_off(self):
        """Only questions with an answer show on the home (Christopher, 23
        October 2026): a key question the grouped answers carry is badged;
        one they do not (no answer text) is not drawn at all."""
        page = self._page("2026-10-19")
        groups = re.findall(r'<details class="qg"[^>]*><summary><b>([^<]+)</b><span>([^<]+)</span>', page)
        self.assertEqual(groups, [
            ("Free speech, privacy and civil liberties", "2 questions · 2 key"),
            ("Sex based rights", "1 question · 1 key"),
            ("Surrogacy embryology", "6 questions"), ("Migration", "4 questions")])
        self.assertEqual(page.count('<span class="key">KEY</span>'), 3)
        self.assertNotIn("Euthanasia</a>", page)
        self.assertNotIn("Gender Dysphoria", page)
        free = page[page.index("<b>Free speech, privacy"):page.index("<b>Sex based rights")]
        self.assertEqual(free.count("Anti-Muslim Hostility</a>"), 1)
        self.assertEqual(free.count('class="qa is-key"'), 2)
        self.assertNotIn("<h2>Key questions", page)

    def test_bill_stage_tracks(self):
        st = lambda *a: "".join({"done": "#", "now": "@", "": "."}[x] for _, x in home_page.stage_track(*a))
        self.assertEqual(st("Immigration and Asylum Bill", "Westminster", "Commons, Committee stage"), "##@.......")
        self.assertEqual(st("Health Bill", "Westminster", "Lords, Committee stage"), "#######@..")
        # A Lords bill ([HL]) starts in the Lords.
        self.assertEqual(st("Complications from Abortions (Annual Report) Bill [HL]", "Westminster", "Lords, 2nd reading"), "#@........")
        self.assertEqual([h for h, _ in home_page.stage_track("X [HL]", "Westminster", "Lords, 2nd reading")][:6],
                         ["l", "l", "l", "l", "l", "c"])
        self.assertEqual(st("Assisted Dying (Scotland) Bill", "Holyrood", "Stage 3, 17 Mar 2026"), "##@")
        self.assertEqual(st("Conversion Practices Bill", "NI Assembly", "Committee"), "#@...")
        self.assertEqual(st("Bill", "NI Assembly", "Further Consideration Stage"), "###@.")
        self.assertIsNone(home_page.stage_track("Bill", "Westminster", "Royal Assent"))
        self.assertIsNone(home_page.stage_track("Bill", "Westminster", "Ping-pong"))

    def test_bills_card_tracks_and_only_movement_badged(self):
        page = self._page("2026-10-19")
        bills = page[page.index("<h2>Bills we track"):]
        self.assertGreaterEqual(bills.count('class="trk"'), 10)
        self.assertNotIn(">no change<", bills)
        self.assertIn('<span class="mv new">NEW</span>', bills)
        self.assertNotIn(">none set<", bills)

    def test_tables_turn_into_cards_on_a_phone(self):
        page = self._page("2026-10-19")
        self.assertIn('<table class="bills cardable">', page)
        self.assertIn('<td data-l="What was decided">', page)          # the Courts table
        self.assertIn("@media (max-width: 600px)", page)
        self.assertIn("table.cardable td[data-l]", page)

    def test_no_calendar_without_dates(self):
        self.assertEqual(home_page._calendar({"sections": []}, None), "")

    def test_what_changed_and_the_merged_card_from_the_edition_alone(self):
        page = self._page("2026-10-19")
        changed = page[page.index("<h2>What changed"):page.index("<h2>Statements and publications")]
        self.assertEqual(changed.count('class="chg new"'), 2)       # Courts and Tribunals, Health
        self.assertEqual(changed.count('class="chg up"'), 3)        # three bills moved
        self.assertIn("now at <b>Commons, Report stage</b>", changed)
        merged = page[page.index("<h2>Statements and publications"):page.index("<h2>Early day motions")]
        self.assertEqual(merged.count('class="sp"'), 8)            # 5 publications + 3 statements as written
        # Statements first, then publications: two open, the rest behind one tap (proposal 6).
        self.assertLess(merged.index("Statements to Parliament"), merged.index("Government and NHS, on our issues"))
        self.assertIn("<summary>3 more publications</summary>", merged)
        self.assertNotIn('class="spf"', merged)
        self.assertIn('<span class="src src-nhs">NHS England</span>', merged)
        self.assertIn('<span class="src src-gov">GOV.UK</span>', merged)

    def test_parliamentarians_top_five_with_photos(self):
        doc = home_page.parse(_edition("2026-10-19"))
        page = home_page.render(doc, extra={"members": {"Lord Blencathra": 497, "Chris Philp": 4503}})
        people = page[page.index("<h2>Parliamentarians"):]
        self.assertEqual(people.count('class="pp-row"'), 5)
        names = re.findall(r'<div class="pp-b"><a href="[^"]*">([^<]+)</a>', people)
        self.assertEqual(names, ["Lord Blencathra", "Aphra Brandreth", "Chris Philp", "Blake Stephenson",
                                 "Markus Campbell-Savours"])            # strongest first, and the one voice against us
        self.assertIn("/api/Members/497/Thumbnail", people)
        self.assertIn('<span class="av with">AB</span>', people)    # no id: initials
        self.assertIn("All 19 who spoke this week", people)

    def test_the_store_adds_houses_and_petition_movement(self):
        import sqlite3
        db = os.path.join(self.dir, "store.db")
        conn = sqlite3.connect(db)
        conn.executescript("""
            CREATE TABLE items (title, url, event_date, why_it_matters, issue_areas, item_type, tier);
            CREATE TABLE petition_snapshots (petition_id, captured_at, signatures);
            CREATE TABLE members (id, name);
        """)
        why = ("A ministerial statement on how stillborn babies were historically buried and cremated. It touches "
               "the dignity owed to unborn and newborn life, a pro-life concern worth a digest line.")
        conn.executemany("INSERT INTO items VALUES (?,?,?,?,?,?,?)", [
            ("WMS (Lords): Historical Stillbirth Burials and Cremations", None, "2026-10-14", why, "[1]", "statement", 2),
            ("WMS (Commons): Historical Stillbirth Burials and Cremations", None, "2026-10-13", why, "[1]", "statement", 2),
            ("WMS (Commons): Not in the edition", None, "2026-10-13", "Something else.", "[1]", "statement", 2)])
        conn.executemany("INSERT INTO petition_snapshots VALUES (?,?,?)",
                         [(781598, "2026-10-11", 40300), (781598, "2026-10-18", 43514)])
        conn.execute("INSERT INTO members VALUES (5241, 'Aphra Brandreth')")
        conn.commit()
        conn.close()
        path = home_page.build(self.dir, _edition("2026-10-19"), db=db)
        with open(path, encoding="utf-8") as handle:
            page = handle.read()
        self.assertIn("Written statement, Commons 13 Oct and Lords 14 Oct", page)
        self.assertNotIn("Not in the edition", page)
        self.assertIn('<span class="chg up">+3,214</span>', page)
        self.assertIn("/api/Members/5241/Thumbnail", page)
        self.assertEqual(home_page.enrich(os.path.join(self.dir, "missing.db"), {})["statements"], [])

    def test_sidebar_tools_and_countries(self):
        page = self._page("2026-10-19")
        # /uk-votes.html replaced /mp-votes.html (23 October 2026: Chris, "Remove the partner vote trackers").
        for href in ("/politicians.html", "/5ca.html", "/petitions.html",
                     "/questions.html", "/tracker/#calendar"):
            self.assertIn('href="{0}"'.format(href), page)
        # Christopher, 19 October 2026: no editions, no Slack, and the UK
        # edition is Westminster and the devolved legislatures only.
        for gone in ('href="/edition.html"', 'href="/archive/"', 'href="/bill-timelines.html"',
                     'href="/votes-countries.html"', "Slack", "Edition 10"):
            self.assertNotIn(gone, page, gone)
        self.assertIn("United Kingdom", page)
        self.assertIn('class="st live">LIVE', page)
        self.assertIn("Germany", page)
        self.assertIn('class="st plan">PLANNED', page)
        self.assertNotIn(">456<", page)                              # the tracked count went with Everything we track (25 Oct 2026)
        self.assertIn('href="/site-index.html"', page)

    def test_an_older_edition_and_unknown_sections_still_render(self):
        page = self._page("2026-10-12")
        self.assertIn("Top lines", page)
        self.assertIn("Scotland, Wales and Northern Ireland", page)      # no card of its own: shown as written
        self.assertIn("This week in Parliament", page)                   # no big dates in that format

    def test_escaped_and_no_em_dashes(self):
        md = _edition("2026-10-19").replace("## Petitions", "## Odd <script>alert(1)</script> section\n\n- x\n\n## Petitions", 1)
        path = home_page.build(self.dir, md)
        with open(path, encoding="utf-8") as handle:
            page = handle.read()
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertNotIn("—", page)


class SiteSearch(unittest.TestCase):
    """Christopher, 20 October 2026: "get that search working so we can
    search questions, Bills, MPs, etc." """

    def test_the_index(self):
        import sqlite3
        from src import site_search
        tmp = tempfile.mkdtemp()
        os.makedirs(os.path.join(tmp, "tracker"))
        items = {"items": [{"id": "pq-1", "type": "pq", "title": "PQ 123 (Commons): Hospices, answered 2026-10-12",
                            "where": "Commons, asked by A Member", "stage": "Answered 2026-10-12", "areas": ["Assisted dying"]},
                           {"id": "bill-9", "type": "bill", "title": "Courts and Tribunals Bill", "where": "Lords", "stage": "2nd reading", "areas": []}]}
        with open(os.path.join(tmp, "tracker", "index.html"), "w", encoding="utf-8") as handle:
            handle.write("<script>\nconst DATA = " + json.dumps(items) + ";\n</script>")
        with open(os.path.join(tmp, "issue-abortion.html"), "w", encoding="utf-8") as handle:
            handle.write("<title>Abortion - issue page</title>")
        db = os.path.join(tmp, "store.db")
        conn = sqlite3.connect(db)
        conn.execute("CREATE TABLE members (id, name, party, seat, current_mp, current_peer, list_as)")
        conn.executemany("INSERT INTO members VALUES (?,?,?,?,?,?,?)", [
            (4504, "Wes Streeting", "Labour", "Ilford North", 1, 0, "Streeting, Wes"),
            (497, "Lord Blencathra", "Conservative", "Life peer", 0, 1, "Blencathra, L."),
            (1, "Former Member", "Labour", "Nowhere", 0, 0, "Member, Former")])
        conn.commit()
        conn.close()
        rows = json.load(open(site_search.write(tmp, db), encoding="utf-8"))
        by = {r["t"]: r for r in rows}
        # Westminster's page on the shared template, by name (23 October 2026: Chris, "Remove the partner vote trackers").
        # Their Politician Profile since 23 October 2026 (src/politicians.py).
        self.assertTrue(by["Wes Streeting"]["u"].startswith("/politicians/mps/"))
        self.assertEqual(by["Lord Blencathra"]["u"], "/politicians/peers/497.html")
        self.assertEqual(by["Lord Blencathra"]["k"], "Peer")
        self.assertNotIn("Former Member", by)                                    # sitting members only
        self.assertEqual(by["PQ 123 (Commons): Hospices"]["u"], "/tracker/#item/pq-1")
        self.assertEqual(by["PQ 123 (Commons): Hospices"]["x"], "Assisted dying")  # found by its issue
        self.assertEqual(by["Courts and Tribunals Bill"]["k"], "Bill")
        self.assertNotIn("Abortion", by)                                         # issue pages removed 23 Oct 2026
        shutil.rmtree(tmp)

    def test_the_box_searches_in_place(self):
        page = home_page.render(home_page.parse(_edition("2026-10-19")))
        self.assertIn('<input id="sq" type="search"', page)
        self.assertIn("fetch('/search.json')", page)
        self.assertNotIn('<a class="search" href="/tracker/#tracker/all">', page)

    def test_decisions_off_and_edms_and_courts_on_the_right(self):
        page = home_page.render(home_page.parse(_edition("2026-10-19")))
        self.assertNotIn("<h2>Decisions needed", page)
        self.assertNotIn('<div class="decide">', page)
        right = page.split('<div class="grid">', 1)[1].split('<div class="col">')[2]
        heads = re.findall(r"<h2>([^<]+?)\s*(?:<a|</h2>)", right)
        self.assertLess(heads.index("Statements and publications"), heads.index("Early day motions"))
        self.assertLess(heads.index("Early day motions"), heads.index("Courts"))


class HomeOfTheSite(unittest.TestCase):
    def test_the_dashboard_is_the_home_page_when_built(self):
        tmp = tempfile.mkdtemp()
        os.makedirs(os.path.join(tmp, "tracker"))
        with open(os.path.join(tmp, "tracker", "index.html"), "w") as handle:
            handle.write("tracker")
        home_page.build(tmp, _edition("2026-10-19"))
        partner.build_site(tmp, "2026-10-19", partner.redact(_edition("2026-10-19")), ["2026-10-19", "2026-10-12"])
        with open(os.path.join(tmp, "index.html"), encoding="utf-8") as a, \
                open(os.path.join(tmp, "home.html"), encoding="utf-8") as b:
            self.assertEqual(a.read(), b.read())
        with open(os.path.join(tmp, "archive", "index.html"), encoding="utf-8") as handle:
            archive = handle.read()
        self.assertIn('href="/archive/2026-10-12.html"', archive)
        shutil.rmtree(tmp)

    def test_the_tracker_shares_the_sidebar(self):
        from src import tracker_app
        page = tracker_app.render([], [], {"built": "2026-10-19", "since": None, "areas": [], "countries": []})
        self.assertNotIn("<!--SIDEHEAD-->", page)
        self.assertIn("CitizenGO staff edition", page)
        self.assertIn("United Kingdom", page)


if __name__ == "__main__":
    unittest.main()


class CountryHomesLikeTheUK(unittest.TestCase):
    """Christopher, 21 October 2026: "make it so each country loads like the
    UK homepage but with its own data"."""

    def test_an_empty_window_folds_as_no_rows(self):
        sec = {"tables": [], "items": [], "paras": ["*Nothing on our issues in the published agendas yet.*"]}
        self.assertEqual(home_page._rows(sec), [])
        self.assertIsNone(home_page._rows({"tables": [], "items": [], "paras": ["Some prose."]}))

    def test_a_country_home_shows_only_the_uk_cards(self):
        md = ("# Monitor\n\n## This week · Mon 19 to Sun 25 October\n\n| When | Where | What | Issue |\n|---|---|---|---|\n"
              "| Wed 21 Oct | DÁIL | A Bill | abortion |\n\n## Further afield · Mon 26 October to 20 December\n\n"
              "*Nothing on our issues in the published agendas yet.*\n\n## Top lines\n\n- A line\n\n## Divisions\n\n- A vote\n")
        doc = home_page.parse(md)
        uk = home_page.render(doc, extra={"changed": []})
        country = home_page.render(home_page.parse(md), extra={"changed": [], "uk_layout": True})
        self.assertIn("Divisions", uk)
        self.assertNotIn("<h2>Divisions", country)
        self.assertNotIn("<h2>Top lines", country)
        self.assertIn('class="fa fa-none"', country)            # empty Further afield folded as one line

    def test_what_changed_falls_back_to_dated_items(self):
        from src import country_home
        items = [{"type": "vote", "title": "A vote", "date": "2026-10-19", "url": "https://x/1"},
                 {"type": "bill", "title": "Old bill", "date": "2026-08-01"}]
        rows, since = country_home.dated_rows(items, datetime.date(2026, 10, 21))
        self.assertEqual(len(rows), 1)
        self.assertIn("VOTE", rows[0])
        self.assertEqual(since, "2026-10-14")
