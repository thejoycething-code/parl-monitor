"""The Northern Territory's divisions from Territory Stories (15 November
2026): the Minutes of Proceedings parser, the sitemap filter and the pull,
against records and pages fetched from the Mac Mini that day
(tests/fixtures/au_states/nt_ts/README.md)."""

import gzip
import json
import os
import shutil
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import au_states as S  # noqa: E402
from src import au_states_votes as votes, db, drain  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "au_states", "nt_ts")


def fixture(name, mode="r"):
    with open(os.path.join(FIX, name), mode) as f:
        return f.read()


def record(name):
    return json.loads(fixture(name))["results"][0]


class MinutesParserTests(unittest.TestCase):
    def setUp(self):
        self.divs = votes.parse_nt_minutes(fixture("minutes_2026-07-23_meeting60_p2.layout.txt") + "\n"
                                           + fixture("minutes_2026-07-23_meeting60_p3.layout.txt"))

    def test_both_divisions_on_the_bill(self):
        self.assertEqual(len(self.divs), 2)
        for d in self.divs:
            self.assertEqual(d["heading"], "Attorney-General Legislation Amendment (Boards, Committees "
                                           "and Statutory Offices) Bill 2026")
            self.assertEqual((d["ayes"], d["noes"]), (15, 6))
            self.assertEqual(sum(1 for v in d["votes"] if v[1] == "aye"), 15)
            self.assertEqual(sum(1 for v in d["votes"] if v[1] == "no"), 6)
        self.assertEqual(self.divs[0]["question"], "that the Bill be agreed to")
        self.assertEqual(self.divs[0]["result"], "Question agreed to")
        self.assertEqual(self.divs[1]["question"], "that the Bill be now read a third time")
        self.assertEqual(self.divs[1]["result"], "Motion passed")

    def test_glued_honorifics_are_mended_and_bare_initials_kept(self):
        names = [v[0] for v in self.divs[0]["votes"]]
        for want in ("Mr Edgington", "Mr O'Gallagher", "Mr Yan", "J Davis", "Mr Guyula", "Mrs Zio"):
            self.assertIn(want, names)
        self.assertFalse(any(n.startswith(("MrE", "MrY")) for n in names))

    @unittest.skipUnless(shutil.which("pdftotext"), "poppler's pdftotext not installed")
    def test_the_pdfs_read_the_same_through_pdftotext(self):
        text = "\n".join(S._pdftotext_layout(fixture(n, "rb")) for n in (
            "minutes_2026-07-23_meeting60_p2.pdf", "minutes_2026-07-23_meeting60_p3.pdf"))
        divs = votes.parse_nt_minutes(text)
        self.assertEqual([(d["ayes"], d["noes"], len(d["votes"])) for d in divs], [(15, 6, 21)] * 2)


class RecordTests(unittest.TestCase):
    def test_kinds_and_dates(self):
        self.assertEqual(S.nt_record_kind(record("full_record_1047080_minutes_2026-07-23.json")), "minutes")
        self.assertEqual(S.nt_record_kind(record("full_record_1033699_minutes_2025-11-25.json")), "minutes")
        self.assertEqual(S.nt_record_kind(record("full_record_1033728_debates_2025-11-25.json")), "debates")
        self.assertEqual(S.nt_record_kind(record("full_record_997077_minutes_parent_2025-05-15.json")), "parent")
        self.assertEqual(S.nt_record_date(record("full_record_1047080_minutes_2026-07-23.json")), "2026-07-23")
        self.assertFalse(S.nt_is_draft(record("full_record_1047080_minutes_2026-07-23.json")))

    def test_sitemap_counts_pages_per_handle(self):
        self.assertIn("sitemap", S.parse_nt_sitemap_index(fixture("sitemap_index.xml.gz", "rb"))[0])
        shard = gzip.compress(
            b'<urlset><url><loc>https://territorystories.nt.gov.au/10070/1047080/0</loc></url>'
            + b"".join(b'<url><loc>https://territorystories.nt.gov.au/10070/1047080/0/%d</loc></url>' % k
                       for k in range(1, 6))
            + b'<url><loc>https://territorystories.nt.gov.au/10070/997077/0</loc></url></urlset>')
        self.assertEqual(S.parse_nt_sitemap(shard), {1047080: 5, 997077: 0})
        self.assertEqual(S.parse_nt_sitemap(fixture("sitemap_sample.xml"))[1047080], 0)


class PullTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("pdftotext"), "poppler's pdftotext not installed")
    def test_a_new_minutes_record_is_found_and_its_divisions_stored(self):
        rec = json.loads(fixture("full_record_1047080_minutes_2026-07-23.json"))
        rec["results"][0]["pages"] = rec["results"][0]["pages"][:2]
        page_pdfs = {rec["results"][0]["pages"][0]["link"]: fixture("minutes_2026-07-23_meeting60_p2.pdf", "rb"),
                     rec["results"][0]["pages"][1]["link"]: fixture("minutes_2026-07-23_meeting60_p3.pdf", "rb")}
        shard = gzip.compress(b"<urlset>" + b"".join(
            b"<url><loc>https://territorystories.nt.gov.au/10070/%d/0%s</loc></url>" % (h, s)
            for h, n in ((1047080, 5), (1047081, 1), (900000, 8))
            for s in [b""] + [b"/%d" % k for k in range(1, n + 1)]) + b"</urlset>")
        index = gzip.compress(b"<sitemapindex><sitemap><loc>https://territorystories.nt.gov.au/sitemap_0.txt.gz"
                              b"</loc></sitemap></sitemapindex>")
        asked = []

        class Client:
            def get_bytes(self, url, feed, slug, *a, **kw):
                asked.append(url)
                return {S.NT_TS_SITEMAP: index,
                        "https://territorystories.nt.gov.au/sitemap_0.txt.gz": shard}.get(url) or page_pdfs[url]

            def get_json(self, url, feed, slug, *a, **kw):
                asked.append(url)
                self.test.assertEqual(url, S.NT_TS_RECORD.format(1047080))   # 1 page / below floor: never asked
                return rec

        c = Client()
        c.test = self
        conn = db.init_db(db.connect(":memory:"))
        r, d, _o, g = S.pull_nt_votes(conn, c, "2026-11-15", S.load_taxonomy(), drain.Budget(600))
        self.assertEqual((r, d, g), (1, 2, 0))
        rows = conn.execute("SELECT division_key, ayes, noes, url FROM aus_divisions ORDER BY 1").fetchall()
        self.assertEqual(tuple(rows[0]), ("nt:2026-07-23:la:1", 15, 6, "https://territorystories.nt.gov.au/10070/1047080"))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM aus_votes WHERE member_key='nt:name:mr-edgington'")
                         .fetchone()[0], 2)
        # A second run asks nothing new of full_record and reads no page.
        asked.clear()
        r2, _d, _o, _g = S.pull_nt_votes(conn, c, "2026-11-16", S.load_taxonomy(), drain.Budget(600))
        self.assertEqual(r2, 0)
        self.assertFalse([u for u in asked if "amazonaws" in u or "full_record" in u])


class FirstResultsFixTests(unittest.TestCase):
    """What the first pass on the Mini got wrong (17 November 2026)."""

    def test_names_run_together_are_split(self):
        text = ("15. SOME BILL 2026 (SERIAL 1)\n"
                "   Question put and the Assembly divided:\n"
                "     Ayes 5\n"
                "     Mr Charls Mr Edgington   Mrs Finocchiaro Mr Howe\n"
                "     Dr Rahman\n"
                "     Noes 3\n"
                "     Mr Brown J Davis K McNamara\n"
                "\n"
                "   Question agreed to.\n")
        d = votes.parse_nt_minutes(text)[0]
        self.assertEqual([v[0] for v in d["votes"]],
                         ["Mr Charls", "Mr Edgington", "Mrs Finocchiaro", "Mr Howe", "Dr Rahman",
                          "Mr Brown", "J Davis", "K McNamara"])

    def test_a_numbered_paper_is_not_the_item_of_business(self):
        text = ("7. MOTION - REMOTE HOUSING\n"
                "   Papers tabled:\n"
                "     1. Photo, Signing of the 10-year Partnership Agreement\n"
                "   Question put and the Assembly divided:\n"
                "     Ayes 1\n     Mr Yan\n     Noes 1\n     Mr Brown\n\n   Motion passed.\n")
        self.assertEqual(votes.parse_nt_minutes(text)[0]["heading"], "Motion - Remote Housing")

    def test_a_mark_over_one_name_and_a_lost_surname(self):
        # 21 July 2026: 'Mr' with its surname lost before 'Noes 16', and a
        # pen mark over 'Mr O'Gallagher' ("Mr0'(").
        text = ("   Question, that the amendment be agreed to, put and the Assembly divided:\n"
                " Ayes 3\n Mr Brown          J Davis          Mr\n"
                " Noes 4\n Mr Howe           Mr Kerle\n"
                " Mr0'(             Mr Patel        MrYan\n"
                "Amendment not agreed to.\n")
        d = votes.parse_nt_minutes(text)[0]
        self.assertEqual([v[:2] for v in d["votes"]],
                         [("Mr Brown", "aye"), ("J Davis", "aye"), ("Mr Howe", "no"), ("Mr Kerle", "no"),
                          ("Mr Patel", "no"), ("Mr Yan", "no")])

    def test_side_by_side_columns_closed_up_after_a_page_break(self):
        text = ("    The Assembly divided:\n"
                "      Ayes 3               Noes 3\n"
                "      Ms Ah Kit             Ms Boothby\n"
                "      Mr Bowden             Mr Burgoyne\n\n"
                "                  MINUTES OF PROCEEDINGS: Wednesday 17 May 2023\n\n"
                "      Mr Kirby Mrs Hersey\n"
                "    Motion agreed to.\n")
        d = votes.parse_nt_minutes(text)[0]
        self.assertEqual([v[:2] for v in d["votes"]],
                         [("Ms Ah Kit", "aye"), ("Ms Boothby", "no"), ("Mr Bowden", "aye"), ("Mr Burgoyne", "no"),
                          ("Mr Kirby", "aye"), ("Mrs Hersey", "no")])

    def test_scanned_minutes_page_break_rule_and_spaced_head(self):
        # 21 October 1993 and 5 October 2004: the list runs over a page whose
        # head the OCR spaces out or underlines with a broken rule.
        for head in ("   MINUTES OF PROCEEDINGS - Thursday 21 October 1993\n"
                     "- - - - - - - - - - - ~ - - - - - - · - - - · · - - -----------------·\n",
                     "M IN U T E S O F P R O C E E D IN G S - T u esd ay 5 O ctob er 2 0 0 4\n"):
            text = ("      The Assembly divided (the Speaker, Hon. N.M. Dondas, in the Chair) -\n\n"
                    "                AYES, 3                                       NOES, 2\n\n"
                    "            Mr Coulter                                 Mr Bailey\n"
                    "            Mr Dondas                        '         Mr Bell\n\n\n"
                    "                                     732\n\n" + head + "\n\n"
                    "            Mr Finch\n\n"
                    "     Motion agreed to.\n")
            d = votes.parse_nt_minutes(text)[0]
            self.assertEqual(sorted(v[0] for v in d["votes"] if v[1] == "aye"),
                             ["Mr Coulter", "Mr Dondas", "Mr Finch"])
            self.assertEqual(sorted(v[0] for v in d["votes"] if v[1] == "no"), ["Mr Bailey", "Mr Bell"])

    def test_a_title_lost_from_the_text_layer(self):
        # 19 March 2025: 'Brown' printed without her title.
        text = ("The Assembly divided.\n\n     Ayes 7\n"
                "        Brown                 J Davis        MrGuyula          K McNamara\n"
                "     Mr Paech                 Ms Uibo        Mr Young\n\n     Noes 1\n"
                "     Ms Boothby\n    Amendment not agreed to.\n")
        d = votes.parse_nt_minutes(text)[0]
        self.assertEqual(sum(1 for v in d["votes"] if v[1] == "aye"), 7)
        self.assertIn("Brown", [v[0] for v in d["votes"]])

    def test_scanned_minutes_ocr_spacing(self):
        # 13 November 1991: 'M r Hatton', 'Mrs P a dgham-Purich', 'Mr   Collins'.
        text = ("      The Assembly divided (the Speaker, Hon. N.M. Dondas, in the Chair) -\n\n"
                "                AYES, 2                                       NOES, 2\n\n"
                "            Mr   Collins                               Mr Bailey\n"
                "            M r Hatton                                 Mrs P a dgham-Purich\n\n"
                "     A nd so it was resolved in the affirmative.\n"
                "\n      The Assembly divided (the Speaker, Hon. N.M. Dondas, in the Chair) -\n\n"
                "                AYES, 1                                       NOES, 1\n\n"
                "            Mr Bailey                                  Mr Hatton\n\n"
                "     M o tion negatived accordingly.\n")
        divs = votes.parse_nt_minutes(text)
        self.assertEqual([v[:2] for v in divs[-1]["votes"]], [("Mr Bailey", "aye"), ("Mr Hatton", "no")])
        d = divs[0]
        self.assertEqual([v[:2] for v in d["votes"]],
                         [("Mr Collins", "aye"), ("Mr Bailey", "no"), ("Mr Hatton", "aye"),
                          ("Mrs Padgham-Purich", "no")])

    def test_misprinted_names_fold_into_the_member(self):
        conn = db.init_db(db.connect(":memory:"))
        rows = [("d{0}".format(k), "nt:name:j-davis", "no") for k in range(12)]
        rows += [("d0", "nt:name:j-davjs", "no"), ("d1", "nt:name:mr-charts", "aye")]
        rows += [("d{0}".format(k), "nt:name:mr-charls", "aye") for k in range(2, 14)]
        conn.executemany("INSERT INTO aus_votes (division_key, member_key, vote, teller) VALUES (?,?,?,0)", rows)
        self.assertEqual(S.mend_nt_names(conn), 2)
        got = dict(conn.execute("SELECT member_key, COUNT(*) FROM aus_votes GROUP BY 1").fetchall())
        self.assertEqual(got, {"nt:name:j-davis": 12, "nt:name:mr-charls": 13})


if __name__ == "__main__":
    unittest.main()


class OlderAssemblies(unittest.TestCase):
    """16 December 2026: the Minutes before the 15th Assembly."""

    def test_side_by_side_lists(self):
        from src import au_states_votes as V
        text = ("      Question put.\n      The Assembly divided:\n"
                "              Noes 16              Ayes 4\n"
                "              Ms Ah Kit            Mrs Finocchiaro\n"
                "              Mr Costa             Mr Higgins\n"
                "              Ms Fyles             Mrs Lambley\n"
                "              Mr Gunner            Mr Mills\n"
                "              Mr Kirby\n\n      Question negatived.\n")
        (d,) = V.parse_nt_minutes(text)
        self.assertEqual((d["ayes"], d["noes"]), (4, 16))
        self.assertEqual([n for n, v, _t in d["votes"] if v == "aye"],
                         ["Mrs Finocchiaro", "Mr Higgins", "Mrs Lambley", "Mr Mills"])
        self.assertIn("Mr Kirby", [n for n, v, _t in d["votes"] if v == "no"])
        self.assertEqual(d["result"], "Question negatived")

    def test_the_twelfth_assemblys_dashed_heads(self):
        from src import au_states_votes as V
        text = ("      Question \u2013 put\n\n      The Assembly divided:\n\n"
                "            Ayes - 9                  Noes - 15\n"
                "            Ms Fyles                  Ms Anderson\n"
                "            Mr Gunner                 Mr Chandler\n"
                "            Mr Wood                   Mrs Lambley\n"
                "                                      Mr Westra van Holthe\n\n"
                "      Motion negatived.\n")
        (d,) = V.parse_nt_minutes(text)
        self.assertEqual((d["ayes"], d["noes"]), (9, 15))
        self.assertEqual([n for n, v, _t in d["votes"] if v == "aye"], ["Ms Fyles", "Mr Gunner", "Mr Wood"])
        self.assertIn("Mr Westra van Holthe", [n for n, v, _t in d["votes"] if v == "no"])
        self.assertEqual(d["result"], "Motion negatived")

    def test_long_names_and_page_breaks_in_the_lists(self):
        from src import au_states_votes as V
        text = ("      The Assembly divided:\n\n"
                "            Ayes - 11                  Noes - 3\n\n"
                "            Ms Anderson                Mr Barrett\n\n\n"
                "                                                    822\n\n"
                "MINUTES OF PROCEEDINGS \u2013 Wednesday 25 May 2016\n\n"
                "            Mrs Finocchiaro          Mr Chandler\n"
                "                                     Mr Westra van Holthe\n\n"
                "      Motion not agreed to.\n\n"
                "      The Assembly divided:\n\n"
                "            Ayes - 3                 Noes - 1\n\n"
                "            Mr Barrett                Ms Anderson\n"
                "            Mr Westra van Holthe\n"
                "            Mr Wood\n\n"
                "      Motion agreed to.\n")
        a, b = V.parse_nt_minutes(text)
        self.assertEqual([n for n, v, _t in a["votes"] if v == "no"],
                         ["Mr Barrett", "Mr Chandler", "Mr Westra van Holthe"])
        self.assertEqual([n for n, v, _t in b["votes"] if v == "aye"],
                         ["Mr Barrett", "Mr Westra van Holthe", "Mr Wood"])
        self.assertEqual([n for n, v, _t in b["votes"] if v == "no"], ["Ms Anderson"])

    def test_the_eleventh_assemblys_caps_heads_and_pairs(self):
        from src import au_states_votes as V
        text = ("      The Assembly divided (the Acting Speaker, Ms L. Walker, in the Chair) -\n\n"
                "                    AYES, 10                                    NOES, 11\n\n"
                "                Dr Burns                                    Ms Anderson\n"
                "                Ms Walker                                   Mr Westra van Holthe\n"
                "                                                            Mr Wood\n"
                "      Pairs: Mr Hampton with Mrs Lambley.\n"
                "             Mrs Aagaard with Mr Mills.\n"
                "      Motion negatived accordingly.\n")
        (d,) = V.parse_nt_minutes(text)
        self.assertEqual((d["ayes"], d["noes"]), (10, 11))
        self.assertEqual([n for n, v, _t in d["votes"] if v == "no"],
                         ["Ms Anderson", "Mr Westra van Holthe", "Mr Wood"])
        self.assertEqual(d["result"], "Motion negatived accordingly")

    def test_search_results_give_minutes_handles(self):
        import au_states as S
        got = S.nt_minutes_handles([
            {"handle": "https://hdl.handle.net/10070/359647",
             "title": "Minutes of Proceedings for Meeting 73 on Wednesday 28 November 2018"},
            {"handle": "https://hdl.handle.net/10070/423460",
             "title": "Minutes of Proceedings Day 2 - Tuesday 9 August 2011"},
            {"handle": "https://hdl.handle.net/10070/780430",
             "title": "Social Policy Scrutiny Committee, Annual Report 2018-20"}])
        self.assertEqual(got, {359647, 423460})
