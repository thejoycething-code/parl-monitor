"""Held state roll calls' texts read in the cloud and handed to the Mini (tools/us_states_cloud_texts.py). No network."""

import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import amendtext, db  # noqa: E402
import us_states_cloud_texts as tool  # noqa: E402


def _store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    for vid, st in (("v-nv", "nv"), ("v-tn", "tn"), ("v-ia", "ia")):
        conn.execute("INSERT INTO uss_votes (vote_id, bill_id, state, date, motion, chamber, positions_ok) "
                     "VALUES (?, 'b', ?, '2025-03-01', 'Pass', 'lower', 1)", (vid, st))
    return conn


class FakeReader:
    version = "1"

    def __init__(self):
        self.asked = []

    def candidates(self, conn):
        return [{"key": k, "state": s} for k, s in (("v-nv", "nv"), ("v-tn", "tn"), ("v-ia", "ia"))]

    def refs(self, row):
        return ["doc-" + row["key"]]

    def fetch(self, row, refs):
        self.asked.append(row["key"])
        if row["key"] == "v-tn":
            return amendtext.unreadable(refs, "refused")
        return amendtext.Lookup("ok", refs=refs, texts=[amendtext.entry("Bill", "bill text", "d", "u", "P", "T")])


def test_fetch_reads_only_the_cloud_states_not_yet_read_and_import_stores_new_only(tmp_path):
    conn = _store()
    reader = FakeReader()
    got = tool.fetch(conn, reader, {"nv", "tn"}, {}, log=lambda *a: None)
    assert sorted(reader.asked) == ["v-nv", "v-tn"] and list(got) == ["v-nv"]     # unreadable not handed over
    path = str(tmp_path / "h.jsonl.gz")
    tool.write_handoff(got, path)
    assert list(tool.read_handoff(path)) == ["v-nv"]
    assert tool.import_handoff(conn, tool.read_handoff(path), "1", log=lambda *a: None) == 1
    assert tool.import_handoff(conn, tool.read_handoff(path), "1", log=lambda *a: None) == 0   # never twice
    row = conn.execute("SELECT texts, reader_version FROM amendment_text WHERE division_key='v-nv'").fetchone()
    assert '"purpose": "P"' in row[0] and row[1] == "1"
    reader.asked.clear()
    tool.fetch(conn, reader, {"nv"}, {}, log=lambda *a: None)
    assert reader.asked == []                                       # stored already: not read again
