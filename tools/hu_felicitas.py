"""Hungary: recorded votes and members' positions from the Országgyűlés's
public website while the W-API refuses our access code (13 November 2026).

    python3 tools/hu_felicitas.py                       # the weekly step
    python3 tools/hu_felicitas.py --since 2026-10-19    # from this date
    python3 tools/hu_felicitas.py --budget-seconds 600

The W-API (tools/hu_rollcalls.py) has answered HTTP 401 since 4 November
2026. This step reads the same record from the JSON service behind the
site's votes page (src/hu_felicitas.py): every vote from the last fully read
sitting day (less RECHECK_DAYS) to today, and for each vote the store lacks,
or holds without positions, every member's position (one call: yes, no,
abstain, present not voting, not voting, absence announced in advance).

It only fills. A vote the W-API already stored with its positions is left as
it is: the W-API's record is richer (absences, the split by group). Votes
stored here carry source = 'felicitas' and positions_read = 1 once the list
is whole and its yes, no and abstain counts match the vote's tally; their
group tallies count each of the six positions and the group's total.
When the W-API answers again its upsert takes the row over and re-reads the
positions (tools/hu_rollcalls.store_division).

Members are keyed on the record's own id (kepviseloId, the W-API's p_azon);
an id the store does not hold is added as a member from the record's name; a
row with no id is joined by name, else kept as 'hu-name:<name>' and reported,
never guessed. A position word the store does not know is kept verbatim and
reported. Secret ballots and quorum calls have no names.

Requests: the site's own queries, POST with a JSON body, at least 2 s apart,
through the robots-guarded client (robots.txt allows everything), archived.
Exit 3 when gaps were recorded, as the other collectors.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, drain, hu_felicitas, hu_store  # noqa: E402
import hu_rollcalls  # noqa: E402

SOURCE = "felicitas"
FEED = hu_felicitas.FEED
BUDGET_S = 600
RECHECK_DAYS = 14
NAME = "the Országgyűlés's public votes pages (www.parlament.hu/web/guest/szavazasok)"
ATTRIBUTION = "From the Országgyűlés's own record, through its public votes pages (www.parlament.hu)"


# A group's tally: every position the site lists (src/hu_store.POSITIONS).
GROUP_POSITIONS = ("igen", "nem", "tartozkodott", "jelen_nem_szavazott", "nem_szavazott",
                   "bejelentett_hianyzo")


def _gap(conn, today, detail):
    db.record_gap(conn, FEED, detail, today)


def start_date(conn, since=None, term_start=None, term_end=None):
    """The first day to read: `since`, else RECHECK_DAYS before the last day
    (inside the term) whose votes all carry positions, else the term's first
    day. The term is the current one unless given (--term)."""
    if since:
        return since
    term_start = term_start or hu_felicitas.TERM_START
    row = conn.execute("SELECT MAX(date) FROM hu_divisions WHERE COALESCE(positions_read, 0) = 1 "
                       "AND date >= ? AND date <= ?",
                       (term_start, term_end or "9999-12-31")).fetchone()
    if not row or not row[0]:
        return term_start
    d = datetime.date.fromisoformat(row[0]) - datetime.timedelta(days=RECHECK_DAYS)
    return max(d.isoformat(), term_start)


def stored_key(conn, v):
    """The key the store already holds this vote under: its own, or one a few
    hours away on the same day with the same motion and tally (a clock offset
    the reader has not seen measured). (key, hours off) or (None, None)."""
    motion = (v["motions"] or [{}])[0].get("iromany")
    for ts, date, time_ in conn.execute(
            "SELECT vote_ts, date, time FROM hu_divisions WHERE date = ? AND yes IS ? AND no IS ? "
            "AND abstain IS ? AND COALESCE(motion, '') = ?",
            (v["date"], v["yes"], v["no"], v["abstain"], motion or "")).fetchall():
        if ts == v["ts"]:
            return ts, 0
        try:
            a = datetime.datetime.strptime(v["ts"], "%Y.%m.%d.%H:%M:%S")
            b = datetime.datetime.strptime(ts, "%Y.%m.%d.%H:%M:%S")
        except ValueError:
            continue
        off = (b - a).total_seconds() / 3600.0
        if abs(off) <= 3 and abs(off - round(off)) < 0.01:
            return ts, int(round(off))
    return None, None


def izon_map(conn, votes):
    """{izon: paper key}: the store's, plus the papers the votes name themselves
    ('T/961' makes '961/2' a sub-document of T/961)."""
    # The store's papers are the current term's: no use to an earlier one's votes.
    past = any(hu_store.past_term(v["date"]) for v in votes)
    out = {} if past else hu_rollcalls.by_izon(conn)
    for v in votes:
        for m in v["motions"]:
            key = m.get("iromany") or ""
            if "/" in key and key[0].isalpha():
                out.setdefault(key.split("/", 1)[1], key)
    return out


def store_vote(conn, v, tax, wl, today, izon):
    hu_rollcalls.store_division(conn, v, tax, wl, today, izon, source=SOURCE)


def store_positions(conn, ts, voters, index, today, complete=True):
    """Replace a vote's positions with the site's lists. Returns (stored,
    unplaced names, group tallies)."""
    known = {r[0]: r[1] for r in conn.execute("SELECT member_id, name FROM hu_members")}
    rows, unplaced, groups = [], [], {}
    for pid, name, faction, position in voters:
        # The record's own id is the W-API's p_azon: kept even for a member the
        # store does not hold yet (a new member, read while the W-API's
        # members list is refused), who is added from the record's name.
        mid = pid or (index.resolve(conn, name, faction, ts) if hasattr(index, "resolve")
                      else index.get(hu_rollcalls.name_key(name)))
        if not mid:
            mid = "hu-name:" + name
            unplaced.append(name)
        elif mid not in known:
            conn.execute("INSERT OR IGNORE INTO hu_members (member_id, name, faction, source, "
                         "as_of, first_seen, last_seen) VALUES (?,?,?,?,?,?,?)",
                         (mid, name, faction, SOURCE, today, today, today))
            known[mid] = name
        stored = known.get(mid) or getattr(index, "names", {}).get(mid) or name
        rows.append((ts, mid, stored, faction, position, SOURCE, today))
        g = groups.setdefault(faction or "", dict({"faction": faction, "osszesen": 0},
                                                  **{p: 0 for p in GROUP_POSITIONS}))
        g[position] = g.get(position, 0) + 1
        g["osszesen"] += 1
    conn.execute("DELETE FROM hu_votes WHERE vote_ts = ?", (ts,))
    conn.executemany("INSERT OR REPLACE INTO hu_votes (vote_ts, member_id, name, faction, position, "
                     "source, as_of) VALUES (?,?,?,?,?,?,?)", rows)
    tallies = sorted(groups.values(), key=lambda g: -g["osszesen"])
    # positions_read stays 0 while a list fell short of its tally, so the vote
    # is asked again while it is inside the window (RECHECK_DAYS).
    conn.execute("UPDATE hu_divisions SET positions_read = ?, group_tallies = ? WHERE vote_ts = ?",
                 (1 if complete else 0, json.dumps(tallies, ensure_ascii=False), ts))
    return len(rows), unplaced, tallies


def needs_positions(conn, ts):
    row = conn.execute("SELECT COALESCE(positions_read, 0), secret, kind FROM hu_divisions "
                       "WHERE vote_ts = ?", (ts,)).fetchone()
    return bool(row) and not row[0] and not row[1] and row[2] == "dontes"


def run(conn, site, today, budget, tax, wl, since=None, until=None, log=print, term=None):
    """The weekly step, or with `term` an earlier term's votes only (the
    history drain, 15 November 2026: the W-API refuses our access code)."""
    s = {"listed": 0, "new": 0, "kept": 0, "positions_read": 0, "positions": 0, "gaps": 0,
         "unplaced": set(), "offsets": {}, "mismatch": 0, "left": 0,
         "papers": 0, "papers_read": 0, "members": 0, "committees": 0, "committee_seats": 0,
         "committee_meetings": 0, "invitations": 0}
    from src.http import FetchError

    def gap(detail):
        s["gaps"] += 1
        _gap(conn, today, detail)

    if term is not None:
        term_start, term_end = hu_felicitas.TERMS[term]
        first = start_date(conn, since, term_start, term_end)
        last = until or term_end
    else:
        first = start_date(conn, since)
        last = until or today
    # THE LIST IN WINDOWS (15 December 2026). The service stops a listing at
    # 50 pages (5,100 votes), oldest first, so a term's history asked from its
    # first day listed the same 5,100 votes on every run and never the rest
    # (titles-term-38 and -39: "5100 of 11859 ... the rest drains next run",
    # five runs, 0 new). The list is asked again from the last listed day
    # until it is whole or the budget is spent; repeats are dropped by key.
    votes, seen, start = [], set(), first
    while True:
        try:
            if term is not None:
                listed = site.votes(start, last, today, term=term, term_start=term_start)
            else:
                listed = site.votes(start, last, today)
        except (FetchError, ValueError, OSError) as exc:
            gap("felicitas vote list {0} to {1} failed: {2}".format(start, last, exc))
            break
        batch = [v for v in (hu_felicitas.parse_vote(d) for d in listed) if v]
        for v in batch:
            if v["ts"] not in seen:
                seen.add(v["ts"])
                votes.append(v)
        total = getattr(site, "listed_total", None)
        if total is None or total <= len(listed) or not batch:
            break
        nxt = batch[-1]["date"]
        if nxt <= start or budget.exhausted():
            log("  {0} of {1} vote(s) listed from {2}; the rest drains next run".format(
                len(listed), total, start))
            break
        log("  {0} of {1} vote(s) listed from {2}; listing again from {3}".format(
            len(listed), total, start, nxt))
        start = nxt
    s["listed"] = len(votes)
    izon = izon_map(conn, votes)
    index = hu_rollcalls.member_index(conn)
    for v in votes:
        key, off = stored_key(conn, v)
        if key is not None:
            s["offsets"][off] = s["offsets"].get(off, 0) + 1
            v["ts"] = key
            src = conn.execute("SELECT source FROM hu_divisions WHERE vote_ts = ?",
                               (key,)).fetchone()[0]
            if src != SOURCE:
                s["kept"] += 1          # the W-API's (or karzat's) row stands
            else:
                store_vote(conn, v, tax, wl, today, izon)
        else:
            store_vote(conn, v, tax, wl, today, izon)
            s["new"] += 1
        conn.commit()
        if not needs_positions(conn, v["ts"]):
            continue
        if budget.exhausted():
            s["left"] += 1
            continue
        try:
            got, size = site.voters(v["felicitas_id"])
        except (FetchError, ValueError, OSError) as exc:
            gap("felicitas voters {0} ({1}) failed: {2}".format(v["ts"], v["felicitas_id"], exc))
            if getattr(site, "challenged", False):
                break
            continue
        voters = [(pid, name, faction, hu_store.wapi_position(word))
                  for pid, name, faction, word in got]
        if not voters:
            # an empty list never replaces positions the store holds
            gap("felicitas {0}: no members listed".format(v["ts"]))
            continue
        complete = size is None or size == len(voters)
        if not complete:
            gap("felicitas {0}: {1} of {2} member(s) listed".format(v["ts"], len(voters), size))
        unknown = sorted({p for _, _, _, p in voters if p not in hu_store.POSITIONS.values()})
        if unknown:
            gap("felicitas {0}: unknown position word(s) {1}".format(v["ts"], ", ".join(unknown)))
        for position, field in hu_felicitas.TALLIED:
            listed = sum(1 for _, _, _, p in voters if p == position)
            if v.get(field) is not None and listed != v[field]:
                complete = False
                s["mismatch"] += 1
                gap("felicitas {0} {1}: {2} name(s) listed for a tally of {3}".format(
                    v["ts"], position, listed, v[field]))
        n, unplaced, _ = store_positions(conn, v["ts"], voters, index, today, complete)
        s["positions_read"] += 1
        s["positions"] += n
        s["unplaced"].update(unplaced)
        conn.commit()
    if term is None and hasattr(site, "papers"):
        papers_step(conn, site, first, last, today, budget, tax, wl, gap, s, log=log)
        members_step(conn, site, today, budget, gap, s)
    if term is None and hasattr(site, "committees"):
        committees_step(conn, site, today, budget, gap, s)
    if term is None and hasattr(site, "invitations"):
        invitations_step(conn, site, today, budget, gap, s)
    hu_rollcalls.link_divisions(conn, tax, wl)
    if s["unplaced"]:
        gap("felicitas: {0} name(s) join no member: {1}".format(
            len(s["unplaced"]), ", ".join(sorted(s["unplaced"])[:10])))
    if s["left"]:
        log("  {0} vote(s)' positions left for later (budget)".format(s["left"]))
    record_source(conn, today)
    conn.commit()
    return s


# --- papers and members (15 November 2026) ---------------------------------------

MEMBERS_MAX = 25        # members' records a run reads (three requests each)
PAPERS_MAX = 40         # papers on our ground whose events a run reads (two each)


def store_paper_row(conn, p, tax, wl, today):
    """A listed paper: added when the store lacks it, refreshed while it is
    this reader's own and no record of its events has been read; a paper the
    W-API stored is left as it is. Returns its classification's areas."""
    areas, terms, tier, rule, watched = hu_store.classify_paper(tax, wl, p["paper_key"], p["title"])
    conn.execute(
        "INSERT INTO hu_papers (paper_key, izon, kind, main_type, title, status, submitted_on, "
        "submitters, areas, matched_terms, tier, rule, watched, source, as_of, first_seen, "
        "last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(paper_key) DO UPDATE SET "
        "main_type=excluded.main_type, title=excluded.title, status=excluded.status, "
        "submitted_on=excluded.submitted_on, submitters=excluded.submitters, areas=excluded.areas, "
        "matched_terms=excluded.matched_terms, tier=excluded.tier, rule=excluded.rule, "
        "watched=excluded.watched, as_of=excluded.as_of, last_seen=excluded.last_seen "
        "WHERE hu_papers.source = excluded.source AND hu_papers.details_at IS NULL",
        (p["paper_key"], p["izon"], p["kind"], p["main_type"], p["title"], p["status"],
         p["submitted_on"], hu_store.dumps(p["submitters"]), hu_store.dumps(areas),
         hu_store.dumps(terms), tier, rule, int(watched), SOURCE, today, today, today))
    return areas, watched


def papers_step(conn, site, first, last, today, budget, tax, wl, gap, s, log=print):
    """The term's papers submitted in the window; for those on our ground,
    the paper's record and its events (the W-API's iromany), at most
    PAPERS_MAX a run, each once a day."""
    from src.http import FetchError
    try:
        listed = site.papers(first, last)
    except (FetchError, ValueError, OSError) as exc:
        gap("felicitas papers {0} to {1} failed: {2}".format(first, last, exc))
        return
    ours = []
    for d in listed:
        p = hu_felicitas.parse_paper_row(d)
        if not p:
            continue
        s["papers"] += 1
        areas, watched = store_paper_row(conn, p, tax, wl, today)
        if (areas or watched) and p["felicitas_id"]:
            ours.append(p)
    conn.commit()
    for p in ours[:PAPERS_MAX]:
        done = conn.execute("SELECT details_at FROM hu_papers WHERE paper_key = ?",
                            (p["paper_key"],)).fetchone()
        if done and done[0] == today:
            continue
        if budget.exhausted():
            s["left"] += 1
            continue
        try:
            d = site.paper(p["felicitas_id"])
        except (FetchError, ValueError, OSError) as exc:
            gap("felicitas paper {0} failed: {1}".format(p["paper_key"], exc))
            continue
        if not d:
            gap("felicitas paper {0}: no record".format(p["paper_key"]))
            continue
        hu_rollcalls.store_paper_detail(conn, d, tax, wl, today, source=SOURCE)
        s["papers_read"] += 1
        conn.commit()
    if len(ours) > PAPERS_MAX:
        log("  {0} paper(s) on our ground left for the next run".format(len(ours) - PAPERS_MAX))


def members_step(conn, site, today, budget, gap, s):
    """Each member whose record is due (tools/hu_rollcalls.mandates_queue: a
    new member, a seat taken or left), at most MEMBERS_MAX a run: their
    mandates and group spells, and the name and group of a member this
    reader added."""
    from src.http import FetchError
    for mid in hu_rollcalls.mandates_queue(conn, today)[:MEMBERS_MAX]:
        if budget.exhausted():
            s["left"] += 1
            break
        try:
            rec = site.member(mid)
        except (FetchError, ValueError, OSError) as exc:
            gap("felicitas member {0} failed: {1}".format(mid, exc))
            continue
        if rec["member_id"] and rec["member_id"] != mid:
            gap("felicitas member {0}: the record is {1}'s".format(mid, rec["member_id"]))
            continue
        hu_rollcalls.store_mandates(conn, mid, rec, today, source=SOURCE)
        if rec["name"]:
            conn.execute("UPDATE hu_members SET name = ?, faction = COALESCE(?, faction), "
                         "as_of = ?, last_seen = ? WHERE member_id = ? AND source = ?",
                         (rec["name"], rec["faction"], today, today, mid, SOURCE))
        s["members"] += 1
        conn.commit()


# --- committees (15 November 2026) ------------------------------------------------

COMMITTEES_EVERY_DAYS = 6   # the committees are read about once a week (~120 requests)


def _norm(name, parent=None):
    """A committee's name for matching: lower case, single spaces, a
    sub-committee's parent prefix and the possessive '-a' ending dropped
    ('Agrár- ... Bizottság Ellenőrző Albizottsága' -> 'ellenőrző albizottság')."""
    n = " ".join((name or "").lower().split())
    p = " ".join((parent or "").lower().split())
    if p and n.startswith(p + " "):
        n = n[len(p) + 1:]
    return re.sub(r"albizottsága$", "albizottság", n)


def committees_due(conn, today):
    last = conn.execute("SELECT MAX(last_seen) FROM hu_committees WHERE source = ?",
                        (SOURCE,)).fetchone()[0]
    if not last:
        return True
    return (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(last)).days \
        >= COMMITTEES_EVERY_DAYS


def committee_id(conn, rec, parent_id, parent_name, list_name):
    """The store's key: the W-API's id from the record's code, else the stored
    body of the same name (and parent, for a sub-committee), else the UUID."""
    if rec["wapi_id"]:
        return rec["wapi_id"]
    want = {_norm(rec["name"], parent_name), _norm(list_name, parent_name)}
    for cid, name in conn.execute(
            "SELECT committee_id, name FROM hu_committees WHERE parent_id IS ? ORDER BY committee_id",
            (parent_id,)):
        if _norm(name, parent_name) in want:
            return cid
    return rec["uuid"]


def stored_seats(conn, cid):
    """The seats the store holds for a committee (mi_groups), as mi.group dicts."""
    from src import member_intel as mi
    mi.ensure(conn)
    return [mi.group(member_key=r[0], member_ref=r[1], name=r[2], kind=r[3], group_type=r[4],
                     group_key=r[5], group_name=r[6], role=r[7])
            for r in conn.execute(
                "SELECT member_key, member_ref, name, kind, group_type, group_key, group_name, "
                "role FROM mi_groups WHERE cc = 'hu' AND source = ? AND group_key = ?",
                (hu_rollcalls.COMMITTEE_SOURCE, cid))]


def store_meetings(conn, cid, name, meetings, today):
    for m in meetings:
        conn.execute(
            "INSERT INTO hu_committee_meetings (committee_id, date, time, name, url, source, "
            "first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(committee_id, date, time) "
            "DO UPDATE SET name=excluded.name, url=COALESCE(excluded.url, hu_committee_meetings.url), "
            "last_seen=excluded.last_seen",
            (cid, m["date"], m["time"] or "", name, m["url"], SOURCE, today, today))
    return len(meetings)


def committees_step(conn, site, today, budget, gap, s):
    """The term's committees and sub-committees, about once a week: each
    body's record, seats and last 20 meetings. Keyed on the W-API's id (the
    record's code, or the stored body of the same name and parent), so the
    W-API's rows and the profiles' committee lines carry on. A body whose
    seat list comes back empty (the site lists none for sub-committees)
    keeps the seats the store holds; the seats are replaced whole only when
    every listed body was read."""
    from src.http import FetchError
    if not committees_due(conn, today):
        return
    try:
        listed = site.committees()
    except (FetchError, ValueError, OSError) as exc:
        gap("felicitas committee list failed: {0}".format(exc))
        return
    if not listed:
        gap("felicitas committee list: no current committees listed")
        return
    read, complete = [], True
    for uuid, list_name in listed:
        if budget.exhausted():
            s["left"] += 1
            complete = False
            break
        try:
            rec = site.committee(uuid)
            seats = site.committee_members(uuid) if rec else []
            meetings = site.committee_meetings(uuid) if rec else []
        except (FetchError, ValueError, OSError) as exc:
            gap("felicitas committee {0} ({1}) failed: {2}".format(uuid, list_name, exc))
            complete = False
            continue
        if not rec:
            gap("felicitas committee {0} ({1}): the reply holds no committee".format(uuid, list_name))
            complete = False
            continue
        read.append((uuid, list_name, rec, seats, meetings))
    # Main committees first, so a sub-committee finds its parent: the main
    # body whose listed name is the longest start of the sub-committee's.
    mains = {}
    bodies = []
    for uuid, list_name, rec, seats, meetings in sorted(read, key=lambda x: not x[2]["main"]):
        parent_id = parent_name = None
        if not rec["main"]:
            best = max((m for m in mains.values() if list_name.startswith(m[1] + " ")),
                       key=lambda m: len(m[1]), default=None)
            if best is None:
                gap("felicitas committee {0} ({1}): no parent committee found".format(uuid, list_name))
            else:
                parent_id, parent_name = best[0], best[2]
        cid = committee_id(conn, rec, parent_id, parent_name, list_name)
        if rec["main"]:
            mains[uuid] = (cid, list_name, rec["name"])
        if not seats:
            seats = [{"member_id": g["member_ref"], "name": g["name"], "faction": None,
                      "role": g["role"]} for g in stored_seats(conn, cid)]
        bodies.append({"committee_id": cid, "name": rec["name"], "kind": rec["kind"],
                       "parent_id": parent_id, "created": rec["created"], "seats": seats,
                       "meeting_date": None, "meeting_time": None, "invitation_url": None})
        s["committee_meetings"] += store_meetings(conn, cid, rec["name"], meetings, today)
    n, seats, _ = hu_rollcalls.store_committees(conn, bodies, today, complete=complete, source=SOURCE)
    s["committees"], s["committee_seats"] = n, seats
    if not complete:
        gap("felicitas committees: {0} of {1} read; last run's seats kept".format(n, len(listed)))
    conn.commit()


INVITATIONS_AHEAD_DAYS = 60


def _article(name):
    """A committee's name without its leading article ('A ', 'Az '), for matching."""
    return re.sub(r"^az? ", "", _norm(name))


def invitation_committee(conn, name):
    """The stored committee an invitation names (only by its text): the body
    of that name, or a sub-committee named with its parent's name first."""
    want = _article(name)
    for cid, cname, pname in conn.execute(
            "SELECT c.committee_id, c.name, p.name FROM hu_committees c LEFT JOIN hu_committees p "
            "ON p.committee_id = c.parent_id ORDER BY c.committee_id"):
        if _article(cname) == want or (pname and _article(pname + " " + cname) == want):
            return cid
    return None


def invitations_step(conn, site, today, budget, gap, s):
    """Every invitation out from today to INVITATIONS_AHEAD_DAYS on, each run
    (a handful): its committee (matched by name), date, time, room and agenda
    into hu_committee_meetings, the invitation's page as the link. An
    invitation listed before and no longer listed is marked withdrawn (kept).
    """
    from src.http import FetchError
    until = (datetime.date.fromisoformat(today)
             + datetime.timedelta(days=INVITATIONS_AHEAD_DAYS)).isoformat()
    try:
        ids = site.invitations(today, until)
    except (FetchError, ValueError, OSError) as exc:
        gap("felicitas invitations {0} to {1} failed: {2}".format(today, until, exc))
        return
    read_all = True
    for iid in ids:
        if budget.exhausted():
            s["left"] += 1
            read_all = False
            break
        try:
            inv = site.invitation(iid)
        except (FetchError, ValueError, OSError) as exc:
            gap("felicitas invitation {0} failed: {1}".format(iid, exc))
            read_all = False
            continue
        if not inv:
            gap("felicitas invitation {0}: the page holds no invitation".format(iid))
            read_all = False
            continue
        cid = invitation_committee(conn, inv["committee"])
        if cid is None:
            gap("felicitas invitation {0}: committee '{1}' not in the store".format(
                iid, inv["committee"]))
            cid = "name:" + inv["committee"]
        time_ = inv["time"] or ""
        # a rescheduled invitation moves: its old date's row goes
        conn.execute("DELETE FROM hu_committee_meetings WHERE invitation_id = ? AND NOT "
                     "(committee_id = ? AND date = ? AND time = ?)", (iid, cid, inv["date"], time_))
        conn.execute(
            "INSERT INTO hu_committee_meetings (committee_id, date, time, name, url, source, "
            "first_seen, last_seen, invitation_id, place, agenda, note, withdrawn) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,NULL) ON CONFLICT(committee_id, date, time) DO UPDATE "
            "SET name=excluded.name, url=excluded.url, source=excluded.source, "
            "last_seen=excluded.last_seen, invitation_id=excluded.invitation_id, "
            "place=excluded.place, agenda=excluded.agenda, note=excluded.note, withdrawn=NULL",
            (cid, inv["date"], time_, inv["committee"], hu_felicitas.INVITATION_URL.format(iid),
             SOURCE, today, today, iid, inv["place"], json.dumps(inv["agenda"], ensure_ascii=False),
             inv["note"]))
        s["invitations"] += 1
    if read_all:
        listed = set(ids)
        for iid, in conn.execute(
                "SELECT invitation_id FROM hu_committee_meetings WHERE source = ? AND "
                "invitation_id IS NOT NULL AND withdrawn IS NULL AND date >= ? AND date <= ?",
                (SOURCE, today, until)).fetchall():
            if iid not in listed:
                conn.execute("UPDATE hu_committee_meetings SET withdrawn = ? WHERE invitation_id = ?",
                             (today, iid))
    conn.commit()


def record_source(conn, today):
    """The site's hu_sources row (one, updated each run), as the W-API keeps its own."""
    one = lambda sql: conn.execute(sql, (SOURCE,)).fetchone()[0]  # noqa: E731
    counts = {"divisions": one("SELECT COUNT(*) FROM hu_divisions WHERE source = ?"),
              "positions": one("SELECT COUNT(*) FROM hu_votes WHERE source = ?")}
    conn.execute(
        "INSERT INTO hu_sources (source, name, url, licence, attribution, data_from, data_to, "
        "loaded_at, counts) VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(source) DO UPDATE SET "
        "data_from=excluded.data_from, data_to=excluded.data_to, loaded_at=excluded.loaded_at, "
        "counts=excluded.counts, licence=excluded.licence, attribution=excluded.attribution",
        (SOURCE, NAME, hu_felicitas.BASE, None, ATTRIBUTION,
         one("SELECT MIN(date) FROM hu_divisions WHERE source = ?"),
         one("SELECT MAX(date) FROM hu_divisions WHERE source = ?"), today,
         json.dumps(counts)))
    return counts


def wapi_answered(conn, today):
    """Did this run's W-API collector read the members list today? It reads
    it first, every run, and only when the W-API answers."""
    row = conn.execute("SELECT MAX(last_seen) FROM hu_members WHERE source = 'wapi'").fetchone()
    return bool(row and row[0] == today)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--budget-seconds", type=float, default=BUDGET_S)
    ap.add_argument("--since", help="read votes from this ISO date")
    ap.add_argument("--until", help="read votes up to this ISO date (default today)")
    ap.add_argument("--term", type=int, choices=sorted(hu_felicitas.TERMS),
                    help="an earlier term's votes and positions only (the history drain)")
    ap.add_argument("--even-if-wapi", action="store_true",
                    help="read the public pages even when the W-API answered today")
    args = ap.parse_args(argv)
    conn = db.connect(args.db)
    hu_store.ensure_schema(conn)
    today = datetime.date.today().isoformat()
    if not args.term and not args.even_if_wapi and wapi_answered(conn, today):
        # 18 November 2026: with the W-API back, the public pages timed out on
        # every request and took the ten minutes the speeches step needed.
        print("hu-felicitas: the W-API answered today (members read {0}); the public pages are "
              "not read".format(today))
        conn.close()
        return 0
    tax, wl = hu_store.load_taxonomy(), hu_store.watchlist()
    from src.http import HttpClient
    from src.robots_guard import guard
    client = guard(HttpClient(raw_dir=args.raw_dir, throttle=hu_felicitas.THROTTLE_S), FEED)
    site = (hu_felicitas.Felicitas(client) if args.term
            else hu_felicitas.FelicitasInvitations(client))
    started = time.monotonic()
    s = run(conn, site, today, drain.Budget(args.budget_seconds), tax, wl,
            since=args.since, until=args.until, term=args.term)
    offs = ", ".join("{0:+d} h: {1}".format(k, v) for k, v in sorted(s["offsets"].items())) or "none"
    print("hu-felicitas: {listed} vote(s) listed, {new} new, {kept} kept from the W-API; positions "
          "of {positions_read} vote(s) ({positions} positions); {mismatch} list(s) not matching "
          "their tally; matched stored votes by clock offset: {offs}; {papers} paper(s) listed, "
          "{papers_read} paper record(s) read; {members} member record(s) read; {committees} committee(s) with {committee_seats} seat(s) and "
          "{committee_meetings} meeting(s); {invitations} invitation(s) ahead; {gaps} gap(s); {req} "
          "request(s) in {secs:.0f}s".format(offs=offs, req=site.requests,
                                            secs=time.monotonic() - started, **s))
    conn.close()
    return 3 if s["gaps"] else 0


if __name__ == "__main__":
    sys.exit(main())
