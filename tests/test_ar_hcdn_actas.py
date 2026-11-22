"""The Diputados actas probe and reader (tools/ar_hcdn_actas.py, 21 October
2026). No network, and NOTHING FROM www.hcdn.gob.ar: AR4 keeps that host away
from Claude sessions, so every page under tests/fixtures/ar/hcdn/ is
hand-written from the repo's notes (see its README). The reader is
unmeasured until the first scheduled run on the Mac Mini."""

import importlib.util
import json
import os
import sqlite3
import sys
import tempfile
import unittest
import urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from src import db  # noqa: E402
from src.http import FetchError  # noqa: E402
from robots_fakes import guarded  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "ar", "hcdn")
TODAY = "2026-10-24"
WWW = "https://www.hcdn.gob.ar/"
LISTING = "https://www.hcdn.gob.ar/secparl/dgral_info_parlamentaria/actas_votacion/index.html"
ACTA_HTML = "https://www.hcdn.gob.ar/secparl/dgral_info_parlamentaria/actas_votacion/acta/5801"
ACTA_PDF = ("https://www.hcdn.gob.ar/secparl/dgral_info_parlamentaria/actas_votacion/archivos/"
            "144OT08_12_R05.pdf")
ACTA_CSV = ("https://www.hcdn.gob.ar/secparl/dgral_info_parlamentaria/actas_votacion/archivos/"
            "acta_5790.csv")
ROBOTS_OK = "User-agent: ClaudeBot\nDisallow: /\n\nUser-agent: *\nAllow: /\n"


def _load():
    spec = importlib.util.spec_from_file_location(
        "ar_hcdn_actas", os.path.join(ROOT, "tools", "ar_hcdn_actas.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


hca = _load()
arr = hca._rollcalls()


def fx(name, mode="r"):
    with open(os.path.join(FIX, name), mode, **({} if "b" in mode else {"encoding": "utf-8"})) as fh:
        return fh.read()


PDF_TEXT = fx("acta_pdf_text.txt")
CSV = ("Diputado;Bloque;Distrito;Voto\nACOSTA, Carlos;UCR;CORDOBA;AFIRMATIVO\n"
       "ROMERO, Lucía;PRO;SALTA;NEGATIVO\n").encode("utf-8")


def store(roster=True):
    conn = db.init_db(sqlite3.connect(":memory:"))
    if roster:
        for line in fx("roster.tsv").splitlines():
            key, name = line.split("\t")
            conn.execute("INSERT INTO ar_members (member_key, chamber, name, current) VALUES (?,?,?,1)",
                         ("dip/" + key, "diputados", name))
    conn.commit()
    return conn


class Pages:
    """Serves bytes by exact URL; `fail` maps a URL to the exception it raises."""

    def __init__(self, pages, fail=None):
        self.pages = pages
        self.fail = fail or {}
        self.asked = []
        self.user_agent = "test"

    def get_bytes(self, url, feed, slug, **kw):
        self.asked.append(url)
        if url in self.fail:
            raise self.fail[url]
        if url not in self.pages:
            raise FetchError(url, feed, slug, 1, urllib.error.HTTPError(url, 404, "nf", {}, None))
        body = self.pages[url]
        return body if isinstance(body, bytes) else body.encode("utf-8")


def full_site(**over):
    pages = {WWW: fx("home.html"), LISTING: fx("listing.html"), ACTA_HTML: fx("acta_5801.html"),
             ACTA_PDF: b"%PDF-1.4 hand-made stand-in", ACTA_CSV: CSV}
    pages.update(over)
    return pages


def run(pages, robots=ROBOTS_OK, conn=None, state=None, fail=None, listing_url=None, **kw):
    inner = Pages(pages, fail)
    client, serving = guarded(inner, {"www.hcdn.gob.ar": robots}, hca.FEED)
    conn = conn if conn is not None else store()
    logs = []
    tax = arr.load_terms()
    probe = hca.Probe(conn, client, TODAY, state=state or {}, log=logs.append, tax=tax,
                      wl=arr.empty_watchlist(), **kw)
    result = probe.run(listing_url)
    return result, inner, serving, conn, logs, probe


class PdfStandIn(unittest.TestCase):
    """pypdf is not asked to read a real PDF here: the stand-in returns the
    text a pypdf extract of a Votación Nominal is expected to give."""

    def setUp(self):
        self._orig = hca._pdf_text
        hca._pdf_text = lambda data: PDF_TEXT

    def tearDown(self):
        hca._pdf_text = self._orig


class ListingDiscoveryTests(unittest.TestCase):
    def test_the_actas_link_is_preferred_and_documents_are_not_candidates(self):
        cands = hca.find_listing_links(fx("home.html"))
        self.assertEqual(cands[0]["url"], LISTING)
        self.assertIn("https://votaciones.hcdn.gob.ar/", [c["url"] for c in cands])
        self.assertFalse(any(c["url"].endswith(".pdf") for c in cands))
        self.assertFalse(any("youtube" in c["url"] for c in cands))
        self.assertEqual(hca.choose_listing(cands), (LISTING, None))

    def test_a_link_only_to_votaciones_is_recorded_not_followed(self):
        url, vot = hca.choose_listing(hca.find_listing_links(fx("home_votaciones_only.html")))
        self.assertIsNone(url)
        self.assertEqual(vot, "https://votaciones.hcdn.gob.ar/")

    def test_no_link(self):
        self.assertEqual(hca.find_listing_links(fx("home_no_link.html")), [])


class ListingParseTests(unittest.TestCase):
    def test_counts_dates_formats_and_hosts(self):
        docs = hca.parse_listing(fx("listing.html"), LISTING)
        self.assertEqual(len(docs), 4)
        s = hca.listing_summary(docs)
        self.assertEqual(s["newest_date"], "2026-10-15")
        self.assertEqual(s["formats"], {"html": 2, "pdf": 1, "csv": 1})
        self.assertEqual(s["doc_hosts"], {"www.hcdn.gob.ar": 3, "votaciones.hcdn.gob.ar": 1})
        self.assertEqual(docs[-1]["date"], "2026-09-24")          # newest first
        self.assertNotIn("index.html", " ".join(d["url"] for d in docs))   # 'Volver' is no acta

    def test_spanish_long_dates(self):
        docs = hca.parse_listing(fx("listing_votaciones_only.html"), LISTING)
        self.assertEqual([d["date"] for d in docs], ["2026-10-21", "2026-10-15"])

    def test_a_bot_page_raises(self):
        with self.assertRaises(ValueError):
            hca.parse_listing(fx("bot.html"), LISTING)

    def test_a_script_shell_is_recognised(self):
        self.assertTrue(hca.looks_like_script_shell(fx("listing_script.html")))
        self.assertFalse(hca.looks_like_script_shell(fx("listing.html")))


class ActaParseTests(PdfStandIn):
    def test_html_acta_member_by_member(self):
        conn = store()
        lines = hca.document_lines(fx("acta_5801.html", "rb"), "html")
        pos, dropped = hca.parse_positions(lines, hca.roster_index(conn))
        self.assertEqual((len(pos), dropped), (120, []))
        first = pos[0]
        self.assertEqual(first["member_key"], "dip/1001")
        self.assertEqual((first["bloc"], first["province"], first["position"]),
                         ("UCR", "CORDOBA", "NEGATIVO"))
        h = hca.parse_header(lines)
        self.assertEqual((h["date"], h["time"], h["number"], h["result"]),
                         ("2026-10-15", "21:47", 5, "AFIRMATIVO"))
        self.assertEqual(h["exp_keys"], ["dip/5342-D-2026"])
        self.assertEqual(h["majority"], "MAS DE LA MITAD DE LOS PRESENTES")

    def test_pdf_text_districts_of_several_words(self):
        conn = store()
        lines = hca.document_lines(b"%PDF", "pdf")
        pos, dropped = hca.parse_positions(lines, hca.roster_index(conn))
        self.assertEqual((len(pos), dropped), (120, []))
        multi = [p for p in pos if p["province"] in ("SANTIAGO DEL ESTERO", "TIERRA DEL FUEGO",
                                                     "CIUDAD AUTONOMA DE BUENOS AIRES")]
        self.assertTrue(multi)
        for p in multi:
            self.assertFalse((p["bloc"] or "").endswith(("SANTIAGO", "TIERRA", "CIUDAD AUTONOMA DE")))
        h = hca.parse_header(lines)
        self.assertEqual(h["exp_keys"], ["dip/10-PE-2026"])
        self.assertEqual(h["result"], "NEGATIVO")

    def test_unknown_and_shared_names_are_dropped_never_guessed(self):
        roster = {"ACOSTA, CARLOS": ["dip/1"], "SOSA, ANA": ["dip/2", "dip/3"]}
        lines = ["ACOSTA, Carlos | UCR | CORDOBA | AFIRMATIVO",
                 "SOSA, Ana | PRO | SALTA | NEGATIVO",
                 "NADIE, Nadie | PRO | SALTA | NEGATIVO",
                 "AFIRMATIVOS | 140"]
        pos, dropped = hca.parse_positions(lines, roster)
        self.assertEqual([p["member_key"] for p in pos], ["dip/1"])
        self.assertEqual(len(dropped), 2)

    def test_the_real_roster_spelling_still_matches(self):
        # As datos.hcdn.gob.ar serves the roster (measured 21 October 2026):
        # Ñ and Ü dropped ('IBAEZ', 'BRGGE'), a nickname in quotes.
        conn = db.init_db(sqlite3.connect(":memory:"))
        for key, name in (("HCDN1", "IBAEZ, MARIA CECILIA"), ("HCDN2", "BRGGE, JUAN FERNANDO"),
                          ("HCDN3", 'ALI, ERNESTO "PIPI"'), ("HCDN4", "MARTINEZ, ALVARO")):
            conn.execute("INSERT INTO ar_members (member_key, chamber, name, current) "
                         "VALUES (?,?,?,1)", ("dip/" + key, "diputados", name))
        lines = ["IBAÑEZ, María Cecilia | UxP | ENTRE RIOS | AFIRMATIVO",
                 "BRÜGGE, Juan Fernando | PU | CORDOBA | NEGATIVO",
                 "ALI, Ernesto | PSL | SAN LUIS | ABSTENCIÓN",
                 "MARTÍNEZ, Álvaro | LLA | MENDOZA | AFIRMATIVO",
                 "MUÑOZ, Nadie | PRO | SALTA | NEGATIVO"]
        pos, dropped = hca.parse_positions(lines, hca.roster_index(conn))
        self.assertEqual([p["member_key"] for p in pos],
                         ["dip/HCDN1", "dip/HCDN2", "dip/HCDN3", "dip/HCDN4"])
        self.assertEqual([p["province"] for p in pos[:2]], ["ENTRE RIOS", "CORDOBA"])
        self.assertEqual(len(dropped), 1)

    def test_acta_ids(self):
        self.assertEqual(hca.acta_id(ACTA_HTML), "5801")
        self.assertEqual(hca.acta_id("https://votaciones.hcdn.gob.ar/pdf/acta/5786"), "5786")
        self.assertEqual(hca.acta_id(ACTA_PDF), "144OT08_12_R05")

    def test_sniff(self):
        self.assertEqual(hca.sniff(b"%PDF-1.7"), "pdf")
        self.assertEqual(hca.sniff(b"  <!DOCTYPE html>"), "html")
        self.assertEqual(hca.sniff(CSV), "csv")


class RunTests(PdfStandIn):
    def test_reader_live_three_documents_at_most(self):
        r, inner, serving, conn, logs, probe = run(full_site())
        self.assertEqual(r["verdict"], "reader-live")
        self.assertEqual(inner.asked, [WWW, LISTING, ACTA_HTML, ACTA_PDF, ACTA_CSV])
        self.assertEqual(r["requests"], 5)
        self.assertEqual(r["divisions_stored"], 2)
        self.assertEqual(r["positions_stored"], 240)
        rows = conn.execute("SELECT division_key, chamber, date, result, ayes + noes + abstentions + "
                            "absent, source_url FROM ar_divisions ORDER BY 1").fetchall()
        self.assertEqual([x[0] for x in rows], ["dip-acta-144OT08_12_R05", "dip-acta-5801"])
        self.assertTrue(all(x[1] == "diputados" for x in rows))
        self.assertEqual(rows[1][2:4], ("2026-10-15", "AFIRMATIVO"))
        self.assertEqual(rows[1][4], 120)
        bloc = conn.execute("SELECT bloc, province FROM ar_votes WHERE division_key='dip-acta-5801' "
                            "AND member_key='dip/1001'").fetchone()
        self.assertEqual(bloc, ("UCR", "CORDOBA"))
        self.assertEqual(probe.gaps, [])
        self.assertTrue(any("VERDICT reader-live" in ln for ln in logs))
        self.assertEqual(serving.robots_asked, ["www.hcdn.gob.ar"])     # once a run
        # Nothing ever goes to votaciones.hcdn.gob.ar from this step.
        self.assertFalse(any("votaciones" in u for u in inner.asked))

    def test_crawl_delay_is_respected(self):
        robots = "User-agent: *\nCrawl-delay: 25\nAllow: /\n"
        r, inner, serving, *_ = run(full_site(), robots=robots)
        self.assertGreaterEqual(serving.host_throttles.get("www.hcdn.gob.ar", 0), 25)
        self.assertEqual(r["robots"]["www.hcdn.gob.ar"]["crawl_delay"], 25)

    def test_robots_refusal_asks_nothing(self):
        r, inner, _s, conn, logs, probe = run(full_site(), robots="User-agent: *\nDisallow: /\n")
        self.assertEqual(inner.asked, [])
        self.assertEqual(r["verdict"], "blocked")
        self.assertEqual(len(probe.gaps), 1)
        self.assertEqual(conn.execute("SELECT feed FROM gaps").fetchall(), [(hca.FEED,)])

    def test_unreachable_robots_is_a_refusal(self):
        r, inner, *_ = run(full_site(), robots=503)
        self.assertEqual(inner.asked, [])
        self.assertEqual(r["verdict"], "blocked")

    def test_a_refused_listing_stops_the_step_without_retry(self):
        fail = {LISTING: FetchError(LISTING, "f", "s", 1,
                                    urllib.error.HTTPError(LISTING, 403, "Forbidden", {}, None))}
        r, inner, _s, _c, logs, probe = run(full_site(), fail=fail)
        self.assertEqual(inner.asked, [WWW, LISTING])
        self.assertEqual(r["verdict"], "blocked")
        self.assertIn("HTTP 403", probe.gaps[0])
        self.assertTrue(any("[gap]" in ln for ln in logs))

    def test_a_timeout_is_a_gap(self):
        fail = {LISTING: FetchError(LISTING, "f", "s", 1, TimeoutError("timed out"))}
        r, inner, _s, _c, _l, probe = run(full_site(), fail=fail)
        self.assertEqual(inner.asked, [WWW, LISTING])
        self.assertIn("timeout", probe.gaps[0])

    def test_a_bot_page_is_never_answered(self):
        r, inner, _s, _c, _l, probe = run(full_site(**{LISTING: fx("bot.html")}))
        self.assertEqual(inner.asked, [WWW, LISTING])
        self.assertEqual(r["verdict"], "blocked")
        self.assertIn("bot-check", probe.gaps[0])

    def test_a_failed_document_stops_the_rest(self):
        fail = {ACTA_HTML: FetchError(ACTA_HTML, "f", "s", 1, ConnectionResetError("reset"))}
        r, inner, *_ = run(full_site(), fail=fail)
        self.assertEqual(inner.asked, [WWW, LISTING, ACTA_HTML])
        self.assertEqual(r["divisions_stored"], 0)

    def test_listing_on_votaciones_asks_no_document(self):
        r, inner, *_ = run(full_site(**{LISTING: fx("listing_votaciones_only.html")}))
        self.assertEqual(inner.asked, [WWW, LISTING])
        self.assertEqual(r["verdict"], "actas-on-votaciones")
        self.assertEqual(r["actas_listed"], 2)
        self.assertEqual(r["newest_date"], "2026-10-21")

    def test_home_linking_only_to_votaciones(self):
        r, inner, *_ = run(full_site(**{WWW: fx("home_votaciones_only.html")}))
        self.assertEqual(inner.asked, [WWW])
        self.assertEqual(r["verdict"], "actas-on-votaciones")

    def test_no_link_and_404(self):
        r, inner, *_ = run(full_site(**{WWW: fx("home_no_link.html")}))
        # the sessions page is the second hop (13 November 2026); a 404 there stops it
        self.assertEqual((inner.asked, r["verdict"]), ([WWW, hca.SESIONES], "not-found"))
        pages = full_site()
        del pages[LISTING]
        r, inner, *_ = run(pages)
        self.assertEqual(r["verdict"], "not-found")

    def test_the_sessions_page_names_the_listing(self):
        sessions = ('<html><body><a href="/sesiones/versiones/">Versiones taquigr&aacute;ficas</a>'
                    '<a href="{0}">Actas de votaci&oacute;n</a></body></html>').format(LISTING)
        r, inner, *_ = run(full_site(**{WWW: fx("home_no_link.html"), hca.SESIONES: sessions}))
        self.assertEqual(inner.asked[:3], [WWW, hca.SESIONES, LISTING])
        self.assertEqual(r["listing_url"], LISTING)
        self.assertEqual(len(r["sesiones_links"]), 2)

    def test_the_tramite_parlamentario_is_measured(self):
        tp = hca.WWW + "secparl/dsecretaria/s_t_parlamentario/tp.html?periodo=144&numero=135"
        home = ('<html><body><a href="/secparl/dsecretaria/s_t_parlamentario/tp.html?periodo=144'
                '&amp;numero=135">Trámite Parlamentario</a></body></html>')
        bulletin = "<p>Expediente 5346-D-2026 ...</p><p>7001-D-2026 y 12-PE-2026</p>"
        r, inner, *_ = run({hca.WWW: home, tp: bulletin})
        self.assertIn(tp, inner.asked)
        # it names bills the store lacks, so the bulletin before it is asked too
        self.assertEqual(inner.asked[-1], tp.replace("numero=135", "numero=134"))
        self.assertEqual(r["tramite"]["expedientes"], 3)
        self.assertEqual(r["tramite"]["numero"], "135")
        self.assertIn("dip/7001-D-2026", r["tramite"]["sample"])

    def test_the_bulletins_fill_the_register(self):
        tp = hca.WWW + "secparl/dsecretaria/s_t_parlamentario/tp.html?periodo=144&numero=135"
        home = ('<html><body><a href="/secparl/dsecretaria/s_t_parlamentario/tp.html?periodo=144'
                '&amp;numero=135">Trámite Parlamentario</a></body></html>')
        b135 = ("<h1>Trámite Parlamentario N° 135</h1><p>Buenos Aires, 4 de noviembre de 2026</p>"
                "<p>5346-D-2026 - PROYECTO DE LEY - AUTOR: Pérez, Juan - Derogación de la ley "
                "27.610 de interrupción voluntaria del embarazo y protección del aborto.</p>"
                "<p>5347-D-2026 - PROYECTO DE RESOLUCIÓN - AUTOR: Gómez, Ana - Pedido de informes "
                "sobre rutas nacionales en Salta.</p><p>88-S-2026 - en revisión</p>")
        b134 = "<p>Buenos Aires, 3 de noviembre de 2026</p><p>5300-D-2026 - PROYECTO DE LEY - Rutas.</p>"
        conn = store()
        conn.execute("INSERT INTO ar_bills (exp_key, chamber) VALUES ('dip/5300-D-2026', 'diputados')")
        tp134 = tp.replace("numero=135", "numero=134")
        r, inner, _s, conn, *_ = run({hca.WWW: home, tp: b135, tp134: b134}, conn=conn)
        rows = {k: (t, ty, pub, publ, au, areas) for k, t, ty, pub, publ, au, areas in conn.execute(
            "SELECT exp_key, title, tipo, published, publication, author, areas FROM ar_bills")}
        self.assertEqual(rows["dip/5346-D-2026"][1:5],
                         ("LEY", "2026-11-04", "HCDN144TP135", "Pérez, Juan"))
        self.assertIn("interrupción voluntaria", rows["dip/5346-D-2026"][0])
        self.assertNotEqual(rows["dip/5346-D-2026"][5], "[]")
        self.assertEqual(rows["dip/5347-D-2026"][1], "RESOLUCION")
        self.assertNotIn("sen/88-S-2026", rows)
        self.assertNotIn("dip/88-S-2026", rows)
        self.assertEqual(r["tramite"]["bills_stored"], 2)
        self.assertEqual(inner.asked[-1], tp134)     # 134 named nothing new: the walk stops

    def test_tramite_entries_cut_at_each_number(self):
        got = {e["exp_key"]: e for e in hca.tramite_entries(
            "<p>12-PE-2026 PROYECTO DE LEY Presupuesto 2027 de la Administración Nacional</p>"
            "<p>13-CD-2026 comunicación</p>")}
        self.assertEqual(sorted(got), ["dip/12-PE-2026"])
        self.assertEqual(got["dip/12-PE-2026"]["tipo"], "LEY")
        self.assertTrue(got["dip/12-PE-2026"]["title"].startswith("Presupuesto 2027"))

    def test_a_script_listing_is_unparsed(self):
        r, inner, *_ = run(full_site(**{LISTING: fx("listing_script.html")}))
        self.assertEqual((r["verdict"], r["listing_status"]), ("listing-unparsed", "script page"))
        self.assertEqual(inner.asked, [WWW, LISTING])

    def test_totals_only_actas_mean_no_member_votes(self):
        pages = full_site(**{ACTA_HTML: fx("acta_summary.html"),
                             ACTA_PDF: fx("acta_summary.html"), ACTA_CSV: fx("acta_summary.html")})
        r, _i, _s, conn, *_ = run(pages)
        self.assertEqual(r["verdict"], "no-member-votes")
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM ar_divisions").fetchone()[0], 0)

    def test_without_the_roster_nothing_is_stored(self):
        r, _i, _s, conn, *_ = run(full_site(), conn=store(roster=False))
        self.assertEqual(r["verdict"], "reader-possible")
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM ar_votes").fetchone()[0], 0)

    def test_probe_only_never_stores(self):
        r, _i, _s, conn, *_ = run(full_site(), parse=False)
        self.assertEqual(r["verdict"], "reader-possible")
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM ar_divisions").fetchone()[0], 0)

    def test_a_remembered_listing_is_one_page_request(self):
        state = {"latest": {"listing_url": LISTING, "date": "2026-10-17"}}
        r, inner, *_ = run(full_site(), state=state, max_docs=1)
        self.assertEqual(inner.asked, [LISTING, ACTA_HTML])
        self.assertTrue(r["listing_source"].startswith("remembered"))

    def test_dropped_names_are_a_gap(self):
        conn = store()
        conn.execute("DELETE FROM ar_members WHERE member_key='dip/1001'")
        r, _i, _s, conn, _l, probe = run(full_site(), conn=conn, max_docs=1)
        self.assertEqual(r["divisions_stored"], 1)
        self.assertEqual(len(probe.gaps), 1)
        self.assertIn("dropped", probe.gaps[0])

    def test_the_budget_stops_before_asking(self):
        class Spent:
            def exhausted(self):
                return True
        r, inner, _s, _c, _l, probe = run(full_site(), budget=Spent())
        self.assertEqual(inner.asked, [])
        self.assertIn("time budget", probe.gaps[0])


class StateFileTests(PdfStandIn):
    def test_latest_and_history(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "probe.json")
            r1 = run(full_site(**{WWW: fx("home_votaciones_only.html")}))[0]
            hca.save_state(path, {}, r1)
            state = hca.load_state(path)
            self.assertEqual(state["latest"]["verdict"], "actas-on-votaciones")
            r2 = run(full_site(), state=state)[0]
            hca.save_state(path, state, r2)
            state = json.load(open(path, encoding="utf-8"))
            self.assertEqual([h["verdict"] for h in state["history"]],
                             ["reader-live", "actas-on-votaciones"])
            self.assertEqual(state["latest"]["listing_url"], LISTING)
            self.assertIn("never a Claude session", state["about"])


class Ar4Tests(unittest.TestCase):
    def test_not_run_on_github(self):
        old = os.environ.get("GITHUB_ACTIONS")
        os.environ["GITHUB_ACTIONS"] = "true"
        try:
            self.assertEqual(hca.main(["--db", ":memory:"]), 0)
        finally:
            if old is None:
                del os.environ["GITHUB_ACTIONS"]
            else:
                os.environ["GITHUB_ACTIONS"] = old

    def test_the_client_is_guarded_honest_and_gentle(self):
        from src.robots_guard import GuardedClient
        with tempfile.TemporaryDirectory() as d:
            c = hca.make_client(d)
        self.assertIsInstance(c, GuardedClient)
        self.assertTrue(c.user_agent.startswith("CitizenGO-ParlMonitor/1.0"))
        self.assertEqual(c.max_retries, 0)
        self.assertGreaterEqual(c.host_throttle("www.hcdn.gob.ar"), 10)
        self.assertNotIn("www.hcdn.gob.ar", "".join(__import__("src.robots_guard", fromlist=["x"])
                                                    .DOCUMENTED_APIS))

    def test_the_weekly_runs_it_on_the_mini_only(self):
        job = open(os.path.join(ROOT, "jobs", "ar-weekly.sh"), encoding="utf-8").read()
        self.assertIn("python3 tools/ar_hcdn_actas.py", job)
        # The Mini's own step (the last one in the script) stays off GitHub's
        # backup run; GitHub reads the host only as the half, behind
        # AR_HCDN_HALF (AR4 as changed by Chris, 22 November 2026).
        mini = job.rsplit("python3 tools/ar_hcdn_actas.py", 1)[0].rsplit("\nif ", 1)[1]
        self.assertIn('"${GITHUB_ACTIONS:-}" != "true"', mini)
        half = job.split("python3 tools/ar_hcdn_actas.py", 1)[0].rsplit("\n  if ", 1)[1]
        self.assertIn('"${AR_HCDN_HALF:-}" = "true"', half)
        flow = open(os.path.join(ROOT, ".github", "workflows", "ar-weekly.yml"), encoding="utf-8").read()
        self.assertIn("bash jobs/ar-weekly.sh", flow)


if __name__ == "__main__":
    unittest.main()
