"""Canada's same-day debate read (22 October 2026, branch ca-live): the
Senate's unrevised Journals of the day, or its Debates once out, through
src/ca_live.py into src/country_live.py's feed. No network: a fake client
answers with small pages in the Senate's own markup."""

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import ca_live  # noqa: E402
from src import country_live as cl  # noqa: E402
from src.http import FetchError  # noqa: E402

QUIET = lambda *a, **k: None  # noqa: E731
DAY = "2026-06-04"
P = '<p style="margin-top:3mm;" >{0}</p>'

JOURNAL = "\n".join([
    "<html><head><title>Journals</title></head><body><h1>Journals of the Senate</h1>",
    "<h3 >PRAYERS</h3>",
    '<h2 style="text-transform:uppercase;" >Senators’ Statements</h2>',
    P.format("Some Honourable Senators made statements."),
    '<h3 >Presenting or Tabling Reports from Committees</h3>',
    P.format("The Honourable Senator Arnot presented the committee’s ninth report (Bill S-6)."),
    P.format("The Honourable Senator Clement moved, seconded by the Honourable Senator Coyle, that "
             "the bill be placed on the Orders of the Day for third reading at the next sitting."),
    '<h2 style="text-transform:uppercase;" >Orders of the Day</h2>',
    '<h3 >Bills – Third Reading</h3>',
    P.format("Third reading of Bill C-9, An Act to amend the Criminal Code (hate propaganda, hate "
             "crime and access to religious or cultural places)."),
    P.format("The Honourable Senator Wells (<i>Alberta</i>) moved, seconded by the Honourable "
             "Senator White, that the bill be read for the third time."),
    P.format("After debate,"),
    P.format("In amendment, the Honourable Senator Bernard moved, seconded by the Honourable "
             "Senator Sorensen:"),
    '<center ><span class="lineBelowMinor">o o o</span></center>',
    P.format("The Senate resumed debate on the motion of the Honourable Senator Wells (<i>Alberta"
             "</i>), seconded by the Honourable Senator White, for the third reading of Bill C-9, "
             "An Act to amend the Criminal Code (hate propaganda, hate crime and access to "
             "religious or cultural places), as amended."),
    P.format("After debate,"),
    P.format("The Honourable Senator Martin moved, seconded by the Honourable Senator Batters, "
             "that further debate on the motion be adjourned until the next sitting."),
    '<h3 >Bills – Second Reading</h3>',
    P.format("Order No. 1 was called and postponed until the next sitting."),
    '<center ><span class="lineBelowMinor">o o o</span></center>',
    P.format("Resuming debate on the motion of the Honourable Senator Dhillon, seconded by the "
             "Honourable Senator Varone, for the second reading of Bill C-22, An Act respecting "
             "lawful access."),
    P.format("After debate,"),
    '<h2 style="text-transform:uppercase;" >Documents deposited with the Clerk</h2>',
    P.format("Report on abortion services, tabled.—Sessional Paper No. 1/45-1."),
    '<div id="backtotop"></div></body></html>'])

JINDEX = ('<a href="/en/content/sen/chamber/451/journals/079jr_2026-06-04-e">latest</a>'
          '<a href="/en\\content\\sen\\chamber\\451\\journals\\078jr_2026-06-03-e">3</a>'
          '<a href="/en\\content\\sen\\chamber\\441\\journals\\010jr_2022-01-01-e">old</a>')
JURL = ca_live.BASE + "/en/content/sen/chamber/451/journals/079jr_2026-06-04-e"
DINDEX = '<a href="/en\\content\\sen\\chamber\\451\\debates\\078db_2026-06-03-e">3</a>'


class FakeClient:
    def __init__(self, pages):
        self.pages, self.asked = pages, []

    def get_text(self, url, feed, slug, **k):
        self.asked.append(url)
        if url in self.pages:
            return self.pages[url]
        raise FetchError(url, feed, slug, 1, Exception("HTTP Error 404: Not Found"))


def pages(**extra):
    out = {ca_live.JOURNALS_INDEX.format("45-1"): JINDEX,
           ca_live.DEBATES_INDEX.format("45-1"): DINDEX, JURL: JOURNAL}
    out.update(extra)
    return out


class JournalTests(unittest.TestCase):
    def test_links_come_from_the_index_this_session_only(self):
        got = ca_live.journal_links(JINDEX)
        self.assertEqual(sorted(got), ["2026-06-03", "2026-06-04"])
        self.assertEqual(got["2026-06-04"], JURL)

    def test_items_movers_and_procedure(self):
        items = ca_live.parse_journal(JOURNAL)
        taken = [(i["bill"], i["movers"], i["debated"]) for i in items if ca_live.taken(i)]
        self.assertEqual(taken, [
            ("C-9", [("Wells", "Alberta"), ("Bernard", None)], True),
            # The adjourner is procedure, not a speaker.
            ("C-9", [], True),
            ("C-22", [], True)])
        # Placing S-6 on the Orders is procedure; a postponed order is not taken;
        # documents deposited are outside the day's business.
        self.assertFalse(any(i["bill"] == "S-6" and ca_live.taken(i) for i in items))
        self.assertFalse(any("abortion" in i["text"] for i in items))

    def test_not_a_journal_is_an_error(self):
        with self.assertRaises(ValueError):
            ca_live.parse_journal("<html><title></title></html>")


class ReadTests(unittest.TestCase):
    def test_day_read_from_the_journals(self):
        client = FakeClient(pages())
        speeches, docs, gaps = cl.read_day("ca", DAY, client, store=None, log=QUIET)
        self.assertEqual((docs, gaps), (1, []))
        rows = cl.debates(speeches)
        self.assertEqual([d["debate_id"] for d in rows], ["senate-journals/2026-06-04/C-9"])
        d = rows[0]
        self.assertEqual(d["chamber"], "Senate")
        self.assertEqual(d["speakers"], ["Senator Wells (Alberta)", "Senator Bernard"])
        self.assertIn(7, d["areas"])               # hate crime, from the bill's own title
        self.assertEqual(d["url"], JURL)

    def test_debates_preferred_when_out(self):
        sd = ca_live.senate_debates()
        url = ca_live.BASE + "/en/content/sen/chamber/451/debates/079db_2026-06-04-e"
        speech = ("Honourable senators, this bill would criminalise the quoting of religious texts "
                  "and chill free speech and freedom of religion. ") * 3
        sitting = ("<html><head><title>Debates</title></head><body><h2>THE SENATE</h2>"
                   "<h2>Criminal Code</h2><h3>Bill to Amend—Third Reading</h3>"
                   "<p>On the Order: third reading of Bill C-9.</p>"
                   "<p><b>Hon. Kristopher Wells:</b> {0}</p>"
                   "<p><b>Hon. Yonah Martin:</b> {0}</p>"
                   "<div id=\"backtotop\"></div></body></html>").format(speech)
        dindex = DINDEX + '<a href="/en\\content\\sen\\chamber\\451\\debates\\079db_2026-06-04-e">4</a>'
        self.assertIn(DAY, {s["date"] for s in sd.parse_index(dindex, "45-1")})
        client = FakeClient(pages(**{ca_live.DEBATES_INDEX.format("45-1"): dindex, url: sitting}))
        speeches, docs, gaps = cl.read_day("ca", DAY, client, store=None, log=QUIET)
        self.assertEqual(docs, 1)
        self.assertNotIn(JURL, client.asked)       # the Journals are not needed
        self.assertEqual({r["source"] for r in speeches}, {"debates"})
        self.assertEqual(sorted({r["speaker"] for r in speeches}),
                         ["Hon. Kristopher Wells", "Hon. Yonah Martin"])

    def test_no_sitting_is_nothing_published_not_a_gap(self):
        client = FakeClient(pages())
        speeches, docs, gaps = cl.read_day("ca", "2026-06-05", client, store=None, log=QUIET)
        self.assertEqual((speeches, docs, gaps), ([], 0, []))

    def test_an_unreadable_index_is_a_gap(self):
        client = FakeClient({})
        speeches, docs, gaps = cl.read_day("ca", DAY, client, store=None, log=QUIET)
        self.assertEqual(docs, 0)
        self.assertEqual(len(gaps), 2)

    def test_feed_has_no_names(self):
        read = cl.day_read("ca", DAY, FakeClient(pages()), store=None, key=2, log=QUIET)
        self.assertIn("KEY DEBATE: ca | Senate | Bill C-9", read["text"])
        with tempfile.TemporaryDirectory() as tmp:
            path = cl.write_feed(cl.feed_record("ca", DAY, read, key=2), tmp)
            with open(path, encoding="utf-8") as fh:
                rec = json.load(fh)
        self.assertFalse(rec["live"])
        self.assertEqual(rec["key"]["speakers"], 2)
        self.assertNotIn("Wells", json.dumps(rec))


class DayTests(unittest.TestCase):
    def test_canada_reads_the_previous_weekday(self):
        self.assertEqual(cl.read_date("ca", "2026-10-22"), "2026-10-21")
        self.assertEqual(cl.read_date("ca", "2026-10-26"), "2026-10-23")   # Monday -> Friday
        self.assertEqual(cl.read_date("ca", "2026-10-22", explicit=True), "2026-10-22")
        self.assertEqual(cl.read_date("fr", "2026-10-22"), "2026-10-22")

    def test_qualifies_on_the_senate_without_a_live_read(self):
        self.assertIn("ca", cl.QUALIFYING)
        self.assertNotIn("ca", cl.NOT_QUALIFYING)
        self.assertFalse(cl.QUALIFYING["ca"]["live"])
        self.assertNotIn("ca", cl.LIVE_READ)
        self.assertEqual(cl.OWN_READERS["ca"], "src.ca_live")

    def test_cli_reads_canada_for_yesterday(self):
        spec = __import__("importlib").util.spec_from_file_location(
            "cdt", os.path.join(ROOT, "tools", "country_debate_today.py"))
        mod = __import__("importlib").util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        seen = []
        real = cl.day_read
        try:
            cl.day_read = lambda cc, date, *a, **k: seen.append((cc, date)) or {
                "text": "x", "rows": [], "points": None, "docs": 0, "gaps": [], "published": False}
            cl.today_local = (lambda: "2026-10-22")
            with contextlib.redirect_stdout(io.StringIO()):
                mod.main(["ca", "fr"])
        finally:
            cl.day_read = real
            cl.today_local = lambda: __import__("datetime").date.today().isoformat()
        self.assertEqual(seen, [("ca", "2026-10-21"), ("fr", "2026-10-22")])


if __name__ == "__main__":
    unittest.main()
