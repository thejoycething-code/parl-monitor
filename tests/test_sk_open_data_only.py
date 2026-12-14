"""Slovakia, open data only (21 October 2026).

www.nrsr.sk has answered programs with a BunkerWeb bot check since 20
October 2026; on 21 October the Kancelária NR SR's ICT director wrote that
programs may read the /opendata/ section only. src/robots_guard.OWNER_SCOPES
records that, and every other www.nrsr.sk URL is refused before it is
asked. These tests hold the guard to it (first URL, redirect hop, probe),
and hold the Slovak readers to asking once and recording ONE gap rather than
a refusal per vote, keeping every key and shape so history continues. No
network.
"""

import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, robots_guard as rg  # noqa: E402
from src import pq_answers_sk as pqsk  # noqa: E402
from src.http import RobotsRefused  # noqa: E402
import sk_rollcalls as skr  # noqa: E402
from robots_fakes import guarded_api  # noqa: E402
import test_sk_rollcalls as base  # noqa: E402

VOTE = "https://www.nrsr.sk/web/Default.aspx?sid=schodze/hlasovanie/hlasklub&ID=56965"
VOTINGS = "https://www.nrsr.sk/opendata/1/sk/Voting/Votings?termNr=9"
quiet = lambda *a, **k: None  # noqa: E731


class Inner:
    """Records every URL that reaches the network side."""

    def __init__(self):
        self.asked = []

    def get_text(self, url, feed, slug, *a, **k):
        self.asked.append(url)
        return "[]"

    get_bytes = get_text

    def get_json(self, url, feed, slug, *a, **k):
        self.asked.append(url)
        return []


class ScopeTests(unittest.TestCase):

    def test_the_web_pages_are_refused_and_the_open_data_is_not(self):
        self.assertIn("/opendata/ only", rg.scope_refusal(VOTE))
        self.assertIsNone(rg.scope_refusal(VOTINGS))

    def test_any_scheme_and_the_bare_host(self):
        self.assertTrue(rg.scope_refusal("http://www.nrsr.sk/web/Dynamic/Download.aspx?DocID=1"))
        self.assertTrue(rg.scope_refusal("https://nrsr.sk/web/"))
        self.assertTrue(rg.scope_refusal("https://WWW.NRSR.SK/robots.txt"))

    def test_the_video_archive_is_held_to_the_scope_too(self):
        # 14 December 2026 (KNR-REINF-5875/2026): no automated reading of the
        # NR SR's web pages, no exceptions; tv.nrsr.sk was never fetched.
        self.assertTrue(rg.scope_refusal("https://tv.nrsr.sk/archiv/schodza/9/61"))

    def test_other_hosts_are_not_governed(self):
        self.assertIsNone(rg.scope_refusal("https://api-gateway.slov-lex.sk/internal/x"))

    def test_the_grant_is_recorded(self):
        sc = [s for s in rg.OWNER_SCOPES if "www.nrsr.sk" in s.hosts][0]
        self.assertEqual(sc.date, "2026-10-21")
        self.assertIn("Fajkus", sc.granted_by)
        self.assertEqual(sc.paths, ("/opendata/",))

    def test_a_refused_url_is_never_requested_and_robots_never_asked(self):
        inner = Inner()
        client, serving = guarded_api(inner, {}, "sk-rollcalls")
        with self.assertRaises(RobotsRefused) as cm:
            client.get_text(VOTE, "sk-rollcalls", "vote-56965")
        self.assertFalse(cm.exception.host_skipped)
        self.assertEqual(inner.asked, [])
        self.assertEqual(serving.robots_asked, [])
        self.assertFalse(client.allowed(VOTE))

    def test_the_open_data_still_passes_unasked(self):
        inner = Inner()
        client, serving = guarded_api(inner, {}, "sk-rollcalls")
        client.get_json(VOTINGS, "sk-rollcalls", "votings-9")
        self.assertEqual(inner.asked, [VOTINGS])
        self.assertEqual(serving.robots_asked, [])

    def test_nothing_overrides_a_scope(self):
        """Not a documented API prefix, not a written permission."""
        perm = rg.Permission(("https://www.nrsr.sk/web/",), "someone", "2026-10-21", "x", "y")
        inner = Inner()
        client = rg.GuardedClient(base.FakeClient(), "t", log=quiet,
                                  exempt=("https://www.nrsr.sk/",), permissions=(perm,))
        client._client = inner
        with self.assertRaises(RobotsRefused):
            client.get_text(VOTE, "t", "s")
        self.assertEqual(inner.asked, [])

    def test_a_redirect_into_the_web_pages_is_refused(self):
        inner = Inner()
        client, _serving = guarded_api(inner, {}, "sk-rollcalls")
        refused = client.robots.redirect_refusal(VOTE, VOTINGS)
        self.assertTrue(refused)
        self.assertIn("redirected from " + VOTINGS, refused[0])
        self.assertIsNone(client.robots.redirect_refusal(VOTINGS, VOTINGS))

    def test_the_probes_are_held_to_it_too(self):
        self.assertTrue(rg.probe_refusal(VOTE))


class ScopedClient(base.FakeClient):
    """The rollcall test's fixtures, behind the owner's scope."""

    def __init__(self):
        super().__init__()
        self.texts = []

    def scope_refusal(self, url):
        return rg.scope_refusal(url)

    def get_text(self, url, feed, slug, archive=True):
        self.texts.append(url)
        return super().get_text(url, feed, slug, archive)


class CollectorTests(unittest.TestCase):

    def setUp(self):
        self.conn = base.memdb()
        self.client = ScopedClient()
        self.lines = []

    def collect(self):
        tax = skr.empty_taxonomy()
        skr.pull_members(self.conn, self.client, base.TODAY)
        skr.pull_bills(self.conn, self.client, base.TODAY, tax=tax, wl=base.WL)
        skr.pull_votings(self.conn, self.client, base.TODAY, tax=tax, wl=base.WL)
        skr.pull_interpellations(self.conn, self.client, base.TODAY, tax=tax, wl=base.WL)

    def test_the_open_data_is_read_as_before(self):
        self.collect()
        n = lambda t: self.conn.execute("SELECT COUNT(*) FROM " + t).fetchone()[0]  # noqa: E731
        self.assertGreater(n("sk_members"), 0)
        self.assertGreater(n("sk_bills"), 0)
        self.assertGreater(n("sk_divisions"), 0)
        self.assertGreater(n("sk_interpellations"), 0)

    def test_no_vote_page_is_asked_and_the_owed_votes_are_one_gap(self):
        self.collect()
        owed = len(skr.pending_positions(self.conn, 9, everything=True))
        read, gaps = skr.pull_positions(self.conn, self.client, base.TODAY, everything=True,
                                        log=self.lines.append)
        self.assertEqual((read, gaps), (0, 1))
        self.assertEqual(self.client.texts, [])
        rows = [r[0] for r in self.conn.execute(
            "SELECT detail FROM gaps WHERE feed='sk-rollcalls'")]
        self.assertEqual(len(rows), 1)
        self.assertIn("positions of {0} vote(s) not read".format(owed), rows[0])
        self.assertIn("no per-member positions", rows[0])
        self.assertTrue(self.lines[0].startswith("  [gap] "))
        # Still owed, so the drain resumes the day a route opens.
        self.assertEqual(len(skr.pending_positions(self.conn, 9, everything=True)), owed)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM sk_votes").fetchone()[0], 0)

    def test_nothing_owed_is_no_gap(self):
        self.collect()
        self.conn.execute("UPDATE sk_divisions SET positions_at='2026-10-12'")
        self.assertEqual(skr.pull_positions(self.conn, self.client, base.TODAY, everything=True,
                                            log=self.lines.append), (0, 0))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM gaps").fetchone()[0], 0)

    def test_no_print_page_is_asked_and_the_owed_prints_are_one_gap(self):
        self.collect()
        owed = len(skr.document_candidates(self.conn, 9))
        self.assertGreater(owed, 0)
        got = skr.read_documents(self.conn, self.client, base.TODAY, tax=skr.empty_taxonomy(),
                                 wl=base.WL, log=self.lines.append)
        self.assertEqual(got, (0, 0, 1))
        self.assertEqual(self.client.texts, [])
        detail = self.conn.execute("SELECT detail FROM gaps").fetchone()[0]
        self.assertIn("documents of {0} print(s) not read".format(owed), detail)
        self.assertEqual(len(skr.document_candidates(self.conn, 9)), owed)

    def test_a_client_without_scopes_reads_the_pages_as_before(self):
        """The old path is intact for the day the scope widens."""
        self.client = base.FakeClient()
        self.collect()
        read, _gaps = skr.pull_positions(self.conn, self.client, base.TODAY, log=quiet)
        self.assertEqual(read, 1)


class ScopedPqClient(object):
    def __init__(self):
        self.pages = {pqsk.OPENDATA + "Interpellation/Interpellations?termNr=9": RECORDS,
                      pqsk.OPENDATA + "MP/MembersOfParliament?termNr=9":
                          [{"mpId": 1150, "personKey": "Lucia.Plavakova"},
                           {"mpId": 1200, "personKey": "Marian.Caucik"}]}
        self.asked = []

    def scope_refusal(self, url):
        return rg.scope_refusal(url)

    def get_json(self, url, *a, **k):
        self.asked.append(url)
        return self.pages[url]

    def get_text(self, url, *a, **k):
        raise AssertionError("asked for " + url)

    get_bytes = get_text


RECORDS = [
    {"id": 4016, "termNr": 9, "description": "vo veci úpravy práv a povinností párov rovnakého pohlavia",
     "registrationNrInt": "KNR-ODOS-3758/2026-331", "questionerPersonKey": "Lucia.Plavakova",
     "questionerPersonName": "Plaváková, Lucia", "submissionDateInt": "2026-08-13T00:00:00",
     "expeditionDateInt": "2026-08-14T00:00:00", "answerDeliveryDate": "2026-09-17T00:00:00",
     "answerRegNumber": "KNR-ODOS-3758/2026-362", "answerBillNr": "1410",
     "respondentPersonName": "Susko, Boris", "respondentPostName": "minister spravodlivosti SR",
     "addresseePostName": "minister spravodlivosti SR", "isAnswerSatisfactory": False},
    {"id": 4043, "termNr": 9, "description": "vo veci postupu príslušníkov Policajného zboru",
     "questionerPersonKey": "Marian.Caucik", "questionerPersonName": "Čaučík, Marián",
     "submissionDateInt": "2026-10-15T00:00:00", "expeditionDateInt": "2026-10-16T00:00:00",
     "answerDeliveryDate": None},
]


class InterpellationAnswerTests(unittest.TestCase):

    def test_answered_from_the_open_data_with_no_text(self):
        client = ScopedPqClient()
        a = pqsk.SlovakiaReader(client).fetch({"key": "int:4016", "int_id": 4016})
        self.assertEqual(a.status, "answered")
        self.assertEqual(a.answered, "2026-09-17")
        self.assertEqual(a.ministry, "minister spravodlivosti SR")
        self.assertEqual(a.answered_by, "Susko, Boris")
        self.assertEqual(a.asker_id, "1150")
        self.assertIsNone(a.answer_text)
        self.assertIsNone(a.question_text)
        self.assertIn("answer print 1410", a.refs)
        self.assertIn("KNR-ODOS-3758/2026-362", a.refs)
        self.assertTrue(any(r.startswith("text not read: www.nrsr.sk lets programs read /opendata/")
                            for r in a.refs))
        self.assertEqual(a.url, pqsk.WEB.format(4016))   # the link for a person, never fetched
        self.assertTrue(all("/opendata/" in u for u in client.asked))

    def test_unanswered_from_the_open_data_with_its_due_date(self):
        a = pqsk.SlovakiaReader(ScopedPqClient()).fetch({"key": "int:4043", "int_id": 4043})
        self.assertEqual(a.status, "unanswered")
        self.assertEqual(a.due, "2026-11-15")
        self.assertEqual(a.asker_id, "1200")

    def test_an_answered_row_without_text_is_rechecked(self):
        """pq_answers re-reads an answered row with no text, so the text is
        read once a route opens; the stored row is the same shape."""
        from src import pq_answers
        src = open(pq_answers.__file__, encoding="utf-8").read()
        self.assertIn('a.status == "answered" and not a.answer_text and _due_for_recheck', src)

    def test_the_edition_line_says_answered_by_whom(self):
        conn = db.init_db(db.connect(":memory:"))
        conn.execute("INSERT INTO sk_interpellations (int_id, term, subject, submitted, areas) "
                     "VALUES (4016, 9, ?, '2026-08-13', '[9]')", (RECORDS[0]["description"],))
        from src import pq_answers
        out = pq_answers.run(conn, pqsk.SlovakiaReader(ScopedPqClient()), log=quiet,
                             record_gaps=False)
        self.assertEqual([o.status for o in out], ["answered"])
        self.assertIsNone(out[0].gap)


if __name__ == "__main__":
    unittest.main()
