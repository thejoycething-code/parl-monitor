"""The Zenodo readers (27 October 2026: Chris, "build the Zenodo readers"):
src/zenodo.py, tools/sk_zenodo_votes.py and the history plan's Slovak votes.

No network. The fixtures are cut from the live files of 27 October 2026
(CC BY 4.0): Müller's NR SR voting dataset (Zenodo 18818472), term 8, four
votes' columns for every member; the open data's term-8 roster (names and
parties only) and three of its votes; the two records' export pages,
trimmed to the metadata read."""

import gzip
import hashlib
import json
import os
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import history_plans, sk_store, zenodo  # noqa: E402
from src.http import FetchError  # noqa: E402
import sk_rollcalls as skr  # noqa: E402
import sk_zenodo_votes as zv  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "sk_zenodo")


def fixture(name):
    return os.path.join(FIX, name)


def load_gz_json(name):
    with gzip.open(fixture(name), "rt", encoding="utf-8") as fh:
        return json.load(fh)


def store():
    conn = sqlite3.connect(":memory:")
    sk_store.ensure_schema(conn)
    conn.execute("CREATE TABLE gaps (edition TEXT, feed TEXT, detail TEXT, "
                 "UNIQUE (edition, feed, detail))")
    for d in load_gz_json("divisions-8.json.gz"):
        cols = sorted(d)
        conn.execute("INSERT INTO sk_divisions ({0}) VALUES ({1})".format(
            ", ".join(cols), ", ".join("?" * len(cols))), [d[c] for c in cols])
    return conn


def roster():
    return skr.parse_members(load_gz_json("members-8.json.gz"))


def parsed():
    with gzip.open(fixture("SK_8parl_voted_docs.csv.gz"), "rt", encoding="utf-8",
                   newline="") as fh:
        docs = zv.parse_docs(fh)
    with gzip.open(fixture("SK_8parl_scraped_votings.csv.gz"), "rt", encoding="utf-8",
                   newline="") as fh:
        names, by_vote = zv.parse_votings(fh)
    return docs, names, by_vote


class RecordTests(unittest.TestCase):
    def test_version_export_is_the_record_json(self):
        with open(fixture("record-18818472.json"), encoding="utf-8") as fh:
            rec = zenodo.parse_record_page(fh.read())
        self.assertEqual(rec.record_id, "18818472")
        self.assertEqual(rec.doi, "10.5281/zenodo.18818472")
        self.assertEqual(rec.creators, ["Müller, Vladimír"])
        self.assertTrue(rec.cc_by)
        self.assertIn("doi:10.5281/zenodo.18818472), CC BY 4.0", rec.credit())

    def test_concept_export_is_the_latest_versions_page(self):
        with open(fixture("record-7020474.html"), encoding="utf-8") as fh:
            rec = zenodo.parse_record_page(fh.read())
        self.assertEqual((rec.record_id, rec.version, rec.doi),
                         ("18543598", "2.0.1", "10.5281/zenodo.18543598"))
        self.assertEqual(rec.creators, ["Mochtak, Michal"])
        self.assertTrue(rec.cc_by)

    def test_a_changed_licence_is_seen(self):
        with open(fixture("record-18818472.json"), encoding="utf-8") as fh:
            j = json.load(fh)
        j["metadata"]["rights"] = [{"id": "cc-by-nc-4.0"}]
        self.assertFalse(zenodo.parse_record_page(json.dumps(j)).cc_by)
        self.assertIsNone(zenodo.parse_record_page("<html>no record</html>"))

    def test_files_listing(self):
        with open(fixture("files-18543598.json"), encoding="utf-8") as fh:
            got = zenodo.parse_files(json.load(fh))
        self.assertEqual(got["SK_term_6.tsv"], {"size": 255634175,
                                                "md5": "53e610b1e11371775c9e9543aa09e485"})

    def test_robots_allowed_urls_only(self):
        # zenodo.org/robots.txt: Disallow /api, Allow /api/records/*/files.
        self.assertEqual(zenodo.EXPORT.format(1), "https://zenodo.org/records/1/export/json")
        self.assertTrue(zenodo.FILES.format(1).startswith("https://zenodo.org/api/records/1/files"))
        self.assertTrue(zenodo.CONTENT.format(1, "a").startswith(
            "https://zenodo.org/api/records/1/files/"))
        from src import robots_guard
        self.assertFalse(any("zenodo" in p for p in robots_guard.DOCUMENTED_APIS))


class FetchOnceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.blob = b"voteID,title\n1,x\n"
        self.md5 = hashlib.md5(self.blob).hexdigest()

    def test_downloaded_once_then_read_from_the_archive(self):
        client = mock.Mock()
        client.get_bytes.return_value = self.blob
        path, got = zenodo.fetch(client, self.tmp, "sk-zenodo-votes", "18818472", "a b.csv",
                                 self.md5, log=lambda *_: None)
        self.assertTrue(got)
        self.assertIn(os.path.join("zenodo", "sk-zenodo-votes_18818472-a-b-csv.json.gz"), path)
        self.assertIn("/files/a%20b.csv/content", client.get_bytes.call_args[0][0])
        path2, got2 = zenodo.fetch(client, self.tmp, "sk-zenodo-votes", "18818472", "a b.csv",
                                   self.md5, log=lambda *_: None)
        self.assertEqual((path2, got2), (path, False))
        self.assertEqual(client.get_bytes.call_count, 1)
        with zenodo.open_text(path) as fh:
            self.assertEqual(fh.read(), self.blob.decode())

    def test_a_new_md5_downloads_again_and_a_bad_one_archives_nothing(self):
        client = mock.Mock()
        client.get_bytes.return_value = self.blob
        zenodo.fetch(client, self.tmp, "f", "1", "k", self.md5, log=lambda *_: None)
        with self.assertRaises(FetchError):
            zenodo.fetch(client, self.tmp, "f", "1", "k", "0" * 32, log=lambda *_: None)
        self.assertEqual(client.get_bytes.call_count, 2)
        # The earlier good copy is still there and still answers its md5.
        self.assertEqual(zenodo.archived_md5(zenodo.archive_path(self.tmp, "f", "1", "k")),
                         self.md5)


class VotesTests(unittest.TestCase):
    def test_parse(self):
        docs, names, by_vote = parsed()
        self.assertEqual(sorted(docs), [43678, 43705, 43706, 43864])
        self.assertEqual(docs[43705]["date"], "2020-03-24")
        self.assertEqual(len(names), 180)
        # '- - Klub OĽaNO' is the README's not-a-member '-', never a position.
        self.assertFalse(any(code == "-" for e in by_vote.values() for _i, code, _c in e))
        self.assertEqual(zv.club_name("Klub SMER - SD"), "SMER - SD")
        self.assertIsNone(zv.club_name(skr.NO_CLUB))
        with self.assertRaises(ValueError):
            zv.club_name("SMER")

    def test_names_match_the_terms_roster_exactly(self):
        _docs, names, _ = parsed()
        matched, gaps = zv.match_names(names, roster())
        self.assertEqual(len(matched), 180)
        self.assertEqual(gaps, {"not in the term's roster": [],
                                "more than one roster member": []})
        # Diacritics are part of the name; two roster members with one name is a gap.
        twin = [{"mp_id": 1, "name": "Novák, Ján"}, {"mp_id": 2, "name": "Novák, Ján"},
                {"mp_id": 3, "name": "Kováč, Peter"}]
        m, g = zv.match_names(["Novák,  Ján", "Kovac, Peter", "KOVÁČ, Peter"], twin)
        self.assertEqual(m, {2: 3})
        self.assertEqual(g["more than one roster member"], ["Novák,  Ján"])
        self.assertEqual(g["not in the term's roster"], ["Kovac, Peter"])

    def test_fill_checks_totals_and_never_guesses(self):
        conn = store()
        docs, names, by_vote = parsed()
        s = zv.fill(conn, 8, docs, names, by_vote, roster(), "2026-10-27",
                    zv.source_tag("SK_8parl_scraped_votings.csv", "94b097ee552c04577079c5"),
                    "2010-01-01", "2024-12-31")
        self.assertEqual(s["stored"], 2)
        self.assertEqual(s["by_year"], {"2020": 2})
        self.assertEqual(sorted(s["rejected"]), [
            "not in the open data's votes of the term (sk_divisions)",
            "positions disagree with the open data's totals"])
        self.assertEqual(s["rejected"]["positions disagree with the open data's totals"], [43678])
        got = conn.execute("SELECT position, COUNT(*) FROM sk_votes WHERE voting_id = 43705 "
                           "GROUP BY position ORDER BY position").fetchall()
        # 11 absent where the open data says 32: its absent count is the one
        # it gets wrong (sk_rollcalls.check_totals), so it is not checked.
        self.assertEqual(dict(got), {"?": 12, "P": 43, "Z": 63, "0": 11})
        src = conn.execute("SELECT positions_at, positions_src FROM sk_divisions WHERE "
                           "voting_id = 43706").fetchone()
        self.assertEqual(src, ("2026-10-27",
                               "zenodo:18818472/SK_8parl_scraped_votings.csv@94b097ee552c"))
        self.assertIsNone(conn.execute("SELECT positions_at FROM sk_divisions WHERE "
                                       "voting_id = 43678").fetchone()[0])
        lines = zv.gap_lines(8, s)
        self.assertEqual(len(lines), 2)
        self.assertIn("43678", lines[1])

    def test_positions_already_stored_are_never_touched(self):
        conn = store()
        conn.execute("UPDATE sk_divisions SET positions_at = '2026-10-20', positions_src = "
                     "'github:zltastopa/nrsr-dochadzka@abc' WHERE voting_id = 43705")
        conn.execute("INSERT INTO sk_votes VALUES (43705, 1, 'Z', 'X')")
        docs, names, by_vote = parsed()
        s = zv.fill(conn, 8, docs, names, by_vote, roster(), "2026-10-27", "zenodo:x",
                    "2010-01-01", "2024-12-31")
        self.assertEqual((s["stored"], s["already"]), (1, 1))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM sk_votes WHERE voting_id = 43705")
                         .fetchone()[0], 1)

    def test_a_member_not_matched_keeps_the_vote_out(self):
        conn = store()
        docs, names, by_vote = parsed()
        short = [m for m in roster() if m["name"] != names[0]]
        s = zv.fill(conn, 8, docs, names, by_vote, short, "2026-10-27", "zenodo:x",
                    "2010-01-01", "2024-12-31")
        self.assertEqual(s["stored"], 0)
        self.assertEqual(s["name_gaps"]["not in the term's roster"], [names[0]])
        self.assertIn("a member with a position is not matched", s["rejected"])

    def test_window_and_dry_run(self):
        conn = store()
        docs, names, by_vote = parsed()
        s = zv.fill(conn, 8, docs, names, by_vote, roster(), "2026-10-27", "zenodo:x",
                    "2021-01-01", "2024-12-31")
        self.assertEqual(s["in_window"], 0)
        s = zv.fill(conn, 8, docs, names, by_vote, roster(), "2026-10-27", "zenodo:x",
                    "2010-01-01", "2024-12-31", dry_run=True)
        self.assertEqual(s["stored"], 2)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM sk_votes").fetchone()[0], 0)


class PermanentGapTests(unittest.TestCase):
    """27 October 2026 (Chris approved the follow-up to #486): the dataset's
    own gaps mark the period done; a vote the open data has not listed is
    permanent only once the term's open-data period is done."""

    def run_main(self, dbp, tmp):
        import contextlib
        import io
        files = {zv.DOCS.format(8): (fixture("SK_8parl_voted_docs.csv.gz"), "aa" * 16),
                 zv.VOTINGS.format(8): (fixture("SK_8parl_scraped_votings.csv.gz"), "bb" * 16)}
        rec = mock.Mock(doi=zv.DOI, record_id=zv.RECORD, version="1", published="2026-02-28")
        buf = io.StringIO()
        with mock.patch.object(zv, "read_dataset", return_value=(rec, files)), \
                mock.patch.object(zv.skr, "_od", return_value=load_gz_json("members-8.json.gz")), \
                mock.patch.object(zv, "guard", return_value=mock.Mock()), \
                contextlib.redirect_stdout(buf):
            rc = zv.main(["--term", "8", "--db", dbp, "--raw-dir", tmp])
        return rc, buf.getvalue()

    def scratch(self, term8_done):
        from src import db, history_backfill as hb
        tmp = tempfile.mkdtemp()
        dbp = os.path.join(tmp, "s.db")
        conn = db.init_db(db.connect(dbp))
        mem = store()
        sk_store.ensure_schema(conn)
        cols = [c[1] for c in mem.execute("PRAGMA table_info(sk_divisions)")]
        for row in mem.execute("SELECT {0} FROM sk_divisions".format(", ".join(cols))):
            conn.execute("INSERT INTO sk_divisions ({0}) VALUES ({1})".format(
                ", ".join(cols), ", ".join("?" * len(cols))), row)
        if term8_done is not None:
            hb.ensure_schema(conn)
            conn.execute("INSERT INTO history_backfill_progress (cc, kind, period, status) "
                         "VALUES ('sk', 'votes', 'term-8', ?)", (term8_done,))
        conn.commit()
        conn.close()
        return dbp, tmp

    def test_transient_until_the_open_data_term_is_done(self):
        from src import history_backfill as hb
        for status, permanent in ((None, False), ("partial", False), ("done", True)):
            dbp, tmp = self.scratch(status)
            rc, out = self.run_main(dbp, tmp)
            self.assertEqual(rc, 3, out)
            self.assertEqual(hb.PERMANENT_MARK in out, permanent, (status, out))
            self.assertEqual(hb.outcome(rc, out)[0], "done" if permanent else "partial")

    def test_dataset_reasons_are_permanent(self):
        conn = store()
        s = {"rejected": {"positions disagree with the open data's totals": [1],
                          "no positions in the dataset": [2]}}
        self.assertEqual(zv.transient_reasons(conn, 8, s), [])
        s["rejected"][zv.NOT_IN_OPEN_DATA] = [3]
        self.assertEqual(zv.transient_reasons(conn, 8, s), [zv.NOT_IN_OPEN_DATA])


class PlanTests(unittest.TestCase):
    def test_each_terms_positions_follow_its_open_data(self):
        plan = history_plans.all_plans()[("sk", "votes")]
        labels = [p.label for p in plan.periods]
        self.assertEqual(labels, ["zenodo-9", "term-8", "zenodo-8", "term-7", "zenodo-7",
                                  "term-6", "zenodo-6", "term-5", "zenodo-5", "term-4",
                                  "zenodo-4"])
        z4 = plan.periods[-1].argv
        self.assertEqual(z4[:3], ("tools/sk_zenodo_votes.py", "--term", "4"))
        self.assertEqual(z4[z4.index("--since") + 1], "2010-01-01")
        self.assertIn("zenodo.org", plan.hosts)
        self.assertEqual(plan.slow_hosts["zenodo.org"], 10.0)
        for p in plan.periods:
            if p.label.startswith("term-"):
                self.assertIn("none", p.argv)          # never the /web/ vote pages


if __name__ == "__main__":
    unittest.main()
