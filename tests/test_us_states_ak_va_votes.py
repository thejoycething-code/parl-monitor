"""Alaska and Virginia roll calls named from the Journal and LIS (tools/us_states_ak_votes.py,
tools/us_states_va_votes.py). No network."""

import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db  # noqa: E402
import us_states_ak_votes as ak  # noqa: E402
import us_states_va_votes as va  # noqa: E402

JOURNAL = """<pre>
Page 0445
CSHB 76(FIN)
Second Reading
Amendment No. 10

YEAS:  2   NAYS:  1   EXCUSED:  1   ABSENT:  0

Yeas:  Cronk, Eastman

Nays:  Claman

Excused:  Tuck

The question being:  "Shall Amendment No. 11 be adopted?"
CSHB 76(FIN)
Second Reading
Amendment No. 11

YEAS:  2   NAYS:  1   EXCUSED:  1   ABSENT:  0

Yeas:  Cronk,

2021-03-25                     House Journal
Page 0446

Johnson

Nays:  Claman

Excused:  Tuck

Amendment No. 11 was adopted.
</pre>"""


def test_alaska_roll_call_is_picked_by_amendment_and_read_across_a_page():
    calls = ak.roll_calls(ak.journal_text(JOURNAL))
    assert [c["tally"] for c in calls] == [(2, 1, 1, 0), (2, 1, 1, 0)]
    vote = {"yes": 2, "no": 1, "other": 1, "motion": "(H) AM NO 11 ADOPTED Y2 N1 E1 #"}
    call = ak.pick(calls, vote, 445)
    assert call["lists"] == {"yes": ["Cronk", "Johnson"], "no": ["Claman"], "excused": ["Tuck"]}
    assert ak.people(call) == [("Cronk", "yes"), ("Johnson", "yes"), ("Claman", "no"), ("Tuck", "excused")]
    assert ak.pick(calls, dict(vote, motion="(H) PASSED Y2 N1 E1"), None) is None      # two alike: not guessed


def test_alaska_run_links_names_open_states_already_linked():
    conn = db.init_db(sqlite3.connect(":memory:"))
    conn.execute("INSERT INTO uss_bills (bill_id, bill_key, state, session, identifier, title, triage_score) "
                 "VALUES ('b', 'AK/32/HB76', 'ak', '32', 'HB 76', 'T', 3)")
    conn.execute("INSERT INTO uss_votes (vote_id, bill_id, state, session, date, motion, chamber, yes, no, other, url, "
                 "positions, positions_ok) VALUES ('v', 'b', 'ak', '32', '2021-03-25', "
                 "'(H) AM NO 11 ADOPTED Y2 N1 E1 #', 'lower', 2, 1, 1, "
                 "'https://www.akleg.gov/basis/Journal/Pages/32?Chamber=H&Bill=HB76&Page=00445#AM11', 0, 0)")
    conn.execute("INSERT INTO uss_votes (vote_id, bill_id, state, session, chamber, yes, no, other, positions, "
                 "positions_ok) VALUES ('w', 'b', 'ak', '32', 'lower', 1, 0, 0, 1, 1)")
    conn.execute("INSERT INTO uss_vote_people (vote_id, seq, voter_name, person_id, option) "
                 "VALUES ('w', 0, 'Claman', 'ocd-person/claman', 'yes')")

    class Client:
        def get_text(self, url, feed, slug):
            assert "#" not in url
            return JOURNAL

    stats = ak.run(conn, Client(), log=lambda *a: None)
    assert stats["stored"] == 1 and stats["gaps"] == 0
    assert conn.execute("SELECT positions, positions_ok FROM uss_votes WHERE vote_id='v'").fetchone() == (4, 1)
    assert conn.execute("SELECT person_id FROM uss_vote_people WHERE vote_id='v' AND voter_name='Claman'"
                        ).fetchone() == ("ocd-person/claman",)


VA_PAGE = ("<p>01/22/18 House: Subcommittee recommends laying on the table (4-Y 2-N)</p>"
           "<p>YEAS--Habeeb, Bell, Robert B., Campbell, J.L., Miyares--4.</p><p>NAYS--Toscano, Bourne--2.</p>"
           "<p>ABSTENTIONS--0.</p><p>RULE 36--0.</p><p>NOT VOTING--Leftwich--1.</p>")


def test_virginia_lists_keep_lis_names_that_carry_initials():
    assert va.split_names("Bell, Robert B., Bell, Richard P., Ward") == ["Bell, Robert B.", "Bell, Richard P.",
                                                                          "Ward"]
    assert va.page_url("http://lis.virginia.gov/cgi-bin/legp604.exe?181+vot+H0802V0031+HB1218") == \
        "https://legacylis.virginia.gov/cgi-bin/legp604.exe?181+vot+H0802V0031+HB1218"
    rows = va.rows_for(va.page_text(VA_PAGE), {"yes": 4, "no": 2}, set())
    assert rows[:2] == [("Habeeb", "yes"), ("Bell, Robert B.", "yes")] and ("Leftwich", "not voting") in rows
    assert len(rows) == 7
    assert va.rows_for(va.page_text(VA_PAGE), {"yes": 5, "no": 2}, set()) is None
