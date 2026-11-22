"""Slovakia's plenary speeches from the SloPal corpus (tools/sk_slopal.py;
23 October 2026: Chris, 'Try everything here now'). No network: the
fixture is three rows of the dataset-viewer API's live reply of 23 October
2026 (CC BY 4.0, SloPal / NaiveNeuron), the long one cut to 3,000 characters."""

import json
import os
import sqlite3
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import sk_slopal as sp  # noqa: E402
from src import chamber_store as cs  # noqa: E402

FIXTURE = os.path.join(ROOT, "tests", "fixtures", "sk_slopal", "rows.json")

ON_GROUND = ("Ďakujem za slovo. Tento návrh zákona sa týka umelého prerušenia tehotenstva. "
             "Potraty a interrupcie nie sú riešením; chránime život od počatia. ") * 6


def payload():
    with open(FIXTURE, encoding="utf-8") as f:
        return json.load(f)


def page_with(extra):
    p = payload()
    p["rows"].append({"row_idx": 99, "row": extra, "truncated_cells": []})
    return p


class ParseTests(unittest.TestCase):
    def test_rows_and_total(self):
        rows, total = sp.parse_rows(payload())
        self.assertEqual(total, 330183)
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0]["date"], "2015-02-10")
        self.assertEqual(sp.display_name(rows[0]), "Číž, Miroslav")

    def test_chair_line_is_left_out_but_a_long_speech_is_kept(self):
        rows, _ = sp.parse_rows(payload())
        self.assertTrue(sp.is_chair(rows[0]))           # "Pán poslanec ..." from the chair
        long = dict(rows[0], text="x" * 2000)
        self.assertFalse(sp.is_chair(long))
        self.assertFalse(sp.is_chair(rows[1]))          # a minister

    def test_role_and_term(self):
        self.assertEqual(sp.role_of("poslanec NR SR"), "member")
        self.assertEqual(sp.role_of("podpredsedníčka NR SR"), "member")
        self.assertEqual(sp.role_of("minister zdravotníctva SR"), "minister zdravotníctva SR")
        self.assertEqual(sp.role_of("poslankyňa Európskeho parlamentu"),
                         "poslankyňa Európskeho parlamentu")
        self.assertEqual(sp.term_of("2023-10-25"), 9)
        self.assertEqual(sp.term_of("2023-10-24"), 8)
        self.assertEqual(sp.term_of("2010-07-08"), 5)

    def test_url_is_the_documented_rows_endpoint(self):
        url = sp.rows_url(300)
        self.assertTrue(url.startswith("https://datasets-server.huggingface.co/rows?"))
        self.assertIn("offset=300", url)
        self.assertIn("length=100", url)
        self.assertNotIn("nrsr", url)


class StoreCase(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        cs.ensure_schema(self.conn, ("sk",))
        self.conn.execute("CREATE TABLE sk_members (mp_id INTEGER PRIMARY KEY, name TEXT, "
                          "first_name TEXT, last_name TEXT)")
        self.conn.execute("INSERT INTO sk_members VALUES (761, 'Kuffa, Štefan', 'Štefan', 'Kuffa')")
        self.conn.execute("CREATE TABLE ms_periods (cc TEXT, member_key TEXT, term TEXT, grp TEXT)")
        self.conn.execute("INSERT INTO ms_periods VALUES ('sk', '761', '6', 'OĽaNO')")
        self.taxes = cs.load_taxonomies("sk")

    def run_on(self, pages, until="2024-12-31", max_pages=None, total=200, sha="a9de157b6386",
               full=False):
        client = mock.Mock()
        client.get_json.side_effect = pages
        run = cs.Run("sk", self.conn, client, "2026-10-23", "2010-01-01",
                     mock.Mock(exhausted=lambda: False), self.taxes, log=lambda *a: None)
        got = sp.run_pages(run, "2010-01-01", until, max_pages, total=total, sha=sha, full=full)
        return run, got, client


class RunTests(StoreCase):
    def test_stores_only_on_ground_in_window_with_roster_and_credit(self):
        extra = {"session_num": 23, "snapshot": "2013-09-24", "session_name": "Autorizovaná rozprava",
                 "segment_num": 5, "speaker": "Kuffa, Štefan, poslanec NR SR", "first_name": "Štefan",
                 "last_name": "Kuffa", "role": "poslanec NR SR", "transcript": ON_GROUND,
                 "transcriber_notes": [], "id": 4000001}
        empty = {"rows": [], "num_rows_total": 200}
        run, (pages, kept, total, _end), client = self.run_on([page_with(extra), empty])
        rows = self.conn.execute("SELECT speech_id, speaker, party, person_id, role, debate, url, "
                                 "date FROM sk_speeches").fetchall()
        self.assertEqual(len(rows), 1, rows)
        sid, speaker, party, pid, role, debate, url, date = rows[0]
        self.assertEqual((sid, speaker, party, pid, role, date),
                         ("slopal/4000001", "Kuffa, Štefan", "OĽaNO", "761", "member", "2013-09-24"))
        self.assertIn("SloPal / NaiveNeuron, CC BY 4.0", debate)
        self.assertIn("huggingface.co/datasets/NaiveNeuron/SloPal", url)
        # The 2008 row is outside the window; the chair's line is not kept.
        self.assertEqual(kept, 2)
        reads = self.conn.execute("SELECT doc_id, feed, version, segments, matched "
                                  "FROM sk_record_reads ORDER BY doc_id").fetchall()
        self.assertEqual(reads[0], ("slopal/0", "slopal", "a9de157b6386", 4, 1))

    def test_resumes_after_the_pages_already_read(self):
        empty = {"rows": [], "num_rows_total": 200}
        self.run_on([payload(), empty], max_pages=1)
        run, (pages, _k, _t, _e), client = self.run_on([empty])
        self.assertIn("offset=100", client.get_json.call_args[0][0])

    def test_a_truncated_speech_is_a_gap_not_a_guess(self):
        p = payload()
        p["rows"][1]["truncated_cells"] = ["transcript"]
        with mock.patch.object(cs, "gap") as gap:
            run, _got, _c = self.run_on([p, {"rows": [], "num_rows_total": 200}])
        self.assertEqual(run.gaps, 1)
        self.assertIn("truncated", gap.call_args[0][2])


class OnlyNewPagesTests(StoreCase):
    """27 October 2026 (Chris approved the follow-up to #486): once the corpus
    was read to its end at a revision, no page is asked again; a new
    revision is read on from the first page not read; --full or
    SK_SLOPAL_FULL=1 reads every page again."""

    def read_whole(self):
        p0, p1 = payload(), payload()
        run, got, client = self.run_on([p0, p1])        # total 200: two pages, then the end
        self.assertEqual(got[0], 2)
        self.assertTrue(got[3])
        self.assertEqual(sp.end_mark(self.conn), ("a9de157b6386", 200))
        return run

    def test_the_same_revision_asks_no_page(self):
        self.read_whole()
        run, got, client = self.run_on([])
        self.assertEqual(client.get_json.call_count, 0)
        self.assertEqual(got, (0, 0, 200, True))

    def test_a_new_revision_reads_on_from_the_end(self):
        self.read_whole()
        more = payload()
        more["num_rows_total"] = 300
        run, got, client = self.run_on([more], total=None, sha="b1b1b1b1b1b1")
        self.assertEqual(client.get_json.call_count, 1)
        self.assertIn("offset=200", client.get_json.call_args[0][0])
        self.assertEqual(sp.end_mark(self.conn), ("b1b1b1b1b1b1", 300))

    def test_an_empty_page_past_the_end_is_not_a_page_read(self):
        empty = {"rows": [], "num_rows_total": None}
        run, got, client = self.run_on([payload(), empty], total=None)
        self.assertTrue(got[3])
        self.assertEqual(sp.done_offsets(self.conn), {0})
        # An empty page recorded by a run before 27 October 2026 does not count either.
        cs.mark_read(self.conn, "sk", "slopal/100", "slopal", None, "a9de157b6386", 0, 0, 0,
                     "2026-10-24")
        self.assertEqual(sp.done_offsets(self.conn), {0})

    def test_full_reads_every_page_again(self):
        self.read_whole()
        run, got, client = self.run_on([payload(), payload()], full=True)
        self.assertEqual(client.get_json.call_count, 2)
        self.assertIn("offset=0", client.get_json.call_args_list[0][0][0])
        self.assertTrue(sp.full_reread(env={"SK_SLOPAL_FULL": "1"}))
        self.assertTrue(sp.full_reread(True, env={}))
        self.assertFalse(sp.full_reread(env={}))

    def test_truncated_speeches_are_permanent_gaps(self):
        p = payload()
        p["rows"][1]["truncated_cells"] = ["transcript"]
        with mock.patch.object(cs, "gap"):
            run, got, _c = self.run_on([p, payload()])
        self.assertTrue(got[3])
        self.assertTrue(run.only_permanent_gaps())
        with mock.patch.object(cs, "gap"):
            run, got, _c = self.run_on([sp.FetchError("u", "f", "s", 1, "down")], full=True)
        self.assertFalse(run.only_permanent_gaps())


class MainTests(unittest.TestCase):
    def test_main_marks_the_end_and_the_next_run_asks_no_page(self):
        import contextlib
        import io
        import tempfile
        from src import history_backfill as hb
        p = payload()
        p["num_rows_total"] = 100
        p["rows"][1]["truncated_cells"] = ["transcript"]
        client = mock.Mock()
        card = {"sha": "a9de157b6386256e", "tags": ["license:cc-by-4.0"]}
        client.get_json.side_effect = lambda url, *a, **k: card if "api/datasets" in url else p
        tmp = tempfile.mkdtemp()
        argv = ["--db", os.path.join(tmp, "s.db"), "--raw-dir", tmp]
        with mock.patch("src.robots_guard.guard", return_value=client), \
                mock.patch.dict(os.environ, {"SK_SLOPAL_FULL": ""}):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = sp.main(argv)
            out = buf.getvalue()
            self.assertEqual(rc, 3, out)
            self.assertEqual(hb.outcome(rc, out), ("done", False))
            asked = client.get_json.call_count
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertEqual(sp.main(argv), 0)
            self.assertIn("no new page", buf.getvalue())
            self.assertEqual(client.get_json.call_count, asked + 1)     # the card only


class LicenceTests(unittest.TestCase):
    def test_the_card_must_say_cc_by(self):
        client = mock.Mock()
        client.get_json.return_value = {"sha": "a9de157b6386256e", "tags": ["license:cc-by-4.0"]}
        self.assertEqual(sp.revision(client), ("a9de157b6386", True))
        client.get_json.return_value = {"sha": "b", "tags": ["license:other"]}
        self.assertFalse(sp.revision(client)[1])

    def test_an_unreadable_card_is_a_fetch_error(self):
        client = mock.Mock()
        client.get_json.side_effect = ValueError("not json")
        with self.assertRaises(sp.FetchError):
            sp.revision(client)


if __name__ == "__main__":
    unittest.main()
