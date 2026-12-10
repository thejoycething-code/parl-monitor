"""tools/es_senado.py: the Senado's votes from the Wayback Machine's copies
of its own vote files (11 December 2026)."""

import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import es_senado as sen  # noqa: E402
from src import db, drain, es_store  # noqa: E402
from src.http import FetchError  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "es_regions_scope", "senado-votes.xml")


def raw():
    with open(FIX, "rb") as fh:
        return fh.read()


class FakeClient:
    def __init__(self, cdx, files, fail=()):
        self.cdx, self.files, self.fail, self.asked = cdx, files, set(fail), []

    def get_text(self, url, feed, slug, timeout=None):
        self.asked.append(url)
        assert url.startswith(sen.CDX), url
        for leg, text in self.cdx.items():
            if "legis{0}%2Fvotaciones".format(leg) in url:
                return text
        return ""

    def get_bytes(self, url, feed, slug):
        self.asked.append(url)
        assert url.startswith("https://web.archive.org/web/"), url
        for name, body in self.files.items():
            if url.endswith(name):
                if url in self.fail or name in self.fail:
                    raise FetchError(url, feed, slug, 1, "503")
                return body
        raise FetchError(url, feed, slug, 1, "404")


class TestParse(unittest.TestCase):
    def test_one_vote_every_senator(self):
        divs = sen.parse_votes(raw())
        self.assertEqual(len(divs), 1)
        d = divs[0]
        self.assertEqual((d["legislature"], d["session"], d["vote_number"]), (15, 74, 7))
        self.assertEqual(d["date"], "2026-04-22")
        self.assertEqual(d["expediente"], "662/000197")
        self.assertEqual((d["yes"], d["no"], d["abstain"]), (147, 107, 6))
        self.assertTrue(d["positions"])
        first = d["positions"][0]
        self.assertEqual(first[0], "OLEAGA ZALVIDEA, JOSÉ MARÍA")
        self.assertEqual(first[1:3], ("GPS", "No"))
        self.assertEqual(d["senators"][0]["senator_id"], "18301")

    def test_positions_and_days(self):
        self.assertEqual(sen.position("SI"), "Sí")
        self.assertEqual(sen.position("ABSTENCION"), "Abstención")
        self.assertEqual(sen.position("NO VOTA"), "No vota")
        self.assertEqual(sen.iso_vote_day("3-DIC-2024"), "2024-12-03")
        self.assertEqual(sen.iso_vote_day("21/04/2026"), "2026-04-21")

    def test_cdx_keeps_vote_files_only(self):
        rows = sen.parse_cdx("20260423000000 https://www.senado.es/legis15/votaciones/ses_74_14602.xml\n"
                             "20250101000000 https://www.senado.es/legis15/votaciones/ses_74_14602.xml\n"
                             "20250101000000 https://www.senado.es/legis15/votaciones/index.html\n")
        todo = sen.candidates(rows)
        self.assertEqual(list(todo), ["15/ses_74_14602.xml"])
        self.assertEqual(todo["15/ses_74_14602.xml"]["captures"][0][0], "20260423000000")


class TestRun(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(sqlite3.connect(":memory:"))
        es_store.ensure_schema(self.conn)

    def test_stores_divisions_votes_senators_and_resumes(self):
        cdx = {15: "20260423000000 https://www.senado.es/legis15/votaciones/ses_74_14602.xml\n"
                   "20260101000000 https://www.senado.es/legis15/votaciones/ses_9.xml\n"}
        client = FakeClient(cdx, {"ses_74_14602.xml": raw()}, fail={"ses_9.xml"})
        stats = sen.run(self.conn, client, None, "2026-12-11", drain.Budget(600), 10, (15,), log=lambda *a: None)
        self.assertEqual((stats["read"], stats["votes"], stats["gaps"]), (1, 1, 1))
        row = self.conn.execute("SELECT chamber, positions, yes FROM es_divisions "
                                "WHERE division_key='senado-15-74-7'").fetchone()
        self.assertEqual(row[0], "senado")
        self.assertEqual(row[1], self.conn.execute("SELECT COUNT(*) FROM es_votes").fetchone()[0])
        self.assertEqual(row[2], 147)
        self.assertGreater(self.conn.execute("SELECT COUNT(*) FROM es_senators").fetchone()[0], 0)
        # never a Senado host
        self.assertFalse([u for u in client.asked if "senado.es" in u.split("/")[2]])
        again = sen.run(self.conn, FakeClient(cdx, {"ses_74_14602.xml": raw()}, fail={"ses_9.xml"}), None,
                        "2026-12-12", drain.Budget(600), 10, (15,), log=lambda *a: None)
        self.assertEqual(again["read"], 0)


if __name__ == "__main__":
    unittest.main()
