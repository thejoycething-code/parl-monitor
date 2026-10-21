"""Colombia's committee seats (src/member_intel.fetch_co) and both chambers'
sittings ahead (src/agendas/co.py), added 21 October 2026 (branch
co-committees). Fixtures captured from the live sites that day through the
guard and trimmed (tests/fixtures/member_intel/co-*, tests/fixtures/agenda/
co-*): the Cámara's replies keep the seats' names and offices only (no
telephone, e-mail or office), the Senate's pages their article only, and
the PDFs are kept as their extracted text."""
import gzip
import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import agenda, member_intel as mi  # noqa: E402
from src.agendas import co  # noqa: E402
from tests.test_country_agenda import FakeClient  # noqa: E402

MI = os.path.join(ROOT, "tests", "fixtures", "member_intel")
AG = os.path.join(ROOT, "tests", "fixtures", "agenda")
ROBOTS = "User-agent: *\nDisallow: /wp-admin/\nAllow: /wp-admin/admin-ajax.php\n"


def text(folder, name):
    with gzip.open(os.path.join(folder, name), "rt", encoding="utf-8") as fh:
        return fh.read()


def js(folder, name):
    return json.loads(text(folder, name))


def store():
    """co_members as tools/co_rollcalls.py keys them (folded name, surname first)."""
    conn = mi.ensure(sqlite3.connect(":memory:"))
    conn.execute("CREATE TABLE co_members (member_key TEXT PRIMARY KEY, chamber TEXT, name TEXT, "
                 "party TEXT, department TEXT, source TEXT, first_seen TEXT, last_seen TEXT)")
    conn.executemany("INSERT INTO co_members (member_key, chamber, name) VALUES (?,?,?)", [
        ("camara/bermudez lasso alexander harley", "camara", "BERMÚDEZ LASSO ALEXANDER HARLEY"),
        ("camara/radi chemas samir eduardo", "camara", "RADI CHEMAS SAMIR EDUARDO"),
        ("camara/alvarado patino arledy", "camara", "ALVARADO PATIÑO ARLEDY"),
        ("senado/cepeda castro ivan", "senado", "Cepeda Castro Iván"),
        # two senators sharing the printed words: never guessed
        ("senado/gomez martinez enrique luis", "senado", "Gómez Martínez Enrique Luis"),
        ("senado/gomez martinez enrique jose", "senado", "Gómez Martínez Enrique José"),
    ])
    return conn


class CamaraSeats(unittest.TestCase):
    def test_pages_that_load_members(self):
        got = mi.co_camara_committee_pages(js(MI, "co-camara-pages.json.gz"))
        self.assertEqual(got, [("4", "20", "2026-2027", "Comisión Cuarta"),
                               ("1", "20", "2026-2027", "Comisión Primera")])  # not Secretaría General

    def test_seats_with_the_mesa_and_no_staff(self):
        rows = mi.parse_co_camara_committee(text(MI, "co-camara-comision-4.html.gz"), "4",
                                            "Comisión Cuarta", mi.co_name_keys(store()))
        self.assertEqual(len(rows), 29)
        roles = {r["name"]: r["role"] for r in rows}
        self.assertEqual(roles["Alexander Harley Bermúdez Lasso"], "Presidente")
        self.assertEqual(roles["José Alejandro Martínez Sánchez"], "Vicepresidente")
        self.assertNotIn("Claudia Patricia Santamaría Peña", roles)       # the subsecretaria
        bermudez = next(r for r in rows if r["name"].startswith("Alexander"))
        self.assertEqual((bermudez["member_key"], bermudez["group_key"], bermudez["group_type"]),
                         ("camara/bermudez lasso alexander harley", "camara/4",
                          "Comisión constitucional permanente de la Cámara"))
        sabogal = next(r for r in rows if r["name"].startswith("Maria Janeth"))
        self.assertEqual((sabogal["member_key"], sabogal["member_ref"]),
                         (None, "maria-janeth-sabogal-robles"))           # not in co_members
        self.assertNotIn("@", repr(rows))
        self.assertEqual(mi.parse_co_camara_committee("<div>no seats</div>", "9", "x"), [])

    def test_group_types(self):
        self.assertEqual(mi.co_camara_group_type("Comisión Legal para la Equidad de la Mujer del Congreso"),
                         "Comisión legal de la Cámara")
        self.assertEqual(mi.co_camara_group_type("Comisión Especial Ordenamiento Territorial"),
                         "Comisión especial de la Cámara")


class SenadoSeats(unittest.TestCase):
    def parse(self, name, grp, slug, conn=None):
        return mi.parse_co_senado_committee(text(MI, name), grp, slug,
                                            mi.co_name_keys(conn) if conn else None)

    def test_the_menu_links_27_committees(self):
        links = mi.co_senado_committee_links(text(MI, "co-senado-comisiones.html.gz"))
        self.assertEqual(len(links), 27)
        self.assertIn(("constitucionales", "comision-primera"), links)
        self.assertIn(("comisiones-legales", "equidad-de-la-mujer"), links)

    def test_bullet_layout_with_the_mesa(self):
        rows = self.parse("co-senado-comision-primera.html.gz", "constitucionales",
                          "comision-primera", store())
        self.assertEqual(len(rows), 20)
        roles = {r["name"]: r["role"] for r in rows}
        self.assertEqual(roles["Enrique Gómez Martínez"], "Presidente")
        self.assertEqual(roles["Nicolás Gómez Medina"], "Vicepresidente")     # 'José Nicolás' in the mesa
        self.assertIn("Jonathan Ferney Pulido", roles)                        # the nickname dropped
        self.assertNotIn("Antonio Emiliano Rivera Bravo", roles)              # the secretary
        keys = {r["name"]: r["member_key"] for r in rows}
        self.assertEqual(keys["Iván Cepeda Castro"], "senado/cepeda castro ivan")
        self.assertIsNone(keys["Enrique Gómez Martínez"])                     # two listed: never guessed
        self.assertEqual(rows[0]["group_type"], "Comisión constitucional permanente del Senado")

    def test_name_then_party_layout(self):
        rows = self.parse("co-senado-comision-sexta.html.gz", "constitucionales", "comision-sexta")
        self.assertEqual(len(rows), 13)
        self.assertNotIn("Pacto Histórico", [r["name"] for r in rows])
        self.assertEqual({r["name"]: r["role"] for r in rows}["Carlos Eduardo Guevara Villabón"],
                         "Presidente")

    def test_bicameral_honorifics_name_the_chamber(self):
        conn = store()
        rows = self.parse("co-senado-equidad-de-la-mujer.html.gz", "comisiones-legales",
                          "equidad-de-la-mujer", conn)
        self.assertEqual(len(rows), 21)
        reps = [r for r in rows if r["group_type"].endswith("(Representante)")]
        self.assertEqual(len(reps), 12)
        arledy = next(r for r in rows if r["name"] == "Arledy Alvarado Patiño")
        self.assertEqual(arledy["member_key"], "camara/alvarado patino arledy")
        self.assertEqual({r["name"]: r["role"] for r in rows}["Jezmi Lizeth Barraza Arraut"], "Presidenta")

    def test_numbered_capitals_and_bare_lists(self):
        etica = self.parse("co-senado-etica-y-estatuto-del-congresista.html.gz", "comisiones-legales",
                           "etica-y-estatuto-del-congresista")
        self.assertEqual(len(etica), 11)
        self.assertIn("Selmen David Arana Cano", [r["name"] for r in etica])
        paz = self.parse("co-senado-accidental-de-paz.html.gz", "comisiones-legales", "accidental-de-paz")
        self.assertEqual(len(paz), 11)
        self.assertEqual({r["name"]: r["role"] for r in paz}["Monedero Rivera Álvaro Henry"], "Presidente")
        cot = self.parse("co-senado-ordenamiento-territorial.html.gz", "especiales",
                         "ordenamiento-territorial")
        self.assertEqual(len(cot), 11)
        self.assertNotIn("Centro Democrático", [r["name"] for r in cot])
        self.assertNotIn("Amanda Arrieta Gomez", [r["name"] for r in cot])   # secretaria general
        afro = self.parse("co-senado-para-la-proteccion-de-los-derechos-de-la.html.gz",
                          "comisiones-legales", "afro")
        self.assertEqual((len(afro), sum(r["group_type"].endswith("(Representante)") for r in afro)),
                         (49, 40))

    def test_a_page_listing_nobody(self):
        self.assertEqual(self.parse("co-senado-costa-caribe.html.gz", "accidentales", "costa-caribe"), [])


class FetchSeats(unittest.TestCase):
    class Client(FakeClient):
        def post_form(self, url, fields, feed, slug, timeout=None, archive=False, **kw):
            self.asked.append((url, dict(fields)))
            return text(MI, "co-camara-comision-{0}.html.gz".format(fields["comision_id"]))

    def client(self, senado_fails=False):
        senate = {"/index.php/comisiones/constitucionales/comision-primera":
                  text(MI, "co-senado-comision-primera.html.gz"),
                  "/index.php/comisiones/": "<html><body>nada</body></html>",
                  "/index.php/comisiones": text(MI, "co-senado-comisiones.html.gz")}
        if senado_fails:
            from src.http import FetchError
            senate = {"senado.gov.co/index.php": FetchError("u", "f", "s", 4, "timed out")}
        return self.Client(dict({"robots.txt": ROBOTS,
                                 "wp/v2/search": js(MI, "co-camara-search.json.gz"),
                                 "wp/v2/pages": js(MI, "co-camara-pages.json.gz")}, **senate))

    def test_both_chambers(self):
        conn = store()
        client = self.client()
        lines = []
        got = mi.fetch_co(conn, client, "2026-10-21", log=lines.append)
        camara, _i, full, note = got["co-camara-comisiones"]
        self.assertEqual((len(camara), full), (68, True))
        self.assertEqual(note, "2 of 2 committees list members, legislatura 2026-2027")
        posts = [a for a in client.asked if isinstance(a, tuple)]
        self.assertEqual(posts[0][1], {"action": "cargar_contenido_legislatura", "legislatura_id": "20",
                                       "comision_id": "4"})
        senado = got["co-senado-comisiones"][0]
        self.assertEqual(len(senado), 20)
        self.assertEqual(got["co-senado-comisiones"][3], "1 of 27 committee pages list members")
        done = mi.collect(conn, client, "co", "2026-10-21", log=lambda *a: None)
        self.assertEqual(done, {"co-camara-comisiones": (68, 0), "co-senado-comisiones": (20, 0)})

    def test_one_chamber_failing_is_a_gap_not_the_other(self):
        lines = []
        got = mi.fetch_co(store(), self.client(senado_fails=True), "2026-10-21", log=lines.append)
        self.assertEqual(list(got), ["co-camara-comisiones"])
        self.assertTrue(any(line.startswith("  [gap] member-intel co-senado-comisiones") for line in lines))


class Refs(unittest.TestCase):
    def test_bill_numbers_with_their_chamber(self):
        self.assertEqual(co.refs_of("Proyecto de Ley No. 296 de 2026 Senado - 433 de 2026 Cámara"),
                         ["senado/2026/296", "camara/2026/433"])
        self.assertEqual(co.refs_of("Audiencia Pública – P.L.E. 041/26 Cámara acum P.L.E. 055/26 C, "
                                    "P.L.E. 263/26 C"),
                         ["camara/2026/41", "camara/2026/55", "camara/2026/263"])
        self.assertEqual(co.refs_of("Ponencia-Primer-Debate-P.L.-216-2026C.-SAF-ley-2.pdf"),
                         ["camara/2026/216"])
        self.assertEqual(co.refs_of("Proyecto de L ey N° 152 de 20 26 Cámara"), ["camara/2026/152"])

    def test_gacetas_and_laws_are_not_bills(self):
        self.assertEqual(co.refs_of("Gaceta N° 1516/2026 Proyecto Original Cámara: Gaceta No. 1516/2026; "
                                    "la Ley 418 de 1997; Ley 1257 de 2008"), [])

    def test_senate_document_spans(self):
        self.assertEqual(co.senado_span("del-19-al-23-de-octubre-de-2026"), ("2026-10-19", "2026-10-23"))
        self.assertEqual(co.senado_span("del-28-de-septiembre-al-2-de-octubre-de-2026"),
                         ("2026-09-28", "2026-10-02"))
        docs = co.senado_docs(text(AG, "co-senado-agenda-lista.html.gz"))
        self.assertEqual(docs[0][:1] + docs[0][2:], ("9671", "2026-10-19", "2026-10-23"))


class CamaraAgenda(unittest.TestCase):
    def terms(self):
        return (co.term_names(js(AG, "co-camara-comision-evento.json.gz")),
                co.term_names(js(AG, "co-camara-evento-tipo.json.gz")),
                co.term_names(js(AG, "co-camara-evento-estado.json.gz")))

    def test_sittings_not_bookings_nor_cancelled(self):
        sittings, dropped = co.parse_camara_events(js(AG, "co-camara-eventos.json.gz"), *self.terms(),
                                                   today="2026-10-21", end="2026-12-23")
        ids = [s["id"] for s in sittings]
        self.assertIn("camara-244255", ids)                    # Comisión Primera, joint sitting
        self.assertIn("camara-244534", ids)                    # untyped: 'C4- AUDIENCIA PÚBLICA ...'
        self.assertNotIn("camara-244296", ids)                 # 'CANCELADA'
        self.assertNotIn("camara-244505", ids)                 # a room booking ('Eventos')
        self.assertEqual(dropped, {"postponed or cancelled": 2})
        joint = next(s for s in sittings if s["id"] == "camara-244255")
        self.assertEqual((joint["date"], joint["time"], joint["body"], joint["kind"]),
                         ("2026-10-21", "10:30", "Cámara, Comisión Primera (sesión conjunta)", "committee"))
        hearing = next(s for s in sittings if s["id"] == "camara-244534")
        self.assertEqual((hearing["date"], hearing["kind"], hearing["refs"]),
                         ("2026-10-29", "hearing", ["camara/2026/422"]))

    def test_a_wrongly_entered_date_falls_back_to_the_title(self):
        ev = {"date": "2026-10-20T12:25:23", "title": {"rendered": "COMISION II ORDEN DEL DIA MIERCOLES "
                                                                   "21 DE OCTUBRE DE 2026"},
              "meta": {"evento_datetime_start": "2026-01-08T08:00"}}
        self.assertEqual(co.event_date(ev), ("2026-10-21", "08:00"))
        ev["title"]["rendered"] = "Orden del día"
        self.assertEqual(co.event_date(ev), (None, None))

    def test_the_order_of_the_day_gives_bills_and_business(self):
        s = {"id": "camara-244255", "date": "2026-10-21", "time": "10:30", "title": "Orden del día",
             "body": "Cámara, Comisión Primera", "kind": "committee", "url": "u", "status": "Vigente",
             "refs": []}
        p = co.camara_point(s, text(AG, "co-camara-orden-244255.txt.gz"))
        self.assertEqual(p["refs"], ["senado/2026/296", "camara/2026/433"])
        self.assertIn("Ley 418 de 1997", p["detail"])
        self.assertNotIn("Ponentes", p["text"])


class SenadoAgenda(unittest.TestCase):
    def test_sittings_under_their_day(self):
        pts = co.parse_senado_agenda(text(AG, "co-senado-agenda-9671.txt.gz"), "9671")
        self.assertEqual(len(pts), 9)
        first = pts[0]
        self.assertEqual((first["date"], first["time"], first["body"], first["kind"]),
                         ("2026-10-19", "09:00", "Senado, Plenaria", "plenary"))
        self.assertEqual(first["refs"], ["senado/2026/111", "camara/2026/152"])
        cot = next(p for p in pts if "Ordenamiento" in p["body"])
        self.assertEqual((cot["date"], cot["time"]), ("2026-10-21", "08:30"))
        self.assertIn("control político", cot["title"])
        self.assertEqual(len({p["item_id"] for p in pts}), 9)


class FetchAgenda(unittest.TestCase):
    def client(self):
        class Client(FakeClient):
            def get_bytes(self, url, feed, slug, timeout=None, **kw):
                self.asked.append(url)
                return url.encode()
        return Client({"robots.txt": ROBOTS,
                       "comision_evento?": js(AG, "co-camara-comision-evento.json.gz"),
                       "evento_tipo?": js(AG, "co-camara-evento-tipo.json.gz"),
                       "evento-estado?": js(AG, "co-camara-evento-estado.json.gz"),
                       "wp/v2/evento?": js(AG, "co-camara-eventos.json.gz"),
                       "agenda-legislativa-actual": text(AG, "co-senado-agenda-lista.html.gz")})

    def setUp(self):
        self._pdf = co.pdf_text

        def fake_pdf(raw, layout=False):
            url = raw.decode()
            if "9671" in url:
                return text(AG, "co-senado-agenda-9671.txt.gz")
            if "CONJUNTAS-MIERCOLES-21" in url:
                return text(AG, "co-camara-orden-244255.txt.gz")
            return ""                                            # a scan: no text layer
        co.pdf_text = fake_pdf

    def tearDown(self):
        co.pdf_text = self._pdf

    def test_both_chambers_through_the_guard_and_into_the_store(self):
        from src import db
        from src.robots_guard import guard
        client = self.client()
        conn = db.init_db(sqlite3.connect(":memory:"))
        conn.execute("INSERT INTO co_bills (bill_key, chamber, year, number, title, areas, tier) "
                     "VALUES ('camara/2026/433', 'camara', 2026, 433, 'Orden público', '[]', NULL)")
        n, ours, gaps = agenda.collect(conn, "co", guard(client, "country-agenda"), "2026-10-21",
                                       log=lambda *a: None)
        self.assertEqual(gaps, 0)
        kinds = dict(conn.execute("SELECT substr(item_id, 1, 6), COUNT(*) FROM country_agenda "
                                  "WHERE cc = 'co' GROUP BY 1"))
        self.assertEqual(kinds, {"camara": 10, "senado": 4})
        self.assertEqual(n, 14)
        row = conn.execute("SELECT bill_keys, body FROM country_agenda WHERE item_id = 'camara-244255'").fetchone()
        self.assertEqual(row, ('["camara/2026/433"]', "Cámara, Comisión Primera (sesión conjunta)"))
        run = conn.execute("SELECT items, next_sitting, note FROM country_agenda_runs WHERE cc='co'").fetchone()
        self.assertEqual(run[0], 14)
        self.assertIn("Senate: 4 sitting(s) ahead from 1 weekly agenda(s)", run[2])
        self.assertTrue(any("/file" in u for u in client.asked if isinstance(u, str)))

    def test_on_our_ground_through_the_watchlist_and_the_taxonomy(self):
        wl = agenda.adapter_or_latam("co")
        pts = [agenda.point("a", "2026-10-22", "Audiencia", "Cámara, Comisión Primera", "committee",
                            refs=["camara/2026/114"], text="reforma constitucional"),
               agenda.point("b", "2026-10-22", "x", "Senado, Comisión Primera", "committee",
                            text="Por medio del cual se reglamenta la eutanasia")]
        from src import country_edition as ce
        got = agenda.classify(sqlite3.connect(":memory:"), co, pts, agenda.taxonomies(wl),
                              ce.watchlist_of(wl))
        self.assertEqual(got[0]["watch_keys"], ["camara/2026/114"])
        self.assertTrue(agenda.on_ground(got[0]) and agenda.on_ground(got[1]))
        self.assertEqual(got[1]["own_areas"], [2])


if __name__ == "__main__":
    unittest.main()
