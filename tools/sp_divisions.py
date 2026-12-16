"""Holyrood divisions and per-MSP votes -> sp_divisions / sp_votes.

    python3 tools/sp_divisions.py                 # years 2024..today
    python3 tools/sp_divisions.py --year 2026     # one year

Two vote classes exist and BOTH are harvested. votesmotion carries motion
decisions with per-MSP votes; bill AMENDMENT divisions live only in the
Official Report -- in 2026 that second class was 530 of 672 division results,
including all 215 of the Assisted Dying Stage 3 amendment fight. Their rolls
are the names the OR prints before each result (13 Dec 2026; the earlier
reading that the OR held aggregates only was wrong): matched to sp_members by
"Surname, Forename" (seat breaks a tie), stored in sp_votes, with
sp_divisions.roll_status saying how well the roll fitted the printed count.
OR rows citing a motion reference are skipped as duplicates of votesmotion.

Same rules as every sp_/ni_ tool: its own tables, never items/mp_events, so
nothing here can reach the Slack digest; every failed source is a printed gap.

Classification is an exact-key join, not text matching: a division's reference
('S7M-00469.5') is itself a motion row in the dump, whose full text sp_pull.py
already stored. The division inherits areas from that row's own wording. A
division whose reference is NOT in sp_items (a pre-2024 motion, or sp_pull not
yet run for the period) is stored unclassified and COUNTED, never guessed.
"""

from __future__ import annotations

import datetime
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db
from src.http import FetchError, HttpClient
from src.ingest import holyrood

FIRST_YEAR = 2024   # matches sp_pull.MOTIONS_SINCE


# The OR prints party abbreviations; votesmotion stamps full names.
PARTIES = {"SNP": "Scottish National Party", "Lab": "Scottish Labour",
           "Con": "Scottish Conservative and Unionist Party",
           "LD": "Scottish Liberal Democrats", "Green": "Scottish Green Party",
           "Ind": "Independent", "Reform": "Reform UK", "Alba": "Alba Party",
           "SSP": "Scottish Socialist Party", "Sol": "Solidarity",
           "SSCUP": "Scottish Senior Citizens Unity Party"}


_TITLES = {"dr", "mr", "mrs", "ms", "miss", "sir", "lord", "lady", "dame",
           "professor", "prof", "rev", "reverend", "the", "rt", "hon"}


def _norm_name(text):
    import unicodedata
    t = unicodedata.normalize("NFKD", text or "")
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = t.replace("\u2019", "'").replace("\u2018", "'").lower()
    words = t.replace(",", " , ").replace(".", " ").split()
    # sp_members carries honorifics ("Allan, Dr Alasdair"); the OR does not.
    return " ".join(w for w in words if w not in _TITLES)


def _short(key):
    """'surname , forename middle' -> 'surname , forename' (first name only)."""
    head, _sep, tail = key.partition(" , ")
    return "{0} , {1}".format(head, (tail.split() or [""])[0])


def member_index(conn):
    """'surname , forename' -> [(person_id, constituency)] from sp_members,
    with each member also under surname + first forename and under surname
    alone (fallbacks for the OR's other forms of a name)."""
    index, short, surname, first = {}, {}, {}, {}
    for r in conn.execute("SELECT person_id, name, constituency FROM sp_members"):
        key = _norm_name(r[1])
        index.setdefault(key, []).append((str(r[0]), r[2] or ""))
        short.setdefault(_short(key), []).append((str(r[0]), r[2] or ""))
        surname.setdefault(key.partition(" , ")[0], []).append((str(r[0]), r[2] or ""))
        first.setdefault(_short(key).partition(" , ")[2], []).append((str(r[0]), r[2] or ""))
    return {"full": index, "short": short, "surname": surname, "first": first}


def resolve_msp(index, n):
    """A printed name -> person_id, or None when absent or ambiguous. Two
    members of one name are told apart by the printed seat."""
    key = _norm_name(n.name)
    seat = _norm_name(n.seat)
    for hits in (index["full"].get(key) or [], index["short"].get(_short(key)) or []):
        if len(hits) == 1:
            return hits[0][0]
        same = [pid for pid, c in hits if _norm_name(c) == seat]
        if len(same) == 1:
            return same[0]
        if hits:
            return None          # ambiguous: never guess between members
    # Last: the surname with the printed seat, when exactly one member of
    # that surname sat for it ('Smith, Elizabeth (Mid Scotland and Fife)'
    # is sp_members' 'Smith, Liz').
    same = [pid for pid, c in index["surname"].get(key.partition(" , ")[0]) or []
            if c and _norm_name(c) == seat]
    if len(same) == 1:
        return same[0]
    if same:
        return None
    # A member printed under a former surname ('Don, Natalie' is sp_members'
    # 'Don-Innes, Natalie'; 'Denham, Ash' is 'Regan, Ash'): the forename
    # with the printed seat, when exactly one member of that forename sat
    # for it.
    same = [pid for pid, c in index.get("first", {}).get(
                _short(key).partition(" , ")[2]) or []
            if c and seat and _norm_name(c) == seat]
    return same[0] if len(same) == 1 else None


def supersede_stale(conn, year, seen_keys):
    """OR divisions of `year` no longer in the Report, each with a twin this
    run did read (same day, counts and amendment): the Report was re-edited
    and its contributions renumbered, so the old key is a second copy of
    the same division (16 December 2026: 118 of March 2026, 97 on our
    ground, none with a vote). Marked 'superseded' and taken off our
    ground; never deleted. Returns how many were marked."""
    marked = 0
    for key, dated, vf, va, amd in conn.execute(
            "SELECT key, dated, vote_for, vote_against, COALESCE(amendment_no, '') FROM sp_divisions "
            "WHERE source='official-report' AND substr(dated, 1, 4)=? "
            "AND COALESCE(roll_status, '') != 'superseded'", (str(year),)).fetchall():
        if key in seen_keys:
            continue
        if conn.execute("SELECT 1 FROM sp_votes WHERE division_key=? LIMIT 1", (key,)).fetchone():
            continue                # holds votes: left as it is
        twins = [k for (k,) in conn.execute(
            "SELECT key FROM sp_divisions WHERE source='official-report' AND key != ? AND dated=? "
            "AND vote_for=? AND vote_against=? AND COALESCE(amendment_no, '')=?",
            (key, dated, vf, va, amd)) if k in seen_keys]
        if not twins:
            continue
        conn.execute("UPDATE sp_divisions SET roll_status='superseded', areas='[]' WHERE key=?", (key,))
        marked += 1
    return marked


def main():
    years = list(range(FIRST_YEAR, datetime.date.today().year + 1))
    if "--year" in sys.argv:
        years = [int(sys.argv[sys.argv.index("--year") + 1])]
    now = datetime.datetime.now().isoformat(timespec="seconds")
    conn = db.init_db(db.connect(os.path.join(ROOT, "data", "parl-monitor.db")))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))

    # The join table: reference -> (item id, areas, terms, tier).
    by_ref = {r["reference"]: r for r in conn.execute(
        "SELECT id, reference, areas, matched_terms, tier FROM sp_items "
        "WHERE kind='motion' AND reference IS NOT NULL")}

    stored = voted = unlinked = gaps = 0
    for year in years:
        try:
            divisions = holyrood.fetch_votes(client, year)
        except FetchError as exc:
            conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                         (datetime.date.today().isoformat(), "sp-votes",
                          "year {0}: {1}".format(year, exc.cause)))
            conn.commit()
            print("  [gap] votes {0}: {1}".format(year, exc.cause))
            gaps += 1
            continue
        for d in divisions:
            item = by_ref.get(d.reference)
            if item is None:
                unlinked += 1
            conn.execute(
                "INSERT INTO sp_divisions (key, reference, title, dated, "
                "session, vote_for, vote_against, result, source, item_id, "
                "areas, matched_terms, tier, first_seen, last_seen) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
                "ON CONFLICT(key) DO UPDATE SET vote_for=excluded.vote_for, "
                "vote_against=excluded.vote_against, result=excluded.result, "
                "item_id=excluded.item_id, areas=excluded.areas, "
                "matched_terms=excluded.matched_terms, tier=excluded.tier, "
                "last_seen=excluded.last_seen",
                (d.key, d.reference, d.title, d.date, d.session,
                 d.vote_for, d.vote_against, d.result, "votesmotion",
                 item["id"] if item else None,
                 item["areas"] if item else None,
                 item["matched_terms"] if item else None,
                 item["tier"] if item else None, now, now))
            for v in d.votes:
                conn.execute(
                    "INSERT OR REPLACE INTO sp_votes (division_key, person_id, "
                    "vote, party, shares_party) VALUES (?,?,?,?,?)",
                    (d.key, v.person_id, v.vote, v.party, v.shares_party))
                # The vote row carries ConstituencyRegion; sp_members has no
                # other source for it. Latest vote wins, which is right: a
                # member's seat is whatever they last sat for.
                if v.constituency:
                    conn.execute(
                        "UPDATE sp_members SET constituency=? WHERE person_id=?",
                        (v.constituency, v.person_id))
                voted += 1
            stored += 1
        conn.commit()
        print("{0}: {1} division(s) so far.".format(year, stored))

    # Second class: bill amendment divisions from the Official Report.
    from src import filter as filt
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    import json as _json
    or_stored = or_ours = sp_stored = 0
    roll_counts = {}
    or_voted = 0
    superseded = 0
    index = member_index(conn)
    # votesmotion divisions by (date, for, against): an OR result with no
    # motion reference in its own line (the 2010-era layout) can still be a
    # motion vote votesmotion already holds by name; its roll is not stored
    # twice.
    vm = {(r[0], r[1], r[2]) for r in conn.execute(
        "SELECT dated, vote_for, vote_against FROM sp_divisions "
        "WHERE source='votesmotion'")}
    for year in years:
        try:
            payload = holyrood.fetch_or_payload(client, year)
            ordivs = holyrood.parse_or_divisions(payload)
        except FetchError as exc:
            conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                         (datetime.date.today().isoformat(), "sp-or-divisions",
                          "year {0}: {1}".format(year, exc.cause)))
            conn.commit()
            print("  [gap] OR divisions {0}: {1}".format(year, exc.cause))
            gaps += 1
            continue
        seen_keys = {d.key for d in ordivs}
        for d in ordivs:
            if d.motion_ref:
                continue        # duplicate of a votesmotion division
            res = filt.filter_item(tax, wl, d.heading or "")
            areas = res.issue_areas or []
            if areas:
                or_ours += 1
            title = d.heading
            if d.amendment_no:
                title = "{0} -- amendment {1} {2}".format(
                    d.heading, d.amendment_no, d.outcome or "?")
            conn.execute(
                "INSERT INTO sp_divisions (key, reference, title, dated, "
                "session, vote_for, vote_against, result, abstentions, "
                "amendment_no, source, areas, matched_terms, tier, "
                "first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
                "ON CONFLICT(key) DO UPDATE SET vote_for=excluded.vote_for, "
                "vote_against=excluded.vote_against, "
                "abstentions=excluded.abstentions, title=excluded.title, "
                "areas=excluded.areas, matched_terms=excluded.matched_terms, "
                "tier=excluded.tier, last_seen=excluded.last_seen",
                (d.key, None, title, d.dated, None, d.vote_for,
                 d.vote_against, (d.outcome or ""), d.abstentions,
                 d.amendment_no, "official-report", _json.dumps(areas),
                 _json.dumps(res.matched_terms or []), res.tier, now, now))
            or_stored += 1
            status = d.names_status
            if d.names and (d.dated, d.vote_for, d.vote_against) in vm:
                status = "duplicate"
            conn.execute("UPDATE sp_divisions SET roll_status=? WHERE key=?",
                         (status, d.key))
            roll_counts[status] = roll_counts.get(status, 0) + 1
            if status in ("exact", "yesno", "short"):
                unknown = []
                for vote, names in d.names.items():
                    for n in names:
                        pid = resolve_msp(index, n)
                        if pid is None:
                            unknown.append(n.name)
                            continue
                        conn.execute(
                            "INSERT OR REPLACE INTO sp_votes (division_key, "
                            "person_id, vote, party, shares_party) "
                            "VALUES (?,?,?,?,?)",
                            (d.key, pid, vote, PARTIES.get(n.party, n.party), None))
                        or_voted += 1
                if unknown:
                    conn.execute(
                        "INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                        (datetime.date.today().isoformat(), "sp-or-rolls",
                         "{0} ({1}): {2} name(s) not matched to an MSP: {3}".format(
                             d.key, d.dated, len(unknown), ", ".join(unknown[:5]))))
                if status != "exact":
                    conn.execute(
                        "INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                        (datetime.date.today().isoformat(), "sp-or-rolls",
                         "{0} ({1}): roll {2}, names fewer than the count "
                         "(For {3}, Against {4}, Abstentions {5})".format(
                             d.key, d.dated, status, d.vote_for, d.vote_against,
                             d.abstentions)))
            elif status == "mismatch":
                conn.execute(
                    "INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                    (datetime.date.today().isoformat(), "sp-or-rolls",
                     "{0} ({1}): printed roll does not fit the count; no names "
                     "stored".format(d.key, d.dated)))
        if ordivs:
            superseded += supersede_stale(conn, year, seen_keys)
        # SPEECHES from the same payload: one 65MB fetch serves both. Stored
        # only when a passage matches -- the ledger is engagement evidence
        # (~0.5% of contributions), never direction.
        for sp in holyrood.parse_or_speeches(payload):
            matches = filt.match_passages(tax, wl, sp.text,
                                          title=sp.heading or "")
            if not matches:
                continue
            areas, terms, excerpt = filt.aggregate_passages(matches)
            if not areas:
                continue
            conn.execute(
                "INSERT INTO sp_events (key, person_id, dated, heading, "
                "areas, matched_terms, excerpt, first_seen, last_seen) "
                "VALUES (?,?,?,?,?,?,?,?,?) "
                "ON CONFLICT(key) DO UPDATE SET areas=excluded.areas, "
                "matched_terms=excluded.matched_terms, "
                "excerpt=excluded.excerpt, last_seen=excluded.last_seen",
                (sp.key, sp.person_id, sp.dated, sp.heading,
                 _json.dumps(areas), _json.dumps(terms), excerpt, now, now))
            sp_stored += 1
        conn.commit()
        print("OR {0}: {1} bill-amendment division(s), {2} speech event(s) "
              "so far.".format(year, or_stored, sp_stored))
    print("{0} OR division(s) stored; {1} on our ground by bill heading; "
          "rolls {2}; {3} named vote(s) from the printed rolls.".format(
              or_stored, or_ours, roll_counts, or_voted))
    if superseded:
        print("{0} OR division(s) of an earlier edit of the Report, held again under a new id, "
              "marked superseded and taken off our ground (kept).".format(superseded))
    print("{0} speech event(s) in the sp_events ledger (passage-matched; "
          "activity evidence, never direction).".format(sp_stored))

    import json
    ours = conn.execute(
        "SELECT COUNT(*) FROM sp_divisions WHERE areas IS NOT NULL "
        "AND areas != '[]' AND source = 'votesmotion'").fetchone()[0]
    print("\n{0} division(s) stored, {1} vote position(s); {2} on our ground "
          "by their own motion's wording.".format(stored, voted, ours))
    if unlinked:
        print("{0} division(s) reference a motion NOT in sp_items (pre-{1} or "
              "sp_pull not yet run) -- stored unclassified, never guessed."
              .format(unlinked, FIRST_YEAR))
    print("no gaps." if not gaps else "{0} gap(s) -- printed above.".format(gaps))
    print("\nWritten to sp_divisions/sp_votes, not `items`: structurally "
          "cannot reach the Slack digest.")
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
