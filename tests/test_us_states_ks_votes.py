"""Kansas roll calls by name from the Legislature's vote pages
(tools/us_states_ks_votes.py, 20 December 2026). No network."""

import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db  # noqa: E402
import us_states  # noqa: E402
import us_states_ks_votes as ks  # noqa: E402

APN = "/b2025_26/vote/?apn=b2025_26/year2/house/legislative_days/day027_20260218/vote_records/0132_SB244.odt"


def list_row(date, chamber, tally, apn=APN, action="Motion to override veto prevailed;"):
    return ('<tr data-href="{0}"><td data-label="Date"><a href="{0}" class="sr-only">View vote</a> {1} </td>'
            '<td data-label="Chamber">{2}</td><td data-label="Measure" class="col-primary">'
            '<a href="/b2025_26/bills/SB244/">SB 244</a></td><td data-label="Action">{3}</td>'
            '<td data-label="Tally"><a href="{0}">{4}</a></td></tr>').format(apn, date, chamber, action, tally)


def member(status, surname, slug, shown, party="R"):
    return ('<li class="vote-member vote-member--{0}"\n data-status="{0}" data-name="{1}"\n data-party="{4}" '
            'data-chamber="house">\n<span class="vote-status-pill vote-status-pill--{0}">{0}</span>\n'
            '<span class="vote-member-name"><a href="/b2025_26/legislators/{2}/">Rep. {3}</a></span>\n'
            '<span class="vote-party-badge vote-party-badge--r">{4}</span>\n</li>').format(
                status, surname, slug, shown, party)


PAGE = "".join([member("yea", "anderson", "rep_anderson_avery_1", "Anderson"),
                member("nay", "faust-goudeau", "rep_faust_goudeau_oletha_1", "Faust-Goudeau", "D"),
                member("absent", "carpenter", "rep_carpenter_will_1", "W. Carpenter")])


def test_list_rows_and_people():
    rows = ks.listing_rows("<table>" + list_row("Feb 18, 2026", "House", "87–37") + "</table>", "SB244")
    assert rows[0]["date"] == "2026-02-18" and rows[0]["chamber"] == "lower"
    assert (rows[0]["yes"], rows[0]["no"]) == (87, 37) and rows[0]["url"].endswith("0132_SB244.odt")
    assert ks.vote_people(PAGE) == [("Avery Anderson", "yes", "anderson"),
                                    ("Oletha Faust-Goudeau", "no", "faust-goudeau"),
                                    ("Will Carpenter", "absent", "carpenter")]
    assert ks.biennium("2025-2026") == "b2025_26"


class Client:
    def __init__(self, listing):
        self.listing, self.asked = listing, []

    def get_text(self, url, feed, slug, **kw):
        self.asked.append(url)
        return self.listing if "/votes/fragment/" in url else PAGE


def _store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    conn.execute("INSERT INTO uss_bills (bill_id, bill_key, state, session, identifier, triage_score) "
                 "VALUES ('ks-kliss:2025-2026/SB244', 'KS/2025-2026/SB244', 'ks', '2025-2026', 'SB 244', 3)")
    for vid, day, yes, no in (("ks-kliss:2025-2026/SB244/a", "2026-02-18", 1, 1),
                              ("ks-kliss:2025-2026/SB244/b", "2026-02-19", 5, 5)):
        conn.execute("INSERT INTO uss_votes (vote_id, bill_id, state, session, date, chamber, yes, no, other, "
                     "positions, positions_ok) VALUES (?, 'ks-kliss:2025-2026/SB244', 'ks', '2025-2026', ?, "
                     "'lower', ?, ?, 1, 0, 0)", (vid, day, yes, no))
    for pid, given, fam in (("p1", "Avery", "Anderson"), ("p2", "Oletha", "Faust-Goudeau"),
                            ("p3", "Will", "Carpenter"), ("p4", "Nancy", "Carpenter")):
        conn.execute("INSERT INTO uss_people (person_id, state, name, chamber, given_name, family_name) "
                     "VALUES (?, 'ks', ?, 'lower', ?, ?)", (pid, given + " " + fam, given, fam))
    return conn


def test_a_vote_takes_names_only_from_its_one_listed_match():
    conn = _store()
    listing = "<table>" + list_row("Feb 18, 2026", "House", "1–1") + list_row("Feb 18, 2026", "Senate", "1–1") + "</table>"
    stats = ks.run(conn, Client(listing), log=lambda *a: None)
    assert (stats["matched"], stats["stored"], stats["gaps"]) == (1, 1, 1)   # b has no listed match
    got = conn.execute("SELECT positions, positions_ok, url FROM uss_votes WHERE vote_id LIKE '%/a'").fetchone()
    assert got[0] == 3 and got[1] == 1 and got[2].endswith("0132_SB244.odt")
    people = conn.execute("SELECT voter_name, person_id, option FROM uss_vote_people ORDER BY seq").fetchall()
    # Anderson and Faust-Goudeau by unique surname; Carpenter (two in the House) by exact full name.
    assert people == [("Avery Anderson", "p1", "yes"), ("Oletha Faust-Goudeau", "p2", "no"),
                      ("Will Carpenter", "p3", "absent")]
    kinds = dict(conn.execute("SELECT person_id, kind FROM uss_vote_links"))
    assert kinds == {"p1": "ks-vote-page:surname", "p2": "ks-vote-page:surname"}


def test_a_totals_only_reread_keeps_the_names():
    conn = _store()
    ks.run(conn, Client("<table>" + list_row("Feb 18, 2026", "House", "1–1") + "</table>"), log=lambda *a: None)
    b = {"id": "ks-kliss:2025-2026/SB244", "state": "ks", "session": "2025-2026"}
    v = {"id": "ks-kliss:2025-2026/SB244/a", "date": "2026-02-18", "motion": "Final Action", "motion_classification": [],
         "result": "pass", "chamber": "lower", "counts": {"yes": 1, "no": 1}, "url": None, "people": []}
    us_states.store_vote(conn, b, v, "2026-12-21")
    got = conn.execute("SELECT positions, positions_ok FROM uss_votes WHERE vote_id LIKE '%/a'").fetchone()
    assert tuple(got) == (3, 1)
    assert conn.execute("SELECT COUNT(*) FROM uss_vote_people").fetchone()[0] == 3
