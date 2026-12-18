"""The Diputados committee agenda (src/agendas/ar_hcdn.py, read by the Mac
Mini monitor tools/ar_hcdn_actas.py, added to country_agenda by
src/agendas/ar.py fill_from_store; 29 October 2026). No network, and NOTHING
FROM www.hcdn.gob.ar: AR4 keeps that host away from Claude sessions, so the
agenda-fixture-*.html.gz pages under tests/fixtures/ar/hcdn/ are hand-written
(see its README). Unmeasured until the first scheduled run on the Mini."""

import gzip
import json
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from src import agenda, db  # noqa: E402
from src.agendas import ar, ar_hcdn  # noqa: E402
from test_ar_hcdn_actas import ROBOTS_OK, Pages, arr, guarded, hca, store  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "ar", "hcdn")
TODAY = "2026-10-29"
AGENDA = ar_hcdn.AGENDA_URL
MEETING = "https://www.hcdn.gob.ar/comisiones/agenda/reunion.html?id=9102"
MEETING_1 = "https://www.hcdn.gob.ar/comisiones/agenda/reunion.html?id=9101"


def page(name):
    with gzip.open(os.path.join(FIX, "agenda-fixture-{0}.html.gz".format(name)), "rt",
                   encoding="utf-8") as fh:
        return fh.read()


class ParserTests(unittest.TestCase):
    def test_blocks_under_day_headings(self):
        got = ar_hcdn.parse_listing(page("agenda"), TODAY)
        self.assertEqual([(m["date"], m["time"]) for m in got],
                         [("2026-11-03", "11:00"), ("2026-11-03", "14:30"), ("2026-11-04", "10:00")])
        first = got[0]
        self.assertEqual(first["committee"], "Comisión de Familia, Niñez y Juventudes")
        self.assertEqual(first["room"], "Sala 2 - Anexo A")
        self.assertIn("interrupción voluntaria del embarazo", first["subject"])
        self.assertEqual(first["url"], MEETING_1)
        # The citación PDF is kept as a document, never as the meeting page.
        self.assertEqual(got[1]["url"], MEETING)
        self.assertTrue(got[1]["doc"].endswith("9102.pdf"))
        self.assertIsNone(got[1]["subject"])
        self.assertTrue(got[2]["committee"].startswith("Plenario de las comisiones"))

    def test_nav_footer_and_scripts_are_not_meetings(self):
        got = ar_hcdn.parse_listing(page("agenda"), TODAY)
        self.assertFalse(any("Labor Parlamentaria" in m["committee"] for m in got))
        self.assertFalse(any("Prueba" in m["committee"] for m in got))

    def test_table_rows(self):
        got = ar_hcdn.parse_listing(page("agenda_table"), TODAY)
        self.assertEqual([(m["date"], m["time"], m["room"]) for m in got],
                         [("2026-11-05", "12:00", "Sala 3"), ("2026-11-06", "09:30", "Sala 5")])
        self.assertIn("gestación por sustitución", got[0]["subject"])

    def test_year_follows_today_across_new_year(self):
        self.assertEqual(ar_hcdn.date_in("Lunes 4 de enero", "2026-12-30"), "2027-01-04")
        self.assertEqual(ar_hcdn.date_in("28/12", "2027-01-02"), "2026-12-28")

    def test_ids_are_stable(self):
        a = ar_hcdn.parse_listing(page("agenda"), TODAY)
        b = ar_hcdn.parse_listing(page("agenda"), "2026-10-31")
        self.assertEqual([m["id"] for m in a], [m["id"] for m in b])

    def test_detail_page_subject(self):
        got = ar_hcdn.parse_detail(page("meeting"))
        self.assertTrue(got["subject"].startswith("Proyecto de ley de Presupuesto General"))
        self.assertEqual(got["room"], "Sala 1 - Edificio Anexo")

    def test_bot_page_raises(self):
        with self.assertRaises(ValueError):
            ar_hcdn.parse_listing("<html><title>Just a moment...</title>cf-chl</html>", TODAY)

    def test_points_classify_on_subject_and_keep_expedientes(self):
        cache = {"read_on": TODAY, "meetings": ar_hcdn.parse_listing(page("agenda"), TODAY)}
        pts = ar_hcdn.points(cache, TODAY, 14)
        self.assertEqual(len(pts), 3)
        self.assertEqual(pts[0]["refs"], ["dip/1234-D-2026", "dip/2345-D-2026"])
        self.assertEqual(pts[0]["body"], "Diputados, committee")
        self.assertEqual(pts[1]["text"], ar_hcdn.NO_TEMARIO)

    def test_stale_or_future_cache_is_not_shown(self):
        meetings = ar_hcdn.parse_listing(page("agenda"), TODAY)
        self.assertEqual(ar_hcdn.points({"read_on": "2026-10-10", "meetings": meetings}, TODAY, 14), [])
        self.assertEqual(ar_hcdn.points({"read_on": "2026-11-20", "meetings": meetings}, TODAY, 14), [])


class MonitorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.cache = os.path.join(self.tmp, "agenda.json")

    def run_probe(self, pages, robots=ROBOTS_OK, fail=None):
        inner = Pages(pages, fail)
        client, _serving = guarded(inner, {"www.hcdn.gob.ar": robots}, hca.FEED)
        logs = []
        probe = hca.Probe(store(), client, TODAY, state={}, log=logs.append,
                          tax=arr.load_terms(), wl=arr.empty_watchlist())
        result = probe.run(agenda=True, agenda_cache=self.cache)
        return result, inner, logs, probe

    def test_agenda_and_unread_meeting_pages_are_read_once(self):
        pages = {AGENDA: page("agenda"), MEETING: page("meeting"),
                 MEETING_1: page("meeting"), "https://www.hcdn.gob.ar/": "<html></html>"}
        result, inner, _logs, _probe = self.run_probe(pages)
        self.assertEqual(inner.asked[:3], [AGENDA, MEETING_1, MEETING])
        self.assertEqual(result["agenda"]["meetings"], 3)
        self.assertEqual(result["agenda"]["details_read"], 2)
        cached = json.load(open(self.cache, encoding="utf-8"))
        self.assertEqual(cached["read_on"], TODAY)
        by_url = {m.get("url"): m for m in cached["meetings"]}
        # The listing's own Temario wins; the meeting page fills the one without.
        self.assertIn("interrupción voluntaria", by_url[MEETING_1]["subject"])
        self.assertIn("Presupuesto General", by_url[MEETING]["subject"])
        # Next run: the meeting pages are cached, only the agenda is asked.
        _r, inner2, _l, _p = self.run_probe(pages)
        self.assertNotIn(MEETING, inner2.asked)
        self.assertEqual(inner2.asked[0], AGENDA)

    def test_robots_refusal_asks_nothing_and_stops_the_step(self):
        result, inner, _logs, probe = self.run_probe(
            {AGENDA: page("agenda")}, robots="User-agent: *\nDisallow: /comisiones/\n")
        self.assertEqual(inner.asked, [])
        self.assertEqual(result["agenda"]["status"], "robots.txt refuses")
        self.assertEqual(result["verdict"], "blocked")
        self.assertTrue(probe.gaps)
        self.assertFalse(os.path.exists(self.cache))

    def test_unparsed_page_is_a_gap_and_the_actas_still_run(self):
        result, inner, _logs, probe = self.run_probe(
            {AGENDA: "<html><body><main><p>" + "Texto sin reuniones. " * 30 + "</p></main></body></html>",
             "https://www.hcdn.gob.ar/": "<html></html>"})
        self.assertEqual(result["agenda"]["status"], "agenda-unparsed")
        self.assertIn("https://www.hcdn.gob.ar/", inner.asked)
        self.assertTrue(any("agenda-unparsed" in g for g in probe.gaps))

    def test_empty_week_is_not_a_gap(self):
        result, inner, _logs, probe = self.run_probe(
            {AGENDA: "<html><body><main><p>Home » Comisiones » Agenda » No hay reuniones activas "
                     "por el momento.</p>" + "<p>menu</p>" * 30 + "</main></body></html>",
             "https://www.hcdn.gob.ar/": "<html></html>"})
        self.assertEqual(result["agenda"]["status"], "no-meetings")
        self.assertIn("https://www.hcdn.gob.ar/", inner.asked)
        self.assertFalse(any("agenda" in g for g in probe.gaps))


class FillFromStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.orig = ar_hcdn.CACHE
        ar_hcdn.CACHE = os.path.join(self.tmp, "agenda.json")

    def tearDown(self):
        ar_hcdn.CACHE = self.orig

    def test_diputados_rows_land_in_country_agenda_beside_the_senate(self):
        ar_hcdn.save_cache(ar_hcdn.parse_listing(page("agenda"), TODAY), TODAY, "ok")
        senate = agenda.point("777", "2026-11-03", "Reunión de la Comisión de Salud",
                              "Senado, committee", "committee", "10:00", "Temario: vacunas",
                              text="Temario: vacunas")
        orig_fetch = ar.fetch
        ar.fetch = lambda client, today, days, log=print: agenda.fetched([senate])
        try:
            conn = db.init_db(sqlite3.connect(":memory:"))
            n, ours, gaps = agenda.collect(conn, "ar", None, TODAY, log=lambda *a: None)
        finally:
            ar.fetch = orig_fetch
        self.assertEqual((n, gaps), (4, 0))
        rows = conn.execute("SELECT item_id, body, own_areas, refs FROM country_agenda WHERE cc='ar' "
                            "ORDER BY date, time").fetchall()
        bodies = [r[1] for r in rows]
        self.assertEqual(bodies.count("Diputados, committee"), 3)
        self.assertIn("Senado, committee", bodies)
        ive = [r for r in rows if "1234-D-2026" in r[3]][0]
        self.assertIn(1, json.loads(ive[2]))        # abortion, from the subject's words
        self.assertGreaterEqual(ours, 1)

    def test_no_cache_leaves_the_senate_alone(self):
        got = agenda.fetched([agenda.point("1", TODAY, "x", kind="committee")])
        self.assertIs(ar.fill_from_store(None, TODAY, 14, got, log=lambda *a: None), got)


if __name__ == "__main__":
    unittest.main()
