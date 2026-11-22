"""Panama's Gaceta Oficial (src/gov_doc_sources/pa.py) and El Salvador's
Diario Oficial (src/gov_doc_sources/sv.py) readers, 20 October 2026.
Fixtures (tests/fixtures/gov_docs/pa/, sv/): the text pypdf gives of the
first page of Panama's issues 30637 (19 October 2026), 30634-A and 30399,
cut at "AVISOS / EDICTOS"; El Salvador's issue lists for September and
October 2026 and the SUMARIO of the issue of 1 October (Id 31859). No
network."""

import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, gov_docs as G  # noqa: E402
from src import secondary_leg as SL  # noqa: E402
from src.gov_doc_sources import pa, sv  # noqa: E402
from tests.gov_docs_latam_helpers import fixture  # noqa: E402

TODAY = "2026-10-20"


class PanamaParseTests(unittest.TestCase):
    def test_contents(self):
        got = pa.parse_contents(fixture("pa", "gaceta-30637-p1.txt"), "30637", "2026-10-19", "u")
        self.assertEqual([e["doc_id"] for e in got], [
            "go:30637:resoluci-n-ministerial-n-mef-res-2026-3318", "go:30637:resoluci-n-n-838",
            "go:30637:resoluci-n-n-637", "go:30637:resoluci-n-n-589-2026"])
        e = got[1]
        self.assertEqual(e["body"], "Ministerio de Salud")
        self.assertEqual(e["summary"], "Firmado 2026-10-14")
        self.assertTrue(e["title"].startswith("Resolución N° 838: Que nombra a los miembros"))
        self.assertEqual(e["doc_type"], "regulation")

    def test_url(self):
        self.assertEqual(pa.pdf_url(30634, "2026-10-14", "a"),
                         "https://www.gacetaoficial.gob.pa/storage/gacetas/2026/10/30634_A/"
                         "GacetaNo_30634a_20261014.pdf")
        self.assertEqual(pa.kind("Ley"), "law")
        self.assertEqual(pa.kind("Edicto"), "publication")


class PanamaWalkClient:
    """A client on which only the given PDFs exist."""

    def __init__(self, have):
        self.have, self.asked = have, []

    def get_bytes(self, url, feed, slug, first_bytes=None, **kw):
        self.asked.append(url)
        if url in self.have:
            return b"%PDF-1.7 " + url.encode()
        raise RuntimeError("fetch failed after 1 attempt(s): HTTP Error 404: Not Found")


class PanamaWalkTests(unittest.TestCase):
    def setUp(self):
        self._pages = pa.first_pages
        pa.first_pages = lambda data: fixture("pa", "gaceta-30637-p1.txt")
        self.tmp = tempfile.mkdtemp()
        self.state = os.path.join(self.tmp, "pa.json")

    def tearDown(self):
        pa.first_pages = self._pages

    def test_walks_from_the_ledger_and_saves_it(self):
        have = {pa.pdf_url(30638, "2026-10-20"), pa.pdf_url(30638, "2026-10-20", "A")}
        c = PanamaWalkClient(have)
        res = pa.fetch(c, TODAY, state_path=self.state)
        self.assertEqual(len(res.entries), 8)           # the fake gives every issue the same page
        self.assertEqual(res.gaps, [])
        self.assertEqual(pa.load_state(self.state), {"number": 30638, "date": "2026-10-20"})
        again = pa.fetch(PanamaWalkClient(have), TODAY, state_path=self.state)
        self.assertEqual(again.entries, [])             # nothing after 30638

    def test_a_server_error_is_a_gap(self):
        class Broken(PanamaWalkClient):
            def get_bytes(self, url, feed, slug, **kw):
                raise RuntimeError("HTTP Error 503")
        res = pa.fetch(Broken(set()), TODAY, state_path=self.state)
        self.assertEqual(len(res.gaps), 1)


class SalvadorTests(unittest.TestCase):
    def test_list(self):
        got = sv.parse_list(fixture("sv", "sv_oct.json"))
        self.assertEqual(got, [{"id": "31859", "date": "2026-10-01",
                                "url": "https://www.diariooficial.gob.sv/seleccion/31859"}])
        self.assertEqual(len(sv.parse_list(fixture("sv", "sv_sep.json"))), 21)

    def test_list_wrapped_or_encoded_twice(self):
        raw = fixture("sv", "sv_oct.json")
        raw = raw.decode("utf-8") if isinstance(raw, bytes) else raw
        want = sv.parse_list(raw)
        import json as _json
        self.assertEqual(sv.parse_list(_json.dumps(raw)), want)          # a JSON string of the list
        self.assertEqual(sv.parse_list(_json.dumps({"data": _json.loads(raw)})), want)
        self.assertEqual(sv.parse_list(raw.encode("utf-8")), want)
        self.assertEqual(sv.parse_list('["x"]'), [])                      # never a crash

    def test_sumario(self):
        got = sv.parse_sumario(fixture("sv", "diario-31859-p1.txt"), "2026-10-01", "u", "31859")
        self.assertEqual(len(got), 5)
        d = [e for e in got if e["doc_id"] == "do:31859:decreto-no-3"][0]
        self.assertEqual(d["body"], "Ministerio de Medio Ambiente y Recursos Naturales")
        self.assertTrue(d["title"].startswith("Decreto No. 3.- Reforma a la Prohibición de la Práctica"))
        self.assertEqual(d["status"], "Diario Oficial, Organo Ejecutivo")

    def test_fetch_and_mirror(self):
        class C:
            asked = []

            def post_form(self, url, fields, feed, slug, **kw):
                return fixture("sv", "sv_oct.json") if fields["month"] == "10" else fixture("sv", "sv_sep.json")

            def get_bytes(self, url, feed, slug, **kw):
                self.asked.append(url)
                return b"%PDF"
        pages = sv.first_pages
        sv.first_pages = lambda data: fixture("sv", "diario-31859-p1.txt")
        try:
            c = C()
            res = sv.fetch(c, TODAY)
            # 1 October and the September issues of the 35-day window (from 15 September).
            self.assertEqual(len(c.asked), 1 + len([i for i in sv.parse_list(fixture("sv", "sv_sep.json"))
                                                    if i["date"] >= "2026-09-15"]))
            self.assertIn("newest issue in the free archive 2026-10-01", res.note)
            conn = db.init_db(db.connect(":memory:"))
            G.collect(conn, "sv", C(), TODAY, log=lambda *a: None)
            SL.collect(conn, "sv", None, TODAY, log=lambda *a: None)
            self.assertTrue(SL.coverage_lines(conn, "sv"))
        finally:
            sv.first_pages = pages

    def test_a_refused_handshake_is_a_gap(self):
        class C:
            def post_form(self, *a, **kw):
                raise RuntimeError("[SSL: TLSV1_ALERT_PROTOCOL_VERSION]")
        res = sv.fetch(C(), TODAY)
        self.assertEqual(len(res.gaps), 2)
        self.assertEqual(res.entries, [])
        self.assertFalse(res.skipped)

    def test_a_refusal_is_one_request_and_a_skip(self):
        # 22 November 2026: a 403 / Cloudflare challenge since 15 November.
        class C:
            asked = 0

            def post_form(self, *a, **kw):
                C.asked += 1
                raise RuntimeError("fetch failed after 1 attempt(s) for sv-govdocs/list: "
                                   "https://www.diariooficial.gob.sv/api/v1/diarios-disponibles "
                                   "(HTTP Error 403: Forbidden)")
        res = sv.fetch(C(), TODAY)
        self.assertTrue(res.skipped)
        self.assertEqual((res.entries, res.gaps), ([], []))
        self.assertEqual(C.asked, 1)
        self.assertIn("refused", res.note)


if __name__ == "__main__":
    unittest.main()
