"""Austria's Landtage (AT6): tools/at_landtage.py, src/atl_store.py and the
Landtage section of the Austrian edition. No network: every page is a real
one read on 12 October 2026, trimmed, in tests/fixtures/at_landtage/."""

import importlib.util
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import atl_store, db, filter as filt, noise  # noqa: E402
from src import country_edition as ce  # noqa: E402
from src.http import FetchError  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "at_landtage")
TODAY = "2026-10-12"


def _load():
    spec = importlib.util.spec_from_file_location(
        "at_landtage", os.path.join(ROOT, "tools", "at_landtage.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


atl = _load()
TAX = filt.load_taxonomy(atl.TAXONOMY, country=atl.TAXONOMY_COUNTRY)
WL = atl.empty_watchlist()


def fx(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as fh:
        return fh.read()


def fresh_db():
    return db.init_db(db.connect(":memory:"))


def quiet(*_a, **_k):
    return None


class FakeClient:
    """Serves the fixtures by URL; records what was asked for."""

    user_agent = "CitizenGO-ParlMonitor/1.0 (contact: test)"
    throttle = 0

    ROUTES = (
        ("noe-landtag.gv.at/gegenstaende/XX/suche?page=1", "noe-list.html"),
        ("noe-landtag.gv.at/gegenstaende/XX/suche", None),           # later pages: empty
        ("noe-landtag.gv.at/gegenstaende/XX/", "noe-detail.html"),
        ("pallast-p/pub/documents?type=", "stmk-list.html"),
        ("ref=67464713", "stmk-beschluss.html"),
        ("ref=ee2a735c", "stmk-beschluss.html"),
        ("pallast-p/pub/document?ref=", "stmk-detail.html"),
        ("internetltgbeilagen/Start.jsp", "@ooe-start"),
        ("InternetLtgBeilagenSuche.jsp", "ooe-search.html"),
        ("nummer=1454&", "ooe-detail-law.html"),                     # a decided bill
        ("nummer=1393&", "ooe-detail-law.html"),                     # stored, decided since
        ("InternetLtgBeilagenAnzeige", "ooe-detail-motion.html"),
        ("committees=G", "@wien-gr"),                                 # the Gemeinderat
        ("infodat/suchergebnisse", "wien-list.html"),
        ("lpi/searchExtern", "sbg-search.html"),
        ("ReadViewEntries&CollapseView", "vbg-top.xml"),
        ("ReadViewEntries&RestrictToCategory", "vbg-period.xml"),
        ("?OpenDocument", "vbg-detail.html"),
        ("VorlZahl_GPXXIII.xsp", "bgld-list.html"),
        ("gesetzentwuerfe-in-begutachtung/", "tir-begutachtung.html"),
        ("data.bka.gv.at/ris", "ris-landesrecht.json"),
    )

    def __init__(self, robots=None, fail=()):
        self.robots = robots or {}
        self.fail = set(fail)
        self.fetched = []
        self.posted = []

    def _serve(self, url):
        if url.endswith("/robots.txt"):
            host = url.split("/")[2]
            if host in self.robots:
                return self.robots[host]
            raise FetchError(url, "t", "robots", 1, "404")
        self.fetched.append(url)
        if any(f in url for f in self.fail):
            raise FetchError(url, "t", "x", 3, "timeout")
        for needle, name in self.ROUTES:
            if needle in url:
                if name is None:
                    return "<html></html>"
                if name == "@wien-gr":                       # page 1 only; later pages empty
                    return fx("wien-gr-list.html") if url.endswith("page=1") else "<html></html>"
                if name == "@ooe-start":
                    return '<a href="Start.jsp?SessionID=SID-ABC123-DEF456">x</a>'
                return fx(name)
        raise AssertionError("unexpected URL " + url)

    def get_text(self, url, feed, slug, archive=True, fallback_encoding=None, timeout=None):
        return self._serve(url)

    def post_form(self, url, fields, feed, slug, timeout=None, archive=False):
        self.posted.append((url, dict(fields)))
        return fx("stmk-page.xml")


class Parsers(unittest.TestCase):
    def test_dates(self):
        self.assertEqual(atl.de_date("eingebracht am 09.10.2026, 08:27"), "2026-10-09")
        self.assertEqual(atl.us_date("Eingelangt 10/02/2026"), "2026-10-02")   # MM/DD
        self.assertIsNone(atl.de_date("31.02.2026"))

    def test_kinds(self):
        k = atl.kind_of
        self.assertEqual(k("Regierungsvorlage"), "bill")
        self.assertEqual(k("Selbstständiger Antrag von Abgeordneten"), "motion")
        self.assertEqual(k("Schriftliche Anfragebeantwortung"), "answer")
        self.assertEqual(k("Schriftliche Anfrage an ein Mitglied der Landesregierung"), "question")
        self.assertEqual(k("Beschluss"), "decision")
        self.assertEqual(k("Begutachtungsverfahren"), "consultation")
        self.assertEqual(k("Antwort"), "answer")
        self.assertEqual(k("Aktuelle Stunde"), "other")
        self.assertEqual(k(None, "Antrag der Abg. X betreffend Y"), "motion")
        self.assertEqual(atl.OOE_ART["SAAN"], "answer")

    def test_noe(self):
        rows = atl.parse_noe_list(fx("noe-list.html"))
        self.assertEqual(len(rows), 8)
        first = rows[0]
        self.assertEqual(first["item_key"], "noe/XX/1096")
        self.assertEqual(first["number"], "Ltg.-1096/XX-2026")
        self.assertEqual(first["doc_type"], "Eingabe an den Landtag (EL)")
        q = rows[1]
        self.assertEqual((q["kind"], q["by_whom"]), ("question", "Kollermann, Edith"))
        self.assertIsNone(q["date"])                       # the list is undated
        d = atl.parse_noe_detail(fx("noe-detail.html"))
        self.assertEqual(d["date"], "2026-10-05")
        self.assertEqual(d["status"], "Offen")
        self.assertEqual(d["latest"], "Einbringung on 2026-10-05")

    def test_noe_result_without_a_type(self):
        # 22 November 2026: from 31 October a result with no type span raised
        # TypeError (None + str) and Lower Austria was not read at all.
        page = re.sub(r'<span aria-hidden="true"> – </span><span>[^<]+</span>', "",
                      fx("noe-list.html"))
        rows = atl.parse_noe_list(page)
        self.assertEqual(len(rows), 8)
        self.assertIsNone(rows[0]["doc_type"])
        self.assertEqual(rows[0]["item_key"], "noe/XX/1096")

    def test_stmk(self):
        rows = atl.parse_stmk_rows(fx("stmk-list.html"))
        self.assertEqual(len(rows), 10)
        self.assertEqual(rows[0]["item_key"], "stmk/XIX/1715/1")
        self.assertEqual(rows[0]["kind"], "bill")
        self.assertEqual(rows[2]["by_whom"], "Grüne")
        page = atl.parse_stmk_rows(fx("stmk-page.xml"))
        keys = {r["item_key"]: r for r in page}
        self.assertEqual(keys["stmk/XIX/1265/6"]["kind"], "decision")
        vs, action = atl._pallast_view_state(fx("stmk-list.html"))
        self.assertTrue(vs and action.startswith("/pallast-p/pub/documents"))
        d = atl.parse_stmk_detail(fx("stmk-detail.html"))
        self.assertEqual(d["date"], "2026-10-09")
        self.assertIn("Sandra Krautwaschl (Grüne)", d["by_whom"])
        b = atl.parse_stmk_detail(fx("stmk-beschluss.html"))
        self.assertEqual(b["date"], "2026-09-29")
        self.assertEqual(b["basis"], "decided")
        self.assertEqual(b["status"], "Landtagsbeschluss Nr. 531, 22. Landtagssitzung")
        self.assertEqual(b["outcome"],
                         "Der Beschluss wurde einstimmig (mit den Stimmen von FPÖ und ÖVP) angenommen")

    def test_ooe(self):
        rows = atl.parse_ooe_list(fx("ooe-search.html"))
        self.assertEqual(len(rows), 30)
        ia = next(r for r in rows if r["item_key"] == "ooe/XXIX/1469/2026")
        self.assertEqual((ia["doc_type"], ia["kind"]), ("IA", "motion"))
        self.assertIn("jahr=2026&nummer=1469&gp=XXIX", ia["url"])
        self.assertEqual(atl.parse_ooe_detail(fx("ooe-detail-motion.html"))["date"], "2026-10-01")
        law = atl.parse_ooe_detail(fx("ooe-detail-law.html"))
        self.assertEqual(law["status"], "100% abgeschlossen")
        self.assertEqual(law["outcome"], "Antrag angenommen - mehrstimmig - Dafür: ÖVP, FPÖ, SPÖ / "
                                         "Dagegen: GRÜNE, MFG, NEOS")

    def test_wien(self):
        rows, last = atl.parse_wien_list(fx("wien-list.html"))
        self.assertEqual(len(rows), 20)
        self.assertEqual(last, 5)                         # the page's own "last page" link
        kt = [r for r in rows if "Kopftuch" in (r["title"] or "")]
        self.assertTrue(kt)
        self.assertEqual(kt[0]["date"], "2026-09-22")
        self.assertEqual(kt[0]["date_basis"], "sitting")
        self.assertTrue(kt[0]["item_key"].startswith("wien/"))

    def test_wien_gemeinderat(self):
        rows, last = atl.parse_wien_list(fx("wien-gr-list.html"), "wien-gr")
        self.assertEqual(len(rows), 8)
        self.assertEqual(last, 23)
        self.assertTrue(all(r["item_key"].startswith("wien-gr/") and r["land"] == "wien-gr"
                            for r in rows))
        kt = next(r for r in rows if "Kopftuchverbot" in r["title"])
        self.assertEqual((kt["item_key"], kt["doc_type"], kt["kind"], kt["number"]),
                         ("wien-gr/201873", "Beschlussantrag", "motion",
                          "PGL-1310313-2026-KFP/GAT"))
        self.assertEqual((kt["date"], kt["date_basis"]), ("2026-09-21", "sitting"))
        q = next(r for r in rows if "Transgender" in r["title"])
        self.assertEqual(q["kind"], "question")
        st = next(r for r in rows if r["doc_type"] == "Antrag Stadtsenat")
        self.assertIn("QWIEN", st["title"])
        self.assertEqual(st["number"], "1132623-2026-GKU")
        others = {r["doc_type"] for r in rows if r["kind"] == "other"}
        self.assertEqual(others, {"Vorsitzführung", "Zusatzfrage"})
        # An Aktenzahl-less link keeps the Id.
        self.assertEqual(next(r for r in rows if r["item_key"] == "wien-gr/201458")["number"],
                         "Id(201458)")

    def test_sbg(self):
        rows = atl.parse_sbg_list(fx("sbg-search.html"))
        keys = {r["item_key"]: r for r in rows}
        a = keys["sbg/17/4/362-BEA"]
        self.assertEqual((a["kind"], a["date"], a["date_basis"]), ("answer", "2026-09-30", "reported"))
        self.assertTrue(a["url"].endswith("viewExtern?id=41544"))
        # The referenced question under an answer is not a row of its own here.
        self.assertNotIn("sbg/17/4/362-ANF", keys)
        queer = [r for r in rows if "queere Menschen" in r["title"]]
        self.assertEqual(queer[0]["kind"], "motion")

    def test_vbg(self):
        top = atl.parse_vbg_top(fx("vbg-top.xml"))
        cat = next(t for t in top if t.startswith(atl.VBG_PERIOD))
        self.assertIn("2029", cat)
        rows = atl.parse_vbg_view(fx("vbg-period.xml"))
        self.assertTrue(all(r["item_key"].startswith("vbg/") and len(r["item_key"]) == 36
                            for r in rows))
        first = rows[0]
        self.assertEqual((first["doc_type"], first["kind"], first["year"]),
                         ("Aktuelle Stunde", "other", "2026"))
        self.assertTrue(any("Palliativversorgung" in r["title"] for r in rows))
        self.assertEqual(atl.parse_vbg_detail(fx("vbg-detail.html"))["date"], "2026-10-02")
        treated = atl.parse_vbg_detail(fx("vbg-detail-treated.html"))
        self.assertEqual(treated["date"], "2025-12-05")
        self.assertEqual(treated["status"], "dealt with in the Landtag on 2025-12-11")

    def test_bgld(self):
        rows = atl.parse_bgld_list(fx("bgld-list.html"))
        self.assertEqual(len(rows), 8)
        self.assertEqual(rows[0]["item_key"], "bgld/XXIII/2100-0603")
        self.assertEqual(rows[0]["kind"], "motion")

    def test_ris(self):
        rows = atl.parse_ris(json.loads(fx("ris-landesrecht.json")))
        self.assertEqual(len(rows), 1)
        r = rows[0]
        self.assertEqual((r["item_key"], r["land"], r["kind"], r["source"]),
                         ("ris/LGBLA_WI_20261009_37", "wien", "law", "ris"))
        self.assertEqual((r["date"], r["number"]), ("2026-10-09", "LGBl. Nr. 37/2026"))
        self.assertEqual(r["outcome"], "Beschlossen am 2026-09-22")


class Pull(unittest.TestCase):
    def run_land(self, conn, land, client=None, today=TODAY):
        client = client or FakeClient()
        return atl.run_land(conn, client, land, today, "2026-09-01", today, TAX, WL,
                            log=quiet), client

    def test_every_land_end_to_end(self):
        conn = fresh_db()
        for land in atl_store.READ:
            (seen, _ours, gaps), _ = self.run_land(conn, land)
            self.assertGreater(seen, 0, land)
            self.assertEqual(gaps, [], land)
        n = dict(conn.execute("SELECT land, COUNT(*) FROM atl_items GROUP BY land"))
        self.assertEqual(set(n), set(atl_store.READ))
        reads = atl_store.reads(conn)
        self.assertEqual(reads["wien"][2], TODAY)            # last_ok
        # Steiermark: the two decisions on our ground had their own page read.
        r = conn.execute("SELECT date, date_basis, outcome FROM atl_items "
                         "WHERE item_key='stmk/XIX/1265/6'").fetchone()
        self.assertEqual(r[:2], ("2026-09-29", "decided"))
        self.assertIn("FPÖ und ÖVP", r[2])
        # Vorarlberg's palliative-care question: area 2, dated from its own page.
        r = conn.execute("SELECT areas, date FROM atl_items WHERE title LIKE "
                         "'%Palliativversorgung%'").fetchone()
        self.assertIn(2, json.loads(r[0]))
        self.assertEqual(r[1], "2026-10-02")                 # the fixture page's date

    def test_only_rows_on_our_ground_get_their_page_read(self):
        conn = fresh_db()
        (_, ours, _), client = self.run_land(conn, "noe")
        details = [u for u in client.fetched if "/gegenstaende/XX/XX-" in u]
        self.assertEqual(len(details), ours)

    def test_baseline_rows_are_never_new(self):
        conn = fresh_db()
        self.run_land(conn, "bgld")
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM atl_items WHERE baseline=1"
                                      ).fetchone()[0], 8)
        # A second read: nothing new, nothing re-baselined; a new row would be 0.
        conn.execute("DELETE FROM atl_items WHERE item_key='bgld/XXIII/2100-0603'")
        self.run_land(conn, "bgld", today="2026-10-19")
        self.assertEqual(tuple(conn.execute("SELECT baseline, first_seen FROM atl_items WHERE "
                                            "item_key='bgld/XXIII/2100-0603'").fetchone()),
                         (0, "2026-10-19"))

    def test_dated_rows_are_never_baseline(self):
        conn = fresh_db()
        self.run_land(conn, "wien")
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM atl_items WHERE baseline=1"
                                      ).fetchone()[0], 0)

    def test_gemeinderat_first_read_is_a_baseline_in_full(self):
        conn = fresh_db()
        (seen, ours, gaps), client = self.run_land(conn, "wien-gr")
        self.assertEqual((seen, gaps), (8, []))
        self.assertGreaterEqual(ours, 4)
        self.assertTrue(all("committees=G" in u for u in client.fetched))
        self.assertEqual(len(client.fetched), 2)             # page 1, then an empty page 2
        # Dated rows too: the Gemeinderat's old business never floods.
        self.assertEqual(tuple(conn.execute("SELECT COUNT(*), SUM(baseline) FROM atl_items "
                                            "WHERE land='wien-gr'").fetchone()), (8, 8))
        # A later read: a row first seen then is not baseline; upserts keep the rest.
        conn.execute("DELETE FROM atl_items WHERE item_key='wien-gr/201873'")
        self.run_land(conn, "wien-gr", today="2026-10-19")
        self.assertEqual(tuple(conn.execute("SELECT baseline, first_seen FROM atl_items WHERE "
                                            "item_key='wien-gr/201873'").fetchone()),
                         (0, "2026-10-19"))
        self.assertEqual(conn.execute("SELECT SUM(baseline) FROM atl_items WHERE "
                                      "land='wien-gr'").fetchone()[0], 7)

    def test_gemeinderat_and_landtag_stay_apart(self):
        conn = fresh_db()
        self.run_land(conn, "wien")
        n_wien = conn.execute("SELECT COUNT(*) FROM atl_items WHERE land='wien'").fetchone()[0]
        self.run_land(conn, "wien-gr")
        self.assertEqual(atl.known_keys(conn, "wien"),
                         {k for (k,) in conn.execute("SELECT item_key FROM atl_items "
                                                     "WHERE land='wien'")})
        self.assertEqual(len(atl.known_keys(conn, "wien")), n_wien)
        self.assertEqual(len(atl.known_keys(conn, "wien-gr")), 8)
        # The Landtag's first read was not a full baseline (its rows are dated).
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM atl_items WHERE land='wien' "
                                      "AND baseline=1").fetchone()[0], 0)

    def test_gemeinderat_page_cap_is_a_gap(self):
        conn = fresh_db()
        page = fx("wien-gr-list.html").replace("page=23", "page=55")

        class Big(FakeClient):
            def _serve(self, url):
                if "committees=G" in url:
                    self.fetched.append(url)
                    return page
                return FakeClient._serve(self, url)
        (seen, _, gaps), client = self.run_land(conn, "wien-gr", Big())
        self.assertEqual(len(client.fetched), atl.WIEN_MAX_PAGES["wien-gr"])
        self.assertIn("55 pages in the window; the first 40 were read", gaps[0])

    def test_robots_disallow_is_honoured_and_is_a_gap(self):
        from unittest import mock
        from src import ris_ogd
        conn = fresh_db()
        client = FakeClient(robots={"data.bka.gv.at": "User-agent: *\nDisallow: /\n"})
        # Inside RIS's hours (src/ris_ogd.py), so robots.txt is what refuses.
        with mock.patch.object(ris_ogd, "refusal", lambda now=None, env=None: None):
            (seen, _, gaps), _ = self.run_land(conn, "ris", client)
        self.assertEqual(seen, 0)
        self.assertEqual(client.fetched, [])                 # never asked
        self.assertIn("robots.txt disallows", gaps[0])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM gaps WHERE feed='at-landtage'"
                                      ).fetchone()[0], 1)

    def test_ris_outside_its_hours_is_a_gap_and_never_asked(self):
        # 23 October 2026: RIS-IT Support / Cámara Unidad de Informática replies.
        import datetime
        from src import ris_ogd
        friday_evening = datetime.datetime(2026, 10, 23, 16, 29, tzinfo=datetime.timezone.utc)
        conn = fresh_db()
        client = FakeClient()
        from unittest import mock
        real = ris_ogd.refusal
        with mock.patch.object(ris_ogd, "refusal", lambda now=None, env=None: real(friday_evening, {})):
            (seen, _, gaps), _ = self.run_land(conn, "ris", client)
        self.assertEqual(seen, 0)
        self.assertEqual(client.fetched, [])
        self.assertIn("outside the RIS window", gaps[0])

    def test_wien_disallowed_paths_are_never_used(self):
        rules = "User-agent: *\nDisallow: /infodat/ergli\nDisallow: /infodat/sukri\n"
        conn = fresh_db()
        (seen, _, gaps), client = self.run_land(
            conn, "wien", FakeClient(robots={"www.wien.gv.at": rules}))
        self.assertGreater(seen, 0)
        self.assertEqual(gaps, [])
        self.assertFalse(any("ergli" in u or "sukri" in u for u in client.fetched))

    def test_failed_list_is_a_gap_and_costs_nothing_else(self):
        conn = fresh_db()
        (seen, _, gaps), _ = self.run_land(conn, "sbg", FakeClient(fail={"searchExtern"}))
        self.assertEqual(seen, 0)
        self.assertEqual(len(gaps), 1)
        self.assertIsNone(atl_store.reads(conn)["sbg"][2])   # no last_ok

    def test_stmk_pages_with_the_view_state(self):
        conn = fresh_db()
        _, client = self.run_land(conn, "stmk")
        url, fields = client.posted[0]
        self.assertTrue(url.startswith("https://pallast2.stmk.gv.at/pallast-p/pub/documents"))
        self.assertEqual(fields["contentForm:documentsTable_rows"], "100")
        self.assertTrue(fields["javax.faces.ViewState"])

    def test_reclassify_offline_and_watchlist_by_key(self):
        conn = fresh_db()
        self.run_land(conn, "bgld")
        tmp = tempfile.mkdtemp()
        try:
            path = os.path.join(tmp, "watchlist-at.yaml")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write('landtage:\n  "bgld/XXIII/2100-0603": {areas: [9], why: "test"}\n')
            atl.reclassify(conn, TAX, log=quiet, wl_path=path)
        finally:
            shutil.rmtree(tmp)
        r = conn.execute("SELECT areas, matched_terms FROM atl_items WHERE "
                         "item_key='bgld/XXIII/2100-0603'").fetchone()
        self.assertEqual(json.loads(r[0]), [9])
        self.assertIn("watch:bgld/XXIII/2100-0603", json.loads(r[1]))

    def test_watchlist_file_section_is_well_formed(self):
        wl = atl_store.watchlist()
        for key, (areas, why) in wl.items():
            self.assertRegex(key, r"^(wien|wien-gr|noe|ooe|stmk|tir-beg|sbg|vbg|bgld|ris)/")
            self.assertTrue(areas and why)


class Schema(unittest.TestCase):
    def test_tables_declared_and_created(self):
        conn = fresh_db()
        have = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for t in atl_store.TABLES:
            self.assertIn(t, db.TABLES)
            self.assertIn(t, have)

    def test_schema_is_idempotent(self):
        conn = sqlite3.connect(":memory:")
        atl_store.ensure_schema(conn)
        atl_store.ensure_schema(conn)

    def test_nine_landtage_seven_read_two_blocked(self):
        self.assertEqual(len(atl_store.LANDTAGE), 9)
        self.assertEqual(set(atl_store.READ) | set(atl_store.BLOCKED),
                         {c for c, _, _ in atl_store.LANDTAGE + atl_store.OTHER_BODIES})
        self.assertEqual(set(atl_store.READ) - {c for c, _, _ in atl_store.LANDTAGE},
                         {"wien-gr", "tir-beg"})
        self.assertEqual(atl_store.LANDTAG["wien-gr"], "Wien, Gemeinderat")
        self.assertEqual(set(atl_store.READ), set(atl.READERS) - {"ris"})


class Edition(unittest.TestCase):
    def setUp(self):
        noise.load_yaml.__globals__["_FILES"].clear()
        self.tmp = tempfile.mkdtemp()
        self.cfg = os.path.join(self.tmp, "config")
        self.eds = os.path.join(self.tmp, "editions")
        os.makedirs(self.cfg)
        os.makedirs(self.eds)
        for name in ("watchlist-at.yaml", "edition-noise-at.yaml"):
            shutil.copy(os.path.join(ROOT, "config", name), self.cfg)
        self.conn = fresh_db()
        self.conn.row_factory = sqlite3.Row
        for land in atl_store.READ:
            atl.run_land(self.conn, FakeClient(), land, TODAY, "2026-09-01", TODAY, TAX, WL,
                         log=quiet)

    def tearDown(self):
        noise.load_yaml.__globals__["_FILES"].clear()
        shutil.rmtree(self.tmp)

    def render(self, since="2026-09-01"):
        return ce.render(self.conn, ce.adapter("at"), TODAY, since, config_dir=self.cfg,
                         directory=self.eds)

    def test_landtage_section_after_the_watchlist(self):
        text = self.render()
        self.assertIn("## Landtage", text)
        self.assertLess(text.index("## Watchlist"), text.index("## Landtage"))
        self.assertLess(text.index("## Landtage"), text.index("## Coverage"))
        self.assertIn("Plus **", text)                        # the In-brief line
        self.assertIn("das Kopftuchverbot bis 14 Jahre an allen", text)
        self.assertIn("Wiener Landtag: question (Mündliche Anfrage)", text)
        self.assertIn("dealt with at the sitting of 22 September 2026", text)
        # Steiermark's decision with its Klubs, in the Landtag's words, shown once
        # as a Land vote (phase 2), not again as a document.
        self.assertIn("Result as recorded: “Der Beschluss wurde einstimmig", text)
        self.assertNotIn("Recorded decision: “Der Beschluss wurde einstimmig", text)
        self.assertEqual(text.count("*Planungssicherheit statt Behördenwillkür"), 1)
        # Not a quiet week: the Landtage had items though the Nationalrat had none.
        self.assertNotIn("A quiet week", text)

    def test_gemeinderat_shown_under_wien_after_its_baseline(self):
        text = self.render()
        self.assertNotIn("wien-gr/", text)               # the first read is a baseline
        self.conn.execute("UPDATE atl_items SET baseline=0 WHERE item_key='wien-gr/201873'")
        text = self.render()
        self.assertIn("wien-gr/201873", text)
        self.assertIn("Wien, Gemeinderat: motion (Beschlussantrag), PGL-1310313-2026-KFP/GAT", text)
        self.assertIn("Kopftuchverbot für öffentlich Bedienstete", text)
        self.assertIn("Wiener Landtag: question", text)    # the Landtag's own label is unchanged
        self.assertIn("Wien Gemeinderat 12 Oct", text)     # coverage

    def test_coverage_names_what_is_not_read(self):
        text = self.render()
        self.assertIn("Kärnten not read: www.ktn.gv.at", text)
        self.assertIn("Tirol not read: lte.tirol.gv.at", text)
        self.assertIn("RIS Landesrecht (adopted Land laws)", text)
        self.assertIn("Landtage read (last read): Wien 12 Oct", text)

    def test_undated_baseline_rows_stay_out(self):
        # Burgenland's first read: undated rows, all baseline, none shown.
        self.conn.execute("UPDATE atl_items SET areas='[9]' WHERE land='bgld'")
        text = self.render()
        self.assertNotIn("bgld/XXIII/", text)
        # A row first seen in a later week is shown, dated by that week.
        self.conn.execute("UPDATE atl_items SET baseline=0 WHERE item_key='bgld/XXIII/2100-0603'")
        text = self.render()
        self.assertIn("bgld/XXIII/2100-0603", text)
        self.assertIn("first seen by us 12 October 2026", text)

    def test_other_documents_are_stored_not_shown(self):
        got = ce.adapter("at").extra_sections(self.conn, "2026-09-01", TODAY, {})[0][2]
        self.assertFalse(any(it["kind"] not in ce.KIND_NAMES for it in got))
        keys = {it["key"] for it in got}
        others = {r[0] for r in self.conn.execute(
            "SELECT item_key FROM atl_items WHERE kind='other' AND areas!='[]'")}
        self.assertFalse(keys & others)

    def test_dm_counts_the_landtage(self):
        text = ce.dm_summary(self.conn, ce.adapter("at"), TODAY, "2026-09-01",
                             config_dir=self.cfg, directory=self.eds)
        self.assertIn("*Landtage*:", text)

    def test_a_country_without_the_hook_is_unchanged(self):
        self.assertIsNone(ce.adapter("it").extra_sections)


class LandVotes(unittest.TestCase):
    """Phase 2 (28 October 2026): every Oberösterreich and Steiermark decision,
    by Klub, into atl_votes; never a member position."""

    def setUp(self):
        # The fixtures' runs are dated 12 October, before phase 2 began; the
        # one-off catch-up of pages read before then is tested on its own.
        self._since = atl.VOTES_SINCE
        atl.VOTES_SINCE = "2026-01-01"

    def tearDown(self):
        atl.VOTES_SINCE = self._since

    def test_two_decisions_at_one_sitting_keep_two_rows(self):
        conn = fresh_db()
        page = ("<p>09.07.2026 Antrag abgelehnt - mehrstimmig - Dafür: GRÜNE / Dagegen: ÖVP, FPÖ "
                "09.07.2026 Antrag angenommen - einstimmig Impressum</p>")
        atl.store_votes(conn, "ooe", "ooe/XXIX/1/2026", "u", atl.parse_ooe_votes(page), TODAY)
        got = [tuple(r) for r in conn.execute("SELECT vote_key, result FROM atl_votes "
                                              "ORDER BY vote_key")]
        self.assertEqual(got, [("ooe/XXIX/1/2026@2026-07-09", "rejected"),
                               ("ooe/XXIX/1/2026@2026-07-09#2", "adopted")])

    def test_a_store_read_before_phase_2_catches_up_once(self):
        atl.VOTES_SINCE = self._since
        conn = fresh_db()
        ins = ("INSERT INTO atl_items (item_key, land, source, kind, status, url, first_seen, "
               "detail_read, areas) VALUES (?, 'stmk', 'landtag', 'decision', ?, ?, ?, ?, '[2]')")
        conn.execute(ins, ("stmk/XIX/1/6", "Landtagsbeschluss Nr. 1", "https://x/1", "2025-01-01",
                           "2026-10-12"))
        conn.execute(ins, ("stmk/XIX/2/6", "Landtagsbeschluss Nr. 2", "https://x/2", "2025-01-01",
                           "2026-10-29"))
        due = atl.due_details(conn, "stmk", [], "2026-11-02")
        self.assertEqual(due, [("stmk/XIX/1/6", "https://x/1")])
        # Once it has a vote, it is not read again.
        atl.store_votes(conn, "stmk", "stmk/XIX/1/6", "https://x/1",
                        [{"date": "2026-01-01", "result": "adopted", "unanimous": 1, "for": [],
                          "against": [], "recorded": "x"}], "2026-11-02")
        self.assertEqual(atl.due_details(conn, "stmk", [], "2026-11-02"), [])

    def test_a_backlog_past_the_cap_rotates(self):
        conn = fresh_db()
        n = atl.MAX_VOTE_DETAILS + 10
        for i in range(n):
            conn.execute("INSERT INTO atl_items (item_key, land, source, kind, url, first_seen, "
                         "detail_read, areas) VALUES (?, 'ooe', 'landtag', 'motion', ?, ?, ?, '[]')",
                         ("ooe/XXIX/{0}/2026".format(100 + i), "https://x/{0}".format(i),
                          "2026-10-01", "2026-10-05"))
        first = atl.due_details(conn, "ooe", [], TODAY)
        for key, _ in first:
            conn.execute("UPDATE atl_items SET detail_read=? WHERE item_key=?", (TODAY, key))
        later = atl.due_details(conn, "ooe", [], "2026-10-19")
        self.assertEqual(len(first), atl.MAX_VOTE_DETAILS)
        self.assertEqual({k for k, _ in later[:10]}, {"ooe/XXIX/{0}/2026".format(100 + i)
                                                     for i in range(atl.MAX_VOTE_DETAILS, n)})

    def test_ooe_decision_lines(self):
        got = atl.parse_ooe_votes(fx("ooe-detail-law.html"))
        self.assertEqual(len(got), 1)
        v = got[0]
        self.assertEqual((v["date"], v["result"], v["unanimous"]), ("2026-07-09", "adopted", 0))
        self.assertEqual(v["for"], ["ÖVP", "FPÖ", "SPÖ"])
        self.assertEqual(v["against"], ["GRÜNE", "MFG", "NEOS"])
        self.assertTrue(v["recorded"].startswith("Antrag angenommen - mehrstimmig"))
        self.assertEqual(atl.parse_ooe_votes(fx("ooe-detail-motion.html")), [])
        one = atl.parse_ooe_votes("<p>12.03.2026 Antrag abgelehnt - einstimmig Impressum</p>")
        self.assertEqual((one[0]["result"], one[0]["unanimous"], one[0]["for"]),
                         ("rejected", 1, []))

    def test_stmk_decision_names_only_the_klubs_it_prints(self):
        v = atl.parse_stmk_votes(fx("stmk-beschluss.html"))[0]
        self.assertEqual((v["date"], v["result"], v["unanimous"]), ("2026-09-29", "adopted", 1))
        self.assertEqual((v["for"], v["against"]), (["FPÖ", "ÖVP"], []))
        self.assertEqual(atl.parse_stmk_votes(fx("stmk-detail.html")), [])
        split = atl.parse_stmk_votes(
            "<p>Landtagsbeschluss Nr. 12 3. Landtagssitzung, Dienstag, 01.10.2026 Der Beschluss "
            "wurde mehrheitlich (mit den Stimmen von FPÖ, ÖVP und SPÖ gegen die Stimmen von "
            "Grünen, KPÖ und NEOS) angenommen.</p>")[0]
        self.assertEqual((split["for"], split["against"], split["unanimous"]),
                         (["FPÖ", "ÖVP", "SPÖ"], ["Grünen", "KPÖ", "NEOS"], 0))

    def run_land(self, conn, land, today=TODAY):
        client = FakeClient()
        atl.run_land(conn, client, land, today, "2026-09-01", today, TAX, WL, log=quiet)
        return client

    def test_every_ooe_bill_and_motion_page_is_read_on_our_ground_or_not(self):
        conn = fresh_db()
        client = self.run_land(conn, "ooe")
        pages = [u for u in client.fetched if "InternetLtgBeilagenAnzeige" in u]
        n = conn.execute("SELECT COUNT(*) FROM atl_items WHERE land='ooe' AND kind IN "
                         "('bill','motion')").fetchone()[0]
        self.assertEqual(len(pages), n)
        rows = [tuple(r) for r in conn.execute(
            "SELECT vote_key, item_key, result, klubs_for, klubs_against FROM atl_votes")]
        self.assertEqual(rows, [("ooe/XXIX/1454/2026@2026-07-09", "ooe/XXIX/1454/2026",
                                 "adopted", '["ÖVP", "FPÖ", "SPÖ"]',
                                 '["GRÜNE", "MFG", "NEOS"]')])
        # Idempotent: a second run the same day reads nothing again, adds nothing.
        client = self.run_land(conn, "ooe")
        self.assertFalse([u for u in client.fetched if "InternetLtgBeilagenAnzeige" in u])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM atl_votes").fetchone()[0], 1)

    def test_an_open_ooe_item_outside_the_window_is_re_read_until_decided(self):
        conn = fresh_db()
        url = atl.OOE + "InternetLtgBeilagenAnzeige.jsp?jahr=2026&nummer=1393&gp=XXIX"
        old = ("INSERT INTO atl_items (item_key, land, source, kind, title, url, first_seen, "
               "last_seen, detail_read, areas) VALUES (?, 'ooe', 'landtag', ?, 'x', ?, ?, ?, ?, '[]')")
        conn.execute(old, ("ooe/XXIX/1393/2026", "bill", url, "2026-06-20", "2026-06-20", "2026-10-01"))
        # Too old to wait for, and a question (no decision line): never asked for.
        conn.execute(old, ("ooe/XXIX/1000/2026", "bill", url.replace("1393", "1000"),
                           "2026-01-10", "2026-01-10", "2026-10-01"))
        conn.execute(old, ("ooe/XXIX/1390/2026", "question", url.replace("1393", "1390"),
                           "2026-09-10", "2026-09-10", None))
        client = self.run_land(conn, "ooe")
        self.assertTrue(any("nummer=1393&" in u for u in client.fetched))
        self.assertFalse(any("nummer=1000&" in u or "nummer=1390&" in u for u in client.fetched))
        self.assertEqual(tuple(conn.execute("SELECT date, klubs_for FROM atl_votes WHERE "
                                            "item_key='ooe/XXIX/1393/2026'").fetchone()),
                         ("2026-07-09", '["ÖVP", "FPÖ", "SPÖ"]'))
        # Its status is now '100% abgeschlossen': closed, not read again.
        client = self.run_land(conn, "ooe", today="2026-10-26")
        self.assertFalse(any("nummer=1393&" in u for u in client.fetched))

    def test_every_stmk_landtagsbeschluss_is_read(self):
        conn = fresh_db()
        self.run_land(conn, "stmk")
        n = conn.execute("SELECT COUNT(*) FROM atl_items WHERE land='stmk' AND kind='decision'"
                         ).fetchone()[0]
        got = conn.execute("SELECT COUNT(*), MIN(unanimous) FROM atl_votes WHERE land='stmk'"
                           ).fetchone()
        self.assertEqual(tuple(got), (n, 1))

    def test_other_lands_record_no_votes(self):
        conn = fresh_db()
        for land in ("noe", "vbg", "wien"):
            self.run_land(conn, land)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM atl_votes").fetchone()[0], 0)

    def test_vote_reads_are_capped_but_our_ground_is_not(self):
        conn = fresh_db()
        rows = []
        for i in range(atl.MAX_VOTE_DETAILS + 5):
            key = "stmk/XIX/{0}/2".format(9000 + i)
            rows.append({"item_key": key, "detail": "https://x/" + key})
            conn.execute("INSERT INTO atl_items (item_key, land, source, kind, areas, first_seen) "
                         "VALUES (?, 'stmk', 'landtag', 'decision', ?, ?)",
                         (key, "[2]" if i < 3 else "[]", TODAY))
        due = atl.due_details(conn, "stmk", rows, TODAY)
        self.assertEqual(len(due), 3 + atl.MAX_VOTE_DETAILS)
        self.assertEqual([k for k, _ in due[:3]], ["stmk/XIX/9000/2", "stmk/XIX/9001/2",
                                                   "stmk/XIX/9002/2"])

    def test_edition_shows_land_votes_by_klub_without_members(self):
        conn = fresh_db()
        conn.row_factory = sqlite3.Row
        self.run_land(conn, "ooe")
        self.run_land(conn, "stmk")
        conn.execute("UPDATE atl_items SET areas='[2]' WHERE item_key='ooe/XXIX/1454/2026'")
        from src.editions import at as at_ed
        got = at_ed.landtag_votes(conn, "2026-07-01", TODAY, {})
        by = {it["key"]: it for it in got}
        v = by["landtag-vote/ooe/XXIX/1454/2026@2026-07-09"]
        self.assertEqual(v["kind"], "vote")
        text = " ".join(v["lines"])
        self.assertIn("By Klub: for ÖVP, FPÖ, SPÖ; against GRÜNE, MFG, NEOS.", text)
        self.assertIn("Member positions: none.", text)
        self.assertNotIn("DERIVED", text)
        self.assertIn("Oberösterreichischer Landtag: decision adopted at the sitting of 9 July 2026", v["takeaway"])
        # A decision on an item off our ground is stored, not shown.
        self.assertGreater(conn.execute("SELECT COUNT(*) FROM atl_votes WHERE land='stmk'"
                                        ).fetchone()[0], 0)
        self.assertTrue(all(k.startswith("landtag-vote/ooe/") or
                            k.startswith("landtag-vote/stmk/") for k in by))
        cover = " ".join(at_ed.landtag_coverage(conn))
        self.assertIn("Land votes (by Klub, every decision read): Oberösterreich 1, Steiermark", cover)


class TirolDrafts(unittest.TestCase):
    """Tirol (28 October 2026, Chris: "build it"): the Landesregierung's draft
    laws in consultation, from www.tirol.gv.at (read live that day from Chris's
    Mac; robots.txt allows the page). The Landtag's lte.tirol.gv.at is never
    fetched."""

    def test_parse(self):
        rows = atl.parse_tir_begutachtung(fx("tir-begutachtung.html"))
        self.assertEqual(len(rows), 10)
        first = rows[0]
        self.assertEqual(first["item_key"], "tir-beg/2026/734")
        self.assertEqual(first["title"],
                         "Gesetz, mit dem das Tiroler Pflanzenschutzmittelgesetz 2012 geändert wird")
        self.assertEqual((first["date"], first["date_basis"]), ("2026-10-08", "consultation"))
        self.assertEqual(first["status"], "Begutachtungsfrist: 5. November 2026")
        self.assertEqual((first["kind"], first["source"], first["land"]),
                         ("consultation", "begutachtung", "tir-beg"))
        self.assertEqual(first["url"],
                         "https://lte.tirol.gv.at/public/ggs/risLink.xhtml?gn=734&gj=2026")
        sent = [r for r in rows if r["status"].startswith("in parlamentarischer Behandlung")]
        self.assertEqual([r["item_key"] for r in sent],
                         ["tir-beg/2026/576", "tir-beg/2026/575", "tir-beg/2026/573"])
        # Keys are unique: a later 'aktuelle Fassung' link to lte is not a draft.
        self.assertEqual(len({r["item_key"] for r in rows}), 10)

    def test_long_dates(self):
        self.assertEqual(atl.de_long_date("Fassung: 8. Oktober 2026"), "2026-10-08")
        self.assertEqual(atl.de_long_date("3. Jänner 2027"), "2027-01-03")
        self.assertEqual(atl.de_long_date("1. März 2026"), "2026-03-01")
        self.assertIsNone(atl.de_long_date("31. Februar 2026"))

    def test_read_never_touches_the_landtag_host(self):
        conn = fresh_db()
        client = FakeClient()
        seen, _ours, gaps = atl.run_land(conn, client, "tir-beg", TODAY, "2026-09-01", TODAY,
                                         TAX, WL, log=quiet)
        self.assertEqual((seen, gaps), (10, []))
        self.assertEqual(client.fetched, [atl.TIR_BEG])
        self.assertFalse(any("lte.tirol" in u for u in client.fetched))
        # Dated by the Fassung, so the first read is not a baseline.
        self.assertEqual(conn.execute("SELECT SUM(baseline) FROM atl_items WHERE "
                                      "land='tir-beg'").fetchone()[0], 0)
        # The Landtag itself stays recorded as not read.
        atl.note_blocked(conn, TODAY)
        self.assertIn("lte.tirol.gv.at", atl_store.reads(conn)["tir"][5])

    def test_shown_in_the_landtage_section(self):
        conn = fresh_db()
        conn.row_factory = sqlite3.Row
        atl.run_land(conn, FakeClient(), "tir-beg", TODAY, "2026-09-01", TODAY, TAX, WL,
                     log=quiet)
        conn.execute("UPDATE atl_items SET areas='[9]' WHERE item_key='tir-beg/2026/573'")
        from src.editions import at as at_ed
        got = {it["key"]: it for it in at_ed.landtag_items(conn, "2026-08-01", TODAY, {})}
        it = got["tir-beg/2026/573"]
        self.assertIn("Tirol, Landesregierung (Begutachtung): draft law in consultation",
                      it["takeaway"])
        self.assertIn("put out for consultation 24 August 2026", it["takeaway"])
        self.assertIn("Tirol Begutachtung 12 Oct", " ".join(at_ed.landtag_coverage(conn)))


if __name__ == "__main__":
    unittest.main()


class RobotsUnreachableTests(unittest.TestCase):
    """RFC 9309 2.3.1 (12 October 2026): a 5xx or no answer for robots.txt
    is read as Disallow: /; a 4xx means no rules."""

    def _ctx(self, cause):
        import urllib.error
        from src import prov_fetch
        from src.http import FetchError

        class Client:
            user_agent = "CitizenGO-ParlMonitor/1.0"
            throttle = 0

            def get_text(self, url, *a, **k):
                raise FetchError(url, "f", "s", 1, cause)

        ctx = prov_fetch.Context.__new__(prov_fetch.Context)
        ctx.client, ctx.feed, ctx.robots, ctx._robots = Client(), "f", True, {}
        ctx.gaps = []
        ctx.gap = ctx.gaps.append
        ctx.log = lambda *a, **k: None
        ctx.robots_sleep = lambda s: None   # read_robots retries: no real waits
        return ctx, urllib.error

    def test_503_disallows(self):
        import urllib.error
        ctx, _ = self._ctx(urllib.error.HTTPError("u", 503, "x", {}, None))
        self.assertFalse(ctx.allowed("https://example.at/lpi/searchExtern"))
        self.assertTrue(ctx.gaps)

    def test_no_answer_disallows(self):
        ctx, _ = self._ctx(OSError("timed out"))
        self.assertFalse(ctx.allowed("https://example.at/x"))

    def test_404_means_no_rules(self):
        import urllib.error
        ctx, _ = self._ctx(urllib.error.HTTPError("u", 404, "x", {}, None))
        self.assertTrue(ctx.allowed("https://example.at/x"))
