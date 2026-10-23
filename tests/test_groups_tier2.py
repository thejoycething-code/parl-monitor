"""Cross-party groups for three more editions (23 October 2026: Chris, 'source
the data where we are short'): Argentina's Senate friendship groups, the
Italian IPU group's bilateral sections and the Belgian IPU group's bilateral
sections (src/member_intel.py, fetch_ar_groups, fetch_it_groups,
fetch_be_groups). Fixtures saved from the live sources that day and trimmed
(tests/fixtures/member_intel/); the Italian list is pypdf's layout text of the
PDF, the Belgian page's head (a staff e-mail) removed."""
import gzip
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
ROBOTS = {"robots.txt": "User-agent: *\nDisallow:\n"}


def text(name, encoding="utf-8"):
    with gzip.open(os.path.join(FIX, name), "rt", encoding=encoding) as fh:
        return fh.read()


def store(*stmts):
    conn = mi.ensure(sqlite3.connect(":memory:"))
    for s in stmts:
        conn.execute(s)
    return conn


class Argentina(unittest.TestCase):
    PAGE = "ar-senado-grupos-amistad.html.gz"

    def test_every_member_with_the_offices(self):
        keys = {mi.fold("ARRASCAETA, IVANNA MARCELA"): "sen/565"}
        rows = mi.parse_ar_friendship(text(self.PAGE), keys)
        self.assertEqual(len(rows), 39)
        self.assertEqual({r["group_key"] for r in rows},
                         {"Africana", "República Federal de Alemania", "República de Armenia",
                          "República del Paraguay"})
        chair = rows[0]
        self.assertEqual((chair["name"], chair["role"], chair["member_key"], chair["kind"]),
                         ("ARRASCAETA, Ivanna Marcela", "Presidencia", "sen/565", "cross_party"))
        self.assertEqual(chair["group_type"], "Grupo Parlamentario de Amistad (Senado, DPP 42/26)")
        # An officer listed again among the members is one row.
        germany = [r for r in rows if r["group_key"] == "República Federal de Alemania"]
        self.assertEqual(len({r["name"] for r in germany}), len(germany))

    def test_a_regional_groups_country_list_is_never_a_member(self):
        rows = mi.parse_ar_friendship(text(self.PAGE))
        self.assertFalse([r for r in rows if "República de" in r["name"]])
        self.assertTrue(all("," in r["name"] for r in rows))

    def test_the_pages_typos_are_tidied(self):
        self.assertEqual(mi.ar_friend_name("ÁVILA,, Beatriz Luisa"), "ÁVILA, Beatriz Luisa")
        self.assertEqual(mi.ar_friend_name("TERENZI,Edith Elizabeth"), "TERENZI, Edith Elizabeth")
        self.assertEqual(mi.ar_friend_name("GOERLING LARA, Enrique. Martín"),
                         "GOERLING LARA, Enrique Martín")
        self.assertIsNone(mi.ar_friend_name("Reino de Noruega, República de Islandia, Reino de "
                                            "Dinamarca"))

    def test_fetch_one_page_through_the_guard(self):
        conn = store("CREATE TABLE ar_members (member_key TEXT, chamber TEXT, name TEXT, "
                     "current INTEGER)",
                     "INSERT INTO ar_members VALUES ('sen/565', 'senado', "
                     "'ARRASCAETA, IVANNA MARCELA', 1)")
        client = FakeClient(dict(ROBOTS, RInternacionalesGrupos=text(self.PAGE)))
        rows = mi.fetch_ar_groups(conn, client, "2026-10-23", **QUIET)
        self.assertEqual(len(rows), 39)
        self.assertEqual(sum(1 for r in rows if r["member_key"] == "sen/565"), 2)
        self.assertFalse([u for u in client.asked if "hcdn.gob.ar" in u])


class Italy(unittest.TestCase):
    def pages(self):
        return text("it-uip-sezioni.txt.gz").split("\f")

    def test_one_president_a_section(self):
        camera = {mi._it_words("Luana Zanella"): "C:592"}
        senato = {mi._it_words("Ada Lopreiato"): "S:36404",
                  mi._it_words("Pier Ferdinando Casini"): "S:520"}
        rows, rev = mi.parse_it_uip_sections(self.pages(), camera, senato)
        self.assertEqual(len(rows), 85)
        self.assertEqual(rev, "REV16_16 gennaio 2025")
        self.assertEqual({r["role"] for r in rows}, {"Presidente"})
        keyed = {r["group_key"]: (r["name"], r["member_key"], r["group_type"])
                 for r in rows if r["member_key"]}
        self.assertEqual(keyed, {
            "1": ("Luana ZANELLA", "C:592", "Sezione bilaterale di amicizia UIP (Camera)"),
            "17": ("Ada LOPREIATO", "S:36404", "Sezione bilaterale di amicizia UIP (Senato)"),
            "54": ("CASINI", "S:520", "Sezione bilaterale di amicizia UIP (Senato)")})

    def test_a_grouped_sections_countries_continue(self):
        rows, _ = mi.parse_it_uip_sections(self.pages())
        oceania = next(r for r in rows if r["group_key"] == "7")
        self.assertTrue(oceania["group_name"].startswith(
            "Sezione bilaterale di amicizia AUSTRALIA, NUOVA ZELANDA, ISOLE OCEANIA (Figi"))
        self.assertTrue(oceania["group_name"].endswith("Stati Federati Micronesia)"))
        argentina = next(r for r in rows if r["group_key"] == "5")
        self.assertEqual(argentina["group_name"], "Sezione bilaterale di amicizia ARGENTINA")

    def test_fetch_follows_the_pages_link_to_the_list(self):
        import src.member_registers as mr
        orig = mr.pdf_layout_pages
        mr.pdf_layout_pages = lambda raw, budget_s=None: raw
        try:
            client = FakeClient(dict(ROBOTS, **{"REV16_XIX": self.pages(),
                                                "uip/bilaterali-amicizia":
                                                    text("it-uip-bilaterali.html.gz")}))
            rows = mi.fetch_it_groups(store(), client, "2026-10-23", **QUIET)
        finally:
            mr.pdf_layout_pages = orig
        self.assertEqual(len(rows), 85)
        self.assertTrue(client.asked[-1].endswith("REV16_XIX_PRES_SEZ_BIL_16_genn_2025.pdf"))


class Belgium(unittest.TestCase):
    PAGE = "be-ipu-sections.html.gz"

    def rows(self, keys=None):
        return mi.parse_be_ipu_sections(text(self.PAGE, "latin-1"), keys)

    def test_presidents_and_vice_presidents_by_region(self):
        rows = self.rows({mi._be_words("Somers Werner"): "07888"})
        self.assertEqual((len(rows), len({r["group_key"] for r in rows})), (53, 27))
        first, second = rows[0], rows[1]
        self.assertEqual((first["group_name"], first["name"], first["role"], first["member_key"]),
                         ("Section bilatérale Allemagne, Autriche", "Liesa Scholzen",
                          "Président(e)", None))
        self.assertEqual((second["name"], second["role"], second["member_key"], second["group_type"]),
                         ("Werner Somers", "Vice-président(e)", "07888",
                          "Section bilatérale UIP (Chambre; Europe occidentale et septentrionale)"))

    def test_vacant_posts_and_regional_presidents_are_not_rows(self):
        rows = self.rows()
        self.assertFalse([r for r in rows if r["group_key"] in ("Bulgarie", "Russie")])
        self.assertFalse([r for r in rows if "groupe régional" in r["group_name"]])
        self.assertEqual({r["kind"] for r in rows}, {"cross_party"})

    def test_a_missing_comma_still_reads(self):
        pillen = next(r for r in self.rows() if r["name"] == "Jasper Pillen")
        self.assertEqual((pillen["role"], pillen["group_type"]),
                         ("Président(e)", "Section bilatérale UIP (Sénat; Eurasie)"))

    def test_fetch_one_page_through_the_guard(self):
        conn = store("CREATE TABLE be_members (member_key TEXT, name TEXT, current INTEGER)",
                     "INSERT INTO be_members VALUES ('07888', 'Somers Werner', 1)")
        client = FakeClient(dict(ROBOTS, sections_fr=text(self.PAGE, "latin-1")))
        rows = mi.fetch_be_groups(conn, client, "2026-10-23", **QUIET)
        self.assertEqual([r["member_key"] for r in rows if r["member_key"]], ["07888"])


class Wiring(unittest.TestCase):
    def test_a_refused_page_is_a_gap_line_never_the_committees(self):
        lines = []
        out = mi._with({"it-camera-organi": ([], [], True, None)}, "it-uip-sezioni",
                       mi.fetch_it_groups, lines.append, store(),
                       FakeClient({"robots.txt": "User-agent: *\nDisallow: /\n"}), "2026-10-23")
        self.assertEqual(set(out), {"it-camera-organi"})
        self.assertTrue(lines and lines[0].startswith("  [gap] member-intel it-uip-sezioni"))


if __name__ == "__main__":
    unittest.main()
