"""The same-day debate read beyond NL, CH, FR and BE (21 October 2026, UK-parity
package 10): Ireland through src/ie_live.py (the Oireachtas record file in the
API's shape, classified by tools/ie_debates.py's own rule) and Italy's walk from
an empty scratch store (tools/it_chamber.walk_start). No network: a fake client
answers with a small Akoma Ntoso record."""

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_live as cl  # noqa: E402
from src import ie_live  # noqa: E402
from src.http import FetchError  # noqa: E402

QUIET = lambda *a, **k: None  # noqa: E731
DAY = "2026-10-21"
LONG = ("This Bill would remove the remaining safeguards in our abortion law and the "
        "Government must not accept it. ") * 4

AKN = """<akomaNtoso xmlns="http://docs.oasis-open.org/legaldocml/ns/akn/3.0/CSD13">
  <debate name="Official Report">
    <meta>
      <identification source="#debates">
        <FRBRWork><FRBRauthor as="#author" href="/ie/oireachtas/house/dail/34"/></FRBRWork>
      </identification>
      <references source="#debates">
        <TLCPerson eId="MaryMurphy" href="/ie/oireachtas/member/id/Mary-Murphy.D.2020-02-08" showAs="Mary Murphy"/>
        <TLCPerson eId="SeanKelly" href="/ie/oireachtas/member/id/Sean-Kelly.D.2016-10-03" showAs="Sean Kelly"/>
        <TLCPerson eId="AnnByrne" href="/ie/oireachtas/member/id/Ann-Byrne.D.2024-11-29" showAs="Ann Byrne"/>
        <TLCPerson eId="Chair" href="/ie/oireachtas/member/id/Pat-Chair.D.2011-03-09" showAs="Pat Chair"/>
      </references>
    </meta>
    <debateBody>
      <debateSection name="debate" eId="dbsect_4">
        <heading>Health (Termination of Pregnancy) (Amendment) Bill 2026: Second Stage</heading>
        <speech by="#Chair" as="#Ceann_Comhairle" eId="spk_1"><from>An Ceann Comhairle</from><p>I call Deputy Murphy.</p></speech>
        <speech by="#MaryMurphy" eId="spk_2"><from>Deputy Mary Murphy</from><p>{0}</p></speech>
        <speech by="#SeanKelly" eId="spk_3"><from>Deputy Sean Kelly</from><p>{0}</p></speech>
        <speech by="#AnnByrne" eId="spk_4"><from>Deputy Ann Byrne</from><p>{0}</p></speech>
        <debateSection name="debate" eId="dbsect_5">
          <heading>Road Traffic Bill 2026: Committee Stage</heading>
          <speech by="#SeanKelly" eId="spk_5"><from>Deputy Sean Kelly</from><p>I move amendment No. 3 on speed limits.</p></speech>
        </debateSection>
      </debateSection>
      <debateSection name="question" eId="dbsect_6">
        <heading>Priority Questions</heading>
        <speech by="#AnnByrne" eId="spk_6"><from>Deputy Ann Byrne</from><p>{0}</p></speech>
      </debateSection>
    </debateBody>
  </debate>
</akomaNtoso>""".format(LONG)


class FakeClient:
    def __init__(self, pages):
        self.pages, self.asked = pages, []

    def get_text(self, url, feed, slug, **k):
        self.asked.append(url)
        if url in self.pages:
            return self.pages[url]
        raise FetchError(url, feed, slug, 1, Exception("HTTP Error 403: Forbidden"))


class IrelandTests(unittest.TestCase):
    def test_record_in_the_api_shape(self):
        rec = ie_live.record_from_akn(AKN, "dail", DAY)["debateRecord"]
        self.assertEqual(rec["house"]["houseNo"], "34")
        self.assertTrue(rec["uri"].endswith("/debateRecord/dail/2026-10-21/debate/main"))
        ids = [s["debateSection"]["debateSectionId"] for s in rec["debateSections"]]
        self.assertEqual(ids, ["dbsect_4", "dbsect_5", "dbsect_6"])
        first = rec["debateSections"][0]["debateSection"]
        # A nested section's speeches are its own, not its parent's.
        self.assertEqual(len(first["text"]), 4)
        self.assertEqual(first["text"][1]["speaker"]["memberCode"], "Mary-Murphy.D.2020-02-08")
        self.assertTrue(first["text"][1]["text"].startswith("Deputy Mary Murphy "))

    def test_day_read_through_the_live_module(self):
        client = FakeClient({ie_live.RECORD.format("dail", DAY): AKN})
        speeches, docs, gaps = cl.read_day("ie", DAY, client, store=None, log=QUIET)
        self.assertEqual(docs, 1)                      # the Seanad's 403 is "nothing yet"
        self.assertEqual(gaps, [])
        self.assertEqual(len(client.asked), 2)
        rows = cl.debates(speeches)
        self.assertEqual(len(rows), 1)                 # PQs skipped, the chair and road traffic off our ground
        d = rows[0]
        self.assertEqual(d["chamber"], "Dáil")
        self.assertEqual(d["debate_id"], "dail/2026-10-21/dbsect_4")
        self.assertEqual(sorted(d["speakers"]), ["Ann Byrne", "Mary Murphy", "Sean Kelly"])
        self.assertTrue(d["areas"])
        self.assertTrue(d["url"].endswith("/debate/dail/2026-10-21/4/"))

    def test_other_failures_are_gaps(self):
        class Broken(FakeClient):
            def get_text(self, url, feed, slug, **k):
                raise FetchError(url, feed, slug, 4, Exception("HTTP Error 503: Service Unavailable"))
        speeches, docs, gaps = cl.read_day("ie", DAY, Broken({}), store=None, log=QUIET)
        self.assertEqual((speeches, docs), ([], 0))
        self.assertEqual(len(gaps), 2)
        self.assertIn("503", gaps[0])

    def test_feed_written_for_ireland(self):
        client = FakeClient({ie_live.RECORD.format("dail", DAY): AKN})
        read = cl.day_read("ie", DAY, client, store=None, key=3, log=QUIET)
        self.assertIn("KEY DEBATE: ie | Dáil | Health (Termination", read["text"])
        with tempfile.TemporaryDirectory() as tmp:
            path = cl.write_feed(cl.feed_record("ie", DAY, read, key=3), tmp)
            with open(path, encoding="utf-8") as fh:
                rec = json.load(fh)
        self.assertEqual(rec["key"]["speakers"], 3)
        self.assertTrue(rec["live"])
        # Names never reach the feed.
        self.assertNotIn("Murphy", json.dumps(rec))

    def test_no_live_read_for_ireland(self):
        spec = __import__("importlib").util.spec_from_file_location(
            "cld", os.path.join(ROOT, "tools", "country_live_debate.py"))
        mod = __import__("importlib").util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            mod.main(["ie"])


class ItalyWalkTests(unittest.TestCase):
    def setUp(self):
        self.it = cl.collector("it")

    def run_with(self, by_since, known=None):
        it = self.it
        asked = []

        class Run:
            since = "2026-10-20"
            gaps = []

            def gap(self, d):
                self.gaps.append(d)

        def fake(run, query, slug):
            asked.append(slug)
            for since, nums in by_since.items():
                if it.compact(since) in query:
                    return [{"s": "http://dati.camera.it/ocd/seduta.rdf/s19_{0}".format(n)} for n in nums]
            return []
        old = it.sparql
        it.sparql = fake
        try:
            return it.walk_start(Run(), known or {}), asked
        finally:
            it.sparql = old

    def test_votes_in_the_window_win(self):
        (start, voted), asked = self.run_with({"2026-10-20": [729, 730]})
        self.assertEqual((start, voted), (729, [729, 730]))
        self.assertEqual(len(asked), 1)

    def test_empty_store_starts_from_the_newest_earlier_vote(self):
        (start, voted), asked = self.run_with({"2026-09-29": [726, 727]})
        self.assertEqual((start, voted), (727, []))
        self.assertEqual(len(asked), 2)

    def test_known_sittings_need_no_second_query(self):
        (start, voted), asked = self.run_with({}, known={728: ("2026-10-19", "read")})
        self.assertEqual(start, 728)
        self.assertEqual(len(asked), 1)

    # 25 October 2026 (Chris: "fix the 13 readers that stored nothing"): the IT
    # weekly of 24 October stored no speech because the sittings query failed.

    def failing_run(self, divisions=()):
        import sqlite3
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE it_divisions (division_key TEXT, chamber TEXT, "
                     "legislature INTEGER, sitting INTEGER, date TEXT)")
        conn.executemany("INSERT INTO it_divisions VALUES (?,?,?,?,?)", divisions)

        class Run:
            since = "2026-09-01"

            def __init__(self):
                self.conn, self.gaps = conn, []

            def gap(self, d):
                self.gaps.append(d)
        return Run()

    def walk_failing(self, run):
        it = self.it

        def fake(run, query, slug):
            raise FetchError("https://dati.camera.it/sparql?query=" + "x" * 300, "it-chamber",
                             slug, 4, "HTTP Error 504: Gateway Time-out")
        old = it.sparql
        it.sparql = fake
        try:
            return it.walk_start(run, {})
        finally:
            it.sparql = old

    def test_a_failed_query_falls_back_to_the_stores_camera_votes(self):
        run = self.failing_run([("camera-vs19_731_001", "camera", 19, 731, "2026-10-22"),
                                ("camera-vs19_706_001", "camera", 19, 706, "2026-09-09"),
                                ("camera-vs19_705_001", "camera", 19, 705, "2026-08-06"),
                                ("senato-19-467-1", "senato", 19, 467, "2026-10-15")])
        self.assertEqual(self.walk_failing(run), (706, [706, 731]))
        self.assertIn("HTTP Error 504", run.gaps[0])

    def test_a_failed_query_and_an_empty_store_find_nothing(self):
        run = self.failing_run()
        self.assertEqual(self.walk_failing(run), (None, []))
        self.assertEqual(len(run.gaps), 2)

    def test_the_query_is_scoped_to_the_legislature(self):
        q = self.it.q_sittings("2026-09-01")
        self.assertIn("repubblica_19>", q)
        self.assertIn('"20260901"', q)
        self.assertIn("repubblica_17>", self.it.q_sittings("2014-01-01", 17))

    def test_votes_before_the_window_are_dropped(self):
        rows = [{"s": "s19_702", "date": "20260803"}, {"s": "s19_706", "date": "20260909"},
                {"s": "s19_707"}]
        self.assertEqual([r["s"] for r in self.it._in_window(rows, "2026-09-01")],
                         ["s19_706", "s19_707"])


if __name__ == "__main__":
    unittest.main()
