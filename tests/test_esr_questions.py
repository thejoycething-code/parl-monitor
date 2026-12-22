"""Spain's regional parliaments' questions (tools/esr_questions.py), on the pages scoped on
11 December 2026 (tests/fixtures/es_regions_q)."""

import os
import sqlite3
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import esr_chamber  # noqa: E402
import esr_questions as q  # noqa: E402
from src import db, drain, es_regions_store  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "es_regions_q")
FIX2 = os.path.join(ROOT, "tests", "fixtures", "es_regions_q2")
FIX3 = os.path.join(ROOT, "tests", "fixtures", "es_regions_q3")


def text(name, enc="utf-8", where=FIX):
    with open(os.path.join(where, name), encoding=enc, errors="replace") as fh:
        return fh.read()


class Parsers(unittest.TestCase):
    def test_cantabria_list_carries_asker_and_date(self):
        rows = q.parse_cb_list(text("cb-q-list.html"), "written")
        self.assertEqual(len(rows), 20)
        r = [x for x in rows if x["question_id"] == "cb:11L/5300-2454"][0]
        self.assertEqual((r["date"], r["asker"], r["party"]),
                         ("2026-12-02", "Pedro José Hernando García", "Grupo Parlamentario Regionalista"))

    def test_cantabria_unattached_deputy(self):
        row = ('<tr><td class="views-field views-field-field-numexp"><a href="/a/b">11L/5300-9</a></td>'
               '<td class="views-field views-field-field-extracto">Pregunta relativa a X, presentada por '
               'D. Cristóbal Palacio Ruiz, Diputado no adscrito</td></tr>')
        r = q.parse_cb_list(row, "written")[0]
        self.assertEqual((r["asker"], r["party"]), ("Cristóbal Palacio Ruiz", "Diputado no adscrito"))

    def test_andalucia_pairs_askers_with_their_own_number(self):
        rows = q.parse_an_list(text("an-q-list.html", "latin-1"))
        self.assertEqual(len(rows), 5)
        self.assertEqual(rows[0]["question_id"], "an:13-26/POP-000688")
        self.assertTrue(rows[0]["asker"].startswith("José Aurelio Aguilar Román; "))
        self.assertEqual(rows[0]["party"], "G.P. Socialista")
        self.assertEqual(rows[0]["date"], "2026-12-04")
        self.assertTrue(rows[0]["title"].endswith("listas de espera sanitarias en Andalucía"))
        self.assertEqual(rows[2]["asker"], "Esperanza Gómez Corona")

    def test_la_rioja(self):
        rows = q.parse_ri_list(text("ri-q-list-proponent.html"), "written")
        self.assertEqual(len(rows), 10)
        self.assertEqual(rows[0]["question_id"], "ri:11L/PES-2568")
        self.assertEqual(rows[0]["date"], "2026-10-21")
        self.assertEqual(q.parse_ri_item(text("ri-q-item.html")),
                         ("Miguel María González de Legarra", "Grupo Parlamentario Socialista"))
        self.assertTrue(q.parse_ri_list(text("ri-q-list-last-page.html"), "written"))

    def test_canarias_item(self):
        self.assertEqual(q.parse_cn_item(text("cn-q-item.html")), ("Paula Jover Linares", "GP VOX", "2026-01-15"))

    def test_aragon(self):
        rows = q.parse_ar_view(text("ar-q-view.html"))
        self.assertEqual(rows[0]["question_id"], "ar:1/26")
        self.assertTrue(all(r["question_id"].endswith("/26") for r in rows))
        asker, party, kind, boca = q.parse_ar_item(text("ar-q-item.html"))
        self.assertEqual((asker, party, kind), ("Darío Villagrasa Villagrasa", "G.P. Socialista", "escrita"))
        self.assertTrue(boca.startswith(q.AR_HOST + "/bases/boca2.nsf/"))
        self.assertEqual(q.ar_dates(text("ar-q-boca.html")), "2026-03-17")
        self.assertEqual(q.ar_dates("PREGUNTA ... En Zaragoza, a 6 de abril de 2022 El Portavoz"), "2022-04-06")
        self.assertTrue(q.ar_boca_pdf('<a href="https://bases.cortesaragon.es/bases/original.nsf/(BOCAID)/6F/$File/ATTS63G6.pdf?OpenElement">'))
        self.assertTrue(q.ar_boca_pdf('<a href="https://bases.cortesaragon.es/bases/original.nsf/(BOCAID)/1/$File/BOCA 65.pdf?OpenElement">')
                        .endswith("/BOCA%2065.pdf?OpenElement"))
        q.ar_boca_pdf('<a href="https://bases.cortesaragon.es/bases/original.nsf/(BOCAID)/1/$File/BOCA número 7.pdf?OpenElement">').encode("ascii")

    def test_extremadura(self):
        rows = q.parse_ex_list(text("ex-q-list.html", "cp1252"), "written")
        self.assertEqual(len(rows), 20)
        self.assertEqual(rows[0]["question_id"], "ex:PREE-798")
        self.assertEqual(rows[0]["url"], q.EX_HOST + "gdocparlamentario-MTJ8UFJFRS03OTg=-GP")
        self.assertEqual(q.parse_ex_item(text("ex-q-item.html", "cp1252")),
                         ("Bibiano Serrano Calurano", "Grupo Parlamentario Popular", "2026-10-29"))


class WholeLegislature(unittest.TestCase):
    def test_andalucia_by_type(self):
        rows = q.parse_an_list(text("an-q-todos-pe-onepage-trimmed.html", "latin-1", FIX2))
        self.assertEqual(rows[0]["question_id"], "an:13-26/PE-000819")
        self.assertEqual(rows[0]["date"], "2026-12-03")
        self.assertTrue(rows[0]["asker"].startswith("Ángeles Díaz de la Torre; "))
        self.assertGreater(len(rows), 10)
        self.assertIn("tipoespecifico=PE", q.AN_ALL.format(leg=13, t="PE"))
        self.assertIn("situacion=&", q.AN_ALL)

    def test_extremadura_todos(self):
        rows = q.parse_ex_list(text("ex-q-todos-list.html", "cp1252", FIX2), "written")
        self.assertEqual(len(rows), 20)
        page = text("ex-q-todos-item-answered.html", "cp1252", FIX2)
        self.assertEqual(q.parse_ex_item(page), ("David Araujo Gomez", "G.P. Unidas Por Extremadura", "2026-01-23"))
        self.assertEqual(q.ex_answered(page), "2026-03-02")

    def test_extremadura_several_askers(self):
        page = ("<strong>Autor/Remitente</strong> VEGA PRIETO, SORAYA; MEJIAS TAPIA, MANUEL "
                "<strong>Proponente</strong> G.P. VOX")
        self.assertEqual(q.parse_ex_item(page)[0], "Soraya Vega Prieto; Manuel Mejias Tapia")
        page = "<strong>Autor/Remitente</strong> VEGA PRIETO, SORAYA ; "
        self.assertEqual(q.parse_ex_item(page)[0], "Soraya Vega Prieto")

    def test_canarias_oral_search(self):
        rows = q.parse_cn_search(text("cn-q-oral-pleno-trimmed.html", where=FIX2), "oral")
        self.assertEqual(len(rows), 25)
        self.assertEqual(rows[0]["question_id"], "cn:11L/PO/P-0001")
        self.assertEqual(rows[0]["date"], "2023-07-28")
        self.assertTrue(rows[0]["title"].startswith("El planteamiento del Gobierno"))
        self.assertNotIn("Creada", rows[0]["title"])
        self.assertTrue(q.parse_cn_search(text("cn-q-oral-comision-trimmed.html", where=FIX2), "oral-committee"))


class CastillaLaManchaAsturias(unittest.TestCase):
    """11 December 2026: kiniciativas (no asker in the list) and agoranet (newest first, in a session)."""

    def test_castilla_la_mancha_list_and_item(self):
        rows = q.parse_cm_list(text("cm-list-p1.html", where=FIX3))
        self.assertEqual(len(rows), 25)
        self.assertEqual((rows[0]["question_id"], rows[0]["kind"]), ("cm:11/PE-00234", "written"))
        self.assertEqual(q.parse_cm_item(text("cm-item.html", where=FIX3)),
                         ("María José Gil Martínez", "Grupo Parlamentario Popular", "2025-01-29", "2025-02-21"))

    def cm_run(self, today, pages):
        asked, item = [], ["<p class=\"PROPONENTE\">Pérez, Ana (GPP)</p>"]

        class Client:
            def get_text(self, url, feed, slug, **kw):
                asked.append(slug)
                if "/view?" in url:
                    return item[0]
                return ('<dl id="n7"><dd>11<br/>Pregunta Escrita<br/>relativa al aborto, expediente 11/PE-00007'
                        '</dd></dl>') if url.split("&page=")[1].split("&")[0] == "1" else ""
        conn = es_regions_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))

        def run():
            del asked[:]
            q.castilla_la_mancha(q.Ctx(conn, Client(), esr_chamber.taxonomies(), today, drain.Budget(600), pages, 50,
                                       log=lambda *_: None))
            return list(asked)
        return conn, item, run

    def test_castilla_la_mancha_weekly_reads_the_whole_year(self):
        self.assertEqual(self.cm_run("2026-12-14", 2)[2](), ["cm-q-2026-1", "cm-11-PE-00007", "cm-q-2026-2"])
        self.assertEqual([s for s in self.cm_run("2027-01-05", 2)[2]() if "cm-q" in s],
                         ["cm-q-2027-1", "cm-q-2027-2", "cm-q-2026-1", "cm-q-2026-2"])
        self.assertEqual([s for s in self.cm_run("2026-12-14", 1500)[2]() if "cm-q" in s], ["cm-q-1", "cm-q-2"])

    def test_castilla_la_mancha_date_is_filled_in_when_printed(self):
        conn, item, run = self.cm_run("2026-12-14", 2)
        run()
        self.assertIsNone(conn.execute("SELECT date FROM esr_questions").fetchone()[0])
        item[0] += '<p class="TRAMITACION"><a>BOCCLM n&ordm; 300 (18/12/2026) p&aacute;g. 1</a></p>'
        run()
        self.assertEqual(conn.execute("SELECT date FROM esr_questions").fetchone()[0], "2026-12-18")
        self.assertNotIn("cm-11-PE-00007", run())

    def test_castilla_la_mancha_group_question_and_answer_bulletin(self):
        page = ('<p class="PROPONENTE">Grupo Parlamentario Vox</p><p class="TRAMITACION">Formulaci&oacute;n:</p>'
                '<p class="TRAMITACION"><a>BOCCLM n&ordm; 60 (01/07/2024) p&aacute;g. 1</a></p>'
                '<p class="TRAMITACION">Respuesta:</p><p class="TRAMITACION"><a>BOCCLM n&ordm; 72 (16/09/2024)</a></p>')
        self.assertEqual(q.parse_cm_item(page), (None, "Grupo Parlamentario Vox", "2024-07-01", "2024-09-16"))

    def test_castilla_la_mancha_dates_without_the_old_class(self):
        page = ('<td class="field">Tramitaci&oacute;n:</td><td class="value"><p style="text-align: left;">Formulaci&oacute;n:</p>'
                '<p style="text-align: left;"><a href="181.pdf">BOCCLM n&ordm; 181 (31/08/2026) p&aacute;g. 8193</a></p>'
                '<p style="text-align: left;">Traslado de respuesta 25/09/2026</p></td></tr></table><p>Visto (01/01/2020)</p>')
        self.assertEqual(q.parse_cm_item(page)[2:], ("2026-08-31", "2026-09-25"))
        self.assertEqual(q.parse_cm_item("<p>(01/01/2020)</p>")[2:], (None, None))

    def test_asturias_urgent_kinds(self):
        page = ('<dt><a href="/appAst/SConsDetallIniciat?C=12/0187/0100/1&amp;M=0">12/0187/0100/1</a></dt><dd>x</dd>'
                '<dt><a href="/appAst/SConsDetallIniciat?C=12/0252/0001/2&amp;M=0">12/0252/0001/2</a></dt><dd>y</dd>')
        self.assertEqual([r["kind"] for r in q.parse_as_list(page)], ["oral-urgent", "oral-committee-urgent"])

    def test_asturias_list_and_item(self):
        rows = q.parse_as_list(text("as-list-p1.html", "latin-1", FIX3))
        self.assertEqual(len(rows), 20)
        self.assertEqual([r["kind"] for r in rows[:3]], ["oral", "oral-committee", "written"])
        self.assertEqual(rows[2]["question_id"], "as:12/0189/0590")
        self.assertEqual(q.parse_as_item(text("as-item.html", "latin-1", FIX3)),
                         ("Javier González Vegas", "Grupo Parlamentario Convocatoria por Asturies", "2026-11-17"))


class Catalonia(unittest.TestCase):
    def test_rows_of_the_type_only_first_proponent_asks(self):
        rows = q.parse_ct_rows(text("ct-list-314.html", where=FIX3), "314-")
        self.assertEqual(len(rows), 100)
        r = rows[1]
        self.assertEqual((r["question_id"], r["date"], r["asker"], r["party"], r["kind"]),
                         ("ct:314-10441/15", "2026-12-03", "Juli Fernàndez Olivares", "GP ERC", "written"))
        self.assertFalse(q.parse_ct_rows(text("ct-list-314.html", where=FIX3), "311-"))

    def test_the_ajax_request_from_the_search_page(self):
        url, fields = q.ct_request(text("ct-search-page.html", where=FIX3), "310-", 200, 200)
        self.assertTrue(url.startswith(q.CT_AJAX + "?p_context="))
        self.assertTrue(fields["p_request"].startswith("PLUGIN="))
        self.assertIn('"P10_PAGE_OFFSET", "v": "200"', fields["p_json"])
        self.assertIn('"P10_NUM_EXPEDIENT", "v": "310-"', fields["p_json"])


class CastillaLeon(unittest.TestCase):
    def test_items(self):
        title, body, asker, party, date = q.parse_cl_item(text("cl-q-item.html"), "POP", 1)
        self.assertTrue(title.startswith("hasta dónde está dispuesto"))
        self.assertEqual((asker, party, date), ("Carlos Martínez Mínguez", "Grupo Parlamentario Socialista",
                                                "2026-09-10"))
        got = q.parse_cl_item(text("cl-q-item-pe.html"), "PE", 400)
        self.assertEqual(got[2], "Virginia Jiménez Campano; Daniel de la Rosa Villahoz; Luis Briones Martínez; "
                                 "Aída Estrella Paredes García")
        self.assertEqual(got[4], "2026-09-09")
        self.assertIsNone(q.parse_cl_item(text("cl-q-item-pe.html"), "PE", 401))


class Reader(unittest.TestCase):
    def setUp(self):
        self.conn = es_regions_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))

    def ctx(self, client, max_items=5):
        return q.Ctx(self.conn, client, esr_chamber.taxonomies(), "2026-12-11", drain.Budget(600), pages=2,
                     max_items=max_items, log=lambda *a: None)

    def test_galician_search_steers_by_the_register(self):
        self.assertEqual(q.ga_steer([(45105, 320), (45460, 320)], 39155), 289)          # back at the usual pace
        self.assertEqual(q.ga_steer([(45105, 320), (29604, 236)], 39155), 288)          # between the two around it
        self.assertEqual(q.ga_steer([(29604, 236)], 29984), 238)

    def test_navarra_answer_gives_the_day_it_was_asked(self):
        text = ("la pregunta formulada por la Ilma. Sra. D.ª\nNuria Medina Santos sobre datos de aten-\nción a\npersonas LGTBI+ del servicio "
                "Kattalingune, publicada en el Boletín Oficial del Parlamento de Navarra núm. 9 de 20 de enero de 2023.\n"
                "la pregunta formulada por el Ilmo. Sr. D. X sobre carreteras, publicada en el Boletín Oficial del Parlamento de "
                "Navarra núm. 10 de 24 de enero de 2023.")
        self.assertEqual(q.nc_asked(text, "sobre datos de atención a personas LGTBI+ del servicio Kattalingune"), "2023-01-20")
        self.assertIsNone(q.nc_asked(text, "sobre las listas de espera del servicio Kattalingune"))

    def test_galician_days_come_from_the_register_stamps(self):
        admitted = [("29604", "PRE-010960"), ("29855", "PNC-003001"), ("29900", "PRE-010999"), ("30100", "PRE-011020")]
        days = ["28/07/2025", "28/07/2025", "28/07/2025", "30/07/2025"]
        text = "\n".join(["ı {0} (12/{1})".format(*x) for x in admitted] + ["- {0} (12/{1})".format(*x) for x in admitted]
                         + ["REXISTRO ELECTRÓNICO na data {0} 13:31:58".format(x) for x in days])
        got = q.ga_days(text)
        self.assertEqual(got[(12, 29604)], ("2025-07-28", 10960))
        self.assertEqual(got[(12, 29855)], ("2025-07-28", None))
        self.assertEqual([q.ga_day(got, 12, n) for n in (29600, 29700, 29855, 30000, 30100, 30200)],
                         [None, "2025-07-28", "2025-07-28", None, "2025-07-30", None])
        self.assertEqual(q.ga_days(text + "\nREXISTRO ELECTRÓNICO na data 30/07/2025 14:00:00"), {})     # one stamp too many

    def test_galician_texts_are_matched_by_their_words_when_the_counts_differ(self):
        stamp = "REXISTRO ELECTRÓNICO na data {0} 9:00:00"
        text = "\n".join(["ı 4100 (12/PRE-000012)", "Grupo X", "Sobre as emerxencias sanitarias no hospital comarcal de Monforte", "",
                          "ı 4200 (12/PRE-000013)", "Grupo X", "Sobre o acoso escolar nos centros educativos de Ourense", "",
                          "un texto alleo a todo", stamp.format("01/07/2025"),
                          "as emerxencias sanitarias do hospital comarcal de Monforte pechan", stamp.format("10/07/2025"),
                          "acoso escolar nos centros educativos de Ourense", stamp.format("11/07/2025")])
        self.assertEqual(q.ga_days(text), {(12, 4100): ("2025-07-10", 12), (12, 4200): ("2025-07-11", 13)})

    def test_galician_dates_are_written_only_when_pinned(self):
        web = "https://web.archive.org/web/20250901000000{0}/https://x/B{1}.pdf"
        for qid, date, b in (("ga:12/PRE-000010", "2025-07-01", "120100"), ("ga:12/PRE-000030", "2025-08-30", "120104"),
                             ("ga:12/PRE-000020", None, "120200"), ("ga:12/PRE-000025", None, "120200")):
            self.conn.execute("INSERT INTO esr_questions (question_id, date, title, url) VALUES (?,?,'t',?)",
                              (qid, date, web.format("", b)))
        stamp = "REXISTRO ELECTRÓNICO na data {0} 9:00:00"
        texts = {"120200": "- 900 - 150 (12/PRE-000020)\n- 901 - 250 (12/PRE-000025)",
                 "120102": "\n".join(["ı 90 (12/PRE-000011)", "ı 100 (12/PRE-000012)", "ı 200 (12/PNL-000009)", "ı 300 (12/PRE-000028)",
                                      stamp.format("10/07/2025"), stamp.format("10/07/2025"), stamp.format("10/07/2025"), stamp.format("14/07/2025")])}
        cdx = "20250901000000 https://x/B120102.pdf 5\n"

        class Client:
            def get_text(self, url, *a, **kw):
                return cdx

            def get_bytes(self, url, *a, **kw):
                return url[-10:-4].encode()

        def run(cmd, input=None, **kw):
            return mock.Mock(stdout=texts.get(input.decode(), "").encode())
        with mock.patch.object(q.subprocess, "run", run):
            q.galicia_dates(self.ctx(Client()))
        self.assertEqual(dict(self.conn.execute("SELECT question_id, date FROM esr_questions")),
                         {"ga:12/PRE-000010": "2025-07-01", "ga:12/PRE-000030": "2025-08-30",
                          "ga:12/PRE-000020": "2025-07-10", "ga:12/PRE-000025": None})

    def test_dates_fills_only_the_date_of_a_question_without_one(self):
        boca = ('<a href="https://bases.cortesaragon.es/bases/original.nsf/(BOCAID)/E50D87AB8B2C1A12C1258823002E40DA'
                '/$File/BOCA_207.pdf?OpenElement">PDF</a> A LA MESA')
        pages = {"https://x/as": "Trámites 1 entrada iniciativa 19.01.2022 Registro de Entrada: 1",
                 "https://x/cm": '<p class="TRAMITACION">Formulación: BOCCLM nº 163 (23/04/2026) pág. 7844</p>',
                 "https://x/ar": '###linkBOCAAdmision### begin --><a href="/bases/boca2.nsf/1">', q.AR_HOST + "/bases/boca2.nsf/1": boca}
        pdfs = []

        class Client:
            last_set_cookies = None

            def get_text(self, url, *a, **kw):
                return pages.get(url, "")

            def get_bytes(self, url, *a, **kw):
                pdfs.append(url)
                return b"pdf"
        for qid, url, date in (("as:11/0187/1", "https://x/as", None), ("cm:11/PE-1", "https://x/cm", None),
                               ("ar:10-295/22", "https://x/ar", None), ("ar:10-296/22", "https://x/ar", None),
                               ("cm:11/PE-2", "https://x/cm", "2026-01-01"), ("ga:12/PRE-1", "https://x/ga", None)):
            self.conn.execute("INSERT INTO esr_questions (question_id, date, title, asker, url) VALUES (?,?,'t','a',?)", (qid, date, url))
        with mock.patch.object(q, "ar_pdf_date", lambda raw: "2022-04-12"):
            q.redate(self.ctx(Client()))
        self.assertEqual(dict(self.conn.execute("SELECT question_id, date FROM esr_questions")),
                         {"as:11/0187/1": "2022-01-19", "cm:11/PE-1": "2026-04-23", "ar:10-295/22": "2022-04-12",
                          "ar:10-296/22": "2022-04-12", "cm:11/PE-2": "2026-01-01", "ga:12/PRE-1": None})
        self.assertEqual(len(pdfs), 1)
        self.assertEqual({tuple(r) for r in self.conn.execute("SELECT title, asker FROM esr_questions")}, {("t", "a")})

    def test_item_page_asked_only_for_questions_on_our_ground_and_once(self):
        listing = (
            '<p class="tileItem"><span class="muestra-block">11L/PES-1</span>'
            '<span class="discreet muestra-block">01/12/2026</span>'
            '<a href="https://x/pes-1">PREGUNTA sobre el aborto en los hospitales públicos de La Rioja</a></p>'
            '<p class="tileItem"><span class="muestra-block">11L/PES-2</span>'
            '<span class="discreet muestra-block">01/12/2026</span>'
            '<a href="https://x/pes-2">PREGUNTA sobre carreteras</a></p>')
        item = ('<h3 class="h4-size">Proponentes:</h3><ul><li>Ana Pérez - Diputado/a - '
                'Grupo Parlamentario Popular</li></ul>')

        class Client:
            asked = []

            def get_text(self, url, feed, slug, **kw):
                Client.asked.append(url)
                if url.startswith("https://x/"):
                    return item
                return listing if "tipologia=PE&" in url and "b_start:int=0" in url else ""
        c = self.ctx(Client())
        q.la_rioja(c)
        rows = self.conn.execute("SELECT question_id, asker, party, date FROM esr_questions").fetchall()
        self.assertEqual(rows, [("ri:11L/PES-1", "Ana Pérez", "Grupo Parlamentario Popular", "2026-12-01")])
        self.assertEqual([u for u in Client.asked if u.startswith("https://x/")], ["https://x/pes-1"])
        Client.asked = []
        q.la_rioja(self.ctx(Client()))
        self.assertEqual([u for u in Client.asked if u.startswith("https://x/")], [])

    def test_castilla_leon_counts_up_and_keeps_a_cursor(self):
        page = ('<h4>PE {n}/12 sobre el aborto en Burgos</h4><div class="cc_pub_Publicacionfecha"><div>01/10/2026'
                '</div></div><div class="cc_pub_PublicacionTextos">Pregunta para respuesta escrita formulada a la '
                'Junta por el Procurador D. Juan Ruiz, relativa a el aborto en Burgos.</div>')

        class Client:
            asked = []

            def get_text(self, url, feed, slug, **kw):
                Client.asked.append(url)
                n = int(url.rsplit("=", 1)[1])
                return page.format(n=n) if "CodigoIniciativa=PE" in url and n <= 3 else "<html></html>"
        q.castilla_leon(self.ctx(Client(), max_items=50))
        ids = [r[0] for r in self.conn.execute("SELECT question_id FROM esr_questions ORDER BY 1")]
        self.assertEqual(ids, ["cl:PE 1/12", "cl:PE 2/12", "cl:PE 3/12"])
        Client.asked = []
        q.castilla_leon(self.ctx(Client(), max_items=50))
        self.assertTrue(all(int(u.rsplit("=", 1)[1]) >= 4 for u in Client.asked if "CodigoIniciativa=PE" in u))


class LegislatureBefore(unittest.TestCase):
    """15 December 2026: questions back to January 2022, by --only alone."""
    setUp, ctx = Reader.setUp, Reader.ctx

    def test_only_by_name(self):
        self.assertFalse(set(q.PAST) & set(q.READERS))

    def test_la_rioja_stops_at_2022_and_stores_nothing_older(self):
        row = ('<p class="tileItem"><span class="muestra-block">10L/PE-{0}</span><span class="discreet muestra-block">'
               '{1}</span><a href="https://x/{0}">PREGUNTA sobre el aborto en los hospitales de La Rioja</a></p>')
        pages = [row.format(3, "01/02/2022") + row.format(2, "30/12/2021"), row.format(1, "01/12/2021"),
                 row.format(0, "01/11/2021")]

        class Client:
            asked = []

            def get_text(self, url, feed, slug, **kw):
                Client.asked.append(url)
                if url.startswith("https://x/"):
                    return "<html></html>"
                return pages[int(url.rsplit("=", 1)[1]) // 10] if "tipologia=PE&" in url else ""
        c = self.ctx(Client())
        c.pages = 9
        q.PAST["ri-10"](c)
        self.assertEqual([r[0] for r in self.conn.execute("SELECT question_id FROM esr_questions")], ["ri:10L/PE-3"])
        lists = [u for u in Client.asked if "tipologia=PE&" in u]
        self.assertEqual(len(lists), 2)
        self.assertTrue(all("legislaturas=10" in u for u in lists))
        self.assertIsNone(c.since)

    def test_extremadura_s_browser_check_is_a_gap_and_ends_the_run(self):
        row = ('<li><a href="gdocparlamentario-{0}" class="pn-title">Sobre carreteras</a> <strong>Expediente</strong> '
               'PREE-{0}</li>')
        asked = []

        class Client:
            def get_text(self, url, feed, slug, **kw):
                asked.append(url)
                if len(asked) == 2:
                    return "<html><script>eval('fwb_dat')</script></html>"
                return "".join(row.format(n) for n in range(20)) + '<a href="gvertodos-MTF8MTE=-61">'
        c = self.ctx(Client())
        c.pages = 9
        q.extremadura(c, leg=11)
        self.assertEqual((len(asked), c.gaps, c.left), (2, 1, 1))

    def test_extremadura_numbers_carry_the_legislature(self):
        self.assertEqual(q.ex_type("MTJ8MTE=", 11), "MTF8MTE=")
        self.assertEqual(q.ex_type("MTJ8MTE=", 12), "MTJ8MTE=")
        row = ('<li><a href="gdocparlamentario-1" class="pn-title">Sobre el aborto</a> <strong>Expediente</strong> '
               'PREE-7</li>')
        self.assertEqual([q.parse_ex_list(row, "written", n)[0]["question_id"] for n in (12, 11)],
                         ["ex:PREE-7", "ex:11-PREE-7"])

    def test_navarre_s_x_questions_are_known_by_their_words(self):
        head = ["SERIE F: ", "Preguntas: "]
        tail = [" ", "X Legislatura      Pamplona, {0} de febrero de 2022      NÚM. 12 "]
        asked = head + ["— Pregunta sobre el aborto en los hospitales públi -", "cos, formulada por la Ilma. Sra. D.ª Raquel Garba -",
                        "yo Berdonces (Pág. 10). "] + [tail[0], tail[1].format(1)]
        answer = head + ["—Pregunta  sobre el aborto en los hospitales públicos . Contestación de la Diputa -",
                         "ción Foral (Pág. 4). ", tail[0], tail[1].format(20)]
        (d1, a), (d2, b) = q.parse_nc_bulletin_10(asked), q.parse_nc_bulletin_10(answer)
        self.assertEqual((d1, d2), ("2022-02-01", "2022-02-20"))
        self.assertEqual(a[0]["question_id"], b[0]["question_id"])
        self.assertEqual((a[0]["asker"], a[0]["date"], b[0]["date"]), ("Raquel Garbayo Berdonces", "2022-02-01", None))
        self.assertEqual(a[0]["title"], "sobre el aborto en los hospitales públicos")
        numbered = q.parse_nc_bulletin_10([x.replace("— Pregunta", "— 10-22/PES-00123. Pregunta") for x in asked])[1]
        self.assertEqual([(r["question_id"], r["kind"], r["title"]) for r in numbered],
                         [("nc:10-22/PES-00123", "written", a[0]["title"])])
        self.assertEqual(q.parse_nc_bulletin_10(["— 10-22/LEY-00017. Ley Foral sobre el aborto (Pág. 2)."] + asked[-1:])[1], [])
        self.assertEqual(q.parse_nc_bulletin_10([x.replace("X Leg", "XI Leg") for x in asked]), (None, []))

    def test_andalusia_is_asked_a_month_at_a_time_and_once(self):
        asked = []

        class Client:
            def get_text(self, url, feed, slug, **kw):
                asked.append(url)
                return ('Resultados de la b&uacute;squeda: 2 <dl class="row mt-3"><dt>Número expediente:</dt><dd>12-22/PE-000001</dd>'
                        '<dt>Fecha creación:</dt><dd>10/01/2022</dd><dt>Extracto:</dt><dd>Pregunta sobre el aborto</dd>'
                        '<dt>Proponente:</dt><dd>Ana Pérez [G.P. Vox]</dd></dl>') if "especifico=PE&" in url else ""
        c = self.ctx(Client())
        q.andalucia_months(c, first=(2021, 12), last=(2022, 1))
        self.assertEqual(len(asked), 6)
        self.assertIn("seleccion=publicadosdesde&legislatura=&desdemes=0&desdeanyo=2022&hastames=0&hastaanyo=2022", asked[0])
        self.assertIn("desdemes=11&desdeanyo=2021", asked[3])
        self.assertEqual([r[0] for r in self.conn.execute("SELECT question_id FROM esr_questions")], ["an:12-22/PE-000001"])
        self.assertEqual(c.gaps, 2)                       # 1 of 2 came, in each month
        q.andalucia_months(self.ctx(Client()), first=(2021, 12), last=(2022, 1))
        self.assertEqual(len(asked), 6)

    def test_andalucia_s_long_month_is_read_on_five_at_a_time(self):
        asked = []

        class Client:
            stop = 20

            def get_text(self, url, feed, slug, **kw):
                at = int(url.rsplit("indice=", 1)[1])
                asked.append(at)
                if at >= self.stop:
                    return "Error"
                return "Resultados de la b&uacute;squeda: 27" + "".join(
                    '<dl class="row mt-3"><dt>Número expediente:</dt><dd>12-23/PE-{0:06d}</dd><dt>Fecha creación:</dt>'
                    '<dd>10/12/2023</dd><dt>Extracto:</dt><dd>Pregunta sobre el aborto</dd></dl>'.format(n)
                    for n in range(at, min(at + 5, 27)))
        c = self.ctx(Client())
        q.andalucia_rest(c, (2023, 12, "PE", 12))
        self.assertEqual((asked, c.gaps, c.left), ([10, 15, 20], 1, 1))
        Client.stop, asked[:] = 99, []
        c = self.ctx(Client())
        q.andalucia_rest(c, (2023, 12, "PE", 12))          # taken up where it stopped, and then finished
        self.assertEqual((asked, c.gaps, c.left), ([20, 25], 0, 0))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM esr_questions").fetchone()[0], 17)

    def test_aragon_s_past_legislatures(self):
        row = ('<li ><div class="separalineas"><A HREF="/bases/tramitacion.nsf/(ID)/{0}?OpenDocument" target="_self">{1}</A>'
               '<div class="infoadicional">Legislatura: {2}. (Normal)</div>')
        rows, legs = q.parse_ar_all(row.format("A1", "PREGUNTA N.º 12/24 relativa al aborto", "XI")
                                    + row.format("A2", "INTERPELACIÓN N.º 3/24 relativa al aborto", "XI")
                                    + row.format("A3", "PREGUNTA N.º 12/26 relativa al aborto", "XII"))
        self.assertEqual([(r["question_id"], r["title"]) for r in rows], [("ar:11-12/24", "relativa al aborto")])
        self.assertEqual(legs, {"XI", "XII"})
        self.assertEqual(q.parse_ar_item("Formulada por: Sr. Contín Trillo, Diputado del G. P. G.P. Popular.<br>")[:2],
                         ("Contín Trillo", "Popular"))

    def test_galicia_s_xi_numbers(self):
        rows = q.parse_ga_bulletin(["Número 600", "23 de novembro de 2023", "ı 62462 (11/POP-009716)", "Grupo Parlamentario Popular",
                                    "Pérez, Ana", "Sobre o aborto nos hospitais 228739", ""])[1]
        self.assertEqual([(r["question_id"], r["asker"], r["title"]) for r in rows],
                         [("ga:11/POP-009716", "Pérez, Ana", "Sobre o aborto nos hospitais")])

    def test_addresses_of_this_legislature_have_not_moved(self):
        self.assertIn("LEGISLATURA&VLCMP_2=11+.O+XI&OPCMP_2", q.CM_LIST.format(p=1, leg=q.CM_LEG))
        self.assertIn("/2026/11/PE?", q.CN_YEAR.format(y=2026, leg=11, t="PE"))
        self.assertIn("_data_13_", q.PV_FILE)


class CatalanParts(unittest.TestCase):
    def test_parts(self):
        self.assertEqual(q.ct_parts("314:120,310"), [("314-", 120), ("310-", 0)])
        self.assertIsNone(q.ct_parts(""))
        with self.assertRaises(ValueError):
            q.ct_parts("999")

    def test_reads_from_the_page_asked(self):
        asked = []
        c = q.Ctx(None, None, [], "2026-12-13", drain.Budget(60), 1500, 5, dry_run=True, log=lambda *_: None)
        c.ct_from = [("314-", 120)]
        real, q.ct_page = q.ct_page, lambda ctx, prefix, p, leg: asked.append((prefix, p)) or ""
        try:
            q.catalonia(c)
        finally:
            q.ct_page = real
        self.assertEqual(asked, [("314-", 120)])


class ValenciaBalears(unittest.TestCase):
    """13 December 2026: Les Corts's JSON search and the Balearic Parlament's webGTP."""
    Q4 = os.path.join(ROOT, "tests", "fixtures", "es_regions_q4")

    def ctx(self, client, pages, today="2026-11-30"):
        conn = es_regions_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))
        c = q.Ctx(conn, client, esr_chamber.taxonomies(), today, drain.Budget(600), pages, 50,
                  log=lambda *_: None)
        c.sleep = lambda s: None
        return c

    def test_valencia_list_takes_questions_only(self):
        total, rows, keys = q.parse_vc_list(text("vc-q-list.json", where=self.Q4))
        self.assertEqual((total, len(rows)), (12, 12))            # the senators' appointment is not one
        self.assertEqual(rows[0]["question_id"], "vc:XI/PE/22836")
        self.assertEqual((rows[0]["date"], rows[0]["kind"], rows[0]["title"]),
                         ("2026-11-30", "written", "la inspección de seguridad"))
        self.assertEqual(keys["vc:XI/PE/22836"], "192453351261612")

    def test_valencia_item(self):
        self.assertEqual(q.parse_vc_item(text("vc-q-item.json", where=self.Q4)),
                         ("Granel Cabedo, Vicent", "GRUPO PARLAMENTARIO COMPROMÍS"))

    def test_valencia_error_reply_is_not_an_empty_month(self):
        with self.assertRaises(ValueError):
            q.parse_vc_list('{"estat": "error", "missatge": {"titol": "x"}}')

    def test_valencia_months(self):
        self.assertEqual(q.vc_months("2024-02-10", months=3),
                         [("01-02-2024", "29-02-2024"), ("01-01-2024", "31-01-2024"), ("01-12-2023", "31-12-2023")])
        self.assertEqual(q.vc_months("2026-12-13")[-1][0], "01-06-2023")

    def test_balears_list(self):
        total, rows = q.parse_ib_list(text("ib-q-list-p2.html", "latin-1", self.Q4), "written")
        self.assertEqual((total, len(rows)), (322, 10))
        r = rows[0]
        self.assertEqual((r["question_id"], r["date"], r["title"], r["asker"], r["party"]),
                         ("ib:2026/PREE-7806", "2026-10-01", "Habitatge i territori (11)",
                          "Mercedes Garrido i Rodríguez", "GRUP PARLAMENTARI SOCIALISTA"))
        self.assertTrue(r["url"].endswith("CFnumExp=112026PREE-7806"))
        self.assertEqual(q.parse_ib_list(text("ib-q-none.html", "latin-1", self.Q4), "written"), (0, []))
        with self.assertRaises(ValueError):
            q.parse_ib_list("<html>error</html>", "written")

    def test_balears_next_page_sends_the_pages_own_fields(self):
        page = text("ib-q-list-p1.html", "latin-1", self.Q4)
        fields = dict(q.ib_next(page, 2))
        self.assertEqual(fields["CFPageNo"], "2")
        self.assertIn(b"expedien.tipex = 'PREE'", fields["CFstrSQL"])
        self.assertIn("següents".encode("latin-1"), fields["CFdescrConsulta"])
        self.assertIsNone(q.ib_next(page, 999))

    def test_balears_reads_on_and_a_page_lost_is_a_gap(self):
        pages = [text("ib-q-list-p1.html", "latin-1", self.Q4), text("ib-q-list-p2.html", "latin-1", self.Q4)]

        class Client:
            calls = []

            def post_form(self, url, fields, feed, slug, **kw):
                self.calls.append(slug)
                n = int(slug.rsplit("-p", 1)[1])
                if n > 2:
                    raise q.FetchError(url, feed, slug, 1, "timed out")
                return pages[n - 1]
        c = self.ctx(Client(), 2)
        q.ib_search(c, "PREE", "written", "ib-q-x")
        self.assertEqual((c.listed, c.gaps), (20, 1))
        self.assertEqual(Client.calls, ["ib-q-x-p1", "ib-q-x-p2"] + ["ib-q-x-p3"] * 3)

    def test_a_site_that_does_not_answer_is_one_gap(self):
        class Client:
            def post_form(self, url, fields, feed, slug, **kw):
                raise q.FetchError(url, feed, slug, 1, "timed out")
        for reader in (q.valencia, q.balears):
            for pages in (3, 1500):
                c = self.ctx(Client(), pages)
                reader(c)
                self.assertEqual((reader.__name__, c.gaps), (reader.__name__, 1))


class Navarra(unittest.TestCase):
    """13 December 2026: the Wayback Machine's copies of the item pages; the site itself is never asked."""
    Q5 = os.path.join(ROOT, "tests", "fixtures", "es_regions_q5")

    def test_items(self):
        self.assertEqual(q.parse_nc_item(text("nc-q-written.html", where=self.Q5)),
                         ("Pregunta Escrita sobre relación contractual entre el Departamento de Salud y TEVA",
                          "Irati Jiménez Aragón", "2025-05-22"))
        self.assertEqual(q.parse_nc_item(text("nc-q-oral.html", where=self.Q5))[1:],
                         ("Miguel Bujanda Cirauqui", "2025-05-23"))
        self.assertIsNone(q.parse_nc_item("<html>Just a moment...</html>"))

    def test_reads_archive_copies_once(self):
        page = text("nc-q-written.html", where=self.Q5).replace("relación contractual", "el aborto: relación")
        base = "https://parlamentodenavarra.es/es/expedientes/"
        cdx = "\n".join(["20240101000000 " + base + "11-25pes-00215", "20250618181550 " + base + "11-25pes-00215",
                         "20250618181550 " + base + "11-25pei-00009", "20250618181550 " + base + "11-25ley-00001"])
        asked = []

        class Client:
            def get_text(self, url, feed, slug, **kw):
                asked.append(url)
                return cdx if "/cdx/" in url else page
        conn = es_regions_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))
        for _ in range(2):
            c = q.Ctx(conn, Client(), esr_chamber.taxonomies(), "2026-12-14", drain.Budget(600), 3, 50,
                      log=lambda *_: None)
            q.navarra(c)
            self.assertEqual(c.gaps, 0)
        self.assertEqual(len(asked), 3)                     # the index twice, the page once
        self.assertTrue(all(u.startswith("https://web.archive.org/") for u in asked))
        self.assertIn("/web/20250618181550id_/", asked[1])
        self.assertEqual(conn.execute("SELECT question_id, kind, asker, url FROM esr_questions").fetchall(),
                         [("nc:11-25/PES-00215", "written", "Irati Jiménez Aragón",
                           "https://web.archive.org/web/20250618181550/" + base + "11-25pes-00215")])

    def test_a_refused_copy_is_asked_again(self):
        page, calls = text("nc-q-oral.html", where=self.Q5), []

        class Client:
            def get_text(self, url, feed, slug, **kw):
                if "/cdx/" in url:
                    return "20250618184621 https://parlamentodenavarra.es/es/expedientes/11-25por-00205"
                calls.append(url)
                if len(calls) < 3:
                    raise q.FetchError(url, feed, slug, 1, "refused")
                return page
        conn = es_regions_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))
        c = q.Ctx(conn, Client(), esr_chamber.taxonomies(), "2026-12-13", drain.Budget(600), 3, 50, log=lambda *_: None)
        c.sleep = lambda s: None
        q.navarra(c)
        self.assertEqual((len(calls), c.gaps, c.listed), (3, 0, 1))


class PaisVasco(unittest.TestCase):
    """13 December 2026: the Parlamento Vasco's open-data files, the whole legislature by type."""
    FILE = text("pv-q-19.xml", "latin-1", os.path.join(ROOT, "tests", "fixtures", "es_regions_q5"))

    def test_records(self):
        rows = q.parse_pv(self.FILE, "written")
        self.assertEqual(len(rows), 2)
        r = rows[0]
        self.assertEqual((r["question_id"], r["date"], r["asker"], r["party"], r["addressee"]),
                         ("pv:13/10/05/03/00001", "2024-05-21", "Rebeka Ubera Aranzeta", "GP EH Bildu",
                          "Departamento de Salud, consejera"))
        self.assertTrue(r["url"].endswith("P18_ID:Y,83733&p_lang=es"))
        self.assertIn("aborto", rows[1]["text"])              # the Parlamento's own subject words

    def test_a_file_cut_short_is_asked_again_and_never_read_as_the_list(self):
        with self.assertRaises(ValueError):
            q.parse_pv(self.FILE[:-40], "written")
        replies = {"17": [self.FILE[:3000], self.FILE], "18": [self.FILE[:3000]] * 9, "19": [self.FILE]}

        class Client:
            def get_text(self, url, feed, slug, **kw):
                return replies[slug[-2:]].pop(0)
        conn = es_regions_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))
        c = q.Ctx(conn, Client(), esr_chamber.taxonomies(), "2026-12-13", drain.Budget(600), 3, 50, log=lambda *_: None)
        c.sleep = lambda s: None
        q.pais_vasco(c)
        self.assertEqual((c.gaps, c.listed), (1, 2 * 2))
        self.assertEqual(conn.execute("SELECT count(*) FROM esr_questions").fetchone()[0], 1)

    def test_the_site_is_asked_through_the_spanish_route(self):
        import urllib.parse
        with open(os.path.join(ROOT, "config", "geo_routes.yaml"), encoding="utf-8") as fh:
            self.assertIn("legebiltzarra.eus, country: es", fh.read())
        self.assertTrue(urllib.parse.urlsplit(q.PV_FILE).netloc.endswith("legebiltzarra.eus"))


class BalearBulletins(unittest.TestCase):
    """13 December 2026: the Balearic questions from the Wayback Machine's copies of the BOPIB."""
    LINES = text("ib-bopib-124.txt", where=os.path.join(ROOT, "tests", "fixtures", "es_regions_q5")).split("\n")

    def test_questions_with_their_own_words(self):
        rows, summary = q.parse_bopib(self.LINES)
        self.assertEqual([r["question_id"] for r in rows],
                         ["ib:2026/PREE-347", "ib:2026/PREE-348", "ib:2026/PREE-349", "ib:2026/PROP-511"])
        self.assertEqual(summary, 3)                      # the motions are not counted
        r = rows[2]
        self.assertEqual((r["kind"], r["date"], r["asker"], r["party"], r["title"]),
                         ("written", "2026-01-26", "Marta Carrió i Palou", "GRUP PARLAMENTARI MÉS PER MALLORCA",
                          "baixa a la UTASI"))
        self.assertTrue(r["text"].startswith("S'ha cobert la baixa"))      # the form of words is left out
        self.assertNotIn("BOPIB", r["text"])
        self.assertEqual(rows[3]["text"], "Quan pagarà els seus compromisos salarials?")

    def test_a_number_with_a_four_figure_year(self):
        lines = [x.replace("RGE núm. 348/26", "RGE núm. 348/2026") for x in self.LINES]
        self.assertEqual(q.parse_bopib(lines)[0][1]["question_id"], "ib:2026/PREE-348")

    def test_a_cut_copy_gives_way_to_an_older_one_and_a_number_is_read_once(self):
        base = "https://web.parlamentib.es/repositori/PUBLICACIONS/11/bopibs/bopib-11-124.pdf"
        asked = []

        class Client:
            def get_text(self, url, feed, slug, **kw):
                return "20260301000000 " + base + "\n20260401000000 " + base

            def get_bytes(self, url, feed, slug, **kw):
                asked.append(url)
                return b"cut" if "20260401" in url else b"whole"
        conn = es_regions_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))
        real, esr_chamber._pdf_lines = esr_chamber._pdf_lines, lambda raw: self.LINES if raw == b"whole" else []
        try:
            for _ in range(2):
                c = q.Ctx(conn, Client(), esr_chamber.taxonomies(), "2026-12-13", drain.Budget(600), 3, 50,
                          log=lambda *_: None)
                q.balears_bulletins(c)
                self.assertEqual(c.gaps, 0)
        finally:
            esr_chamber._pdf_lines = real
        self.assertEqual([u[28:36] for u in asked], ["20260401", "20260301"])


class ValenciaArchive(unittest.TestCase):
    """13 December 2026: the group leaders' questions to the president, from the Wayback Machine's copies."""
    PAGE = text("vc-archive.html", where=os.path.join(ROOT, "tests", "fixtures", "es_regions_q5"))

    def test_only_this_legislature_with_the_date_it_was_answered(self):
        rows = q.parse_vc_archived(self.PAGE, "u")
        self.assertEqual([r["question_id"] for r in rows], ["vc:XI/PIG/45448", "vc:XI/PIG/44443"])
        self.assertEqual((rows[0]["date"], rows[0]["kind"], rows[0]["party"]),
                         ("2025-04-10", "oral-president", "Grupo Parlamentario VOX Cortes Valencianas"))
        self.assertIn("la inmigración regular y legal", rows[0]["title"])

    def test_reads_the_lists_that_can_hold_them_once_each(self):
        es = "https://www.cortsvalencianes.es/es/actividad/pregunta"
        ca = "https://www.cortsvalencianes.es/ca-va/activitat/pregunta"
        asked, page = [], self.PAGE

        class Client:
            def get_text(self, url, feed, slug, **kw):
                if "cdx" in url:
                    return ("20260514000000 {0}?field_year_value=2025\n20260514000001 {0}?field_year_value=2012\n"
                            "20260514000002 {0}?field_taxon_matter_mult_target_id=9".format(es) if "actividad" in url
                            else "20260614000000 {0}?page=4".format(ca))
                asked.append(slug)
                return page if slug.endswith("-es") else "<p>down</p>"
        conn = es_regions_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))
        for gaps in (1, 1):                            # the page that is no list is asked for again next time
            c = q.Ctx(conn, Client(), esr_chamber.taxonomies(), "2026-12-13", drain.Budget(600), 3, 50,
                      log=lambda *_: None)
            q.valencia_archived(c)
            self.assertEqual(c.gaps, gaps)
        self.assertEqual(asked, ["vc-q-20260514000000-es"] + ["vc-q-20260614000000-ca"] * 2)
        self.assertEqual(conn.execute("SELECT question_id FROM esr_questions").fetchall(), [("vc:XI/PIG/45448",)])


class GalicianBulletins(unittest.TestCase):
    """13 December 2026: the Galician questions from the Wayback Machine's copies of the BOPG."""
    LINES = text("ga-bulletin-446.txt", where=os.path.join(ROOT, "tests", "fixtures", "es_regions_q5")).split("\n")

    def test_the_summary(self):
        date, rows = q.parse_ga_bulletin(self.LINES)
        self.assertEqual(date, "2026-10-15")           # not the running head of another number
        self.assertEqual([(r["question_id"], r["date"]) for r in rows], [
            ("ga:12/PRE-021178", "2026-10-15"), ("ga:12/PRE-021179", "2026-10-15"),
            ("ga:12/PRE-021187", "2026-10-15"), ("ga:12/PRE-020401", None)])       # the last, an answer
        r = rows[2]                                    # its entry runs over a page
        self.assertEqual((r["asker"], r["party"], r["kind"]), (
            "Bouza Manso, Aitor e López Font, Carlos", "Grupo Parlamentario Socialista de Galicia", "written"))
        self.assertTrue(r["title"].startswith("Sobre o número de vivendas"), r["title"])
        self.assertTrue(r["title"].endswith("distribución territorial"), r["title"])
        self.assertIn("Área Sanitaria de Ourense", rows[1]["title"])       # a word split over two lines

    def test_an_answer_never_takes_the_date_of_the_question(self):
        base = "https://www.parlamentodegalicia.es/sitios/web/BibliotecaBoletinsOficiais/B12044{0}.pdf"
        item = ["Número 44{0}", "1{0} de outubro de 2026", "{1}", "ı 1 (12/PRE-000007)", "Grupo Mixto", "Pérez, Ana",
                "Sobre a violencia machista", ""]

        class Client:
            def get_text(self, url, feed, slug, **kw):
                return "\n".join("2026101500000{0} {1}".format(n, base.format(n)) for n in (5, 6))

            def get_bytes(self, url, feed, slug, archive=True, **kw):
                assert archive is False
                return url[-5:-4].encode()
        conn = es_regions_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))
        real = q.ga_summary_lines
        q.ga_summary_lines = lambda raw: [x.format(int(raw), "1.4.4. Preguntas" if raw == b"5" else
                                                   "1.4.5. Respostas a preguntas") for x in item]
        try:
            for _ in range(2):
                c = q.Ctx(conn, Client(), esr_chamber.taxonomies(), "2026-12-13", drain.Budget(600), 3, 50,
                          log=lambda *_: None)
                q.galicia_bulletins(c)
        finally:
            q.ga_summary_lines = real
        self.assertEqual(conn.execute("SELECT question_id, date FROM esr_questions").fetchall(),
                         [("ga:12/PRE-000007", "2026-10-15")])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM esr_record_reads").fetchone()[0], 2)


class MadridBulletins(unittest.TestCase):
    """13 December 2026: Madrid's questions from the Wayback Machine's copies of the BOAM."""

    def test_the_summary(self):
        lines = text("md-bulletin-57.txt", where=os.path.join(ROOT, "tests", "fixtures", "es_regions_q5")).split("\n")
        date, rows = q.parse_md_bulletin(lines)
        self.assertEqual(date, "2024-06-24")
        self.assertEqual([(r["question_id"], r["kind"], r["date"]) for r in rows], [
            ("md:PE-1329/2024", "written", "2024-06-24"), ("md:PE-1330/2024", "written", "2024-06-24"),
            ("md:PE-600/2024", "written", None),       # answered; the request for information is left out
            ("md:PCOP-3675/2024", "oral", "2024-06-24"), ("md:PCOP-3676/2024", "oral", "2024-06-24")])
        self.assertEqual((rows[0]["asker"], rows[0]["party"]), ("Morales Porro", "GPS"))
        self.assertTrue(rows[0]["title"].endswith("durante lo que llevamos de 2024"))      # not the page number
        self.assertTrue(rows[2]["title"].endswith("para el ejercicio 2024"))


class NavarraBulletins(unittest.TestCase):
    """13 December 2026: Navarra's questions from the Wayback Machine's copies of its bulletin."""

    def rows(self, n):
        return q.parse_nc_bulletin(text("nc-bulletin-{0}.txt".format(n), where=os.path.join(
            ROOT, "tests", "fixtures", "es_regions_q5")).split("\n"))

    def test_asked(self):
        date, rows = self.rows(111)
        self.assertEqual(date, "2024-10-04")
        self.assertEqual([(r["question_id"], r["kind"], r["asker"]) for r in rows], [
            ("nc:11-24/POR-00304", "oral", "Marta Álvarez Alonso"), ("nc:11-24/POR-00305", "oral", "Isabel Olave Ballarena"),
            ("nc:11-24/POR-00306", "oral", "Isabel Olave Ballarena"),
            ("nc:11-24/PES-00399", "written", "Leticia San Martín Rodríguez")])
        self.assertEqual(rows[1]["title"], "sobre la redacción de un Estatuto de las Mujeres Rurales en Navarra")
        self.assertEqual({r["date"] for r in rows}, {"2024-10-04"})

    def test_answered_has_no_date_or_asker(self):
        _, rows = self.rows(51)
        self.assertEqual(rows[0], {"question_id": "nc:11-23/PES-00234", "kind": "written", "date": None, "url": None,
                                   "asker": None, "title": "sobre el modelo de gestión de los centros de acogida de "
                                                           "animales de compañía"})


class StalestFirst(unittest.TestCase):
    def test_the_list_read_longest_ago_comes_first(self):
        conn = es_regions_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))
        keys = list(q.READERS)
        self.assertEqual(q.stalest_first(conn, keys), keys)          # none read: READERS' own order
        q.note_read(conn, "cb", "2026-12-19", 0)
        q.note_read(conn, "an", "2026-12-12", 1)
        order = q.stalest_first(conn, keys)
        self.assertEqual(order[-2:], ["an", "cb"])
        self.assertEqual(order[0], [k for k in keys if k not in ("an", "cb")][0])
        self.assertEqual(conn.execute("SELECT status FROM esr_reads WHERE source='q-an'").fetchone()[0], "gap")
        q.note_read(conn, "an", "2026-12-26", 0)
        self.assertEqual(q.stalest_first(conn, keys)[-1], "an")


class Answers(unittest.TestCase):
    """The answer's day from a question's own page (22 December 2026)."""
    A = os.path.join(ROOT, "tests", "fixtures", "es_regions_answers")

    def page(self, name):
        return text(name, where=self.A)

    def test_each_region_s_answer_line(self):
        self.assertEqual(q.answer_day("an", self.page("an-pe-000011-answered.html")), "2025-04-02")
        self.assertEqual(q.answer_day("ri", self.page("ri-pe-3101-answered.html")), "2025-03-14")
        self.assertEqual(q.answer_day("cl", self.page("cl-pe-1000-answered.html")), "2023-01-27")
        self.assertEqual(q.answer_day("ri", self.page("ri-pe-8443-answered.html")), "2026-07-24")
        self.assertEqual(q.answer_day("cb", self.page("cb-5300-1433-answered.html")), "2025-03-21")
        self.assertIsNone(q.answer_day("cb", self.page("an-pe-000011-answered.html")))

    def test_no_answer_yet_is_none(self):
        self.assertIsNone(q.answer_day("an", self.page("an-poc-002134-lapsed.html")))
        self.assertIsNone(q.answer_day("cl", self.page("cl-pe-4056-open.html")))

    def test_only_unanswered_questions_are_asked_and_only_answered_is_written(self):
        pages = {"u-an": self.page("an-pe-000011-answered.html"), "u-ri": self.page("ri-pe-8443-answered.html")}
        asked = []

        class Client:
            def get_text(self, url, feed, slug, **kw):
                asked.append(url)
                return pages[url]
        conn = es_regions_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))
        rows = [("an:12-25/PE-000011", "2025-01-01", None, "u-an", "t1"),
                ("ri:11L/PE-8443", "2026-05-27", None, "u-ri", "t2"),
                ("cl:PE 1/11", "2024-01-01", "2024-02-01", "u-cl", "t3"),     # answered already: not asked
                ("an:12-26/PE-009999", "2026-12-20", None, "u-new", "t4"),    # too new: not asked
                ("ex:PE-1", "2024-01-01", None, "u-ex", "t5")]                # another region: not asked
        conn.executemany("INSERT INTO esr_questions (question_id, date, answered, url, title) VALUES (?,?,?,?,?)", rows)
        c = q.Ctx(conn, Client(), [], "2026-12-22", drain.Budget(600), 3, 50, log=lambda *_: None)
        q.answers(c)
        self.assertEqual(asked, ["u-an", "u-ri"])
        self.assertEqual((c.listed, c.kept, c.gaps), (2, 2, 0))
        self.assertEqual(dict(conn.execute("SELECT question_id, answered FROM esr_questions")),
                         {"an:12-25/PE-000011": "2025-04-02", "ri:11L/PE-8443": "2026-07-24", "cl:PE 1/11": "2024-02-01",
                          "an:12-26/PE-009999": None, "ex:PE-1": None})
        self.assertEqual(conn.execute("SELECT title FROM esr_questions WHERE question_id='an:12-25/PE-000011'").fetchone(),
                         ("t1",))


if __name__ == "__main__":
    unittest.main()


def small_pdf(pages):
    """A PDF of one line a page, its objects in file order and its index at the end."""
    out, at = b"%PDF-1.4\n", []
    objs = [b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>"]
    for k, line in enumerate(pages):
        stream = b"BT /F1 12 Tf 50 700 Td (" + line.encode("latin-1") + b") Tj ET"
        objs.append(b"<</Length %d>>stream\n%s\nendstream" % (len(stream), stream))
        objs.append(b"<</Type/Page/Parent 90 0 R/MediaBox[0 0 612 792]/Resources<</Font<</F1 1 0 R>>>>"
                    b"/Contents %d 0 R>>" % (2 * k + 2))
    for n, body in enumerate(objs, 1):
        at.append(len(out))
        out += b"%d 0 obj\n%s\nendobj\n" % (n, body)
    kids = b" ".join(b"%d 0 R" % (2 * k + 3) for k in range(len(pages)))
    for body in (b"90 0 obj\n<</Type/Pages/Count %d/Kids[%s]>>\nendobj\n" % (len(pages), kids),
                 b"91 0 obj\n<</Type/Catalog/Pages 90 0 R>>\nendobj\n"):
        at.append(len(out))
        out += body
    xref = len(out)
    out += b"xref\n" + b"".join(b"%d 1\n%010d 00000 n \n" % (n, x) for n, x in
                               zip(list(range(1, len(objs) + 1)) + [90, 91], at))
    return out + b"trailer\n<</Size 92/Root 91 0 R>>\nstartxref\n%d\n%%%%EOF\n" % xref


class CutCopies(unittest.TestCase):
    """14 December 2026: the Wayback Machine keeps some large bulletins only to their first 1 or 5 MB."""

    def text_of(self, raw):
        import io
        import pypdf
        return [p.extract_text().strip() for p in pypdf.PdfReader(io.BytesIO(raw)).pages]

    def test_the_pages_that_arrived_are_read(self):
        raw = small_pdf(["uno", "dos", "tres"])
        cut = raw[:raw.index(b"(tres)")]
        self.assertFalse(q.cut_pdf.is_cut(raw))
        self.assertTrue(q.cut_pdf.is_cut(cut))
        whole, pages = q.cut_pdf.mend(cut)
        self.assertEqual((pages, self.text_of(whole)), (2, ["uno", "dos"]))

    def test_nothing_whole(self):
        self.assertEqual(q.cut_pdf.mend(b"%PDF-1.4\n1 0 obj\n<</Type/Page"), (None, 0))

    def test_the_fullest_copy_first(self):
        got = q.bulletin_copies("20240101000000 http://x/B120001.pdf 900\n20250101000000 http://x/B120001.pdf 5000\n"
                                "20240101000000 http://x/other.pdf 9\n", r"/B(12\d{4})\.pdf$")
        self.assertEqual(list(got), ["120001"])
        self.assertIn("20250101000000id_", got["120001"][0])
        self.assertEqual(len(got["120001"]), 2)

    def run_one(self, copies):
        """copies: {size: bytes, or None where the archive does not answer} -> [(url's size, status, questions)]."""
        class Client:
            def get_text(self, url, feed, slug, **kw):
                return "".join("2024010100{0:04d} http://x/B120001.pdf {0}\n".format(n) for n in copies)

            def get_bytes(self, url, feed, slug, **kw):
                got = copies[int(url.split("2024010100")[1][:4])]
                if got is None:
                    raise q.FetchError(url, feed, slug, 1, "no answer")
                return got
        conn = es_regions_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))
        c = q.Ctx(conn, Client(), esr_chamber.taxonomies(), "2026-12-14", drain.Budget(600), 3, 50,
                  log=lambda *_: None)
        c.sleep = lambda *_: None
        q.archived_bulletins(c, "ga", "x/B12", r"/B(12\d{4})\.pdf$", self.text_of,
                             lambda lines: ("2024-01-01", [None][:0]))
        return [(int(v.split("2024010100")[1][:4]), s) for v, s in conn.execute(
            "SELECT version, status FROM esr_record_reads")]

    def test_a_question_listed_with_its_answer_takes_the_bulletin_s_day_as_answered(self):
        raw = small_pdf(["uno"])

        class Client:
            def get_text(self, url, feed, slug, **kw):
                return "20240101000100 http://x/B120001.pdf 100\n"

            def get_bytes(self, url, feed, slug, **kw):
                return raw
        conn = es_regions_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))
        # held from an earlier bulletin: asked on 2 January; and one stored before with neither date nor answer
        conn.execute("INSERT INTO esr_questions (question_id, date, title) VALUES ('ga:12/PRE-000001','2024-01-02','x')")
        conn.execute("INSERT INTO esr_questions (question_id, date, url) VALUES "
                     "('ga:12/PRE-000009', NULL, 'https://web.archive.org/web/1/http://x/B120000.pdf')")
        conn.execute("INSERT INTO esr_record_reads (doc_id, date, version) VALUES "
                     "('ga:b-0', '2024-01-20', 'https://web.archive.org/web/1id_/http://x/B120000.pdf')")
        c = q.Ctx(conn, Client(), esr_chamber.taxonomies(), "2026-12-14", drain.Budget(600), 3, 50,
                  log=lambda *_: None)
        c.sleep = lambda *_: None
        q.archived_bulletins(c, "ga", "x/B12", r"/B(12\d{4})\.pdf$", self.text_of, lambda lines: (
            "2024-02-01", [{"question_id": "ga:12/PRE-000001", "kind": "written", "date": None, "title": "x"}]))
        self.assertEqual(dict(conn.execute("SELECT question_id, answered FROM esr_questions")),
                         {"ga:12/PRE-000001": "2024-02-01", "ga:12/PRE-000009": "2024-01-20"})
        self.assertEqual(conn.execute("SELECT date FROM esr_questions WHERE question_id='ga:12/PRE-000001'").fetchone()[0],
                         "2024-01-02")

    def test_a_refused_index_is_asked_again_then_a_gap(self):
        asked, said = [], []

        class Client:
            def get_text(self, url, feed, slug, **kw):
                asked.append(slug)
                raise q.FetchError(url, feed, slug, 1, "no answer")
        conn = es_regions_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))
        c = q.Ctx(conn, Client(), esr_chamber.taxonomies(), "2026-12-14", drain.Budget(600), 3, 50, log=said.append)
        c.sleep = lambda *_: None
        q.archived_bulletins(c, "ga", "x/B12", r"/B(12\d{4})\.pdf$", self.text_of, None)
        self.assertEqual(asked, ["ga-bulletins-copies-cdx"] * (len(q.NC_WAITS) + 1))
        self.assertEqual((c.gaps, len(said)), (1, 1))

    def test_a_cut_copy_is_mended_only_when_no_copy_is_whole(self):
        raw = small_pdf(["uno", "dos", "tres"])
        cut = raw[:raw.index(b"(tres)")]
        self.assertEqual(self.run_one({100: raw, 900: cut}), [(100, "read")])
        self.assertEqual(self.run_one({900: cut}), [(900, "partial")])
        self.assertEqual(self.run_one({100: None, 900: cut}), [])          # the other copy may be whole: next run


class CatalanWording(unittest.TestCase):
    def test_catalan_regions_also_read_the_catalan_list(self):
        from src import chamber_store as cs
        taxes = esr_chamber.taxonomies()
        title = "Pregunta al Govern a respondre per escrit sobre l'avortament als hospitals públics"
        self.assertFalse(cs.classify_question(esr_chamber.taxes_for(taxes, "md"), title, None).areas)
        self.assertTrue(cs.classify_question(esr_chamber.taxes_for(taxes, "ct"), title, None).areas)


class ListsThatStoppedEarly(unittest.TestCase):
    """11 December 2026: Asturias' session ended at page 163 of 461 and its error page read as the end;
    in Catalonia one timed-out POST ended each type."""

    def ctx(self, client, pages):
        conn = es_regions_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))
        c = q.Ctx(conn, client, esr_chamber.taxonomies(), "2026-12-11", drain.Budget(600), pages=pages,
                  max_items=5, log=lambda *a: None)
        c.sleep = lambda s: None
        return c

    def asturias_client(self, dead_after):
        class Client:
            last_set_cookies = ["JSESSIONID=x; Path=/"]
            sessions = asked = 0
            pages = []

            def get_text(self, url, feed, slug, **kw):
                if "SInicial" in url:
                    self.sessions += 1
                    self.asked = 0
                    return ""
                self.asked += 1
                if self.asked > dead_after:
                    return "<title>JGPA - Error</title>"
                m = int(url.rsplit("M=", 1)[1]) if "?M=" in url else 0
                self.pages.append(m // 20)
                return "<p>95 resultados - Mostrando del {0} al {1}.</p>".format(m + 1, min(m + 20, 95))
        return Client()

    def test_asturias_opens_a_new_session_and_goes_on(self):
        client = self.asturias_client(dead_after=3)
        c = self.ctx(client, pages=100)
        q.asturias(c)
        self.assertEqual(sorted(set(client.pages)), [0, 1, 2, 3, 4])
        self.assertGreater(client.sessions, 1)
        self.assertEqual((c.gaps, c.left), (0, 0))

    def test_asturias_that_never_recovers_is_a_gap(self):
        c = self.ctx(self.asturias_client(dead_after=1), pages=100)
        q.asturias(c)
        self.assertEqual(c.gaps, 1)

    def catalonia_client(self, fails):
        search = text("ct-search-page.html", where=FIX3)

        class Client:
            last_set_cookies = []
            slugs = []

            def get_text(self, url, feed, slug, **kw):
                return search

            def post_form(self, url, fields, feed, slug, **kw):
                self.slugs.append(slug)
                if slug in fails:
                    raise q.FetchError(url, feed, slug, 1, "timed out")
                if slug.startswith("ct-q-314") and int(slug[len("ct-q-314"):]) < 3:
                    return "".join('<tr><td headers="NUM_EXPEDIENT">314-{0:05d}/15</td></tr>'.format(i)
                                   for i in range(q.CT_LIMIT))
                return ""
        return Client()

    def test_catalonia_page_missed_is_a_gap_not_the_end(self):
        client = self.catalonia_client({"ct-q-3141"})
        c = self.ctx(client, pages=20)
        q.catalonia(c)
        self.assertEqual(client.slugs.count("ct-q-3141"), len(q.CT_WAITS) + 1)
        self.assertIn("ct-q-3142", client.slugs)
        self.assertEqual((c.gaps, c.listed), (1, 2 * q.CT_LIMIT))

    def test_catalonia_dead_form_is_not_an_empty_list(self):
        client = self.catalonia_client(set())
        client.post_form = lambda *a, **k: "<!DOCTYPE html><html>"
        c = self.ctx(client, pages=20)
        q.catalonia(c)
        self.assertEqual((c.gaps, c.left), (3 * q.CT_MISSES, 3))


class GalicianBasqueLists(unittest.TestCase):
    """14 December 2026 (Chris: "switch on"): Galicia reads the Galician list, the Basque Country and Navarre
    the Basque one, beside the Spanish list; documents read before that day are read once more."""

    def test_regional_language_titles_match(self):
        from src import chamber_store as cs
        taxes = esr_chamber.taxonomies()
        gl = "Pregunta sobre a xestación subrogada nos hospitais galegos"
        eu = "Haurdunaldiaren borondatezko etenari buruzko galdera"
        self.assertFalse(cs.classify_question(esr_chamber.taxes_for(taxes, "md"), gl, None).areas)
        self.assertTrue(cs.classify_question(esr_chamber.taxes_for(taxes, "ga"), gl, None).areas)
        self.assertTrue(cs.classify_question(esr_chamber.taxes_for(taxes, "pv"), eu, None).areas)
        self.assertTrue(cs.classify_question(esr_chamber.taxes_for(taxes, "nc-b"), eu, None).areas)
        self.assertFalse(cs.classify_question(esr_chamber.taxes_for(taxes, "ga"), eu, None).areas)

    def test_speeches_are_read_again(self):
        for region in ("ga", "pv", "nc"):
            self.assertIn(region, esr_chamber.REREAD)

    def test_older_question_reads_are_read_again(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE esr_record_reads (doc_id TEXT PRIMARY KEY, read_on TEXT)")
        conn.executemany("INSERT INTO esr_record_reads VALUES (?,?)",
                         [("ga-q:1", "2026-12-13"), ("ga-q:2", "2026-12-14"), ("cb-q:1", "2026-12-01")])

        class Ctx:
            pass
        ctx = Ctx()
        ctx.conn = conn
        self.assertFalse(q.already_read(ctx, "ga-q:1", "ga"))
        self.assertTrue(q.already_read(ctx, "ga-q:2", "ga"))
        self.assertTrue(q.already_read(ctx, "cb-q:1", "cb"))
        self.assertFalse(q.already_read(ctx, "ga-q:3", "ga"))
