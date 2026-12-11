"""Spain's written questions and debate interventions from the Congreso's
website searches (23 October 2026: Chris, "backfill everyone back to 2010").
No network."""

import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import es_history as es  # noqa: E402
from src import db, filter as filt  # noqa: E402


class Client:
    def __init__(self, replies):
        self.replies, self.calls = list(replies), []

    def post_form(self, url, fields, feed, slug, *a, **k):
        self.calls.append((url, dict(fields), slug))
        return json.dumps(self.replies.pop(0))


def q(n, title):
    return {"id_iniciativa": "184/{0:06d}".format(n), "titulo": title, "autor": "X",
            "fecha_presentado": "14/12/2011", "resultado_tram": "Tramitado"}


class Flaky:
    """post_form that fails on the calls numbered in `fail` (from 0), else replies an empty day."""
    def __init__(self, fail):
        self.fail, self.n, self.calls = set(fail), 0, []

    def post_form(self, url, fields, feed, slug, *a, **k):
        self.calls.append(slug)
        i, self.n = self.n, self.n + 1
        if i in self.fail:
            from src.http import FetchError
            raise FetchError(url, feed, slug, 3, "HTTP Error 503: Service Unavailable")
        return json.dumps({"intervenciones_encontradas": "0", "lista_intervenciones": {}})


class SpainTests(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(sqlite3.connect(":memory:"))
        self.tax = filt.load_taxonomy(es.TAXONOMY_ES, country="es")
        self.sleeps = []
        self.t = [0.0]

    def search(self, client):
        return es.Search(client, sleep=self.sleeps.append, clock=lambda: self.t[0])

    def test_interventions_retry_a_page_then_go_on_past_a_failed_day(self):
        # Mon 13 to Fri 17 January 2025, newest first. Friday's page fails once and is asked again;
        # Thursday's fails all three times: a gap, left unread, and Wednesday is still read.
        client = Flaky({0, 2, 3, 4})
        waits = []
        n, kept, gaps, done = es.interventions(self.conn, self.search(client), self.tax, "2025-01-13",
                                               "2025-01-17", "2026-12-11", 3600, log=lambda *a: None,
                                               sleep=waits.append)
        self.assertEqual((n, gaps, done), (4, 1, False))
        self.assertEqual(waits, [20, 20, 60])
        self.assertFalse(es.is_read(self.conn, "interventions", "2025-01-16"))
        self.assertTrue(es.is_read(self.conn, "interventions", "2025-01-15"))

    def test_interventions_stop_after_three_failed_days(self):
        client = Flaky(range(100))
        n, kept, gaps, done = es.interventions(self.conn, self.search(client), self.tax, "2025-01-06",
                                               "2025-01-17", "2026-12-11", 3600, log=lambda *a: None,
                                               sleep=lambda s: None)
        self.assertEqual((n, gaps, done), (0, 3, False))
        self.assertEqual(len(client.calls), 9)
        self.assertTrue(es.describe(es.FetchError("https://x/" + "y" * 300, "f", "s", 3, "HTTP Error 503"))
                        .startswith("HTTP Error 503"))

    def test_questions_paged_kept_paced_and_resumed(self):
        page1 = {"iniciativas_encontradas": "27",
                 "lista_iniciativas": {str(i): q(i, "Carreteras de Sevilla") for i in range(1, 25)}}
        page1["lista_iniciativas"]["25"] = q(25, "Interrupción voluntaria del embarazo en la sanidad pública")
        page2 = {"iniciativas_encontradas": "27", "lista_iniciativas": {"1": q(26, "Puertos"),
                                                                       "2": q(27, "Aborto")}}
        client = Client([page1, page2])
        n, kept, gaps, done = es.questions(self.conn, self.search(client), self.tax, 10,
                                           "2026-10-23", 3600, log=lambda *a: None)
        self.assertEqual((n, gaps, done), (2, 0, True))
        self.assertEqual(client.calls[0][1]["_iniciativas_tipo"], "184")
        self.assertEqual(client.calls[1][1]["_iniciativas_paginaActual"], "2")
        self.assertEqual(self.sleeps, [es.ES_PACE_S])
        keys = [r[0] for r in self.conn.execute("SELECT question_key FROM es_hist_questions")]
        self.assertIn("X/184/000025", keys)
        self.assertNotIn("X/184/000001", keys)
        self.assertEqual(kept, len(keys))
        # A rerun asks page 1 for the total, then skips the read pages.
        client2 = Client([page1])
        es.questions(self.conn, self.search(client2), self.tax, 10, "2026-10-23", 3600,
                     log=lambda *a: None)
        self.assertEqual(len(client2.calls), 1)

    def test_interventions_by_day_title_level_with_the_diario(self):
        row = {"legislatura": "X", "fecha": "20150217", "doc": "16", "orador": "Sixto, Ricardo (GIP)",
               "cargo_orador": "Diputado", "sesion": {"nombre_sesion": "Pleno"},
               "pdia": "CONG/DS/PL/DSCD-10-PL-259.PDF#page=22", "edia": "(DSCD-10-PL-259)",
               "iniciativa": {"objeto_iniciativa": "Proposición de Ley sobre el aborto",
                              "enlace_expediente": {"id_iniciativa": "122/000172/0000"}}}
        other = dict(row, doc="17", iniciativa={"objeto_iniciativa": "Ley de carreteras"})
        client = Client([{"intervenciones_encontradas": "2",
                          "lista_intervenciones": {"a": row, "b": other}}])
        n, kept, gaps, done = es.interventions(self.conn, self.search(client), self.tax,
                                               "2015-02-17", "2015-02-17", "2026-10-23", 3600)
        self.assertEqual((n, gaps, done), (1, 0, True))
        self.assertEqual(client.calls[0][1]["_intervenciones_fechaDesde"], "17/02/2015")
        got = self.conn.execute("SELECT intervention_key, date, url FROM es_hist_interventions").fetchall()
        self.assertEqual((kept, len(got)), (1, 1))
        if got:
            self.assertEqual(got[0][1], "2015-02-17")
            self.assertEqual(got[0][2], "https://www.congreso.es/public_oficiales/L10/CONG/DS/PL/"
                                        "DSCD-10-PL-259.PDF#page=22")

    def test_dates(self):
        self.assertEqual(es.iso("14/12/2011"), "2011-12-14")
        self.assertEqual(es.iso("20150217"), "2015-02-17")
        self.assertEqual(es.dmy("2015-02-17"), "17/02/2015")


if __name__ == "__main__":
    unittest.main()
