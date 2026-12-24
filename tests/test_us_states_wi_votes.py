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
    assert names_["yes"] == ["Tusler", "Donovan", "Gustafson"]
    assert names_["no"] == ["Hysell"]
    n, c = wi.lists(wi.entries(SENATE)["141803"])
    assert n["yes"] == ["Habush Sinykin", "Kapenga", "L. Johnson"]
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
    assert calls == [15, 15, 10] and wi.BATCH == us_relay.MOST


def test_the_host_is_one_the_relay_reads():
    assert "docs.legis.wisconsin.gov" in us_relay.hosts()
    assert us_relay.allowed("https://docs.legis.wisconsin.gov/document/journals/2025/hist218613")
