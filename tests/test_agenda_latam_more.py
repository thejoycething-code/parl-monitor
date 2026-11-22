"""The week ahead for three more Latam countries (23 October 2026: Chris,
'source the data where we are short'): Peru's two chambers' Agenda del Pleno
(src/agendas/pe.py), the Dominican Cámara's order of the day
(src/agendas/do.py) and the Chilean Cámara's sittings convened ahead
(src/agendas/cl.py). Fixtures saved from the live sources on 23 October 2026
(tests/fixtures/agenda_latam/): the PDFs' text layers, the media and order
lists trimmed to the fields read."""
import gzip
import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import agenda, db  # noqa: E402
from src.agendas import cl, do, pe  # noqa: E402
from tests.test_country_agenda import FakeClient  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "agenda_latam")
ROBOTS = "User-agent: *\nDisallow:\n"


def text(name):
    with gzip.open(os.path.join(FIX, name), "rt", encoding="utf-8") as fh:
        return fh.read()


def js(name):
    return json.loads(text(name))


class BytesClient(FakeClient):
    def get_bytes(self, url, feed, slug, timeout=None, **kw):
        self.asked.append(url)
        return url.encode()


class PdfClient(FakeClient):
    """The SIL's document host: every document a PDF (do.fetch checks)."""

    def get_bytes(self, url, feed, slug, timeout=None, **kw):
        self.asked.append(url)
        return b"%PDF-1.6 " + url.encode()


class PeruAgenda(unittest.TestCase):
    def test_diputados_items_with_their_bills(self):
        items = pe.parse_agenda(text("pe-pleno-diputados-2026-10-22.txt.gz"))
        self.assertEqual(len(items), 37)
        first = items[1]
        self.assertEqual(first["refs_n"], [12, 24, 121])
        self.assertTrue(first["title"].startswith("Proposiciones legislativas 12, 24 y 121. Se propone"))
        self.assertIn("Comisión de Educación", first["detail"])
        self.assertEqual([i["refs_n"] for i in items[1:4]], [[12, 24, 121], [178], [91, 159]])
        motions = [i for i in items if i["title"].startswith("Moción")]
        self.assertEqual(len(motions), 32)
        self.assertEqual(motions[-1]["section"], "Comisiones especiales")

    def test_senate_items_skip_quoted_law_and_repeats(self):
        items = pe.parse_agenda(text("pe-pleno-senado-2026-10-21.txt.gz"))
        self.assertEqual(len(items), 5)
        self.assertEqual(items[0]["refs_n"], [13])
        self.assertFalse(any(i["title"].startswith("Elegir") for i in items))
        self.assertEqual(sum("Decreto Supremo" in i["title"] for i in items), 3)
        self.assertIn("Oficio 292-2026-PR", items[2]["detail"])

    def test_newest_upload_per_sitting_and_the_chamber_own_files(self):
        files = pe.agenda_files(js("pe-media-senado.json.gz"), ("SENADO", "SENADORES"))
        self.assertEqual(files["2026-10-21"].rsplit("/", 1)[-1], "AGENDA-PLENO-SENADO-21-10-2026-v3-1.pdf")
        self.assertIn("2026-09-16", files)
        # The Diputados agenda in the Senate's library and the JP agendas are left out.
        self.assertFalse(any("DIPUTADOS" in u or "JP" in u for u in files.values()))

    def test_fetch_into_the_store_matched_by_key(self):
        client = BytesClient({"robots.txt": ROBOTS,
                              "senado.congreso.gob.pe/wp-json": js("pe-media-senado.json.gz"),
                              "diputados.congreso.gob.pe/wp-json": js("pe-media-diputados.json.gz")})
        saved = pe.pdf_text

        def fake(raw):
            url = raw.decode()
            return text("pe-pleno-senado-2026-10-21.txt.gz" if "SENADO" in url
                        else "pe-pleno-diputados-2026-10-22.txt.gz")
        pe.pdf_text = fake
        try:
            from src.robots_guard import guard
            conn = db.init_db(sqlite3.connect(":memory:"))
            conn.execute("INSERT INTO pe_bills (bill_key, period, chamber, number, title, areas, tier) "
                         "VALUES ('00178-2026-2031-CD', 2026, 'diputados', 178, 'Orfandad', '[9]', 2)")
            n, ours, gaps = agenda.collect(conn, "pe", guard(client, "country-agenda"), "2026-10-21",
                                           log=lambda *a: None)
        finally:
            pe.pdf_text = saved
        self.assertEqual(gaps, 0)
        # The 21 October Senate agenda (today) and the 22 October Diputados one;
        # the older ones fall before the week's lookback or past the cap.
        dates = dict(conn.execute("SELECT date, COUNT(*) FROM country_agenda WHERE cc='pe' GROUP BY date"))
        self.assertEqual(dates["2026-10-21"], 5)
        self.assertEqual(dates["2026-10-22"], 37)
        row = conn.execute("SELECT bill_keys, areas, body FROM country_agenda WHERE cc='pe' "
                           "AND bill_keys LIKE '%00178%'").fetchone()
        self.assertEqual(json.loads(row[0]), ["00178-2026-2031-CD"])
        self.assertIn(9, json.loads(row[1]))
        self.assertEqual(row[2], "Pleno de la Cámara de Diputados")
        run = conn.execute("SELECT next_sitting FROM country_agenda_runs WHERE cc='pe'").fetchone()
        self.assertEqual(run[0], "2026-10-21")

    def test_a_failing_chamber_is_a_gap_not_the_other(self):
        from src.http import FetchError
        client = BytesClient({"senado.congreso.gob.pe": FetchError("u", "pe-agenda", "s", 1, Exception("HTTP 503")),
                              "diputados.congreso.gob.pe/wp-json": js("pe-media-diputados.json.gz")})
        saved = pe.pdf_text
        pe.pdf_text = lambda raw: text("pe-pleno-diputados-2026-10-22.txt.gz")
        try:
            got = pe.fetch(client, "2026-10-21", 63, log=lambda *a: None)
        finally:
            pe.pdf_text = saved
        self.assertEqual(len(got.gaps), 1)
        self.assertIn("Senado", got.gaps[0])
        self.assertTrue(got.points)


class DominicanAgenda(unittest.TestCase):
    def test_sitting_date_and_time(self):
        self.assertEqual(do.sitting("SESIÓN ORDINARIA NO.00016, MIÉRCOLES 21 DE OCTUBRE DE 2026, 10.00 AM"),
                         ("2026-10-21", "10:00"))
        self.assertEqual(do.sitting("X, MARTES 3 DE NOVIEMBRE DE 2026, 2.30 PM"), ("2026-11-03", "14:30"))
        self.assertEqual(do.sitting("sin fecha"), (None, None))

    def test_one_point_per_initiative_with_its_key(self):
        items = do.parse_order(text("do-orden-265520.txt.gz"))
        self.assertEqual(len(items), 53)
        self.assertEqual(items[0]["key"], "03594-2024-2028-CD")
        apic = next(i for i in items if i["key"] == "06362-2024-2028-CD")
        self.assertEqual(apic["title"], "Proyecto de ley de protección y fomento apícola.")
        self.assertTrue(apic["section"].startswith("14 LECTURA DE LA RELACIÓN"))
        self.assertIn("Depositado el 21/09/2026", apic["detail"])
        self.assertTrue(items[0]["section"].startswith("9.3 Iniciativas para única o primera"))

    def test_fetch_reads_the_orders_in_the_window(self):
        client = PdfClient({"robots.txt": ROBOTS, "sesion/ordenes": js("do-ordenes.json.gz")})
        saved = do.pdf_text
        do.pdf_text = lambda raw: text("do-orden-265520.txt.gz")
        try:
            got = do.fetch(client, "2026-10-21", 63, log=lambda *a: None)
        finally:
            do.pdf_text = saved
        pdfs = [u for u in client.asked if "VerDocumento" in u]
        self.assertEqual(len(pdfs), 2)
        self.assertEqual(got.next_sitting, "2026-10-21")
        self.assertEqual({p["time"] for p in got.points}, {"10:00", "11:00"})
        self.assertTrue(all(p["refs"] and p["refs"][0].endswith("-CD") for p in got.points))


    def test_an_empty_order_list_reads_the_orders_from_the_sittings(self):
        # 25 October 2026 (Chris, 'fix the 13 readers that stored nothing'):
        # on the Sunday of the DO weekly sesion/ordenes answered total 0;
        # the 21 October order (document 265520) was filed with its sitting.
        client = PdfClient({"robots.txt": ROBOTS,
                              "sesion/ordenes": {"page": 1, "pageSize": 6, "total": 0, "results": []},
                              "sesion/sesiones": js("do-sesiones.json.gz"),
                              "sesion/documentos?page=1&id=134549": js("do-documentos-134549.json.gz"),
                              "sesion/documentos": {"page": 1, "total": 0, "results": []}})
        saved = do.pdf_text
        do.pdf_text = lambda raw: text("do-orden-265520.txt.gz")
        try:
            got = do.fetch(client, "2026-10-25", 56, log=lambda *a: None)
        finally:
            do.pdf_text = saved
        docs = [u for u in client.asked if "sesion/documentos" in u]
        self.assertEqual(sorted(u.rsplit("=", 1)[1] for u in docs), ["134548", "134549"])
        pdfs = [u for u in client.asked if "VerDocumento" in u]
        self.assertEqual(pdfs, [do.DOC.format(265520)])
        self.assertEqual(len(got.points), 53)
        self.assertEqual({(p["date"], p["time"]) for p in got.points}, {("2026-10-21", "10:00")})
        self.assertEqual(got.gaps, [])
        self.assertIn("read from the sittings", got.note)

    def test_the_order_presented_is_picked_from_the_documents(self):
        doc = do.presented_order(js("do-documentos-134549.json.gz"))
        self.assertEqual(doc["id"], 265520)
        self.assertIsNone(do.presented_order({"results": [{"id": 1, "tipoAgenda": None,
                                                           "descripcion": "Debates de la sesión"}]}))

    def test_no_sitting_in_the_window_stores_nothing_and_is_no_gap(self):
        client = PdfClient({"robots.txt": ROBOTS,
                              "sesion/ordenes": {"results": []},
                              "sesion/sesiones": js("do-sesiones.json.gz")})
        got = do.fetch(client, "2026-12-20", 56, log=lambda *a: None)
        self.assertEqual((got.points, got.gaps), ([], []))
        self.assertFalse([u for u in client.asked if "documentos" in u])


    def test_a_reply_that_is_not_a_pdf_is_skipped_not_a_failure(self):
        # 13 November 2026: a listed order answered "Este ..." (a text notice)
        # and pypdf's error stopped the whole step.
        client = BytesClient({"robots.txt": ROBOTS, "sesion/ordenes": js("do-ordenes.json.gz")})
        got = do.fetch(client, "2026-10-21", 63, log=lambda *a: None)
        self.assertEqual((got.points, got.gaps), ([], []))

    def test_a_broken_pdf_is_a_gap_not_a_crash(self):
        client = PdfClient({"robots.txt": ROBOTS, "sesion/ordenes": js("do-ordenes.json.gz")})
        got = do.fetch(client, "2026-10-21", 63, log=lambda *a: None)
        self.assertEqual(got.points, [])
        self.assertTrue(got.gaps)


class ChileAgenda(unittest.TestCase):
    def test_sittings_convened_ahead_only(self):
        sessions = cl.parse_sessions(text("cl-sesiones-2026.xml.gz"))
        pts = cl.points_for(sessions, "2026-10-23", "2026-12-25")
        self.assertEqual([p["date"] for p in pts], ["2026-10-26", "2026-10-27", "2026-10-27", "2026-10-28"])
        self.assertEqual(pts[0]["title"], "Sesión Ordinaria N° 81")
        self.assertEqual((pts[2]["time"], pts[2]["status"]), ("19:05", "Citada"))
        self.assertFalse(any(p["refs"] for p in pts))

    def test_a_reply_that_is_not_the_list_is_a_gap(self):
        client = FakeClient({"retornarSesionesXAnno": "<html>error</html>"})
        got = cl.fetch(client, "2026-10-23", 63, log=lambda *a: None)
        self.assertEqual(got.points, [])
        self.assertEqual(len(got.gaps), 1)

    def test_registered_with_the_agenda_tool(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("country_agenda",
                                                      os.path.join(ROOT, "tools", "country_agenda.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for cc in ("pe", "do", "cl"):
            self.assertIn(cc, mod.COUNTRIES)
            with open(os.path.join(ROOT, "jobs", "{0}-weekly.sh".format(cc))) as fh:
                self.assertIn("tools/country_agenda.py {0}".format(cc), fh.read())


if __name__ == "__main__":
    unittest.main()
