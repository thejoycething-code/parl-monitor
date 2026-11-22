"""The written-question backfill from openparliament.ca (tools/ca_openparliament.py
part 8, --backfill-questions). No network.

22 October 2026: Chris, backfill written questions and answers from earlier
Parliaments. The listings and pages follow api.openparliament.ca's v1 shapes
as read live that day (/debates/?session=, /speeches/?document=, 500 a page,
in the Hansard's order); the written-question statements are the invented
ones of tests/fixtures/ca_openparliament/speeches-order-paper.json.
"""

import importlib.util
import json
import os
import sqlite3
import sys
import unittest
from urllib.parse import parse_qsl, urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import ca_store, db  # noqa: E402
from src.http import FetchError  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "ca_openparliament")
TODAY = "2026-10-22"


def _load():
    spec = importlib.util.spec_from_file_location(
        "ca_openparliament_backfill", os.path.join(ROOT, "tools", "ca_openparliament.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


op = _load()

with open(os.path.join(FIX, "speeches-order-paper.json"), encoding="utf-8") as fh:
    QA = json.load(fh)["objects"]


def speech(h1, h2, n):
    return {"time": "2023-09-18 15:00:00", "attribution": {"en": "Mr. Someone"},
            "content": {"en": "<p>Words {0}.</p>".format(n)}, "url": "/debates/x/s-{0}/".format(n),
            "politician_url": None, "procedural": False, "source_id": str(n),
            "h1": {"en": h1}, "h2": {"en": h2}, "h3": None}


def page(objects, nxt=None):
    return {"objects": objects, "pagination": {"offset": 0, "limit": 500, "next_url": nxt,
                                               "previous_url": None}}


SEPT18 = "/debates/2023/9/18/"
SEPT19 = "/debates/2023/9/19/"
SEPT20 = "/debates/2023/9/20/"
NEXT = "/speeches/?document={0}&version=v1&limit=500&offset=500"


def routes():
    before = [speech("Statements by Members", "Health", i) for i in range(3)]
    after = [speech("Government Orders", "Business of Supply", 99)]
    qa = QA[:-1]                        # the fixture's last statement is a petition
    return {
        ("/debates/", (("date__gte", "2010-01-01"), ("limit", "500"), ("session", "44-1"))):
            page([{"date": "2023-09-20", "number": "222", "url": SEPT20},
                  {"date": "2023-09-19", "number": "221", "url": SEPT19},
                  {"date": "2023-09-18", "number": "220", "url": SEPT18},
                  {"date": "2009-12-10", "number": "1", "url": "/debates/2009/12/10/"}]),
        ("/debates/", (("date__gte", "2010-01-01"), ("limit", "500"), ("session", "43-2"))): page([]),
        # 18 September: the written questions inside the first page, then the
        # next rubric: the second page is never asked for.
        ("/speeches/", (("document", SEPT18), ("limit", "500"))):
            page(before + qa + after, NEXT.format(SEPT18)),
        ("/speeches/", (("document", SEPT18), ("limit", "500"), ("offset", "500"))):
            page([speech("Adjournment Proceedings", "Health", 500)]),
        # 19 September: none printed: both pages read to the end.
        ("/speeches/", (("document", SEPT19), ("limit", "500"))):
            page(before, NEXT.format(SEPT19)),
        ("/speeches/", (("document", SEPT19), ("limit", "500"), ("offset", "500"))):
            page(after),
        # 20 September: the questions run over the page break.
        ("/speeches/", (("document", SEPT20), ("limit", "500"))):
            page(before + qa[:3], NEXT.format(SEPT20)),
        ("/speeches/", (("document", SEPT20), ("limit", "500"), ("offset", "500"))):
            page(qa[3:] + after),
    }


class FakeClient:
    """api.openparliament.ca only, version=v1 always; `failing` paths raise."""

    def __init__(self, test, failing=None, cause="HTTP Error 500: Server Error"):
        self.test, self.urls, self.routes = test, [], routes()
        self.failing, self.cause = failing or set(), cause

    def get_json(self, url, feed, slug, archive=True):
        self.urls.append(url)
        parts = urlsplit(url)
        self.test.assertEqual(parts.netloc, "api.openparliament.ca", url)
        self.test.assertFalse(parts.path.startswith("/search"), url)
        self.test.assertFalse(archive, url)
        query = dict(parse_qsl(parts.query))
        self.test.assertEqual(query.pop("version", None), "v1", url)
        if query.get("document") in self.failing:
            raise FetchError(url, feed, slug, 1, self.cause)
        key = (parts.path, tuple(sorted(query.items())))
        self.test.assertIn(key, self.routes, url)
        return self.routes[key]

    def speech_reads(self, document):
        return [u for u in self.urls if urlsplit(u).path == "/speeches/"
                and dict(parse_qsl(urlsplit(u).query)).get("document") == document]


class Clock:
    """A budget that runs out after `n` checks."""

    def __init__(self, n):
        self.n = n

    def exhausted(self):
        self.n -= 1
        return self.n < 0

    def disclose(self, what, done):
        return "budget spent after {0} {1}".format(done, what)


def store():
    conn = ca_store.ensure_schema(db.init_db(db.connect(":memory:")))
    conn.row_factory = None
    return conn


SESSIONS = ("44-1", "43-2")


def run(test, conn, client=None, budget=None):
    client = client or FakeClient(test)
    r = op.backfill_questions(conn, client, TODAY, sessions=SESSIONS, budget=budget,
                              log=lambda *_: None)
    return r, client


class BackfillTests(unittest.TestCase):

    def test_every_sitting_since_is_read_and_recorded(self):
        conn = store()
        r, fake = run(self, conn)
        done = conn.execute("SELECT sitting_date, session, found, ours, pages FROM ca_openparl_qbackfill "
                            "ORDER BY sitting_date").fetchall()
        self.assertEqual([d[:2] for d in done], [("2023-09-18", "44-1"), ("2023-09-19", "44-1"),
                                                 ("2023-09-20", "44-1")])
        self.assertEqual({d[0]: d[4] for d in done}, {"2023-09-18": 1, "2023-09-19": 2, "2023-09-20": 2})
        self.assertEqual({d[0]: d[2] for d in done}["2023-09-19"], 0)
        # A sitting before --since is never read.
        self.assertFalse(any("2009" in u for u in fake.urls if "/speeches/" in u))
        self.assertEqual((r["sittings"], r["gaps"], r["left"], r["stopped"]), (3, 0, 0, False))

    def test_reading_stops_at_the_end_of_the_rubric_that_holds_them(self):
        conn = store()
        _, fake = run(self, conn)
        self.assertEqual(len(fake.speech_reads(SEPT18)), 1)
        self.assertEqual(len(fake.speech_reads(SEPT20)), 2)

    def test_stored_as_the_weekly_stores_them(self):
        conn = store()
        conn.row_factory = sqlite3.Row
        r, _ = run(self, conn)
        rows = {q["question_id"]: q for q in conn.execute("SELECT * FROM ca_questions")}
        self.assertEqual(sorted(rows), ["44-1/q-1600", "44-1/q-1602"])
        self.assertEqual(rows["44-1/q-1600"]["source"], "openparliament")
        self.assertEqual(rows["44-1/q-1600"]["date"], "2023-09-20")      # newest sitting first
        a = conn.execute("SELECT reader_version, status FROM pq_answers WHERE question_key='44-1/q-1600'"
                         ).fetchone()
        self.assertEqual(tuple(a), ("openparliament-1", "answered"))
        self.assertGreaterEqual(r["printed"], 3)

    def test_a_rerun_skips_finished_sittings_and_sessions(self):
        conn = store()
        run(self, conn)
        r, again = run(self, conn)
        self.assertEqual(again.urls, [])
        self.assertEqual((r["sittings"], r["left"]), (0, 0))

    def test_an_unreadable_sitting_is_a_gap_and_read_again_next_run(self):
        conn = store()
        r, _ = run(self, conn, FakeClient(self, failing={SEPT19}))
        self.assertEqual((r["sittings"], r["gaps"]), (2, 1))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM gaps WHERE feed=?", (op.FEED,)).fetchone()[0], 1)
        self.assertIsNone(conn.execute("SELECT 1 FROM ca_openparl_qbackfill WHERE sitting_date='2023-09-19'"
                                       ).fetchone())
        r, again = run(self, conn)
        self.assertEqual(r["sittings"], 1)
        self.assertEqual({dict(parse_qsl(urlsplit(u).query)).get("document") for u in again.urls
                          if "/speeches/" in u}, {SEPT19})

    def test_a_refusal_stops_the_run(self):
        conn = store()
        r, fake = run(self, conn, FakeClient(self, failing={SEPT20}, cause="HTTP Error 429: Too Many"))
        self.assertEqual((r["sittings"], r["gaps"], r["left"]), (0, 1, 3))
        self.assertEqual(len([u for u in fake.urls if "/speeches/" in u]), 1)
        self.assertFalse(any("43-2" in u for u in fake.urls))

    def test_the_clock_stops_it_cleanly_between_sittings(self):
        conn = store()
        r, fake = run(self, conn, budget=Clock(2))      # the session check, then one sitting
        self.assertEqual((r["sittings"], r["stopped"], r["left"], r["gaps"]), (1, True, 2, 0))
        r, _ = run(self, conn)
        self.assertEqual((r["sittings"], r["left"]), (2, 0))

    def test_a_house_answer_is_never_overwritten(self):
        conn = store()
        conn.execute("INSERT INTO ca_questions (question_id, kind, date, title, text, asker, url, areas, "
                     "tier) VALUES ('44-1/q-1600','written','2023-06-01','With regard to MAID',"
                     "'With regard to MAID: what?','Ana Ames','https://www.ourcommons.ca/x','[2]',1)")
        conn.execute("INSERT INTO pq_answers (cc, question_key, status, answer_text, answered, fetched_at, "
                     "checked_at, reader_version) VALUES ('ca','44-1/q-1600','answered','The House answer.',"
                     "'2023-09-18','2023-09-19','2023-09-19','1')")
        conn.commit()
        run(self, conn)
        a = conn.execute("SELECT answer_text, reader_version FROM pq_answers WHERE question_key='44-1/q-1600'"
                         ).fetchone()
        self.assertEqual(tuple(a), ("The House answer.", "1"))
        q = conn.execute("SELECT date, text, source FROM ca_questions WHERE question_id='44-1/q-1600'").fetchone()
        self.assertEqual(tuple(q), ("2023-06-01", "With regard to MAID: what?", None))

    def test_the_command_line_exits_3_on_gaps(self):
        import tempfile
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "s.db")
            fake = FakeClient(self, failing={SEPT19})
            with mock.patch.object(op, "make_client", return_value=fake):
                rc = op.main(["--db", path, "--backfill-questions", "--since", "2010-01-01",
                              "--minutes", "5", "--backfill-sessions", "44-1", "43-2"])
            self.assertEqual(rc, 3)
            with mock.patch.object(op, "make_client", return_value=FakeClient(self)):
                rc = op.main(["--db", path, "--backfill-questions", "--backfill-sessions", "44-1", "43-2"])
            self.assertEqual(rc, 0)


class JobTests(unittest.TestCase):

    def test_the_job_runs_the_backfill_and_publishes(self):
        src = open(os.path.join(ROOT, "jobs", "ca-questions-backfill.sh"), encoding="utf-8").read()
        self.assertIn("tools/ca_openparliament.py --backfill-questions", src)
        self.assertLess(src.index("--backfill-questions"), src.index("tools/db_state.py --push"))
        self.assertNotIn("launchd", src)
        self.assertFalse(os.path.exists(os.path.join(ROOT, "ops", "launchd",
                                                     "com.parlmonitor.ca-questions-backfill.plist")))


if __name__ == "__main__":
    unittest.main()


class FortyFifthParliamentTests(unittest.TestCase):
    """12 November 2026: the 45th Parliament's Hansard heads the returns
    "Questions Passed as Orders for Return" (singular), and the House's own
    pages hold no answer text, so a text the Hansard prints fills that gap."""

    def test_the_singular_returns_heading_is_read(self):
        for h2 in ("Questions Passed as Orders for Return", "Questions Passed as Orders for Returns",
                   "questions passed as order for return"):
            self.assertEqual(op.qa_section(h2), op.RETURNS, h2)
        self.assertEqual(op.qa_section("Questions on the Order Paper"), op.ORDER_PAPER)
        self.assertIsNone(op.qa_section("Petitions"))
        st = {"h2": "Questions Passed as Orders for Return", "h3": "Question No. 1416",
              "text": "Return tabled", "label": None, "slug": None, "procedural": False}
        got = op.written_questions([st])
        self.assertEqual([(g["number"], g["section"], g["returned"]) for g in got], [(1416, "return", True)])

    def house_row(self, conn, text=None):
        conn.execute("INSERT INTO ca_questions (question_id, kind, date, title, text, asker, url, areas, "
                     "tier) VALUES ('45-1/q-1600','written','2026-09-01','With regard to MAID',"
                     "'With regard to medical assistance in dying: what?','Ana Ames',"
                     "'https://www.ourcommons.ca/written-questions/45-1/q-1600','[2]',1)")
        conn.execute("INSERT INTO pq_answers (cc, question_key, status, answer_text, answered, ministry, refs, "
                     "fetched_at, checked_at, reader_version) VALUES ('ca','45-1/q-1600','answered',?,"
                     "'2026-11-04','Health Canada','[\"Q-1600\", \"8555-451-1600\"]','2026-11-05',"
                     "'2026-11-05','1')", (text,))
        conn.commit()

    def found(self, answer):
        return [{"number": 1600, "section": "answer", "asker": "Ms. Ana Ames", "slug": None,
                 "text": "With regard to medical assistance in dying: what?", "answerer": "Mr. Bo Bell",
                 "answer": answer, "returned": False, "listed": False, "url": "/debates/2026/11/4/x/"}]

    def test_a_house_answer_without_text_gains_the_printed_text_and_keeps_its_paper(self):
        conn = store()
        self.house_row(conn)
        op.store_written(conn, self.found("Mr. Speaker, the department holds no such data."), "45-1",
                         "2026-11-04", "2026-11-12")
        a = conn.execute("SELECT answer_text, refs, ministry, answered FROM pq_answers "
                         "WHERE question_key='45-1/q-1600'").fetchone()
        self.assertEqual(a[0], "Mr. Speaker, the department holds no such data.")
        self.assertIn("8555-451-1600", json.loads(a[1]))
        self.assertEqual((a[2], a[3]), ("Health Canada", "2026-11-04"))

    def test_a_house_answer_with_text_is_left_alone(self):
        conn = store()
        self.house_row(conn, "The House answer.")
        op.store_written(conn, self.found("Another text."), "45-1", "2026-11-04", "2026-11-12")
        a = conn.execute("SELECT answer_text, reader_version FROM pq_answers WHERE question_key='45-1/q-1600'"
                         ).fetchone()
        self.assertEqual(tuple(a), ("The House answer.", "1"))

    def test_a_return_does_not_touch_a_house_answer(self):
        conn = store()
        self.house_row(conn)
        f = self.found(None)
        f[0].update(section="return", returned=True)
        op.store_written(conn, f, "45-1", "2026-11-04", "2026-11-12")
        a = conn.execute("SELECT answer_text, reader_version FROM pq_answers WHERE question_key='45-1/q-1600'"
                         ).fetchone()
        self.assertEqual(tuple(a), (None, "1"))


class RefreshTests(unittest.TestCase):
    def test_refresh_reads_again_the_sittings_done_before_today(self):
        conn = store()
        run(self, conn)
        n = conn.execute("SELECT COUNT(*) FROM ca_openparl_qbackfill").fetchone()[0]
        self.assertGreater(n, 0)
        r, _ = run(self, conn)
        self.assertEqual(r["sittings"], 0)
        # Same day: nothing forgotten, so a stopped refresh carries on.
        self.assertEqual(op.forget_done(conn, SESSIONS, TODAY), 0)
        self.assertEqual(op.forget_done(conn, SESSIONS, "2026-10-23"), n)
        r, _ = run(self, conn)
        self.assertEqual(r["sittings"], n)
