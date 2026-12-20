"""EU 9th-term roll calls from the minutes' RCV annex (tools/eu_rcv.py).

Fixtures: the annex record of 5 July 2022 and its English XML cut to its
first two roll calls (the Digital Services Act provisional agreement, Am 564,
which matches area 7, and the next vote)."""

import gzip
import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, filter as filt  # noqa: E402
from src.http import FetchError  # noqa: E402
import eu_rcv  # noqa: E402

FX = os.path.join(ROOT, "tests", "fixtures", "eu")
TAX = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
WL = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))


def fx(name):
    with gzip.open(os.path.join(FX, name), "rb") as fh:
        return fh.read()


RECORD = json.loads(fx("rcv-record-2022-07-05.json.gz"))
XML = fx("rcv-2022-07-05-en.xml.gz")


class Client:
    def __init__(self, missing=()):
        self.asked, self.missing = [], set(missing)

    def get_json(self, url, feed, slug, **kw):
        self.asked.append(url)
        if any(d in url for d in self.missing):
            raise FetchError(url, feed, slug, 1, "HTTP Error 404: Not Found")
        return RECORD

    def get_bytes(self, url, feed, slug, **kw):
        self.asked.append(url)
        assert "www.europarl" not in url, "the doceo host is never asked"
        return XML


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    return conn


class ParseTests(unittest.TestCase):
    def test_the_english_xml_is_found_on_the_open_data_host(self):
        url = eu_rcv.best_xml(RECORD)
        self.assertTrue(url.startswith("https://data.europarl.europa.eu/distribution/"), url)
        self.assertTrue(url.endswith("_en.xml"), url)

    def test_each_roll_call_has_its_label_tallies_and_members(self):
        votes = eu_rcv.parse_rcv(XML)
        self.assertEqual(len(votes), 2)
        dsa = votes[0]
        self.assertEqual(dsa["identifier"], "146649")
        self.assertTrue(dsa["label"].startswith("Digital Services Act - A9-0356/2021"))
        self.assertEqual(dsa["counts"], {"favor": 539, "against": 54, "abstention": 30})
        for pos, n in dsa["counts"].items():
            self.assertEqual(len(dsa["members"][pos]), n, pos)
        self.assertIn("197478", dsa["members"]["favor"])       # Berg (ECR), by PersId


class InheritTests(unittest.TestCase):
    def test_an_annex_label_inherits_its_adopted_texts_areas_by_its_title_part(self):
        conn = store()
        conn.execute("INSERT INTO eu_texts (identifier, date, title, areas, matched_terms, tier, "
                     "first_seen, last_seen, body_read) VALUES ('TA-9-2021-0315', '2021-06-24', "
                     "'25th anniversary of the International Conference on Population and "
                     "Development (ICPD25) (Nairobi Summit)', '[1, 2]', '[\"SRHR\"]', 1, "
                     "'2026-12-15', '2026-12-15', '2026-12-15')")
        label = ("25th anniversary of the International Conference on Population and Development "
                 "(ICPD25) (Nairobi Summit) - B9-0360/2021 - \u00a7 5")
        got = eu_rcv.classify(conn, TAX, WL, label, "2021-06-24")
        self.assertEqual(got, ([1, 2], ["SRHR"], 1, "TA-9-2021-0315"))
        self.assertIsNone(eu_rcv.classify(conn, TAX, WL, "Something else - B9-0001/2021 - Am 1",
                                          "2021-06-24"))


class PullTests(unittest.TestCase):
    def test_only_our_ground_is_stored_with_every_position(self):
        conn = store()
        read, seen, stored, positions, gaps, done = eu_rcv.pull(
            conn, Client(), ["2022-07-05"], "2026-12-10", tax=TAX, wl=WL, log=lambda *a: None)
        self.assertEqual((read, seen, gaps, done), (1, 2, 0, True))
        rows = conn.execute("SELECT vote_id, sitting_id, favor, against, abstention, outcome "
                            "FROM eu_divisions").fetchall()
        self.assertIn(("RCV-9-2022-07-05-146649", "MTG-PL-2022-07-05", 539, 54, 30, None), rows)
        self.assertEqual(len(rows), stored)
        n = conn.execute("SELECT COUNT(*) FROM eu_votes WHERE vote_id='RCV-9-2022-07-05-146649'"
                         ).fetchone()[0]
        self.assertEqual(n, 623)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM eu_votes").fetchone()[0], positions)

    def test_a_sitting_with_no_annex_and_a_sitting_already_held_are_skipped(self):
        conn = store()
        conn.execute("INSERT INTO eu_divisions (vote_id, sitting_id, date, first_seen, last_seen) "
                     "VALUES ('MTG-PL-2024-01-16-DEC-1', 'MTG-PL-2024-01-16', '2024-01-16', 'x', 'x')")
        client = Client(missing={"2019-07-03"})
        read, seen, stored, positions, gaps, done = eu_rcv.pull(
            conn, client, ["2019-07-03", "2024-01-16"], "2026-12-10", tax=TAX, wl=WL,
            log=lambda *a: None)
        self.assertEqual((read, gaps, done), (0, 0, True))
        self.assertFalse(any("2024-01-16" in u for u in client.asked))


class TenthTermTests(unittest.TestCase):
    """16 December 2026: the API listed only a handful of votes a sitting from
    July to mid-December 2024, so the 10th term's annexes are read too."""

    def test_a_10th_term_sitting_asks_its_own_annex_and_keys_its_votes_so(self):
        conn = store()
        client = Client()
        eu_rcv.pull(conn, client, ["2024-09-19"], "2026-12-16", tax=TAX, wl=WL,
                    log=lambda *a: None)
        self.assertTrue(any("PV-10-2024-09-19-RCV" in u for u in client.asked), client.asked)
        ids = [r[0] for r in conn.execute("SELECT vote_id FROM eu_divisions")]
        self.assertTrue(ids and all(i.startswith("RCV-10-2024-09-19-") for i in ids), ids)

    def test_the_term_turns_on_the_10th_terms_first_sitting(self):
        self.assertEqual(eu_rcv.term_of("2024-04-25"), 9)
        self.assertEqual(eu_rcv.term_of("2024-07-16"), 10)


class OldAnnexTests(unittest.TestCase):
    """The 2019 to spring 2021 annex: MepId only, labels with no title."""

    XML = fx("rcv-2020-10-08-en.xml.gz")

    def client(self, title="JOINT MOTION FOR A RESOLUTION on abortion in Poland", xml=None):
        raw, asked = xml or self.XML, []

        class Old(Client):
            def get_json(self, url, feed, slug, **kw):
                asked.append(url)
                if "/api/v2/documents/" in url:
                    if title is None:
                        raise FetchError(url, feed, slug, 1, "HTTP Error 404: Not Found")
                    return {"data": [{"title_dcterms": {"en": title}}]}
                return RECORD

            def get_bytes(self, url, feed, slug, **kw):
                return raw
        c = Old()
        c.asked = asked
        return c

    def pull(self, client):
        conn = store()
        logs = []
        out = eu_rcv.pull(conn, client, ["2020-10-08"], "2026-12-11", tax=TAX, wl=WL,
                          log=logs.append)
        return conn, out, logs

    def test_members_are_named_by_mep_id_and_the_stamp_is_struck(self):
        bare = eu_rcv.parse_rcv(self.XML)[0]
        self.assertEqual(bare["label"], "RC-B9-0312/2020 - Am 2")
        self.assertEqual(bare["counts"]["favor"], 219)
        self.assertEqual(bare["members"]["favor"], [])
        vote = eu_rcv.parse_rcv(self.XML, eu_rcv.load_mep_ids())[0]
        self.assertEqual(vote["unknown"], set())
        for pos, n in vote["counts"].items():
            self.assertEqual(len(vote["members"][pos]), n, pos)
        self.assertEqual(eu_rcv.load_mep_ids()["6875"], "197478")      # Berg, both ids printed

    def test_the_title_is_asked_by_reference_and_matched(self):
        client = self.client()
        conn, out, _ = self.pull(client)
        self.assertEqual((out[2], out[4], out[5]), (1, 0, True))
        label = conn.execute("SELECT label FROM eu_divisions").fetchone()[0]
        self.assertTrue(label.endswith("abortion in Poland - RC-B9-0312/2020 - Am 2"), label)
        self.assertTrue(any("documents/RC-9-2020-0312?" in u for u in client.asked))
        # Read again: our own row does not make the sitting "held".
        again = eu_rcv.pull(conn, self.client(), ["2020-10-08"], "2026-12-12", tax=TAX, wl=WL,
                            log=lambda *a: None)
        self.assertEqual(again[0], 1)

    def test_references(self):
        self.assertEqual(eu_rcv.document_id("A9-0053/2019 -  X - Consent"), "A-9-2019-0053")
        self.assertEqual(eu_rcv.document_id("B9-0373/2020/rev - § 21/2"), "B-9-2020-0373")
        self.assertIsNone(eu_rcv.document_id("Digital Services Act - A9-0356/2021 - Am 564"))

    def test_a_text_with_no_record_is_counted_not_a_gap(self):
        _, out, logs = self.pull(self.client(title=None))
        self.assertEqual((out[2], out[4]), (0, 0))
        self.assertTrue(any("1 roll call(s) on a text whose title" in x for x in logs), logs)

    def test_a_title_printed_on_an_earlier_vote_is_carried(self):
        class NoRecord:
            def get_json(self, url, feed, slug, **kw):
                raise FetchError(url, feed, slug, 1, "HTTP Error 404: Not Found")
        titles = eu_rcv.Titles(client=NoRecord())   # the API holds none: the annex's title
        titles.learn("Foreign interference in all democratic processes in the EU \u2013 "
                     "A9-0022/2022 \u2013 Sandra Kalniete \u2013 after \u00a7 1 \u2013 Am 9")
        titles.learn("C9-0050/2021 - Am 2")          # no title: nothing learned
        self.assertEqual(
            titles.label("A9-0022/2022 \u2013 Sandra Kalniete \u2013 \u00a7 3 \u2013 Am 3"),
            "Foreign interference in all democratic processes in the EU - "
            "A9-0022/2022 \u2013 Sandra Kalniete \u2013 \u00a7 3 \u2013 Am 3")
        titles.learn("Abortion and the Council - C9-0050/2021 - Rapporteur - Am 1")
        self.assertTrue(titles.label("C9-0050/2021 - Am 2").startswith("Abortion and the Council - "))
        self.assertEqual(titles.untitled, 0)

    def test_the_api_title_comes_before_the_annex_title(self):
        c = self.client(title="REPORT on sexual and reproductive health and rights")
        titles = eu_rcv.Titles(c)
        titles.learn("Short title - A9-0169/2021 - Predrag Fred Matić - Am 1")
        self.assertTrue(titles.label("A9-0169/2021 - Am 2").startswith("REPORT on sexual"))

    def test_an_unknown_member_is_a_gap_never_a_guess(self):
        xml = self.XML.replace(b'MepId="7089"', b'MepId="999999"')
        conn, out, logs = self.pull(self.client(xml=xml))
        self.assertEqual(out[4], 1)
        self.assertTrue(any("999999" in x for x in logs), logs)

    def test_no_english_xml_reads_another_language(self):
        rec = {"data": [{"is_realized_by": [
            {"id": "x/%s" % lang, "is_embodied_by": [{"is_exemplified_by": "distribution/%s.xml" % lang}]}
            for lang in langs]} for langs in [("lt", "fr")]]}
        self.assertTrue(eu_rcv.best_xml(rec).endswith("/fr.xml"))

    def test_a_list_of_paths_is_read(self):
        """2025 annex records give is_exemplified_by as a list (rcv-2025 failed
        on it, 20 December 2026)."""
        rec = {"data": [{"is_realized_by": [{"id": "x/en", "is_embodied_by": [
            {"is_exemplified_by": ["distribution/en.pdf", "distribution/en.xml"]}]}]}]}
        self.assertTrue(eu_rcv.best_xml(rec).endswith("/en.xml"))

    def test_the_2019_meetings_date_shape(self):
        class M:
            def get_json(self, *a, **kw):
                return {"data": [{"activity_id": "MTG-PL-2019-09-17", "eli-dl:activity_date":
                                  {"@value": "2019-09-17T00:00:00+02:00"}}]}
        self.assertEqual(eu_rcv.eur.year_sittings(M(), 2019, "2026-12-11"),
                         [("MTG-PL-2019-09-17", "2019-09-17")])


if __name__ == "__main__":
    unittest.main()



def test_tenth_term_document_title_finds_its_text():
    """17 December 2026: 'JOINT MOTION FOR A RESOLUTION on the ...' finds the
    adopted text titled without the document kind."""
    conn = db.init_db(sqlite3.connect(":memory:"))
    cols = {r[1] for r in conn.execute("PRAGMA table_info(eu_texts)")}
    row = {"identifier": "TA-10-2026-0023", "title": "Brutal repression against protesters in Iran",
           "date": "2026-01-22", "areas": "[8]", "matched_terms": "[]", "tier": 2,
           "body_read": "2026-12-17", "first_seen": "2026-12-17", "last_seen": "2026-12-17"}
    row = {k: v for k, v in row.items() if k in cols}
    conn.execute("INSERT INTO eu_texts ({0}) VALUES ({1})".format(
        ",".join(row), ",".join("?" * len(row))), list(row.values()))
    label = ("JOINT MOTION FOR A RESOLUTION on the brutal repression against protesters in Iran"
             " \u2013 RC-B10-0070/2026 \u2013 \u00a7 3")
    cls = eu_rcv.classify(conn, TAX, WL, label, "2026-01-22")
    assert cls is not None and cls[3] == "TA-10-2026-0023"
