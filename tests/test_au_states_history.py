"""The states' history read (tools/au_states.py --since, 23 November 2026):
the window's start moves back, the per-run caps lift, the ACT asks each
Assembly's year pages, Tasmania every year's sitting days, South Australia
every Parliament's sessions, and the history plan carries a period per state."""

import io
import os
import sys
import unittest
import urllib.error
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import au_states as S  # noqa: E402
from src import db, drain  # noqa: E402
from src.http import FetchError  # noqa: E402

TODAY = "2026-11-23"


def store():
    return db.init_db(db.connect(":memory:"))


class Client:
    """Answers 404 for anything not given; records every request."""

    def __init__(self, get=None, post=None):
        self.get, self.post, self.asked = dict(get or {}), dict(post or {}), []

    def get_text(self, url, feed, slug, *a, **kw):
        self.asked.append(url)
        if url not in self.get:
            raise FetchError(url, S.FEED, slug, 1, urllib.error.HTTPError(url, 404, "Not Found", {}, None))
        return self.get[url]

    def get_bytes(self, url, feed, slug, *a, **kw):
        return self.get_text(url, feed, slug).encode("utf-8")

    def post_json(self, url, body, feed, slug, *a, **kw):
        import json
        b = json.loads(body)
        key = (b["folderRelativeUrl"], b["sortFiles"])
        self.asked.append(key)
        return self.post.get(key, {"folders": [], "files": []})


class History(unittest.TestCase):
    def setUp(self):
        self._was = S.HISTORY_SINCE

    def tearDown(self):
        S.HISTORY_SINCE = self._was

    def test_since_and_caps_are_the_windows_outside_a_history_read(self):
        S.HISTORY_SINCE = None
        self.assertEqual(S._since(TODAY), S._window_start(TODAY))
        self.assertEqual(S._since(TODAY, S.TAS_WINDOW_DAYS), S._window_start(TODAY, S.TAS_WINDOW_DAYS))
        self.assertEqual(S._cap(4), 4)
        S.HISTORY_SINCE = "2010-01-01"
        self.assertEqual(S._since(TODAY), "2010-01-01")
        self.assertEqual(S._since(TODAY, S.TAS_WINDOW_DAYS), "2010-01-01")
        self.assertGreater(S._cap(4), 1000)

    def test_the_act_asks_every_assembly_of_each_year(self):
        S.HISTORY_SINCE = "2019-01-01"
        client = Client()
        with redirect_stdout(io.StringIO()):
            S.pull_act_votes(store(), client, TODAY, S.load_taxonomy(None), drain.Budget(60))
        want = {S.ACT_HANSARD.format(assembly=a, year=y) for a, y in (
            ("11th-assembly", 2026), ("11th-assembly", 2024), ("10th-assembly", 2024),
            ("10th-assembly", 2020), ("9th-assembly", 2020), ("9th-assembly", 2019))}
        self.assertTrue(want <= set(client.asked), want - set(client.asked))
        self.assertNotIn(S.ACT_HANSARD.format(assembly="8th-assembly", year=2016), client.asked)

    def test_the_weekly_act_read_asks_only_the_current_assembly(self):
        S.HISTORY_SINCE = None
        client = Client()
        with redirect_stdout(io.StringIO()):
            S.pull_act_votes(store(), client, TODAY, S.load_taxonomy(None), drain.Budget(60))
        self.assertTrue(client.asked)
        self.assertTrue(all("/11th-assembly/" in u for u in client.asked), client.asked)

    def test_act_lists_read_every_years_file_names(self):
        page = S.ACT_HANSARD.format(assembly="10th-assembly", year=2022)
        self.assertEqual(S.parse_act_list('<a href="../2022/PDF/20220208.pdf">8 Feb</a>', page),
                         [("2022-02-08", "https://www.hansard.act.gov.au/hansard/10th-assembly/2022/PDF/20220208.pdf")])
        base = "https://www.hansard.act.gov.au/hansard/11th-assembly/2026/PDF/"
        page = S.ACT_HANSARD.format(assembly="11th-assembly", year=2026)
        text = ('<a href="{0}tP260225.pdf">p</a><a href="{0}tP260203.pdf">p</a>'
                '<a href="{0}P260203.pdf">f</a>').format(base)
        self.assertEqual(S.parse_act_list(text, page),
                         [("2026-02-25", base + "tP260225.pdf"), ("2026-02-03", base + "P260203.pdf")])

    def test_a_past_act_year_that_lists_nothing_is_a_gap(self):
        S.HISTORY_SINCE = "2025-01-01"
        page = S.ACT_HANSARD.format(assembly="11th-assembly", year=2025)
        client = Client(get={page: "<html>redesigned</html>"})
        conn = store()
        with redirect_stdout(io.StringIO()):
            read, ndiv, ours, gaps = S.pull_act_votes(conn, client, TODAY, S.load_taxonomy(None),
                                                      drain.Budget(60))
        self.assertEqual(gaps, 1)

    def test_tasmania_asks_every_years_sitting_days(self):
        S.HISTORY_SINCE = "2021-01-01"
        client = Client()
        with redirect_stdout(io.StringIO()):
            S.pull_tas_votes(store(), client, TODAY, S.load_taxonomy(None), drain.Budget(60))
        self.assertEqual([u for u in client.asked if "sittingdays" in u],
                         [S.TAS_SITTINGS.format(year=y) for y in range(2021, 2027)])

    def test_south_australia_lists_every_parliament_back_to_the_start(self):
        S.HISTORY_SINCE = "2019-01-01"
        f = lambda name: {"folderName": name, "serverRelativeUrl": "/" + name.replace(" ", "")}  # noqa: E731
        day = lambda d, i: {"fileName": "Votes and Proceedings {0}.pdf".format(d), "id": i,  # noqa: E731
                            "fileExtension": ".pdf"}
        post = {("", "desc"): {"folders": [f("Parliament 54 (2018-2022)"), f("Parliament 55 (2022-2026)"),
                                           f("Parliament 53 (2014-2018)")], "files": []},
                ("/Parliament55(2022-2026)", "desc"): {"folders": [f("Session 1 (2022-)")], "files": []},
                ("/Session1(2022-)", "desc"): {"folders": [], "files": [day("3 May 2022", "a")]},
                ("/Parliament54(2018-2022)", "desc"): {"folders": [f("Session 1 (2018-)")], "files": []},
                ("/Session1(2018-)", "desc"): {"folders": [], "files": [day("1 May 2018", "b")]}}
        client = Client(post=post)
        root = S._sa_library(client, "7", "", "x")
        listings, truncated = S.sa_history_listings(client, "7", root, S.HISTORY_SINCE)
        self.assertFalse(truncated)
        self.assertEqual([x["files"][0]["id"] for x in listings], ["a", "b"])
        # Parliament 54 reaches back past 2019, so 53 is never asked.
        self.assertNotIn(("/Parliament53(2014-2018)", "desc"), client.asked)

    def test_a_library_reply_that_is_not_json_is_a_fetch_error(self):
        class Empty(Client):
            def post_json(self, *a, **kw):
                import json
                return json.loads("")
        with self.assertRaises(FetchError):
            S._sa_library(Empty(), "7", "", "x")

    def test_sa_folders_are_highest_first(self):
        listing = {"folders": [{"folderName": "Parliament 54", "serverRelativeUrl": "/54"},
                               {"folderName": "Parliament 56 (2026-)", "serverRelativeUrl": "/56"},
                               {"folderName": "Other", "serverRelativeUrl": "/x"}]}
        self.assertEqual(S.sa_folders(listing, "Parliament"), [(56, "/56"), (54, "/54")])
        self.assertEqual(S.sa_latest_folder(listing, "Parliament"), "/56")

    def test_the_history_plan_has_a_period_per_state(self):
        from src import history_plans as hp
        plan = next(p for p in hp.VOTES if p.cc == "au" and p.kind == "votes")
        names = {p.label: p for p in plan.periods}
        for st in ("vic", "sa", "tas", "act", "qld"):
            per = names["{0}-since-2010".format(st)]
            self.assertIn("{0}-votes".format(st), per.argv)
            self.assertIn("--since", per.argv)
            self.assertEqual(per.argv[per.argv.index("--since") + 1], "2010-01-01")


class OldWord(unittest.TestCase):
    """Victoria's 2010-2015 records are binary Word .doc (OLE), read with
    macOS textutil on the Mini; elsewhere they are a gap, not a crash. The
    text below is textutil's output for two real Minutes (Council, 14 October
    2014 and 18 August 2015), cut to fewer names."""

    MINUTES_2014 = ("13\tCASINO AND GAMBLING LEGISLATION AMENDMENT BILL 2014 \u2014 Debate resumed on the "
                    "question, That the Bill be now read a second time.\n"
                    "\tQuestion \u2014 put.\n"
                    "\tThe Council divided \u2014 The President in the Chair.\n"
                    "AYES, 5\tNOES, 2\n"
                    "Mr Atkinson\nMr\u00a0 Drum\nMs Lewis (Teller)\nMrs Peulich\u2028Ms Pulford\n"
                    "Mr Barber (Teller)\nMs Pennicuik\n\n"
                    "\tQuestion agreed to.\n\tBill read a second time.\n")
    MINUTES_2015 = ("\tQuestion \u2014 That the amendments moved by Mr\u00a0Ondarchie be agreed to \u2014 put.\n"
                    "\tThe Council divided \u2014 The President in the Chair.\n"
                    "AYES, 3\n"
                    "Mr Atkinson; Mr Ramsay; Ms Springle.\n"
                    "(Tellers: Mr Ramsay and Ms Springle)\n"
                    "\fNOES, 2\n"
                    "Mr\u00a0Mulino; Ms\u00a0Shing.\n"
                    "(Tellers: Mr Mulino and Ms Shing)\n"
                    "\tQuestion agreed to.\n")

    def textutil(self, text):
        import stat
        import tempfile
        d = tempfile.mkdtemp()
        with open(os.path.join(d, "out.txt"), "w", encoding="utf-8") as f:
            f.write(text)
        tool = os.path.join(d, "textutil")
        with open(tool, "w") as f:
            f.write("#!/bin/sh\ncat '{0}'\n".format(os.path.join(d, "out.txt")))
        os.chmod(tool, os.stat(tool).st_mode | stat.S_IEXEC)
        return tool

    def read(self, text):
        from src import au_states_votes as V
        return V.parse_vic(V.vic_paragraphs(V.OLE_MAGIC + b"rest", textutil=self.textutil(text)))

    def test_2014_two_column_table_splits_by_the_counts(self):
        d = self.read(self.MINUTES_2014)[0]
        self.assertEqual((d["ayes"], d["noes"]), (5, 2))
        self.assertEqual(d["votes"], [("Mr Atkinson", "aye", False), ("Mr Drum", "aye", False),
                                      ("Ms Lewis", "aye", True), ("Mrs Peulich", "aye", False),
                                      ("Ms Pulford", "aye", False), ("Mr Barber", "no", True),
                                      ("Ms Pennicuik", "no", False)])
        self.assertEqual(d["heading"], "Casino and Gambling Legislation Amendment Bill 2014")
        self.assertEqual(d["question"], "That the Bill be now read a second time.")
        self.assertEqual(d["result"], "Question agreed to.")

    def test_2015_lists_mark_their_tellers_once(self):
        d = self.read(self.MINUTES_2015)[0]
        self.assertEqual(d["votes"], [("Mr Atkinson", "aye", False), ("Mr Ramsay", "aye", True),
                                      ("Ms Springle", "aye", True), ("Mr Mulino", "no", True),
                                      ("Ms Shing", "no", True)])
        self.assertEqual((d["ayes"], d["noes"]), (3, 2))

    def test_a_table_that_does_not_add_up_keeps_counts_only(self):
        d = self.read(self.MINUTES_2014.replace("AYES, 5\tNOES, 2", "AYES, 6\tNOES, 2"))[0]
        self.assertEqual((d["ayes"], d["noes"], d["votes"]), (6, 2, []))

    def test_without_textutil_an_ole_doc_is_no_reader(self):
        from unittest import mock
        from src import au_states_votes as V
        with mock.patch.object(V.shutil, "which", return_value=None):
            with self.assertRaises(V.NoReader):
                V.vic_paragraphs(V.OLE_MAGIC + b"rest")

if __name__ == "__main__":
    unittest.main()


class SaCouncilNames(unittest.TestCase):
    """The Council library's numbered file names (16 December 2026)."""

    def test_dates(self):
        cases = {"178 - 27.11.2025.pdf": "2025-11-27", "101- 10.12.19.pdf": "2019-12-10",
                 "102 -10.02.22.pdf": "2022-02-10", "12 - 03_07_2012.pdf": "2012-07-03",
                 "104 - 01 -03-2016.pdf": "2016-03-01", "45 - 15_09 _2016.pdf": "2016-09-15",
                 "80 Thursday 1 December 2011.pdf": "2011-12-01",
                 "000 Votes and Proceedings - Consolidated - 52nd Parliament, 1st Session - 2010-11.pdf": None}
        for name, want in cases.items():
            self.assertEqual(S.sa_file_date(name), want, name)

    def test_order_of_the_day_is_not_the_minutes(self):
        listing = {"files": [
            {"fileName": "12 - 03_07_2012 OD.pdf", "id": "a", "fileExtension": ".pdf"},
            {"fileName": "12 - 03_07_2012.pdf", "id": "b", "fileExtension": ".pdf"},
            {"fileName": "45 - 15_09_2016 - OD.pdf", "id": "c", "fileExtension": ".pdf"},
            {"fileName": "101- 10.12.19.pdf", "id": "d", "fileExtension": ".pdf"}]}
        self.assertEqual(S.sa_files(listing, "2010-01-01"),
                         [("2019-12-10", "d", "101- 10.12.19.pdf"), ("2012-07-03", "b", "12 - 03_07_2012.pdf")])


class QldOlderLayout(unittest.TestCase):
    """The 2010 to 2013 Records of Proceedings (1 November 2012, p 2430)."""

    def test_flat_sides_with_tellers(self):
        from src import au_states_votes as V
        text = ("TRANSPORT LEGISLATION AMENDMENT BILL\n"
                "Division: Question put—That the bill be now read a second time. \n"
                "AYES, 59— Bennett, Bleijie, Boothman, Cris afulli, C Davis,\n"
                "Watts, Woodforth, Young. Tellers: Johnson, Menkens. \n"
                "NOES, 7— Byrne, Mulherin, Palaszczuk, Pitt, Trad. Tellers: Miller, Scott\n"
                "Resolved in the affirmative. \n")
        (date, d), = V.parse_qld([text])
        self.assertEqual((d["ayes"], d["noes"]), (59, 7))
        noes = [n for n, v, _t in d["votes"] if v == "no"]
        self.assertEqual(noes, ["Byrne", "Mulherin", "Palaszczuk", "Pitt", "Trad", "Miller", "Scott"])
        self.assertIn("Crisafulli", [n for n, v, _t in d["votes"] if v == "aye"])
        self.assertEqual(d["question"], "That the bill be now read a second time.")
        self.assertEqual(d["result"], "Resolved in the affirmative")


class QldWaybackFallback(unittest.TestCase):
    """16 December 2026: the document host answered 504 all day."""

    def setUp(self):
        self._was = S.HISTORY_SINCE

    def tearDown(self):
        S.HISTORY_SINCE = self._was

    def test_a_down_host_asks_the_archive_in_a_history_read(self):
        S.HISTORY_SINCE = "2012-10-29"
        asked = []

        class Down:
            def get_bytes(self, url, feed, slug, *a, **kw):
                asked.append(url)
                if url.startswith("https://web.archive.org/"):
                    return b"<html>not a pdf</html>"
                raise FetchError(url, S.FEED, slug, 3, urllib.error.HTTPError(url, 504, "Gateway", {}, None))

        conn = store()
        from src import au_states_store
        au_states_store.ensure_schema(conn)
        S.pull_qld_votes(conn, Down(), "2012-11-03", S.load_taxonomy(None), drain.Budget(60))
        self.assertTrue(any(u.startswith("https://web.archive.org/web/2026id_/https://documents."
                                         "parliament.qld.gov.au/") for u in asked) is False)
        S.pull_qld_votes(conn, Down(), "2013-06-01", S.load_taxonomy(None), drain.Budget(60))
        self.assertTrue(any(u == S.QLD_WAYBACK.format(url=S.qld_hansard_url("2012-10-30")) for u in asked))
        # 22 December 2026: the files were also captured under the old address.
        self.assertTrue(any(u == S.QLD_WAYBACK.format(url=S.qld_hansard_old_url("2012-10-30")) for u in asked))
        self.assertEqual(S.qld_hansard_old_url("2014-09-09"),
                         "https://www.parliament.qld.gov.au/documents/hansard/2014/2014_09_09_WEEKLY.pdf")


class QldWaybackCutOff(unittest.TestCase):
    """22 December 2026: the archive cut the 2014-09-09 Record off at 1 MB."""

    def setUp(self):
        self._was = S.HISTORY_SINCE

    def tearDown(self):
        S.HISTORY_SINCE = self._was

    def test_a_cut_off_copy_is_read_again_in_parts(self):
        S.HISTORY_SINCE = "2012-10-29"
        parts = []

        class Down:
            def get_bytes(self, url, feed, slug, *a, **kw):
                if url.startswith("https://web.archive.org/"):
                    return b"%PDF-1.5 cut off"
                raise FetchError(url, S.FEED, slug, 3, urllib.error.HTTPError(url, 504, "Gateway", {}, None))

            def get_bytes_in_parts(self, url, feed, slug, **kw):
                parts.append(url)
                if "documents.parliament.qld.gov.au" in url:   # this capture is itself cut off
                    return b"%PDF-1.5 still cut off"
                return b"%PDF-1.5 whole %%EOF"

        conn = store()
        from src import au_states_store
        au_states_store.ensure_schema(conn)
        S.pull_qld_votes(conn, Down(), "2013-06-01", S.load_taxonomy(None), drain.Budget(60))
        self.assertTrue(parts and all(u.startswith("https://web.archive.org/web/2026id_/") for u in parts))
        # The cut-off capture at documents. sends it on to the old address.
        self.assertTrue(any("www.parliament.qld.gov.au/documents/hansard/" in u for u in parts))


class TasOlderNames(unittest.TestCase):
    """Tasmania's Hansard files before 2015 carry other names (18 December
    2026): 'HA Tues 25 November 2014', 'HA 06 May 2014', 'h29may1'."""

    def page(self, *names):
        return "".join('<a href="/search/isysquery/x/{0}/doc/{1}.docx">'.format(i, n.replace(" ", "%20"))
                       for i, n in enumerate(names, 1))

    def test_names_of_every_era(self):
        base = S.TAS_SEARCH_BASE + "/search/isysquery/x/"
        got = S.parse_tas_results(self.page("HA Thurs 6 November 2014", "HA Tues 25 November 2014",
                                            "LC Tues 25 November 2014", "HA Estimates A - Tues 25 November 2014"),
                                  "Tuesday 25 November 2014")
        self.assertEqual(got, {"HA": [base + "2/doc/HA%20Tues%2025%20November%202014.docx"],
                               "LC": [base + "3/doc/LC%20Tues%2025%20November%202014.docx"]})
        got = S.parse_tas_results(self.page("HA 06 May 2014", "LC 06 May 2014"), "Tuesday 6 May 2014")
        self.assertEqual(sorted(got), ["HA", "LC"])
        got = S.parse_tas_results(self.page("h29may2", "c29may1", "h29may1", "c29may2", "h30may1"),
                                  "Wednesday 29 May 2013")
        self.assertEqual([u.rsplit("/", 1)[-1] for u in got["HA"]], ["h29may1.docx", "h29may2.docx"])
        self.assertEqual([u.rsplit("/", 1)[-1] for u in got["LC"]], ["c29may1.docx", "c29may2.docx"])
        got = S.parse_tas_results(self.page("HA Thursday 10 September 2026"), "Thursday 10 September 2026")
        self.assertEqual(list(got), ["HA"])
        self.assertEqual(S.parse_tas_results(self.page("HA Tues 25 November 2013"), "Tuesday 25 November 2014"),
                         {})

    def test_years_before_the_sitting_lists(self):
        days = S.tas_weekdays(2010)
        self.assertEqual(days["2010-10-14"], "Thursday 14 October 2010")
        self.assertNotIn("2010-10-15", days)
        self.assertEqual(len(days), 156)


class ActSurnames(unittest.TestCase):
    def test_titled_surnames_fold_into_the_full_name(self):
        from src import au_states_store
        conn = db.init_db(db.connect(":memory:"))
        au_states_store.ensure_schema(conn)
        for key, name, first in (("act:name:andrew-barr", "Andrew Barr", "2025-01-01"),
                                 ("act:name:mr-barr", "Mr Barr", "2011-02-01"),
                                 ("act:name:ms-gallagher", "Ms Gallagher", "2011-02-01"),
                                 ("act:name:chris-steel", "Chris Steel", "2025-01-01"),
                                 ("act:name:james-steel", "James Steel", "2025-01-01"),
                                 ("act:name:mr-steel", "Mr Steel", "2017-01-01")):
            conn.execute("INSERT INTO aus_members (member_key, state, name, first_seen, last_seen) "
                         "VALUES (?, 'act', ?, ?, ?)", (key, name, first, first))
        conn.execute("INSERT INTO aus_votes (division_key, member_key, vote) VALUES ('d1', 'act:name:mr-barr', 'aye')")
        self.assertEqual(S.mend_act_names(conn), 1)
        keys = {k for (k,) in conn.execute("SELECT member_key FROM aus_members")}
        self.assertNotIn("act:name:mr-barr", keys)
        self.assertIn("act:name:ms-gallagher", keys)     # no full name to fold into
        self.assertIn("act:name:mr-steel", keys)         # two Steels: left alone
        self.assertEqual(conn.execute("SELECT member_key FROM aus_votes").fetchone()[0], "act:name:andrew-barr")
        self.assertEqual(conn.execute("SELECT first_seen FROM aus_members WHERE member_key='act:name:andrew-barr'")
                         .fetchone()[0], "2011-02-01")


class VicElectorates(unittest.TestCase):
    """18 December 2026: 'Mr Smith (Kew)' and 'Mr Smith (Warrandyte)' were
    stored as one 'Mr Smith' vote."""

    def test_names_keep_their_electorate(self):
        from src import au_states_votes as V
        self.assertEqual(V._vic_names("Mr\xa0Smith (Kew); Mr\xa0Smith\xa0(Warrandyte); Mr\xa0Wells."),
                         [("Mr Smith (Kew)", False), ("Mr Smith (Warrandyte)", False), ("Mr Wells", False)])
        self.assertEqual(V._vic_names("Ms Wooldridge. (Tellers: Mr Ondarchie and Mr Ramsay)"),
                         [("Ms Wooldridge", False), ("Mr Ondarchie", True), ("Mr Ramsay", True)])
        self.assertEqual(V._vic_names("Ms Ryan (Recorded by Clerks-at-the-Table, 5.03 pm)"), [("Ms Ryan", False)])

    def test_the_merged_vote_is_dropped_on_a_re_read(self):
        from src import au_states_store
        conn = db.init_db(db.connect(":memory:"))
        au_states_store.ensure_schema(conn)
        for k in ("vic:name:mr-smith", "vic:name:mr-smith-kew", "vic:name:mr-smith-warrandyte"):
            conn.execute("INSERT INTO aus_votes (division_key, member_key, vote) VALUES "
                         "('vic:2017-02-07:la:1', ?, 'no')", (k,))
        divs = [{"votes": [("Mr Smith (Kew)", "no", False), ("Mr Smith (Warrandyte)", "no", False)]}]
        S._vic_drop_merged(conn, "2017-02-07", "Legislative Assembly", divs)
        self.assertEqual(sorted(k for (k,) in conn.execute("SELECT member_key FROM aus_votes")),
                         ["vic:name:mr-smith-kew", "vic:name:mr-smith-warrandyte"])


class SaResultFirst(unittest.TestCase):
    """18 December 2026: the Assembly's Votes and Proceedings from about 2018
    print the result before the counts."""

    def test_result_before_the_counts(self):
        from src import au_states_votes as V
        text = "\n".join([
            "4 Rearrange Private Members Business", "Question put.", "House divided (No. 1):",
            "So it was resolved in the affirmative.", "Ayes, 4 Noes, 3",
            "Ms Bedford Hon. D K B Basham", "Mr Bell Hon. V A Chapman", "Mr Szakacs Dr Harvey (Teller)",
            "Mr Brown (Teller)", "=====PAGE", "462", "5 Statutes Amendment (Barossa Rail Corridor) Bill",
            "Question put.", "House divided (No. 2):", "Casting vote",
            "The number of Ayes and Noes being equal, the Speaker gave his casting vote for the Noes.",
            "So it passed in the negative.", "Debate resumed."])
        a, b = V.parse_sa(text)
        self.assertEqual((a["ayes"], a["noes"]), (4, 3))
        self.assertEqual([n for n, v, _t in a["votes"] if v == "aye"],
                         ["Ms Bedford", "Mr Bell", "Mr Szakacs", "Mr Brown"])
        self.assertEqual([n for n, v, _t in a["votes"] if v == "no"],
                         ["Hon. D K B Basham", "Hon. V A Chapman", "Dr Harvey"])
        self.assertEqual(a["result"], "So it was resolved in the affirmative")
        self.assertEqual(b["votes"], [])


class QldLongGroupNames(unittest.TestCase):
    def test_independents(self):
        from src import au_states_votes as V
        block = ("ALP, 7\u2014Byrne, Miller, Mulherin, Palaszczuk, Pitt, Scott, Trad.\n"
                 "UAP, 1\u2014Judge.\nINDEPENDENTS, 2\u2014Cunningham, Wellington.\n")
        self.assertEqual(len(V._qld_side(block)), 10)
        self.assertIn("Wellington", V._qld_side(block))


class SaHonWithoutStop(unittest.TestCase):
    def test_hon_with_no_full_stop(self):
        from src import au_states_votes as V
        text = "\n".join(["Question put.", "House divided (No 1):", "Ayes, 3 Noes, 4",
                          "Mr Brock Mr Atkinson", "Hon I F Evans Ms Bedford", "Mr Gardner Hon P Caica",
                          "Hon J W Weatherill", "So it passed in the negative."])
        (d,) = V.parse_sa(text)
        self.assertEqual([n for n, v, _t in d["votes"] if v == "aye"], ["Mr Brock", "Hon I F Evans", "Mr Gardner"])
        self.assertEqual([n for n, v, _t in d["votes"] if v == "no"],
                         ["Mr Atkinson", "Ms Bedford", "Hon P Caica", "Hon J W Weatherill"])


class ShortDaysEmpty(unittest.TestCase):
    """18 December 2026: Tasmania 2010-14 divisions stored with no names at
    all (a side's list run together in one cell) are re-read too."""

    def test_empty_flag(self):
        from src import au_states_store, db as _db
        conn = _db.init_db(_db.connect(":memory:"))
        au_states_store.ensure_schema(conn)
        conn.execute("INSERT INTO aus_hansard_days (state, date, chamber, toc_id, read_on, topics) VALUES "
                     "('tas', '2011-03-08', 'HA', 'h8march1', '2026-12-18', 1)")
        conn.execute("INSERT INTO aus_divisions (division_key, state, date, chamber, ayes, noes) VALUES "
                     "('tas:2011-03-08:ha:1', 'tas', '2011-03-08', 'HA', 10, 14)")
        self.assertEqual(S._short_days(conn, "tas", "2026-12-19"), set())
        self.assertEqual(S._short_days(conn, "tas", "2026-12-19", empty=True), {("2011-03-08", "HA")})


class SaLayoutFallback(unittest.TestCase):
    """18 December 2026: pypdf put SA Assembly lists after the debate; the
    `pdftotext -layout` reading is kept when more divisions add up."""

    def test_layout_kept_when_it_adds_up(self):
        bad = [{"ayes": 0, "noes": 0, "votes": []}]
        good = [{"ayes": 1, "noes": 1, "votes": [("Mr A", "aye", False), ("Mr B", "no", False)]}]
        saved = (S._pdftotext_layout, S.votes.parse_sa)
        try:
            S._pdftotext_layout = lambda raw: "layout"
            S.votes.parse_sa = lambda text: good if text == "layout" else bad
            self.assertIs(S._sa_best(b"%PDF", bad), good)
            self.assertIs(S._sa_best(b"%PDF", good), good)
            S.votes.parse_sa = lambda text: bad
            self.assertIs(S._sa_best(b"%PDF", bad), bad)
        finally:
            S._pdftotext_layout, S.votes.parse_sa = saved


class TasSittingsTests(unittest.TestCase):
    def test_cell_decides_the_date_not_the_link_phrase(self):
        # The 2017 calendar: September's cells link phrases for June and August.
        page = ('<table id="calendar"><caption>\nSeptember 2017\n</caption><tr><td>11</td>'
                '<td Class="HA"><a href="https://search.parliament.tas.gov.au/Search/search/search?'
                'IW_FIELD_ADVANCE_PHRASE=Thursday 14 June 2017&IW_DATABASE=Hansard">14</a></td>'
                '<td Class="Both"><a href="x?IW_FIELD_ADVANCE_PHRASE=Wednesday 20 August 2017">20</a></td>'
                '</tr></table>')
        self.assertEqual(S.parse_tas_sittings(page), {"2017-09-14": "Thursday 14 September 2017",
                                                      "2017-09-20": "Wednesday 20 September 2017"})

    def test_cell_with_no_closing_link_tag(self):
        # The 2025 calendar from September on: '<a href="...">23</td>'.
        page = ('<table><caption>September 2025</caption><tr><td class="Both"><a href="x?'
                'IW_FIELD_ADVANCE_PHRASE=Tuesday 23 September 2025">23</td></tr></table>')
        self.assertEqual(S.parse_tas_sittings(page), {"2025-09-23": "Tuesday 23 September 2025"})

    def test_links_alone_still_read(self):
        page = '<a href="x?IW_FIELD_ADVANCE_PHRASE=Thursday%2010%20September%202026">10</a>'
        self.assertEqual(S.parse_tas_sittings(page), {"2026-09-10": "Thursday 10 September 2026"})


class SupersededTests(unittest.TestCase):
    def test_a_division_a_reread_did_not_write_is_marked_not_deleted(self):
        conn = db.init_db(db.connect(":memory:"))
        for k, read in ((1, "2026-12-20"), (3, "2026-12-02")):
            conn.execute("INSERT INTO aus_divisions (division_key, state, chamber, date, ayes, noes, fragment_read) "
                         "VALUES (?, 'tas', 'House of Assembly', '2017-10-31', 3, 21, ?)",
                         ("tas:2017-10-31:ha:{0}".format(k), read))
        conn.execute("INSERT INTO aus_divisions (division_key, state, chamber, date, ayes, noes, fragment_read) "
                     "VALUES ('nsw:2017-10-31:la:1', 'nsw', 'Legislative Assembly', '2017-10-31', 3, 21, NULL)")
        conn.execute("INSERT INTO aus_votes (division_key, member_key, vote, teller) "
                     "VALUES ('tas:2017-10-31:ha:3', 'tas:name:mr-x', 'aye', 0)")
        for st, ch in (("tas", "House of Assembly"), ("nsw", "Legislative Assembly")):
            conn.execute("INSERT INTO aus_hansard_days (state, date, chamber, read_on) VALUES (?, '2017-10-31', ?, "
                         "'2026-12-20')", (st, ch))
        self.assertEqual(S.mark_superseded(conn, "2026-12-20"), 1)
        got = dict(conn.execute("SELECT division_key, superseded FROM aus_divisions").fetchall())
        self.assertEqual(got, {"tas:2017-10-31:ha:1": None, "tas:2017-10-31:ha:3": "2026-12-20",
                               "nsw:2017-10-31:la:1": None})
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM aus_votes").fetchone()[0], 1)
        self.assertEqual(S.mark_superseded(conn, "2026-12-21"), 0)
