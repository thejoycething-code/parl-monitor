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
        self.assertIn(mc.CRONICA + "indice.html", state["indexes"])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM mx_speeches").fetchone()[0], 2)


class Bundle(unittest.TestCase):
    SHELL = ('<html><head><base href="/"></head><body><app-root></app-root>'
             '<script src="runtime.92eb11a899ba9949a313.js"></script>'
             '<script src="main.88fd5562960cf0e75e83.js" type="module"></script></body></html>')
    JS = ('var e={production:!0,apiUrl:"https://api.diputados.gob.mx/api",x:"https://web.diputados.gob.mx/assets/a.png"};'
          'this.http.get(this.url+"/Comisiones/ListarComisiones");'
          'this.http.get("https://api.diputados.gob.mx/api/Comisiones/IntegrantesComision?id="+t);'
          'this.http.get("https://api.diputados.gob.mx/api/GruposAmistad/Listar");'
          'this.http.get("https://api.diputados.gob.mx/api/Declaraciones/Listar");'
          'f("api/Reuniones/Convocatorias");')

    def test_bundle_named_by_the_shell(self):
        self.assertEqual(mc.bundle_url(self.SHELL), "https://web.diputados.gob.mx/main.88fd5562960cf0e75e83.js")

    def test_api_urls_one_per_topic_no_templates(self):
        got = dict(mc.api_samples(mc.api_candidates(self.JS)))
        self.assertEqual(got["api-amistad"], "https://api.diputados.gob.mx/api/GruposAmistad/Listar")
        self.assertEqual(got["declaraciones-api"], "https://api.diputados.gob.mx/api/Declaraciones/Listar")
        self.assertEqual(got["api-committee-agenda"], "https://api.diputados.gob.mx/api/Reuniones/Convocatorias")
        self.assertFalse(any(u.endswith("=") for u in got.values()))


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
        # The August sitting is before the window: never asked.
        self.assertNotIn("https://cronica.diputados.gob.mx/Estenografia/LXVI/2026/ago/20260820.html",
                         client.asked)
        self.assertIn(INDEX, state["indexes"])
        # Next run: the home page is not asked again, read sittings are not re-read.
        client2 = Client({INDEX: page("index"), DOC: page("doc"), DOC2: b"<html></html>"})
        mc.collect(make_run(conn, client2), state)
        self.assertNotIn(mc.CRONICA, client2.asked)
        self.assertNotIn(DOC, client2.asked)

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
        self.assertTrue(os.path.exists(os.path.join(out, "index.json")))


if __name__ == "__main__":
    unittest.main()
