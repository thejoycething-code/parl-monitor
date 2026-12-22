"""Tasmanian divisions from the Wayback Machine (tools/au_tas_wayback.py,
2 December 2026). Fixtures: archived copies fetched from web.archive.org on
the Air (tests/fixtures/au_tas_wayback/)."""

import gzip
import os
import shutil
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import au_tas_wayback as W  # noqa: E402
from src import au_states_store, au_states_votes as V, db  # noqa: E402

FX = os.path.join(ROOT, "tests", "fixtures", "au_tas_wayback")
HAVE_PDFTOTEXT = bool(shutil.which("pdftotext") or os.path.exists("/opt/homebrew/bin/pdftotext"))


def raw(name):
    with gzip.open(os.path.join(FX, name + ".gz")) as h:
        return h.read()


def tally(d):
    return (d["ayes"], sum(v[1] == "aye" for v in d["votes"]), d["noes"], sum(v[1] == "no" for v in d["votes"]))


@unittest.skipUnless(HAVE_PDFTOTEXT, "pdftotext (poppler) not installed")
class VotesPdfTests(unittest.TestCase):
    def test_the_assisted_dying_bill_in_the_assembly(self):
        text = W.pdf_text(raw("ha-votes-2021-03-04.pdf"))
        self.assertEqual(V.tas_votes_date(text), "2021-03-04")
        divs = V.parse_tas_votes(text)
        self.assertEqual([tally(d) for d in divs], [(6, 6, 16, 16), (9, 9, 13, 13), (16, 16, 6, 6)])
        third = divs[2]
        self.assertEqual(third["question"], "That the Bill be read the Third time")
        self.assertEqual(third["heading"], "End-of-Life Choices (Voluntary Assisted Dying) Bill 2020")
        self.assertIn("Affirmative", third["result"])
        self.assertTrue(any(v[2] for v in third["votes"]))                    # tellers marked

    def test_a_tie_and_a_one_sided_column(self):
        divs = V.parse_tas_votes(W.pdf_text(raw("ha-votes-2019-07-31.pdf")))
        self.assertEqual([tally(d) for d in divs], [(12, 12, 12, 12), (2, 2, 22, 22)])
        self.assertIn(("Ms Dow", "no", True), divs[0]["votes"])
        self.assertIn("Negative", divs[1]["result"])

    def test_the_council_columns_by_position(self):
        text = W.pdf_text(raw("lc-votes-2022-11-09.pdf"))
        divs = V.parse_tas_votes(text)
        self.assertEqual([tally(d) for d in divs], [(12, 12, 2, 2)])
        self.assertEqual(sorted(v[0] for v in divs[0]["votes"] if v[1] == "no"), ["Mr Valentine", "Ms Webb"])
        self.assertEqual(V.parse_tas_votes(W.pdf_text(raw("lc-votes-2020-11-10.pdf"))), [])   # on the voices


class HansardAndListingTests(unittest.TestCase):
    def test_the_word_hansard_reads_with_the_existing_parser(self):
        divs = V.parse_tas(V.docx_body(raw("ha-hansard-2016-10-26.docx")))
        self.assertTrue(divs)
        self.assertEqual((divs[0]["ayes"], divs[0]["noes"]), (9, 13))
        self.assertEqual(sum(v[1] == "aye" for v in divs[0]["votes"]), 9)

    def test_candidates_from_the_listings(self):
        rows = []
        for name in ("cdx-votes.txt", "word.txt"):
            rows += W.parse_cdx(raw(name).decode("utf-8"))
        todo = W.candidates(rows)
        votes = [v for v in todo.values() if v["kind"] == "votes"]
        hansard = [v for v in todo.values() if v["kind"] == "hansard"]
        self.assertGreater(len(votes), 400)
        self.assertGreater(len(hansard), 200)
        self.assertTrue(all(v["date"] for v in hansard))
        self.assertTrue(all("parliament.tas.gov.au" in v["url"] for v in todo.values()))
        self.assertFalse(any("not available" in v["name"] for v in todo.values()))
        lc = [v for v in votes if v["house"] == "LC"]
        self.assertTrue(lc and all("/lc/" in v["url"].lower() or v["name"].lower().startswith("vop") for v in lc))

    def test_the_search_engines_hansard_pdfs_are_candidates(self):
        todo = W.candidates(W.parse_cdx(raw("isys-pdf.txt").decode("utf-8")))
        self.assertEqual(sorted((v["house"], v["date"]) for v in todo.values()),
                         [("HA", "2017-04-13"), ("HA", "2017-05-02")])
        self.assertTrue(all(v["kind"] == "hansard" for v in todo.values()))
        self.assertEqual(len(todo["HA-ha tuesday 2 may 2017.pdf"]["captures"]), 2)

    def test_a_hansard_pdf_reads_across_its_page_breaks(self):
        divs = W.hansard_pdf_divisions(raw("ha-hansard-2017-05-02-excerpt.txt").decode("utf-8"))
        self.assertEqual([tally(d) for d in divs], [(21, 21, 3, 3), (14, 14, 10, 10)])
        self.assertEqual([d["result"] for d in divs], ["Clause 5 agreed to.", "Clause 6 agreed to."])
        self.assertIn(("Mr Street", "aye", True), divs[0]["votes"])

    def test_a_day_already_read_is_not_stored_twice(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        au_states_store.ensure_schema(conn)
        conn.execute("INSERT INTO aus_hansard_days (state, date, chamber, toc_id, draft, read_on, topics) "
                     "VALUES ('tas', '2021-03-04', 'House of Assembly', 'HA 4 March 2021', NULL, 'x', 3)")
        item = {"house": "HA", "url": "u", "ts": "20210327052857", "name": "v85 040321.pdf"}
        self.assertEqual(W.store_file(conn, None, item, [{"votes": []}], "2021-03-04", "2026-12-02"), ("held", 0))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM aus_divisions").fetchone()[0], 0)

    @unittest.skipUnless(HAVE_PDFTOTEXT, "pdftotext (poppler) not installed")
    def test_a_new_day_is_stored_with_its_votes(self):
        import au_states as st
        conn = db.init_db(sqlite3.connect(":memory:"))
        au_states_store.ensure_schema(conn)
        divs = V.parse_tas_votes(W.pdf_text(raw("ha-votes-2021-03-04.pdf")))
        item = {"house": "HA", "url": "https://www.parliament.tas.gov.au/ha/proceedings/2021/Votes/v85%20040321.pdf",
                "ts": "20210327052857", "name": "v85 040321.pdf"}
        self.assertEqual(W.store_file(conn, st.load_taxonomy(None), item, divs, "2021-03-04", "2026-12-02")[0], W.READ_OK)
        self.assertEqual(conn.execute("SELECT ayes, noes, url FROM aus_divisions WHERE division_key='tas:2021-03-04:ha:3'"
                                      ).fetchone()[:2], (16, 6))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM aus_votes").fetchone()[0], 22 + 22 + 22)
        self.assertIn(("2021-03-04", "House of Assembly"), W.done_days(conn))

    def test_an_older_capture_serves_when_the_newest_is_missing(self):
        from src.http import FetchError
        new = "https://www.parliament.tas.gov.au/__data/assets/pdf_file/0001/1/v29171018.pdf"
        old = "https://www.parliament.tas.gov.au/ha/proceedings/2018/Votes/v29171018.pdf"
        todo = W.candidates([("20250101000000", new), ("20230323190708", old)])
        item = next(iter(todo.values()))
        self.assertEqual([t for t, _ in item["captures"]], ["20250101000000", "20230323190708"])

        class Client:
            asked = []

            def get_bytes(self, url, feed, slug, archive=True):
                self.asked.append(url)
                if "20250101000000" in url:
                    raise FetchError(url, feed, slug, 3, "HTTP 404")
                return b"pdf"

        self.assertEqual(W.fetch(Client(), item), b"pdf")
        self.assertEqual((item["ts"], item["url"]), ("20230323190708", old))
        self.assertEqual(len(Client.asked), 2)

    def test_captures_of_one_file_join_whatever_the_case_of_its_name(self):
        todo = W.candidates([
            ("20250101000000", "https://www.parliament.tas.gov.au/__data/assets/pdf_file/0001/1/VOP004220824.pdf"),
            ("20230314034236", "https://www.parliament.tas.gov.au/lc/proceedings/2022/Votes/vop004220824.pdf")])
        self.assertEqual(len(todo), 1)
        self.assertEqual(len(next(iter(todo.values()))["captures"]), 2)

    def test_council_noes_left_of_their_head(self):
        """21 March 2019 (Council): the Noes' names start left of 'NOES'."""
        text = (" 3   Bill\n       The Council divided.\n\n"
                "             AYES 6                             NOES 8\n\n"
                "      Ms Armitage                        Mr Farrell\n"
                "      Mr Armstrong                       Mr Finch (Teller)\n"
                "      Mr Dean                            Mr Forrest\n"
                "      Mrs Hiscutt                        Mr Gaffney\n"
                "      Ms Howlett (Teller)                Ms Lovell\n"
                "      Ms Rattray                         Ms Siejka\n"
                "                                         Mr Valentine\n"
                "                                         Mr Willie\n\n"
                "       So it passed in the Negative.\n")
        d = V.parse_tas_votes(text)[0]
        self.assertEqual((d["ayes"], d["noes"]), (6, 8))
        self.assertEqual(sum(v[1] == "aye" for v in d["votes"]), 6)
        self.assertEqual(sum(v[1] == "no" for v in d["votes"]), 8)
        self.assertIn(("Mr Valentine", "no", False), d["votes"])

    def test_misread_days_are_forgotten_once(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        au_states_store.ensure_schema(conn)
        toc = "wayback 20230311081949 VOT003190321.pdf"
        conn.execute("INSERT INTO aus_hansard_days (state, date, chamber, toc_id, draft, read_on, topics) "
                     "VALUES ('tas', '2019-03-21', 'Legislative Council', ?, NULL, '2026-12-04', 0)", (toc,))
        conn.execute("INSERT INTO aus_divisions (division_key, state, date, chamber, ayes, noes) "
                     "VALUES ('tas:2019-03-21:lc:1', 'tas', '2019-03-21', 'Legislative Council', 6, 8)")
        for i in range(14):
            conn.execute("INSERT INTO aus_votes (division_key, member_key, vote) VALUES (?, ?, 'aye')",
                         ("tas:2019-03-21:lc:1", "tas:m{0}".format(i)))
        W.note(conn, "LC-VOT003190321.pdf", "2026-12-04", 1, "ok")
        self.assertEqual(W.forget_misread(conn), 1)
        self.assertNotIn("lc-vot003190321.pdf", W.read_files(conn))
        self.assertNotIn(("2019-03-21", "Legislative Council"), W.done_days(conn))
        # Read again under READ_OK and still short: not forgotten a second time.
        conn.execute("INSERT INTO aus_hansard_days (state, date, chamber, toc_id, draft, read_on, topics) "
                     "VALUES ('tas', '2019-03-21', 'Legislative Council', ?, NULL, '2026-12-22', 0)", (toc,))
        W.note(conn, "LC-vot003190321.pdf", "2026-12-22", 1, W.READ_OK)
        self.assertEqual(W.forget_misread(conn), 0)

    def test_files_read_under_a_mixed_case_key_stay_read(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        au_states_store.ensure_schema(conn)
        W.note(conn, "LC-VOP031241120.pdf", "2026-12-05", 3, "ok")
        self.assertIn("lc-vop031241120.pdf", W.read_files(conn))
        todo = W.candidates([("20241120000000", "https://www.parliament.tas.gov.au/__data/assets/pdf_file/0001/1/"
                                                 "VOP031241120.pdf")])
        self.assertEqual([k for k in todo if k.lower() not in W.read_files(conn)], [])

    def test_the_last_error_is_raised_when_no_capture_serves(self):
        from src.http import FetchError

        class Client:
            n = 0

            def get_bytes(self, url, feed, slug, archive=True):
                Client.n += 1
                raise FetchError(url, feed, slug, 3, "HTTP 404")

        item = {"ts": "1", "url": "u", "name": "v1.pdf", "captures": [("2", "u2"), ("1", "u")]}
        with self.assertRaises(FetchError):
            W.fetch(Client(), item)
        self.assertEqual(Client.n, 3)

    def test_only_the_archive_is_asked(self):
        self.assertTrue(W.CDX.startswith("https://web.archive.org/"))
        self.assertTrue(W.RAW.startswith("https://web.archive.org/"))
        self.assertGreaterEqual(W.THROTTLE_S, 5)
        job = open(os.path.join(ROOT, "jobs", "au-tas-wayback-backfill.sh"), encoding="utf-8").read()
        self.assertIn("python3 tools/au_tas_wayback.py", job)


if __name__ == "__main__":
    unittest.main()
