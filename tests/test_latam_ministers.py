"""The Latin America edition's Ministers page (29 October 2026):
src/latam_ministers.py (parse, store, read), tools/pull_latam_ministers.py
(gaps keep rows) and src/country_ministers_page.py (a tab per member), on
gob.pe's and gub.uy's own pages as read from the Mac Mini on 29 October 2026
(tests/fixtures/latam_ministers/, e-mail addresses and telephone numbers
scrubbed). No network."""

import datetime
import gzip
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import country_ministers_page as cmp, country_site, db, latam_ministers as lm  # noqa: E402
from src.http import FetchError  # noqa: E402
import pull_latam_ministers as pull  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "latam_ministers")
STAMP = "2026-10-29T11:00:00+00:00"
TODAY = datetime.date(2026, 10, 29)


def fixture(name):
    with gzip.open(os.path.join(FIX, name + ".html.gz"), "rt", encoding="utf-8") as fh:
        return fh.read()


class Client:
    """Canned answers: the list, two ministers' pages (every other minister
    answers with the second), two Uruguayan ministries; `refuse` URLs raise
    as a 403 would."""

    def __init__(self, refuse=(), swap=None, uy_all=False):
        self.refuse, self.swap, self.uy_all, self.asked = set(refuse), dict(swap or {}), uy_all, []

    def get_text(self, url, feed, slug, **kw):
        self.asked.append((url, kw.get("archive", True)))
        if url in self.refuse:
            raise FetchError(url, feed, slug, 1, "HTTP Error 403: Forbidden")
        if url in self.swap:
            return self.swap[url]
        if url == lm.PE_LIST:
            return fixture("pe-ministros")
        if "/funcionarios/261411-" in url:
            return fixture("pe-funcionario-261411")
        if "/funcionarios/" in url:
            return fixture("pe-funcionario-265584")
        for slug in ("ministerio-salud-publica", "ministerio-interior", "ministerio-economia-finanzas"):
            if url == lm.UY_PAGE.format(slug):
                return fixture("uy-" + slug)
        if self.uy_all and url.startswith(lm.UY_BASE):
            return fixture("uy-ministerio-salud-publica")
        raise FetchError(url, feed, slug, 1, "HTTP Error 404: Not Found")


def quiet(*_a, **_k):
    pass


def store():
    return db.init_db(sqlite3.connect(":memory:"))


class ParseTests(unittest.TestCase):
    def test_peru_list(self):
        rows = lm.parse_pe_list(fixture("pe-ministros"))
        self.assertEqual(len(rows), 19)
        self.assertEqual(rows[0]["name"], "Luis Fernando Galarreta Velarde")
        self.assertEqual(rows[0]["title"], "Presidente del Consejo de Ministros")
        self.assertEqual(rows[0]["post_key"], "261411")
        self.assertEqual(sum(1 for r in rows if r["title"].startswith("Ministr")), 18)

    def test_peru_official_page_keeps_no_contact_details(self):
        got = lm.parse_pe_official(fixture("pe-funcionario-265584"))
        self.assertEqual(got["started"], "2026-07-28")
        self.assertEqual(got["instrument"], "R.S. N.° 229-2026-PCM")
        self.assertIn("rs-n-229-2026-pcm", got["instrument_url"])
        self.assertEqual(got["body"], "Ministerio de Educación")
        self.assertEqual(set(got), {"started", "instrument", "instrument_url", "body"})
        self.assertFalse(any("@" in str(v) for v in got.values()))

    def test_uruguay_structure(self):
        got = lm.parse_uy_structure(fixture("uy-ministerio-salud-publica"), "ministerio-salud-publica")
        self.assertEqual([(r["role"], r["title"], r["name"]) for r in got],
                         [("minister", "Ministra de Salud Pública", "Cristina Lustemberg"),
                          ("undersecretary", "Subsecretario", "Leonel Briozzo")])
        got = lm.parse_uy_structure(fixture("uy-ministerio-interior"), "ministerio-interior")
        self.assertEqual(got[0]["name"], "Carlos Negro")
        self.assertEqual(len(got), 2)                  # the directors below are not read
        # The Ministry of Economy redirects to an "Autoridades" list (29 October 2026).
        got = lm.parse_uy_structure(fixture("uy-ministerio-economia-finanzas"), "ministerio-economia-finanzas")
        self.assertEqual([(r["role"], r["name"]) for r in got],
                         [("minister", "Gabriel Oddone París"), ("undersecretary", "Martín Vallcorba")])
        self.assertEqual(got[0]["body"], "Ministerio de Economía y Finanzas")

    def test_dates_and_names(self):
        self.assertEqual(lm.es_date("3 de setiembre de 2025"), "2025-09-03")
        self.assertEqual(lm.es_date("28 jul 2026"), "2026-07-28")
        self.assertIsNone(lm.es_date("julio"))
        self.assertEqual(lm.plain_name("Dra. Cristina Lustemberg"), "Cristina Lustemberg")
        self.assertEqual(lm.plain_name("Cra. Gabriela Valverde"), "Gabriela Valverde")

    def test_a_page_we_do_not_know_is_unreadable(self):
        with self.assertRaises(lm.Unreadable):
            lm.parse_pe_list("<html>Mantenimiento</html>")
        with self.assertRaises(lm.Unreadable):
            lm.parse_pe_official("<html></html>")
        with self.assertRaises(lm.Unreadable):
            lm.parse_uy_structure("<html></html>", "ministerio-turismo")


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()

    def test_a_full_read(self):
        client = Client(uy_all=True)
        gaps = pull.run(self.conn, client, STAMP, log=quiet)
        self.assertEqual(gaps, [])
        pe = lm.current(self.conn, "pe")
        self.assertEqual(len(pe), 19)
        self.assertTrue(all(r["started"] == "2026-07-28" for r in pe))
        self.assertEqual(pe[0]["instrument"], "R.S. N.° 223-2026-PCM")
        self.assertEqual(len(lm.current(self.conn, "uy")), 28)
        # gob.pe's pages print contact details: none is archived, none stored.
        self.assertTrue(all(not archive for url, archive in client.asked if "gob.pe" in url))
        cols = {c[1] for c in self.conn.execute("PRAGMA table_info(latam_gov_posts)")}
        self.assertFalse(cols & {"email", "phone", "telephone"})
        self.assertFalse(any("@" in str(v) for r in pe for v in r.values()))

    def test_a_refused_page_is_a_gap_that_keeps_its_rows(self):
        pull.run(self.conn, Client(uy_all=True), STAMP, log=quiet)
        gaps = pull.run(self.conn, Client(refuse={lm.PE_LIST}), "2026-11-05T11:00:00+00:00", log=quiet)
        self.assertTrue(any("ministers list" in g for g in gaps))
        self.assertEqual(len(lm.current(self.conn, "pe")), 19)
        # Uruguay read only three ministries of 14: an incomplete read marks nobody gone.
        self.assertEqual(len(lm.current(self.conn, "uy")), 28)
        self.assertEqual(sum(1 for g in gaps if g.startswith("uy:")), 11)

    def test_a_minister_page_refused_is_listed_without_a_date(self):
        url = lm.PE_BASE + "/institucion/pcm/funcionarios/261411-luis-fernando-galarreta-velarde"
        gaps = pull.run(self.conn, Client(refuse={url}), STAMP, countries=("pe",), log=quiet)
        self.assertEqual(len(gaps), 1)
        self.assertIsNone(lm.current(self.conn, "pe")[0]["started"])

    def test_a_dropped_minister_is_dated_by_the_read_that_noticed(self):
        pull.run(self.conn, Client(), STAMP, countries=("pe",), log=quiet)
        page = fixture("pe-ministros").replace("/institucion/midis/funcionarios/261437-", "/institucion/midis/x/")
        pull.run(self.conn, Client(swap={lm.PE_LIST: page}), "2026-11-05T11:00:00+00:00", countries=("pe",), log=quiet)
        gone = [r for r in lm._rows(self.conn, "SELECT * FROM latam_gov_posts WHERE gone_seen IS NOT NULL")]
        self.assertEqual([(r["post_key"], r["gone_seen"]) for r in gone], [("261437", "2026-11-05")])


class PageTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        pull.run(self.conn, Client(uy_all=True), STAMP, log=quiet)
        self.site = tempfile.mkdtemp()

    def page(self, today=TODAY):
        paths = cmp.write(self.site, "latam", "Latin America (11)", self.conn, {}, today)
        self.assertEqual(len(paths), 1)
        self.assertTrue(paths[0].endswith(os.path.join("latam", "ministers.html")))
        with open(paths[0], encoding="utf-8") as fh:
            return fh.read()

    def test_a_tab_per_member_collected_first(self):
        html = self.page()
        tabs = html.split('id="mn-tabs"')[1].split("</div>")[0]
        self.assertEqual(tabs.count("<button"), 11)
        self.assertLess(tabs.index(">Peru<"), tabs.index(">Uruguay<"))
        self.assertLess(tabs.index(">Uruguay<"), tabs.index(">Chile<"))
        pe = html.split('data-t="pe"')[1].split('data-t="uy"')[0]
        self.assertEqual(pe.count('class="mn-p"'), 19)
        self.assertIn("since 28 Jul 2026", pe)
        self.assertIn("R.S. N.° 223-2026-PCM ↗", pe)
        self.assertNotIn("correo@", html)
        uy = html.split('data-t="uy"')[1].split('</section>')[0]
        self.assertIn("Undersecretaries", uy)
        self.assertIn("gives no start date", uy)
        cl = html.split('data-t="cl"')[1].split('</section>')[0]
        self.assertIn("Not collected", cl)
        self.assertIn("Cloudflare 403", cl)

    def test_recent_changes(self):
        pe = self.page().split('data-t="pe"')[1].split('data-t="uy"')[0]
        self.assertIn("Appointed", pe)                  # 28 July 2026 is within 120 days
        pe = self.page(datetime.date(2027, 3, 1)).split('data-t="pe"')[1].split('data-t="uy"')[0]
        self.assertIn("No appointment or departure in the last 120 days", pe)

    def test_no_store_rows_no_page(self):
        self.assertEqual(cmp.write(self.site, "latam", "Latin America (11)", store(), {}, TODAY), [])

    def test_the_sidebar_links_it(self):
        self.page()
        old = country_site.SITE_DIR
        try:
            country_site.use_site(self.site)
            ed = country_site.edition("latam")
        finally:
            country_site.use_site(old)
        self.assertIn("Ministers & departments", [t[1] for t in ed["government"]])
        self.assertEqual(country_site.country_active(ed, "ministers.html"), "/latam/ministers.html")


if __name__ == "__main__":
    unittest.main()
