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

    def test_us_comment_periods_on_our_issues(self):
        from src import us_store
        conn = store()
        us_store.ensure_schema(conn)
        rows = [("2026-1", "Federal Scholarship Tax Credit", '["Treasury Department", "Internal Revenue Service"]',
                 "2026-12-01", "https://www.regulations.gov/commenton/IRS-1", "[6]", None, "Proposed rule."),
                ("2026-2", "Explosives", '["ATF"]', "2026-12-01", None, "[]", None, ""),
                ("2026-3", "Triaged off", '["HHS"]', "2026-12-01", None, "[1]", 0, ""),
                ("2026-4", "Closes too soon", '["HHS"]', "2026-11-23", None, "[1]", None, "")]
        for num, title, ag, close, url, areas, score, abstract in rows:
            conn.execute("INSERT INTO us_fr_documents (document_number, doc_type, publication_date, title, agencies, comments_close_on, comment_url, "
                         "html_url, areas, triage_score, abstract, action, first_seen, last_seen) VALUES "
                         "(?,'Proposed Rule','2026-10-01',?,?,?,?,'https://fr/x',?,?,?,'Notice of proposed rulemaking.','x','x')",
                         (num, title, ag, close, url, areas, score, abstract))
        got = [c for c in rd.open_calls(conn, TODAY) if c["kind"] == "comment"]
        self.assertEqual([c["key"] for c in got], ["fr:2026-1"])
        self.assertEqual(got[0]["body"], "Treasury Department; Internal Revenue Service")
        self.assertEqual(got[0]["text"], "Notice of proposed rulemaking. Proposed rule.")
        ctx = "\n".join(rd.context(got[0]))
        self.assertIn("- spelling: American", ctx)
        self.assertIn("commenting for its supporters in the United States", ctx)
        path = os.path.join(tempfile.mkdtemp(), "q.md")
        tool.queue_out(conn, path, "2026-11-22", 5, log=lambda *_: None)
        text = open(path).read().replace(tool.PLACEHOLDER, "SKIP")
        with open(path, "w") as fh:
            fh.write(text)
        _g, skipped, refused, _b = tool.read_queue(path)
        self.assertIn("fr:2026-1", skipped)
        self.assertEqual(refused, [])

    def test_country_consultations_are_drafted_in_their_language(self):
        conn = store()
        db.init_db(conn)                                    # gov_docs' later columns (excerpt)
        rows = [("pl", "sejm:1", "Projekt ustawy o ochronie rodziny", "bill_draft", "Sejm", "2026-12-20",
                 "https://sejm.example/1", "[8]", "Projekt."),
                ("pl", "sejm:2", "Projekt bez naszych spraw", "bill_draft", "Sejm", "2026-12-20",
                 "https://sejm.example/2", "[]", ""),
                ("co", "sucop:3", "Proyecto de decreto", "regulation_draft", "Ministerio", "2026-11-23",
                 "https://sucop.example/3", "[1]", ""),
                ("de", "bmj:4", "Gesetzentwurf (publication)", "publication", "BMJ", "2026-12-20",
                 "https://bmj.example/4", "[1]", "")]
        for cc, doc_id, title, kind, body, closes, url, areas, excerpt in rows:
            conn.execute("INSERT INTO gov_docs (cc, doc_id, title, doc_type, body, published, closing_date, url, areas, "
                         "excerpt, first_seen, last_seen) VALUES (?,?,?,?,?,'2026-11-01',?,?,?,?,'x','2026-11-22')",
                         (cc, doc_id, title, kind, body, closes, url, areas, excerpt))
        got = [c for c in rd.open_calls(conn, TODAY) if c["kind"] == "country"]
        self.assertEqual(len(got), 1)                       # off our issues, closing too soon, not out for comment: out
        self.assertTrue(got[0]["key"].startswith("intl:pl:"))
        self.assertEqual((got[0]["country"], got[0]["what"], got[0]["areas"]), ("Poland", "Draft bill", [8]))
        ctx = "\n".join(rd.context(got[0]))
        self.assertIn("commenting for its supporters in Poland", ctx)
        self.assertIn("write the whole response in it", ctx)
        path = os.path.join(tempfile.mkdtemp(), "q.md")
        tool.queue_out(conn, path, "2026-11-22", 5, log=lambda *_: None)
        text = open(path).read().replace(tool.PLACEHOLDER, "Odpowiedź CitizenGO.", 1)
        with open(path, "w") as fh:
            fh.write(text)
        drafted, _s, refused, _b = tool.read_queue(path)
        self.assertIn(got[0]["key"], drafted)
        self.assertEqual(refused, [])
        self.assertIn("consultation abroad", rd.pages(conn, TODAY)["index.md"])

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
