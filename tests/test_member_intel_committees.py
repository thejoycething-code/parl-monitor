"""Committee seats for Croatia, Portugal, Belgium, Ireland and the US
(src/member_intel.py, 20 October 2026, UK-parity package 5), and Argentina's
Senate (21 October 2026, package 7; its pages saved whole, gzipped). Fixtures
saved from the live sources that day, trimmed (tests/fixtures/member_intel/)."""
import collections
import gzip
import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import member_intel as mi  # noqa: E402
from tests.test_country_agenda import FakeClient  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "member_intel")


def text(name):
    with gzip.open(os.path.join(FIX, name), "rt", encoding="utf-8") as fh:
        return fh.read()


def js(name):
    return json.loads(text(name))


class Argentina(unittest.TestCase):
    def test_the_list_links_49_bodies(self):
        links = mi.ar_committee_links(text("ar-comisiones.html.gz"))
        self.assertEqual(len(links), 49)
        self.assertIn(("50", "De Asuntos Constitucionales"), links)
        self.assertIn(("100", "Bicameral Permanente Mixta Revisora de Cuentas"), links)

    def test_a_senate_committee_keys_senators(self):
        rows = mi.parse_ar_committee(text("ar-comision-50.html.gz"), "50", "De Asuntos Constitucionales")
        self.assertEqual(len(rows), 19)
        self.assertEqual((rows[0]["member_key"], rows[0]["role"], rows[0]["group_type"]),
                         ("sen/595", "Presidente", "Comisión del Senado"))
        self.assertEqual(collections.Counter(r["role"] for r in rows)["Vocal"], 16)
        kept = mi.parse_ar_committee(text("ar-comision-50.html.gz"), "50", "x", keep={"sen/595"})
        self.assertEqual([r["member_key"] for r in kept if r["member_key"]], ["sen/595"])
        self.assertEqual(len(kept), 19)                        # the rest by printed name

    def test_a_bicameral_body_keeps_deputies_by_name(self):
        rows = mi.parse_ar_committee(text("ar-comision-100.html.gz"), "100", "Bicameral")
        dips = [r for r in rows if r["group_type"] == "Comisión bicameral (Diputados)"]
        self.assertEqual((len(rows), len(dips)), (12, 6))
        self.assertTrue(all(r["member_key"] is None and r["name"] for r in dips))
        self.assertEqual(mi.parse_ar_committee("<html></html>", "1", "x"), [])

    def test_fetch_through_the_guard(self):
        client = FakeClient({"info/50": text("ar-comision-50.html.gz"),
                             "info/100": text("ar-comision-100.html.gz"),
                             "info/": "<html></html>",
                             "/parlamentario/comisiones/": text("ar-comisiones.html.gz"),
                             "robots.txt": "User-agent: *\nDisallow:\n"})
        conn = mi.ensure(sqlite3.connect(":memory:"))
        got = mi.fetch_ar(conn, client, "2026-10-21", log=lambda *a: None)
        rows, _i, full, note = got["ar-senado-comisiones"]
        self.assertEqual(len(rows), 31)
        self.assertEqual(note, "2 of 49 bodies list members")
        self.assertNotIn("hcdn", " ".join(getattr(client, "asked", []) or []))


class ChileSenate(unittest.TestCase):
    def raw(self):
        with gzip.open(os.path.join(FIX, "cl-senado-comisiones.xml.gz"), "rb") as fh:
            return fh.read()

    def test_senators_keyed_deputies_by_name_no_email(self):
        rows = mi.parse_cl_senate_committees(self.raw())
        self.assertEqual(len(rows), 49)
        self.assertEqual(len({r["group_key"] for r in rows}), 3)
        first = rows[0]
        self.assertEqual((first["member_key"], first["role"], first["group_name"]),
                         ("S-1500", "Presidente", "Comisión de Gobierno, Descentralización y Regionalización"))
        deps = [r for r in rows if r["role"] in ("Diputado", "Diputada")]
        self.assertTrue(deps and all(r["member_key"] is None for r in deps))
        self.assertNotIn("@", repr(rows))
        kept = mi.parse_cl_senate_committees(self.raw(), keep={"S-1500"})
        self.assertEqual({r["member_key"] for r in kept if r["member_key"]}, {"S-1500"})

    def test_fetch(self):
        class Client(FakeClient):
            def get_bytes(self, url, feed, slug, timeout=None, archive=True, **kw):
                return self._find(url)
        client = Client({"comisiones.php": self.raw(), "robots.txt": "User-agent: *\nDisallow:\n"})
        conn = mi.ensure(sqlite3.connect(":memory:"))
        rows, _i, full, note = mi.fetch_cl(conn, client, "2026-10-21", log=lambda *a: None)[
            "cl-senado-comisiones"]
        self.assertEqual((len(rows), full, note), (49, True, "3 committees read"))


class Croatia(unittest.TestCase):
    def test_list_links_the_29_committees(self):
        links = mi.hr_committee_links(text("hr-odbori.html.gz"))
        self.assertEqual(len(links), 29)
        self.assertIn("/hr/radna-tijela/odbor-za-zdravstvo-i-socijalnu-politiku-11-saziv", links)

    def test_committee_page_seats_by_function_without_appointed_outsiders(self):
        rows = mi.parse_hr_committee(text("hr-odbor-zdravstvo.html.gz"),
                                     "/hr/radna-tijela/odbor-za-zdravstvo-i-socijalnu-politiku-11-saziv")
        self.assertEqual(len(rows), 13)
        self.assertEqual(rows[0]["member_key"], "kekin-ivana-11-saziv")
        self.assertEqual(rows[0]["role"], "Predsjednica")
        self.assertEqual(rows[0]["group_name"], "Odbor za zdravstvo i socijalnu politiku")
        self.assertEqual(collections.Counter(r["role"] for r in rows),
                         {"Predsjednica": 1, "Potpredsjednik": 1, "Članovi": 11})
        self.assertFalse([r for r in rows if "Ljutić" in (r["name"] or "")])   # Imenovani član
        kept = mi.parse_hr_committee(text("hr-odbor-zdravstvo.html.gz"), "/x/o-11-saziv",
                                     keep={"kekin-ivana-11-saziv"})
        self.assertEqual([r["member_key"] for r in kept], ["kekin-ivana-11-saziv"])

    def test_fetch_through_the_guard(self):
        client = FakeClient({"odbori-i-povjerenstva": text("hr-odbori.html.gz"),
                             "odbor-za-zdravstvo": text("hr-odbor-zdravstvo.html.gz"),
                             "/hr/radna-tijela/": "<html></html>",
                             "robots.txt": "User-agent: *\nDisallow:\n"})
        conn = mi.ensure(sqlite3.connect(":memory:"))
        got = mi.fetch_hr(conn, client, "2026-10-20", log=lambda *a: None)
        rows, _i, full, note = got["hr-odbori"]
        self.assertEqual(len(rows), 13)
        self.assertTrue(full)
        self.assertIn("1 committees read", note)


class Portugal(unittest.TestCase):
    def test_current_seats_with_office_or_situation(self):
        rows = mi.parse_pt_organs(js("pt-orgaocomposicao.json.gz"))
        self.assertTrue(rows)
        self.assertTrue(all(r["member_key"] and r["member_key"].isdigit() for r in rows))
        roles = {r["role"] for r in rows}
        self.assertIn("Efetivo", roles)
        self.assertIn("Suplente", roles)
        self.assertIn("inquiry", {r["kind"] for r in rows})
        self.assertIn("other", {r["kind"] for r in rows})          # a working group
        # A seat whose situation has ended is not a current seat.
        data = js("pt-orgaocomposicao.json.gz")
        ended = sum(1 for c in data["Comissoes"] for m in c["HistoricoComposicao"] or []
                    if all(s.get("sioDtFim") for s in m["depSituacao"] or []))
        total = sum(len(c["HistoricoComposicao"] or []) for c in data["Comissoes"]) + \
            sum(len(c["HistoricoComposicao"] or []) for c in data["GruposTrabalho"])
        self.assertLessEqual(len(rows), total - ended)
        self.assertEqual(mi.parse_pt_organs(data, keep=set()), [])


class Belgium(unittest.TestCase):
    def test_list_with_headings(self):
        coms = mi.parse_be_list(text("be-lstcom.html.gz"))
        self.assertEqual(coms[0], ("10518", "LANDSVERDEDIGING", "VASTE COMMISSIES"))
        self.assertGreater(len(coms), 30)

    def test_committee_sections(self):
        rows = mi.parse_be_committee(text("be-com-10518.html.gz"), "10518", "LANDSVERDEDIGING",
                                     "VASTE COMMISSIES")
        counts = collections.Counter(r["role"] for r in rows)
        self.assertEqual(counts["Voorzitter(s)"], 1)
        self.assertEqual(counts["Ondervoorzitters"], 2)
        self.assertEqual(counts["Vaste Leden"], 17)
        self.assertEqual(counts["Plaatsvervangers"], 26)
        chair = next(r for r in rows if r["role"] == "Voorzitter(s)")
        self.assertEqual((chair["member_key"], chair["name"]), ("06030", "Peter Buysrogge"))


class IrelandAndUS(unittest.TestCase):
    def test_ie_current_committees(self):
        rows = mi.parse_ie_committees(js("ie-members-1.json.gz"))
        self.assertTrue(rows)
        self.assertEqual(rows[0]["member_key"], "Ciarán-Ahern.D.2024-11-29")
        self.assertEqual(rows[0]["group_name"], "Committee on Members' Interests of Dáil Éireann")
        self.assertEqual(mi.parse_ie_committees(js("ie-members-1.json.gz"), keep=set()), [])

    def test_us_committees_and_subcommittees(self):
        rows = mi.parse_us_committees(js("us-committee-membership.json.gz"),
                                      js("us-committees-current.json.gz"))
        by = collections.Counter(r["group_key"] for r in rows)
        self.assertEqual(by["SSAF"], 23)
        self.assertEqual(by["HSAG15"], 13)
        chair = next(r for r in rows if r["group_key"] == "SSAF" and r["role"] == "Chairman")
        self.assertEqual(chair["member_key"], "B001236")
        sub = next(r for r in rows if r["group_key"] == "HSAG15")
        self.assertIn("Subcommittee on Forestry and Horticulture", sub["group_name"])

    def test_a_failed_second_source_keeps_the_first(self):
        out = mi._with({"ie-register": ([], [1], True, None)}, "ie-committees",
                       lambda *a, **k: (_ for _ in ()).throw(ValueError("down")),
                       lambda *a: None)
        self.assertEqual(list(out), ["ie-register"])


if __name__ == "__main__":
    unittest.main()
