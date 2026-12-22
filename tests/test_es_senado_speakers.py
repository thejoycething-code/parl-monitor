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

    def test_plan_days(self):
        days = s.plan_days(s.parse_sessions(raw("sen-14-sessions-xv.xml")), 15)
        listed = [(n, d) for n, d, _, maybe in days if not maybe]
        self.assertIn((60, "2025-10-07"), listed)
        self.assertIn((61, "2025-10-21"), listed)
        self.assertIn((60, "2025-10-08", days[[x[:2] for x in days].index((60, "2025-10-08"))][2], "day"), days)
        self.assertIn((83, "2026-09-30", None, "day"), days)     # a later sitting's second day
        self.assertTrue([d for n, d, _, maybe in days if maybe == "scan"])
        self.assertTrue([d for n, d, _, maybe in days if n == 68 and maybe])
        self.assertEqual(s.detail_url(15, 61, "2025-10-21"), s.HOST + "/web/ficopendataservlet?tipoFich=11&legis=15"
                         "&org=S000040&numSes=061&numConv=01&fecha=21102025")
        self.assertEqual(s.reply_date(raw("sen-11-session-060.xml")), "2025-10-07")
        self.assertIsNone(s.reply_date(b"<sesion/>"))

    def test_run_checks_the_day_and_reads_each_once(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        es_store.ensure_schema(conn)

        class Client:
            asked = []

            def get_bytes(self, url, feed, slug, **kw):
                Client.asked.append(url)
                if "tipoFich=14" in url:
                    return raw("sen-14-sessions-xv.xml") if "legis=15" in url else b"<listaSesionesPlenarias/>"
                return raw("sen-11-session-060.xml")       # answers 7 October 2025 whatever is asked
        stats = s.run(conn, Client(), rc.load_taxonomy(), "2026-12-11", drain.Budget(600), 5000, log=lambda *a: None)
        rows = conn.execute("SELECT intervention_key, speaker, role FROM es_hist_interventions").fetchall()
        self.assertTrue(rows)
        self.assertTrue(all(k.startswith("senado/15/2025-10-07/") for k, _, _ in rows))
        self.assertNotIn("PRESIDENTE DEL SENADO", [r for _, _, r in rows])
        self.assertGreater(stats["gaps"], 0)       # the listed first days that answered for another day
        Client.asked = []
        s.run(conn, Client(), rc.load_taxonomy(), "2026-12-11", drain.Budget(600), 5000, log=lambda *a: None)
        self.assertNotIn(s.detail_url(15, 60, "2025-10-07"), Client.asked)

    def test_a_later_sittings_second_day_is_read_after_its_first(self):
        # Sitting 83 (XV_LATER, no page from list 14) answers on 29 and 30 September 2026: both days
        # are read, not only the first (the second was skipped as if a missing number, 22 Dec 2026).
        conn = db.init_db(sqlite3.connect(":memory:"))
        es_store.ensure_schema(conn)
        body = raw("sen-11-session-060.xml")

        class Client:
            asked = []

            def get_bytes(self, url, feed, slug, **kw):
                Client.asked.append(url)
                if "tipoFich=14" in url:
                    return raw("sen-14-sessions-xv.xml") if "legis=15" in url else b"<listaSesionesPlenarias/>"
                for dmy in ("29092026", "30092026"):
                    if "numSes=083" in url and dmy in url:
                        return body.replace(b"07102025", dmy.encode())
                return b"<sesion/>"
        s.run(conn, Client(), rc.load_taxonomy(), "2026-12-22", drain.Budget(600), 5000, log=lambda *a: None)
        self.assertIn(s.detail_url(15, 83, "2026-09-30"), Client.asked)
        got = {r[0] for r in conn.execute("SELECT read_key FROM es_hist_reads WHERE items > 0")}
        self.assertTrue({"15/83/2026-09-29", "15/83/2026-09-30"} <= got)

if __name__ == "__main__":
    unittest.main()
