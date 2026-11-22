"""Drafted responses to consultations and calls for evidence (Chris, 22 November 2026: "Definitely build 2")."""
import datetime
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]

import response_drafts as tool  # noqa: E402
from src import db, response_drafts as rd, uk_civic_store  # noqa: E402

TODAY = datetime.date(2026, 11, 22)


def store():
    conn = sqlite3.connect(":memory:")
    conn.executescript(db.SCHEMA)
    uk_civic_store.ensure_schema(conn)
    docs = [("/c/school", "Children not in school statutory guidance", "open_consultation", "2027-02-03", "[6]",
             "<p>Views on guidance for <b>home education</b>.</p>"),
            ("/c/jobs", "Child employment", "open_consultation", "2026-12-13", "[]", ""),
            ("/c/soon", "Closes tomorrow", "open_consultation", "2026-11-23", "[2]", ""),
            ("/c/off", "Judged off our issues", "open_consultation", "2027-01-01", "[7]", "")]
    for path, title, kind, closing, areas, desc in docs:
        conn.execute("INSERT INTO govuk_docs (base_path, title, doc_type, closing_date, url, areas, description, "
                     "first_seen, last_seen) VALUES (?, ?, ?, ?, NULL, ?, ?, 'x', 'x')",
                     (path, title, kind, closing, areas, desc))
    conn.execute("INSERT INTO loose_verdicts (item, score, judged_at) VALUES ('govuk_docs:/c/off', 0, 'x')")
    conn.executemany("INSERT INTO committee_business (id, title, committee, house, evidence_periods, scope, areas, kept, "
                     "url, first_seen, last_seen) VALUES (?, ?, 'Women and Equalities Committee', 'Commons', ?, ?, ?, 1, "
                     "NULL, 'x', 'x')",
                     [(1, "Single-sex spaces", '[{"start": "2026-11-01", "end": null, "type": "WrittenEvidence", '
                                             '"open": true}]', "Terms of reference", "[5]"),
                      (2, "Closed inquiry", '[{"end": "2025-04-07T23:55", "open": false}]', "", "[5]"),
                      (3, "Border security", '[{"end": null, "open": true}]', "", "[11]")])
    return conn


class ResponseDraftTests(unittest.TestCase):
    def test_open_calls_on_our_issues_soonest_first(self):
        got = rd.open_calls(store(), TODAY)
        self.assertEqual([(c["key"], c["closes"]) for c in got],
                         [("govuk:/c/school", "2027-02-03"), ("committee:1", None)])
        self.assertEqual(got[0]["text"], "Views on guidance for home education .")
        self.assertEqual(got[0]["url"], "https://www.gov.uk/c/school")

    def test_round_trip_notify_and_pages(self):
        conn = store()
        path = os.path.join(tempfile.mkdtemp(), "q.md")
        self.assertEqual(tool.queue_out(conn, path, "2026-11-22", 3, log=lambda *_: None), 2)
        text = open(path).read()
        self.assertIn("CitizenGO's positions", text)
        self.assertIn("parental rights in education (supports)", text)
        parts = text.split(tool.PLACEHOLDER)
        text = parts[0] + "Response to the guidance\n\nCitizenGO UK ...\n[CHECK] add a figure" + parts[1] + "SKIP" + parts[2]
        with open(path, "w") as fh:
            fh.write(text)
        lines = []
        self.assertEqual(tool.queue_in(conn, path, "2026-11-22", log=lines.append), 1)
        self.assertIn("session queue: 2 item(s) scored", lines)
        self.assertEqual(rd.pending(conn, TODAY, 5), [])                 # skipped is never drafted again
        sent = []
        self.assertEqual(tool.notify(conn, "2026-11-22", send=lambda t: sent.append(t) or {}, log=lambda *_: None), 1)
        self.assertIn("govuk:/c/school", sent[0])
        self.assertEqual(tool.notify(conn, "2026-11-22", send=sent.append, log=lambda *_: None), 0)
        pages = rd.pages(conn, TODAY)
        self.assertIn("| 2027-02-03 | consultation |", pages["index.md"])
        self.assertIn("draft, 2026-11-22", pages["index.md"])
        self.assertIn("[CHECK] add a figure", pages["govuk-c-school.md"])
        self.assertNotIn("committee-1.md", pages)

    def test_em_dashes_and_overlong_drafts_are_refused(self):
        path = os.path.join(tempfile.mkdtemp(), "q.md")
        with open(path, "w") as fh:
            fh.write(tool.QUEUE_MARKER + "\n### item: govuk:/a\nRESPONSE:\nA — B\nEND RESPONSE\n"
                     "### item: committee:2\nRESPONSE:\n" + "word " * 1200 + "\nEND RESPONSE\n")
        got, _s, refused, _b = tool.read_queue(path)
        self.assertEqual(got, {})
        self.assertEqual(len(refused), 2)


if __name__ == "__main__":
    unittest.main()
