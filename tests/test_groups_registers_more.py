"""Cross-party groups and registers for more editions (UK-parity package 8,
21 October 2026, branch groups-registers-more): src/member_intel.py (CH, PL
groups) and src/member_registers.py. Fixtures saved from the live sources
that day and trimmed; the Swiss register's secretariat lines (a staff
member's name, telephone and e-mail) are made up, and one senator is added
to the Polish group (tests/fixtures/member_intel/)."""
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
QUIET = dict(log=lambda *a: None)


def text(name):
    with gzip.open(os.path.join(FIX, name), "rt", encoding="utf-8") as fh:
        return fh.read()


def store(*stmts):
    conn = mi.ensure(sqlite3.connect(":memory:"))
    for s in stmts:
        conn.execute(s)
    return conn


CH_MEMBERS = ("CREATE TABLE ch_members (person_number INTEGER PRIMARY KEY, first_name TEXT, "
              "last_name TEXT, canton TEXT, active INTEGER)")


class Switzerland(unittest.TestCase):
    def setUp(self):
        self.conn = store(CH_MEMBERS,
                          "INSERT INTO ch_members VALUES (4300, 'Laurent', 'Wehrli', 'VD', 1)",
                          "INSERT INTO ch_members VALUES (4301, 'Marc', 'Jost', 'BE', 1)",
                          "INSERT INTO ch_members VALUES (4302, 'Marianne', 'Binder-Keller', "
                          "'AG', 1)",
                          "INSERT INTO ch_members VALUES (9, 'Marc', 'Jost', 'ZH', 0)")

    def test_every_member_with_the_registers_office(self):
        rows = mi.parse_ch_register(text("ch-gruppen.txt.gz"), keys=mi.ch_keys(self.conn))
        self.assertEqual(len(rows), 18)
        self.assertEqual({r["group_name"] for r in rows}, {"Christ+Politik"})
        self.assertTrue(all(r["kind"] == "cross_party" for r in rows))
        offices = {r["name"]: r["role"] for r in rows if r["role"] != "Mitglied"}
        self.assertEqual(offices, {"Wehrli Laurent": "Président/e", "Jost Marc": "Vizepräsident/in"})
        keyed = {r["name"]: r["member_key"] for r in rows if r["member_key"]}
        self.assertEqual(keyed, {"Wehrli Laurent": "4300", "Jost Marc": "4301",
                                 "Binder-Keller Marianne": "4302"})

    def test_the_secretariat_is_never_a_row(self):
        rows = mi.parse_ch_register(text("ch-gruppen.txt.gz"))
        blob = json.dumps(rows)
        for s in ("Muster", "example.ch", "+41", "Beispielverein", "Musterstrasse"):
            self.assertNotIn(s, blob)

    def test_members_continue_over_a_page_break(self):
        rows = mi.parse_ch_register(text("ch-gruppen.txt.gz"))
        self.assertIn("Wehrli Laurent", {r["name"] for r in rows})       # on page 44

    def test_fetch_reads_both_registers_through_the_guard(self):
        import src.member_registers as mr
        reg = text("ch-gruppen.txt.gz")
        orig = mr.pdf_text
        mr.pdf_text = lambda raw: raw
        try:
            client = FakeClient({"robots.txt": "User-agent: *\nDisallow:\n",
                                 "gruppen-der-bundesversammlung.pdf": reg,
                                 "freundschaftsgruppe-bundesversammlung.pdf": reg.replace(
                                     "Christ+Politik", "Schweiz - Holy See")})
            got = mi.fetch_ch_groups(self.conn, client, "2026-10-21", **QUIET)
        finally:
            mr.pdf_text = orig
        self.assertEqual(set(got), {"ch-gruppen", "ch-freundschaftsgruppen"})
        rows, _, full, note = got["ch-gruppen"]
        self.assertEqual((len(rows), full, note), (18, True, "register as of 2026-10-05"))
        self.assertEqual(got["ch-freundschaftsgruppen"][0][0]["group_type"],
                         "Parlamentarische Freundschaftsgruppe")


class Poland(unittest.TestCase):
    def test_current_members_of_a_bilateral_group(self):
        rows = mi.parse_pl_bilateral(json.loads(text("pl-bilateral-532.json.gz")), 10)
        self.assertEqual(len(rows), 12)               # two ended memberships left out
        chair = rows[0]
        self.assertEqual((chair["member_key"], chair["name"], chair["role"], chair["start"]),
                         ("10/312", "Bartosz Romowicz", "przewodniczący", "2025-01-09"))
        self.assertEqual(chair["group_name"], "Polsko-Albańska Grupa Parlamentarna")
        senator = rows[-1]
        self.assertEqual((senator["member_key"], senator["name"]),
                         (None, "Piotr Masłowski (senator)"))

    def test_fetch_lists_then_reads_each_group(self):
        detail = json.loads(text("pl-bilateral-532.json.gz"))
        client = FakeClient({"bilateralGroups/532": detail,
                             "bilateralGroups": [{"id": 532, "name": detail["name"]}],
                             "/committees": []})
        got = mi.collect(store(), client, "pl", "2026-10-21", **QUIET)
        self.assertEqual(got, {"pl-committees": (0, 0), "pl-bilateralne": (12, 0)})
        self.assertFalse([u for u in client.asked if "www.sejm.gov.pl" in u])


class Austria(unittest.TestCase):
    def test_bilateral_groups_both_chambers_and_the_chair(self):
        pages = json.loads(text("at-bilaterale-pages.json.gz"))
        keys = {frozenset(["hermann", "bruckl"]): "61639", frozenset(["claudia", "arpa"]): "1"}
        rows = mi.parse_at_bilateral(pages, keys)
        self.assertEqual(len({r["group_key"] for r in rows}), 2)       # the summary page skipped
        chair = rows[0]
        self.assertEqual((chair["name"], chair["role"], chair["member_key"]),
                         ("Hermann Brückl", "Obmann", "61639"))
        self.assertEqual(chair["group_name"],
                         "Parlamentarische Gruppe Österreich-Afrika südlich der Sahara")
        names = {r["name"] for r in rows}
        self.assertIn("Maria Neumann", names)          # 'MMst. Mag. (FH)' dropped
        self.assertIn("Claudia Arpa", names)           # the superscript of 'Mag.a' dropped
        arpa = next(r for r in rows if r["name"] == "Claudia Arpa")
        self.assertEqual(arpa["group_type"], "Bilaterale Parlamentarische Gruppe (Bundesrat)")
        self.assertFalse([n for n in names if "." in n or n.startswith("(")])

    def test_titles_and_post_nominals(self):
        self.assertEqual(mi.at_plain_name("Barbara Teiber, MA"), "Barbara Teiber")
        self.assertEqual(mi.at_plain_name("Auer Katrin, Mag."), "Auer Katrin")
        self.assertEqual(mi.at_plain_name("Dipl.-Ing. Gerhard Deimek"), "Gerhard Deimek")


class Croatia(unittest.TestCase):
    def test_friendship_group_head_and_members(self):
        path = ("/hr/medunarodna-suradnja/"
                "meduparlamentarna-skupina-prijateljstva-hrvatska-njemacka-11-saziv")
        rows = mi.parse_hr_friendship(text("hr-skupina-njemacka.html.gz"), path,
                                      keep={"josic-tomislav-11-saziv"})
        self.assertEqual(len(rows), 23)
        head = rows[0]
        self.assertEqual((head["member_key"], head["name"], head["role"]),
                         ("josic-tomislav-11-saziv", "Josić, Tomislav", "Voditelj"))
        self.assertEqual(head["group_name"], "Međuparlamentarna skupina prijateljstva Hrvatska - Njemačka")
        self.assertEqual(rows[1]["role"], "Članovi")
        self.assertIsNone(rows[1]["member_key"])         # not in hr_members: printed name only
        self.assertNotIn("example.hr", json.dumps(rows))

    def test_links_from_the_list(self):
        links = mi.hr_friendship_links(text("hr-skupine-list.html.gz"))
        self.assertTrue(links)
        self.assertTrue(all(l.endswith("-saziv") for l in links))

    def test_connected_companies_own_stakes_of_sabor_members_only(self):
        from src import member_registers as mr
        raw = gzip.open(os.path.join(FIX, "hr-povezana-drustva.csv.gz"), "rb").read()
        rows = mr.parse_hr_connected(raw, {mi.fold("Reiner, Željko"): "reiner-zeljko-11-saziv"})
        self.assertEqual([r["text"] for r in rows],
                         ["ATEROSKLEROZA d.o.o.", "BEMING d.o.o.",
                          "Ordinacija opće medicine dr. Stjepan Milinković"])
        self.assertEqual(rows[0]["member_key"], "reiner-zeljko-11-saziv")
        blob = json.dumps(rows)
        self.assertNotIn("PRIMJER OBITELJ", blob)        # a family member's stake: never a row
        self.assertNotIn("0000000000", blob)             # the company's OIB is not stored


class Netherlands(unittest.TestCase):
    def test_contact_groups_are_cross_party(self):
        rows = [{"Persoon_Id": "p1", "Functie": "Voorzitter", "Van": "2024-01-01",
                 "CommissieZetel": {"Commissie": {"Id": "c1", "Soort": "Contactgroepen",
                                                  "NaamNL": "Contactgroep Duitsland"}}},
                {"Persoon_Id": "p2", "Functie": "Lid", "Van": "2024-01-01",
                 "CommissieZetel": {"Commissie": {"Id": "c2", "Soort": None,
                                                  "NaamNL": "Vaste commissie voor Justitie en Veiligheid"}}}]
        got = mi.parse_nl_seats(rows)
        self.assertEqual([r["kind"] for r in got], ["cross_party", "committee"])


class EuropeanParliamentIntergroups(unittest.TestCase):
    MEP = {"data": [{"identifier": "1909", "hasMembership": [
        {"membershipClassification": "def/ep-entities/WORKING_GROUP", "organization": "org/7882",
         "role": "def/ep-roles/MEMBER", "memberDuring": {"startDate": "2024-12-11"}},
        {"membershipClassification": "def/ep-entities/WORKING_GROUP", "organization": "org/6313",
         "role": "def/ep-roles/MEMBER", "memberDuring": {"startDate": "2019-12-17",
                                                          "endDate": "2024-07-15"}},
        {"membershipClassification": "def/ep-entities/WORKING_GROUP", "organization": "org/5000",
         "role": "def/ep-roles/CHAIR", "memberDuring": {"startDate": "2025-01-01"}},
        {"membershipClassification": "def/ep-entities/COMMITTEE_PARLIAMENTARY_STANDING",
         "organization": "org/1", "role": "def/ep-roles/MEMBER", "memberDuring": {}}],
        "bday": "1960-01-01", "hasEmail": "mailto:someone@example.eu"}]}

    def test_current_working_group_memberships(self):
        self.assertEqual(mi.parse_eu_memberships(self.MEP),
                         [("7882", "Member", "2024-12-11", None), ("5000", "Chair", "2025-01-01", None)])

    def test_only_intergroups_and_never_the_personal_fields(self):
        client = FakeClient({"meps/show-current": {"data": [{"identifier": "1909",
                                                             "label": "Some MEMBER"}]},
                             "meps/1909": self.MEP,
                             "corporate-bodies/7882": {"data": [{"label": "IG10-01", "prefLabel": {
                                 "en": "Intergroup on Anti-Corruption"}}]},
                             "corporate-bodies/5000": {"data": [{"label": "WG-OTHER"}]}})
        got = mi.fetch_eu_intergroups(store(), client, "2026-10-21", throttle=0, **QUIET)
        rows, _, full, _ = got["eu-intergroups"]
        self.assertTrue(full)
        self.assertEqual([(r["member_key"], r["group_key"], r["group_name"], r["role"]) for r in rows],
                         [("1909", "IG10-01", "Intergroup on Anti-Corruption", "Member")])
        self.assertNotIn("example.eu", json.dumps(rows))
        self.assertNotIn("1960", json.dumps(rows))

    def test_members_not_reached_keep_last_rows(self):
        conn = store()
        mi.replace(conn, "eu", "eu-intergroups", "2026-10-14", [mi.group(
            member_key="2", kind="cross_party", group_key="IG10-02", group_name="Old")])
        client = FakeClient({"meps/show-current": {"data": [{"identifier": "1909"},
                                                            {"identifier": "2"}]},
                             "meps/1909": {"data": [{}]}})
        got = mi.fetch_eu_intergroups(conn, client, "2026-10-21", budget_s=-1, **QUIET)
        rows, _, full, note = got["eu-intergroups"]
        self.assertFalse(full)
        self.assertEqual([r["group_key"] for r in rows], ["IG10-02"])


class Hungary(unittest.TestCase):
    def test_part_c_items_of_each_declarant(self):
        from src import member_registers as mr
        got = mr.parse_hu_declarations(text("hu-vagyonnyilatkozat.txt.gz"), "u")
        minta = got[mr.hu_fold("DR. MINTA PÉTER")]
        self.assertEqual(minta[1], "2026-08-20")
        self.assertEqual([(r["text"], r["role"], r["paid"]) for r in minta[3]],
                         [("MINTA KFT. TULAJDONOS", "100%", "díjazás nélkül"),
                          ("PÉLDA HOLDING ZRT.", "40,93%", "díjazás nélkül")])
        self.assertTrue(minta[3][0]["category"].startswith("C) II."))

    def test_an_item_naming_a_spouse_is_never_a_row(self):
        from src import member_registers as mr
        got = mr.parse_hu_declarations(text("hu-vagyonnyilatkozat.txt.gz"), "u")
        anna = got[mr.hu_fold("Próba Anna")]
        self.assertEqual([r["text"] for r in anna[3]], ["PÉLDA HOLDING ZRT."])
        self.assertTrue(mr.family_entry("Házastársammal közös ingatlan"))
        self.assertFalse(mr.family_entry("Gyermekvédelmi Alapítvány kuratóriumi tag"))
        self.assertTrue(mr.family_entry("SE DECLARA QUE DON X, HIJO MAYOR DEL DIPUTADO"))
        self.assertFalse(mr.family_entry("Comuna de Padre Hurtado"))

    def test_member_match_with_a_second_given_name(self):
        from src import member_registers as mr
        members = [("m1", frozenset(["mellethei-barna", "marton"])),
                   ("m2", frozenset(["nagy", "anna"]))]
        self.assertEqual(mr.hu_match(members, "Melléthei-Barna Márton Ádám"), "m1")
        self.assertEqual(mr.hu_match(members, "Dr. Nagy Anna"), "m2")
        self.assertIsNone(mr.hu_match(members, "Kiss Béla"))

    def test_links_of_this_term_only(self):
        from src import member_registers as mr
        markup = ('<a href="/documents/d/guest/kepviselok_20250716" target="_blank">2025. január 1. '
                  'és 2025. december 31. között tett vagyonnyilatkozatok</a>'
                  '<a href="/documents/d/guest/kepviselok_20260919" target="_blank">2026. május '
                  '9-től 2026. augusztus 25-ig keletkezett ...</a>')
        self.assertEqual([u for u, _ in mr.hu_links(markup)],
                         ["https://www.parlament.hu/documents/d/guest/kepviselok_20260919"])


class Chile(unittest.TestCase):
    def test_index_keeps_each_legislators_latest_since_march(self):
        from src import member_registers as mr
        idx = mr.cl_index(text("cl-infoprobidad-listado.html.gz"))
        self.assertEqual({k: v["IdDeclaracion"] for k, v in idx.items()},
                         {("JUAN", "PRUEBA", "EJEMPLO"): 2})

    def test_own_sections_only(self):
        from src import member_registers as mr
        rows = mr.parse_cl_declaration(text("cl-infoprobidad-decl.html.gz"), "Juan Prueba Ejemplo",
                                       "2026-09-01", "u")
        self.assertEqual([(r["category"], r["text"]) for r in rows], [
            ("Actividades en que haya participado en los últimos 12 meses",
             "Tipo de actividad: ECONOMICA; Rubro o Área o Tipo de actividad: ASESOR"),
            ("Comunidades, sociedades, empresas", "Nombre o Razón Social: INVERSIONES EJEMPLO SPA")])
        blob = json.dumps(rows)
        for s in ("SECRET", "ESPOSA", "11.111.111", "Casado", "SANTIAGO", "RESERVADO", "INVENTADA",
                  "FARMACIA"):
            self.assertNotIn(s, blob)

    def test_fetch_reads_a_declaration_once(self):
        conn = store("CREATE TABLE cl_members (member_key TEXT, name TEXT)",
                     "INSERT INTO cl_members VALUES ('D-1', 'Juan Prueba Ejemplo')")
        from src import member_registers as mr
        client = FakeClient({"robots.txt": "", "Home/Listado": text("cl-infoprobidad-listado.html.gz"),
                             "Declaracion?ID=2": text("cl-infoprobidad-decl.html.gz")})
        got = mr.fetch_cl(conn, client, "2026-10-21", **QUIET)
        mi.replace(conn, "cl", "cl-infoprobidad", "2026-10-21", interests=got["cl-infoprobidad"][1])
        self.assertEqual({r["member_key"] for r in got["cl-infoprobidad"][1]}, {"D-1"})
        client.asked.clear()
        again = mr.fetch_cl(conn, client, "2026-10-28", **QUIET)
        self.assertEqual(len(again["cl-infoprobidad"][1]), 2)
        self.assertFalse([u for u in client.asked if "Declaracion?ID" in u])


class Ecuador(unittest.TestCase):
    def test_friendship_groups_officers_and_members(self):
        from src.ec_store import name_key
        rows = mi.parse_ec_groups(text("ec-grupos-amistad.html.gz"),
                                  {name_key("Diego Martín Franco Hanze"): "7"})
        self.assertEqual({r["group_key"] for r in rows}, {"Argentina", "Alemania"})
        arg = [r for r in rows if r["group_key"] == "Argentina"]
        self.assertEqual(len(arg), 8)
        pres = next(r for r in arg if r["role"] == "Presidente")
        self.assertEqual((pres["name"], pres["member_key"]), ("Diego Martín Franco Hanze", "7"))
        self.assertEqual(sum(1 for r in arg if r["role"] == "Secretario/a"), 1)
        self.assertEqual(arg[0]["group_name"], "Grupo Interparlamentario de Amistad Ecuador - Argentina")


class Flags(unittest.TestCase):
    def test_proposed_swiss_groups_on_our_ground(self):
        flags = mi.load_flags()
        for name, area in (("Christ+Politik", 8), ("Familienpolitik", 9), ("LGBTI", 4),
                           ("Menschenhandel", 12), ("Patientenverfügung und Selbstbestimmung", 2),
                           ("Sexuelle Gesundheit und Rechte", 3)):
            got = mi.flag(flags, "ch", name)
            self.assertIsNotNone(got, name)
            self.assertIn(area, got[0], name)
        self.assertIsNone(mi.flag(flags, "ch", "Bienen"))

    def test_proposed_eu_intergroups_on_our_ground(self):
        flags = mi.load_flags()
        self.assertEqual(mi.flag(flags, "eu", "Intergroup on LGBTIQ+")[0], (3, 4, 9))
        self.assertEqual(mi.flag(flags, "eu", "Intergroup on Children\u2019s Rights")[0], (3, 6))
        self.assertIsNone(mi.flag(flags, "eu", "Intergroup on Sky and Space"))


if __name__ == "__main__":
    unittest.main()
