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
                         "ga": {71: [{"name": "Adam Kwiatkowski"}, {"name": "Nobody Else"}]}, "cm": {}},
              "UK": {"name": "United Kingdom", "long_name": None, "ga": {71: [{"name": "John Smith"}]}, "cm": {}}}
    people = {"Q1": {"name": "Adam Kwiatkowski", "mission": "POLAND"}}
    assert un_profiles.link_national(states, people, found) == 2
    assert states["POLAND"]["ga"][71][0]["home"] == "/pl/politicians/sejm/123.html"
    assert states["POLAND"]["ga"][71][1]["home"] is None
    assert states["UK"]["ga"][71][0]["home"] is None       # two John Smiths: not linked
    assert people["Q1"]["home"] == "/pl/politicians/sejm/123.html"


# A commission list page in the layout text's shape: header, three columns,
# a wrapped country, a name cut at its column's edge, a post on the next
# line, a head of delegation mark, and a body that is not a state.
PAGE = (
    " Country           Representative                    Alternates                        Advisers\n"
    " Argentina         Ms. Ursula Basset (HOD)           H.E. Mr. Francisco Tropepi\n"
    "                                                     Mr. Fabián Oddone\n"
    " Antigua and       H.E. Mr. Walton Webson            Mr. Glentis Thomas                Ms. Asha Challenger\n"
    " Barbuda                                                                               Mr. Jamie Saunders\n"
    " Bahrain           H.E. Lulwa Saleh Al Awadhi –      Mr. Ali Hassan\n"
    "                   Secretary-General of the Supreme\n"
    "                   Council for Women\n"
    " Bangladesh        H.E. Ms. Sharmeen Murshid         Mr. Mohammad Arifur Rahmankhan    Dr. Mohammad Wahid\n"
    "                                                     Sheikh                            Hossain\n"
    " UN Women          Ms. Sima Bahous                   Mr. Someone Else\n"
    "                                                                     E/CN.6/2025/INF/1 2/30\n")


def test_commission_table_rows():
    missions = [("ARGENTINA", "Argentina", None), ("ANTIGUA AND BARBUDA", "Antigua and Barbuda", None),
                ("BAHRAIN", "Bahrain", None), ("BANGLADESH", "Bangladesh", None)]
    rows = ud.parse_table([PAGE], ud.state_matcher(missions))
    got = {(h, n): (r, f) for h, sq, r, t, n, f in rows}
    assert got[("Argentina", "Ursula Basset")] == ("head", None)
    assert got[("Argentina", "Francisco Tropepi")][0] == "alternate"
    assert got[("Argentina", "Fabián Oddone")][0] == "alternate"
    assert got[("Antigua and Barbuda", "Walton Webson")][0] == "representative"
    assert got[("Antigua and Barbuda", "Jamie Saunders")][0] == "adviser"
    assert got[("Bahrain", "Lulwa Saleh Al Awadhi")] == (
        "representative", "Secretary-General of the Supreme Council for Women")
    assert ("Bangladesh", "Mohammad Wahid Hossain") in got
    assert not any(h == "UN Women" for h, *_ in rows)


def test_un_delegates_gains_body():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE un_delegates (session INTEGER NOT NULL, symbol TEXT NOT NULL, heading TEXT NOT NULL,"
                 " mission TEXT, seq INTEGER NOT NULL, role TEXT NOT NULL, title TEXT, name TEXT NOT NULL,"
                 " name_key TEXT, function TEXT, PRIMARY KEY (session, heading, seq))")
    conn.execute("INSERT INTO un_delegates VALUES (65, 'ST/SG/SER.C/L.619', 'CHAD', NULL, 1, 'head', NULL,"
                 " 'A B', 'a b', NULL)")
    db.init_db(conn)
    assert conn.execute("SELECT body, session, name FROM un_delegates").fetchall() == [("ga", 65, "A B")]
    conn.execute("INSERT INTO un_delegates (body, session, symbol, heading, seq, role, name) VALUES"
                 " ('csw', 65, 'E/CN.6/2010/INF/1', 'CHAD', 1, 'delegate', 'C D')")   # same session number, other body


def test_speech_links_to_the_one_delegate_of_that_name():
    from src import un_profiles
    by_sess = {("POLAND", 67): [("ryszard sarkowicz", "Ryszard Sarkowicz"), ("anna nowak", "Anna Nowak"),
                                ("jan nowak", "Jan Nowak")]}
    by_name = {("POLAND", "ryszard sarkowicz"): [{"body": "ga", "session": 67}]}
    people = {}
    pid = un_profiles._delegate_person("POLAND", "Mr. Sarkowicz", "2012-10-15", by_sess, by_name, people)
    assert pid and pid.startswith("dl-") and people[pid]["name"] == "Ryszard Sarkowicz"
    assert people[pid]["ga"] == [{"body": "ga", "session": 67}]
    # Two Nowaks: no link. A speech of the next session: no delegation, no link.
    assert un_profiles._delegate_person("POLAND", "Ms. Nowak", "2012-10-15", by_sess, by_name, people) is None
    assert un_profiles._delegate_person("POLAND", "Mr. Sarkowicz", "2013-10-15", by_sess, by_name, people) is None
    # The same person again: the same page.
    assert un_profiles._delegate_person("POLAND", "Mr. Sarkowicz", "2013-03-01", by_sess, by_name, people) == pid


def test_un_people_save_replaces_an_old_keyed_published_table(tmp_path):
    """18 December 2026: the published store held un_delegates on the old key
    (session, heading, seq); a lane copy keyed it (body, ...) and the save
    refused its rows. un-people now re-creates the table in the job, so the
    stage carries it whole and the save replaces it."""
    import shutil
    from src import store_delta as sd
    old = ("CREATE TABLE un_delegates (session INTEGER NOT NULL, symbol TEXT NOT NULL, heading TEXT NOT NULL,"
           " mission TEXT, seq INTEGER NOT NULL, role TEXT NOT NULL, title TEXT, name TEXT NOT NULL,"
           " name_key TEXT, function TEXT, PRIMARY KEY (session, heading, seq))")
    pub = str(tmp_path / "pub.db")
    c = sqlite3.connect(pub)
    c.execute(old)
    c.commit()
    c.close()
    shutil.copy(pub, str(tmp_path / "mine.db"))
    shutil.copy(pub, str(tmp_path / "theirs.db"))
    mine = sqlite3.connect(str(tmp_path / "mine.db"))
    theirs = sqlite3.connect(str(tmp_path / "theirs.db"))
    sd.begin(mine, base="pub")
    db.rebuild_un_delegates(mine)
    mine.execute("INSERT INTO un_delegates (body, session, symbol, heading, seq, role, name) VALUES"
                 " ('csw', 2025, 'E/CN.6/2025/INF/1', 'Chad', 1, 'delegate', 'A B')")
    mine.commit()
    stage = str(tmp_path / "stage.db")
    sd.export(mine, stage, job="un-people")
    sd.apply(theirs, stage, log=lambda *a: None)
    assert theirs.execute("SELECT body, name FROM un_delegates").fetchall() == [("csw", "A B")]
    assert "body" in [r[1] for r in theirs.execute("PRAGMA table_info(un_delegates)")]


def test_library_file_takes_the_exact_symbols_english_pdf():
    from src import un_delegations as ud
    xml = ('<collection><record><datafield tag="191" ind1=" " ind2=" "><subfield code="a">'
           'E/CN.6/2012/INF/1/Corr.1</subfield></datafield><datafield tag="856"><subfield code="u">'
           'https://digitallibrary.un.org/record/1/files/E_CN.6_2012_INF_1_Corr.1-EN.pdf</subfield>'
           '</datafield></record><record><datafield tag="191" ind1=" " ind2=" "><subfield code="a">'
           'E/CN.6/2012/INF/1</subfield></datafield><datafield tag="856"><subfield code="u">'
           'https://digitallibrary.un.org/record/2/files/E_CN-6_2012_INF_1-AR.pdf</subfield>'
           '<subfield code="u">https://digitallibrary.un.org/record/2/files/E_CN-6_2012_INF_1-EN.pdf'
           '</subfield></datafield></record></collection>')
    asked = []

    class Client:
        def get_bytes(self, url, feed, slug, timeout=None):
            asked.append(url)
            return xml.encode() if "/search" in url else b"%PDF-1.5 list"
    assert ud.library_file(Client(), "E/CN.6/2012/INF/1") == b"%PDF-1.5 list"
    assert asked[-1].endswith("/record/2/files/E_CN-6_2012_INF_1-EN.pdf")
    assert ud.commission_symbols("csw", 2015)[0] == "E/CN.6/2015/INF/14"


def test_seventy_second_session_conference_room_paper():
    text = """List of delegations to the seventy-second session of the General Assembly
I. Member States ............ 4

              I. Member States

                                             ANDORRA

           H.E. Mr. Antoni MARTI, Head of Government

Representatives
          H.E. Mrs. Elisenda Vives Balmana, Ambassador Extraordinary and Plenipotentiary, Permanent
          Representative, Permanent Mission

                                                                                                         7/178
                                               ANGOLA

  Representatives
            Mr. Marcio Burity, Third Secretary, Permanent Mission
"""
    rows = ud.parse(text)
    assert [(r[1], r[3], r[5]) for r in rows] == [
        ("ANDORRA", "head", "Antoni MARTI"), ("ANDORRA", "representative", "Elisenda Vives Balmana"),
        ("ANGOLA", "representative", "Marcio Burity")]
    assert ud.LISTS[72] == "A/72/CRP.1"
