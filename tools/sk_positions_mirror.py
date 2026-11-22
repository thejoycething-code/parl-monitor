#!/usr/bin/env python3
"""Slovakia: members' positions on the votes still owed them, from a public
mirror of the Národná rada's vote pages (22 October 2026, branch
sk-votes-alt).

WHY. Since 20 October 2026 www.nrsr.sk lets programs read /opendata/ only
(src/robots_guard.OWNER_SCOPES; the Kancelária NR SR, 21 October), and the
open data carries each vote's totals but not who voted how. Positions were
read from the vote pages (sid=schodze/hlasovanie/hlasklub) up to 20 October:
2,313 votes of the 9th term, our ground complete. 2,305 open votes were
still owed when the pages closed, none of them on our ground as the edition
then classified them. Nothing is asked of nrsr.sk here, in any form.

THE MIRROR. github.com/zltastopa/nrsr-dochadzka ("Žltá stopa", a Slovak
civic-data project; its site is an attendance tracker) read the same vote
pages daily from GitHub's runners with Scrapy, obeying robots.txt, until
nrsr.sk closed them: its run of 21 October fetched robots.txt and then
crawled nothing. It publishes every vote's per-member results as JSON
Lines on its `data` branch,
data/processed/mp_votes/term=<term>/meeting=<meeting>.jsonl, one row per
member per vote: vote_id (the parliament's own voting ID, our key),
mp_id (the PoslanecID, our member key), vote_code (the page's own code, Z P
? N 0), club as the page grouped it ("Klub SMER - SD", "(no_club)"),
meeting_nr and vote_number. Read through GitHub's API and raw host, both
documented routes the guard already allows (src/robots_guard: github.com's
robots.txt sends programs to the API). Its last vote is 58499 (20 October
2026); it gains nothing new while nrsr.sk stays closed, so this is a
BACKFILL, not a feed, and no source of any kind has the positions of votes
after 20 October (docs/slovakia-scope.md, "Positions after the vote pages
closed").

LICENCE. The repository declares none. What it republishes is the Národná
rada's own public record of how its members voted, collected while the
pages were open to programs. Chris decides whether to run this. He asked
the maintainers on 7 November 2026 to state a licence or consent
(github.com/zltastopa/nrsr-dochadzka/issues/1) and said we would not use
the data without one.

LICENCE WATCH (13 November 2026). With --if-licensed the run first asks
GitHub's licence endpoint for the repository (one request). Unless it
declares one of OPEN_LICENCES, nothing else is asked and the votes the
mirror could fill are ONE gap line saying they wait on the licence. The
Slovak weekly runs it so, every Tuesday: the day the maintainers add an
open licence the backlog fills by itself. A share-alike or unknown licence
is not taken as consent (Chris decides). Consent given another way (a
reply on the issue) is Chris's SK_POSITIONS_MIRROR=true on the backfill
job, which skips this check.

NEVER GUESSED. Only exact keys, and a vote is stored only when ALL hold:
  * every row's vote_id, term, meeting and vote number agree with the
    vote as the open data lists it in sk_divisions;
  * every mp_id is a stored member (sk_members, from the open data) and
    appears once;
  * every code is one of the page's five, every club is "Klub <name>" or
    "(no_club)" (stored as the page's name without "Klub ", NULL for none,
    exactly as tools/sk_rollcalls.parse_vote_page stored them);
  * the yes, no, abstain and not-voting counts equal the open data's totals
    (sk_rollcalls.check_totals: the open data's absent count is wrong on
    12% of votes, so it is not checked).
A vote that fails any of these is NOT stored (unlike a page of the
parliament's own, a mirror that disagrees with the record is not the
record) and is one gap line naming the failure. Votes the mirror does not
have are ONE gap line with the count. Measured on the store of 22 October
2026 (sha 6abe55149797) before any write: on the 1,951 votes both hold,
all 292,645 positions agree with the vote pages we read, none differ.

WHAT IT WRITES. sk_votes rows for owed votes only (positions_at NULL, open
ballots): a vote already read from nrsr.sk is never touched. Then
sk_divisions.positions_at (today) and positions_src
('github:zltastopa/nrsr-dochadzka@<sha12>', the commit read, pinned at the
start of the run so every shard comes from one snapshot). Our ground first,
then newest first, as the drain always went. One shard per meeting with
owed votes (62 meetings, 189 MB in all; a meeting's file is 0.1 to 9 MB),
one second apart, within --budget-seconds; a run cut short commits what it
stored and the next resumes.

    python3 tools/sk_positions_mirror.py [--budget-seconds N] [--dry-run]

Exit 0 when every owed vote was filled, 3 when it stored what it could and
recorded gaps (the collector convention), 2 on a usage error.

Separation guarantee: writes sk_votes, sk_divisions.positions_at and
positions_src, and the shared gaps table only. ONE WRITER AT A TIME.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, drain  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402
import sk_rollcalls as skr  # noqa: E402

FEED = "sk-positions-mirror"
REPO = "zltastopa/nrsr-dochadzka"
BRANCH = "data"
BRANCH_API = "https://api.github.com/repos/{0}/branches/{1}".format(REPO, BRANCH)
LICENCE_API = "https://api.github.com/repos/{0}/license".format(REPO)
LICENCE_ASKED = "https://github.com/{0}/issues/1".format(REPO)
# Licences that let us reuse the data with credit and no further terms
# (SPDX ids, lower case). Share-alike and "other" are Chris's call.
OPEN_LICENCES = frozenset((
    "cc-by-4.0", "cc0-1.0", "odc-by-1.0", "pddl-1.0", "mit", "apache-2.0",
    "bsd-2-clause", "bsd-3-clause", "isc", "unlicense"))
SHARD = ("https://raw.githubusercontent.com/{0}/{1}/data/processed/mp_votes/"
         "term={2}/meeting={3}.jsonl")
CODES = frozenset(skr.sk_store.POSITIONS)
NO_CLUB = "(no_club)"
BLOCK_VOTE = "hromadné hlasovanie"
BUDGET_S = 1200.0


def _gap(conn, today, detail):
    conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                 (today, FEED, detail))


def source_tag(sha):
    return "github:{0}@{1}".format(REPO, sha[:12])


def parse_shard(text):
    """The rows of one meeting's file, grouped by vote_id. A line that is not
    JSON is skipped and counted, never repaired."""
    by_vote, bad = {}, 0
    for line in (text or "").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
            vid = int(row["vote_id"])
        except (ValueError, KeyError, TypeError):
            bad += 1
            continue
        by_vote.setdefault(vid, []).append(row)
    return by_vote, bad


def club_name(raw):
    """'Klub SMER - SD' -> 'SMER - SD'; '(no_club)' -> None; anything else
    raises, because a club we cannot read exactly is not stored."""
    if raw == NO_CLUB:
        return None
    if isinstance(raw, str) and raw.startswith("Klub ") and raw[5:].strip():
        return raw[5:].strip()
    raise ValueError("club {0!r} not understood".format(raw))


def positions_for(rows, division, members, term):
    """The mirror's rows for one vote as positions, or (None, reason).

    division: the sk_divisions row as a dict (voting_id, meeting, number and
    the four totals). members: the set of stored PoslanecIDs."""
    vid = division["voting_id"]
    out, seen = [], set()
    for r in rows:
        try:
            mp_id = int(r["mp_id"])
            if int(r["vote_id"]) != vid or int(r["term_id"]) != term:
                return None, "a row names another vote or term"
            if division.get("meeting") is not None and int(r["meeting_nr"]) != division["meeting"]:
                return None, "meeting {0} != {1} in the open data".format(
                    r["meeting_nr"], division["meeting"])
            if division.get("number") is not None and int(r["vote_number"]) != division["number"]:
                return None, "vote number {0} != {1} in the open data".format(
                    r["vote_number"], division["number"])
            club = club_name(r.get("club"))
        except (KeyError, TypeError, ValueError) as exc:
            return None, "row not understood ({0})".format(exc)
        code = r.get("vote_code")
        if code not in CODES:
            return None, "position code {0!r} not understood".format(code)
        if mp_id not in members:
            return None, "member {0} is not a stored member".format(mp_id)
        if mp_id in seen:
            return None, "member {0} listed twice".format(mp_id)
        seen.add(mp_id)
        out.append({"mp_id": mp_id, "position": code, "club": club})
    if not out:
        return None, "no rows"
    diff = skr.check_totals(out, division)
    if diff:
        return None, "positions disagree with totals ({0})".format("; ".join(diff))
    return out, None


def store(conn, vid, positions, today, src):
    for p in positions:
        conn.execute("INSERT OR REPLACE INTO sk_votes (voting_id, mp_id, position, club) "
                     "VALUES (?,?,?,?)", (vid, p["mp_id"], p["position"], p["club"]))
    conn.execute("UPDATE sk_divisions SET positions_at=?, positions_src=? "
                 "WHERE voting_id=? AND positions_at IS NULL", (today, src, vid))


def licence(client):
    """The repository's declared licence as a lower-case SPDX id, or None
    when it declares none (GitHub answers 404). Any other failure raises
    FetchError."""
    try:
        doc = client.get_json(LICENCE_API, FEED, "licence", archive=False)
    except FetchError as exc:
        if getattr(exc.cause, "code", None) == 404:
            return None
        raise
    spdx = ((doc or {}).get("license") or {}).get("spdx_id") or ""
    return spdx.strip().lower() or "noassertion"


def owed(conn, term):
    """Open votes with no positions yet, our ground first, then newest first
    (sk_rollcalls.pending_positions), with what the checks need."""
    pending = skr.pending_positions(conn, term, everything=True)
    extra = {r[0]: (r[1], r[2], r[3]) for r in conn.execute(
        "SELECT voting_id, meeting, number, vote_type FROM sk_divisions WHERE term=? "
        "AND positions_at IS NULL AND is_secret=0", (term,))}
    for row in pending:
        row["meeting"], row["number"], row["vote_type"] = extra.get(
            row["voting_id"], (None, None, None))
    return pending


def run(conn, client, today, term=skr.CURRENT_TERM, budget=None, dry_run=False, log=print,
        if_licensed=False):
    """Fill what the mirror has. Returns (stored, gaps, not_in_mirror).

    if_licensed: read the mirror only when its repository declares one of
    OPEN_LICENCES; otherwise record one gap line and ask nothing more."""
    pending = owed(conn, term)
    if not pending:
        log("sk-positions-mirror: no vote owed positions")
        return 0, 0, 0
    if if_licensed:
        try:
            lic = licence(client)
        except FetchError as exc:
            lic, why = None, "its licence was not read ({0})".format(str(exc)[:120])
        else:
            why = ("it declares no licence" if lic is None
                   else "its licence, {0}, is not one we take as consent".format(lic))
        if lic not in OPEN_LICENCES:
            detail = ("positions of {0} owed vote(s) not read from the mirror {1}: {2}; asked "
                      "7 November 2026 ({3}). They fill by themselves once it states an open "
                      "licence, or with SK_POSITIONS_MIRROR=true on "
                      "jobs/sk-positions-backfill.sh if the maintainers consent another way"
                      ).format(len(pending), REPO, why, LICENCE_ASKED)
            if not dry_run:
                _gap(conn, today, detail)
                conn.commit()
            log("  [gap] " + detail)
            return 0, 1, 0
        log("sk-positions-mirror: {0} declares {1}".format(REPO, lic))
    try:
        sha = client.get_json(BRANCH_API, FEED, "branch", archive=False)["commit"]["sha"]
    except (FetchError, KeyError, TypeError) as exc:
        detail = "positions mirror ({0}): branch not read: {1}".format(REPO, str(exc)[:120])
        if not dry_run:
            _gap(conn, today, detail)
            conn.commit()
        log("  [gap] " + detail)
        return 0, 1, len(pending)
    src = source_tag(sha)
    members = {r[0] for r in conn.execute("SELECT mp_id FROM sk_members")}
    log("sk-positions-mirror: {0} vote(s) owed; reading {1}".format(len(pending), src))
    # One shard per meeting, in the order of the first owed vote it holds.
    meetings = []
    for row in pending:
        if row["meeting"] is not None and row["meeting"] not in meetings:
            meetings.append(row["meeting"])
    by_meeting = {}
    for row in pending:
        by_meeting.setdefault(row["meeting"], []).append(row)
    stored = gaps = 0
    missing, cut = [], False
    for meeting in meetings:
        if budget is not None and budget.exhausted():
            log(budget.disclose("meeting files", meetings.index(meeting)))
            cut = True
            break
        url = SHARD.format(REPO, sha, term, meeting)
        try:
            text = client.get_text(url, FEED, "term{0}-meeting{1}".format(term, meeting))
        except FetchError as exc:
            if getattr(exc.cause, "code", None) == 404:
                missing.extend(by_meeting[meeting])
                continue
            detail = "positions mirror: meeting {0} not read: {1}".format(meeting, str(exc)[:120])
            _gap(conn, today, detail)
            log("  [gap] " + detail)
            gaps += 1
            continue
        rows_by_vote, bad = parse_shard(text)
        if bad:
            log("  meeting {0}: {1} line(s) not JSON, skipped".format(meeting, bad))
        for division in by_meeting[meeting]:
            vid = division["voting_id"]
            rows = rows_by_vote.get(vid)
            if not rows:
                missing.append(division)
                continue
            positions, why = positions_for(rows, division, members, term)
            if positions is None:
                detail = "vote {0}: mirror not stored: {1}".format(vid, why)
                _gap(conn, today, detail)
                log("  [gap] " + detail)
                gaps += 1
                continue
            if not dry_run:
                store(conn, vid, positions, today, src)
            stored += 1
        if not dry_run:
            conn.commit()
    missing.extend(by_meeting.get(None, []))
    if missing:
        ours = sum(skr.on_our_ground(json.loads(r["areas"] or "[]")) for r in missing)
        block = sum(r.get("vote_type") == BLOCK_VOTE for r in missing)
        detail = ("positions of {0} vote(s) not in the mirror ({1} on our ground, {2} of them "
                  "block votes, hromadné hlasovanie, which it does not carry): {3} ends at "
                  "vote 58499 (20 October 2026) and www.nrsr.sk lets programs read /opendata/ "
                  "only, which has no per-member positions").format(
                      len(missing), ours, block, REPO)
        _gap(conn, today, detail)
        log("  [gap] " + detail)
        gaps += 1
    if dry_run:
        conn.rollback()
    else:
        conn.commit()
    if cut:
        gaps += 1
    return stored, gaps, len(missing)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--term", type=int, default=skr.CURRENT_TERM)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--budget-seconds", type=float, default=BUDGET_S)
    ap.add_argument("--dry-run", action="store_true",
                    help="read and check everything, store nothing (gaps neither)")
    ap.add_argument("--if-licensed", action="store_true",
                    help="read the mirror only if its repository declares an open licence "
                         "(OPEN_LICENCES); otherwise one gap line, nothing else asked")
    args = ap.parse_args(argv)
    client = guard(HttpClient(raw_dir=os.path.join(ROOT, "data", "raw")), FEED)
    client.set_host_throttle("raw.githubusercontent.com", 1.0)
    today = datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    stored, gaps, missing = run(conn, client, today, args.term,
                                budget=drain.Budget(args.budget_seconds), dry_run=args.dry_run,
                                if_licensed=args.if_licensed)
    print("sk-positions-mirror: {0} vote(s) {1}, {2} not in the mirror, {3} gap line(s)".format(
        stored, "would be stored (dry run)" if args.dry_run else "stored", missing, gaps))
    if not args.dry_run:
        skr.summary(conn)
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
