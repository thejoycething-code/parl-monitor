"""Member-record parity (19 October 2026, branch country-member-records):
registers of interests for Ireland and Canada (src/member_registers.py), the
family rule, and the party line DERIVED from roll calls (src/party_line.py)
in the member profiles and the Irish, Australian and US member pages."""
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import member_intel as mi  # noqa: E402
from src import member_profiles as mp  # noqa: E402
from src import member_registers as mr  # noqa: E402
from src import party_line as pl  # noqa: E402

IE_TEXT = """
REGISTER OF INTERESTS OF MEMBERS OF DÁIL ÉIREANN PURSUANT TO
SECTION 6 OF THE ABOVE MENTIONED ACTS IN RESPECT OF THE
REGISTRATION PERIOD 1 JANUARY 2025 TO 31 DECEMBER 2025.

AHERN, Ciarán  (Dublin South-West)

1. Occupations Etc…………. Nil

2. Shares Etc……………….. Nil

3. Directorships…………….. (1) Director: Crumlin Centre for Musical Arts,
Crumlin, Dublin 12: charity; (2) Member: Houses of the
Oireachtas Commission: administration.

4. Land (including property).. (1) Rossbeigh, Glenbeigh, Co. Kerry: guesthouse;
(2) Nutgrove, Portlaoise: farming.

Other Information Provided: (1) spouse 100% shareholder of the guesthouse;
(2) farmed by the member.
5. Gifts……………………… Nil

6. Property supplied or lent…
or a Service supplied
Nil

7. Travel Facilities………….. Housing study visit to Vienna (flights, meals, hotel):
Friedrich-Ebert-Stiftung, Dublin.

8. Remunerated Position…… Nil

9. Contracts………………… Supply of accommodation: Beighwatch Ltd, jointly owned with my wife.

IRIS OIFIGIÚIL, 10TH MARCH, 2026
12
McDONALD, Mary Lou  (Dublin Central)

1. Occupations Etc…………. Public representative: Leinster House, Dublin 2.

2. Shares Etc……………….. Nil

3. Directorships…………….. Nil

4. Land (including property).. Nil

5. Gifts……………………… Nil

6. Property supplied or lent…
or a Service supplied
Nil

7. Travel Facilities………….. Nil

8. Remunerated Position…… Nil

9. Contracts………………… Nil
"""

SEANAD_TEXT = """
AHEARN, Garret

1. Occupations etc. ………… (i) Farming: Clydagh; (ii) Farming: Billamore.

Other information provided: (i) Owned farmland; (ii) Rented from my father.
2. Shares etc……………….... Níl aon rud

3. Directorships………….….. Nil

4. Land (including property)… Nil

5. Gifts ……………………… Nil

6. Property supplied or lent or a
service supplied …………….. Nil

7. Travel Facilities ………….. Nil

8. Remunerated Position ……. Nil

9. Contracts ………………… Nil
"""


def _card(name, client, decl, lines, disclosed="May 30, 2025", fields=()):
    desc = ('<p class="declaration-card-description clamped">{0}</p>'.format("<br>".join(lines))
            if lines else "")
    dl = "".join('<dt class="col-sm-3">{0}</dt><dd class="col-sm-9">{1}</dd>'.format(a, b)
                 for a, b in fields)
    return ('<div class="card h-100 shadow-sm "><strong><a class="text-decoration-none" '
            'href="/en/public-registry/Details?declarationId={2}">Disclosure Summary</a></strong>'
            '<a href="/en/client?clientId={1}"><strong>{0}</strong></a>'
            '<dl class="row mb-0"><dt class="col-sm-3">Description</dt><dd class="col-sm-9">{3}'
            '</dd>{5}</dl><div class="">Disclosed on {4}</div></div>').format(
                name, client, decl, desc, disclosed, dl)


CA_PAGE = ('<p>3 Result(s) <span>&mdash; page 1 of 1</span></p>' + _card(
    "Eric Melillo", "c1", "d1",
    ["Liabilities", "Mortgage with Scotiabank", "Mortgage with RBC, with spouse",
     "Spouse's/Common-Law Partner's source(s) of income", "Last and Next 12 months: ",
     "Income from Danaka Lyn Weddings &amp; Events, a sole proprietorship",
     "Assets", "Shares of:", "- Enbridge Inc.", "- Royal Bank of Canada",
     "Dependent's/Dependents' disclosure", "Shares of Apple Inc.",
     "Activities", "Director, Family Services of York Region"]) + _card(
    "Eric Melillo", "c1", "d0", ["Liabilities", "An older loan"], disclosed="January 2, 2022") +
    _card("Anna Roberts", "c2", "d2",
          ["Investment in Private Corporations", "Nominal interest in Richview Capital MIC Inc.",
           "Affiliated Corporations (Spouse's/Common-Law Partner's)", "Spouse Co Ltd"]))


class FamilyRuleTests(unittest.TestCase):
    def test_relatives_are_caught_and_business_partners_are_not(self):
        for text in ("Mortgage with RBC, with spouse", "jointly owned with my wife",
                     "Mortgage with Desjardins, with common-law partner", "My mother's farm",
                     "left to me by my late father", "farmed by family member",
                     "Co-signer of spouse's mortgage", "Dependent's/Dependents' disclosure",
                     "a property held in trust for a relative"):
            self.assertTrue(mr.family_entry(text), text)
        for text in ("Units of Brookfield Infrastructure Partners LP", "The Galway Partnership",
                     "Beneficiary of the Miedema Family Trust", "Director, Family Services",
                     "Private house, Ballyshannon: family home", "Shares of Apple Inc."):
            self.assertFalse(mr.family_entry(text), text)


class IrelandTests(unittest.TestCase):
    def test_own_items_by_category_with_notes_and_the_period(self):
        rows = mr.parse_ie_register(IE_TEXT, "dail", "https://data.oireachtas.ie/x.pdf",
                                    "2026-02-25")
        ahern = [r for r in rows if r["name"] == "Ciarán Ahern"]
        self.assertEqual([r["category"] for r in ahern],
                         ["Directorships", "Directorships", "Land (including property)",
                          "Travel facilities"])
        self.assertTrue(ahern[0]["text"].startswith("Director: Crumlin Centre"))
        land = ahern[2]
        self.assertEqual(land["text"], "Nutgrove, Portlaoise: farming.")
        self.assertEqual(land["role"], "farmed by the member.")
        self.assertEqual((land["start"], land["end"], land["declared"]),
                         ("2025-01-01", "2025-12-31", "2026-02-25"))
        self.assertEqual(land["region"], "Dublin South-West")
        mcd = [r for r in rows if r["name"] == "Mary Lou McDonald"]
        self.assertEqual(len(mcd), 1)
        self.assertEqual(mcd[0]["category"], "Occupations")

    def test_spouse_and_family_items_are_never_returned(self):
        rows = mr.parse_ie_register(IE_TEXT, "dail") + mr.parse_ie_register(SEANAD_TEXT, "seanad")
        for r in rows:
            for f in ("text", "role", "category"):
                self.assertFalse(mr.family_entry(r.get(f)), r)
        blob = " ".join(str(v) for r in rows for v in r.values())
        for word in ("Rossbeigh", "Beighwatch", "spouse", "wife", "Billamore", "father"):
            self.assertNotIn(word, blob)
        self.assertNotIn("Nil", [r["text"] for r in rows])

    def test_seanad_roman_items_and_irish_nil(self):
        rows = mr.parse_ie_register(SEANAD_TEXT, "seanad")
        self.assertEqual([(r["name"], r["text"], r["role"]) for r in rows],
                         [("Garret Ahearn", "Farming: Clydagh", "Owned farmland")])

    def test_newest_full_register_per_house_never_a_supplement(self):
        base = "https://data.oireachtas.ie/ie/oireachtas/members/registerOfMembersInterests/"
        page = "".join('<a href="{0}{1}">x</a>'.format(base, p) for p in (
            "dail/2026/2026-02-13_supplement-to-register-of-members-interests-2024-dail_en.pdf",
            "dail/2026/2026-02-25_register-of-member-s-interests-dail-eireann-2025_en.pdf",
            "dail/2025/2025-06-18_register-of-member-s-interests-dail-eireann-2022-2024_en.pdf",
            "seanad/2026/2026-03-10_register-of-member-s-interests-seanad-eireann-2025_en.pdf"))
        got = mr.ie_register_links(page)
        self.assertEqual(got["dail"][1], "2026-02-25")
        self.assertEqual(got["seanad"][1], "2026-03-10")

    def test_matching_to_member_codes_by_name_and_house(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE ie_members (member_code, name, house, end_date)")
        conn.executemany("INSERT INTO ie_members VALUES (?,?,?,?)", [
            ("Ciaran-Ahern.D.2024", "Ciarán Ahern", "dail", None),
            ("Mary-Lou-McDonald.D.2011", "Mary Lou McDonald", "dail", None)])
        rows = mr.ie_match(mr.parse_ie_register(IE_TEXT, "dail"), mr.ie_keys(conn))
        self.assertEqual({r["member_key"] for r in rows},
                         {"Ciaran-Ahern.D.2024", "Mary-Lou-McDonald.D.2011"})


class CanadaTests(unittest.TestCase):
    def test_family_sections_skipped_whole_and_the_latest_summary_kept(self):
        rows = mr.ca_rows(mr.parse_ca_cards(CA_PAGE), "ca-disclosure")
        got = [(r["name"], r["category"], r["text"]) for r in rows]
        self.assertEqual(got, [
            ("Eric Melillo", "Liabilities", "Mortgage with Scotiabank"),
            ("Eric Melillo", "Assets (Shares of)", "Enbridge Inc."),
            ("Eric Melillo", "Assets (Shares of)", "Royal Bank of Canada"),
            ("Eric Melillo", "Activities", "Director, Family Services of York Region"),
            ("Anna Roberts", "Investment in Private Corporations",
             "Nominal interest in Richview Capital MIC Inc.")])
        blob = " ".join(str(v) for r in rows for v in r.values())
        for word in ("Danaka", "spouse", "Spouse", "Apple", "older loan"):
            self.assertNotIn(word, blob)
        self.assertEqual(rows[0]["declared"], "2025-05-30")
        self.assertTrue(rows[0]["url"].endswith("declarationId=d1"))

    def test_travel_and_gifts(self):
        travel = _card("Steven Bonk", "c3", "t1", [], disclosed="October 6, 2026", fields=(
            ("Destination(s)", "Belgrade, Serbia"),
            ("Sponsor of the &#x200B;trip", "Serbian-Canadian Parliamentary Friendship group"),
            ("Purpose", "<div>Meet the group</div>"),
            ("Dates", "August 22, 2026 &ndash; August 26, 2026 (5 days)")))
        rows = mr.ca_rows(mr.parse_ca_cards(travel), "ca-travel")
        self.assertEqual(rows[0]["text"],
                         "Belgrade, Serbia: Serbian-Canadian Parliamentary Friendship group")
        self.assertEqual((rows[0]["start"], rows[0]["end"], rows[0]["role"]),
                         ("2026-08-22", "2026-08-26", "Meet the group"))
        gift = _card("Leslie Church", "c4", "g1", [], disclosed="September 9, 2026", fields=(
            ("Nature", "Tickets to TIFF"), ("Source", "TIFF"),
            ("Circumstance", "Invited with my spouse"), ("Gift received date", "September 10, 2026")))
        self.assertEqual(mr.ca_rows(mr.parse_ca_cards(gift), "ca-gifts"), [])

    def test_pages_are_never_archived(self):
        calls = []

        class Client:
            def get_text(self, url, feed, slug, archive=True, **kw):
                calls.append((url, archive))
                return CA_PAGE

            def get_bytes(self, url, feed, slug, archive=True, **kw):  # pragma: no cover
                calls.append((url, archive))
                return b""
        from unittest import mock
        conn = sqlite3.connect(":memory:")
        with mock.patch("src.robots_guard.guard", lambda c, feed, **kw: c):
            got = mr.fetch_ca(conn, Client(), "2026-10-19", log=lambda *_a: None)
        self.assertEqual(set(got), set(mr.CA_TYPES))
        self.assertTrue(calls)
        self.assertFalse([u for u, archive in calls if archive])

    def test_registered_with_member_intel(self):
        self.assertIn("ie", mi.FETCHERS)
        self.assertIn("ca", mi.FETCHERS)


class PartyLineTests(unittest.TestCase):
    SIDE = staticmethod(lambda w: {"Y": "yea", "N": "nay"}.get(w))

    def test_majority_and_who_went_against_it(self):
        rows = [(1, "A", "Y"), (2, "A", "Y"), (3, "A", "N"), (4, "A", "Abs"),
                (5, "B", "N"), (6, "B", "N"), (7, "B", "N"), (8, "B", "Y"),
                (9, "C", "Y"), (10, "C", "N"),                       # too small
                (11, "D", "Y"), (12, "D", "Y"), (13, "D", "N"), (14, "D", "N"),   # tied
                (15, "Independent", "N"), (16, "Independent", "N"), (17, "Independent", "Y"),
                (18, None, "Y")]
        self.assertEqual(pl.majorities(rows, self.SIDE), {"A": "yea", "B": "nay"})
        self.assertEqual(pl.against(rows, self.SIDE), {3, 8})

    def test_generic_words(self):
        side = pl.side_for("zz")
        self.assertEqual([side(w) for w in ("Ja", "nein", "Dafür", "Enthaltung", "Tá")],
                         ["yea", "nay", "yea", None, "yea"])

    def test_profiles_mark_with_and_against_at_the_vote_only(self):
        spec = mp.Spec("zz", "", None)

        def v(party, pos, basis=mp.AT_VOTE, derived=False):
            return {"party": party, "position": pos, "basis": basis, "derived": derived}
        rows = [v("A", "yes"), v("A", "yes"), v("A", "no"), v("B", "no"), v("B", "no"),
                v("B", "no"), v("A", "no", basis=mp.AS_LISTED), v("A", "no", derived=True)]
        mp.attach_derived_line(spec, rows)
        self.assertEqual([r.get("derived_line") for r in rows],
                         ["with", "with", "against", "with", "with", "with", None, None])
        listed = mp.Spec("zz", "", None, basis="as_listed", listed_line=True,
                         listed_label=mp.AS_LISTED)
        rows = [v(p, w, basis=mp.AS_LISTED) for p, w in (("A", "yes"),) * 3 + (("A", "no"),)]
        mp.attach_derived_line(listed, rows)
        self.assertEqual(rows[-1]["derived_line"], "against")

    def test_a_published_whip_line_is_not_overridden(self):
        spec = mp.Spec("br", "", None, party_line=lambda conn: None)
        rows = [{"party": "A", "position": "Sim", "basis": mp.AT_VOTE, "derived": False}] * 4
        mp.attach_derived_line(spec, rows)
        self.assertFalse(any("derived_line" in r for r in rows))

    def test_the_vote_pages_carry_member_indexes(self):
        from src import au_profiles, ie_profiles, us_profiles
        rows = [(0, "FF", "Y"), (1, "FF", "Y"), (2, "FF", "N"), (3, "SF", "N")]
        for mod in (ie_profiles, au_profiles, us_profiles):
            self.assertEqual(mod.derived_against(rows), [2])


class GermanyTests(unittest.TestCase):
    def test_sidejobs_keep_the_current_mandate_only(self):
        reply = {"data": [{"label": "Stellv. Landesvorsitzender", "mandates": [
            {"id": 53783, "label": "Helmut Kleebank (Bundestag 2021 - 2025)"},
            {"id": 68648, "label": "Helmut Kleebank (Bundestag 2025 - 2029)"}]}]}
        self.assertEqual(len(mi.parse_de_sidejobs(reply)), 2)
        rows = mi.parse_de_sidejobs(reply, keep={"68648"})
        self.assertEqual([(r["member_key"], r["name"]) for r in rows],
                         [("68648", "Helmut Kleebank")])

    def test_co_signed_drucksachen_on_our_ground(self):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.execute("CREATE TABLE de_authorship (nummer, author, wahlperiode, vorgang_id, art, "
                     "datum, titel, source)")
        conn.execute("CREATE TABLE de_vorgaenge (vorgang_id, titel, datum, areas, tier, "
                     "triage_score)")
        conn.executemany("INSERT INTO de_vorgaenge VALUES (?,?,?,?,?,?)", [
            ("1", "NIPT monitoring", "2026-01-28", "[1]", 1, None),
            ("2", "Roads", "2026-01-28", "[]", None, None),
            ("3", "Judged out", "2026-01-28", "[1]", 2, 0)])
        conn.executemany("INSERT INTO de_authorship VALUES (?,?,?,?,?,?,?,?)", [
            ("21/1", "Hubert Hüppe", "21", "1", "Antrag", "2026-01-28", None, "signers"),
            ("21/2", "Hubert Hüppe", "21", "2", "Antrag", "2026-01-28", None, "signers"),
            ("21/3", "Hubert Hüppe", "21", "3", "Antrag", "2026-01-28", None, "signers"),
            ("21/4", "Hubert Hüppe", "21", "1", "Kleine Anfrage", "2026-01-28", None, "cover")])
        rows = mp.SPECS["de"].authored(conn, set())
        self.assertEqual([(r["key"], r["name"], r["role"]) for r in rows],
                         [("1", "Hubert Hüppe", "Antrag: co-signed (the signature block)")])
        self.assertEqual(rows[0]["url"], "https://dip.bundestag.de/vorgang/-/1")
        self.assertEqual(len(mp.SPECS["de"].questions(conn, set())), 1)
        self.assertTrue(mp.SPECS["de"].listed_line)


class IrishPageInterestsTests(unittest.TestCase):
    def test_member_interests_from_mi_interests(self):
        from src import ie_profiles
        conn = mi.ensure(sqlite3.connect(":memory:"))
        conn.row_factory = sqlite3.Row
        rows = mr.ie_match(mr.parse_ie_register(IE_TEXT, "dail", "u", "2026-02-25"),
                           {("dail", "ciaran ahern"): "Ciaran-Ahern.D.2024"})
        mi.replace(conn, "ie", mr.IE_SOURCE, "2026-10-19", interests=rows)
        got = ie_profiles.member_interests(conn, {"Ciaran-Ahern.D.2024": 0})
        self.assertEqual(list(got), ["Ciaran-Ahern.D.2024"])
        self.assertEqual(len(got["Ciaran-Ahern.D.2024"]["items"]), 4)
        self.assertEqual(got["Ciaran-Ahern.D.2024"]["declared"], "2026-02-25")


US_REPORT = """Filing Type: Annual Report
S\x00\x00\x00 A: A\x00\x00 "U\x00" I\x00
Asset Owner Value of Asset Income Type(s) Income Tx. >
$1,000?
Alta Vista Credit Union [BA] $1,001 - $15,000Interest $1 -
$200
AAA Universal Life Insurance [WU] JT $15,001 - $50,000Tax-Deferred
TIAA CREF \u21d2
CREF Stock Account - R2 (QCSTPX) [MF]
SP $15,001 - $50,000Tax-Deferred
Child savings account \u21d2
Iadvisor 529 Age 18+ [OT]
$1,001 - $15,000
Dependent's trust \u21d2 DC $1,001 - $15,000 Tax-Deferred
Filing ID #10076409
Vanguard 500 Index Fd (VFIAX) [MF]
VanEck High Yield Muni ETF (HYD)JT $250,001 - Dividends $5,001 - [EF]
Edward Jones Acct \u21d2
Pacem Defense LLC, 100% Interest [OL]
$500,001 -
$1,000,000
L\x00\x00 : Perry, FL, US
D\x00\x00 : manufactures lethal munitions
S\x00\x00\x00 B: T\x00
Owner Date Tx. Type Amount
SP Apple Inc. 01/02/2025 P $1,001 - $15,000
S\x00\x00\x00 C: E\x00 I\x00
Source Type Amount
University of Redlands spouse salary N/A
San Bernardino Water District dependent child salary N/A
State of Missouri Defined benefit pension, House and Senate
Service $13,941.00
S\x00\x00\x00 D: L\x00
Owner Creditor Date Incurred Type Amount of
Liability
JT RoundPoint Mortgage Servicing
Corporation
October 2012 Residential Home Mortgage $250,001 -
$500,000
U.S. Department of Education January 2009 Student Loan $50,001 - $100,000
S\x00\x00\x00 E: P\x00
Position Name of Organization
Board Member Jazz District Renaissance Corporation
S\x00\x00\x00 H: T\x00
Trip Details Inclusions
Source Start
Date
End Date Itinerary Days at Own
Exp.
Lodging? Food? Family?
American Israel
Education Foundation
08/06/202508/14/2025Los Angeles, CA -
Jerusalem, Israel - Los
Angeles, CA
0
Y Y Y
The Aspen Institute, Inc.05/26/202505/31/2025Los Angeles, CA -
Malaga, Spain - Los Angeles, CA
S\x00\x00\x00 A\x00\x00 B I\x00 V\x00 D\x00
TIAA CREF (Owner: SP)
E\x00\x00\x00\x00\x00 S\x00, D\x00
Exemption: Have you excluded from this report any other assets of a spouse or dependent child
"""

US_INDEX = b"""<?xml version="1.0" encoding="utf-8"?>
<FinancialDisclosure>
<Member><Last>Aguilar</Last><First>Pete</First><FilingType>O</FilingType><StateDst>CA33</StateDst>
<Year>2025</Year><FilingDate>5/12/2026</FilingDate><DocID>100</DocID></Member>
<Member><Last>Aguilar</Last><First>Pete</First><FilingType>A</FilingType><StateDst>CA33</StateDst>
<Year>2025</Year><FilingDate>8/13/2026</FilingDate><DocID>101</DocID></Member>
<Member><Last>Aguilar</Last><First>Pete</First><FilingType>P</FilingType><StateDst>CA33</StateDst>
<Year>2025</Year><FilingDate>9/13/2026</FilingDate><DocID>102</DocID></Member>
<Member><Last>Hopeful</Last><First>Ann</First><FilingType>C</FilingType><StateDst>CA34</StateDst>
<Year>2025</Year><FilingDate>9/13/2026</FilingDate><DocID>103</DocID></Member>
<Member><Last>Begich</Last><First>Nick</First><FilingType>O</FilingType><StateDst>AK00</StateDst>
<Year>2025</Year><FilingDate>5/13/2026</FilingDate><DocID>104</DocID></Member>
</FinancialDisclosure>"""


class USDisclosureTests(unittest.TestCase):
    REPORT = {"first": "Pete", "last": "Aguilar", "year": "2025", "doc": "101",
              "filed": "2026-08-13", "type": "A", "state_dst": "CA33"}

    def rows(self):
        from src import us_disclosures as fd
        return fd.parse_report(US_REPORT.replace("\x00", " "), self.REPORT, "A000371",
                               "https://disclosures-clerk.house.gov/x.pdf")

    def test_own_entries_by_schedule(self):
        got = [(r["category"].split(":")[0], r["text"], r["role"]) for r in self.rows()]
        self.assertEqual(got[0], ("Report filed", "Amended annual report for 2025", None))
        self.assertIn(("Schedule A", "Alta Vista Credit Union [BA]", "value $1,001 - $15,000"), got)
        self.assertIn(("Schedule A", "Edward Jones Acct \u21d2 Pacem Defense LLC, 100% Interest [OL]",
                       "value $500,001 - $1,000,000"), got)
        self.assertIn(("Schedule C", "State of Missouri Defined benefit pension, House and Senate "
                       "Service $13,941.00", None), got)
        self.assertIn(("Schedule D", "U.S. Department of Education January 2009 Student Loan "
                       "$50,001 - $100,000", None), got)
        self.assertIn(("Schedule E", "Board Member Jazz District Renaissance Corporation", None), got)
        trips = [r for r in self.rows() if r["category"].startswith("Schedule H")]
        self.assertEqual([(t["text"], t["start"], t["end"], t["role"]) for t in trips], [
            ("American Israel Education Foundation", "2025-08-06", "2025-08-14",
             "Los Angeles, CA - Jerusalem, Israel - Los Angeles, CA"),
            ("The Aspen Institute, Inc.", "2025-05-26", "2025-05-31",
             "Los Angeles, CA - Malaga, Spain - Los Angeles, CA")])
        self.assertTrue(all(r["declared"] == "2026-08-13" and r["member_key"] == "A000371"
                            for r in self.rows()))

    def test_spouse_dependent_and_joint_entries_are_never_returned(self):
        blob = " ".join(str(v) for r in self.rows() for v in r.values())
        # 'Vanguard 500' is the asset whose 'DC' owner the form printed before a
        # page break, on its parent's line.
        for word in ("AAA Universal", "CREF Stock", "Iadvisor", "Dependent", "Redlands", "Vanguard", "VanEck",
                     "San Bernardino", "RoundPoint", "Apple", "spouse", "Owner: SP", "Exemption"):
            self.assertNotIn(word, blob)
        self.assertFalse([r for r in self.rows() if r["category"].startswith("Schedule B")])

    def test_a_scan_is_listed_as_filed_and_not_read(self):
        from src import us_disclosures as fd
        rows = fd.parse_report("", self.REPORT)
        self.assertEqual(len(rows), 1)
        self.assertIn("paper filing", rows[0]["role"])

    def test_index_latest_annual_report_per_member_and_matching(self):
        from src import us_disclosures as fd
        got = fd.latest_reports(fd.parse_index(US_INDEX))
        self.assertEqual(sorted(r["doc"] for r in got), ["101", "104"])
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE us_members (bioguide, name, state, district, chamber)")
        conn.executemany("INSERT INTO us_members VALUES (?,?,?,?,?)", [
            ("A000371", "Pete Aguilar", "CA", "33", "house"),
            ("B001323", "Nicholas J. Begich III", "AK", "AL", "house"),
            ("P000619", "Mary Sattler Peltola", "AK", "0", "house")])
        keys = fd.house_keys(conn)
        self.assertEqual({r["doc"]: fd.match(r, keys) for r in got},
                         {"101": "A000371", "104": "B001323"})

    def test_pdfs_never_archived_and_senate_never_asked(self):
        from unittest import mock
        from src import us_disclosures as fd
        calls = []
        import io
        import zipfile
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("2025FD.xml", US_INDEX)

        class Client:
            def get_bytes(self, url, feed, slug, archive=True, **kw):
                calls.append((url, archive))
                return buf.getvalue() if url.endswith(".zip") else b"%PDF"
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE us_members (bioguide, name, state, district, chamber)")
        conn.execute("INSERT INTO us_members VALUES ('A000371', 'Pete Aguilar', 'CA', '33', 'house')")
        logs = []
        with mock.patch("src.robots_guard.guard", lambda c, feed, **kw: c), \
                mock.patch.object(fd, "report_text", lambda raw: US_REPORT.replace("\x00", " ")):
            got = fd.fetch_us(conn, Client(), "2026-10-20", log=logs.append)
        pdfs = [(u, a) for u, a in calls if u.endswith(".pdf")]
        self.assertEqual(pdfs, [(fd.PDF.format("2025", "101"), False)])
        self.assertFalse([u for u, _ in calls if "senate" in u])
        # The House reader never asks the Senate: tools/us_senate_efd.py reads it.
        self.assertTrue(any("us_senate_efd" in line for line in logs))
        self.assertGreater(len(got[fd.SOURCE][1]), 5)

    def test_the_notice_is_on_every_page_that_shows_the_data(self):
        from src import us_disclosures as fd
        self.assertEqual(fd.NOTICE, "Financial disclosure data: by law (5 U.S.C. 13107(c)) not "
                         "for any commercial use or for soliciting money for any political, "
                         "charitable or other purpose.")
        # (23 October 2026: Chris, 'Move them onto the shared template'): templates/us-votes.html is
        # gone; the notice heads the shared template's financial disclosure section.
        tpl = open(os.path.join(ROOT, "src", "older_vote_pages.py"), encoding="utf-8").read()
        self.assertIn('"note": old.get("fd_notice")', tpl)
        self.assertIn("secnote strong", open(os.path.join(ROOT, "templates", "country-votes.html"),
                                             encoding="utf-8").read())
        self.assertIn(fd.NOTICE.rstrip("."), mi.SOURCE_LINES["us-fd"])
        from src import us_profiles
        self.assertEqual(us_profiles.FD_NOTICE, fd.NOTICE)


if __name__ == "__main__":
    unittest.main()
