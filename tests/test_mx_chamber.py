"""Mexico's plenary speeches (tools/mx_chamber.py, 29 October 2026) and its
one-off sample fetch. No network.

The Crónica's hosts refuse UK addresses (the laptop's and the Mac Mini's), and
archive copies and mirrors are not used, so the cronica-fixture-*.html.gz pages
under tests/fixtures/mx/cronica/ are HAND-WRITTEN to the record's published
shape (a turn opening 'La diputada ...:', the chair's 'La presidenta diputada
...:', headings in capitals). Replace them with trimmed real pages once the
sample fetch (mx-weekly.yml, samples_only) has run."""

import gzip
import json
import os
import sqlite3
import sys
import tempfile
import unittest
import urllib.error
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import mx_chamber as mc  # noqa: E402
from src import chamber_store as cs, db, mx_store  # noqa: E402
from src.http import FetchError  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "mx", "cronica")
INDEX = "https://cronica.diputados.gob.mx/Estenografia/LXVI/index.html"
DOC = "https://cronica.diputados.gob.mx/Estenografia/LXVI/2026/oct/20261028.html"
DOC2 = "https://cronica.diputados.gob.mx/Estenografia/LXVI/2026/oct/20261022-I.html"


def page(name):
    with gzip.open(os.path.join(FIX, "cronica-fixture-{0}.html.gz".format(name)), "rb") as fh:
        return fh.read()


class Client:
    def __init__(self, pages, refuse=()):
        self.pages, self.refuse, self.asked = pages, set(refuse), []

    def get_bytes(self, url, feed, slug, **_):
        self.asked.append(url)
        if url in self.pages:
            return self.pages[url]
        raise FetchError(url, feed, slug, 1, urllib.error.HTTPError(url, 404, "nf", {}, None))

    def allowed(self, url):
        return url not in self.refuse



def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    mx_store.ensure_schema(conn)
    conn.execute("INSERT INTO mx_members (member_key, legislature, dipt, name, party) VALUES "
                 "('66/101', 66, 101, 'Ealy Díaz María Teresa', 'MORENA')")
    conn.execute("INSERT INTO mx_members (member_key, legislature, dipt, name, party) VALUES "
                 "('66/202', 66, 202, 'Döring Casar Federico', 'PAN')")
    conn.commit()
    return conn


def make_run(conn, client, since="2026-10-01"):
    return cs.Run("mx", conn, client, "2026-10-29", since, mock.Mock(exhausted=lambda: False),
                  cs.load_taxonomies("mx"), log=lambda *a: None)


class Discovery(unittest.TestCase):
    def test_home_names_the_indexes(self):
        got = mc.index_links(mc.decode(page("home")))
        self.assertEqual(got[0], INDEX)
        self.assertIn("https://cronica.diputados.gob.mx/DDebates/66/index.html", got)
        self.assertNotIn("https://www.diputados.gob.mx/", got)

    def test_index_lists_dated_documents_not_pdfs(self):
        got = mc.document_links(mc.decode(page("index")), INDEX)
        self.assertEqual(got[DOC], "2026-10-28")
        self.assertEqual(got[DOC2], "2026-10-22")
        self.assertFalse(any(u.endswith(".pdf") for u in got))

    def test_dates_from_text_when_the_path_has_none(self):
        self.assertEqual(mc.date_of("https://cronica.diputados.gob.mx/x/s1.html",
                                    "Sesión del 3 de noviembre de 2026"), "2026-11-03")


class Frames(unittest.TestCase):
    """The home page is a shell of two iframes (sample of 29 October 2026)."""

    def test_frames_are_followed_to_the_indexes_and_their_documents(self):
        pages = {mc.CRONICA + "indice.html": page("indice"), mc.CRONICA + "hoy.html": b"<html></html>",
                 INDEX: page("index")}
        asked = []

        def get(url, slug):
            asked.append(url)
            return mc.decode(pages[url]) if url in pages else None
        got_asked, docs = mc.discover(get, mc.decode(page("shell")))
        self.assertEqual(asked[:2], [mc.CRONICA + "indice.html", mc.CRONICA + "hoy.html"])
        self.assertIn(INDEX, got_asked)
        self.assertEqual(docs[DOC], "2026-10-28")
        self.assertLessEqual(len(got_asked), mc.INDEX_PAGES)

    def test_collect_through_the_shell_remembers_the_frame_pages(self):
        conn = store()
        client = Client({mc.CRONICA: page("shell"), mc.CRONICA + "indice.html": page("indice"),
                         mc.CRONICA + "hoy.html": b"<html></html>", INDEX: page("index"),
                         DOC: page("doc"), DOC2: b"<html></html>"})
        state = {}
        mc.collect(make_run(conn, client), state)
        # Only the pages that listed sittings are remembered, not the frames.
        self.assertEqual(state["indexes"], [INDEX])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM mx_speeches").fetchone()[0], 2)


def real(name):
    with gzip.open(os.path.join(FIX, "real-{0}.html.gz".format(name)), "rb") as fh:
        return fh.read()


class RealPages(unittest.TestCase):
    """Trimmed copies of the sample fetch of 29 October 2026 (run 40957297719):
    the home shell, its index frame, the /hoy.html frame (12 of its 564
    sittings, one forum, the last entries) and the turns of two speakers of a
    Congreso General record (Estenografia/64/2020/sep/20200901-CG.html)."""

    def test_home_frames_and_the_index_frame(self):
        self.assertEqual(mc.frames(mc.decode(real("home")), mc.CRONICA),
                         [mc.CRONICA + "indice.html", mc.CRONICA + "hoy.html"])
        idx = mc.index_links(mc.decode(real("indice")), mc.CRONICA + "indice.html")
        self.assertIn(mc.CRONICA + "Estenografia/index.html", idx)

    def test_hoy_lists_the_sittings_by_their_ve_names(self):
        got = mc.document_links(mc.decode(real("hoy")), mc.CRONICA + "hoy.html")
        self.assertEqual(got[mc.CRONICA + "Ve28oct2026.html"], "2026-10-28")
        self.assertEqual(got[mc.CRONICA + "Ve27oct2026-V.html"], "2026-10-27")
        self.assertFalse(any("Foro" in u for u in got))

    def test_the_walk_stops_at_hoy_once_it_lists_a_recent_sitting(self):
        pages = {mc.CRONICA + "indice.html": real("indice"), mc.CRONICA + "hoy.html": real("hoy")}
        asked = []

        def get(url, slug):
            asked.append(url)
            return mc.decode(pages[url]) if url in pages else None
        listing, docs = mc.discover(get, mc.decode(real("home")), recent="2026-09-01")
        self.assertEqual(asked, [mc.CRONICA + "indice.html", mc.CRONICA + "hoy.html"])
        self.assertEqual(listing, [mc.CRONICA + "hoy.html"])
        self.assertIn(mc.CRONICA + "Ve28oct2026.html", docs)

    def test_turns_bold_leads_parties_and_resumed_speeches(self):
        got = mc.speeches(mc.decode(real("doc")))
        members = [t for t in got if t["role"] == "member"]
        self.assertEqual([t["speaker"] for t in members][:2],
                         ["Ana Lucia Riojas Martínez", "María Alemán Muñoz Castillo"])
        # Party from the record's own index ('..., SP') and the chair's call (PRI).
        self.assertEqual(mc.party_of(members[0]["called_party"]), "SP")
        self.assertEqual(mc.party_of(members[1]["called_party"]), "PRI")
        # The chair's 'Permítame ... Adelante' does not cut her speech in pieces.
        alem = [t for t in members if t["speaker"].startswith("María Alemán")]
        self.assertEqual(len(alem), 2)        # 'Con su permiso' before the chair's 'Adelante', then the speech
        self.assertIn("Covid-19 representa el fin de una época", alem[1]["text"])
        self.assertTrue(all(t["role"] == "chair" for t in got if t["speaker"].startswith("Laura")))
        self.assertFalse(any(t["text"].startswith("(17:") for t in got))


class CurrentRecords(unittest.TestCase):
    """Trimmed copies of three LXVI records of the third sample (run
    40971710008, 29 October 2026): an evening sitting (Ve27oct2026-V), a
    sitting with a minister's appearance (Ve28oct2026) and a comparecencia
    before a committee (Ve29oct2026-SEP)."""

    def turns(self, name):
        return mc.speeches(mc.decode(real(name)))

    def test_bold_that_closes_inside_the_name(self):
        got = {t["speaker"]: t for t in self.turns("ve27oct2026-v") if t["role"] == "member"}
        # '<b>La diputada Gloria Elizabeth</b> Núñez Sánchez:' is one speaker.
        self.assertIn("Gloria Elizabeth Núñez Sánchez", got)
        self.assertFalse(any(len(n.split()) < 3 for n in got))

    def test_parties_from_the_chairs_calls_in_every_form(self):
        got = {t["speaker"]: mc.known_party(t["called_party"]) for t in self.turns("ve27oct2026-v")
               if t["role"] == "member"}
        # 'Tiene la palabra la diputada Elena Segura Trejo, del Grupo Parlamentario de Morena'
        self.assertEqual(got["Elena Edith Segura Trejo"], "Morena")
        # 'Tiene ahora el uso de la palabra el diputado Daniel Murguía Lardizábal, de Morena'
        self.assertEqual(got["Daniel Murguía Lardizábal"], "Morena")
        self.assertEqual(got["Gloria Elizabeth Núñez Sánchez"], "MC")

    def test_ministers_and_the_mesas_secretary_are_never_members(self):
        for name, who in (("ve28oct2026", "Laura Itzel Castillo Juárez"),
                          ("ve29oct2026-sep", "María Luisa Mendoza Mondragón")):
            turns = self.turns(name)
            mine = [t for t in turns if t["speaker"] == who]
            self.assertTrue(mine, name)
            self.assertTrue(all(t["role"] == "other" for t in mine), name)
            self.assertFalse(any(t["role"] == "member" for t in turns), name)

    def test_the_ve_variants_are_dated(self):
        self.assertEqual(mc.date_of(mc.CRONICA + "Ve29oct2026-SEP.html"), "2026-10-29")
        self.assertEqual(mc.date_of(mc.CRONICA + "Ve27oct2026-V.html"), "2026-10-27")


class Bundle(unittest.TestCase):
    SHELL = ('<html><head><base href="/"></head><body><app-root></app-root>'
             '<script src="runtime.92eb11a899ba9949a313.js"></script>'
             '<script src="main.88fd5562960cf0e75e83.js" type="module"></script></body></html>')
    JS = ('var e={production:!0,apiUrl:"https://api.diputados.gob.mx/api",x:"https://web.diputados.gob.mx/assets/a.png"};'
          'this.http.get(this.url+"/Comisiones/ListarComisiones");'
          'this.http.get("https://api.diputados.gob.mx/api/Comisiones/IntegrantesComision?id="+t);'
          'this.http.get("https://api.diputados.gob.mx/api/GruposAmistad/Listar");'
          'this.http.get("https://api.diputados.gob.mx/api/Declaraciones/Listar");'
          'f("api/Reuniones/Convocatorias");'
          'this.URI1="https://micrositios.diputados.gob.mx:4001/graphql";'
          'return t.data.getAllComisiones;return t.data.getIntComision;')

    def test_bundle_named_by_the_shell(self):
        self.assertEqual(mc.bundle_url(self.SHELL), "https://web.diputados.gob.mx/main.88fd5562960cf0e75e83.js")

    def test_api_urls_one_per_topic_no_templates(self):
        got = dict(mc.api_samples(mc.api_candidates(self.JS)))
        self.assertEqual(got["api-amistad"], "https://api.diputados.gob.mx/api/GruposAmistad/Listar")
        self.assertEqual(got["declaraciones-api"], "https://api.diputados.gob.mx/api/Declaraciones/Listar")
        self.assertEqual(got["api-committee-agenda"], "https://api.diputados.gob.mx/api/Reuniones/Convocatorias")
        self.assertFalse(any(u.endswith("=") for u in got.values()))

    def test_graphql_endpoint_and_operations_named_never_queried(self):
        cands = mc.api_candidates(self.JS)
        self.assertEqual(cands["graphql"], ["https://micrositios.diputados.gob.mx:4001/graphql"])
        self.assertEqual(cands["operations"], ["getAllComisiones", "getIntComision"])
        self.assertFalse(any("graphql" in u for _s, u in mc.api_samples(cands)))


class Speeches(unittest.TestCase):
    def test_turns_chair_left_out_debate_from_heading(self):
        got = mc.speeches(mc.decode(page("doc")))
        members = [s for s in got if s["role"] == "member"]
        self.assertEqual([s["speaker"] for s in members],
                         ["María Teresa Ealy Díaz", "Federico Döring Casar", "Juan Ruiz Gómez"])
        self.assertEqual(members[0]["debate"], "LEY GENERAL DE SALUD")
        self.assertIn("Es un tema de salud pública", members[0]["text"])
        # The chair's call gives the party the speaker line does not print.
        self.assertEqual(members[0]["called_party"], "Morena")
        self.assertEqual(mc.party_of(members[1]["paren"]), "PAN")
        self.assertIsNone(mc.party_of(members[2]["paren"]))       # 'desde la curul'
        chair = [s for s in got if s["role"] == "chair"]
        self.assertEqual({s["speaker"] for s in chair},
                         {"Kenia López Rabadán", "Ana Isabel González González"})

    def test_collect_stores_speeches_on_our_ground_once(self):
        conn = store()
        client = Client({mc.CRONICA: page("home"), INDEX: page("index"), DOC: page("doc"),
                         DOC2: b"<html><p>La presidenta diputada Kenia L\xc3\xb3pez Rabad\xc3\xa1n: "
                               b"Se abre.</p></html>"})
        state = {}
        mc.collect(make_run(conn, client), state)
        rows = conn.execute("SELECT speaker, party, person_id, debate, areas, date FROM mx_speeches "
                            "ORDER BY speech_id").fetchall()
        self.assertEqual(len(rows), 2, rows)
        by = {r[0]: r for r in rows}
        self.assertEqual(by["María Teresa Ealy Díaz"][1:3], ("Morena", "66/101"))
        self.assertEqual(by["Federico Döring Casar"][1:3], ("PAN", "66/202"))
        self.assertIn(1, json.loads(by["Federico Döring Casar"][4]))
        reads = dict(conn.execute("SELECT doc_id, status FROM mx_record_reads").fetchall())
        self.assertEqual(reads["cronica/estenografia/lxvi/2026/oct/20261028.html"], "read")
        # The August sitting is before the window but in the LXVI: read after
        # the window's sittings, as the backlog (13 November 2026).
        aug = "https://cronica.diputados.gob.mx/Estenografia/LXVI/2026/ago/20260820.html"
        self.assertIn(aug, client.asked)
        self.assertLess(client.asked.index(DOC), client.asked.index(aug))
        self.assertIn(INDEX, state["indexes"])
        # Next run: the home page is not asked again, read sittings are not re-read.
        client2 = Client({INDEX: page("index"), DOC: page("doc"), DOC2: b"<html></html>"})
        mc.collect(make_run(conn, client2), state)
        self.assertNotIn(mc.CRONICA, client2.asked)
        self.assertNotIn(DOC, client2.asked)

    def test_backlog_is_read_after_the_window_newest_first_and_never_before_the_lxiv(self):
        # 7 November 2026: the first run read 8 of 36 sittings and the next
        # run's window would have started past the other 28. They stay owed.
        # 5 December 2026: back to the LXIV (LXIV_FROM), never before it.
        base = "https://cronica.diputados.gob.mx/Estenografia/LXVI/"
        listing = ('<html><body><a href="2026/oct/20261028.html">a</a>'
                   '<a href="2026/sep/20260916.html">b</a><a href="2026/sep/20260930.html">c</a>'
                   '<a href="2024/abr/20240430.html">LXV</a>'
                   '<a href="2021/abr/20210430.html">LXIV</a>'
                   '<a href="2017/abr/20170430.html">LXIII</a></body></html>').encode()
        quiet = b"<html><p>La presidenta diputada Kenia L\xc3\xb3pez Rabad\xc3\xa1n: Se abre.</p></html>"
        client = Client({INDEX: listing, DOC: quiet, base + "2026/sep/20260916.html": quiet,
                         base + "2026/sep/20260930.html": quiet, base + "2024/abr/20240430.html": quiet,
                         base + "2021/abr/20210430.html": quiet})
        conn = store()
        state = {"indexes": [INDEX]}
        mc.collect(make_run(conn, client), state)
        docs = [u for u in client.asked if u != INDEX and u not in mc.LXIV_INDEXES]
        self.assertEqual(docs, [DOC, base + "2026/sep/20260930.html", base + "2026/sep/20260916.html",
                                base + "2024/abr/20240430.html", base + "2021/abr/20210430.html"])
        # Every one is read once: the next run asks only the index (and the
        # history indexes, which listed nothing here).
        client2 = Client({INDEX: listing})
        mc.collect(make_run(conn, client2), {"indexes": [INDEX]})
        self.assertEqual([u for u in client2.asked if u not in mc.LXIV_INDEXES], [INDEX])

    def test_lxiv_documents_walked_once_and_remembered(self):
        # The layout of the mx-weekly raw archive (5 December 2026): index ->
        # legislature folders -> periods -> sittings.
        est, dd = mc.LXIV_INDEXES
        base = "https://cronica.diputados.gob.mx/"
        top = ('<html><a href="66/index.html">LXVI</a><a href="65/index.html">LXV</a>'
               '<a href="64/index.html">LXIV</a><a href="LXIII/index.html">LXIII</a></html>').encode()
        leg = ('<html><a href="1er/1P/Ord/index.html">Primer Periodo Ordinario</a>'
               '<a href="../../CSS/Cronica.css">css</a></html>').encode()
        per = ('<html><a href="sep/20180904.html">4 sep</a>'
               '<a href="oct/20181002.html">2 oct</a>'
               '<a href="../../../../65/index.html">LXV</a></html>').encode()
        dtop = '<html><a href="64/index.html">LXIV</a></html>'.encode()
        dper = ('<html><a href="01L64A1P001.html">Año I, 4 de septiembre de 2018</a>'
                '<a href="01L64A1P009.html">Año I, 9 de octubre de 2018</a></html>').encode()
        client = Client({est: top, base + "Estenografia/64/index.html": leg,
                         base + "Estenografia/64/1er/1P/Ord/index.html": per,
                         dd: dtop, base + "DDebates/64/index.html": dper})
        conn = store()
        run = make_run(conn, client)
        state = {}
        got = mc.lxiv_documents(run, state)
        self.assertEqual(got, {
            base + "Estenografia/64/1er/1P/Ord/sep/20180904.html": "2018-09-04",
            base + "Estenografia/64/1er/1P/Ord/oct/20181002.html": "2018-10-02",
            base + "DDebates/64/01L64A1P009.html": "2018-10-09"})
        self.assertNotIn(base + "Estenografia/65/index.html", client.asked)
        self.assertNotIn(base + "Estenografia/LXIII/index.html", client.asked)
        client.asked.clear()
        self.assertEqual(mc.lxiv_documents(run, state), got)
        self.assertEqual(client.asked, [])

    def test_older_legislatures_walked_one_a_run(self):
        # 13 December 2026: the LXIII, LXII and LXI from the same indexes, one walked a run.
        est, dd = mc.LXIV_INDEXES
        base = "https://cronica.diputados.gob.mx/"
        top = ('<html><a href="64/index.html">LXIV</a><a href="LXIII/index.html">LXIII</a>'
               '<a href="LXII/index.html">LXII</a></html>').encode()
        leg = '<html><a href="sep/20150908.html">8 sep</a><a href="sep/20190908.html">x</a></html>'.encode()
        dtop = '<html><a href="63/index.html">LXIII</a></html>'.encode()
        dleg = '<html><a href="01L63A1P002.html">Año I, 8 de septiembre de 2015</a></html>'.encode()
        client = Client({est: top, base + "Estenografia/LXIII/index.html": leg,
                         dd: dtop, base + "DDebates/63/index.html": dleg})
        run = make_run(store(), client)
        state = {}
        got = mc.older_documents(run, state)
        self.assertEqual(got, {base + "Estenografia/LXIII/sep/20150908.html": "2015-09-08"})
        self.assertNotIn(base + "Estenografia/LXII/index.html", client.asked)
        self.assertEqual(state["docs_63"], got)
        # Next run: the LXIII remembered, the LXII walked (nothing found: a gap, tried again).
        client.asked.clear()
        self.assertEqual(mc.older_documents(run, state), got)
        self.assertIn(base + "Estenografia/LXII/index.html", client.asked)
        self.assertEqual(state["tries_62"], 1)

    def test_a_long_page_with_no_turn_is_a_gap(self):
        conn = store()
        client = Client({mc.CRONICA: page("home"), INDEX: page("index"),
                         DOC: ("<html>" + "<p>texto</p>" * 3000 + "</html>").encode(), DOC2: b""})
        run = make_run(conn, client)
        mc.collect(run, {})
        self.assertGreaterEqual(run.gaps, 1)
        st = conn.execute("SELECT status FROM mx_record_reads WHERE doc_id LIKE '%20261028%'").fetchone()
        self.assertEqual(st[0], "partial")

    def test_unrecognised_home_is_a_gap(self):
        conn = store()
        run = make_run(conn, Client({mc.CRONICA: b"<html><body>nada</body></html>"}))
        self.assertEqual(mc.find_documents(run, {}), {})
        self.assertEqual(run.gaps, 1)


class Samples(unittest.TestCase):
    def test_frames_bundle_and_api_robots_first_bounded_declarations_stripped(self):
        decl = "https://api.diputados.gob.mx/api/Declaraciones/Listar"
        amistad = "https://api.diputados.gob.mx/api/GruposAmistad/Listar"
        client = Client({mc.CRONICA: page("shell"), mc.CRONICA + "indice.html": page("indice"),
                         mc.CRONICA + "hoy.html": b"<html></html>", INDEX: page("index"),
                         DOC: page("doc"), DOC2: page("doc"),
                         mc.WEB: Bundle.SHELL.encode(),
                         "https://web.diputados.gob.mx/main.88fd5562960cf0e75e83.js": Bundle.JS.encode(),
                         decl: '[{"nombre":"Dip. Uno","conyuge":"Fulana","url":"/d/1.pdf"}]'.encode()},
                        refuse={amistad})
        out = tempfile.mkdtemp()
        index = mc.fetch_samples(out, client, mock.Mock(exhausted=lambda: False), log=lambda *a: None)
        self.assertLessEqual(len(client.asked), mc.SAMPLE_MAX)
        self.assertIn(mc.CRONICA + "indice.html", client.asked)
        self.assertIn(DOC, client.asked)
        self.assertNotIn(amistad, client.asked)
        self.assertEqual([r["url"] for r in index if r["status"] == "robots.txt refuses"], [amistad])
        rec = [r for r in index if r["url"] == decl][0]
        with open(os.path.join(out, rec["file"]), encoding="utf-8") as fh:
            kept = fh.read()
        self.assertNotIn("Fulana", kept)
        self.assertIn("conyuge", kept)              # the field NAMES only, for the reader's design
        self.assertTrue(os.path.exists(os.path.join(out, "api-candidates.json")))
        # The GraphQL endpoint: robots.txt asked, the endpoint never requested.
        self.assertTrue(any(r["slug"] == "graphql-robots" for r in index))
        # The GraphQL endpoint answered 403 (30 October 2026): never queried.
        self.assertNotIn("https://micrositios.diputados.gob.mx:4001/graphql", client.asked)
        self.assertTrue(os.path.exists(os.path.join(out, "index.json")))


class Shards(unittest.TestCase):
    """The speeches backfill side by side (7 December 2026): every sitting
    falls in exactly one shard."""

    def test_every_sitting_in_exactly_one_shard(self):
        urls = ["https://cronica.diputados.gob.mx/Ve{0:02d}oct2022.html".format(d) for d in range(1, 29)]
        for u in urls:
            self.assertEqual(sum(mc.in_shard(u, (k, 4)) for k in range(4)), 1)
            self.assertTrue(mc.in_shard(u, None))
        self.assertGreater(len({k for u in urls for k in range(4) if mc.in_shard(u, (k, 4))}), 1)


if __name__ == "__main__":
    unittest.main()


class FillPartiesTests(unittest.TestCase):
    def test_speeches_with_no_party_take_their_members(self):
        # 16 December 2026: 243 stored speeches had no party.
        conn = sqlite3.connect(":memory:")
        conn.executescript(
            "CREATE TABLE mx_speeches (speech_id TEXT, date TEXT, chamber TEXT, speaker TEXT, party TEXT, "
            "person_id TEXT);"
            "CREATE TABLE mx_members (member_key TEXT, legislature INT, name TEXT, party TEXT);"
            "CREATE TABLE mx_votes (division_key TEXT, member_key TEXT, position TEXT, party TEXT);"
            "CREATE TABLE mx_divisions (division_key TEXT, legislature INT);")
        conn.executemany("INSERT INTO mx_members VALUES (?,?,?,?)", [
            ("m1", 62, "Huerta Ladrón de Guevara Manuel R.", "PT"),
            ("m2", 61, "Muñoz Ledo y Lazo de la Vega Porfirio Alejandro", "PT"),
            ("m3", 61, "Muñoz Ledo y Lazo de la Vega Porfirio A.", "PT"),
            ("m4", 64, "Barrera Badillo Rocío", None),
            ("m5", 64, "Huerta Martínez Manuel", "PT"),
            ("m6", 64, "Huerta Martínez Mario", "PAN")])
        conn.execute("INSERT INTO mx_divisions VALUES ('d1', 64)")
        conn.execute("INSERT INTO mx_votes VALUES ('d1', 'm4', 'favor', 'MORENA')")
        cd = "Cámara de Diputados"
        conn.executemany("INSERT INTO mx_speeches VALUES (?,?,?,?,?,?)", [
            ("s1", "2012-12-04", cd, "Manuel Rafael Huerta Ladrón de Guevara", None, None),
            ("s2", "2009-09-22", cd, "Porfirio Muñoz Ledo", None, None),
            ("s3", "2019-02-07", cd, "Rocío Barrera Badillo", None, None),
            ("s4", "2019-02-07", cd, "Huerta Martínez", None, None)])
        self.assertEqual(mc.fill_parties(conn), 3)
        self.assertEqual(dict(conn.execute("SELECT speech_id, party FROM mx_speeches")),
                         {"s1": "PT", "s2": "PT", "s3": "MORENA", "s4": None})


class FillPartiesTypoTests(unittest.TestCase):
    def test_one_letter_typos_and_senators(self):
        # 18 December 2026: "Arturo Zarmora Jiménez", and senators in the Comisión Permanente.
        conn = sqlite3.connect(":memory:")
        conn.executescript(
            "CREATE TABLE mx_speeches (speech_id TEXT, date TEXT, chamber TEXT, speaker TEXT, party TEXT, "
            "person_id TEXT);"
            "CREATE TABLE mx_members (member_key TEXT, legislature INT, name TEXT, party TEXT);"
            "CREATE TABLE mx_sen_members (member_key TEXT, legislature INT, name TEXT, party TEXT);"
            "CREATE TABLE mx_votes (division_key TEXT, member_key TEXT, position TEXT, party TEXT);"
            "CREATE TABLE mx_divisions (division_key TEXT, legislature INT);")
        conn.execute("INSERT INTO mx_members VALUES ('m1', 61, 'Zamora Jiménez Arturo', 'PRI')")
        conn.execute("INSERT INTO mx_sen_members VALUES ('s1', 63, 'Carmen Victoria Campa Almaral', 'PNA')")
        cd = "Cámara de Diputados"
        conn.executemany("INSERT INTO mx_speeches VALUES (?,?,?,?,?,?)", [
            ("a", "2009-11-10", cd, "Arturo Zarmora Jiménez", None, None),
            ("b", "2016-02-23", cd, "Carmen Victoria Campa Almaral", None, None),
            ("c", "2016-02-23", cd, "Carmen Victoria Campo Almeral", None, None)])
        self.assertEqual(mc.fill_parties(conn), 2)
        self.assertEqual(dict(conn.execute("SELECT speech_id, party FROM mx_speeches")),
                         {"a": "PRI", "b": "PNA", "c": None})
        self.assertTrue(mc._one_off("zarmora", "zamora"))
        self.assertFalse(mc._one_off("garcia", "garza"))


class FillPartiesSurnameTests(unittest.TestCase):
    def test_misprinted_given_names_match_on_surnames(self):
        # 18 December 2026: "María Luis Sánchez Meza", "Gloria Rincón Chanona" (Sonia: no).
        conn = sqlite3.connect(":memory:")
        conn.executescript(
            "CREATE TABLE mx_speeches (speech_id TEXT, date TEXT, chamber TEXT, speaker TEXT, party TEXT, "
            "person_id TEXT);"
            "CREATE TABLE mx_members (member_key TEXT, legislature INT, name TEXT, party TEXT);"
            "CREATE TABLE mx_sen_members (member_key TEXT, legislature INT, name TEXT, party TEXT);"
            "CREATE TABLE mx_votes (division_key TEXT, member_key TEXT, position TEXT, party TEXT);"
            "CREATE TABLE mx_divisions (division_key TEXT, legislature INT);")
        conn.executemany("INSERT INTO mx_members VALUES (?,?,?,?)", [
            ("m1", 63, "Sánchez Meza María Luisa", "PAN"),
            ("m2", 62, "Rincón Chanona Sonia", "PRI"),
            ("m3", 63, "Pérez López Juan", "PRI"),
            ("m4", 63, "Pérez López Juana", "PAN")])
        cd = "Cámara de Diputados"
        conn.executemany("INSERT INTO mx_speeches VALUES (?,?,?,?,?,?)", [
            ("s1", "2017-09-28", cd, "María Luis Sánchez Meza", None, None),
            ("s2", "2013-04-03", cd, "Gloria Rincón Chanona", None, None),
            ("s3", "2017-09-28", cd, "Juanito Pérez López", None, None)])
        self.assertEqual(mc.fill_parties(conn), 1)
        self.assertEqual(dict(conn.execute("SELECT speech_id, party FROM mx_speeches")),
                         {"s1": "PAN", "s2": None, "s3": None})


def test_surnames_only_unique_in_the_legislature():
    assert mc._by_surnames("Vázquez González Pedro", "Vázquez González")
    assert not mc._by_surnames("Vázquez González Pedro", "Vázquez López")
