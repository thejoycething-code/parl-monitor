"""Spain's regional parliaments: speaker turns from the Diarios (src/esr_diario.py) and the speeches
reader (tools/esr_chamber.py), on the samples scoped on 11 December 2026."""

import json
import os
import sqlite3
import sys
import unittest
import unittest.mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import esr_chamber as ch  # noqa: E402
from src import db, drain, es_regions_store, esr_diario as d  # noqa: E402
from src.http import FetchError  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "es_regions_scope")


def text(name):
    with open(os.path.join(FIX, name), encoding="utf-8", errors="replace") as fh:
        return fh.read()


class Turns(unittest.TestCase):
    def roles(self, turns):
        out = {}
        for t in turns:
            out[t["role"]] = out.get(t["role"], 0) + 1
        return out

    def test_canarias_paragraphs(self):
        doc = json.loads(text("cn-transcripts.json"))[0]
        turns = d.turns([p["texto"] for p in doc["parrafos"]])
        member = [t for t in turns if t["role"] == "member"][0]
        self.assertEqual(member["speaker"], "CURBELO CURBELO")
        self.assertTrue(member["debate"].startswith("11L/PO/P-2717"))
        self.assertTrue(member["text"].startswith("Gracias, presidenta."))
        gov = [t for t in turns if t["role"] == "government"][0]
        self.assertEqual(gov["speaker"], "Machín Tavío")

    def test_andalucia_head_on_its_own_line(self):
        turns = d.turns(text("an-votes.txt").splitlines())
        self.assertEqual(turns[0]["role"], "chair")
        self.assertEqual(turns[1]["speaker"], "EXTREMERA LÓPEZ")
        self.assertTrue(turns[1]["text"].startswith("Sí, las he dicho."))
        self.assertEqual(d.first_date(text("an-votes.txt")), "2026-11-26")

    def test_house_variations(self):
        ar = d.turns(text("ar-votes.txt").splitlines())
        self.assertIn("TABANERA ASENSIO", [t["speaker"] for t in ar])
        ri = d.turns(text("ri-votes.txt").splitlines())
        self.assertIn("COTELO BALMASEDA", [t["speaker"] for t in ri if t["role"] == "member"])
        cb = d.turns(text("cb-speeches.txt").splitlines())
        self.assertEqual(self.roles(cb).get("government"), 3)
        self.assertIn("PÉREZ SALAZAR", [t["speaker"] for t in cb])
        cm = d.turns(text("cm-votes.txt").splitlines())
        self.assertEqual(cm[0]["speaker"], "Pablo Bellido Acevedo")
        self.assertEqual(cm[0]["role"], "chair")

    def test_prose_is_not_a_turn(self):
        self.assertEqual(d.turns(["El señor Moreno Moya ha hablado por usted."]), [])


class Reader(unittest.TestCase):
    def setUp(self):
        self.conn = es_regions_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))

    def ctx(self, client, max_docs=10):
        return ch.Ctx(self.conn, client, ch.taxonomies(), "2026-12-11", drain.Budget(600), max_docs,
                      log=lambda *a: None)

    def test_catalan_committee_diaris_take_the_file_s_date(self):
        from src import chamber_store as cs
        c = self.ctx(None)
        with open(ch.CT_COM_SEED, encoding="utf-8") as fh:
            d = json.load(fh)["15"][0]
        doc = "ct:" + d["number"].replace(" ", "-")
        day = "{2}-{1}-{0}".format(*d["date"].split("/"))
        cs.mark_read(self.conn, ch.CC, doc, "speeches", "1990-04-30", None, 1, 0, 10, "2026-12-10")
        self.conn.execute("INSERT INTO esr_speeches (speech_id, doc_id, date, speaker) VALUES (?,?,?,?)",
                          (doc + "#1", doc, "1990-04-30", "X"))
        seen = {}
        with unittest.mock.patch.object(ch, "ct_read", lambda ctx, items, names, **kw: seen.update(kw)):
            ch.catalonia_committee_diaris(c, 15)
        self.assertEqual(self.conn.execute("SELECT date FROM esr_speeches WHERE doc_id=?", (doc,)).fetchone()[0], day)
        self.assertEqual(self.conn.execute("SELECT date FROM esr_record_reads WHERE doc_id=?", (doc,)).fetchone()[0], day)

    def test_catalan_transcripts_read_before_the_catalan_list_are_read_again(self):
        from src import chamber_store as cs
        c = self.ctx(None)
        cs.mark_read(self.conn, ch.CC, "ct:1", "speeches", "2026-01-01", None, 1, 0, 10, "2026-12-10")
        cs.mark_read(self.conn, ch.CC, "cn:1", "speeches", "2026-01-01", None, 1, 0, 10, "2026-12-10")
        self.assertFalse(c.done("ct:1"))
        self.assertTrue(c.done("cn:1"))
        ch.store_doc(c, "ct", "ct:1", "2026-01-01", "u", ["El senyor X: res."])
        self.assertTrue(c.done("ct:1"))

    def test_galician_heads_and_months(self):
        from src import esr_diario
        turns = esr_diario.turns(["O señor PRESIDENTE: Bos días.", "A señora PRESAS BERGANTIÑOS: Falamos do aborto."])
        self.assertEqual([(t["speaker"], t["role"]) for t in turns],
                         [("PRESIDENTE", "chair"), ("PRESAS BERGANTIÑOS", "member")])
        self.assertEqual(esr_diario.first_date("Sesión do 6 de maio de 2025"), "2025-05-06")

    def test_galicia_new_style_heads(self):
        from src import esr_diario
        lines = ["O PRESIDENTE: Bos días.", "JOSÉ RAMÓN GÓMEZ BESTEIRO: Falamos do aborto.",
                 "O PRESIDENTE DA XUNTA DE GALICIA (Alfonso Rueda Valenzuela): Grazas.", "1. PROPOSICIÓN: x",
                 "O CONSELLEIRO DE SANIDADE (Antonio Gómez Caamaño): Si."]
        got = [(t["role"], t["speaker"]) for t in esr_diario.turns(ch.ga_lines(lines))]
        self.assertEqual(got, [("chair", "PRESIDENTE"), ("member", "JOSÉ RAMÓN GÓMEZ BESTEIRO"),
                               ("government", "Alfonso Rueda Valenzuela"),
                               ("government", "Antonio Gómez Caamaño")])
        self.assertEqual(esr_diario.first_date("9 de setembro de 2026"), "2026-09-09")

    def test_canarias_pdf_reads_as_its_api_does(self):
        lines = ["· 11L/PNLP-0396 Proposición no de ley, del Grupo Parlamentario VOX, sobre los", "menús halal en los comedores escolares",
                 "La señora presidenta: Señora Díaz.", "La señora Díaz y Díaz (desde su escaño): Gracias.", "13 de mayo de 2026",
                 "Núm. 119 / 17", "El señor Campos dijo ayer una cosa: que no.",
                 "El señor consejero de Obras Públicas, Vivienda y Movilidad. (Rodríguez Valido) (desde su", "escaño): Buenos días."]
        turns = d.turns(ch.cn_lines(lines))
        self.assertEqual([(t["role"], t["speaker"].upper()) for t in turns],
                         [("chair", "PRESIDENTA"), ("member", "DÍAZ Y DÍAZ"), ("government", "RODRÍGUEZ VALIDO")])
        self.assertTrue(turns[1]["debate"].endswith("comedores escolares"))
        self.assertIn("que no", turns[1]["text"])

    def test_canarias_unlisted_diarios_end_at_the_first_missing(self):
        asked = []

        class Client:
            def get_bytes(self, url, feed, slug, **kw):
                asked.append(url)
                raise FetchError(url, feed, slug, 1, "HTTP Error 404: Not Found")
        c = ch.Ctx(self.conn, Client(), [], "2026-12-15", drain.Budget(60), 5, log=lambda *_: None)
        ch.canarias_unlisted(c, 11, 120)
        self.assertEqual((asked, c.gaps), (["https://www.parcan.es/files/pub/diarios/11l/120/ds120.pdf"], 0))

    def test_the_cover_dates_the_sitting(self):
        for text, day in (("Sesión plenaria\n5 de outubro de 2022\nLei do 30 de marzo de 2001", "2022-10-05"),
                          ("segona reunió, dimecres 2 juliol de 2025", "2025-07-02"),
                          ("dimecres 7 d’otubre de 2026", "2026-10-07"),
                          ("Data: 20/02/2025 10:30:17 Número 35 18 de decembro de 2025 celebrada o 18 de decembro de 2024",
                           "2024-12-18"), ("Sumario", None)):
            self.assertEqual(d.cover_date(text), day)

    def test_only_the_misdated_transcripts_are_read_again(self):
        self.assertEqual(ch.wanted("ga:D110097", "ga"), ch.GL_VERSION + "+cover")
        self.assertEqual(ch.wanted("ga:D110096", "ga"), ch.GL_VERSION)
        self.assertIsNone(ch.wanted("ex:1", "ex"))

    def test_cantabria_sidebar_pdfs_are_not_the_diario(self):
        page = ('<a href="/sites/default/files/Subsidiariedad.pdf">s</a><a href="/sites/default/files/Guia%20SBAD.pdf">g'
                '</a><a href="/sites/default/files/DSPC-11-050-1.pdf">d</a>')
        self.assertEqual(ch.pdf_links(page, "https://parlamento-cantabria.es/x"),
                         ["https://parlamento-cantabria.es/sites/default/files/DSPC-11-050-1.pdf"])

    def test_galicia_falls_back_to_an_older_capture(self):
        base = "https://www.parlamentodeagalicia.es/sitios/web/BibliotecaDiarioSesions/D120002.pdf"
        caps = ch.ga_captures([("20250101000000", base), ("20240422085538", base)])
        self.assertEqual(len(caps["ga:D120002"]), 2)
        self.assertIn("20250101000000id_", caps["ga:D120002"][0])

    def test_a_reread_corrects_old_dates(self):
        from src import chamber_store as cs
        c = self.ctx(None)
        self.conn.execute("INSERT INTO esr_speeches (speech_id, doc_id, date, chamber, text) VALUES "
                          "('cb:1#9','cb:1','2013-04-29','cb','x')")
        cs.mark_read(self.conn, ch.CC, "cb:1", "speeches", "2013-04-29", None, 1, 1, 10, "2026-12-10")
        self.assertFalse(c.done("cb:1"))
        ch.store_doc(c, "cb", "cb:1", "2026-11-03", "u", ["nada"])
        self.assertEqual(self.conn.execute("SELECT date FROM esr_speeches WHERE speech_id='cb:1#9'").fetchone()[0],
                         "2026-11-03")
        self.assertTrue(c.done("cb:1"))

    def test_stale_dates_are_those_with_none_or_before_2019(self):
        from src import chamber_store as cs
        c = self.ctx(None)
        for doc, day in (("ga:D120081", None), ("ga:D120082", "2026-02-11"), ("ga:D120083", "2013-04-29"),
                         ("cb:x", None)):
            cs.mark_read(self.conn, ch.CC, doc, "speeches", day, None, 1, 0, 10, "2026-12-14")
        self.assertEqual(ch.stale_dates(c, "ga"), {"ga:D120081", "ga:D120083"})
        # a read again records its date (mark_read keeps the first one)
        ch.store_doc(c, "ga", "ga:D120081", "2026-02-10", "u", ["nada"])
        # a doc whose speeches carry a date takes theirs, offline
        self.conn.execute("INSERT INTO esr_speeches (speech_id, doc_id, date, chamber, text) VALUES "
                          "('ga:D120083#1','ga:D120083','2026-03-04','ga','x')")
        self.assertEqual(ch.stale_dates(c, "ga"), set())
        self.assertEqual(dict(self.conn.execute("SELECT doc_id, date FROM esr_record_reads WHERE doc_id LIKE 'ga:%'")),
                         {"ga:D120081": "2026-02-10", "ga:D120082": "2026-02-11", "ga:D120083": "2026-03-04"})

    def test_canarias_stores_on_our_ground_only_and_never_twice(self):
        doc = json.loads(text("cn-transcripts.json"))[0]
        doc["parrafos"].append({"orden": 9, "n_linea": 9999, "texto": "La señora GONZÁLEZ PÉREZ: Pedimos "
                                "que el aborto no se financie con fondos públicos y que se proteja la vida del "
                                "no nacido."})

        class Client:
            asked = 0

            def get_json(self, url, feed, slug, timeout=None):
                Client.asked += 1
                return [doc]

            def get_bytes(self, url, feed, slug, **kw):
                raise FetchError(url, feed, slug, 1, "HTTP Error 404: Not Found")
        c = self.ctx(Client())
        ch.canarias(c)
        self.assertEqual(c.docs, 1)
        rows = self.conn.execute("SELECT speaker, chamber, role FROM esr_speeches").fetchall()
        self.assertIn(("GONZÁLEZ PÉREZ", "cn", "member"), rows)
        self.assertNotIn("chair", [r[2] for r in rows])
        again = self.ctx(Client())
        ch.canarias(again)
        self.assertEqual(again.docs, 0)

    def test_balearic_standing_committee_from_common_crawl(self):
        import gzip
        import tempfile
        url = "https://web.parlamentib.es/repositori/PUBLICACIONS/11/diper/DP-11-001.pdf"
        body = b"%PDF-1.4 a standing committee"
        http = b"HTTP/1.1 200 OK\r\nContent-Type: application/pdf\r\n\r\n" + body
        record = gzip.compress(b"WARC/1.0\r\nWARC-Type: response\r\nWARC-Target-URI: " + url.encode() +
                               b"\r\nContent-Length: " + str(len(http)).encode() + b"\r\n\r\n" + http)
        asked = []

        class Client:
            def _ranged(self, u, feed, slug, spec, timeout=None):
                asked.append((u, spec))
                return record

            def archive(self, raw, feed, slug):
                asked.append(("archived", raw[:4]))
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            json.dump({"diaris": [{"doc": "ib:DP-11-001", "url": url, "warc": "https://data.commoncrawl.org/x.warc.gz",
                                   "offset": 100, "length": 50}]}, fh)
        c = self.ctx(Client())
        lines = ["DIPUTACIÓ PERMANENT / Núm. 1 / 11 de juliol de 2023", "EL SR. PRESIDENT:", "Comenzamos la sesión.",
                 "LA SRA. RIBAS I MARINO:", "Defensem el dret a la vida des de la concepció i l'avortament no és un dret."]
        with unittest.mock.patch.object(c, "lines", return_value=lines):
            ch.balears_diper(c, fh.name)
        os.unlink(fh.name)
        self.assertEqual(asked[0], ("https://data.commoncrawl.org/x.warc.gz", "bytes=100-149"))
        self.assertIn(("archived", b"%PDF"), asked)
        self.assertEqual(self.conn.execute("SELECT date FROM esr_record_reads WHERE doc_id='ib:DP-11-001'").fetchone()[0],
                         "2023-07-11")

    def test_castilla_la_mancha_committee_list(self):
        rows = ch.parse_cm_committees(text("cm-committees.html"))
        self.assertEqual(len(rows), 95)
        self.assertEqual(rows[0], ("cm:11C095ECPR", ch.CM_BASE + "publicaciones/diario/comision/comision11/pdf/095ECPR.pdf",
                                   "2026-12-09"))
        self.assertEqual(rows[-1][0], "cm:11C001ASGE")
        self.assertEqual(rows[-1][2], "2023-07-10")
        self.assertEqual(len({r[0] for r in rows}), 95)

    def test_lists(self):
        an = ch.parse_an_list(text("an-transcripts.html"))
        self.assertEqual(an[0], ("an:diario-207994", "https://www.parlamentodeandalucia.es/webdinamica/portal-web-parlamento/pdf.do?tipodoc=diario&id=207994"))
        ar = ch.parse_ar_list(text("ar-transcripts.html"))
        self.assertTrue(ar[0][0].startswith("ar:DSCA_7_Pleno_2026-06-11"))
        self.assertNotIn("\\\\", ar[0][1])
        rows = [("20250101000000", "https://www.parlamentodegalicia.es/sitios/web/BibliotecaDiarioSesions/D120036.pdf"),
                ("20260101000000", "https://www.parlamentodegalicia.es/sitios/web/BibliotecaDiarioSesions/D120036.pdf"),
                ("20260101000000", "https://www.parlamentodegalicia.es/sitios/web/BibliotecaDiarioSesions/D120105.pdf")]
        ga = ch.ga_items(rows)
        self.assertEqual([x[0] for x in ga], ["ga:D120105", "ga:D120036"])
        self.assertTrue(ga[1][1].startswith("https://web.archive.org/web/20260101000000id_/"))

    def test_castilla_leon_plenary_list(self):
        items = ch.parse_cl_list(text("cl-transcripts.html"))
        self.assertEqual(len(items), 14)
        self.assertEqual(items[0], ("cl:DSPLN1200014",
                                    "https://sirdoc.ccyl.es/sirdoc/PDF/PUBLOFI/DS/PLN/12L/DSPLN1200014A.pdf"))
        self.assertEqual(items[-1][0], "cl:DSPLN1200001")
        self.assertIn("cl", ch.READERS)

    def test_castilla_leon_committee_list(self):
        items = ch.parse_cl_list(text("cl-transcripts.html"), "DS(C)")
        self.assertEqual(len(items), 39)
        self.assertTrue(all(d.startswith("cl:DSCOM12") for d, _ in items))
        self.assertTrue(all(u.startswith("https://sirdoc.ccyl.es/sirdoc/PDF/PUBLOFI/DS/COM/12L/DSCOM12")
                            and u.endswith("A.pdf") for _, u in items))
        self.assertEqual(ch.CL_COM_PDF.format(11, 7),
                         "https://sirdoc.ccyl.es/sirdoc/PDF/PUBLOFI/DS/COM/11L/DSCOM1100007A.pdf")
        self.assertIn("cl-com-11", ch.PAST)
        self.assertIn("cl-com-12", ch.PAST)

    def test_cantabria_plenary_list_skips_committees(self):
        items = ch.parse_cb_list(text("cb-transcripts.html"))
        self.assertTrue(items)
        self.assertFalse([d for d, _ in items if d.endswith("b11")])
        self.assertIn(("cb:diario-de-sesion-no-113-fasc-211",
                       "https://parlamento-cantabria.es/publicaciones/diariodesesion/diario-de-sesion-no-113-fasc-211"),
                      items)

    def test_weekly_reads_the_committees(self):
        for key in ("an-com", "ex-com", "as-com", "cb-com"):
            self.assertIn(key, ch.READERS)
        # after every plenary reader, so a short budget still reaches Catalonia and the Basque Country
        self.assertLess(list(ch.READERS).index("pv"), list(ch.READERS).index("an-com"))

    def test_catalonia_committee_diaris_file(self):
        with open(ch.CT_COM_SEED, encoding="utf-8") as fh:
            seed = json.load(fh)
        self.assertGreater(len(seed["15"]), 100)
        for d in seed["15"]:
            self.assertRegex(d["number"], r"^DSPC-C \d+$")
            self.assertRegex(d["date"], r"^\d\d/\d\d/20\d\d$")
            self.assertTrue(d["id"].isdigit())
        self.assertEqual(len({d["number"] for d in seed["15"]}), len(seed["15"]))
        self.assertIn("ct-dspcc-15", ch.PAST)
        self.assertTrue(all(d["date"][-4:] in ("2022", "2023", "2024") for d in seed["14"]))
        self.assertEqual(len({d["number"] for d in seed["14"]}), len(seed["14"]))
        for d in seed["14"]:       # the search's id, or a Wayback copy's url
            self.assertTrue(d.get("id", "").isdigit() or
                            d.get("url", "").startswith("https://web.archive.org/web/"), d["number"])

    def test_a_basque_sitting_with_only_the_diario_is_read_from_it(self):
        pdf = "/dok/restAPI/pvgune_descargar/default/dc315e6f-52a4-41c9-8ee0-3cbf972ddb9b"
        page = ('<tr><td>1</td><td>XII Legislatura</td><td>106</td><td>30.06.2022</td>'
                '<td><a onclick="javaScript:abrir_pdf(\'' + pdf + '\');" href="f?p=120:15:::NO::P15_SESION_ID:1">pdf</a></td>'
                '<td>-</td></tr>')
        self.assertEqual(ch.parse_pv_list(page, 12)[0], [("pv:12-106", "2022-06-30", ch.PV_HOST + pdf)])

    def test_pais_vasco_committee_list(self):
        rows, complete = ch.parse_pv_list(text("pv-committees.html"), committees=True)
        self.assertTrue(complete)
        self.assertEqual(len(rows), 7)       # of 37 sittings, the ones with a transcript
        self.assertIn(("pv:13-com-10873", "2026-11-12",
                       ch.PV_HOST + "/dok/restAPI/pvgune_descargar/default/4024bc3f-8a9d-4e4f-927f-16a62fb85b2f"), rows)
        self.assertEqual(ch.parse_pv_list(text("pv-committees.html"))[0], [])     # not read as plenary sittings
        self.assertIn("P13_LEGISLATURA", ch.PV_COM_LIST)
        self.assertIn("pv-com", ch.READERS)

    def test_catalonia_committee_transcripts(self):
        found = ch.parse_ct_committees(text("ct-committee-transcripts.html"))
        self.assertGreaterEqual(len(found), 15)
        self.assertIn(("436865157", "Comissió de l'Estatut dels Diputats, sessió núm. 9, del 15 de desembre de 2026"), found)
        self.assertEqual(ch.ct_transcript_pdf(text("ct-committee-transcript.html")),
                         "https://www.parlament.cat/document/trancripcio/458521166.pdf")
        self.assertIn("ct-com-15", ch.PAST)
        self.assertIn("ct-com", ch.READERS)

    def test_andalucia_committee_list(self):
        items = ch.parse_an_list(text("an-committees.html"))
        self.assertEqual(len(items), 85)
        self.assertTrue(all(u.startswith(ch.AN_PDF) for _, u in items))
        self.assertIn("comision=0", ch.AN_COM_LIST)
        self.assertIn("an-com-12", ch.PAST)

    def test_extremadura_committee_list(self):
        items = ch.parse_ex_list(text("ex-committees.html"))
        self.assertIn(("ex:p-9885", "https://www.asambleaex.es/publicacionesxii/?p=9885"), items)
        self.assertEqual(ch.EX_LIST.format(3, cat=22), "https://www.asambleaex.es/publicacionesxii/?cat=22&paged=3")
        self.assertIn("ex-com-12", ch.PAST)

    def test_asturias_committees_by_number(self):
        asked = []

        class Client:
            def get_bytes(self, url, feed, name, **kw):
                asked.append(url)
                raise ch.FetchError(url, feed, name, 1, Exception("HTTP Error 404: Not Found"))

        ctx = type("C", (), {"done": lambda self, d: False, "max_docs": 5, "left": 0, "client": Client(),
                             "budget": type("B", (), {"exhausted": lambda self: False})()})()
        ch.asturias_committees(ctx)
        self.assertEqual(asked[0], "https://agoranet.jgpa.es/documentos/Diarios/PDF/12C001.pdf")
        self.assertEqual(len(asked), 10)
        self.assertIn("as-com-12", ch.PAST)

    def test_navarra_committees_from_the_archive(self):
        base = "https://www.parlamentodenavarra.es/sites/default/files/diarios-sesiones/"
        rows = [("20250101000000", base + n) for n in
                ("PRES11003.pdf", "SALU11012.pdf", "Plen11007.pdf", "UNIV10021.pdf", "diario-sesiones-EDUC11001.pdf")]
        items = ch.wayback_items(rows, ch.WAYBACK_COMMITTEES["nc"][2], "nc")
        self.assertEqual([d for d, _ in items], ["nc:SALU11012", "nc:PRES11003"])
        self.assertIn("nc-com-11", ch.PAST)

    def test_cantabria_committee_list(self):
        page = text("cb-transcripts.html")
        items = ch.parse_cb_list(page, committees=True)
        self.assertIn(("cb:diario-de-sesion-no-196-b11",
                       "https://parlamento-cantabria.es/publicaciones/diariodesesion/diario-de-sesion-no-196-b11"), items)
        self.assertFalse(set(items) & set(ch.parse_cb_list(page)))
        self.assertIn("cb-com-11", ch.PAST)

    def test_cantabria_list_back_to_the_start_of_the_legislature(self):
        page = "".join('<a href="/publicaciones/diariodesesion/diario-de-sesion-{0}">x</a>'.format(s) for s in (
            "no-120-2", "no-202-b11-0", "no-86-b-fasc211", "n%C2%BA-36-fasc311", "no-32-asupl11", "no-37-extra11",
            "no-110-a11", "no-1-a11", "no-134-a10", "no-134-fasc210", "no-251-b10"))
        self.assertEqual([d[len("cb:diario-de-sesion-"):] for d, _ in ch.parse_cb_list(page)],
                         ["no-120-2", "no-36-fasc311", "no-32-asupl11", "no-37-extra11", "no-110-a11", "no-1-a11"])
        self.assertTrue(dict(ch.parse_cb_list(page))["cb:diario-de-sesion-no-36-fasc311"].endswith(
            "/diario-de-sesion-n%C2%BA-36-fasc311"))

    def test_andalucia_asks_for_every_diario_of_the_legislature(self):
        asked = []

        class Client:
            def get_text(self, url, feed, slug, **kw):
                asked.append(url)
                return ""
        c = self.ctx(Client())
        ch.andalucia(c)
        self.assertIn("legislatura=13&desderango=1&hastarango=999", asked[0])
        self.assertIn("sinpaginacion=1", asked[0])
        self.assertEqual(c.gaps, 1)          # an empty list is said, never taken for "nothing new"

    def test_the_legislature_before_is_read_only_when_asked_for(self):
        self.assertFalse(set(ch.PAST) & set(ch.READERS))
        asked = []

        class Client:
            def get_text(self, url, feed, slug, **kw):
                asked.append(url)
                return ""

            def get_bytes(self, url, feed, slug, **kw):
                asked.append(url)
                return b"<html>"
            def get_json(self, url, feed, slug, **kw):
                asked.append(url)
                return []
        for key in ("an-12", "cl-11"):
            ch.PAST[key](self.ctx(Client()))
        self.assertIn("legislatura=12&", asked[0])
        self.assertEqual(asked[1], "https://sirdoc.ccyl.es/sirdoc/PDF/PUBLOFI/DS/PLN/11L/DSPLN1100001A.pdf")
        for key, part in (("cm-10", "pleno10/pdf/064.pdf"), ("as-11", "11J091.pdf"), ("ri-10", "dspr-10-59"),
                          ("cn-10", "/pub/10/ds/"), ("ib-10", "PL-10-"), ("ga-11", "D11"), ("md-12", "XII-DS-"),
                          ("nc-10", "Plen10"), ("ar-10", "/X-Legislatura.2824"), ("ar-11", "/XI-Legislatura.3151"),
                          ("ex-10", "pub=10DSAE66.PDF"), ("ex-11", "pub=11DSAE1.PDF")):
            del asked[:]
            ch.PAST[key](self.ctx(Client()))
            self.assertIn(part, asked[0])

    def test_balears_sitting_of_several_days_is_a_file_a_day(self):
        base = "https://web.parlamentib.es/repositori/PUBLICACIONS/11/ple/PL-11-"
        rows = [("20240101000000", base + n + ".pdf") for n in ("002-01", "002-02", "003")]
        self.assertEqual([i for i, _ in ch.ib_items(rows)], ["ib:PL-11-003", "ib:PL-11-002-02", "ib:PL-11-002-01"])

    def test_aragon_before_is_read_from_the_year_asked_for(self):
        row = '<a href="https://bases.cortesaragon.es/bases/original.nsf/(DSCA11)/AA{0}/$File/DSCA_{0}_Pleno_{1}.pdf">'
        read = []

        class Client:
            def get_text(self, url, feed, slug, **kw):
                return (row.format(50, "2021-10-07") + row.format(58, "2022-02-10y11")
                        + row.format("A-17", "2022-03-01").replace("_Pleno", "_Hacienda")
                        + row.format(62, "2022-04-7y8").replace("_Pleno", ""))

            def get_bytes(self, url, feed, slug, **kw):
                read.append(url)
                raise ch.FetchError("u", "f", "s", 1, "no")
        ch.PAST["ar-10"](self.ctx(Client()))
        self.assertEqual([u.rsplit("/", 1)[1] for u in read], ["DSCA_58_Pleno_2022-02-10y11.pdf", "DSCA_62_2022-04-7y8.pdf"])
        self.assertEqual(ch.ar_date("ar:DSCA_62_2022-04-7y8.pdf"), "2022-04-07")

    def test_catalan_names_missing_from_the_roster_are_heads_when_asked(self):
        lines = ["La presidenta", "Té la paraula.", "Ignacio Garriga Vaz de Concicao", "Gràcies.",
                 "Esquerra Republicana de Catalunya", "Ple del Parlament", "I acabo."]
        self.assertEqual([t["speaker"] for t in ch.catalan_turns(lines, [], anyone=True)],
                         ["La presidenta", "Ignacio Garriga Vaz de Concicao"])
        self.assertEqual(len(ch.catalan_turns(lines, [])), 1)

    def test_a_catalan_name_the_roster_lacks_keeps_the_others_numbers(self):
        lines = ["La presidenta", "Té la paraula.", "Juan Fernández Benítez", "Gràcies.", "Sílvia Orriols Serra",
                 "Bon dia.", "Juan Fernández Benítez", "Acabo.", "Sílvia Orriols Serra", "Sí."]
        roster = ["Juan Fernández Benítez"]
        new = ch.catalan_turns(lines, roster, more=["Sílvia Orriols Serra"])
        self.assertEqual([(t["id"], t["speaker"][:6], t["text"]) for t in new],
                         [("1", "La pre", "Té la paraula."), ("2", "Juan F", "Gràcies."), ("g1", "Sílvia", "Bon dia."),
                          ("3", "Juan F", "Acabo."), ("g2", "Sílvia", "Sí.")])
        self.assertEqual([t["speaker"][:6] for t in ch.catalan_turns(lines, roster)], ["La pre", "Juan F", "Juan F"])
        self.assertEqual(ch.ct_unknown(lines, roster), ["Sílvia Orriols Serra"])
        with open(ch.CT_SEED, encoding="utf-8") as fh:
            self.assertIn("Sílvia Orriols Serra", ch.json.load(fh)["names"])

    def test_the_xiv_s_diaris_do_not_share_a_number_with_the_xv_s(self):
        asked = []

        class Client:
            def get_bytes(self, url, feed, slug, **kw):
                asked.append(slug)
                raise ch.FetchError("u", "f", "s", 1, "no")
        ch.PAST["ct-14"](self.ctx(Client()))
        self.assertEqual(asked[0], "ct-14-DSPC-P-150")

    def test_numbers_of_the_legislature_before(self):
        self.assertEqual(ch.past_number("nc:PLEN10122"), 122)
        self.assertEqual([ch.past_number(x) for x in ("md:XII-DS-142", "nc:Plen10111")], [142, 111])

    def test_a_head_broken_over_lines_is_put_back(self):
        lines = ["SEÑORA CONSEJERA DE EDUCACIÓN, CULTURA Y DEPORTES (Doña Rosa Ana Rodríguez ", "Pérez): Muchas gracias.",
                 "O señor CONSELLEIRO DE CULTURA, EDUCACIÓN E UNIVER -", "SIDADES (Rodríguez González): Moitas grazas.",
                 "es para el SR.", "SR.  ", "ARAIZ FLAMARIQUE: Eskerrik asko.", "SEÑOR MORA RODRÍGUEZ: Uno.", "Dos."]
        self.assertEqual([(t["role"], t["speaker"], t["text"]) for t in d.turns(d.join_heads(lines))],
                         [("government", "Rosa Ana Rodríguez Pérez", "Muchas gracias."),
                          ("government", "Rodríguez González", "Moitas grazas.\nes para el SR."),
                          ("member", "ARAIZ FLAMARIQUE", "Eskerrik asko."), ("member", "MORA RODRÍGUEZ", "Uno.\nDos.")])

    def test_a_turn_keeps_its_number_when_broken_heads_are_put_back(self):
        lines = ["LA SRA. COSTA I COSTA:", "Una pregunta.", "LA SRA. CONSELLERA DE SALUT I CONSUM (Manuela",
                 "García i Romero):", "Gràcies.", "EL SR. CONSELLER DE TURISME", "(Jaume Bauzá i Mayol):", "Bé.",
                 "EL SR. MAS I TUGORES: Sí."]
        old, new = d.turns(lines), d.joined_turns(lines)
        self.assertEqual([(t["id"], t["role"], t["speaker"], t["text"]) for t in new],
                         [("1", "member", "COSTA I COSTA", "Una pregunta."),
                          ("g1", "government", "Manuela García i Romero", "Gràcies."),
                          ("2", "government", "Jaume Bauzá i Mayol", "Bé."), ("3", "member", "MAS I TUGORES", "Sí.")])
        self.assertEqual([t["speaker"] for t in old], ["COSTA I COSTA", "CONSELLER DE TURISME", "MAS I TUGORES"])

    def test_a_galician_diario_with_its_letters_spaced_apart_is_not_stored(self):
        self.assertTrue(ch.spaced_out([{"speaker": "PR ESID EN T E"}, {"speaker": "Á LVA R EZ M A R T ÍN EZ"}]))
        self.assertFalse(ch.spaced_out([{"speaker": "ÁLVAREZ MARTÍNEZ"}, {"speaker": "DE LA O Y PI"},
                                        {"speaker": "PRESIDENTE"}]))

    CL = ["EL PRESIDENTE (SEÑOR POLLÁN FERNÁNDEZ):", "Se abre la sesión.", "LA SEÑORA RUBIO MARTÍN:",
          "¿Qué hará la Junta con el aborto?", "EL PRESIDENTE (SEÑOR POLLÁN FERNÁNDEZ):", "Tiene la palabra.",
          "LA CONSEJERA DE FAMILIA E IGUALDAD DE OPORTU-", "NIDADES (SEÑORA", "BLANCO LLAMAS):", "Cumplir la ley.",
          "EL SEÑOR CEÑA TUTOR:", "Gracias."]

    def test_castilla_leon_office_heads_are_turns_of_their_own(self):
        new = d.castilla_leon_turns(self.CL)
        self.assertEqual([(t["id"], t["role"], t["speaker"]) for t in new],
                         [("g1", "chair", "POLLÁN FERNÁNDEZ"), ("1", "member", "RUBIO MARTÍN"),
                          ("g2", "chair", "POLLÁN FERNÁNDEZ"), ("g3", "government", "BLANCO LLAMAS"),
                          ("2", "member", "CEÑA TUTOR")])
        self.assertEqual(new[1]["text"], "¿Qué hará la Junta con el aborto?")
        # a deputy's number is the one the first reader gave the turn
        self.assertEqual([t["speaker"] for t in d.turns(self.CL)], ["RUBIO MARTÍN", "CEÑA TUTOR"])

    def test_officers_in_the_chair_are_turns_of_their_own(self):
        lines = ["LA SEÑORA MAISO LÓPEZ: Primero.", "LA SEÑORA VICEPRESIDENTA PRIMERA (D.ª María Teresa Antoñanzas "
                 "Garro, actuando como", "presidenta): Muchas gracias.", "SRA. CONSEJERA DE DERECHOS SOCIA -",
                 "LES, ECONOMÍA SOCIAL Y EMPLEO (Sra.", "Maeztu Villafranca): Buenos días.",
                 "El señor consejero de Bienestar Social (NOLASCO ASENSIO) [desde el escaño]: No sé.",
                 "EL SEÑOR ALACID MATEO: Segundo."]
        got = d.officer_turns(lines)
        self.assertEqual([(t["id"], t["role"], t["speaker"], t["text"]) for t in got],
                         [("1", "member", "MAISO LÓPEZ", "Primero."),
                          ("g1", "chair", "María Teresa Antoñanzas Garro", "Muchas gracias."),
                          ("g2", "government", "Maeztu Villafranca", "Buenos días."),
                          ("g3", "government", "NOLASCO ASENSIO", "No sé."),
                          ("2", "member", "ALACID MATEO", "Segundo.")])
        for name in ("ri-votes.txt", "cb-speeches.txt"):       # where every head is known, nothing changes
            plain = d.turns(text(name).splitlines())
            self.assertEqual([(str(n), t["speaker"], t["text"]) for n, t in enumerate(plain, 1)],
                             [(t["id"], t["speaker"], t["text"]) for t in d.officer_turns(text(name).splitlines())])

    def test_castilla_leon_reread_corrects_a_stored_speech_in_place(self):
        lines = [x.replace("¿Qué hará la Junta con el aborto?", "¿Y la carretera?").replace(
            "Cumplir la ley.", "Cumplir la ley del aborto.") for x in self.CL]
        c = self.ctx(None)
        ch.store_doc(c, "cl", "cl:X", "2026-11-12", "u", lines, version="old")      # the first reader
        before = self.conn.execute("SELECT speech_id, text, areas FROM esr_speeches").fetchall()
        self.assertEqual([r[0] for r in before], ["cl:X#1"])
        self.assertIn("aborto", before[0][1])
        self.assertFalse(c.done("cl:X"))
        ch.store_doc(c, "cl", "cl:X", "2026-11-12", "u", lines, turns=d.castilla_leon_turns(lines))
        rows = {r[0]: r[1:] for r in self.conn.execute("SELECT speech_id, speaker, text, areas FROM esr_speeches")}
        self.assertEqual(set(rows), {"cl:X#1", "cl:X#g3"})
        self.assertEqual(rows["cl:X#1"], ("RUBIO MARTÍN", "¿Y la carretera?", "[]"))
        self.assertEqual(rows["cl:X#g3"][0], "BLANCO LLAMAS")

    def test_cantabria_reading_stops_at_the_legislature_before(self):
        link = '<a href="/publicaciones/diariodesesion/diario-de-sesion-no-{0}">x</a>'
        pages = [link.format("2-a11"), link.format("9-b11") + link.format("8-b-fasc211"), link.format("1-a11"),
                 link.format("134-a10") + link.format("262-b10"), link.format("133-a10")]
        asked = []

        class Client:
            def get_text(self, url, feed, slug, **kw):
                if "?page=" in url:
                    asked.append(slug)
                    return pages[int(url.split("=")[1])]
                return ""
        ch.cantabria(self.ctx(Client()))
        self.assertEqual(asked, ["cb-diarios-0", "cb-diarios-1", "cb-diarios-2", "cb-diarios-3"])

    def test_cantabria_diario_stored_under_a_law_s_date_is_read_again(self):
        from src import chamber_store as cs
        link = '<a href="/publicaciones/diariodesesion/diario-de-sesion-no-{0}">x</a>'
        pages = [link.format("9-a11") + link.format("8-a11")]
        asked = []

        class Client:
            def get_text(self, url, feed, slug, **kw):
                if "?page=" in url:
                    n = int(url.split("=")[1])
                    return pages[n] if n < len(pages) else ""
                asked.append(url.rsplit("/", 1)[1])
                return ""
        c = self.ctx(Client())
        for doc, day in (("cb:diario-de-sesion-no-9-a11", "2013-04-29"), ("cb:diario-de-sesion-no-8-a11", "2026-10-01")):
            cs.mark_read(self.conn, ch.CC, doc, "speeches", day, ch.wanted(doc, "cb"), 1, 0, 10, "2026-12-11")
        ch.cantabria(c, pages=1)
        self.assertEqual(asked, ["diario-de-sesion-no-9-a11"])

    def test_cantabria_x_legislature_back_to_2022(self):
        from src import chamber_store as cs
        link = '<a href="/publicaciones/diariodesesion/diario-de-sesion-no-{0}">x</a>'
        pages = {20: link.format("4-a11") + link.format("3-b11"),
                 21: link.format("130-fasc110") + link.format("250-b10") + link.format("129-a10"),
                 22: link.format("128-a10"), 23: link.format("40-a9")}
        dates = {"130-fasc110": "2023-03-27", "129-a10": "2023-03-20", "128-a10": "2021-12-20"}
        stored = []

        class Client:
            def get_text(self, url, feed, slug, **kw):
                if "?page=" in url:
                    return pages.get(int(url.split("=")[1]), "")
                return '<a href="/sites/default/files/{0}.pdf">pdf</a>'.format(url.rsplit("-no-", 1)[1])

            def get_bytes(self, url, feed, slug, **kw):
                return url.encode()
        c = self.ctx(Client())
        with unittest.mock.patch.object(ch, "_pdf_lines", lambda raw: [raw.decode().rsplit("/", 1)[1][:-4]]), \
                unittest.mock.patch.object(ch.esr_diario, "first_date", lambda text: dates.get(text.strip())), \
                unittest.mock.patch.object(ch, "store_doc", lambda ctx, region, doc, date, url, lines: (
                    stored.append((doc, date)), cs.mark_read(self.conn, ch.CC, doc, "speeches", date,
                                                             ch.wanted(doc, "cb"), 1, 0, 1, "2026-12-22"))):
            ch.PAST["cb-10"](c)
        self.assertEqual(stored, [("cb:diario-de-sesion-no-130-fasc110", "2023-03-27"),
                                  ("cb:diario-de-sesion-no-129-a10", "2023-03-20")])
        self.assertEqual(c.left, 0)

    def test_rioja_and_cantabria_turns(self):
        ri = d.turns(text("ri-votes.txt").splitlines())
        self.assertIn("COTELO BALMASEDA", [t["speaker"] for t in ri if t["role"] == "member"])
        cb = d.turns(text("cb-speeches.txt").splitlines())
        self.assertIn("PÉREZ SALAZAR", [t["speaker"] for t in cb if t["role"] == "member"])
        self.assertTrue(ch.pdf_link('<a href="/x/dspr-11-68/@@download/file">PDF</a>', ch.RI_BASE + "dspr-11-68")
                        .endswith("/x/dspr-11-68/@@download/file"))

    def test_extremadura_post_as_html(self):
        lines = ch.html_lines(text("ex-votes.html"))
        turns = d.turns(lines)
        self.assertIn("DE MIGUEL PÉREZ", [t["speaker"] for t in turns if t["role"] == "member"])
        self.assertIn("Guardiola Martín", [t["speaker"] for t in turns if t["role"] == "government"])
        head = next(i for i, ln in enumerate(lines) if ln.startswith("DSAE"))
        self.assertEqual(d.first_date("\n".join(lines[head:head + 300])), "2026-11-19")
        self.assertEqual(ch.parse_ex_list('<a href="https://www.asambleaex.es/publicacionesxii/?p=812">x</a>'
                                          '<a href="/publicacionesxii/?p=812">y</a>'),
                         [("ex:p-812", "https://www.asambleaex.es/publicacionesxii/?p=812")])

    def test_asturias_and_balears(self):
        from src.pq_answers_es import pdf_text
        r3 = os.path.join(ROOT, "tests", "fixtures", "es_regions_r3")
        with open(os.path.join(r3, "as-12J129.pdf"), "rb") as fh:
            turns = d.turns(pdf_text(fh.read()).splitlines())
        self.assertIn(("Barbón Rodríguez", "government"), [(t["speaker"], t["role"]) for t in turns])
        self.assertIn("TOMÉ NESTAL", [t["speaker"] for t in turns if t["role"] == "member"])
        with open(os.path.join(r3, "ib-pl-11-114.pdf"), "rb") as fh:
            text_ib = pdf_text(fh.read())
        turns = d.turns(text_ib.splitlines())
        roles = dict(((t["speaker"], t["role"]) for t in turns))
        self.assertEqual(roles["PRESIDENT"], "chair")
        self.assertEqual(roles["CONSELLER D’HABITATGE"], "government")
        self.assertEqual(roles["PONS I PONS"], "member")
        self.assertEqual(d.first_date(text_ib[:6000]), "2026-06-02")
        with open(os.path.join(r3, "ib-wayback-ple.txt"), encoding="utf-8") as fh:
            items = ch.ib_items(ch.parse_cdx(fh.read()))
        self.assertTrue(items[0][0].startswith("ib:PL-"))
        self.assertIn("id_/https://web.parlamentib.es/repositori/PUBLICACIONS/", items[0][1])
        self.assertEqual(ch.asturias.__defaults__[0], 12)

    def test_wayback_only_regions(self):
        rows = [("20240101000000", "https://www.asambleamadrid.es/static/doc/XIII-DS-12.pdf"),
                ("20250101000000", "https://www.asambleamadrid.es/static/doc/XIII-DS-12.pdf"),
                ("20250101000000", "https://www.asambleamadrid.es/static/doc/XIII-BOAM-1.pdf")]
        self.assertEqual(ch.wayback_items(rows, ch.WAYBACK_ONLY["md"][2], "md"),
                         [("md:XIII-DS-12", "https://web.archive.org/web/20250101000000id_/"
                                            "https://www.asambleamadrid.es/static/doc/XIII-DS-12.pdf")])
        asked = []

        class Client:
            def get_text(self, url, feed, slug, timeout=None):
                asked.append(url)
                return "20250101000000 https://www.parlamentodenavarra.es/sites/default/files/diarios-sesiones/Plen11005.pdf\n"

            def get_bytes(self, url, feed, slug):
                raise FetchError(url, feed, slug, 1, "HTTP Error 404")
        c = ch.Ctx(self.conn, Client(), ch.taxonomies(), "2026-12-11", drain.Budget(600), 5, log=lambda *a: None)
        ch.READERS["nc"](c)
        self.assertIn("web.archive.org/cdx", asked[0])
        self.assertNotIn("parlamentodenavarra.es/sites", asked[0].split("?")[0])
        ch.READERS["md"](c)
        self.assertIn("publicaciones%2FXIII-DS-&matchType=prefix", asked[1])     # the whole domain never came back

    def test_catalonia_heads_by_roster(self):
        from src.pq_answers_es import pdf_text
        with open(os.path.join(ROOT, "tests", "fixtures", "es_regions_r3", "ct-dspcp-122.pdf"), "rb") as fh:
            lines = pdf_text(fh.read()).splitlines()
        turns = ch.catalan_turns(lines, ["Andrés Garcia Berrio", "Juan Fernández Benítez"])
        who = [(t["speaker"], t["role"]) for t in turns]
        self.assertIn(("Andrés Garcia Berrio", "member"), who)
        self.assertIn(("El president", "chair"), who)
        self.assertFalse([w for w, r in who if r == "government" and " va " in w])
        garcia = [t for t in turns if t["speaker"] == "Andrés Garcia Berrio"][0]
        self.assertTrue(garcia["text"].startswith("Gràcies, vicepresidenta. Avui tenim una moció"))
        self.assertIn("absolutament previsible", garcia["text"])
        self.assertEqual(ch.catalan_turns(["La consellera de Drets Socials i Inclusió", "Gràcies."], [])[0]["role"],
                         "government")
        with open(os.path.join(ROOT, "tests", "fixtures", "es_regions_r3", "ct-transcripcions-ple.html"),
                  encoding="utf-8") as fh:
            self.assertEqual(ch.ct_recent(fh.read())[0], "https://www.parlament.cat/document/trancripcio/458240643.pdf")
        import json
        with open(ch.CT_SEED, encoding="utf-8") as fh:
            self.assertEqual(len(json.load(fh)["diaris"]), 122)

    def test_castilla_la_mancha_stops_after_three_missing(self):
        class Client:
            asked = []

            def get_bytes(self, url, feed, slug):
                Client.asked.append(url)
                raise FetchError(url, feed, slug, 1, "HTTP Error 404: Not Found")
        c = self.ctx(Client())
        ch.castilla_la_mancha(c)
        self.assertEqual(len(Client.asked), 3)
        self.assertEqual(c.gaps, 0)

    def test_valencia_wayback_one_per_number(self):
        u = "https://www.cortsvalencianes.es/publicaciones-CV/obtenerPdfDS?f_clave_dscv={0}%20%20000460&idioma={1}"
        rows = [("20250101000000", u.format("XI", "ca_VA")), ("20250201000000", u.format("XI", "es_ES")),
                ("20250301000000", u.format("X", "es_ES"))]
        got = ch.wayback_items(rows, ch.WAYBACK_ONLY["vc"][2], "vc")
        self.assertEqual([d for d, _ in got], ["vc:460"])
        self.assertIn("20250201000000id_/", got[0][1])

    def test_valencia_before_from_2022(self):
        u = "https://www.cortsvalencianes.es/publicaciones-CV/obtenerPdfDS?f_clave_dscv={0}&idioma=ca_VA"
        cdx = "\n".join("2023032517{0:04d} {1}".format(i, u.format(k)) for i, k in enumerate(
            ("X%20%20%20001210", "X%20%20%20000870", "XI%20%20000020", "X%20%20%20001220")))
        read = []

        class Client:
            def get_text(self, url, feed, slug, **kw):
                return cdx
        c = self.ctx(Client())
        with unittest.mock.patch.object(ch, "read_pdfs", lambda ctx, region, items, cut=None: read.extend(items)):
            ch.PAST["vc-10"](c)
        self.assertEqual([d for d, _ in read], ["vc:10-1220", "vc:10-1210"])

    def test_a_home_page_instead_of_a_pdf_is_missing(self):
        class Client:
            asked = []

            def get_bytes(self, url, feed, slug):
                Client.asked.append(url)
                return b"<!DOCTYPE html><html><title>Cortes de Castilla-La Mancha</title></html>"
        c = self.ctx(Client())
        ch.castilla_la_mancha(c)
        self.assertEqual(len(Client.asked), 3)
        self.assertEqual(c.gaps, 0)


if __name__ == "__main__":
    unittest.main()
