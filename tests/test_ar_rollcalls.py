"""Argentina's National Congress: Senate actas, expedientes and members
(tools/ar_rollcalls.py). No network: every page is a trimmed real fixture
from tests/fixtures/ar/, fetched 9 October 2026."""

import importlib.util
import json
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import ar_store, db  # noqa: E402
from src.http import FetchError  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "ar")


def _load():
    spec = importlib.util.spec_from_file_location(
        "ar_rollcalls", os.path.join(ROOT, "tools", "ar_rollcalls.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


arr = _load()
TODAY = "2026-10-09"


def fixture(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as fh:
        return fh.read()


def store():
    return db.init_db(sqlite3.connect(":memory:"))


class FakeClient:
    """Serves fixtures by URL fragment and records what was asked."""

    def __init__(self, pages=None, fail=()):
        self.pages = pages or {}
        self.fail = tuple(fail)
        self.calls = []
        self.user_agent = "test"

    def _find(self, url):
        self.calls.append(url)
        for frag in self.fail:
            if frag in url:
                raise FetchError(url, "t", "t", 1, "refused")
        for frag, body in self.pages.items():
            if frag in url:
                return body
        raise FetchError(url, "t", "t", 1, "no fixture for " + url)

    def get_text(self, url, feed, slug, **kw):
        return self._find(url)

    def get_bytes(self, url, feed, slug, **kw):
        return self._find(url).encode("utf-8")

    def get_json(self, url, feed, slug, **kw):
        return json.loads(self._find(url))

    def post_form(self, url, fields, feed, slug, **kw):
        return self._find(url + "?anio=" + fields["busqueda_actas[anio]"])


def senate_pages(**extra):
    pages = {"actas?anio=2026": fixture("actas_2026.html"),
             "actas?anio=2025": fixture("actas_2025.html"),
             "detalleActa/2623": fixture("acta_2623.html"),
             "detalleActa/2624": fixture("acta_2623.html"),
             "detalleActa/2847": fixture("acta_2473.html"),
             "verExp/": fixture("verexp_33-CD-2025.html"),
             "ordenDelDiaResultadoLink/": fixture("orden_dia_402.html"),
             "SenadoresHistorico": fixture("senadores_historico.json")}
    pages.update(extra)
    return pages


class KeyTests(unittest.TestCase):
    def test_diputados_key_drops_padding_and_widens_the_year(self):
        self.assertEqual(arr.dip_key("0001-D-2008"), "dip/1-D-2008")
        self.assertEqual(arr.dip_key("5346-D-2026"), "dip/5346-D-2026")
        self.assertEqual(arr.dip_key("10-PE-24"), "dip/10-PE-2024")
        self.assertIsNone(arr.dip_key(""))

    def test_senate_link_becomes_a_chamber_scoped_key(self):
        self.assertEqual(arr.parse_ver_exp_href("/parlamentario/comisiones/verExp/159.25/PE/PL"),
                         ("sen/159-PE-2025", 159, "PE", 2025, "PL"))

    def test_the_two_chambers_never_share_a_key(self):
        # The executive's message 159/25 exists in both chambers as different documents.
        self.assertNotEqual(arr.sen_key(159, "PE", 25), arr.dip_key("159-PE-2025"))


class ListingTests(unittest.TestCase):
    def test_2026_listing(self):
        actas = arr.parse_actas(fixture("actas_2026.html"))
        self.assertEqual([a["key"] for a in actas], ["sen-acta-2623", "sen-acta-2624", "sen-acta-2847"])
        first = actas[0]
        self.assertEqual(first["date"], "2026-02-11")
        self.assertEqual(first["number"], 1)
        self.assertEqual(first["title"], "Modernización Laboral.")
        self.assertEqual([e[0] for e in first["exps"]], ["sen/159-PE-2025"])
        self.assertEqual(first["orders"], ["OD-699/2025"])
        self.assertEqual((first["vote_type"], first["result"], first["majority"]),
                         ("EN GENERAL", "AFIRMATIVO", "SIMPLE"))
        self.assertTrue(first["has_detail"])
        # An article vote that names only the Orden del Día.
        self.assertEqual(actas[2]["exps"], [])
        self.assertEqual(actas[2]["orders"], ["OD-367/2026"])

    def test_a_row_published_as_pdf_only_keeps_the_acta_id(self):
        (row,) = arr.parse_actas(fixture("actas_2025.html"))
        self.assertFalse(row["has_detail"])
        self.assertEqual(row["key"], "sen-acta-2603")


class DetailTests(unittest.TestCase):
    def test_counts_time_and_positions(self):
        d = arr.parse_acta_detail(fixture("acta_2623.html"))
        self.assertEqual(d["time"], "01:21")
        self.assertEqual(d["counts"], {"ayes": 42, "noes": 30, "abstentions": 0, "absent": 0})
        self.assertEqual(len(d["votes"]), 6)
        self.assertEqual(d["votes"][0], {"id": "540", "name": "MENDOZA, SANDRA MARIELA",
                                         "bloc": "CONVICCIÓN FEDERAL", "province": "TUCUMÁN",
                                         "position": "NEGATIVO"})

    def test_former_senators_come_without_an_id(self):
        d = arr.parse_acta_detail(fixture("acta_2473.html"))
        unlinked = [v for v in d["votes"] if v["id"] is None]
        self.assertEqual([v["name"] for v in unlinked],
                         ["ROMERO, JUAN CARLOS", "RODAS, ANTONIO JOSÉ", "PILATTI VERGARA, MARÍA INÉS"])
        # A cancelled vote prints a blank position: kept as NULL, not invented.
        self.assertIsNone(unlinked[1]["position"])

    def test_historic_roster_resolves_by_exact_name_only(self):
        roster = arr.HistoricRoster(raw=fixture("senadores_historico.json"))
        self.assertEqual(roster("ROMERO, JUAN CARLOS", "2024-06-12"), "35")
        self.assertEqual(roster("RODAS, ANTONIO JOSE", "2024-06-12"), "500")   # accent-blind
        self.assertIsNone(roster("ROMERO, JUAN", "2024-06-12"))                # never a guess
        self.assertIsNone(roster("NOBODY, AT ALL", "2024-06-12"))


class ExpedienteTests(unittest.TestCase):
    def test_ver_exp(self):
        e = arr.parse_ver_exp(fixture("verexp_33-CD-2025.html"))
        self.assertEqual(e["title"], "PROYECTO DE LEY EN REVISION DE REGIMEN PENAL JUVENIL.")
        self.assertEqual(e["exp_other"], "dip/10-PE-2024")
        self.assertEqual(e["law"], "Ley 27801")

    def test_register_row(self):
        rows = json.loads(fixture("hcdn_proyectos.json"))["result"]["records"]
        rec = arr.proyecto_record(rows[0])
        self.assertEqual(rec["exp_key"], "dip/4399-D-2026")
        self.assertEqual((rec["chamber"], rec["tipo"], rec["year"], rec["published"]),
                         ("diputados", "LEY", 2026, "2026-09-01"))
        self.assertEqual(rec["publication"], "HCDN144TP124")


class EntityTests(unittest.TestCase):
    def test_register_titles_are_unescaped(self):
        rec = arr.proyecto_record({"EXP_DIPUTADOS": "5270-D-2026", "TIPO": "RESOLUCION",
                                   "TITULO": "EXPRESAR BENEPLACITO POR EL 20&deg; ANIVERSARIO DE LA LEY 26150",
                                   "PUBLICACION_FECHA": "2026-10-05T00:00:00"})
        self.assertEqual(rec["title"], "EXPRESAR BENEPLACITO POR EL 20° ANIVERSARIO DE LA LEY 26150")


class ClassificationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.wl = os.path.join(self.tmp, "watchlist-ar.yaml")
        with open(self.wl, "w", encoding="utf-8") as fh:
            fh.write('expedientes:\n  "dip/4399-D-2026": {areas: [1], why: "test"}\n')

    def test_without_a_spanish_file_nothing_is_classified(self):
        tax = arr.load_terms(os.path.join(self.tmp, "absent.yaml"))
        res = arr.classify_bill(tax, arr.empty_watchlist(), "dip/1-D-2026",
                                "DEROGACION DE LA LEY 27.610 DE ACCESO A LA INTERRUPCION VOLUNTARIA "
                                "DEL EMBARAZO", wl_path=self.wl)
        self.assertEqual(res.issue_areas, [])

    def test_watchlist_applies_by_key_not_title(self):
        tax = arr.load_terms(os.path.join(self.tmp, "absent.yaml"))
        title = "PRESUPUESTOS MINIMOS PARA LA PREVENCION DE INCENDIOS FORESTALES"
        hit = arr.classify_bill(tax, arr.empty_watchlist(), "dip/4399-D-2026", title, wl_path=self.wl)
        miss = arr.classify_bill(tax, arr.empty_watchlist(), "dip/4400-D-2026", title, wl_path=self.wl)
        self.assertEqual(hit.issue_areas, [1])
        self.assertIn("watch:dip/4399-D-2026", hit.watchlist_hits)
        self.assertEqual(miss.issue_areas, [])

    def test_spanish_terms_match_accented_and_capitalised_text_alike(self):
        path = os.path.join(self.tmp, "taxonomy-es.yaml")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write('version: t\nareas:\n  1_abortion:\n    tier1: ["interrupcion voluntaria del embarazo", IVE]\n'
                     '    tier2: []\n  5_sex_based_rights:\n    tier1: ["identidad de genero"]\n    tier2: []\n')
        tax = arr.load_terms(path)
        wl = arr.empty_watchlist()
        for title in ("DEROGACION DE LA LEY DE INTERRUPCION VOLUNTARIA DEL EMBARAZO",
                      "Derogación de la ley de interrupción voluntaria del embarazo",
                      "Modificación de la ley de IVE"):
            self.assertEqual(arr.classify_bill(tax, wl, "dip/9-D-2026", title, wl_path=self.wl).issue_areas,
                             [1], title)
        self.assertEqual(arr.classify_bill(tax, wl, "dip/9-D-2026", "Ley de identidad de género",
                                           wl_path=self.wl).issue_areas, [5])


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        self.tax = arr.load_terms(os.path.join(ROOT, "config", "no-such-taxonomy.yaml"))
        self.wl = arr.empty_watchlist()

    def test_ar_tables_are_declared(self):
        for t in ar_store.TABLES:
            self.assertIn(t, db.TABLES)

    def test_division_and_positions(self):
        a = arr.parse_actas(fixture("actas_2026.html"))[0]
        d = arr.parse_acta_detail(fixture("acta_2623.html"))
        areas, dropped = arr.store_division(self.conn, a, d, self.tax, self.wl, TODAY)
        self.assertEqual(dropped, [])
        row = self.conn.execute("SELECT date, time, ayes, noes, exp_keys, has_detail, source_url "
                                "FROM ar_divisions WHERE division_key='sen-acta-2623'").fetchone()
        self.assertEqual(row[:4], ("2026-02-11", "01:21", 42, 30))
        self.assertEqual(json.loads(row[4]), ["sen/159-PE-2025"])
        self.assertEqual(row[5], 1)
        self.assertTrue(row[6].endswith("/votaciones/detalleActa/2623"))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM ar_votes").fetchone()[0], 6)
        self.assertEqual(self.conn.execute(
            "SELECT position, bloc FROM ar_votes WHERE member_key='sen/540'").fetchone(),
            ("NEGATIVO", "CONVICCIÓN FEDERAL"))

    def test_unidentifiable_senator_is_dropped_not_guessed(self):
        a = dict(arr.parse_actas(fixture("actas_2026.html"))[0], key="sen-acta-2473", date="2024-06-12")
        d = arr.parse_acta_detail(fixture("acta_2473.html"))
        roster = arr.HistoricRoster(raw=json.dumps({"table": {"rows": [
            {"ID": "35", "SENADOR": "ROMERO, JUAN CARLOS", "INICIO PERIODO REAL": "2019-12-10",
             "CESE PERIODO REAL": "2025-12-09"}]}}))
        _areas, dropped = arr.store_division(self.conn, a, d, self.tax, self.wl, TODAY, resolve=roster)
        self.assertEqual(dropped, ["RODAS, ANTONIO JOSÉ", "PILATTI VERGARA, MARÍA INÉS"])
        self.assertEqual(self.conn.execute(
            "SELECT position FROM ar_votes WHERE member_key='sen/35'").fetchone(), ("AFIRMATIVO",))

    def test_an_old_acta_does_not_overwrite_a_newer_bloc(self):
        arr.store_member(self.conn, "sen/1", "senado", TODAY, name="X, Y", bloc="NEW BLOC",
                         as_of="2026-02-11")
        arr.store_member(self.conn, "sen/1", "senado", TODAY, name="X, Y", bloc="OLD BLOC",
                         as_of="2024-06-12")
        self.assertEqual(self.conn.execute("SELECT bloc FROM ar_members").fetchone(), ("NEW BLOC",))


class PullTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        self.tax = arr.load_terms(os.path.join(ROOT, "config", "no-such-taxonomy.yaml"))
        self.wl = arr.empty_watchlist()
        self.log = []

    def pull(self, client, years=(2026,)):
        return arr.pull_senate(self.conn, client, TODAY, list(years), self.tax, self.wl,
                               log=self.log.append)

    def test_a_maintenance_page_is_a_gap_and_stops_the_run(self):
        down = "<html><title>Senado Argentina</title><p>Sitio Web en Mantenimiento</p></html>"
        client = FakeClient(senate_pages(**{"actas?anio=2021": down, "actas?anio=2020": down}))
        s = self.pull(client, years=(2021, 2020))
        self.assertEqual((s["listed"], s["gaps"]), (0, 1))
        self.assertTrue(any("down for maintenance" in line for line in self.log), self.log)
        self.assertFalse(any("2020" in str(c) for c in client.calls), client.calls)
        self.assertEqual(self.conn.execute(
            "SELECT COUNT(*) FROM ar_reads WHERE kind='senate-year'").fetchone()[0], 0)

    def test_a_vote_is_read_once(self):
        client = FakeClient(senate_pages())
        s = self.pull(client)
        self.assertEqual((s["listed"], s["new"]), (3, 3))
        self.assertEqual(self.conn.execute("SELECT title, exp_other FROM ar_bills "
                                           "WHERE exp_key='sen/159-PE-2025'").fetchone(),
                         ("PROYECTO DE LEY EN REVISION DE REGIMEN PENAL JUVENIL.", "dip/10-PE-2024"))
        client.calls.clear()
        s = self.pull(client)
        self.assertEqual(s["new"], 0)
        self.assertEqual([c for c in client.calls if "detalleActa" in c or "verExp" in c], [])

    def test_a_refused_detail_page_is_a_gap_and_is_retried_next_run(self):
        s = self.pull(FakeClient(senate_pages(), fail=("detalleActa/2624",)))
        self.assertEqual((s["new"], s["gaps"]), (2, 1))
        self.assertIsNone(self.conn.execute(
            "SELECT 1 FROM ar_divisions WHERE division_key='sen-acta-2624'").fetchone())
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM gaps WHERE feed='ar-rollcalls'")
                         .fetchone()[0], 1)
        s = self.pull(FakeClient(senate_pages()))
        self.assertEqual(s["new"], 1)

    def test_a_refused_expediente_page_is_repaired_on_a_later_run(self):
        s = self.pull(FakeClient(senate_pages(), fail=("verExp/",)))
        # One refused page per expediente: the acta's own link, and the two
        # its Orden del Día names (an acta linked only through its Orden).
        untitled = self.conn.execute("SELECT COUNT(*) FROM ar_bills WHERE title IS NULL").fetchone()[0]
        self.assertEqual((s["gaps"], untitled), (3, 3))
        self.assertEqual(self.conn.execute("SELECT title FROM ar_bills WHERE exp_key='sen/159-PE-2025'")
                         .fetchone(), (None,))
        client = FakeClient(senate_pages())
        self.pull(client)
        self.assertEqual(len([c for c in client.calls if "verExp/" in c]), untitled)
        self.assertIsNotNone(self.conn.execute(
            "SELECT title FROM ar_bills WHERE exp_key='sen/159-PE-2025'").fetchone()[0])

    def test_pdf_only_row_is_stored_without_positions(self):
        s = self.pull(FakeClient(senate_pages()), years=(2025,))
        self.assertEqual((s["new"], s["gaps"]), (1, 0))
        self.assertEqual(self.conn.execute("SELECT has_detail, source_url FROM ar_divisions").fetchone(),
                         (0, arr.ACTA_PDF.format(2603)))

    def test_register_first_run_reads_this_month_once(self):
        client = FakeClient({"datastore_search_sql": fixture("hcdn_proyectos.json")})
        rows, ours, gaps = arr.pull_proyectos(self.conn, client, TODAY, self.tax, self.wl,
                                              log=self.log.append, max_requests=3)
        self.assertEqual((ours, gaps), (0, 0))
        self.assertEqual(len(client.calls), 1)            # the rotation's one month
        self.assertIn("2026-10-01", client.calls[0])      # this month
        self.assertNotIn("ORDER", client.calls[0])        # no sort, no offset: see the docstring
        self.assertNotIn("OFFSET", client.calls[0])
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM ar_bills").fetchone()[0], 4)

    def test_since_keeps_the_windowed_reread_within_the_ration(self):
        client = FakeClient({"datastore_search_sql": fixture("hcdn_proyectos.json")})
        arr.pull_proyectos(self.conn, client, TODAY, self.tax, self.wl, since="2026-07-01",
                           log=self.log.append, max_requests=3)
        self.assertEqual(len(client.calls), 3)
        self.assertIn("the host's ration", self.log[-1])

    def test_register_windows(self):
        # Nothing stored: every month back to the floor, newest first.
        w = arr.register_windows("2026-10-09")
        self.assertEqual((len(w), w[0], w[-1]), (32, ("2026-10-01", "2026-11-01"),
                                                 ("2024-03-01", "2024-04-01")))
        # Refresh 45 days, then re-read the oldest month whole and keep going back.
        w = arr.register_windows("2026-10-09", newest="2026-10-06", oldest="2026-06-05")
        self.assertEqual(w[:4], [("2026-10-01", "2026-11-01"), ("2026-09-01", "2026-10-01"),
                                 ("2026-08-22", "2026-09-01"), ("2026-06-01", "2026-07-01")])
        # Backfill done: only the refresh.
        self.assertEqual(len(arr.register_windows("2026-10-09", newest="2026-10-06",
                                                  oldest="2024-03-04")), 3)

    def test_register_refusal_is_one_gap(self):
        client = FakeClient(fail=("datos.hcdn",))
        rows, ours, gaps = arr.pull_proyectos(self.conn, client, TODAY, self.tax, self.wl,
                                              log=self.log.append)
        self.assertEqual((rows, gaps), (0, 1))
        self.assertEqual(len(client.calls), 1)     # the host turns away persistence

    def test_a_short_senate_roster_is_refused(self):
        client = FakeClient({"ExportarListadoSenadores/json": fixture("senadores.json")})
        with self.assertRaises(ValueError):
            arr.pull_senators(self.conn, client, TODAY)
        s = arr.parse_senators(fixture("senadores.json"))
        self.assertEqual(s[0]["id"], "546")
        self.assertEqual(s[0]["name"], "ABAD, MAXIMILIANO")

    def test_votaciones_refusal_is_not_a_gap(self):
        class Opener:
            def open(self, *a, **k):
                raise TimeoutError("handshake")
        client = FakeClient()
        client._opener = Opener()
        self.assertFalse(arr.knock_votaciones(client, log=self.log.append))
        self.assertIn("still unreachable", self.log[-1])


class WiringTests(unittest.TestCase):
    def test_weekly_is_mini_first_and_watched(self):
        with open(os.path.join(ROOT, ".github", "workflows", "ar-weekly.yml"), encoding="utf-8") as fh:
            wf = fh.read()
        self.assertIn("job: AR_WEEKLY", wf)
        self.assertIn("bash jobs/ar-weekly.sh", wf)
        self.assertTrue(os.path.exists(os.path.join(ROOT, "jobs", "ar-weekly.sh")))
        # Watched by the Mac Mini's runner since 22 October 2026 (alert.yml is gone).
        with open(os.path.join(ROOT, "ops", "launchd", "net.citizengo.parlmonitor.ar-weekly.plist"), encoding="utf-8") as fh:
            self.assertIn("<string>ar-weekly</string>", fh.read())


if __name__ == "__main__":
    unittest.main()


class WatchedTests(unittest.TestCase):
    """The watched Diputados expedientes by key (21 October 2026)."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.wl_path = os.path.join(self.tmp, "watchlist-ar.yaml")
        with open(self.wl_path, "w", encoding="utf-8") as fh:
            fh.write('expedientes:\n  "dip/2721-D-2026": {areas: [3], why: "t"}\n'
                     '  "dip/9999-D-2026": {areas: [1], why: "t"}\n'
                     '  "caba:1-D-2026": {areas: [1], why: "t"}\n')
        self.conn = store()
        self.tax = arr.load_terms(os.path.join(ROOT, "config", "no-such-taxonomy.yaml"))

    def test_one_request_stores_the_watched_rows_with_their_areas(self):
        rec = {"PROYECTO_ID": "HCDN1", "TITULO": "REGULACION DE LA EUTANASIA",
               "PUBLICACION_FECHA": "2026-06-08T00:00:00", "PUBLICACION_ID": "x",
               "EXP_DIPUTADOS": "2721-D-2026", "EXP_SENADO": "", "TIPO": "LEY", "AUTOR": "A"}
        client = FakeClient({"datastore_search_sql": json.dumps({"result": {"records": [rec]}})})
        self.assertEqual(arr.watched_missing(self.conn, self.wl_path),
                         ["dip/2721-D-2026", "dip/9999-D-2026"])
        n, missing, gaps = arr.pull_watched(self.conn, client, TODAY, self.tax,
                                            arr.empty_watchlist(), log=lambda *a: None,
                                            wl_path=self.wl_path)
        self.assertEqual((n, missing, gaps), (1, ["dip/9999-D-2026"], 0))
        self.assertEqual(len(client.calls), 1)
        self.assertIn("2721-D-2026", client.calls[0])
        self.assertNotIn("caba", client.calls[0])          # provincial keys are not HCDN's
        self.assertEqual(self.conn.execute("SELECT published, areas FROM ar_bills WHERE "
                                           "exp_key='dip/2721-D-2026'").fetchone(),
                         ("2026-06-08", "[3]"))

    def test_a_refusal_is_one_gap(self):
        client = FakeClient(fail=("datastore_search_sql",))
        n, missing, gaps = arr.pull_watched(self.conn, client, TODAY, self.tax,
                                            arr.empty_watchlist(), log=lambda *a: None,
                                            wl_path=self.wl_path)
        self.assertEqual((n, gaps, len(missing)), (0, 1, 2))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM gaps").fetchone()[0], 1)


class RosterFirstTests(unittest.TestCase):
    """One datos.hcdn.gob.ar request a run, the Diputados roster first when
    due (21 October 2026). The fixture is the whole roster query as the Mac
    Mini read it that day (382 bloc spells)."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.wl_path = os.path.join(self.tmp, "watchlist-ar.yaml")
        with open(self.wl_path, "w", encoding="utf-8") as fh:
            fh.write('expedientes:\n  "dip/2721-D-2026": {areas: [3], why: "t"}\n')
        self.conn = store()
        self.tax = arr.load_terms(os.path.join(ROOT, "config", "no-such-taxonomy.yaml"))
        self.log = []

    def datos(self, client, today="2026-10-24", **kw):
        return arr.pull_datos(self.conn, client, today, self.tax, arr.empty_watchlist(),
                              log=self.log.append, wl_path=self.wl_path, **kw)

    def roster_client(self):
        return FakeClient({arr.DIPUTADOS_RES: fixture("hcdn_diputados.json")})

    def test_the_real_roster_is_stored_like_the_senate(self):
        n = arr.pull_diputados(self.conn, self.roster_client(), "2026-10-21")
        self.assertEqual(n, 257)
        row = self.conn.execute(
            "SELECT chamber, name, bloc, province, term_start, term_end, current FROM ar_members "
            "WHERE member_key='dip/HCDN3166'").fetchone()
        self.assertEqual(tuple(row), ("diputados", "AGUERO, GUILLERMO CESAR",
                                      "UCR - UNIN CVICA RADICAL", "CHACO", "2025-12-10",
                                      "2029-12-09", 1))
        self.assertEqual(self.conn.execute(
            "SELECT COUNT(DISTINCT province) FROM ar_members WHERE chamber='diputados'")
            .fetchone()[0], 24)
        self.assertEqual(self.conn.execute(
            "SELECT COUNT(*) FROM ar_members WHERE chamber='senado'").fetchone()[0], 0)

    def test_when_the_roster_is_due(self):
        self.assertIn("empty", arr.roster_due(self.conn, "2026-10-24"))
        arr.pull_diputados(self.conn, self.roster_client(), "2026-10-21")
        self.assertIsNone(arr.roster_due(self.conn, "2026-10-24"))
        self.assertIsNone(arr.roster_due(self.conn, "2026-11-20"))
        self.assertIn("stale", arr.roster_due(self.conn, "2026-11-21"))
        self.conn.execute("UPDATE ar_members SET last_seen='2027-11-28'")
        self.assertIsNone(arr.roster_due(self.conn, "2027-12-09"))
        self.assertIn("2027-12-10", arr.roster_due(self.conn, "2027-12-11"))
        self.conn.execute("UPDATE ar_members SET current=0 WHERE member_key > 'dip/HCDN2'")
        self.assertIn("short", arr.roster_due(self.conn, "2027-11-29"))

    def test_term_changes_are_the_10_decembers_of_odd_years(self):
        self.assertEqual(arr.term_changes_between("2025-12-10", "2027-12-10"), ["2027-12-10"])
        self.assertEqual(arr.term_changes_between("2025-12-09", "2026-12-31"), ["2025-12-10"])
        self.assertEqual(arr.term_changes_between("2026-01-01", "2027-12-09"), [])

    def test_one_request_a_run_roster_then_watched_then_register(self):
        rec = {"PROYECTO_ID": "HCDN1", "TITULO": "REGULACION DE LA EUTANASIA",
               "PUBLICACION_FECHA": "2026-06-08T00:00:00", "PUBLICACION_ID": "x",
               "EXP_DIPUTADOS": "2721-D-2026", "EXP_SENADO": "", "TIPO": "LEY", "AUTOR": "A"}
        pages = {arr.DIPUTADOS_RES: fixture("hcdn_diputados.json"),
                 "EXP_DIPUTADOS": json.dumps({"result": {"records": [rec]}}),
                 arr.PROYECTOS_RES: fixture("hcdn_proyectos.json")}
        # Run 1: the roster is empty, so it takes the request, though a
        # watched key is missing too.
        c = FakeClient(pages)
        self.assertEqual(self.datos(c), ("roster", 0))
        self.assertEqual(len(c.calls), 1)
        self.assertIn(arr.DIPUTADOS_RES, c.calls[0])
        # Run 2: roster fresh; the missing watched key takes it.
        c = FakeClient(pages)
        self.assertEqual(self.datos(c, today="2026-10-31"), ("watched", 0))
        self.assertEqual(len(c.calls), 1)
        self.assertIn("EXP_DIPUTADOS", c.calls[0])
        # Run 3: one month of the register, the newest.
        c = FakeClient(pages)
        self.assertEqual(self.datos(c, today="2026-11-07"), ("register", 0))
        self.assertEqual(len(c.calls), 1)
        self.assertIn("2026-11-01", c.calls[0])
        # Run 4, five weeks on: the roster is stale and comes first again.
        c = FakeClient(pages)
        self.assertEqual(self.datos(c, today="2026-11-28")[0], "roster")
        self.assertEqual(len(c.calls), 1)

    def test_a_refused_roster_is_one_gap_and_nothing_else_is_asked(self):
        c = FakeClient(fail=("datos.hcdn",))
        self.assertEqual(self.datos(c), ("roster", 1))
        self.assertEqual(len(c.calls), 1)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM gaps").fetchone()[0], 1)
        # A short answer is refused, not stored as the chamber.
        c = FakeClient({arr.DIPUTADOS_RES: json.dumps({"result": {"records": []}})})
        self.assertEqual(self.datos(c), ("roster", 1))

    def test_no_members_leaves_the_request_to_the_register(self):
        c = FakeClient({arr.PROYECTOS_RES: fixture("hcdn_proyectos.json"),
                        "EXP_DIPUTADOS": json.dumps({"result": {"records": []}})})
        self.assertEqual(self.datos(c, members=False, since="2026-10-01"), ("register", 0))
        self.assertEqual(len(c.calls), 1)

    def test_the_datos_client_never_retries(self):
        self.assertEqual(arr.DATOS_MAX_REQUESTS, 1)
        self.assertEqual(arr.make_client(self.tmp, retries=0).max_retries, 0)


class RosterFallbackTests(unittest.TestCase):
    """The Diputados roster from Spanish Wikipedia when datos.hcdn.gob.ar
    refuses it (21 October 2026, branch ar-roster-alt). The fixture is the
    page's members table as read that day (257 sitting); the HCDN fixture is
    the Mini's roster read of the same day, so the two are compared."""

    WP = "Anexo:Diputados_nacionales_de_Argentina_(2025-2027)"

    def setUp(self):
        self.conn = store()
        self.tax = arr.load_terms(os.path.join(ROOT, "config", "no-such-taxonomy.yaml"))
        self.log = []
        self.page = fixture("wp_diputados_2025_2027.html")

    def wp_client(self, page=None):
        return FakeClient({self.WP: page if page is not None else self.page})

    def datos(self, client, fallback, today="2026-10-24"):
        return arr.pull_datos(self.conn, client, today, self.tax, arr.empty_watchlist(),
                              log=self.log.append, fallback_client=fallback)

    def sitting(self, like):
        return self.conn.execute("SELECT COUNT(*) FROM ar_members WHERE chamber='diputados' "
                                 "AND current=1 AND member_key LIKE ?", (like,)).fetchone()[0]

    def test_the_page_lists_the_whole_chamber(self):
        members, as_of = arr.parse_wikipedia_roster(self.page, "2026-10-21")
        self.assertEqual(len(members), 257)
        self.assertEqual(as_of, "2026-05-14")
        self.assertEqual(members[0], {"name": "ANSALONI, PABLO", "district": "BUENOS AIRES",
                                      "bloc": "LA LIBERTAD AVANZA", "term_start": "2023-12-10",
                                      "term_end": "2027-12-09"})
        self.assertEqual(len({m["district"] for m in members}), 24)
        names = {m["name"] for m in members}
        self.assertIn("IBAÑEZ, MARIA CECILIA", names)      # Ñ kept, vowels folded
        # A substitute's seat dates from when they took it, not the list's term.
        self.assertIn("2026-08-26", {m["term_start"] for m in members})
        # Before the Cámara sat, nobody on it was sitting.
        self.assertEqual(arr.parse_wikipedia_roster(self.page, "2023-01-01")[0], [])

    def test_the_page_is_the_current_chamber(self):
        self.assertEqual(arr.chamber_period("2026-10-21"), (2025, 2027))
        self.assertEqual(arr.chamber_period("2027-12-09"), (2025, 2027))
        self.assertEqual(arr.chamber_period("2027-12-10"), (2027, 2029))
        self.assertEqual(arr.chamber_period("2025-12-09"), (2023, 2025))

    def test_names_match_hcdn_printings_but_never_guess(self):
        same = arr.same_diputado
        self.assertTrue(same("IBAÑEZ, MARIA CECILIA", "CORDOBA", "IBAEZ, MARIA CECILIA", "CORDOBA"))
        self.assertTrue(same("BOLUKALO LEMOINE, LILIA ADELA", "BUENOS AIRES",
                             "LEMOINE, LILIA", "BUENOS AIRES"))
        self.assertTrue(same("VELAZQUEZ, MARIA ELENA", "BUENOS AIRES",
                             "VELAZQUEZ, M. ELENA", "BUENOS AIRES"))
        self.assertTrue(same("ALI, ERNESTO NADER", "SAN LUIS", 'ALI, ERNESTO "PIPI"', "SAN LUIS"))
        self.assertFalse(same("VELAZQUEZ, MARIA ELENA", "SALTA",       # another district
                              "VELAZQUEZ, M. ELENA", "BUENOS AIRES"))
        self.assertFalse(same("BENEGAS LYNCH, ALBERTO", "BUENOS AIRES",
                              "BENEGAS LYNCH, BERTIE", "BUENOS AIRES"))
        rows = [("dip/A", "MONTENEGRO, GUILLERMO", "BUENOS AIRES"),
                ("dip/B", "MONTENEGRO, GUILLERMO JOSE", "BUENOS AIRES")]
        self.assertIsNone(arr._match_one("MONTENEGRO, GUILLERMO MAXIMILIANO", "BUENOS AIRES", rows))
        self.assertEqual(arr._match_one("MONTENEGRO, GUILLERMO", "BUENOS AIRES", rows), "dip/A")

    def test_a_refused_roster_is_read_from_wikipedia(self):
        c, w = FakeClient(fail=("datos.hcdn",)), self.wp_client()
        self.assertEqual(self.datos(c, w), ("roster", 1))      # HCDN's refusal stays a gap
        self.assertEqual((len(c.calls), len(w.calls)), (1, 1))
        self.assertEqual(self.sitting("dip/wp-%"), 257)
        row = self.conn.execute("SELECT chamber, name, bloc, province, term_start, term_end "
                                "FROM ar_members WHERE member_key='dip/wp-ansaloni-pablo'").fetchone()
        self.assertEqual(tuple(row), ("diputados", "ANSALONI, PABLO", "LA LIBERTAD AVANZA",
                                      "BUENOS AIRES", "2023-12-10", "2027-12-09"))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM gaps").fetchone()[0], 1)
        self.assertTrue(any("es.wikipedia.org" in line for line in self.log))
        # The roster is now fresh: next week the request goes to the register.
        self.assertIsNone(arr.roster_due(self.conn, "2026-10-31"))

    def test_both_refused_is_two_gaps_and_nothing_stored(self):
        c = FakeClient(fail=("datos.hcdn",))
        self.assertEqual(self.datos(c, FakeClient(fail=("wikipedia",))), ("roster", 2))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM gaps").fetchone()[0], 2)
        # A page that no longer lists the chamber is refused, not stored.
        self.assertEqual(self.datos(c, self.wp_client("<html></html>")), ("roster", 2))
        self.assertEqual(self.sitting("dip/%"), 0)

    def test_hcdn_keys_are_kept_when_the_store_has_them(self):
        arr.pull_diputados(self.conn, FakeClient({arr.DIPUTADOS_RES: fixture("hcdn_diputados.json")}),
                           "2026-10-21")
        n, matched = arr.pull_diputados_fallback(self.conn, self.wp_client(), "2026-10-21",
                                                 log=self.log.append)
        self.assertEqual((n, matched), (257, 256))
        self.assertEqual(self.sitting("dip/HCDN%"), 256)
        # HCDN's spelling and bloc stand under its key.
        self.assertEqual(tuple(self.conn.execute(
            "SELECT name, bloc FROM ar_members WHERE member_key='dip/HCDN3166'").fetchone()),
            ("AGUERO, GUILLERMO CESAR", "UCR - UNIN CVICA RADICAL"))
        # The one HCDN prints by another given name stands in under a Wikipedia key.
        self.assertEqual(self.sitting("dip/wp-%"), 1)

    def test_the_hcdn_roster_retires_the_stand_ins(self):
        arr.pull_diputados_fallback(self.conn, self.wp_client(), "2026-10-21", log=self.log.append)
        self.conn.execute("INSERT INTO ar_votes (division_key, member_key, position, bloc, province) "
                          "VALUES ('dip-acta-1', 'dip/wp-ibanez-maria-cecilia', 'AFIRMATIVO', "
                          "'X', 'CORDOBA')")
        arr.pull_diputados(self.conn, FakeClient({arr.DIPUTADOS_RES: fixture("hcdn_diputados.json")}),
                           "2026-11-21")
        self.assertEqual(self.sitting("dip/HCDN%"), 257)
        left = self.conn.execute("SELECT member_key, current FROM ar_members "
                                 "WHERE member_key LIKE 'dip/wp-%'").fetchall()
        self.assertEqual([tuple(r) for r in left], [("dip/wp-benegas-lynch-alberto", 0)])
        moved = self.conn.execute("SELECT m.name FROM ar_votes v JOIN ar_members m "
                                  "USING (member_key) WHERE v.division_key='dip-acta-1'").fetchone()
        self.assertEqual(moved[0], "IBAEZ, MARIA CECILIA")


class RegisterRotationTests(unittest.TestCase):
    """The register's one month a turn rotates (21 October 2026, approved by
    Chris): the month just ended once more 1-2 weeks after it closes, every
    third turn one older month back to March 2024, otherwise this month."""

    def setUp(self):
        self.conn = store()
        self.tax = arr.load_terms(os.path.join(ROOT, "config", "no-such-taxonomy.yaml"))
        self.wl = arr.empty_watchlist()
        self.log = []

    def run_on(self, today, fail=False):
        client = FakeClient(fail=("datos.hcdn",)) if fail else \
            FakeClient({"datastore_search_sql": fixture("hcdn_proyectos.json")})
        rows, ours, gaps = arr.pull_proyectos(self.conn, client, today, self.tax, self.wl,
                                              log=self.log.append)
        self.assertEqual(len(client.calls), 1)            # always exactly one request
        return client.calls[0], gaps

    def test_weekly_runs_rotate_current_late_and_backfill(self):
        seen = []
        for today in ("2026-10-24", "2026-10-31", "2026-11-07", "2026-11-14", "2026-11-21",
                      "2026-11-28", "2026-12-05", "2026-12-12", "2026-12-19"):
            seen.append(arr.register_turn(self.conn, today)[:2])
            self.run_on(today)
        self.assertEqual(seen, [
            ("current", "2026-10-01"), ("current", "2026-10-01"),
            ("backfill", "2026-09-01"),                    # the month before last first
            ("late", "2026-10-01"),                        # 13 days after October closed
            ("current", "2026-11-01"), ("backfill", "2026-08-01"),
            ("current", "2026-12-01"), ("late", "2026-11-01"), ("backfill", "2026-07-01")])
        state = json.loads(self.conn.execute(
            "SELECT payload FROM ar_reads WHERE read_key='register/rotation'").fetchone()[0])
        self.assertEqual(state, {"since_backfill": 0, "cursor": "2026-07-01"})

    def test_the_late_reread_is_once_and_only_one_to_three_weeks_after(self):
        self.assertEqual(arr.register_turn(self.conn, "2026-11-06")[0], "current")   # day 5
        self.assertEqual(arr.register_turn(self.conn, "2026-11-08")[:2], ("late", "2026-10-01"))
        self.assertEqual(arr.register_turn(self.conn, "2026-11-21")[0], "late")      # day 20
        self.assertEqual(arr.register_turn(self.conn, "2026-11-22")[0], "current")   # day 21
        self.run_on("2026-11-08")
        self.assertEqual(arr.register_turn(self.conn, "2026-11-15")[0], "current")
        # A read of October during October does not count as the late one.
        conn2 = store()
        arr.record_turn(conn2, "2026-10-31", "current", "2026-10-01", 5)
        self.assertEqual(arr.register_turn(conn2, "2026-11-10")[0], "late")

    def test_a_refused_turn_moves_nothing(self):
        for today in ("2026-10-24", "2026-10-31"):
            self.run_on(today)
        url, gaps = self.run_on("2026-11-04", fail=True)
        self.assertEqual(gaps, 1)
        self.assertIn("2026-09-01", url)
        self.assertEqual(arr.register_turn(self.conn, "2026-11-05")[:2], ("backfill", "2026-09-01"))

    def test_the_backfill_stops_at_the_floor(self):
        arr.record_turn(self.conn, "2026-10-01", "backfill", "2024-03-01", 600)
        for today in ("2026-10-02", "2026-10-03"):
            arr.record_turn(self.conn, today, "current", "2026-10-01", 1)
        self.assertEqual(arr.register_turn(self.conn, "2026-10-04")[:2], ("current", "2026-10-01"))
        arr.record_turn(self.conn, "2026-10-01", "backfill", "2024-04-01", 600)
        for today in ("2026-10-02", "2026-10-03"):
            arr.record_turn(self.conn, today, "current", "2026-10-01", 1)
        self.assertEqual(arr.register_turn(self.conn, "2026-10-04")[:2], ("backfill", "2024-03-01"))

    def test_the_weekly_still_asks_datos_once(self):
        self.assertEqual(arr.DATOS_MAX_REQUESTS, 1)
        self.assertEqual(arr.BACKFILL_EVERY, 3)


class OrdenAndBackfillTests(unittest.TestCase):
    """21 October 2026: actas linked to their bills through the Orden del Día,
    the Senate backfill to 2023, and the foreign ministry's name."""

    def setUp(self):
        self.conn = store()
        self.tax = arr.load_terms(os.path.join(ROOT, "config", "no-such-taxonomy.yaml"))
        self.wl = arr.empty_watchlist()
        self.log = []

    def test_an_orden_del_dia_lists_its_expedientes(self):
        exps = arr.parse_orden_dia(fixture("orden_dia_402.html"))
        self.assertEqual([e[0] for e in exps], ["sen/3-CD-2026", "sen/909-S-2026"])
        self.assertEqual(arr.parse_orden_dia("<html>no table</html>"), [])

    def test_an_orden_is_read_once_and_links_the_acta(self):
        client = FakeClient(senate_pages())
        arr.pull_senate(self.conn, client, TODAY, [2026], self.tax, self.wl, log=self.log.append)
        od_calls = [c for c in client.calls if "ordenDelDia" in c]
        self.assertEqual(len(od_calls), len(set(od_calls)))
        linked = self.conn.execute("SELECT exp_keys FROM ar_divisions WHERE exp_keys LIKE "
                                   "'%sen/909-S-2026%'").fetchall()
        self.assertTrue(linked)
        self.assertTrue(self.conn.execute("SELECT 1 FROM ar_reads WHERE kind='od'").fetchone())

    def test_stored_actas_without_a_link_are_repaired(self):
        pages = senate_pages()
        pages.pop("ordenDelDiaResultadoLink/")
        arr.pull_senate(self.conn, FakeClient(pages), TODAY, [2026], self.tax, self.wl,
                        log=self.log.append)
        unlinked = self.conn.execute("SELECT COUNT(*) FROM ar_divisions WHERE exp_keys='[]' AND "
                                     "orders != '[]'").fetchone()[0]
        self.assertGreater(unlinked, 0)
        s = arr.pull_senate(self.conn, FakeClient(senate_pages()), TODAY, [], self.tax, self.wl,
                            log=self.log.append)
        self.assertEqual(s["relinked"], unlinked)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM ar_divisions WHERE exp_keys='[]' "
                                           "AND orders != '[]'").fetchone()[0], 0)

    def test_the_backfill_walks_back_and_stops_at_a_finished_year(self):
        self.assertEqual(arr.senate_years(self.conn, "2026-10-21", first=2023),
                         [2026, 2025, 2024, 2023])
        self.assertEqual(arr.senate_years(self.conn, "2027-01-15", first=2023),
                         [2027, 2026, 2025, 2024, 2023])
        arr.pull_senate(self.conn, FakeClient(senate_pages()), "2026-10-21", [2025], self.tax,
                        self.wl, log=self.log.append)
        self.assertEqual(arr.senate_years(self.conn, "2026-10-21", first=2023), [2026, 2024, 2023])
        # The current year is never marked finished.
        arr.pull_senate(self.conn, FakeClient(senate_pages()), "2026-10-21", [2026], self.tax,
                        self.wl, log=self.log.append)
        self.assertIn(2026, arr.senate_years(self.conn, "2026-10-21"))

    def test_the_backfill_reaches_back_to_2010(self):
        """8 December 2026: 2010-22 had never been asked for."""
        years = arr.senate_years(self.conn, "2026-12-08")
        self.assertEqual(years[-1], 2010)
        self.assertEqual(len(years), 17)

    def test_a_real_listing_with_no_acta_is_marked_and_not_asked_again(self):
        empty = '<form name="busqueda_actas"><select name="busqueda_actas[anio]"></select></form>'
        arr.pull_senate(self.conn, FakeClient(senate_pages(**{"actas?anio=2011": empty})),
                        "2026-12-08", [2011], self.tax, self.wl, log=self.log.append)
        self.assertNotIn(2011, arr.senate_years(self.conn, "2026-12-08"))

    def test_an_error_page_with_no_form_is_not_marked(self):
        arr.pull_senate(self.conn, FakeClient(senate_pages(**{"actas?anio=2011": "<p>Error</p>"})),
                        "2026-12-08", [2011], self.tax, self.wl, log=self.log.append)
        self.assertIn(2011, arr.senate_years(self.conn, "2026-12-08"))

    def test_the_foreign_ministry_is_not_worship(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "taxonomy-es.yaml")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write('version: test\nareas:\n  8_religious_freedom:\n    tier1: []\n'
                         '    tier2: ["culto*"]\nexclusions_global: []\n')
            tax = arr.load_terms(path)
        title = ("Acuerdos para el ascenso de diplomaticos pertenecientes al Ministerio de "
                 "Relaciones Exteriores, Comercio Internacional y Culto.")
        self.assertEqual(arr.classify_division(tax, self.wl, title, [])[1], [])
        self.assertEqual(arr.classify_division(tax, self.wl, "Ley de libertad de culto", [])[1], [8])
        self.assertEqual(arr.classify_bill(tax, self.wl, "sen/1-PE-2025", title.upper()).issue_areas, [])
        older = "MINISTERIO DE RELACIONES EXTERIORES Y CULTO: REMITE NOTA ENVIADA POR EL CIUDADANO"
        self.assertEqual(arr.classify_bill(tax, self.wl, "sen/422-OV-2018", older).issue_areas, [])

    def test_ley_27743_is_not_palliative_care(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "taxonomy-es.yaml")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write('version: test\nareas:\n  2_euthanasia:\n    tier1: []\n'
                         '    tier2: ["paliativ*"]\nexclusions_global: []\n')
            tax = arr.load_terms(path)
        self.assertEqual(arr.classify_division(
            tax, self.wl, "Medidas Fiscales Paliativas y Relevantes. Título V.", [])[1], [])
        self.assertEqual(arr.classify_division(tax, self.wl, "Ley de cuidados paliativos", [])[1], [2])
