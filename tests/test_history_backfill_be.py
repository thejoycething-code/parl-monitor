"""Belgium's speeches and questions from earlier legislatures (23 October
2026: Chris, "backfill everyone back to 2010"). No network."""

import os
import sqlite3
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import be_chamber  # noqa: E402


class BelgiumTests(unittest.TestCase):
    def test_the_current_legislatures_questions_still_search_the_main_site(self):
        client = mock.Mock()
        client.get_bytes.return_value = b""
        run = mock.Mock(term=None, since="2026-10-01", until=None, today="2026-10-23",
                        client=client)
        be_chamber.questions(run)
        urls = [c[0][0] for c in client.get_bytes.call_args_list]
        self.assertTrue(urls and all(u.startswith("https://www.lachambre.be/") for u in urls))

    def test_speeches_list_the_legislature(self):
        client = mock.Mock()
        client.get_bytes.side_effect = [b'<a href="/doc/PCRI/html/53/ip001x.html">1</a>',
                                        be_chamber.FetchError("u", "f", "s", 1, "stop")]
        run = mock.Mock(term="53", since="2010-07-05", until="2014-05-25", today="2026-10-23",
                        client=client, conn=sqlite3.connect(":memory:"), dry_run=True)
        # No archived records, whatever this clone's data/raw holds (15 November
        # 2026: the Mini's deploy lane had the 53rd's pages archived, so the
        # listing request this test pins was never made).
        with mock.patch.object(be_chamber.cs, "read_state", return_value=(None, None)), \
                mock.patch.object(be_chamber, "archived_records", return_value={}):
            run.out_of_time.return_value = False
            be_chamber.speeches(run)
        self.assertTrue(client.get_bytes.call_args_list[0][0][0].endswith("&legislat=53"))
        self.assertIn("/53/ip001x.html", client.get_bytes.call_args_list[1][0][0])




FIX = os.path.join(ROOT, "tests", "fixtures", "be")


def _fix(name):
    with open(os.path.join(FIX, name), "rb") as fh:
        return fh.read()


class OpenDataClient:
    """data.lachambre.be as read on 13 November 2026 (tests/fixtures/be/qrva_od_*)."""

    def __init__(self, fail=(), xml=True):
        self.asked, self.fail, self.xml = [], set(fail), xml

    def get_bytes(self, url, feed, slug, archive=True, headers=None):
        self.asked.append(url)
        if "www.lachambre.be" in url:
            raise AssertionError("the main site was asked: " + url)
        for f in self.fail:
            if f in url:
                raise be_chamber.FetchError(url, feed, slug, 403, "refused")
        # The service answers in the first type the Accept names (14 November
        # 2026: our client's default put JSON first, and every reply was JSON).
        accept = (headers or {}).get("Accept", "application/json, text/xml")
        if not self.xml or not accept.split(",")[0].strip().endswith("/xml"):
            return b'{"start":0,"total":25336,"items":[{"SDOCNAME":"55--12-2338-2023202422771"}]}'
        if "/v0/qrva?leg=55&start=0" in url:
            return _fix("qrva_od_list_55.xml")
        if url.endswith("/v0/qrva/55-B101-6-1861-2022202318054"):
            return _fix("qrva_od_55-B101-6-1861.xml")
        if url.endswith("/v0/qrva/55--12-2338-2023202422771"):
            return _fix("qrva_od_55--12-2338.xml")
        raise AssertionError("unexpected request " + url)

    def set_host_throttle(self, host, seconds):
        pass


class OpenDataQuestionTests(unittest.TestCase):
    """An earlier legislature's questions from the open data (13 November
    2026): the main site's firewall refused our crawl of the 55th."""

    def _run(self, client, budget=900):
        from src import chamber_store as cs, db, drain
        conn = db.init_db(db.connect(":memory:"))
        run = cs.Run("be", conn, client, "2026-11-13", "2019-06-20", drain.Budget(budget),
                     cs.load_taxonomies("be"), log=lambda *_: None)
        run.term, run.until = "55", "2024-06-09"
        return conn, run

    def test_reads_the_list_and_only_the_record_of_a_question_on_our_ground(self):
        client = OpenDataClient()
        conn, run = self._run(client)
        be_chamber.questions(run)
        self.assertEqual(client.asked, [
            "https://data.lachambre.be/v0/qrva?leg=55&start=0",
            "https://data.lachambre.be/v0/qrva/55-B101-6-1861-2022202318054"])
        row = [tuple(r) for r in conn.execute(
            "SELECT question_id, date, title, asker, party, answered, url, areas FROM be_questions")]
        self.assertEqual(len(row), 1)
        qid, date, title, asker, party, answered, url, areas = row[0]
        # The main site's key and page: legislature, DEPTNUM, QUESTNUM.
        self.assertEqual((qid, date, title), ("55-1320-1861", "2022-12-09", "Euthanasie."))
        self.assertEqual((asker, party, answered), ("Melissa Depraetere", "Voorui", "yes"))
        self.assertTrue(url.startswith("https://www.lachambre.be/kvvcr/showpage.cfm?section=qrva&language=nl"))
        self.assertIn("dossierID=55-B101-1320-1861-2022202318054.xml", url)
        self.assertIn("2", areas)
        a = tuple(conn.execute("SELECT status, answered, language, refs, answer_text, asker_id "
                               "FROM pq_answers WHERE cc='be' AND question_key='55-1320-1861'").fetchone())
        self.assertEqual(a[:3], ("answered", "2023-02-14", "nl"))
        self.assertIn("od:55-B101-6-1861-2022202318054", a[3])
        self.assertTrue(a[4].startswith("Het antwoord op deze vraag werd rechtstreeks"))
        self.assertEqual(a[5], "07494")

    def test_a_page_read_whole_is_not_asked_again_and_a_stored_question_not_read_again(self):
        client = OpenDataClient()
        conn, run = self._run(client)
        be_chamber.questions(run)
        self.assertEqual(tuple(conn.execute("SELECT status FROM be_record_reads WHERE doc_id="
                                            "'qrva-od:55:0'").fetchone()), ("read",))
        again = OpenDataClient()
        run.client = again
        be_chamber.questions(run)
        # The first page is asked for the total; the stored question's record is not.
        self.assertEqual(again.asked, ["https://data.lachambre.be/v0/qrva?leg=55&start=0"])

    def test_a_json_reply_is_a_gap_not_an_empty_list(self):
        client = OpenDataClient(xml=False)
        conn, run = self._run(client)
        be_chamber.questions(run)
        self.assertEqual(client.asked, ["https://data.lachambre.be/v0/qrva?leg=55&start=0"])
        self.assertIsNone(conn.execute("SELECT 1 FROM be_record_reads WHERE doc_id="
                                       "'qrva-od:55:0'").fetchone())
        self.assertGreater(run.gaps, 0)

    def test_a_refused_record_leaves_the_page_unread_for_the_next_run(self):
        client = OpenDataClient(fail=("/v0/qrva/55-B101",))
        conn, run = self._run(client)
        be_chamber.questions(run)
        self.assertIsNone(conn.execute("SELECT 1 FROM be_record_reads WHERE doc_id="
                                       "'qrva-od:55:0'").fetchone())
        self.assertEqual(tuple(conn.execute("SELECT COUNT(*) FROM be_questions").fetchone()), (0,))
        self.assertGreater(run.gaps, 0)

    def test_a_recheck_asks_the_open_data_by_the_kept_id_never_the_main_site(self):
        from src import pq_answers_be as pqa
        client = OpenDataClient()
        conn, run = self._run(client)
        be_chamber.questions(run)
        rows = pqa.BelgiumReader(client).candidates(conn)
        self.assertEqual([r["key"] for r in rows], ["55-1320-1861"])
        client.asked.clear()
        a = pqa.BelgiumReader(client).fetch(rows[0])
        self.assertEqual(client.asked, ["https://data.lachambre.be/v0/qrva/55-B101-6-1861-2022202318054"])
        self.assertEqual((a.status, a.answered), ("answered", "2023-02-14"))

    def test_an_unanswered_record(self):
        from src import pq_answers_be as pqa
        doc = pqa.od_fields(_fix("qrva_od_55--12-2338.xml"))
        self.assertEqual(pqa.od_key(doc), "55-1192-2338")
        self.assertEqual(pqa.od_page_id(doc), "55-Bxxx-1192-2338-2023202422771")
        a = pqa.od_answer(doc, "U")
        self.assertEqual((a.status, a.due, a.language, a.asker_id), ("unanswered", "2024-05-06", "fr", "06383"))
        self.assertTrue(a.question_text.startswith("Dans le cadre d'affaires pénales"))
        self.assertIsNone(pqa.od_id_of(["55-1192-2338", "55-B134-1360-2536-2023202424147"]))
        self.assertEqual(pqa.od_id_of(a.refs), "55--12-2338-2023202422771")

if __name__ == "__main__":
    unittest.main()
