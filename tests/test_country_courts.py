"""Parity package 6 (21 October 2026): constitutional and supreme courts for
the other editions (tools/country_courts.py, src/court_sources/), on real
replies trimmed into tests/fixtures/courts/parity/ (no network)."""

import importlib.util
import json
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import court_sources, courts, db  # noqa: E402
from src.http import FetchError  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "courts", "parity")
TODAY = "2026-10-21"


def tool():
    spec = importlib.util.spec_from_file_location(
        "country_courts", os.path.join(ROOT, "tools", "country_courts.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def raw(name):
    with open(os.path.join(FIX, name), "rb") as fh:
        return fh.read()


def text(name):
    return raw(name).decode("utf-8")


def store():
    return db.init_db(db.connect(":memory:"))


class FakeClient:
    """Serves fixtures by URL substring (first match wins); records the asks.
    A route whose body is an exception raises it."""

    def __init__(self, routes):
        self.routes = routes
        self.asked = []
        self.throttles = {}

    def set_host_throttle(self, host, seconds):
        self.throttles[host] = seconds

    def _find(self, url):
        self.asked.append(url)
        for part, body in self.routes:
            if part in url:
                if isinstance(body, Exception):
                    raise body
                return body
        raise FetchError(url, "test", "x", 1, "HTTP Error 404: not in the fixtures")

    def get_bytes(self, url, feed, slug, **kw):
        body = self._find(url)
        return body if isinstance(body, bytes) else body.encode("utf-8")

    def get_text(self, url, feed, slug, **kw):
        body = self._find(url)
        return body.decode("utf-8") if isinstance(body, bytes) else body

    def get_json(self, url, feed, slug, **kw):
        return json.loads(self.get_text(url, feed, slug))


class RegistryTests(unittest.TestCase):
    def test_every_reader_has_its_table_store_edition_and_job(self):
        conn = store()
        names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for cc in court_sources.countries():
            mod = court_sources.module(cc)
            self.assertTrue(mod.COURT and mod.SOURCE and callable(mod.read), cc)
            self.assertIn(cc + "_rulings", names, cc)
            self.assertIn(cc + "_rulings", db.TABLES, cc)
            store_mod = __import__("src.{0}_store".format(cc), fromlist=["TABLES"])
            self.assertIn(cc + "_rulings", store_mod.TABLES, cc)
            job = "mx-collect" if cc == "mx" else cc + "-weekly"
            src = open(os.path.join(ROOT, "jobs", job + ".sh"), encoding="utf-8").read()
            self.assertIn("python3 tools/country_courts.py {0} --budget-seconds".format(cc), src, job)

    def test_editions_carry_rulings(self):
        conn = store()
        for cc in court_sources.countries():
            conn.execute("INSERT INTO {0}_rulings (ruling_key, court, kind, date, title, areas, tier, "
                         "first_seen, last_seen) VALUES (?,?,?,?,?,?,1,?,?)".format(cc),
                         ("k", "Court", "ruling", "2026-10-18", "t", "[2]", "2026-10-01", "2026-10-18"))
            ed = __import__("src.editions." + cc, fromlist=["COUNTRY"])
            got = [i for i in ed.COUNTRY.items(conn, "2026-10-14", TODAY, {}) if i["kind"] == "ruling"]
            self.assertEqual(len(got), 1, cc)

    def test_the_section_heading_is_found_by_the_country_home(self):
        from src import country_edition as ce, country_home
        heading = dict((k, h) for k, h, _s, _p in ce.SECTIONS)["ruling"]
        self.assertTrue(country_home._COURT.search(heading))
        self.assertNotEqual(heading.lower(), "courts")


class ToolTests(unittest.TestCase):
    def test_window_seeds_then_reads_four_weeks(self):
        cc_tool = tool()
        conn = store()
        self.assertEqual(cc_tool.window_start(conn, "nl", TODAY), "2026-06-23")
        conn.execute("INSERT INTO nl_rulings (ruling_key, court, kind) VALUES ('x', 'HR', 'ruling')")
        self.assertEqual(cc_tool.window_start(conn, "nl", TODAY), "2026-09-23")

    def test_collect_stores_classifies_and_records_gaps(self):
        cc_tool = tool()
        conn = store()
        client = FakeClient([("rechtspraak", text("nl_feed.xml"))])
        read, new, ours, gaps = cc_tool.collect(conn, "nl", client, TODAY, log=lambda *a: None)
        self.assertEqual((read, new, gaps), (3, 3, 0))
        self.assertGreaterEqual(ours, 1)                      # the trafficking judgment
        again = cc_tool.collect(conn, "nl", client, TODAY, log=lambda *a: None)
        self.assertEqual(again[1], 0)
        bad = FakeClient([("rechtspraak", FetchError("u", "f", "s", 1, "timed out"))])
        got = cc_tool.collect(conn, "nl", bad, TODAY, log=lambda *a: None)
        self.assertEqual(got[3], 1)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM gaps WHERE feed='nl-courts'").fetchone()[0], 1)

    def test_until_ends_the_readers_window_but_rows_are_seen_today(self):
        # 15 December 2026: Austria's reader stops at ten pages a window, so the
        # backfill walks it a half-year at a time.
        from unittest import mock
        cc_tool = tool()
        conn = store()
        seen = {}
        import types

        def read(client, since, today, log=print, out_of_time=None):
            seen["window"] = (since, today)
            return [{"ruling_key": "nl:1", "date": "2015-03-01", "title": "t"}], []
        mod = types.SimpleNamespace(COURT="X", SOURCE="s", read=read)
        with mock.patch.object(cc_tool.court_sources, "module", return_value=mod):
            cc_tool.collect(conn, "nl", FakeClient([]), TODAY, since="2015-01-01",
                            until="2015-06-30", log=lambda *a: None)
        self.assertEqual(seen["window"], ("2015-01-01", "2015-06-30"))
        self.assertEqual(conn.execute("SELECT first_seen FROM nl_rulings").fetchone()[0], TODAY)

    def test_croatias_issue_cap_can_be_lifted_for_a_past_year(self):
        import importlib
        from unittest import mock
        from src.court_sources import hr
        with mock.patch.dict(os.environ, {"HR_COURTS_MAX_ISSUES": "400"}):
            self.assertEqual(importlib.reload(hr).MAX_ISSUES, 400)
        with mock.patch.dict(os.environ, {"HR_COURTS_MAX_ISSUES": ""}):
            self.assertEqual(importlib.reload(hr).MAX_ISSUES, 45)

    def test_a_backfill_lifts_a_readers_page_cap(self):
        import types
        from unittest import mock
        cc_tool = tool()
        mod = types.SimpleNamespace(COURT="X", SOURCE="s", MAX_PAGES=6,
                                    read=lambda client, since, today, **k: ([], []))
        with mock.patch.object(cc_tool.court_sources, "module", return_value=mod), \
                mock.patch.dict(os.environ, {"COURTS_PAGE_CAP": "2000"}):
            cc_tool.collect(store(), "nl", FakeClient([]), TODAY, since="2010-01-01", log=lambda *a: None)
        self.assertEqual(mod.MAX_PAGES, 2000)

    def test_deadline(self):
        clock = iter([0, 5, 11]).__next__
        d = tool().Deadline(10, clock=clock)
        self.assertFalse(d.out())
        self.assertTrue(d.out())
        self.assertFalse(tool().Deadline(None).out())


class ClassifyTests(unittest.TestCase):
    def test_list_of_taxonomies_is_a_union(self):
        tax = courts.load_taxonomy("be")
        self.assertIsInstance(tax, list)
        self.assertEqual(len(tax), 2)
        areas, terms, tier = courts.classify(courts.load_taxonomy("fr"),
                                             "Décision n° 2026-910 DC: Loi relative au droit à l’aide à mourir")
        self.assertIn(2, areas)
        self.assertEqual(courts.classify([], "anything"), ([], [], None))

    def test_single_countries_unchanged(self):
        self.assertNotIsInstance(courts.load_taxonomy("pt"), list)


class ReaderTests(unittest.TestCase):
    def test_fr_constit(self):
        from src.court_sources import fr
        files = fr.increments(text("fr_listing.html"))
        self.assertIn(("2026-10-19", "CONSTIT_20261019-211152.tar.gz"), files)
        client = FakeClient([("CONSTIT_20261019", raw("fr_increment.tar.gz")),
                             ("CONSTIT/", text("fr_listing.html"))])
        rows, gaps = fr.read(client, "2026-10-10", TODAY)
        self.assertEqual(gaps, [])
        self.assertEqual(sum("CONSTIT_" in u for u in client.asked), 1)    # only the new increment
        qpc = [r for r in rows if r["case_no"] == "2026-1224 QPC"][0]
        self.assertEqual(qpc["date"], "2026-10-08")
        self.assertTrue(qpc["summary"].startswith("LE CONSEIL CONSTITUTIONNEL A ÉTÉ SAISI"))
        self.assertIn("Conformité", qpc["decision"])
        self.assertTrue(qpc["url"].startswith("https://www.conseil-constitutionnel.fr/"))
        self.assertFalse([r for r in rows if r["formation"] == "ORGA"])

    def test_fr_constit_after_a_full_redump(self):
        # 22 November 2026: on 8 November the DILA re-dumped CONSTIT and removed
        # every increment; "layout may have changed" was a false alarm.
        from src.court_sources import fr
        only_dump = ('<a href="DILA_CONSTIT_Presentation_20170824.pdf">x</a>'
                     '<a href="Freemium_constit_global_20261108-140000.tar.gz">x</a>')
        self.assertEqual(fr.full_dumps(only_dump),
                         [("2026-11-08", "Freemium_constit_global_20261108-140000.tar.gz")])

        def client():
            return FakeClient([("Freemium_constit_global_20261108", raw("fr_increment.tar.gz")),
                               ("CONSTIT/", only_dump)])
        # The dump is inside the window and newer than every increment: read.
        c = client()
        rows, gaps = fr.read(c, "2026-10-25", "2026-11-21", log=lambda *a: None)
        self.assertEqual(gaps, [])
        self.assertEqual(sum("Freemium_" in u for u in c.asked), 1)
        self.assertIn("2026-1224 QPC", [r["case_no"] for r in rows])   # 2026-10-08, in the lookback
        # Decisions older than the lookback are left out.
        rows, gaps = fr.read(client(), "2026-12-20", "2026-12-28", log=lambda *a: None)
        self.assertEqual((rows, gaps), ([], []))
        # A dump older than the window is not read, and is not a gap either.
        c = client()
        rows, gaps = fr.read(c, "2026-11-10", "2026-11-28", log=lambda *a: None)
        self.assertEqual((rows, gaps), ([], []))
        self.assertFalse([u for u in c.asked if "Freemium_" in u])
        # An increment newer than the dump: the increments alone, as before.
        both = only_dump + '<a href="CONSTIT_20261119-211152.tar.gz">x</a>'
        c = FakeClient([("CONSTIT_20261119", raw("fr_increment.tar.gz")), ("CONSTIT/", both)])
        rows, gaps = fr.read(c, "2026-10-25", "2026-11-21", log=lambda *a: None)
        self.assertEqual(gaps, [])
        self.assertFalse([u for u in c.asked if "Freemium_" in u])
        # A backfill from 2010 (15 December 2026) reads the dump, then the increments.
        c = FakeClient([("Freemium_constit_global_20261108", raw("fr_increment.tar.gz")),
                        ("CONSTIT_20261119", raw("fr_increment.tar.gz")), ("CONSTIT/", both)])
        rows, gaps = fr.read(c, "2010-01-01", "2026-12-15", log=lambda *a: None)
        self.assertEqual(gaps, [])
        self.assertEqual(sum("Freemium_" in u for u in c.asked), 1)
        self.assertIn("2026-1224 QPC", [r["case_no"] for r in rows])
        # Neither increments nor a dump: the layout gap.
        rows, gaps = fr.read(FakeClient([("CONSTIT/", "<html></html>")]), "2026-10-25", "2026-11-21")
        self.assertEqual(len(gaps), 1)
        self.assertIn("neither", gaps[0])

    def test_es_boe(self):
        from src.court_sources import es
        client = FakeClient([("sumario/20261012", text("es_sumario_20261012.json"))])
        rows, gaps = es.read(client, "2026-10-11", "2026-10-12")
        self.assertEqual(gaps, [])                      # the 11th: not in fixtures, a 404, not a gap
        r = rows[0]
        self.assertEqual(r["ruling_key"], "es:STC59/2026")
        self.assertEqual(r["date"], "2026-09-08")
        self.assertEqual(r["formation"], "Pleno")
        self.assertIn("Recurso de inconstitucionalidad 1301-2024", r["case_no"])
        self.assertEqual(len(es.days("2026-10-11", "2026-10-12")), 1)      # no Sunday

    def test_nl_feed(self):
        from src.court_sources import nl
        rows = nl.parse(text("nl_feed.xml"))
        self.assertEqual(len(rows), 3)
        self.assertTrue(all(r["ruling_key"].startswith("ECLI:NL:HR:") for r in rows))
        self.assertTrue(all(re.match(r"\d{4}-\d{2}-\d{2}$", r["date"]) for r in rows))

    def test_at_ris_and_press_fallback(self):
        from src.court_sources import at
        rows = {}
        self.assertEqual(at.parse(json.loads(text("at_ris.json")), rows), 3)
        r = list(rows.values())[0]
        self.assertTrue(r["ruling_key"].startswith("at:ECLI:AT:VFGH:"))
        self.assertTrue(r["url"].startswith("https://www.ris.bka.gv.at/Dokument.wxe"))
        press = ('<rss><item><title>Weinkomitee</title><link>https://www.vfgh.gv.at/medien/W.de.php</link>'
                 '<pubDate>Thu, 15 Oct 2026 10:00:00 +0200</pubDate><description><![CDATA[<p>Nicht '
                 'gedeckt (G 99/2024, V 56/2024)</p>]]></description></item><item><title>Offene Tür'
                 '</title><pubDate>19 Oct 2026</pubDate><description>Besuch</description></item></rss>')
        refused = FakeClient([("data.bka.gv.at", FetchError("u", "f", "s", 1, "robots.txt disallows")),
                              ("rss_Feed", press)])
        rows, gaps = at.read(refused, "2026-10-01", TODAY)
        self.assertEqual([r["case_no"] for r in rows], ["G 99/2024, V 56/2024"])
        self.assertEqual(len(gaps), 1)

    def test_it_gazzetta(self):
        from src.court_sources import it
        self.assertEqual(it.decided("8 luglio - 8 ottobre 2026"), "2026-07-08")
        client = FakeClient([("ricercaArchivioCompleto", text("it_index.html")),
                             ("caricaDettaglioAtto", text("it_detail.html")),
                             ("caricaDettaglio/home", text("it_issue.html"))])
        rows, gaps = it.read(client, "2026-10-14", TODAY, known={"it:164/2026": "2026-07-07"})
        self.assertEqual(gaps, [])
        keys = sorted(r["ruling_key"] for r in rows)
        self.assertEqual(keys, ["it:163/2026", "it:164/2026"])
        full = [r for r in rows if r["ruling_key"] == "it:163/2026"][0]
        self.assertIn("Illegittimita' costituzionale", full["summary"])
        self.assertIsNone([r for r in rows if r["ruling_key"] == "it:164/2026"][0]["summary"])
        self.assertEqual(sum("caricaDettaglioAtto" in u for u in client.asked), 1)   # known: not read

    def test_be_nuxt_payload(self):
        from src.court_sources import be
        payload = json.dumps([
            {"data": 1}, ["ShallowReactive", 2], {"judgments": 3}, [4],
            {"nr": 5, "judgmentDateISO": 6, "courtVerdict": 7, "description": 8,
             "availablePart": 9, "keywords": 10, "filePath": 11},
            "118/2026", "2026-10-01", "Recours en annulation",
            "Loi du 18 décembre 2025 « portant des dispositions diverses »<br>(article 103)",
            "Rejet du recours", "Procédure préliminaire - Irrecevabilité", "/public/f/2026/2026-118f.pdf"])
        page = '<script type="application/json" id="__NUXT_DATA__" data-ssr="true">{0}</script>'.format(payload)
        rows = be.parse(page)
        self.assertEqual(len(rows), 1)
        r = rows[0]
        self.assertEqual((r["ruling_key"], r["date"], r["decision"]), ("be:118/2026", "2026-10-01",
                                                                       "Rejet du recours"))
        self.assertEqual(r["url"], "https://fr.const-court.be/public/f/2026/2026-118f.pdf")
        self.assertIn("; (article 103)", r["title"])
        rows, gaps = be.read(FakeClient([("judgments", page)]), "2025-12-01", TODAY)
        self.assertEqual(len(rows), 1)                 # this year's page and last year's, merged

    def test_hu_next_data(self):
        from src.court_sources import hu
        rows = hu.parse(text("hu_latest.html"))
        self.assertEqual(len(rows), 3)
        self.assertTrue(rows[0]["ruling_key"].startswith("hu:"))
        self.assertTrue(rows[0]["url"].startswith("https://alkotmanybirosag.hu/a-legfrissebb-dontesek/"))
        self.assertIsNone(hu.parse("<html>no data</html>"))

    def test_hu_case_database_for_earlier_years(self):
        from src.court_sources import hu
        xml = text("hu_casedb_2012.xml")
        rows = hu.parse_case_db(xml)
        self.assertEqual(len(rows), 4)
        r = rows[0]
        self.assertEqual(r["ruling_key"], "hu:II/2559/2012")      # zero padding dropped, as the posts key
        self.assertEqual(r["date"], "2012-12-28")                 # the decision date, sor5
        self.assertEqual(r["formation"], "határozat")
        self.assertTrue(r["title"].startswith("45/2012. (XII. 29.) AB határozat: "))
        self.assertEqual(r["url"], "https://alkotmanybirosag.hu/ugyadatlap/?id=B139EF59DD213D0BC1257ADA00524EC0")
        self.assertEqual(rows[2]["formation"], "végzés")
        self.assertIsNone(hu.parse_case_db("<html>no list</html>"))
        self.assertEqual(hu.case_key("600/B/2010. számú AB ügy"), "600/B/2010")   # the pre-2012 numbering
        self.assertEqual(hu.case_key("IV/01451/2014. számú AB ügy"), "IV/1451/2014")
        self.assertIsNone(hu.case_key("nincs"))
        # A deep --since reads the database a year at a time, skips cases already held,
        # and still reads the posts; an unreadable year is a gap, not a stop.
        client = FakeClient([("hatarozat_evszam=2012", xml), ("legfrissebb", text("hu_latest.html"))])
        rows, gaps = hu.read(client, "2011-01-01", TODAY, log=lambda *a: None,
                             known={"hu:II/2602/2012": "2012-12-18"})
        keys = [x["ruling_key"] for x in rows]
        self.assertIn("hu:II/2559/2012", keys)
        self.assertNotIn("hu:II/2602/2012", keys)
        self.assertTrue(any("2011" in g for g in gaps))
        self.assertTrue(any("evszam=2026" in u for u in client.asked))
        # The weekly window never touches the database.
        client = FakeClient([("legfrissebb", text("hu_latest.html"))])
        hu.read(client, "2026-11-20", TODAY, log=lambda *a: None)
        self.assertFalse(any("mkab" in u for u in client.asked))

    def test_sk_register_and_text(self):
        from src.court_sources import sk
        rows = sk.parse_register(text("sk_register.html"))
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(r["case_no"].startswith("PL. ÚS") for r in rows))
        self.assertEqual(sk.operative(text("sk_text.html")), "Konanie zastavuje.")

    def test_sk_titles_without_case_or_date(self):
        # 2015-18 register titles print neither the case nor the date, and
        # pre-2012 ones only "z <date>": both were skipped (2016-17 held none).
        from src.court_sources import sk
        page = (
            '<td>186/2016&nbsp;Z.&nbsp;z.</td> <td><a href="186/">Nález Ústavného súdu Slovenskej '
            'republiky vo veci vyslovenia nesúladu § 7 ods. 1 zákona č. 2/1991 Zb.</a>'
            '<td>290/2010&nbsp;Z.&nbsp;z.</td> <td><a href="290/">Nález Ústavného súdu Slovenskej '
            'republiky z 18. mája 2010 vo veci vyslovenia nesúladu ustanovení</a>'
            '<td>3/2021&nbsp;Z.&nbsp;z.</td> <td><a href="3/">Rozhodnutie pléna Ústavného súdu '
            'Slovenskej republiky zo 17. marca 2021, ktorým sa mení a dopĺňa Spravovací a rokovací '
            'poriadok</a>')
        page += ('<td>13/2024&nbsp;Z.&nbsp;z.</td> <td><a href="13/">Nález Ústavného súdu Slovenskej '
                 'republiky sp. zn. PL. ÚS 17/2022 z 13. decembra 2023 vo veci vyslovenia nesúladu</a>')
        rows = {r["ruling_key"]: r for r in sk.parse_register(page)}
        self.assertEqual(sorted(rows), ["sk:13/2024", "sk:186/2016", "sk:290/2010"])
        # The optional case must not stop short and drop the date (PR 1910's slip).
        self.assertEqual(rows["sk:13/2024"]["date"], "2023-12-13")
        self.assertEqual(rows["sk:13/2024"]["case_no"], "PL. ÚS 17/2022, 13/2024 Z. z.")
        self.assertEqual(rows["sk:290/2010"]["date"], "2010-05-18")
        r = rows["sk:186/2016"]
        self.assertIsNone(r["date"])
        sk.fill_from_text(r, "Typ: Nález Dátum schválenia: 16.03.2016 Dátum vyhlásenia: 30.05.2016 "
                             "NÁLEZ Ústavného súdu Slovenskej republiky sp. zn. PL. ÚS 31/2015 zo 16. marca")
        self.assertEqual(r["date"], "2016-03-16")
        self.assertEqual(r["case_no"], "PL. ÚS 31/2015, 186/2016 Z. z.")

    def test_hr_issue_and_article(self):
        from src.court_sources import hr
        rows, issues = hr.parse_issue(text("hr_issue.html"))
        self.assertEqual(issues, [(119, "2026-10-19")])
        self.assertEqual([r["date"] for r in rows], ["2026-09-09", "2026-09-09"])
        self.assertTrue(hr.operative(text("hr_article.html")).startswith("ODLUKU I. Ustavne tužbe se usvajaju"))
        # A decision dated before its case was filed is a misprint: the gazette's date.
        rows, _ = hr.parse_issue(text("hr_issue.html").replace(
            "U-IIIA-79/2025 od 9. rujna 2026", "U-IIIA-79/2025 od 9. rujna 2016"))
        self.assertEqual([r["date"] for r in rows], ["2026-10-19", "2026-09-09"])

    def test_ch_day_list(self):
        from src.court_sources import ch
        rows = ch.parse_day(text("ch_day.html"))
        self.assertGreaterEqual(len(rows), 3)
        r = rows[0]
        self.assertEqual(r["ruling_key"], "ch:4A_524/2025")
        self.assertEqual(r["date"], "2026-05-11")
        self.assertTrue(r["formation"].startswith("Droit des contrats"))
        self.assertNotIn("Droit des contrats", r["summary"])      # the area label is not classified

    def test_ie_bailii_and_irish_legal(self):
        from src.court_sources import ie
        listed = ie.parse_bailii(text("ie_bailii_recent.html"))
        keys = [r["ruling_key"] for r in listed]
        self.assertEqual(keys[0], "ie:2026_IESC_44")
        self.assertEqual(keys.count("ie:2026_IESC_41"), 1)          # one row per citation
        self.assertIn("ie:2026_IESC_32", keys)                      # from the link, not the typo
        self.assertTrue(all(r["formation"] in ie.COURTS.values() for r in listed))
        harte = listed[0]
        self.assertEqual((harte["date"], harte["title"]), ("2026-10-20", "Harte v Bank of Ireland"))
        self.assertEqual(harte["url"], "https://www.bailii.org/ie/cases/IESC/2026/2026IESC44.html")
        got, oldest = ie.parse_il_list(text("ie_il_case_reports.html"))
        self.assertTrue(got and all(h.split(":")[0] in ie.IL_PREFIXES for _d, _u, h in got))
        self.assertLess(oldest, got[0][0])
        fields, body = ie.parse_il_article(text("ie_il_article.html"))
        self.assertEqual(fields["Citation"], "[2026] IESC 44")
        self.assertEqual(fields["Court"], "Supreme Court")
        self.assertIn("interest rate variation clause", body)
        self.assertNotIn("www2.courts.ie", body)

    def test_ie_high_court_and_headlines_without_a_colon(self):
        from src.court_sources import ie
        box = ('<div class="sfn-news-box__content"><time datetime="{0}"></time><h3> '
               '<a href="https://www.irishlegal.com/articles/{1}">{2}</a></h3></div>')
        page = "".join(box.format(*r) for r in (
            ("2026-12-16", "a", "Supreme Court opines on causation in manslaughter cases"),
            ("2026-12-15", "b", "High Court: Meta and WhatsApp fail to quash regulator decision"),
            ("2026-12-11", "c", "NI Court of Appeal: Questions answered on safe access zones"),
            ("2026-12-10", "d", "Circuit Court: Court grants decree of nullity"),
            ("2026-12-09", "e", "NI High Court: Challenge fails")))
        got, oldest = ie.parse_il_list(page)
        self.assertEqual([h for _d, _u, h in got],
                         ["Supreme Court: Supreme Court opines on causation in manslaughter cases",
                          "High Court: Meta and WhatsApp fail to quash regulator decision"])
        self.assertEqual(oldest, "2026-12-09")
        listed = ie.parse_bailii('<li><a href="/ie/cases/IEHC/2026/2026IEHC859.html">Meta v '
                                 'Coimisiún na Meán (Approved) [2026] IEHC 859 (15 December 2026)'
                                 '</a></li>')
        self.assertEqual([(r["ruling_key"], r["formation"], r["date"]) for r in listed],
                         [("ie:2026_IEHC_859", "High Court", "2026-12-15")])

    def test_ie_bailii_rows_without_approved(self):
        # 23 December 2026: BAILII dropped "(Approved)" from mid-October; the
        # list looked stalled at 13 October while it ran to mid-December.
        from src.court_sources import ie
        listed = ie.parse_bailii(text("ie_bailii_recent_2026-12-23.html"))
        by = {r["ruling_key"]: r for r in listed}
        self.assertEqual(by["ie:2026_IESC_51"]["date"], "2026-12-01")
        self.assertEqual(by["ie:2026_IESC_51"]["title"],
                         "Minister for Justice v Patrick Sparling, Daniel O'Brien and James Coffey")
        self.assertEqual(by["ie:2026_IEHC_875"]["date"], "2026-12-14")
        self.assertEqual(by["ie:2026_IESC_42"]["date"], "2026-10-13")   # still "(Approved)"
        self.assertFalse([r for r in listed if not r["date"]])
        client = FakeClient([("bailii.org/recent-decisions-ie", text("ie_bailii_recent_2026-12-23.html")),
                             ("category/case-reports", "<html></html>")])
        rows, gaps = ie.read(client, "2026-11-01", "2026-12-23")
        self.assertIn("ie:2026_IEHC_875", {r["ruling_key"] for r in rows})
        self.assertFalse([g for g in gaps if "nothing newer" in g or "without a readable date" in g])
        _rows, gaps = ie.read(FakeClient([("bailii.org/recent-decisions-ie",
                                           '<li><a href="/ie/cases/IESC/2026/2026IESC52.html">X v Y '
                                           '[2026] IESC 52 (Dec 2026)</a></li>'),
                                          ("category/case-reports", "<html></html>")]),
                              "2026-11-01", "2026-12-23")
        self.assertTrue([g for g in gaps if "without a readable date" in g])

    def test_ie_read_merges_on_citation_and_never_asks_courts_ie(self):
        from src.court_sources import ie
        harte = ("https://www.irishlegal.com/articles/supreme-court-bank-of-ireland-prevails-"
                 "in-interest-rate-variation-clause-challenge")
        client = FakeClient([("bailii.org/recent-decisions-ie", text("ie_bailii_recent.html")),
                             ("category/case-reports?page=", "<html></html>"),
                             ("category/case-reports", text("ie_il_case_reports.html")),
                             (harte, text("ie_il_article.html")),
                             ("irishlegal.com/articles/", "<html></html>")])
        rows, gaps = ie.read(client, "2026-10-01", "2026-11-03")
        self.assertFalse([u for u in client.asked if "courts.ie" in u])
        by = {r["ruling_key"]: r for r in rows}
        h = by["ie:2026_IESC_44"]
        self.assertEqual(h["date"], "2026-10-20")                   # BAILII's date, not the report's
        self.assertIn("bailii.org", h["url"])
        self.assertIn("EURIBOR", h["summary"])
        self.assertIn("Gerard Hogan", h["summary"])
        self.assertNotIn("ie:2026_IESC_40", by)                     # 30 July: out of the window
        self.assertFalse([g for g in gaps if "nothing newer" in g])  # 20 Oct is within 21 days
        self.assertEqual([u for u in client.asked if "case-reports" in u],
                         [ie.IL_LIST, ie.IL_LIST + "?page=2"])     # never page 1 twice
        _rows, stale = ie.read(client, "2026-11-20", "2026-11-25")
        self.assertTrue([g for g in stale if "nothing newer than 2026-10-20" in g])

    def test_br_informativo(self):
        from src.court_sources import br
        self.assertEqual(br.latest_number(text("br_index.html")), 1233)
        pub, rows = br.parse_edition(raw("br_edition_1233.htm").decode("cp1252"), 1233)
        self.assertEqual(pub, "2026-10-19")
        keys = [r["ruling_key"] for r in rows]
        self.assertIn("br:ADI 7.512/AM", keys)
        adi = rows[keys.index("br:ADI 7.512/AM")]
        self.assertEqual(adi["date"], "2026-10-07")
        self.assertTrue(adi["summary"])

    def test_ar_novedades(self):
        from src.court_sources import ar
        rows = ar.parse(json.loads(text("ar_novedades.json")))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["date"], "2026-10-14")
        self.assertTrue(rows[0]["summary"])

    def test_mx_comunicados_dates(self):
        from src.court_sources import mx
        client = FakeClient([("comunicados", text("mx_list.html"))])
        seed, _g = mx.read(client, "2026-06-23", TODAY)
        self.assertTrue(seed)
        self.assertTrue(all(r["date"] is None for r in seed))           # the seed is never news
        known = {r["ruling_key"]: None for r in seed[1:]}
        weekly, _g = mx.read(client, "2026-09-23", TODAY, known=known)
        new = [r for r in weekly if r["ruling_key"] not in known]
        self.assertEqual([r["date"] for r in new], [TODAY])
        self.assertTrue(any(r["kind"] == "ruling" for r in weekly))

    def test_pl_list(self):
        from src.court_sources import pl
        rows = pl.parse(text("pl_list.html"))
        self.assertEqual(rows[0]["ruling_key"], "pl:K21/26")
        self.assertEqual(rows[0]["date"], "2026-09-22")
        self.assertTrue(pl.pages(text("pl_list.html")))


class SectionTests(unittest.TestCase):
    def test_irish_section_lines(self):
        conn = store()
        conn.execute("INSERT INTO ie_rulings (ruling_key, court, kind, date, title, url, areas, tier, "
                     "first_seen, last_seen, decision) VALUES ('ie:2026_IESC_44', 'Supreme Court', "
                     "'ruling', '2026-10-20', 'A v B', 'https://www.courts.ie/x', '[9]', 1, "
                     "'2026-10-01', '2026-10-20', 'Dismiss Appeal')")
        got = courts.section_lines(conn, "ie", "2026-10-14", TODAY)
        self.assertEqual(got[0], "## Court rulings (1)")
        self.assertIn("[A v B](https://www.courts.ie/x)", got[2])
        empty = courts.section_lines(store(), "ie", "2026-10-14", TODAY)
        self.assertIn("No ruling", empty[2])


if __name__ == "__main__":
    unittest.main()
