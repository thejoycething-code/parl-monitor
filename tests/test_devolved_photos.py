"""Profile photos for MSPs, MSs and MLAs (23 October 2026: Chris, 'Find me
profile images for MLAs, MSs and MSPs'): the routes in src/member_photos.py
under the UK edition's vote page codes (sp, sd, ni), the vote pages' cards
and notes (src/uk_vote_pages.py, templates/country-votes.html) and the
Politician Profiles (src/politicians.py). Fixtures only, no network."""
import json
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from src import member_photos as mph  # noqa: E402
from src import politicians as pol  # noqa: E402
from src import uk_vote_pages as uvp  # noqa: E402
from src import wikidata_members as wm  # noqa: E402
from test_member_photos import Base, JPEG  # noqa: E402
from test_member_photos_commons import FallbackWeb, binding, reply  # noqa: E402

SP_IMG = "https://scottishparliament.chorus-mk.thirdlight.com/file/24/abc/Angela%20Constance%20MSP.jpg"
NI_IMG = "https://aims.niassembly.gov.uk/images/mla/5797_s.jpg"
TWFY = "uk.org.publicwhip/person/"


def devolved_store(conn):
    conn.executescript("""
        CREATE TABLE sp_members (person_id TEXT PRIMARY KEY, name TEXT, preferred_name TEXT,
            party TEXT, constituency TEXT, is_current INTEGER);
        INSERT INTO sp_members VALUES ('1735','Constance, Angela','Angela','SNP','Almond Valley',1);
        INSERT INTO sp_members VALUES ('1783','Baillie, Jackie','Jackie','Labour','Dumbarton',1);
        INSERT INTO sp_members VALUES ('999','Gone, Old','Old','SNP','Nowhere',0);
        CREATE TABLE sd_members (person_id TEXT PRIMARY KEY, name TEXT, party TEXT, post TEXT,
            start_date TEXT, end_date TEXT, captured_at TEXT);
        INSERT INTO sd_members VALUES ('uk.org.publicwhip/person/11347','Huw Irranca-Davies',
            'Welsh Labour','Pen-y-bont Bro Morgannwg','2026-05-08',NULL,'x');
        CREATE TABLE ni_members (person_id TEXT PRIMARY KEY, name TEXT, display_name TEXT,
            party TEXT, constituency TEXT, first_seen TEXT, last_seen TEXT);
        INSERT INTO ni_members VALUES ('5797','Aiken, Steve OBE','Dr Steve Aiken OBE','UUP',
            'South Antrim','x','2026-10-17');
        INSERT INTO ni_members VALUES ('4367','McHugh, Maolíosa','Mr Maolíosa McHugh','SF',
            'West Tyrone','x','2026-08-22');
    """)
    conn.commit()


class RouteTests(unittest.TestCase):
    def test_three_codes_as_the_vote_pages_key_them(self):
        for cc in ("sp", "sd", "ni"):
            self.assertIn(cc, mph.countries())
            self.assertTrue(mph.COUNTRY_NAMES[cc])
            self.assertTrue(mph.ROUTES[cc][-1].fallback)          # Commons last

    def test_scotland_official_with_attribution(self):
        r = mph.ROUTES["sp"][0]
        self.assertTrue(r.usable and r.index)
        self.assertEqual((r.licence_class, r.terms_url),
                         ("attribution", "https://www.parliament.scot/about/copyright"))
        self.assertIn("Contains information licensed under the Scottish Parliament Copyright "
                      "Licence", r.credit)
        self.assertIn("party political", r.licence)
        self.assertEqual(r.photo("1735", "x", None, SP_IMG),
                         (SP_IMG, "https://data.parliament.scot/api/members/1735"))
        self.assertEqual(r.photo("1735", "x", None, None), (None, None))

    def test_wales_official_held_and_its_host_never_asked(self):
        r = mph.ROUTES["sd"][0]
        self.assertFalse(r.usable)
        self.assertIn("403", r.hold)
        self.assertEqual(r.licence_class, "attribution")
        self.assertIn("CC BY 4.0", r.licence)
        self.assertTrue(mph.held("https://business.senedd.wales/UserData/8/3/0/Info00005038/"
                                 "bigpic.jpg"))
        self.assertEqual(mph.credit("sd"), mph.ROUTES["ca"][1].credit)   # Commons only

    def test_northern_ireland_internal_from_the_person_id(self):
        r = mph.ROUTES["ni"][0]
        self.assertTrue(r.usable)
        self.assertEqual(r.licence_class, "internal")
        self.assertTrue(r.credit.startswith("Parliamentary copyright images are reproduced with "
                                            "the permission of the Northern Ireland Assembly"))
        img, page = r.photo("5797", "x", None, None)
        self.assertEqual(img, NI_IMG)
        self.assertIn("per=5797", page)
        self.assertEqual(r.photo("../x", "x", None, None), (None, None))

    def test_commons_rows_use_each_parliaments_id_where_wikidata_has_it(self):
        rows = {r[0]: r[4] for r in mph.COMMONS_CHAMBERS if r[0] in ("sp", "sd", "ni")}
        self.assertEqual((rows["sd"].id_prop, rows["sd"].id_strip), ("P2171", TWFY))
        self.assertEqual(rows["sd"].positions, ("Q139980843",))
        self.assertEqual(rows["ni"].id_prop, "P5870")
        self.assertEqual(rows["ni"].terms, ("Q115176481",))
        self.assertIsNone(rows["sp"].id_prop)
        self.assertEqual(rows["sp"].positions, ("Q139718506",))
        self.assertEqual(wm.norm_id(TWFY + "11347", TWFY), "11347")


class SpWeb(FallbackWeb):
    def get_json(self, url, feed, slug, archive=True, **kw):
        if url == mph.SP_MEMBERS:
            self.calls.append(url)
            return [{"PersonID": 1735, "PhotoURL": SP_IMG, "IsCurrent": True},
                    {"PersonID": 1783, "PhotoURL": "", "IsCurrent": True}]
        return super().get_json(url, feed, slug, archive, **kw)


class FetchTests(Base):
    def setUp(self):
        super().setUp()
        devolved_store(self.conn)

    def test_scotland_official_first_commons_for_the_rest(self):
        web = SpWeb({SP_IMG: JPEG + b"angela"}, reply(binding(
            "Q7", "Jackie Baillie", start="2026-05-08", district="Dumbarton",
            image="Jackie Baillie MSP.jpg")))
        got = self.run_country(web, "sp", today="2026-10-23")
        self.assertEqual((got["sitting"], got["fetched"]), (2, 2))
        m = mph.load_manifest("sp", self.manifests)
        self.assertEqual(m["members"]["1735"]["route"], "scottish-parliament")
        self.assertNotIn("credit", m["members"]["1735"])
        self.assertEqual(m["members"]["1783"]["route"], "scottish-parliament-wikimedia-commons")
        self.assertNotIn("999", m["members"])                    # not sitting
        self.assertEqual(web.calls.count(mph.SP_MEMBERS), 1)     # one read a run

    def test_wales_all_commons_by_the_twfy_id(self):
        web = FallbackWeb({}, reply(binding("Q691388", "Huw Irranca-Davies", start="2026-05-08",
                                            image="Huw Irranca-Davies official photo 2026.jpg",
                                            ext="11347")))
        got = self.run_country(web, "sd", today="2026-10-23")
        self.assertEqual(got["fetched"], 1)
        row = mph.load_manifest("sd", self.manifests)["members"][TWFY + "11347"]
        self.assertEqual(row["route"], "senedd-cymru-wikimedia-commons")
        self.assertEqual(row["wikidata"], "Q691388")
        self.assertFalse(any("senedd.wales" in u for u in web.calls))

    def test_northern_ireland_sitting_by_the_latest_read(self):
        web = FallbackWeb({NI_IMG: JPEG + b"steve"}, reply())
        got = self.run_country(web, "ni", today="2026-10-23")
        self.assertEqual((got["sitting"], got["fetched"]), (1, 1))
        m = mph.load_manifest("ni", self.manifests)
        self.assertEqual(m["members"]["5797"]["image_url"], NI_IMG)
        self.assertNotIn("4367", m["members"])


class PageTests(unittest.TestCase):
    def test_photo_credit_for_the_page(self):
        sp = uvp._photo_credit("sp")
        self.assertEqual((sp["credit"], sp["terms"], sp["own"]),
                         (mph.ROUTES["sp"][0].credit, mph.ROUTES["sp"][0].terms_url, True))
        sd = uvp._photo_credit("sd")
        self.assertEqual((sd["credit"], sd["own"]), (None, True))

    def test_the_template_credits_an_official_photo_and_names_the_terms(self):
        with open(os.path.join(ROOT, "templates", "country-votes.html"), encoding="utf-8") as fh:
            page = fh.read()
        self.assertIn("DATA.photo_credit.credit", page)
        self.assertIn('href="/photo-credits.html">photo credits</a>', page)

    def test_devolved_cards_carry_the_photo_and_its_credit(self):
        import sqlite3
        import tempfile
        from src import db
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        db.init_db(conn)
        conn.execute("INSERT INTO sd_members (person_id, name, party, captured_at) "
                     "VALUES (?,?,?,?)", (TWFY + "11347", "Huw Irranca-Davies", "Welsh Labour", "x"))
        conn.execute("INSERT INTO sd_divisions (key, dated, title, total_for, total_against, "
                     "areas, first_seen, last_seen) VALUES ('D1','2026-09-01','Assisted dying "
                     "LCM',30,20,'[2]','x','x')")
        conn.execute("INSERT INTO sd_votes VALUES ('D1','99','Huw Irranca-Davies','For')")
        conn.commit()
        cfg = tempfile.mkdtemp()
        uri = "data:image/jpeg;base64,AAA"
        with mock.patch.object(mph, "photo_url", side_effect=lambda cc, k: uri if (
                cc, k) == ("sd", TWFY + "11347") else None), \
                mock.patch.object(mph, "own_credit", return_value="Lens, CC BY 4.0, via "
                                  "Wikimedia Commons"):
            data = uvp.build(conn, "sd", "2026-10-23", config_dir=cfg)
        card = data["cards"]["0"]
        self.assertEqual((card["ph"], card["phc"]), (uri, "Lens, CC BY 4.0, via Wikimedia Commons"))
        self.assertTrue(data["photo_credit"]["own"])
        # Westminster's page is unchanged: its photos are the Members API's
        uk = uvp.build(conn, "uk", "2026-10-23", config_dir=cfg)
        self.assertEqual((uk["cards"], uk["photo_credit"]), ({}, None))


class PoliticianTests(unittest.TestCase):
    def test_devolved_photo_is_the_thumbnail_with_its_credit(self):
        got = {"src": "data:image/jpeg;base64,AAA", "credit": "Lens, CC BY 4.0, via Wikimedia "
               "Commons", "page_url": "x"}
        with mock.patch.object(mph, "photo", return_value=got):
            p = pol._devolved_photo("sd", TWFY + "1")
        self.assertEqual(p, {"src": got["src"], "credit": got["credit"]})
        with mock.patch.object(mph, "photo", return_value=None):
            self.assertIsNone(pol._devolved_photo("sd", "x"))

    def test_card_and_index(self):
        person = {"name": "Steve Aiken", "photo": {"src": "data:image/jpeg;base64,AAA",
                                                   "credit": "Assembly <credit>"},
                  "party": "UUP", "colour": None, "seat": "South Antrim", "facts": {},
                  "took": 0, "own": 0, "good": 0, "bad": 0, "auto": False, "rebels": 0,
                  "chips": []}
        ch = {"slug": "mlas", "label": "MLAs", "parliament": "Northern Ireland Assembly",
              "code": "ni"}
        o = pol.card_input(person, ch)
        self.assertEqual(o["photo"], "data:image/jpeg;base64,AAA")
        self.assertIn("Assembly &lt;credit&gt;", o["credit"])
        self.assertEqual(pol.photo_pack("ni"), "/member-photos/ni.json")


if __name__ == "__main__":
    unittest.main()
