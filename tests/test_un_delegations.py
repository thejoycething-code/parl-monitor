"""The General Assembly's printed lists of delegations (src/un_delegations.py)."""

import sqlite3

from src import db, un_delegations as ud

# A cut-down list in the printed shape: contents first (repeating the part
# headings), page numbers, a wrapped state heading, a wrapped post, an upper
# case word inside a post, a form of address cut at a line end, French
# labels, footnotes, a delegate whose line looks like a part ("V. Vernadsky"),
# and an intergovernmental body that is not a state.
SAMPLE = """LIST OF DELEGATIONS
I.  MEMBER STATES
Afghanistan ........ 5
V.  INTERGOVERNMENTAL ORGANIZATIONS HAVING RECEIVED A STANDING
 5
I.  MEMBER STATES


AFGHANISTAN

H.E. Mr. Zalmai Rassoul, Minister for Foreign Affairs of the Islamic Republic of Afghanistan

Representatives
H.E. Mr. Zahir Tanin, Ambassador Extraordinary and Plenipotentiary, Permanent Representative
to the United Nations
Ms. Joan Vanariu, Acting Director, Protocol, Department of Prime Minister and
NEC
Mr. V. Vernadsky, Counsellor
V. Vernadsky
 6
ALGERIA

Représentants
S.E. M. Mourad Benmehidi, Ambassadeur, Représentant permanent

Conseillers
Mme Nacira Berkat, Sous-directrice

 7
UNITED KINGDOM
OF GREAT BRITAIN AND NORTHERN IRELAND

H.E. Mr. William Hague, MP, Secretary of State
Alternate Representatives
H.E
. Baroness Joyce Anelay, Minister of State*
* Chairperson of the Delegation until 24 September.

III.  NON-MEMBER STATE HAVING RECEIVED A STANDING INVITATION TO
PARTICIPATE AS OBSERVER

HOLY SEE

H.E. Archbishop Bernardito Auza, Apostolic Nuncio, Permanent Observer

V.  INTERGOVERNMENTAL ORGANIZATIONS HAVING RECEIVED A STANDING
INVITATION

EUROPEAN UNION

H.E. Mr. Thomas Mayr-Harting, Head of Delegation
"""


def test_parse_reads_state_delegations_only():
    rows = ud.parse(SAMPLE)
    by = {}
    for part, heading, seq, role, title, name, function in rows:
        by.setdefault(heading, []).append((seq, role, title, name, function))
    assert list(by) == ["AFGHANISTAN", "ALGERIA",
                        "UNITED KINGDOM OF GREAT BRITAIN AND NORTHERN IRELAND", "HOLY SEE"]
    af = by["AFGHANISTAN"]
    assert af[0] == (1, "head", "H.E. Mr.", "Zalmai Rassoul",
                     "Minister for Foreign Affairs of the Islamic Republic of Afghanistan")
    assert af[1][3] == "Zahir Tanin"
    assert af[1][4].endswith("Permanent Representative to the United Nations")
    assert af[2][4].endswith("Department of Prime Minister and NEC")
    assert [r[3] for r in af] == ["Zalmai Rassoul", "Zahir Tanin", "Joan Vanariu", "V. Vernadsky"]
    al = by["ALGERIA"]
    assert [(r[1], r[3]) for r in al] == [("representative", "Mourad Benmehidi"), ("adviser", "Nacira Berkat")]
    uk = by["UNITED KINGDOM OF GREAT BRITAIN AND NORTHERN IRELAND"]
    assert uk[0][3] == "William Hague"
    assert uk[1][:2] == (2, "alternate")
    assert uk[1][3] == "Baroness Joyce Anelay"
    assert uk[1][4] == "Minister of State"          # footnote mark and note dropped
    assert by["HOLY SEE"][0][3] == "Archbishop Bernardito Auza"


def test_store_matches_states_to_missions():
    conn = db.init_db(sqlite3.connect(":memory:"))
    missions = [("UK", "United Kingdom", "United Kingdom of Great Britain and Northern Ireland"),
                ("CABO VERDE", "Cabo Verde", None), ("AFGHANISTAN", "Afghanistan", None)]
    rows = [("MEMBER STATES", "CAPE VERDE", 1, "head", "H.E. Mr.", "José Brito", "Minister"),
            ("MEMBER STATES", "UNITED KINGDOM OF GREAT BRITAIN AND NORTHERN IRELAND", 1, "head",
             "H.E. Mr.", "William Hague", "MP"),
            ("MEMBER STATES", "NAURU", 1, "head", "H.E. Mr.", "Marcus Stephen", "President")]
    n, unmatched = ud.store(conn, 65, "ST/SG/SER.C/L.619", rows, missions)
    assert (n, unmatched) == (3, 1)
    got = dict(conn.execute("SELECT name, mission FROM un_delegates").fetchall())
    assert got == {"José Brito": "CABO VERDE", "William Hague": "UK", "Marcus Stephen": None}
    # A re-read of the same session replaces it, never doubles it.
    ud.store(conn, 65, "ST/SG/SER.C/L.619", rows[:1], missions)
    assert conn.execute("SELECT COUNT(*) FROM un_delegates").fetchone()[0] == 1


def test_delegates_link_to_their_own_parliament(tmp_path):
    from src import un_profiles
    site = tmp_path
    page = site / "pl" / "politicians" / "sejm" / "123.html"
    page.parent.mkdir(parents=True)
    page.write_text("<html><head><title>Adam Kwiatkowski · Politician Profiles</title></head></html>")
    twin = site / "politicians" / "commons" / "1.html"
    twin.parent.mkdir(parents=True)
    twin.write_text("<title>John Smith · Politician Profiles</title>")
    (site / "politicians" / "lords" / "2.html").parent.mkdir(parents=True)
    (site / "politicians" / "lords" / "2.html").write_text("<title>John Smith · Politician Profiles</title>")
    found = un_profiles.national_profiles(str(site))
    states = {"POLAND": {"name": "Poland", "long_name": "Republic of Poland",
                         "ga": {71: [{"name": "Adam Kwiatkowski"}, {"name": "Nobody Else"}]}},
              "UK": {"name": "United Kingdom", "long_name": None, "ga": {71: [{"name": "John Smith"}]}}}
    people = {"Q1": {"name": "Adam Kwiatkowski", "mission": "POLAND"}}
    assert un_profiles.link_national(states, people, found) == 2
    assert states["POLAND"]["ga"][71][0]["home"] == "/pl/politicians/sejm/123.html"
    assert states["POLAND"]["ga"][71][1]["home"] is None
    assert states["UK"]["ga"][71][0]["home"] is None       # two John Smiths: not linked
    assert people["Q1"]["home"] == "/pl/politicians/sejm/123.html"
