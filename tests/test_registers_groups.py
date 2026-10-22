"""Registers of interests and cross-party groups for more editions (UK-parity
package 6, 21 October 2026, branch registers-groups): src/member_registers.py
(EU, PT, BE, BR, AR) and src/member_intel.py (DE, US, CA, PT groups).
Fixtures saved from the live sources that day and trimmed; the personal
fields of the TSE's and the Oficina Anticorrupción's files (CPF, CUIT,
e-mail, voter number) are blanked, and the CHA list's staff lines are
made up (tests/fixtures/member_intel/)."""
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
from src import member_registers as mr  # noqa: E402
from tests.test_country_agenda import FakeClient  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "member_intel")
ROBOTS = "User-agent: *\nDisallow:\n"
QUIET = dict(log=lambda *a: None)


def text(name):
    with gzip.open(os.path.join(FIX, name), "rt", encoding="utf-8") as fh:
        return fh.read()


def raw(name):
    with open(os.path.join(FIX, name), "rb") as fh:
        return fh.read()


def store(*stmts):
    conn = mi.ensure(sqlite3.connect(":memory:"))
    for s in stmts:
        conn.execute(s)
    return conn


class FamilyRule(unittest.TestCase):
    def test_new_languages_name_relatives(self):
        for s in ("CASA EM CONDOMÍNIO COM A CÔNJUGE", "Inmueble de mi esposa", "quota del coniuge",
                  "Anteil der Ehefrau", "met mijn echtgenote", "stan u vlasništvu supruga",
                  "IMÓVEL DOS MEUS FILHOS", "auto de su hijo"):
            self.assertTrue(mr.family_entry(s), s)

    def test_own_items_and_namesakes_are_kept(self):
        for s in ("Padre Cícero, imóvel urbano", "ASSOCIAÇÃO DE PAIS E MESTRES", "Stiftung für Kinder",
                  "Deutsches Kinderhilfswerk", "100% DAS QUOTAS DO CAPITAL DA EMPRESA",
                  "Lid van de raad van bestuur", "Brookfield Partners"):
            self.assertFalse(mr.family_entry(s), s)


class EuropeanParliament(unittest.TestCase):
    def test_declared_conflicts_in_the_members_words(self):
        rows = mr.parse_eu_dci(json.loads(text("eu-dci.json.gz")))
        self.assertEqual(len(rows), 2)
        bay = next(r for r in rows if r["member_key"] == "124760")
        self.assertEqual(bay["name"], "Nicolas BAY")
        self.assertIn("aéroport de Deauville", bay["text"])
        self.assertTrue(bay["role"].startswith("Rapporteur, LIBE"))
        self.assertEqual(bay["declared"], "2024-12-17")
        self.assertEqual(bay["url"], "https://data.europarl.europa.eu/distribution/doc/"
                                     "DCI-124760-2024-12-17-425114_fr.pdf")

    def test_no_conflict_and_family_items_are_not_rows(self):
        reply = json.loads(text("eu-dci.json.gz"))
        none = dict(reply["data"][0], awarenessOfConflict=False)
        fam = dict(reply["data"][0], conflictDescription="My wife works for the airport")
        self.assertEqual(mr.parse_eu_dci({"data": [none, fam]}), [])

    def test_fetch_pages_through_the_documented_api(self):
        client = FakeClient({"meps-declarations": json.loads(text("eu-dci.json.gz"))})
        conn = store("CREATE TABLE eu_meps (person_id TEXT, name TEXT)",
                     "INSERT INTO eu_meps VALUES ('124760', 'Nicolas BAY')")
        got = mi.collect(conn, client, "eu", "2026-10-21", **QUIET)
        self.assertEqual(got, {"eu-dci": (0, 2)})
        # one short page: no second request (the intergroups, 21 October 2026,
        # ask meps/show-current next: unrouted here, a [gap] line)
        self.assertEqual(len([u for u in client.asked if "meps-declarations" in u]), 1)
        self.assertIn("filter-output=awareness-of-conflict", client.asked[0])
        self.assertFalse([u for u in client.asked if "www.europarl.europa.eu" in u])


class Portugal(unittest.TestCase):
    def test_list_links_this_legislatures_deputies(self):
        self.assertEqual(mr.pt_rdh_links(text("pt-rdh-list.html.gz")),
                         ["5993", "6535", "9332", "7408", "1657", "2061", "2209", "6706", "4453",
                          "7331"])

    def test_gifts_travel_and_hospitality_rows(self):
        gifts = mr.parse_pt_rdh(text("pt-rdh-6535.html.gz"), "6535", "u")
        self.assertEqual([(r["category"], r["paid"], r["declared"]) for r in gifts],
                         [("Ofertas", "100,00 €", "2025-08-06"), ("Ofertas", "300,00 €", "2025-08-04")])
        self.assertEqual(gifts[0]["name"], "André Ventura")
        self.assertEqual(gifts[0]["text"], "Cremes / maquilhagem diversa; Ofertante: Particular; "
                                           "Destino final: Devolução ao Deputado")
        trips = mr.parse_pt_rdh(text("pt-rdh-9332.html.gz"), "9332", "u")
        self.assertEqual(collections.Counter(r["category"] for r in trips),
                         {"Hospitalidades": 4, "Deslocações": 2})
        self.assertTrue(all(r["member_key"] == "9332" for r in trips))

    def test_friendship_groups_current_members_matched_by_name(self):
        data = json.loads(text("pt-gpa.json.gz"))
        rows = mi.parse_pt_friendship(data, {mi.fold("Pedro Coelho"): "8879"})
        self.assertEqual(len(rows), 28)
        first = rows[0]
        self.assertEqual((first["member_key"], first["role"], first["kind"], first["start"]),
                         ("8879", "Presidente", "cross_party", "2025-12-19"))
        self.assertEqual(first["group_name"], "Grupo Parlamentar de Amizade Portugal - Venezuela")
        self.assertEqual({r["group_key"] for r in rows if r["member_key"]}, {"648", "642"})


class Belgium(unittest.TestCase):
    def test_link_to_the_newest_full_list(self):
        url, published, year = mr.be_mandates_link(text("be-mandaten-publicaties.html.gz"))
        self.assertEqual(url, "https://www.ccrek.be/sites/default/files/PDF/20260213_Mandatory2024.pdf")
        self.assertEqual((published, year), ("2026-02-13", "2024"))

    def test_layout_columns_and_wrapped_lines(self):
        got = mr.parse_be_mandates([text("be-mandaten-page.txt.gz")])
        almaci = got["Almaci Meyrem"]
        self.assertEqual(len(almaci), 6)
        self.assertEqual(almaci[0], {"inst": "Kamer van volksvertegenwoordigers",
                                     "func": "Volksvertegenwoordiger", "van": "09/06/2024",
                                     "tot": None, "bez": "71 617,43"})
        self.assertEqual(almaci[1]["tot"], "08/06/2024")
        asta = got["Alongi Marjorie"][1]
        self.assertEqual(asta["inst"], "ASTA - Association des services de transports adaptés pour "
                                       "personnes à mobilité réduite, asbl")
        self.assertEqual(asta["func"], "Membre du conseil d'administration")
        self.assertEqual(asta["bez"], "Non rémunéré")

    def test_rows_only_for_current_chamber_members(self):
        got = mr.parse_be_mandates([text("be-mandaten-page.txt.gz")])
        rows = mr.be_rows(got, {mi.fold("Almaci Meyrem"): "01189"}, "u", "2026-02-13", "2024")
        self.assertEqual(len(rows), 6)
        self.assertEqual(rows[0]["text"], "Volksvertegenwoordiger, Kamer van volksvertegenwoordigers")
        self.assertEqual((rows[0]["paid"], rows[0]["role"], rows[0]["declared"]),
                         ("71 617,43", "van 09/06/2024", "2026-02-13"))
        self.assertEqual(rows[1]["role"], "tot 08/06/2024")
        self.assertEqual(rows[0]["category"], "Mandaten, ambten en beroepen 2024")

    def test_a_list_already_read_costs_one_request(self):
        url = "https://www.ccrek.be/sites/default/files/PDF/20260213_Mandatory2024.pdf"
        conn = store("CREATE TABLE be_members (member_key TEXT, name TEXT, current INTEGER)")
        mi.replace(conn, "be", "be-mandaten", "2026-10-20",
                   interests=[mi.interest(member_key="01189", text="Volksvertegenwoordiger", url=url)])
        client = FakeClient({"mandaten/publicaties": text("be-mandaten-publicaties.html.gz"),
                             "robots.txt": ROBOTS})
        got = mr.fetch_be(conn, client, "2026-10-21", **QUIET)
        self.assertEqual(len(got["be-mandaten"][1]), 1)
        self.assertFalse([u for u in client.asked if u.endswith(".pdf")])


class Brazil(unittest.TestCase):
    def conn(self):
        return store("CREATE TABLE br_members (member_key TEXT, chamber TEXT, name TEXT, uf TEXT, "
                     "in_office INTEGER)",
                     "INSERT INTO br_members VALUES ('camara-204408', 'camara', 'Gustinho Ribeiro', "
                     "'SE', 1)",
                     "INSERT INTO br_members VALUES ('camara-220561', 'camara', 'Delegada Katarina', "
                     "'SE', 1)")

    def test_candidates_matched_by_ballot_name_and_state(self):
        cands = mr.br_candidates(mr._tse_rows(raw("br-tse-cand-2022.zip"), "c"),
                                 mr.br_members(self.conn()))
        self.assertEqual({v[0] for v in cands.values()}, {"camara-204408", "camara-220561"})

    def test_assets_rows_family_item_dropped(self):
        conn = self.conn()
        cands = mr.br_candidates(mr._tse_rows(raw("br-tse-cand-2022.zip"), "c"), mr.br_members(conn))
        rows = mr.br_bens_rows(mr._tse_rows(raw("br-tse-bens-2022.zip"), "b"), cands, "u")
        self.assertEqual(len(rows), 6)                  # the seventh names a wife
        self.assertFalse([r for r in rows if "ESPOSA" in r["text"]])
        flat = next(r for r in rows if "JARDINS" in r["text"])
        self.assertEqual((flat["member_key"], flat["category"], flat["paid"], flat["declared"]),
                         ("camara-204408", "Apartamento", "R$ 1.770.000,00", "2022"))

    def test_fetch_never_stores_the_candidates_personal_fields(self):
        client = FakeClient({"consulta_cand": raw("br-tse-cand-2022.zip"),
                             "bem_candidato": raw("br-tse-bens-2022.zip"), "robots.txt": ROBOTS})
        conn = self.conn()
        got = mr.fetch_br(conn, client, "2026-10-21", **QUIET)
        rows = got["br-tse-bens"][1]
        self.assertEqual(len(rows), 6)
        self.assertFalse([r for r in rows for v in r.values() if v and "@" in str(v)])


class Argentina(unittest.TestCase):
    def test_links_skip_the_family_group_file(self):
        year, decl, assets = mr.ar_links(text("ar-ddjj-dataset.html.gz"))
        self.assertEqual(year, "2024")
        self.assertIn("declaraciones-juradas-2024-consolidado", decl)
        self.assertIn("declaraciones-juradas-bienes-2024-consolidado", assets)
        self.assertIn("grupo-familiar", text("ar-ddjj-dataset.html.gz"))
        self.assertTrue(mr.fam_link("x/declaraciones-juradas-grupo-familiar-2024.csv"))
        self.assertFalse(mr.fam_link(decl) or mr.fam_link(assets))

    def test_legislators_only_summary_and_own_assets(self):
        import csv
        import io
        decl = list(csv.DictReader(io.StringIO(text("ar-ddjj.csv.gz"))))
        assets = list(csv.DictReader(io.StringIO(text("ar-ddjj-bienes.csv.gz"))))
        who = mr.ar_declarants(decl)
        self.assertEqual(sorted({v[0] for v in who.values()}),
                         ["ABAD MAXIMILIANO", "ACEVEDO SERGIO EDGARDO", "BALLEJOS NANCY MARIANA"])
        rows = mr.ar_rows(decl, assets, {mi.fold("ABAD MAXIMILIANO"): "sen/546"}, "u", "ua")
        abad = [r for r in rows if r["name"] == "ABAD MAXIMILIANO"]
        self.assertTrue(all(r["member_key"] == "sen/546" for r in abad))
        summary = abad[0]
        self.assertEqual(summary["text"], "Bienes al cierre: ARS 207.344.565,45; ingresos netos: "
                                          "ARS 75.671.154,46")
        self.assertEqual(summary["category"], "Declaración jurada patrimonial integral 2024 (Anual)")
        self.assertTrue(all(r["url"] == "ua" for r in abad[1:]))
        # an annual declaration's closing assets only; an initial one's opening assets
        ballejos = [r for r in rows if r["name"] == "BALLEJOS NANCY MARIANA" and
                    r["category"].endswith("(Inicial)")]
        self.assertTrue(ballejos[0]["text"].startswith("Bienes al inicio"))
        self.assertFalse([r for r in rows for v in r.values() if v == "0"])     # no CUIT

    def test_amounts_in_the_oas_decimal_mark(self):
        self.assertEqual(mr._ars("207344565-45"), "ARS 207.344.565,45")
        self.assertIsNone(mr._ars("-00"))
        self.assertEqual(mr._money("50850000.00", "ARS"), "ARS 50.850.000,00")
        self.assertEqual(mr._money("852500,00", "R$"), "R$ 852.500,00")


class Germany(unittest.TestCase):
    def test_boards_of_the_parlamentariergruppen(self):
        rows = mi.parse_de_groups(text("de-parlamentariergruppen.html.gz"), {"stephan albani": "68385"})
        self.assertEqual(len({r["group_key"] for r in rows}), 2)
        first = rows[0]
        self.assertEqual((first["member_key"], first["member_ref"], first["name"]),
                         ("68385", "1043390", "Stephan Albani"))
        self.assertEqual((first["kind"], first["group_type"], first["role"]),
                         ("cross_party", "Parlamentariergruppe", "Vorstand"))
        self.assertEqual(first["group_name"], "Deutsch-Ägyptische Parlamentariergruppe")


class UnitedStates(unittest.TestCase):
    def test_newest_cmo_list_link(self):
        url, congress = mi.us_cmo_link(text("us-cha-page.html.gz"))
        self.assertEqual(congress, 119)
        self.assertTrue(url.startswith("https://cha.house.gov/") and url.endswith("cmo-list.pdf"))

    def test_officers_by_caucus_staff_never_kept(self):
        got = mi.parse_us_cmo(text("us-cmo.txt.gz"))
        self.assertEqual(got, [
            ("Air Force Caucus", "Rep.", "Michael Turner"),
            ("Air Force Caucus", "Rep.", "John Garamendi"),
            ("Congressional Caucus on U.S.- Turkiye Relations and Turkish Americans", "Rep.",
             "Chuck Fleischmann"),
            ("Congressional Caucus on U.S.- Turkiye Relations and Turkish Americans", "Sen.",
             "Shelly Moore Capito"),
            ("Congressional Pro-Life Caucus", "Rep.", "Christopher Smith")])

    def test_names_matched_through_nicknames_and_initials(self):
        conn = store("CREATE TABLE us_members (bioguide TEXT, name TEXT, chamber TEXT)",
                     "INSERT INTO us_members VALUES ('T000463', 'Michael R. Turner', 'house')",
                     "INSERT INTO us_members VALUES ('T000490', 'Sylvester Turner', 'house')",
                     "INSERT INTO us_members VALUES ('F000459', 'Charles J. \"Chuck\" Fleischmann', 'house')",
                     "INSERT INTO us_members VALUES ('C001047', 'Shelley Moore Capito', 'senate')",
                     "INSERT INTO us_members VALUES ('S000522', 'Christopher H. Smith', 'house')")
        rows = mi.us_cmo_rows(mi.parse_us_cmo(text("us-cmo.txt.gz")), mi.us_name_keys(conn), 119)
        self.assertEqual([r["member_key"] for r in rows],
                         ["T000463", None, "F000459", "C001047", "S000522"])
        self.assertEqual(rows[0]["role"], "Chair/Co-Chair")
        flags = mi.load_flags()
        self.assertEqual(mi.flag(flags, "us", rows[-1]["group_name"])[0], (1,))


class Canada(unittest.TestCase):
    def test_association_links(self):
        got = mi.ca_org_links(text("ca-associations.html.gz"))
        self.assertEqual(len(got), 13)
        self.assertIn(("associations", "ceus", "Canada-United States Inter-Parliamentary Group"), got)

    def test_members_with_executive_offices(self):
        rows = mi.parse_ca_members(text("ca-ceus-members.html.gz"), "ceus",
                                   "Canada-United States Inter-Parliamentary Group", "associations")
        roles = {r["name"]: r["role"] for r in rows}
        self.assertEqual(roles["Michael L. MacDonald"], "Co-Chairs")
        self.assertEqual(roles["Richard Bragdon"], "Co-Chairs")
        self.assertEqual(roles["Salma Ataullahjan"], "Member")
        keys = {r["name"]: r["member_key"] for r in rows}
        self.assertEqual((keys["Michael L. MacDonald"], keys["Richard Bragdon"]),
                         ("senator-2801", "88369"))
        self.assertEqual(len({r["name"] for r in rows}), len(rows))

    def test_friendship_group_chairs(self):
        rows = mi.parse_ca_friendship(text("ca-friendship.html.gz"),
                                      {mi.fold("Yuen Pau Woo"): "senator-207794"})
        self.assertEqual(rows[0]["member_key"], "senator-207794")      # a personal site: by name
        viersen = rows[1]
        self.assertEqual((viersen["name"], viersen["member_key"]), ("Arnold Viersen", "89211"))
        self.assertEqual(mi.flag(mi.load_flags(), "ca", viersen["group_name"])[0], (12,))


class Wiring(unittest.TestCase):
    def test_new_countries_and_sources(self):
        self.assertIn("eu", mi.FETCHERS)
        self.assertIn("ar", mi.FETCHERS)
        for s in ("eu-dci", "pt-ofertas", "be-mandaten", "br-tse-bens", "ar-ddjj"):
            self.assertIn(s, mi.SOURCE_NAMES)

    def test_a_failing_extra_source_never_costs_the_country(self):
        def boom(*a, **k):
            raise RuntimeError("down")
        out = mi._with_sources({"x": ([], [], True, None)}, "y", boom, lambda *a: None)
        self.assertEqual(list(out), ["x"])
        out = mi._with({"x": ([], [], True, None)}, "y", boom, lambda *a: None)
        self.assertEqual(list(out), ["x"])


if __name__ == "__main__":
    unittest.main()
