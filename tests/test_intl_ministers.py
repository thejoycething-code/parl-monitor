"""The Ministers pages of the EU and the European editions (29 October 2026):
src/intl_ministers.py (parse, store, read), tools/pull_intl_ministers.py (gaps
keep rows), src/intl_ministers_page.py through src/country_ministers_page.py,
on the sources' own answers as read from the Mac Mini on 29 October 2026
(tests/fixtures/intl_ministers/, trimmed to the parts read; no birth or family
line kept). No network."""

import datetime
import gzip
import json
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import country_ministers_page as cmp, country_site, db, intl_ministers as im  # noqa: E402
from src import intl_ministers_page as page  # noqa: E402
from src.http import FetchError  # noqa: E402
import pull_intl_ministers as pull  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "intl_ministers")
STAMP = "2026-10-29T11:00:00+00:00"
TODAY = datetime.date(2026, 10, 29)


def raw(name):
    with gzip.open(os.path.join(FIX, name + ".gz"), "rt", encoding="utf-8") as fh:
        return fh.read()


def quiet(*_a, **_k):
    pass


PT = "https://www.portugal.gov.pt/pt/gc25/area-de-governo/"
PAGES = {
    im.sparql_url(im.EU_SPARQL, im.EU_QUERY): "eu-college.json",
    im.sparql_url(im.IT_SPARQL, im.IT_QUERY): "it-governo.json",
    im.ES_URL: "es-moncloa.html",
    im.BOE_SUMARIO.format("20231121"): "boe-20231121.json",
    im.BOE_TXT.format("BOE-A-2023-23543"): "boe-A-2023-23543.html",
    im.PT_INDEX: "pt-composicao.html",
    im.PT_PM: "pt-primeiro-ministro.html",
    PT + "financas/ministro": "pt-ministro-financas.html",
    PT + "administracao-interna/ministro": "pt-ministro-administracao-interna.html",
    PT + "financas/secretarios-de-estado/assuntos-fiscais": "pt-se-assuntos-fiscais.html",
    im.NL_URL: "nl-bewindspersonen.html",
    "https://www.rijksoverheid.nl/regering/bewindspersonen/rob-jetten": "nl-jetten.html",
    "https://www.rijksoverheid.nl/regering/bewindspersonen/annet-bertram": "nl-bertram.html",
    im.BE_URL: "be-samenstelling.html",
    im.AT_URL: "at-bundesregierung.html",
    im.CH_URL: "ch-bundesrat.html",
    im.PL_URL: "pl-rada.html",
    im.HR_URL: "hr-vlada.html",
    im.HU_URL: "hu-kormanyzat.html",
    im.DE_URL: "de-bundeskabinett.html",
    "https://www.bundesregierung.de/breg-de/bundesregierung/bundeskabinett/lars-klingbeil-2342606": "de-klingbeil.html",
    "https://www.bundesregierung.de/breg-de/bundesregierung/bundeskabinett/boris-pistorius-2342862": "de-pistorius.html",
}


class Client:
    """Canned answers by URL; any other URL is a 404 (a BOE day with no issue,
    a profile not kept), `refuse` URLs a 403."""

    def __init__(self, refuse=(), swap=None):
        self.refuse, self.swap, self.asked = set(refuse), dict(swap or {}), []

    def get_text(self, url, feed, slug, **_kw):
        self.asked.append(url)
        if url in self.refuse:
            raise FetchError(url, feed, slug, 1, "HTTP Error 403: Forbidden")
        if url in self.swap:
            return self.swap[url]
        if url not in PAGES:
            raise FetchError(url, feed, slug, 1, "HTTP Error 404: Not Found")
        return raw(PAGES[url])

    def get_json(self, url, feed, slug, **kw):
        return json.loads(self.get_text(url, feed, slug, **kw))


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    im.ensure_schema(conn)
    return conn


class ParseTests(unittest.TestCase):
    def test_the_college(self):
        rows = im.parse_eu(json.loads(raw("eu-college.json")))
        self.assertEqual(len(rows), 27)
        self.assertEqual(rows[0]["name"], "Ursula von der Leyen")
        self.assertEqual(rows[0]["title"], "President of the European Commission")
        self.assertEqual((rows[0]["started"], rows[0]["ended"], rows[0]["portfolio"]), ("2024-12-01", "2029-11-30", "Germany"))
        names = [r["name"] for r in rows]
        self.assertIn("Teresa Ribera", names)                 # spelt two ways by the Office: the shorter
        self.assertNotIn("Teresa Ribera Rodríguez", names)
        self.assertIn("Michael McGrath", names)

    def test_italy(self):
        rows = im.parse_it(json.loads(raw("it-governo.json")))
        cur = [r for r in rows if not r["ended"]]
        self.assertEqual(len(cur), 70)
        self.assertEqual(cur[0]["name"], "Giorgia Meloni")
        self.assertEqual(cur[0]["title"], "Presidente del Consiglio dei ministri")
        self.assertEqual(cur[0]["started"], "2022-10-21")
        self.assertEqual(sum(1 for r in cur if r["kind"] == "cabinet"), 27)
        self.assertTrue(any(r["ended"] for r in rows))        # departures keep the Camera's end date
        self.assertIn("Pietro Cannella", [r["name"] for r in cur])
        self.assertTrue(all(not r["title"].endswith(")") for r in rows))

    def test_spain(self):
        rows = im.parse_es(raw("es-moncloa.html"))
        self.assertEqual(len(rows), 23)
        self.assertEqual((rows[0]["name"], rows[0]["title"]), ("Pedro Sánchez Pérez-Castejón", "Presidente del Gobierno"))
        boe = im.parse_boe_sumario(json.loads(raw("boe-20231121.json")))
        self.assertEqual([a["collective"] for a in boe], [False] * 4 + [True])
        self.assertEqual(boe[1]["post"], "Vicepresidenta Segunda del Gobierno")
        self.assertEqual((boe[1]["name"], boe[1]["date"]), ("Yolanda Díaz Pérez", "2023-11-20"))
        many = im.parse_boe_collective(raw("boe-A-2023-23543.html"))
        self.assertEqual(len(many), 22)
        self.assertIn(("Ministra de Defensa", "María Margarita Robles Fernández"), many)

    def test_spanish_posts(self):
        title = "Vicepresidente primero y ministro de Economía, Comercio y Empresa"
        self.assertTrue(im.es_post_in("Ministra de Economía, Comercio y Empresa", title))
        self.assertTrue(im.es_post_in("Vicepresidente Primero del Gobierno", title))
        self.assertFalse(im.es_post_in("Vicepresidenta Segunda del Gobierno", title))
        self.assertFalse(im.es_post_in("Presidente del Gobierno", title))
        self.assertTrue(im.es_post_in("Presidente del Gobierno", "Presidente del Gobierno"))
        self.assertFalse(im.es_post_in("Ministro de Industria y Turismo", "Ministro de Cultura"))

    def test_portugal(self):
        links = im.pt_ministro_links(raw("pt-composicao.html"))
        self.assertGreaterEqual(len(links), 16)
        fin = raw("pt-ministro-financas.html")
        self.assertEqual(len(im.pt_se_links(fin, "financas")), 4)
        r = im.parse_pt(fin, "u", "cabinet", 1)
        self.assertEqual((r["name"], r["title"], r["portfolio"], r["started"]),
                         ("Joaquim Miranda Sarmento", "Ministro de Estado e das Finanças", "Finanças", "2025-06-05"))
        r = im.parse_pt(raw("pt-se-assuntos-fiscais.html"), "u", "junior", 1)
        self.assertEqual((r["name"], r["title"], r["started"]),
                         ("Cláudia Reis Duarte", "Secretária de Estado dos Assuntos Fiscais", "2025-06-06"))
        # The page lists the minister who left too: the open spell is read.
        r = im.parse_pt(raw("pt-ministro-administracao-interna.html"), "u", "cabinet", 1)
        self.assertEqual((r["name"], r["started"]), ("Luís Neves", "2026-02-23"))
        r = im.parse_pt(raw("pt-primeiro-ministro.html"), "u", "cabinet", 0)
        self.assertEqual((r["name"], r["title"], r["started"]), ("Luís Montenegro", "Primeiro-Ministro", "2025-06-05"))

    def test_netherlands(self):
        rows = im.parse_nl(raw("nl-bewindspersonen.html"))
        self.assertEqual(len(rows), 28)
        self.assertEqual(sum(1 for r in rows if r["kind"] == "junior"), 10)
        self.assertEqual(rows[0]["title"], "Minister-president, Minister van Algemene Zaken")
        self.assertEqual(im.parse_nl_profile(raw("nl-jetten.html")), ("2026-02-23", "D66"))
        self.assertEqual(im.parse_nl_profile(raw("nl-bertram.html")), ("2026-02-23", "CDA"))

    def test_the_lists_without_dates(self):
        be = im.parse_be(raw("be-samenstelling.html"))
        self.assertEqual(len(be), 15)                            # the commented-out old table is not read
        self.assertEqual((be[0]["name"], be[0]["title"]), ("Bart De Wever", "eerste minister"))
        at = im.parse_at(raw("at-bundesregierung.html"))
        self.assertEqual((len(at), sum(1 for r in at if r["kind"] == "junior")), (21, 7))
        self.assertEqual(at[0]["name"], "Christian Stocker")
        names = [r["name"] for r in at]
        self.assertIn("Wolfgang Hattmannsdorfer", names)         # 'Mag. Dr.' dropped
        self.assertIn("Andreas Babler", names)                   # ', MSc' dropped
        self.assertIn("Claudia Bauer", names)                    # '(vormals Plakolm)' dropped
        pl = im.parse_pl(raw("pl-rada.html"))
        self.assertEqual((len(pl), pl[0]["name"], pl[0]["title"]), (21, "Donald Tusk", "Prezes Rady Ministrów"))
        hr = im.parse_hr(raw("hr-vlada.html"))
        self.assertEqual((len(hr), hr[0]["name"]), (19, "Andrej Plenković"))
        hu = im.parse_hu(raw("hu-kormanyzat.html"))
        self.assertEqual((len(hu), hu[0]["name"], hu[0]["title"]), (17, "Magyar Péter", "miniszterelnök"))
        self.assertIn("külügyminiszter, miniszterelnök-helyettes", [r["title"] for r in hu])
        self.assertFalse(any("szóvivő" in r["title"] for r in hu))

    def test_switzerland(self):
        ch = im.parse_ch(raw("ch-bundesrat.html"))
        self.assertEqual(len(ch), 8)
        self.assertEqual(ch[0]["name"], "Guy Parmelin")
        self.assertTrue(ch[0]["title"].startswith("Bundespräsident 2026; Vorsteher des Eidgenössischen Departements"))
        self.assertEqual((ch[0]["party"], ch[0]["note"]), ("SVP", "Bundesrat seit 2016"))
        kks = [r for r in ch if r["name"] == "Karin Keller-Sutter"][0]
        self.assertEqual(kks["title"], "Vorsteherin des Eidgenössischen Finanzdepartements (EFD)")
        self.assertEqual(kks["note"], "Bundesrätin seit 2019")
        self.assertEqual((ch[-1]["name"], ch[-1]["started"]), ("Viktor Rossi", "2024-01-01"))

    def test_germany(self):
        de = im.parse_de(raw("de-bundeskabinett.html"))
        self.assertEqual(len(de), 18)
        self.assertEqual((de[0]["name"], de[0]["title"]), ("Friedrich Merz", "Bundeskanzler"))
        self.assertIn("Carsten Linnemann", [r["name"] for r in de])   # 'Dr.' dropped
        self.assertFalse(any("Newsletter" in r["title"] for r in de))
        self.assertEqual(im.parse_de_profile(raw("de-klingbeil.html"), "Bundesminister der Finanzen"), "2025-05-06")
        self.assertEqual(im.parse_de_profile(raw("de-pistorius.html"), "Bundesminister der Verteidigung"), "2025-05-06")

    def test_an_empty_answer_is_unreadable(self):
        for parse in (im.parse_es, im.parse_nl, im.parse_be, im.parse_at, im.parse_ch, im.parse_pl, im.parse_hr,
                      im.parse_hu, im.parse_de):
            with self.assertRaises(im.Unreadable):
                parse("<html>Just a moment...</html>")
        with self.assertRaises(im.Unreadable):
            im.parse_eu({"results": {"bindings": []}})

    def test_names(self):
        self.assertEqual(im.nice_case("PEREGO DI CREMNAGO"), "Perego di Cremnago")
        self.assertEqual(im.nice_case("DELL'UTRI"), "Dell'Utri")
        self.assertEqual(im.clean_name("Mag.a Beate Meinl-Reisinger, MES"), "Beate Meinl-Reisinger")
        self.assertEqual(im.clean_name("De heer Theo Francken"), "Theo Francken")


class ReadTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()

    def open_posts(self, cc):
        return self.conn.execute("SELECT COUNT(*) FROM gov_posts_intl WHERE cc = ? AND gone_seen IS NULL AND "
                                 "(ended IS NULL OR ended > ?)", (cc, TODAY.isoformat())).fetchone()[0]

    def test_every_edition_reads(self):
        want = {"eu": 27, "it": 70, "es": 23, "be": 15, "at": 21, "ch": 8, "pl": 21, "hr": 19, "hu": 17, "de": 18}
        for cc, n in want.items():
            gaps = pull.run(self.conn, cc, Client(), TODAY, STAMP, boe_limit=3, log=quiet)
            if cc == "de":                                       # two Lebenslauf pages kept: the rest are gaps
                self.assertTrue(gaps and all("unreadable" in g for g in gaps))
            else:
                self.assertEqual(gaps, [], cc)
            self.assertEqual(self.open_posts(cc), n, cc)

    def test_portugal_reads_what_it_can(self):
        gaps = pull.run(self.conn, "pt", Client(), TODAY, STAMP, log=quiet)
        self.assertTrue(gaps)                                    # the fixture keeps two of the sixteen areas
        self.assertGreaterEqual(self.open_posts("pt"), 4)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM gov_posts_intl WHERE cc = 'pt' AND gone_seen IS NOT NULL")
                         .fetchone()[0], 0)                      # an incomplete read marks nobody gone

    def test_dates_from_profiles(self):
        pull.run(self.conn, "nl", Client(), TODAY, STAMP, log=quiet)
        got = dict(self.conn.execute("SELECT person, started FROM gov_posts_intl WHERE cc = 'nl'").fetchall())
        self.assertEqual((got["rob-jetten"], got["annet-bertram"], got["tom-berendsen"]), ("2026-02-23", "2026-02-23", None))
        pull.run(self.conn, "de", Client(), TODAY, STAMP, log=quiet)
        got = dict(self.conn.execute("SELECT person, started FROM gov_posts_intl WHERE cc = 'de'").fetchall())
        self.assertEqual(got["lars-klingbeil-2342606"], "2025-05-06")
        # A dated post is not asked for again.
        client = Client()
        pull.run(self.conn, "de", client, TODAY, "2026-11-05T11:00:00+00:00", log=quiet)
        self.assertNotIn("https://www.bundesregierung.de/breg-de/bundesregierung/bundeskabinett/lars-klingbeil-2342606",
                         client.asked)

    def test_spain_dates_from_the_boe(self):
        days = im.boe_days_to_read(self.conn, TODAY, 30)
        self.assertEqual(days[0], "2026-10-29")                   # the newest first
        self.assertIn("2023-11-16", days)                         # then the oldest
        im.store_read(self.conn, "es", "boe", "2023-11-16", [], STAMP)
        for d in ("2023-11-17", "2023-11-18", "2023-11-19", "2023-11-20"):
            im.store_read(self.conn, "es", "boe", d, [], STAMP)
        client = Client()
        gaps = pull.run(self.conn, "es", client, datetime.date(2023, 11, 21), STAMP, boe_limit=1, log=quiet)
        self.assertEqual(gaps, [])
        self.assertIn(im.BOE_TXT.format("BOE-A-2023-23543"), client.asked)
        self.assertEqual(im.boe_reach(self.conn), "2023-11-21")
        got = {n: (s, note) for n, s, note in self.conn.execute(
            "SELECT name, started, note FROM gov_posts_intl WHERE cc = 'es'")}
        # 'Margarita Robles Fernández' is the BOE's 'María Margarita Robles Fernández'.
        self.assertEqual(got["Margarita Robles Fernández"][0], "2023-11-20")
        self.assertIn("BOE-A-2023-23543", got["Margarita Robles Fernández"][1])
        self.assertEqual(got["Yolanda Díaz Pérez"][0], "2023-11-20")
        self.assertIn("Vicepresidenta Segunda del Gobierno", got["Yolanda Díaz Pérez"][1])
        self.assertIsNone(got["Carlos Cuerpo Caballero"][0])      # appointed later: not yet read

    def test_a_refused_list_is_a_gap_that_keeps_its_rows(self):
        pull.run(self.conn, "at", Client(), TODAY, STAMP, log=quiet)
        gaps = pull.run(self.conn, "at", Client(refuse={im.AT_URL}), TODAY, "2026-11-05T11:00:00+00:00", log=quiet)
        self.assertEqual(len(gaps), 1)
        self.assertIn("403", gaps[0])
        self.assertEqual(self.open_posts("at"), 21)
        row = self.conn.execute("SELECT feed FROM gaps ORDER BY rowid DESC LIMIT 1").fetchone()
        self.assertEqual(row[0], "at-ministers")

    def test_a_challenge_page_marks_nobody_gone(self):
        pull.run(self.conn, "pl", Client(), TODAY, STAMP, log=quiet)
        gaps = pull.run(self.conn, "pl", Client(swap={im.PL_URL: "<html>Just a moment...</html>"}), TODAY,
                        "2026-11-05T11:00:00+00:00", log=quiet)
        self.assertTrue(gaps)
        self.assertEqual(self.open_posts("pl"), 21)

    def test_a_dropped_post_is_dated_by_the_read(self):
        pull.run(self.conn, "hr", Client(), TODAY, STAMP, log=quiet)
        body = raw("hr-vlada.html")
        cut = body.index('<a href="https://vlada.gov.hr/tomo-medved')
        end = body.index("</a>", cut) + 4
        pull.run(self.conn, "hr", Client(swap={im.HR_URL: body[:cut] + body[end:]}), TODAY,
                 "2026-11-05T11:00:00+00:00", log=quiet)
        gone = self.conn.execute("SELECT name, gone_seen FROM gov_posts_intl WHERE cc = 'hr' AND gone_seen IS NOT NULL").fetchall()
        self.assertEqual(gone, [("Tomo Medved", "2026-11-05")])

    def test_a_short_read_marks_nobody_gone(self):
        rows = im.parse_at(raw("at-bundesregierung.html"))
        im.store(self.conn, "at", rows, STAMP, "x")
        n, gone = im.store(self.conn, "at", rows[:6], "2026-11-05T11:00:00+00:00", "x")
        self.assertEqual((n, gone), (6, None))
        self.assertEqual(self.open_posts("at"), 21)


class PageTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        self.conn.execute("INSERT INTO it_members (member_key, chamber, name, grp) VALUES "
                          "('C:455', 'camera', 'Giorgia Meloni', 'FDI'), ('C:571', 'camera', 'Antonio Tajani', 'FI-PPE'), "
                          "('S:37739', 'senato', 'Cristina Tajani', 'PD-IDP')")
        for cc in ("it", "ch", "es", "eu"):
            pull.run(self.conn, cc, Client(), TODAY, STAMP, boe_limit=2, log=quiet)
        self.site = tempfile.mkdtemp()

    def page(self, cc, today=TODAY, name="Italy"):
        paths = cmp.write(self.site, cc, name, self.conn, {}, today)
        self.assertEqual(len(paths), 1)
        with open(paths[0], encoding="utf-8") as fh:
            return fh.read()

    def test_italy(self):
        html = self.page("it")
        for tab in ("Government", "Vice-ministers and under-secretaries", "Recent changes"):
            self.assertIn(">{0}</button>".format(tab), html)
        self.assertNotIn(">Opposition</button>", html)
        self.assertIn("Italy has no official shadow cabinet.", html)
        gov = html.split('data-t="government"')[1].split('data-t="junior"')[0]
        self.assertEqual(gov.count('class="mn-p"'), 25)          # Tajani and Salvini: one card, two posts
        self.assertLess(gov.index("Giorgia Meloni"), gov.index("Antonio Tajani"))
        self.assertIn("since 21 Oct 2022", gov)
        self.assertIn(">FDI</span>", gov)                        # the matched member's group
        self.assertIn("Vicepresidente del Consiglio dei ministri; Ministro degli Affari esteri", gov)
        self.assertIn("dati.camera.it", html)
        self.assertIn("2 of 66 people matched", html)

    def test_recent_changes_by_the_sources_dates(self):
        rec = self.page("it", datetime.date(2026, 5, 1)).split('data-t="recent"')[1]
        self.assertIn("Appointed", rec)                           # 22 April 2026 is in the window
        self.assertIn("Pietro Cannella", rec)
        self.assertNotIn("the source gives no date", rec)

    def test_switzerland_says_concordance(self):
        html = self.page("ch", name="Switzerland")
        self.assertIn("no opposition front bench", html)
        self.assertIn("Bundesrat seit 2016", html)
        self.assertIn("The source gives no dates", html)

    def test_spain_says_how_far_the_boe_was_read(self):
        html = self.page("es", name="Spain")
        self.assertIn("Our reading of the BOE has reached", html)
        self.assertIn("not yet dated are as listed by La Moncloa", html)

    def test_the_college(self):
        html = self.page("eu", name="the European Union")
        self.assertIn(">College</button>", html)
        self.assertIn("Ursula von der Leyen", html)
        self.assertIn("since 1 Dec 2024", html)
        self.assertIn("CC BY 4.0", html)

    def test_no_store_rows_no_page(self):
        self.assertEqual(cmp.write(self.site, "pl", "Poland", store(), {}, TODAY), [])

    def test_the_sidebar_links_it(self):
        self.page("it")
        old = country_site.SITE_DIR
        try:
            country_site.use_site(self.site)
            ed = country_site.edition("it")
        finally:
            country_site.use_site(old)
        self.assertIn("Ministers & departments", [t[1] for t in ed["government"]])

    def test_matching_is_unique_or_nothing(self):
        m = page.Matcher([("C:571", "Antonio Tajani", "FI", "camera", None, True),
                          ("S:1", "Cristina Tajani", "PD", "senato", None, True),
                          ("C:9", "Maria Rossi", "X", "camera", None, True),
                          ("C:10", "Maria Rossi", "Y", "camera", None, False)])
        self.assertEqual(m("ANTONIO TAJANI")[0], "C:571")
        self.assertIsNone(m("Tajani"))
        self.assertEqual(m("Maria Rossi")[0], "C:9")              # two of a name: the sitting one
        self.assertIsNone(page.Matcher([("1", "Teresa Ribera Rodríguez", None, None, None, True)], strict=True)("Teresa Ribera"))


if __name__ == "__main__":
    unittest.main()
