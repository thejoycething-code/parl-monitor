"""Wisconsin roll calls named from the Legislature's journals (tools/us_states_wi_votes.py). No network."""

import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, us_relay  # noqa: E402
import us_states_wi_votes as wi  # noqa: E402


def entry(hist, motion, *lines):
    """One journal entry as docs.legis.wisconsin.gov marks it up (24 December 2026)."""
    out = ('<div class="qs_Normal____" data-path="/2025/related/journals/assembly/20260115/_120" '
           'data-cites=\'["hist{0}"]\'><a class="reference" href="/document/journals/2025/hist{0}">hist{0}</a>'
           '<span class="qsrun" style="font-family: Times New Roman">{1}</span></div>').format(hist, motion)
    for line in lines:
        out += ('<div class="qs_Normal____" style="text-align: justify"><span class="qsrun">{0}</span>'
                '</div>').format(line)
    return out


PAGE = ("<html><head><title>Wisconsin Legislature: hist218613</title><script>var hist999 = 1;</script></head>"
        "<body><nav>Menu &raquo; 2025 &raquo; Journals</nav>"
        + entry("218610", "Assembly Amendment 1 adoption:",
                "Ayes: 5 - Representatives Tusler, B. Jacobson, Donovan, Gustafson, and Sortwell.",
                "Noes: 3 - Representatives Ortiz-Velez, Hysell, and Spaude.")
        + entry("218613", "Passage:",
                "Ayes: 5 - Representatives Tusler, B. Jacobson, Donovan, Gustafson, and Sortwell.",
                "Noes: 3 - Representatives Ortiz-Velez, Hysell, and Spaude.")
        + entry("218614", "To committee on Rules.")
        + entry("218619", "Passage as amended:",
                "Ayes: 8 - Representatives Tusler, B. Jacobson, Donovan, Gustafson, Ortiz-Velez, Hysell, "
                "Sortwell, and Spaude.", "Noes: 0.")
        + entry("218700", "Passage:",
                "Ayes: 4 - Representatives Tusler, Donovan and Gustafson.",
                "Noes: 1 - Representative Hysell.")
        + "<p>AMANDA NEDWESKI Chairperson Committee on Judiciary</p></body></html>")

SENATE = ("<html><body>"
          + entry("141803", "Passage:", "Ayes: 3 - Senators Habush Sinykin, Kapenga and L. Johnson.",
                  "Noes: 1 - Senator O'Connor.", "Absent or not voting: 1 - Senator Feyen.")
          + "</body></html>")

HIST = "https://docs.legis.wisconsin.gov/document/journals/2025/hist{0}"


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    for pid, name, fam, chamber in (("p-tusler", "Ron Tusler", "Tusler", "lower"),
                                    ("p-bj", "Barbara Jacobson", "Jacobson", "lower"),
                                    ("p-jj", "Jenna Jacobson", "Jacobson", "lower"),
                                    ("p-hysell", "Francesca Hong Hysell", "Hysell", "lower"),
                                    ("p-oc", "Rob O'Connor", "O'Connor", "upper")):
        conn.execute("INSERT INTO uss_people (person_id, state, name, chamber, family_name) VALUES (?,?,?,?,?)",
                     (pid, "wi", name, chamber, fam))
    # An earlier vote Open States named: "JACOBSON, B" is Barbara in 2025's Assembly.
    conn.execute("INSERT INTO uss_votes (vote_id, bill_id, state, session, date, chamber, yes, no, other, "
                 "positions, positions_ok) VALUES ('v-old','b0','wi','2025','2025-03-01','lower',1,0,0,1,1)")
    conn.execute("INSERT INTO uss_vote_people (vote_id, seq, voter_name, person_id, option) "
                 "VALUES ('v-old', 0, 'JACOBSON, B', 'p-bj', 'yes')")
    for vid, date, chamber, yes, no, other, url in (
            ("v-pass", "2026-01-15", "lower", 5, 3, 0, HIST.format("218613")),
            ("v-zero", "2026-01-15", "lower", 8, 0, 0, HIST.format("218619")),
            ("v-short", "2026-01-15", "lower", 4, 1, 0, HIST.format("218700")),     # three names for 4 ayes
            ("v-wrong", "2026-01-15", "lower", 6, 2, 0, HIST.format("218610")),     # tally differs
            ("v-sen", "2021-10-05", "upper", 3, 1, 1,
             "http://docs.legis.wisconsin.gov/document/journals/2021/hist141803"),
            ("v-amend", "2025-07-02", "upper", 15, 18, 0,
             "https://docs.legis.wisconsin.gov/document/amends/2025/REG/SB45-SSA2-SA22")):
        conn.execute("INSERT INTO uss_votes (vote_id, bill_id, state, session, date, chamber, yes, no, other, url) "
                     "VALUES (?,?,?,?,?,?,?,?,?,?)",
                     (vid, "b1", "wi", "2025" if chamber == "lower" else "2021", date, chamber, yes, no, other, url))
    conn.commit()
    return conn


def names(conn, vid):
    return conn.execute("SELECT voter_name, option, person_id FROM uss_vote_people WHERE vote_id = ? ORDER BY seq",
                        (vid,)).fetchall()


def test_entries_split_at_each_hist_link_and_ignore_scripts():
    got = wi.entries(PAGE)
    assert set(got) == {"218610", "218613", "218614", "218619", "218700"}
    assert got["218613"].startswith("Passage: Ayes: 5 - Representatives Tusler")
    assert "Spaude" in got["218613"] and "Rules" not in got["218613"]


def test_lists_keep_initials_and_stop_at_the_full_stop():
    names_, counts = wi.lists(wi.entries(PAGE)["218700"] + " AMANDA NEDWESKI Chairperson")
    assert counts == {"yes": 4, "no": 1}
    assert [x[0] for x in names_["yes"]] == ["Tusler", "Donovan", "Gustafson"]
    assert names_["no"] == [("Hysell", "lower")]
    n, c = wi.lists(wi.entries(SENATE)["141803"])
    assert [x[0] for x in n["yes"]] == ["Habush Sinykin", "Kapenga", "L. Johnson"]
    assert c == {"yes": 3, "no": 1, "not voting": 1}


def test_labels_match_open_states_wisconsin_names():
    assert wi.label("B. Jacobson") == "JACOBSON, B"
    assert wi.label("O'Connor") == "O'CONNOR"
    assert wi.label("Habush Sinykin") == "HABUSH SINYKIN"


def test_hist_links_are_read_over_https_and_others_are_not():
    assert wi.hist_url("http://docs.legis.wisconsin.gov/document/journals/2021/hist141803") == (
        "https://docs.legis.wisconsin.gov/document/journals/2021/hist141803", "141803")
    assert wi.hist_url("https://docs.legis.wisconsin.gov/document/amends/2025/REG/SB45-SSA2-SA22") == (None, None)


def test_one_page_a_day_and_chamber():
    conn = store()
    seeds, readable, other = wi.plan(list(wi.held(conn)))
    assert len(seeds) == 2                 # 2026-01-15 lower, 2021-10-05 upper
    assert len(readable) == 5 and [v["vote_id"] for v in other] == ["v-amend"]


def test_run_names_the_votes_whose_lists_give_the_tally():
    conn = store()
    asked = []

    def fetch(urls):
        asked.append(list(urls))
        return {u: (SENATE if "2021" in u else PAGE) for u in urls}

    stats = wi.run(conn, fetch=fetch, log=lambda *a: None)
    assert len(asked) == 1 and len(asked[0]) == 2
    assert stats["matched"] == 3 and stats["stored"] == 3
    assert stats["gaps"] == 3              # short list, wrong tally, the amendment link
    got = names(conn, "v-pass")
    assert [r[:2] for r in got][:2] == [("TUSLER", "yes"), ("JACOBSON, B", "yes")]
    assert got[1][2] == "p-bj"             # the same printed name in the same session and chamber
    assert got[0][2] == "p-tusler"         # the chamber's one Tusler
    assert ("HYSELL", "no", "p-hysell") in got
    assert conn.execute("SELECT positions, positions_ok FROM uss_votes WHERE vote_id='v-pass'").fetchone() == (8, 1)
    assert len(names(conn, "v-zero")) == 8
    sen = names(conn, "v-sen")
    assert ("O'CONNOR", "no", "p-oc") in sen and ("FEYEN", "not voting", None) in sen
    assert ("JOHNSON, L", "yes", None) in sen
    for vid in ("v-short", "v-wrong", "v-amend"):
        assert names(conn, vid) == []
        assert conn.execute("SELECT COALESCE(positions, 0) FROM uss_votes WHERE vote_id=?", (vid,)).fetchone() == (0,)


def test_dry_run_and_a_failed_batch_store_nothing():
    conn = store()
    stats = wi.run(conn, fetch=lambda urls: {u: PAGE for u in urls}, dry_run=True, log=lambda *a: None)
    assert stats["matched"] == 2 and stats["stored"] == 0
    assert names(conn, "v-pass") == []

    def refuse(urls):
        raise OSError("through GitHub: timed out")
    stats = wi.run(conn, fetch=refuse, log=lambda *a: None)
    assert stats["stored"] == 0 and stats["gaps"] == 6


def test_batches_stay_within_one_relay_run():
    calls = []
    wi.read_pages(["https://docs.legis.wisconsin.gov/document/journals/2025/hist%d" % i for i in range(40)],
                  lambda urls: calls.append(len(urls)) or {}, log=lambda *a: None)
    assert calls == [wi.BATCH] * (40 // wi.BATCH) + ([40 % wi.BATCH] if 40 % wi.BATCH else [])
    assert 1 <= wi.BATCH <= us_relay.MOST


def test_the_host_is_one_the_relay_reads():
    assert "docs.legis.wisconsin.gov" in us_relay.hosts()
    assert us_relay.allowed("https://docs.legis.wisconsin.gov/document/journals/2025/hist218613")


SHARED = ("<html><body>"
          + entry("224689", "Assembly Bill 674") + entry("225039", "Assembly Bill 737",
                                                        "Ay<b>es</b>: 3 - Sen<i>ators</i> LeMahieu, Felzkowski and Feyen.",
                                                        "Noes: 2 \u2013 Senators Hesselbein and Smith.",
                                                        "Placed the following on the Senate Calendar.")
          + entry("224700", "Senate Bill 5 Relating to: something else.") + "</body></html>")

FLOOR_PAGE = ("<html><body>" + entry(
    "148499", "The question was: Shall Senate Bill 75 be withdrawn? The ayes and noes were demanded and the vote "
    "was: ayes, 2; noes, 1; absent or not voting, 0; as follows:",
    "Ayes - Senators Agard and L. Taylor - 2.", "Noes - Senator Kapenga - 1.",
    "Absent or not voting \u2013 None - 0 .", "Refused to withdraw.") + "</body></html>")

JOINT = ("<html><body>" + entry(
    "207114", "Passage as amended:",
    "Ayes: 3 - Senator Marklein and Representative Born; Senators Testin.",
    "Noes: 1 - Representatives Hysell.") + "</body></html>")


def test_bills_listed_before_a_shared_vote_take_its_lists():
    got = wi.entries(SHARED)
    rows = wi.rows_for(got["224689"], {"yes": 3, "no": 2})
    assert [r[:2] for r in rows] == [("LEMAHIEU", "yes"), ("FELZKOWSKI", "yes"), ("FEYEN", "yes"),
                                     ("HESSELBEIN", "no"), ("SMITH", "no")]
    assert wi.rows_for(got["225039"], {"yes": 3, "no": 2}) == rows
    assert "Ayes" not in got["224700"]      # an entry with a title of its own takes nothing


def test_the_floor_form_is_read():
    rows = wi.rows_for(wi.entries(FLOOR_PAGE)["148499"], {"yes": 2, "no": 1})
    assert [r[:2] for r in rows] == [("AGARD", "yes"), ("TAYLOR, L", "yes"), ("KAPENGA", "no")]


def test_a_joint_committee_names_each_member_in_their_own_chamber():
    rows = wi.rows_for(wi.entries(JOINT)["207114"], {"yes": 3, "no": 1})
    assert rows == [("MARKLEIN", "yes", "upper"), ("BORN", "yes", "lower"), ("TESTIN", "yes", "upper"),
                    ("HYSELL", "no", "lower")]
    conn = store()
    vote = {"session": "2025", "chamber": "upper"}
    assert wi.person_for(wi.people_index(conn), vote, "HYSELL", "lower") == "p-hysell"
    assert wi.person_for(wi.people_index(conn), vote, "HYSELL") is None


HISTORY = ("<table class='history'><tr><th>Date / House</th></tr>"
           '<tr class="historyRow"><td class="date">7/2/2025 <abbr class="house" title="Assembly">Asm.</abbr></td>'
           '<td class="entry"><a href="/document/amends/2025/REG/AB50-ASA2-AA24">Assembly Amendment 24</a> to Assembly '
           'Substitute Amendment 2 laid on table, <a href="/document/votes/2025/av0083">Ayes 2, Noes 1</a></td>'
           '<td class="journal"><a href="https://docs.legis.wisconsin.gov/document/journals/2025/hist207246">212</a>'
           '</td></tr>'
           '<tr class="historyRow"><td class="date">7/2/2025 <abbr class="house" title="Assembly">Asm.</abbr></td>'
           '<td class="entry">Assembly Amendment 2 to Assembly Substitute Amendment 2 laid on table, Ayes 2, Noes 1'
           '</td><td class="journal"><a href="/document/journals/2025/hist207250">213</a></td></tr></table>')

FLOOR_DAY = ("<html><body>" + entry(
    "207246", "Representative Green moved that Assembly Amendment 24 be laid on the table. The roll was taken. "
    "The result follows:", "Ayes - Representatives Tusler and B. Jacobson - 2.", "Noes - Representative Hysell - 1.",
    "Absent or not voting - None - 0.") + "</body></html>")
PART = ("<html><body>" + entry(
    "207250", "The roll was taken. The result follows:", "Ayes - Representatives Tusler and Hysell - 2.",
    "Noes - Representative B. Jacobson - 1.") + "</body></html>")


def test_history_rows_link_each_action_to_its_entry():
    rows = wi.history_rows(HISTORY)
    assert rows[0][:2] == ("2025-07-02", "lower") and rows[0][3] == "207246"
    vote = {"date": "2025-07-02", "chamber": "lower",
            "motion": "Assembly Amendment 24 to Assembly Substitute Amendment 2 laid on table, Ayes 2, Noes 1"}
    assert wi.entry_for(vote, rows) == "207246"
    assert wi.entry_for(dict(vote, date="2025-07-03"), rows) is None
    assert wi.entry_for(dict(vote, motion="Assembly Amendment 2"), rows) is None     # a prefix of no whole action
    assert wi.bill_page({"session": "2017 Regular Session", "bill": "SJR 117"}) == (
        "https://docs.legis.wisconsin.gov/2017/proposals/sjr117")


def test_amendment_linked_votes_are_read_through_their_bill_history():
    conn = store()
    conn.execute("INSERT INTO uss_bills (bill_id, bill_key, state, session, identifier) VALUES ('b50','WI/2025/AB50','wi','2025','AB 50')")
    for vid, n, url in (("v-a24", 24, "AB50-ASA2-AA24"), ("v-a2", 2, "AB50-ASA2-AA2")):
        conn.execute("INSERT INTO uss_votes (vote_id, bill_id, state, session, date, chamber, motion, yes, no, other, "
                     "url) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                     (vid, "b50", "wi", "2025", "2025-07-02", "lower",
                      "Assembly Amendment %d to Assembly Substitute Amendment 2 laid on table, Ayes 2, Noes 1" % n,
                      2, 1, 0, "https://docs.legis.wisconsin.gov/document/amends/2025/REG/" + url))
    conn.commit()
    asked = []

    def fetch(urls):
        asked.append(list(urls))
        out = {}
        for u in urls:
            if u.endswith("/proposals/ab50"):
                out[u] = HISTORY
            elif u.endswith("hist207250"):
                out[u] = PART            # the long day's other part
            else:
                out[u] = SENATE if "2021" in u else (FLOOR_DAY if "2072" in u else PAGE)
        return out

    stats = wi.run(conn, fetch=fetch, log=lambda *a: None)
    assert any(u.endswith("/proposals/ab50") for u in asked[0])
    assert [r[:2] for r in names(conn, "v-a24")] == [("TUSLER", "yes"), ("JACOBSON, B", "yes"), ("HYSELL", "no")]
    assert [r[:2] for r in names(conn, "v-a2")] == [("TUSLER", "yes"), ("HYSELL", "yes"), ("JACOBSON, B", "no")]
    # One of the two is the day's seed; the other part is asked for by its own link, in a round of its own.
    later = [u for call in asked[2:] for u in call]
    assert len(later) == 1 and later[0].rsplit("hist", 1)[1] in ("207246", "207250")
    assert stats["stored"] == 5


def test_reading_stops_at_the_budget_and_stores_what_it_read(monkeypatch):
    monkeypatch.setattr(wi, "BATCH", 1)          # one page a run, so the fixture's pages take several
    conn = store()
    ticks = iter([0, 0, 10, 10, 10, 10])
    asked = []

    def fetch(urls):
        asked.append(list(urls))
        return {u: SENATE if "2021" in u else PAGE for u in urls}

    held = len(list(wi.held(conn)))
    stats = wi.run(conn, fetch=fetch, log=lambda *a: None, budget_s=5, clock=lambda: next(ticks, 99))
    assert len(asked) == 1                       # the first batch, then the budget was spent
    assert stats["stored"] >= 1 and stats["held"] == held
