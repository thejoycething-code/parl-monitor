"""The Netherlands' government documents reader (src/gov_doc_sources/nl.py):
Kamerbrieven from the Tweede Kamer's OData and the Staatsblad, on fixtures
captured live on 16 October 2026."""

import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, gov_docs as G  # noqa: E402
from src.gov_doc_sources import nl  # noqa: E402

TODAY = "2026-10-16"
FIX = os.path.join(ROOT, "tests", "fixtures", "gov_docs", "nl")


def fixture(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as fh:
        return fh.read()


def _gaps_europe(name):
    import gzip
    with gzip.open(os.path.join(ROOT, "tests", "fixtures", "gaps_europe", name + ".gz")) as fh:
        return fh.read().decode("utf-8")


class FakeClient:
    """Serves the fixtures: the first Kamerbrieven page links a second; the
    Staatsblad day page lists 321 and 322; 312 and 294 exist, every other
    number is a 404 (so the walk spends its budget on misses, as it would on
    a gap in the sequence)."""

    def __init__(self, stb_today="staatsblad_today.html"):
        self.urls = []
        self.stb_today = stb_today

    def get_json(self, url, feed, slug, *a, **kw):
        self.urls.append(url)
        if "/OData/v4/2.0/Zaak?" in url:              # the voorhang Zaken (20 October 2026)
            return json.loads(_gaps_europe("nl_voorhang.json"))
        if url.startswith(nl.ODATA):
            if "skiptoken" in url:
                return json.loads(fixture("kamerbrieven_last.json"))
            reply = json.loads(fixture("kamerbrieven_p1.json"))
            reply["@odata.nextLink"] = nl.ODATA + "?$skiptoken=1"
            return reply
        raise AssertionError(url)

    def get_text(self, url, feed, slug, *a, **kw):
        self.urls.append(url)
        if url.startswith(nl.SRU + "?"):              # KOOP's SRU (22 October 2026)
            self.headers = kw.get("headers")
            for pub, name in (("Staatsblad", "sru_stb.xml"), ("Staatscourant", "sru_stcrt.xml"),
                              ("Kamerstuk", "sru_kst.xml")):
                if "publicatienaam%3D%3D" + pub in url:
                    return fixture(name)
            raise AssertionError(url)
        if url == nl.IC_RSS:
            return fixture("ic_rss.xml")
        if "/wgk/_events/" in url:                    # the Wetgevingskalender (20 October 2026)
            return '<events><event itempath="WGK028297/1/xml" action="Toegevoegd" /></events>'
        if "/wgk/WGK028297/" in url:
            return _gaps_europe("nl_wgk_WGK028297.xml")
        if url == nl.STB_TODAY:
            return fixture(self.stb_today) if self.stb_today else "<html>no publications</html>"
        name = url.rsplit("/", 1)[-1]
        if os.path.exists(os.path.join(FIX, name)):
            return fixture(name)
        raise Exception("fetch failed after 1 attempt(s) for x: {0} (HTTP Error 404: Not Found)".format(url))


class ParserTests(unittest.TestCase):
    def test_kamerbrieven(self):
        got = nl.parse_kamerbrieven(json.loads(fixture("kamerbrieven_p1.json")))
        self.assertEqual(len(got), 25)
        e = {x["doc_id"]: x for x in got}["kb:2026D51046"]
        self.assertEqual(e["title"], "Kabinetsreactie advies Gezondheidsraad Transgenderzorg voor Jongeren")
        self.assertEqual(e["doc_type"], "publication")
        self.assertTrue(e["body"].startswith("minister"))
        self.assertEqual(e["published"][:7], "2026-10")
        self.assertIn("2026D51046", e["url"])
        self.assertTrue(all(x["body"] for x in got))

    def test_kamerbrieven_url_is_a_window_filter(self):
        url = nl.kb_url(TODAY)
        self.assertIn("Datum%20ge%202026-07-16", url)
        self.assertIn("%27Brief%20regering%27", url)
        self.assertNotIn(" ", url)

    def test_staatsblad_day_page(self):
        self.assertEqual(nl.stb_numbers(fixture("staatsblad_today.html"), 2026), [321, 322])

    def test_staatsblad_item(self):
        e = nl.parse_stb(fixture("stb-2026-294.html"), 2026, 294)
        self.assertEqual(e["doc_id"], "stb:2026-294")
        self.assertEqual(e["doc_type"], "law")
        self.assertIn("conversiehandelingen", e["title"])
        self.assertEqual(e["published"][:4], "2026")
        self.assertTrue(e["body"].startswith("Ministerie van"))
        amvb = nl.parse_stb(fixture("stb-2026-321.html"), 2026, 321)
        self.assertEqual(amvb["doc_type"], "regulation")
        self.assertIn("AMvB", amvb["status"])
        self.assertIsNone(nl.parse_stb("<html></html>", 2026, 1))


class CollectTests(unittest.TestCase):
    def test_collect(self):
        conn = db.init_db(db.connect(":memory:"))
        client = FakeClient()
        listed, kept, gaps = G.collect(conn, "nl", client, TODAY, read_text=False, log=lambda *a: None)
        self.assertEqual(gaps, 0)
        rows = {r["doc_id"]: dict(r) for r in conn.execute("SELECT * FROM gov_docs WHERE cc='nl'")}
        # Kamerbrieven on our ground: tier 1 only (publications)
        self.assertIn("kb:2026D51046", rows)
        self.assertEqual(rows["kb:2026D51046"]["doc_type"], "publication")
        self.assertTrue(all(r["tier"] == 1 for k, r in rows.items() if k.startswith("kb:")))
        # Staatsblad: the conversion-practices act and the human trafficking act
        self.assertIn("stb:2026-294", rows)
        self.assertEqual(rows["stb:2026-294"]["doc_type"], "law")
        self.assertIn("stb:2026-312", rows)
        self.assertNotIn("stb:2026-322", rows)             # nuclear energy: not our ground
        # The walk is bounded by its page budget: on this first run (no run
        # recorded, so a catch-up of the 92-day window, src/gov_docs.py
        # CATCH-UP, 21 October 2026) in proportion to the longer lookback.
        # 22 October 2026: the Staatsblad comes from KOOP's SRU (one request),
        # so no publication page is walked
        stb_pages = [u for u in client.urls if "/stb-" in u]
        self.assertEqual(stb_pages, [])
        self.assertEqual(len([u for u in client.urls if "publicatienaam%3D%3DStaatsblad" in u]), 1)
        self.assertTrue(any("skiptoken" in u for u in client.urls))   # paged by nextLink
        runs = {r[0]: r for r in conn.execute("SELECT source, ok, listed, kept FROM gov_doc_runs")}
        self.assertEqual(runs["kb"][1], 1)
        self.assertEqual(runs["stb"][1], 1)
        # 20 October 2026: the voorhang terms ('vh') are deadlines; the one on our
        # ground in the fixture closes on 4 November 2026
        dl = G.deadline_rows(conn, "nl", TODAY, "2027-12-31")
        self.assertEqual([(r["doc_id"], r["closing_date"]) for r in dl], [("vh:2026Z19937", "2026-11-04")])
        self.assertEqual(runs["vh"][1], 1)
        self.assertEqual(runs["ic"][1], 1)
        # KOOP's SRU and the consultations feed (22 October 2026)
        for code in ("stcrt", "kst", "icrss"):
            self.assertEqual(runs[code][1], 1, code)
        self.assertIn("kst:30486-45", rows)                # Evaluatie Embryowet; Motie
        self.assertEqual(rows["kst:30486-45"]["doc_type"], "publication")
        self.assertFalse([k for k in rows if k.startswith("kst:") and rows[k]["tier"] != 1])
        self.assertIn("icrss:wijzigingalcoholbesluit2026", rows)
        self.assertEqual(rows["icrss:wijzigingalcoholbesluit2026"]["doc_type"], "consultation")

    def test_staatsblad_with_no_publication_today_probes_an_estimate(self):
        client = FakeClient(stb_today=None)
        got = nl.fetch_staatsblad_pages(client, TODAY)
        # The estimate (day 289 x 1.12 = 323) is a 404; the probe walks down to 322.
        self.assertEqual(got.gaps, [])
        ids = [e["doc_id"] for e in got.entries]
        self.assertEqual(ids[0], "stb:2026-322")
        self.assertIn("stb:2026-294", ids)

    def test_unreadable_day_page_is_a_gap(self):
        class Broken(FakeClient):
            def get_text(self, url, *a, **kw):
                raise Exception("HTTP Error 503")
        got = nl.fetch_staatsblad_pages(Broken(), TODAY)
        self.assertEqual(got.entries, [])
        self.assertTrue(got.gaps)


class SruTests(unittest.TestCase):
    """KOOP's SRU search and internetconsultatie.nl's RSS feed, read under
    Logius's written permission of 22 October 2026 (melding KOOP26101236).
    Fixtures: real answers of 22 October 2026, records trimmed."""

    def test_parse_staatsblad(self):
        recs, total, nxt = nl.parse_sru(fixture("sru_stb.xml"))
        self.assertEqual((len(recs), total, nxt), (6, 68, None))
        got = {e["doc_id"]: e for e in (nl.stb_entry(r) for r in recs)}
        e = got["stb:2026-294"]
        self.assertEqual(e["doc_type"], "law")
        self.assertIn("conversiehandelingen", e["title"])
        self.assertEqual(e["url"], "https://zoek.officielebekendmakingen.nl/stb-2026-294.html")
        self.assertTrue(e["body"].startswith("Ministerie van"))
        self.assertEqual(got["stb:2026-319"]["doc_type"], "regulation")
        self.assertIn("(AMvB)", got["stb:2026-319"]["status"])
        # the same ids as the page walk, so neither duplicates the other
        self.assertEqual(e["doc_id"], nl.parse_stb(fixture("stb-2026-294.html"), 2026, 294)["doc_id"])

    def test_staatscourant_keeps_rules_and_publications_not_permits(self):
        recs, total, _ = nl.parse_sru(fixture("sru_stcrt.xml"))
        self.assertEqual(total, 157)
        got = [(r.get("type"), nl.stcrt_entry(r)) for r in recs]
        for rubriek, e in got:
            low = (rubriek or "").lower()
            if any(k in low for k in nl.STCRT_SKIP):
                self.assertIsNone(e, rubriek)
            elif "ministeriële regeling" in low:
                self.assertEqual(e["doc_type"], "regulation")
                self.assertTrue(e["doc_id"].startswith("stcrt:2026-"))
        self.assertTrue(any(e is None for _r, e in got))
        self.assertTrue(any(e and e["doc_type"] == "publication" for _r, e in got))

    def test_kamerstukken(self):
        recs, total, _ = nl.parse_sru(fixture("sru_kst.xml"))
        self.assertEqual(total, 809)
        es = [e for e in (nl.kst_entry(r) for r in recs) if e]
        ids = [e["doc_id"] for e in es]
        # annexes are not Kamerstukken; the Tweede Kamer's government letters are kb's
        self.assertTrue(any(r["identifier"].startswith("blg-") for r in recs))
        self.assertFalse(any(i.startswith("kst:blg") for i in ids))
        self.assertFalse(any(e["status"].endswith("(Brief regering)") and
                             (e["body"] or "").startswith("Tweede Kamer") for e in es))
        motion = {e["doc_id"]: e for e in es}["kst:30486-45"]
        self.assertIn("Embryowet", motion["title"])
        self.assertIn("30486", motion["refs"])
        self.assertEqual(motion["url"], "https://zoek.officielebekendmakingen.nl/kst-30486-45.html")

    def test_sru_url_asks_xml_is_paced_and_is_under_the_written_permission(self):
        from src import robots_guard as rg
        client = FakeClient()
        paced = []
        client.set_host_throttle = lambda host, sec: paced.append((host, sec))
        got = nl.fetch_staatscourant(client, TODAY)
        self.assertEqual(got.gaps, [])
        self.assertEqual(paced, [(nl.SRU_HOST, nl.SRU_INTERVAL)])
        self.assertGreaterEqual(nl.SRU_INTERVAL, 5)          # what we promised Logius
        self.assertEqual(client.headers, {"Accept": "application/xml"})
        url = client.urls[0]
        self.assertIn("w.organisatietype%3D%3Dministerie", url)
        self.assertIn("maximumRecords=1000", url)
        p = rg.permission_for(url)
        self.assertIsNotNone(p)
        self.assertIn("Logius", p.granted_by)
        self.assertIs(rg.permission_for(nl.IC_RSS), p)

    def test_paging_follows_next_record_position(self):
        page1 = fixture("sru_stb.xml").replace(
            "<sru:echoedSearchRetrieveRequest>",
            "<sru:nextRecordPosition>7</sru:nextRecordPosition><sru:echoedSearchRetrieveRequest>", 1)

        class Paged(FakeClient):
            def get_text(self, url, feed, slug, *a, **kw):
                self.urls.append(url)
                return page1 if "startRecord=1&" in url else fixture("sru_stb.xml")
        client = Paged()
        recs, total, gaps = nl.sru_records(client, "Staatsblad", "2026-09-17", "t")
        self.assertEqual((len(recs), gaps), (12, []))
        self.assertIn("startRecord=7&", client.urls[1])

    def test_a_429_closes_the_host_and_is_one_gap(self):
        import urllib.error
        from src.http import FetchError
        closed = []

        class TooMany(FakeClient):
            def close_host(self, host, why):
                closed.append((host, why))

            def get_text(self, url, feed, slug, *a, **kw):
                self.urls.append(url)
                raise FetchError(url, feed, slug, 3, urllib.error.HTTPError(url, 429, "Too Many", None, None))
        client = TooMany()
        got = nl.fetch_kamerstukken(client, TODAY)
        self.assertEqual(len(client.urls), 1)
        self.assertEqual(len(got.gaps), 1)
        self.assertIn("HTTP 429", got.gaps[0])
        self.assertEqual(closed[0][0], "repository.overheid.nl")
        self.assertIn("back off", closed[0][1])

    def test_a_diagnostic_is_a_gap(self):
        class Diag(FakeClient):
            def get_text(self, url, feed, slug, *a, **kw):
                return ('<sru:searchRetrieveResponse xmlns:sru="http://docs.oasis-open.org/ns/search-ws/sruResponse" '
                        'xmlns:diag="http://docs.oasis-open.org/ns/search-ws/diagnostic"><sru:version>2.0</sru:version>'
                        '<sru:numberOfRecords>0</sru:numberOfRecords><sru:diagnostics><diag:diagnostic>'
                        '<diag:message>Query syntax error</diag:message></diag:diagnostic></sru:diagnostics>'
                        '</sru:searchRetrieveResponse>')
        got = nl.fetch_staatscourant(Diag(), TODAY)
        self.assertEqual(got.entries, [])
        self.assertIn("Query syntax error", got.gaps[0])

    def test_staatsblad_falls_back_to_the_page_walk_when_sru_fails(self):
        class NoSru(FakeClient):
            def get_text(self, url, feed, slug, *a, **kw):
                if url.startswith(nl.SRU):
                    raise Exception("HTTP Error 503: Service Unavailable")
                return FakeClient.get_text(self, url, feed, slug, *a, **kw)
        got = nl.fetch_staatsblad(NoSru(), TODAY, log=lambda *a: None)
        self.assertEqual(got.gaps, [])
        self.assertIn("SRU failed", got.note)
        self.assertIn("stb:2026-294", [e["doc_id"] for e in got.entries])

    def test_rss_feed(self):
        items = nl.parse_ic_rss(fixture("ic_rss.xml"))
        self.assertEqual(len(items), 46)
        slug, title, link = items[0]
        self.assertEqual(link, "https://www.internetconsultatie.nl/" + slug)
        got = nl.fetch_ic_rss(FakeClient(), TODAY)
        self.assertEqual(len(got.entries), 46)
        self.assertTrue(all(e["doc_type"] == "consultation" and e["published"] == TODAY
                            for e in got.entries))

    def test_rss_settles_against_the_wetgevingskalender_and_keeps_its_first_date(self):
        conn = db.init_db(db.connect(":memory:"))
        e1 = G.entry("icrss", "kindeerst", "Kind-Eerst wet", "consultation", published=TODAY,
                     url="https://www.internetconsultatie.nl/kindeerst")
        e2 = G.entry("icrss", "regelingbanenafspraak", "Regeling banenafspraak", "consultation",
                     published=TODAY, url="https://www.internetconsultatie.nl/regelingbanenafspraak")
        conn.execute("INSERT INTO gov_docs (cc, doc_id, title, url, source, first_seen, last_seen) VALUES "
                     "('nl', 'ic:WGK1', 'x', 'https://www.internetconsultatie.nl/KindEerst/', 'ic', "
                     "'2026-10-01', '2026-10-01')")
        conn.execute("INSERT INTO gov_docs (cc, doc_id, title, url, source, first_seen, last_seen) VALUES "
                     "('nl', 'icrss:regelingbanenafspraak', 'x', 'u', 'icrss', '2026-10-09', '2026-10-09')")
        got = nl.settle_ic_rss(conn, "nl", [e1, e2])
        self.assertEqual([(e["doc_id"], e["published"]) for e in got],
                         [("icrss:regelingbanenafspraak", "2026-10-09")])

    def test_sru_sources_are_not_text_read(self):
        codes = {s.code: s for s in nl.SOURCES}
        self.assertFalse(codes["stcrt"].read_text)
        self.assertFalse(codes["kst"].read_text)
        order = [s.code for s in nl.SOURCES]
        self.assertLess(order.index("ic"), order.index("icrss"))


if __name__ == "__main__":
    unittest.main()
