"""Argentina: the Comisión Bicameral's dictámenes joined to their decrees
(23 October 2026: Chris, "Do whatever else is possible for parity").

The secondary legislation step (src/secondary_leg_sources/ar.py) leaves the
dictámenes' unjoined PROYECTO_IDs in ar_reads; the AR weekly's next
datos.hcdn.gob.ar turn (tools/ar_rollcalls.pull_dnu_expedientes) asks the
register for those expedientes by id; the next step joins them. No network:
the dictamen is abridged from the Mac Mini's read of 21 October 2026
(HCDN236178, Orden del Día 14 of 29 April 2024)."""

import importlib.util
import json
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db  # noqa: E402
from src.http import FetchError  # noqa: E402
from src.secondary_leg_sources import ar  # noqa: E402


def _load():
    spec = importlib.util.spec_from_file_location(
        "ar_rollcalls_dnu", os.path.join(ROOT, "tools", "ar_rollcalls.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


arr = _load()
TODAY = "2026-10-24"
WORDS = ("DICTAMEN DE MAYORIA: LA COMISION ACONSEJA APROBAR UN PROYECTO DE RESOLUCION DECLARANDO LA "
         "VALIDEZ DEL DECRETO; 1 ANEXO CON DICTAMEN DE MINORIA")
DICTAMENES = {"result": {"records": [
    {"TIPO": "Orden del Da", "FECHA": "2024-04-29T00:00:00", "NUMERO": "14", "EXPEDIENTE": "HCDN236178",
     "GIRO": "BICAMERAL PERMANENTE DE TRAMITE LEGISLATIVO - LEY 26122", "OBSERVACIONES": WORDS},
    {"TIPO": "Orden del Da", "FECHA": "2024-04-29T00:00:00", "NUMERO": "9", "EXPEDIENTE": "HCDN254906",
     "GIRO": "BICAMERAL PERMANENTE DE TRAMITE LEGISLATIVO - LEY 26122", "OBSERVACIONES": WORDS}]}}
REGISTER_ROW = {"PROYECTO_ID": "HCDN236178", "PUBLICACION_ID": "HCDN142TP001",
                "TITULO": "COMUNICA EL DICTADO DEL DECRETO DE NECESIDAD Y URGENCIA N° 70/23.",
                "PUBLICACION_FECHA": "2023-12-21T00:00:00", "CAMARA_ORIGEN": "Diputados",
                "EXP_DIPUTADOS": "25-JGM-2023", "EXP_SENADO": "", "TIPO": "MENSAJE", "AUTOR": "JEFATURA"}


class FakeClient:
    def __init__(self, pages=None, fail=()):
        self.pages, self.fail, self.calls = pages or {}, tuple(fail), []

    def set_host_throttle(self, host, seconds):
        pass

    def get_json(self, url, feed, slug, **kw):
        self.calls.append(url)
        if any(f in url for f in self.fail):
            raise FetchError(url, "t", "t", 1, "refused")
        for frag, body in self.pages.items():
            if frag in url:
                return body
        raise FetchError(url, "t", "t", 1, "no fixture")


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    conn.row_factory = None
    return conn


class DnuJoin(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        self.tmp = tempfile.mkdtemp()
        self.wl = os.path.join(self.tmp, "watchlist-ar.yaml")
        with open(self.wl, "w", encoding="utf-8") as fh:
            fh.write("expedientes: {}\n")
        self.tax = arr.load_terms(os.path.join(ROOT, "config", "no-such-taxonomy.yaml"))

    def step(self):
        client = FakeClient({ar.DICTAMENES_RES: DICTAMENES})
        return ar.read_dnu(self.conn, client, TODAY, log=lambda *a: None)

    def test_unjoined_ids_are_left_for_the_weekly_and_joined_after_the_backfill(self):
        self.step()
        self.assertEqual(arr.dnu_unjoined(self.conn), ["HCDN236178", "HCDN254906"])
        # The AR weekly's datos turn: one request, by id.
        client = FakeClient({"PROYECTO_ID": {"result": {"records": [REGISTER_ROW]}}})
        n, left, gaps = arr.pull_dnu_expedientes(self.conn, client, TODAY, self.tax, arr.empty_watchlist(),
                                                 log=lambda *a: None, wl_path=self.wl)
        self.assertEqual((n, left, gaps), (1, ["HCDN254906"], 0))
        self.assertEqual(len(client.calls), 1)
        self.assertIn("HCDN236178", client.calls[0])
        self.assertEqual(self.conn.execute("SELECT exp_key, origin, proyecto_id FROM ar_bills").fetchone(),
                         ("dip/25-JGM-2023", "JGM", "HCDN236178"))
        # The next step joins the dictamen to decree 70/2023.
        bills = ar._rows(self.conn, "SELECT exp_key, origin, tipo, title, published, proyecto_id, areas, "
                                    "matched_terms, tier FROM ar_bills")
        insts = ar.build(bills, ar.parse_dictamenes(DICTAMENES), [], [])
        self.assertIn("dnu:70/2023", insts)
        steps = [s for s in insts["dnu:70/2023"]["steps"] if s["step"] == "committee"]
        self.assertEqual(len(steps), 1)
        self.assertIn("Orden del Día 14", steps[0]["detail"])
        self.assertNotIn("dnu:HCDN236178", insts)
        self.assertIn("dnu:HCDN254906", insts)

    def test_the_turn_comes_after_the_watched_keys_and_before_the_register(self):
        self.step()
        from unittest import mock
        pages = {"HCDN236178": {"result": {"records": [REGISTER_ROW]}}}
        c = FakeClient(pages)
        with mock.patch.object(arr, "roster_due", lambda conn, today: None):   # the roster is fresh
            kind, gaps = arr.pull_datos(self.conn, c, TODAY, self.tax, arr.empty_watchlist(),
                                        log=lambda *a: None, wl_path=self.wl)
        self.assertEqual((kind, gaps), ("decrees", 0))
        self.assertEqual(len(c.calls), 1)

    def test_a_refusal_is_one_gap(self):
        self.step()
        c = FakeClient(fail=("datastore_search_sql",))
        n, left, gaps = arr.pull_dnu_expedientes(self.conn, c, TODAY, self.tax, arr.empty_watchlist(),
                                                 log=lambda *a: None, wl_path=self.wl)
        self.assertEqual((n, len(left), gaps), (0, 2, 1))

    def test_nothing_recorded_asks_nothing(self):
        self.assertEqual(arr.dnu_unjoined(self.conn), [])
        c = FakeClient()
        self.assertEqual(arr.pull_dnu_expedientes(self.conn, c, TODAY, self.tax, arr.empty_watchlist(),
                                                  log=lambda *a: None, wl_path=self.wl), (0, [], 0))
        self.assertEqual(c.calls, [])

    def test_the_sql_asks_by_id_only(self):
        sql = arr.proyecto_ids_sql(["HCDN2", "HCDN1"])
        self.assertIn('"PROYECTO_ID" IN (\'HCDN1\',\'HCDN2\')', sql)
        self.assertNotIn("ORDER BY", sql)
        self.assertNotIn("OFFSET", sql)


if __name__ == "__main__":
    unittest.main()
