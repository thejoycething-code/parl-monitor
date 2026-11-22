"""Slovakia's plenary speeches from SVKCorp on Zenodo (tools/sk_svkcorp.py;
27 October 2026: Chris, "build the Zenodo readers"), and the one-speech-
two-corpora rule it shares with SloPal (src/sk_store.stored_copy).

No network. The fixture is six rows of SK_term_5.tsv, SVKCorp v2.0.1
(Mochtak, Zenodo doi:10.5281/zenodo.18543598, CC BY 4.0) as downloaded on 27
October 2026: two speeches on our ground, a chair line, a minister with no
member id, a speaker whose id is not in the roster, one off our ground. The
lemmatised column is emptied, the speeches cut to 3,000 characters and the
date of birth, e-mail, web page and residence columns set to NA."""

import gzip
import hashlib
import os
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import sk_svkcorp as sv  # noqa: E402
from src import chamber_store as cs  # noqa: E402
from src import drain, sk_store, zenodo  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "sk_zenodo")
TSV = os.path.join(FIX, "SK_term_5.tsv.gz")
ROSTER = [{"mpId": 808, "name": "Matovič, Igor", "termNr": 5},
          {"mpId": 759, "name": "Poliačik, Martin", "termNr": 5},
          {"mpId": 23, "name": "Bugár, Béla", "termNr": 5},
          {"mpId": 246, "name": "Číž, Miroslav", "termNr": 5}]


def store():
    conn = sqlite3.connect(":memory:")
    cs.ensure_schema(conn, ("sk",))
    sk_store.ensure_schema(conn)
    conn.execute("CREATE TABLE gaps (edition TEXT, feed TEXT, detail TEXT, "
                 "UNIQUE (edition, feed, detail))")
    for m in ROSTER:
        conn.execute("INSERT INTO sk_members (mp_id, name, term) VALUES (?,?,?)",
                     (m["mpId"], m["name"], m["termNr"]))
    return conn


def run_for(conn, dry_run=False, seconds=600):
    return cs.Run("sk", conn, mock.Mock(), "2026-10-27", "2010-01-01", drain.Budget(seconds),
                  cs.load_taxonomies("sk"), dry_run=dry_run, log=lambda *_: None)


def read(conn, run, **kw):
    with gzip.open(TSV, "rt", encoding="utf-8", newline="") as fh:
        return sv.read_term(run, fh, 5, kw.pop("since", "2010-01-01"),
                            kw.pop("until", "2023-12-31"), log=lambda *_: None, **kw)


class ParseTests(unittest.TestCase):
    def test_rows_and_columns(self):
        with gzip.open(TSV, "rt", encoding="utf-8", newline="") as fh:
            rows = list(sv.rows(fh))
        self.assertEqual(len(rows), 6)
        self.assertEqual(rows[0]["mp_id"], "808")
        self.assertEqual(sv.iso(rows[0]["date"]), rows[0]["date"][:4] + "-" +
                         rows[0]["date"][4:6] + "-" + rows[0]["date"][6:])
        self.assertTrue(sv.is_chair(rows[2]))
        self.assertFalse(sv.is_chair(rows[0]))
        self.assertIsNone(sv.value(rows[3], "mp_id"))       # 'NA': a minister

    def test_record_carries_the_credit(self):
        with gzip.open(TSV, "rt", encoding="utf-8", newline="") as fh:
            row = next(sv.rows(fh))
        rec = sv.record(row, "2010-09-01", "808", [])
        self.assertEqual(rec["speech_id"], "svkcorp/5/" + row["term_id"])
        self.assertTrue(rec["debate"].endswith(
            "[SVKCorp / Mochtak, Zenodo doi:10.5281/zenodo.7020474, CC BY 4.0]"))
        self.assertEqual((rec["person_id"], rec["role"], rec["party"]),
                         ("808", "member", row["party_short"]))


class ReadTests(unittest.TestCase):
    def test_our_ground_by_member_id_and_never_the_chair(self):
        conn = store()
        run = run_for(conn)
        s = read(conn, run)
        got = conn.execute("SELECT speech_id, person_id, speaker, areas FROM sk_speeches "
                           "ORDER BY speech_id").fetchall()
        self.assertEqual([r[0] for r in got], ["svkcorp/5/10826", "svkcorp/5/24254"])
        self.assertEqual([r[1] for r in got], ["808", "759"])
        self.assertEqual((s["kept"], s["chair"], s["no_id"]), (5, 1, 1))
        self.assertEqual(s["unknown_ids"], {"62": "Jasovský, Ján"})
        self.assertEqual(s["stored"], 2)
        self.assertEqual(s["rows"], 6)

    def test_an_id_not_in_the_roster_is_never_matched_by_name(self):
        conn = store()
        conn.execute("INSERT INTO sk_members (mp_id, name) VALUES (999, 'Jasovský, Ján')")
        s = read(conn, run_for(conn), ids={808, 759, 23, 246, 999})
        self.assertEqual(s["unknown_ids"], {"62": "Jasovský, Ján"})

    def test_window_and_resume(self):
        conn = store()
        s = read(conn, run_for(conn), since="2024-01-01")
        self.assertEqual((s["kept"], s["stored"]), (0, 0))
        s = read(conn, run_for(conn), skip=2)
        self.assertEqual(s["stored"], 0)              # both speeches on our ground are rows 0-1
        self.assertEqual(s["rows"], 6)

    def test_slopal_copy_is_not_stored_twice(self):
        conn = store()
        with gzip.open(TSV, "rt", encoding="utf-8", newline="") as fh:
            row = next(sv.rows(fh))
        cs.store_speech(conn, "sk", {"speech_id": "slopal/1", "date": sv.iso(row["date"]),
                                     "text": "  " + row["speech"].replace(",", " ,") + " "},
                        cs.Match([1], ["x"], 1), "2026-10-23")
        s = read(conn, run_for(conn))
        self.assertEqual((s["matched"], s["stored"], s["dupes"]), (2, 1, 1))


class SameSpeechTests(unittest.TestCase):
    def test_words_prefix_and_short_speeches(self):
        w = sk_store.speech_words
        long = "Ďakujem za slovo, pán predsedajúci. " * 10
        self.assertTrue(sk_store.same_speech(w(long), w(long.upper())))
        self.assertTrue(sk_store.same_speech(w("Novák, Ján, poslanec. " + long), w(long)))
        self.assertFalse(sk_store.same_speech(w("Ďakujem."), w("Ďakujem. " + long)))
        self.assertTrue(sk_store.same_speech(w("Ďakujem."), w("ďakujem")))
        self.assertFalse(sk_store.same_speech("", ""))

    def test_slopal_skips_a_speech_svkcorp_stored(self):
        import sk_slopal as sp
        src = open(os.path.join(ROOT, "tools", "sk_slopal.py"), encoding="utf-8").read()
        self.assertIn('stored_copy(run.conn, row["date"], row["text"], "svkcorp/")', src)
        self.assertTrue(callable(sp.run_pages))


def fake_client(asked, roster_error=None):
    with gzip.open(TSV, "rb") as fh:
        blob = fh.read()
    md5 = hashlib.md5(blob).hexdigest()
    with open(os.path.join(FIX, "record-7020474.html"), encoding="utf-8") as fh:
        page = fh.read()
    client = mock.Mock()

    def get_text(url, *a, **k):
        asked.append(url)
        return page

    def get_json(url, *a, **k):
        asked.append(url)
        if "zenodo" in url:
            return {"entries": [{"key": "SK_term_5.tsv", "size": len(blob),
                                 "checksum": "md5:" + md5}]}
        if roster_error is not None:
            raise roster_error
        return ROSTER

    def get_bytes(url, *a, **k):
        asked.append(url)
        return blob

    client.get_text.side_effect, client.get_json.side_effect = get_text, get_json
    client.get_bytes.side_effect = get_bytes
    return client, md5


def main_out(argv):
    import contextlib
    import io
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = sv.main(argv)
    return rc, buf.getvalue()


class MainTests(unittest.TestCase):
    def test_reads_zenodo_and_only_the_open_data_roster(self):
        from src import history_backfill as hb
        asked = []
        client, md5 = fake_client(asked)
        tmp = tempfile.mkdtemp()
        dbp = os.path.join(tmp, "s.db")
        argv = ["--term", "5", "--db", dbp, "--raw-dir", tmp]
        with mock.patch("src.robots_guard.guard", return_value=client):
            rc, out = main_out(argv)
            self.assertEqual(rc, 3)                   # the unknown id is a gap
            # 27 October 2026 (Chris approved): the roster was read, so the
            # unknown id is the corpus's own: the period is done with it.
            self.assertTrue(out.strip().splitlines()[-1].startswith(hb.PERMANENT_MARK), out)
            self.assertEqual(hb.outcome(rc, out), ("done", False))
            asked_first = list(asked)
            self.assertEqual(sv.main(argv), 0)        # read whole: nothing to do
        self.assertTrue(all(u.startswith("https://zenodo.org/") or
                            u.startswith("https://www.nrsr.sk/opendata/") for u in asked))
        self.assertEqual(sum("/content" in u for u in asked_first), 1)
        self.assertFalse(any("/content" in u for u in asked[len(asked_first):]))
        self.assertTrue(os.path.exists(zenodo.archive_path(tmp, sv.FEED, "18543598",
                                                           "SK_term_5.tsv")))
        conn = sqlite3.connect(dbp)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM sk_speeches").fetchone()[0], 2)
        self.assertEqual(conn.execute("SELECT version, status FROM sk_record_reads WHERE "
                                      "doc_id = 'svkcorp/18543598/term-5'").fetchone(),
                         (md5[:12] + " 2010-01-01..2023-12-31", "read"))

    def test_roster_not_read_is_transient_and_the_term_is_read_again(self):
        from src import history_backfill as hb
        asked = []
        client, md5 = fake_client(asked, roster_error=sv.FetchError("u", "f", "s", 1, "down"))
        tmp = tempfile.mkdtemp()
        dbp = os.path.join(tmp, "s.db")
        argv = ["--term", "5", "--db", dbp, "--raw-dir", tmp]
        with mock.patch("src.robots_guard.guard", return_value=client):
            rc, out = main_out(argv)
            self.assertEqual(rc, 3)
            self.assertNotIn(hb.PERMANENT_MARK, out)
            self.assertEqual(hb.outcome(rc, out), ("partial", False))
            conn = sqlite3.connect(dbp)
            self.assertEqual(conn.execute("SELECT status, segments FROM sk_record_reads WHERE "
                                          "doc_id = 'svkcorp/18543598/term-5'").fetchone(),
                             ("partial", 0))
            conn.close()
            rc, out = main_out(argv)                  # not "already read whole"
            self.assertEqual(rc, 3)
            self.assertIn("speech(es) dated", out)


if __name__ == "__main__":
    unittest.main()
