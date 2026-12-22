"""ACT Assembly divisions from the Wayback Machine (tools/au_act_wayback.py,
16 December 2026)."""

import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import au_act_wayback as W  # noqa: E402
from src.http import FetchError  # noqa: E402

H = "https://www.hansard.act.gov.au/hansard/"


class CandidateTests(unittest.TestCase):
    def test_day_pdfs_final_over_proof_newest_capture(self):
        rows = W.parse_cdx("\n".join([
            "20200101000000 " + H + "9th-assembly/2019/PDF/20190212.pdf",
            "20230101000000 " + H + "9th-assembly/2019/PDF/20190212.pdf",
            "20250101000000 " + H + "11th-assembly/2025/PDF/tP250211.pdf",
            "20250301000000 " + H + "11th-assembly/2025/PDF/P250211.pdf",
            "20250401000000 " + H + "11th-assembly/2025/PDF/tP250212.pdf",
            "20100101000000 " + H + "6th-assembly/2008/PDF/20080212.pdf",
            "20200101000000 " + H + "9th-assembly/2019/debates(PDF).htm",
            "junk line",
        ]))
        got = W.candidates(rows)
        self.assertEqual(sorted(got), ["2019-02-12", "2025-02-11", "2025-02-12"])
        self.assertEqual(got["2019-02-12"]["ts"], "20230101000000")
        self.assertEqual(len(got["2019-02-12"]["captures"]), 2)
        self.assertEqual(got["2025-02-11"]["name"], "P250211.pdf")
        self.assertFalse(got["2025-02-11"]["proof"])
        self.assertTrue(got["2025-02-12"]["proof"])

    def test_a_proof_never_replaces_a_final(self):
        rows = [("20250301000000", H + "11th-assembly/2025/PDF/P250211.pdf"),
                ("20260101000000", H + "11th-assembly/2025/PDF/tP250211.pdf")]
        self.assertEqual(W.candidates(rows)["2025-02-11"]["name"], "P250211.pdf")


class OlderLayoutTests(unittest.TestCase):
    def test_ayes_and_noes_without_commas(self):
        """The 2021 day PDFs print "Ayes 16   Noes 9" and surnames in columns
        (9 February 2021, p 306, read from its Wayback copy)."""
        from src import au_states_votes as V
        page = [
            (745, [(0, 99, "The Assembly voted"), (93, 114, "\u2014")]),
            (718, [(104, 140, "Ayes 16"), (305, 336, "Noes 9")]),
            (693, [(28, 64, "Mr Barr"), (128, 160, "Ms Orr"), (227, 264, "Mr Cain")]),
            (630, [(28, 66, "Ms Clay"), (128, 144, "Ms "), (144, 180, "Stephen"), (180, 184, "-"),
                   (183, 210, "Smith"), (227, 281, "Mrs Kikkert")]),
            (605, [(28, 70, "Mr Davis"), (227, 260, "Ms Lee")]),
            (565, [(0, 113, "Amendment agreed to. ")]),
        ]
        divs = V.parse_act([page], [35])
        self.assertEqual(len(divs), 1)
        d = divs[0]
        self.assertEqual((d["ayes"], d["noes"]), (16, 9))
        sides = {}
        for name, side, _t in d["votes"]:
            sides.setdefault(side, []).append(name)
        self.assertEqual(len(sides["aye"]), 5)
        self.assertEqual(len(sides["no"]), 3)
        self.assertEqual(d["result"], "Amendment agreed to.")

    def test_spaced_ayes_head_and_spaced_surname(self):
        """11 February 2016: 'A yes ' drawn apart from its count, 'S m  yt h'
        letter-spaced, and two noes printed 'Mr' with the surname lost."""
        from src import au_states_votes as V
        page = [
            (112, [(0, 98, "The Assembly voted"), (92, 113, "\u2014   ")]),
            (746, [(113, 140, "A yes "), (137, 339, "8" + " " * 40 + "Noes "), (336, 348, "9  ")]),
            (720, [(34, 49, "Mr"), (52, 71, "Coe"), (133, 152, "Ms "), (152, 188, "Lawder"),
                   (233, 247, "Mr"), (250, 271, "Barr"), (332, 350, "Ms "), (350, 396, "Fitzharris")]),
            (708, [(34, 49, "Mr"), (52, 92, "Doszpot"), (133, 148, "Mr"), (151, 182, "S m  yt h"),
                   (233, 251, "Ms "), (251, 278, "Berry"), (332, 347, "Mr")]),
            (695, [(34, 56, "Mrs "), (57, 89, "Dunne"), (133, 148, "Mr"), (151, 174, "Wall"),
                   (233, 245, "Dr"), (248, 283, "Bourke"), (332, 350, "Ms "), (350, 379, "Porter")]),
            (683, [(34, 49, "Mr"), (52, 88, "Hanson"), (233, 251, "Ms "), (251, 280, "Burch"), (332, 347, "Mr")]),
            (587, [(34, 54, "Mrs"), (56, 83, "Jones"), (233, 247, "Mr"), (250, 286, "Corbell")]),
            (561, [(6, 49, "Question"), (37, 184, "   so resolved in the negative. ")]),
        ]
        d = V.parse_act([page], [234])[0]
        self.assertEqual((d["ayes"], d["noes"]), (8, 9))
        ayes = [n for n, side, _t in d["votes"] if side == "aye"]
        noes = [n for n, side, _t in d["votes"] if side == "no"]
        self.assertEqual(ayes, ["Mr Coe", "Ms Lawder", "Mr Doszpot", "Mr Smyth", "Mrs Dunne", "Mr Wall",
                                "Mr Hanson", "Mrs Jones"])
        self.assertEqual(noes, ["Mr Barr", "Ms Fitzharris", "Ms Berry", "Dr Bourke", "Ms Porter", "Ms Burch",
                                "Mr Corbell"])

    def test_unspace_leaves_real_names(self):
        from src import au_states_votes as V
        for name in ("Mr de Vries", "Ms Le Couteur", "Ms J Burch", "Ms Stephen-Smith", "Andrew Barr"):
            self.assertEqual(V._act_unspace(name), name)


class RunTests(unittest.TestCase):
    def conn(self):
        c = sqlite3.connect(":memory:")
        c.execute("CREATE TABLE aus_reads (source TEXT PRIMARY KEY, last_seen TEXT, items INTEGER, status TEXT)")
        c.execute("CREATE TABLE aus_hansard_days (state TEXT, date TEXT, chamber TEXT, toc_id TEXT, draft TEXT, "
                  "read_on TEXT, topics INTEGER, PRIMARY KEY (state, date, chamber))")
        return c

    def test_a_held_day_is_not_fetched(self):
        c = self.conn()
        c.execute("INSERT INTO aus_hansard_days VALUES ('act','2026-09-24','Legislative Assembly','x',NULL,'t',1)")

        class Client:
            def get_bytes(self, *a, **k):
                raise AssertionError("fetched")
        item = {"date": "2026-09-24", "name": "P260924.pdf", "ts": "1", "url": "u"}
        self.assertEqual(W.read_one(c, Client(), None, item, "2026-12-16"), ("held", 0, 0))

    def test_index_failure_is_a_gap_not_a_crash(self):
        c = self.conn()
        c.execute("CREATE TABLE gaps (edition TEXT, feed TEXT, detail TEXT)")

        class Client:
            def get_text(self, url, feed, slug):
                raise FetchError(url, feed, slug, 3, "HTTP 503")

        import au_states as st
        calls = []
        orig = st._gap
        st._gap = lambda conn, today, detail: calls.append(detail)
        try:
            self.assertIsNone(W.run(c, Client(), None, "2026-12-16", None, 5))
        finally:
            st._gap = orig
        self.assertIn("ACT Wayback index", calls[0])

    def test_only_the_archive_is_asked(self):
        self.assertTrue(W.CDX.startswith("https://web.archive.org/"))
        self.assertTrue(W.RAW.startswith("https://web.archive.org/"))
        self.assertGreaterEqual(W.THROTTLE_S, 5)
        job = open(os.path.join(ROOT, "jobs", "au-act-wayback-backfill.sh"), encoding="utf-8").read()
        self.assertIn("python3 tools/au_act_wayback.py", job)


if __name__ == "__main__":
    unittest.main()


class ReaderTwo(unittest.TestCase):
    """18 December 2026: the first Wayback reader ran past a list into the
    debate ('I table the following paper', 'Ms Lee: Yes')."""

    def test_names_only(self):
        from src import au_states_votes as V
        for ok in ("Mr Barr", "Ms Stephen-Smith", "Mrs Kikkert", "Dr Paterson", "Andrew Barr",
                   "Ms Le Couteur", "Mr Westra van Holthe", "Ms O'Connell"):
            self.assertTrue(V.act_is_name(ok), ok)
        for bad in ("I table the following paper", "Ms Lee-yes", "Mr Barr-hereissomething-we-prepared-earlier",
                    "by Andrew Barr MLA undated", "mechanism for that to be"):
            self.assertFalse(V.act_is_name(bad), bad)

    def test_first_reader_mended_once(self):
        from src import au_states_store, db as _db
        conn = _db.init_db(_db.connect(":memory:"))
        au_states_store.ensure_schema(conn)
        conn.execute("INSERT INTO aus_hansard_days (state, date, chamber, toc_id, read_on, topics) VALUES "
                     "('act', '2023-09-20', 'Legislative Assembly', 'wayback 1 20230920.pdf', '2026-12-18', 4)")
        conn.execute("INSERT INTO aus_reads (source, last_seen, items, status) VALUES "
                     "('act-wayback:20230920.pdf', '2026-12-18', 4, 'ok')")
        for k, n in (("act:name:mr-barr", "Mr Barr"), ("act:name:i-table-the-following-paper",
                                                       "I table the following paper")):
            conn.execute("INSERT INTO aus_members (member_key, state, name) VALUES (?, 'act', ?)", (k, n))
            conn.execute("INSERT INTO aus_votes (division_key, member_key, vote) VALUES "
                         "('act:2023-09-20:la:4', ?, 'aye')", (k,))
        self.assertEqual(W.mend_first_reader(conn, "2026-12-18"), 1)
        self.assertEqual([k for (k,) in conn.execute("SELECT member_key FROM aus_votes")], ["act:name:mr-barr"])
        self.assertEqual(W.read_files(conn), set())
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM aus_hansard_days").fetchone()[0], 0)
        self.assertEqual(W.mend_first_reader(conn, "2026-12-19"), 0)
        self.assertEqual(W._note_date("tP260924.pdf"), "2026-09-24")

    def test_initials_and_short_days_read_again(self):
        from src import au_states_votes as V, au_states_store, db as _db
        import au_states as st
        self.assertTrue(V.act_is_name("Miss C Burch"))
        self.assertTrue(V.act_is_name("Ms J Burch"))
        conn = _db.init_db(_db.connect(":memory:"))
        au_states_store.ensure_schema(conn)
        conn.execute("INSERT INTO aus_hansard_days (state, date, chamber, toc_id, read_on, topics) VALUES "
                     "('act', '2019-05-16', 'Legislative Assembly', 'wayback 1 20190516.pdf', '2026-12-18', 1)")
        conn.execute("INSERT INTO aus_reads (source, last_seen, items, status) VALUES "
                     "('act-wayback:20190516.pdf', '2026-12-18', 1, 'ok2')")
        conn.execute("INSERT INTO aus_divisions (division_key, state, date, chamber, ayes, noes) VALUES "
                     "('act:2019-05-16:la:1', 'act', '2019-05-16', 'Legislative Assembly', 2, 0)")
        for k, n in (("act:name:mr-coe", "Mr Coe"), ("act:name:candice-burch", "Candice Burch"),
                     ("act:name:joy-burch", "Joy Burch"), ("act:name:miss-c-burch", "Miss C Burch")):
            conn.execute("INSERT INTO aus_members (member_key, state, name) VALUES (?, 'act', ?)", (k, n))
        conn.execute("INSERT INTO aus_votes (division_key, member_key, vote) VALUES "
                     "('act:2019-05-16:la:1', 'act:name:mr-coe', 'aye')")
        W.mend_first_reader(conn, "2026-12-18")
        self.assertEqual(W.read_files(conn), set())
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM aus_hansard_days").fetchone()[0], 0)
        conn.execute("INSERT INTO aus_votes (division_key, member_key, vote) VALUES "
                     "('act:2019-05-16:la:1', 'act:name:miss-c-burch', 'aye')")
        st.mend_act_names(conn)
        self.assertEqual(sorted(k for (k,) in conn.execute("SELECT member_key FROM aus_votes")),
                         ["act:name:candice-burch", "act:name:mr-coe"])


class LayoutSidesTests(unittest.TestCase):
    LAYOUT = """The Assembly voted\u2014

                       Noes 11                              Ayes 6

       Mr Barr             Ms Hunter           Mr Coe
       Ms Bresnan          Ms Le Couteur       Mr Doszpot
       Ms Burch            Ms Porter           Mrs Dunne
       Mr Corbell          Mr Rattenbury       Mr Hanson
       Ms Gallagher        Mr Stanhope         Mr Seselja
       Mr Hargreaves                           Mr Smyth

Question so resolved in the negative.

The Assembly voted\u2014

                       Ayes 6                                   Noes 11

       Mr Coe              Mr Hanson            Mr Barr              Ms Hunter
       Mr Doszpot          Mr Seselja           Ms Bresnan           Ms Le Couteur
       Mrs Dunne           Mr Smyth             Ms Burch             Ms Porter
                                                Mr Corbell           Mr Rattenbury
                                                Ms Gallagher         Mr Stanhope
                                                Mr Hargreaves

Question so resolved in the negative.
"""

    def test_layout_sides_noes_first(self):
        """24 June 2010: two divisions, the first with the Noes on the left."""
        from src import au_states_votes as V
        got = V.parse_act_layout(self.LAYOUT)
        self.assertEqual(len(got), 2)
        for d in got:
            self.assertEqual((d["ayes"], d["noes"]), (6, 11))
            ayes = sorted(n for n, s, _t in d["votes"] if s == "aye")
            self.assertEqual(ayes, ["Mr Coe", "Mr Doszpot", "Mr Hanson", "Mr Seselja", "Mr Smyth", "Mrs Dunne"])
            self.assertEqual(sum(s == "no" for _n, s, _t in d["votes"]), 11)

    def test_mend_sides_replaces_wrong_sides_only(self):
        wrong = [("Mr Barr", "aye", False)] * 16 + [("Mr Coe", "no", False)]
        right = [("Mr Coe", "aye", False)] * 6 + [("Mr Barr", "no", False)] * 11
        divs = [{"ayes": 6, "noes": 11, "votes": list(right)},
                {"ayes": 6, "noes": 11, "votes": list(wrong)}]
        out = W.mend_sides(divs, b"", layout=self.LAYOUT)
        self.assertEqual(out[0]["votes"], right)
        self.assertEqual(sum(v[1] == "aye" for v in out[1]["votes"]), 6)
        self.assertEqual(sum(v[1] == "no" for v in out[1]["votes"]), 11)
