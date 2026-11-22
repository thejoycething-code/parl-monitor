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
        client = FakeClient({"meps-declarations": text("eu-dci.json.gz")})
        conn = store("CREATE TABLE eu_meps (person_id TEXT, name TEXT)",
                     "INSERT INTO eu_meps VALUES ('124760', 'Nicolas BAY')")
        got = mi.collect(conn, client, "eu", "2026-10-21", **QUIET)
        self.assertEqual(got, {"eu-dci": (0, 2)})
        # one short page: no second request (the intergroups, 21 October 2026,
        # ask meps/show-current next: unrouted here, a [gap] line)
        self.assertEqual(len([u for u in client.asked if "meps-declarations" in u]), 1)
        self.assertIn("filter-output=awareness-of-conflict", client.asked[0])
        self.assertFalse([u for u in client.asked if "www.europarl.europa.eu" in u])


class EuropeanParliamentFlakyApi(unittest.TestCase):
    """25 October 2026 (Chris: "fix the 13 readers that stored nothing"). The
    EU weekly of 24 October stored no declared conflict and no intergroup:
    /meps-declarations answered HTTP 500 and its FetchError ended
    member_intel.fetch_eu before the intergroups were asked. Probed on 25
    October: the endpoint fails at random, big pages always."""

    class Api:
        """Serves the declared conflicts by offset and limit; `bad` offsets
        fail whenever a request covers them; `down` fails everything."""

        def __init__(self, records, bad=(), down=False):
            self.records, self.bad, self.down, self.asked = records, set(bad), down, []
            self.raw_dir, self.user_agent = None, "test"

        def get_text(self, url, feed, slug, **kw):
            import re as _re
            from src.http import FetchError
            self.asked.append(url)
            if "meps-declarations" not in url:
                raise AssertionError("unexpected URL " + url)
            off = int(_re.search(r"offset=(\d+)", url).group(1))
            lim = int(_re.search(r"limit=(\d+)", url).group(1))
            if self.down or self.bad & set(range(off, off + lim)):
                raise FetchError(url, feed, slug, 2, Exception("HTTP Error 500: Internal Server Error"))
            got = self.records[off:off + lim]
            return json.dumps({"data": got}) if got else ""

        get_json = None

    def records(self, n):
        one = json.loads(text("eu-dci.json.gz"))["data"]
        bay = next(d for d in one if "124760" in json.dumps(d.get("workHadParticipation")))
        out = []
        for k in range(n):
            d = json.loads(json.dumps(bay))
            d["conflictDescription"] = {"en": "Conflict number {0}".format(k)}
            d["is_realized_by"] = [{"is_embodied_by": [{"is_exemplified_by": "doc/{0}.pdf".format(k)}]}]
            out.append(d)
        return out

    def test_small_pages_and_a_bad_record_skipped_with_last_rows_kept(self):
        conn = store()
        mi.replace(conn, "eu", "eu-dci", "2026-10-21", [], [mi.interest(
            member_key="124760", text="Conflict number 12", category=mr.EU_CATEGORY,
            url="https://data.europarl.europa.eu/doc/old-12.pdf")])
        api = self.Api(self.records(23), bad={12})
        got = mr.fetch_eu(conn, api, "2026-10-25", **QUIET)
        _, rows, full, note = got["eu-dci"]
        self.assertFalse(full)
        self.assertIn("1 record(s) not read", note)
        texts = sorted(r["text"] for r in rows)
        self.assertEqual(len(texts), 23)                   # 22 read + 1 kept from the last run
        self.assertIn("Conflict number 13", texts)
        self.assertTrue(all("limit=500" not in u for u in api.asked))
        # page 10-19 failed and was read one by one; 20-29 a short page: the end
        self.assertEqual(sum(1 for u in api.asked if "limit=1&" in u or u.endswith("limit=1")), 10)

    def test_an_empty_body_is_the_end(self):
        api = self.Api(self.records(10))
        _, rows, full, _ = mr.fetch_eu(store(), api, "2026-10-25", **QUIET)["eu-dci"]
        self.assertTrue(full)
        self.assertEqual(len(rows), 10)
        self.assertEqual(len(api.asked), 2)                # a full page, then an empty body

    def test_the_api_down_is_a_failure_not_an_empty_register(self):
        from src.http import FetchError
        api = self.Api(self.records(5), down=True)
        with self.assertRaises(FetchError):
            mr.fetch_eu(store(), api, "2026-10-25", **QUIET)
        self.assertEqual(len(api.asked), 1 + mr.EU_PAGE)  # one page, its ten records, then stop

    def test_out_of_time_is_a_partial_read(self):
        conn = store()
        api = self.Api(self.records(23), bad={12})
        _, rows, full, note = mr.fetch_eu(conn, api, "2026-10-25", budget_s=-1, **QUIET)["eu-dci"]
        self.assertFalse(full)
        self.assertEqual(len(rows), 10)                    # the first page only
        self.assertEqual(len(api.asked), 1)

    def test_intergroups_are_read_when_the_declarations_fail(self):
        from src.http import FetchError
        mep = EuropeanParliamentIntergroupsFixture.MEP
        client = FakeClient({
            "meps-declarations": FetchError("u", "member-intel", "s", 2,
                                            Exception("HTTP Error 500: Internal Server Error")),
            "meps/show-current": {"data": [{"identifier": "1909", "label": "Some MEMBER"}]},
            "meps/1909": mep,
            "corporate-bodies/7882": {"data": [{"label": "IG10-01", "prefLabel": {
                "en": "Intergroup on Anti-Corruption"}}]}})
        conn = store()
        mi.replace(conn, "eu", "eu-dci", "2026-10-21", [], [mi.interest(
            member_key="124760", text="kept", category=mr.EU_CATEGORY, url="u")])
        lines = []
        import unittest.mock as mock
        with mock.patch.object(mi, "EU_THROTTLE_S", 0):
            got = mi.collect(conn, client, "eu", "2026-10-25", log=lines.append)
        self.assertEqual(got, {"eu-intergroups": (1, 0)})
        self.assertTrue(any("[gap] member-intel eu-dci" in x for x in lines))
        self.assertEqual(conn.execute("SELECT text FROM mi_interests WHERE cc='eu'").fetchall(),
                         [("kept",)])                     # the declarations' last rows stand

    def test_both_failing_is_the_countrys_failure(self):
        from src.http import FetchError
        err = FetchError("u", "member-intel", "s", 2, Exception("HTTP Error 500"))
        client = FakeClient({"meps-declarations": err, "meps/show-current": err})
        with self.assertRaises(ValueError):
            mi.collect(store(), client, "eu", "2026-10-25", **QUIET)


class EuropeanParliamentIntergroupsFixture:
    MEP = {"data": [{"identifier": "1909", "hasMembership": [
        {"membershipClassification": "def/ep-entities/WORKING_GROUP", "organization": "org/7882",
         "role": "def/ep-roles/MEMBER", "memberDuring": {"startDate": "2024-12-11"}}]}]}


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
