"""The Senado's plenary speakers from its open-data servlet (tools/es_senado_speakers.py), on the
files saved on 11 December 2026 (tests/fixtures/es_regions_q2/sen-*.xml)."""

import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import es_rollcalls as rc  # noqa: E402
import es_senado_speakers as s  # noqa: E402
from src import db, drain, es_store  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "es_regions_q2")


def raw(name):
    with open(os.path.join(FIX, name), "rb") as fh:
        return fh.read()


class SenadoSpeakers(unittest.TestCase):
    def test_sessions(self):
        xv = s.parse_sessions(raw("sen-14-sessions-xv.xml"))
        self.assertEqual(len(xv), 60)
        self.assertEqual((xv[0]["number"], xv[0]["date"]), ("60", "2025-10-07"))
        self.assertIn("tipoFich=11", xv[0]["detail"])
        self.assertEqual(len(s.parse_sessions(raw("sen-14-sessions-xiv.xml"))), 71)

    def test_sitting(self):
        items = s.parse_sitting(raw("sen-11-session-060.xml"))
        speeches = [sp for _, _, sps in items for sp in sps]
        self.assertEqual(len(items), 22)
        self.assertEqual(len(speeches), 104)
        first = items[0][2][0]
        self.assertTrue(first["chair"])
        self.assertEqual(first["speaker"], "ROLLÁN OJEDA, PEDRO MANUEL")
        valero = [sp for sp in speeches if sp["speaker"] == "VALERO MEJÍA, RAÚL DALMACIO"][0]
        self.assertEqual((valero["group"], valero["chair"]), ("GPP", False))
        self.assertTrue(valero["video"].endswith(".mp4?audioindex=0"))

    def test_run_reads_each_sitting_once(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        es_store.ensure_schema(conn)

        class Client:
            asked = []

            def get_bytes(self, url, feed, slug, **kw):
                Client.asked.append(url)
                if "tipoFich=14" in url:
                    return raw("sen-14-sessions-xv.xml") if "legis=15" in url else b"<listaSesionesPlenarias/>"
                return raw("sen-11-session-060.xml")
        stats = s.run(conn, Client(), rc.load_taxonomy(), "2026-12-11", drain.Budget(600), 2, log=lambda *a: None)
        self.assertEqual(stats["sittings"], 2)
        self.assertEqual(stats["left"], 58)
        rows = conn.execute("SELECT intervention_key, speaker, role FROM es_hist_interventions").fetchall()
        self.assertTrue(rows)
        self.assertTrue(all(k.startswith("senado/15/") for k, _, _ in rows))
        self.assertNotIn("PRESIDENTE DEL SENADO", [r for _, _, r in rows])
        Client.asked = []
        again = s.run(conn, Client(), rc.load_taxonomy(), "2026-12-11", drain.Budget(600), 1, log=lambda *a: None)
        self.assertEqual(again["sittings"], 1)
        self.assertEqual(again["left"], 57)


if __name__ == "__main__":
    unittest.main()
