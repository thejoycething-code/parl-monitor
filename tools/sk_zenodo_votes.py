#!/usr/bin/env python3
"""Slovakia: members' positions on the Národná rada's votes of 2010 to 2024,
from Müller's NR SR voting dataset on Zenodo (27 October 2026: Chris,
"build the Zenodo readers").

    python3 tools/sk_zenodo_votes.py --term 6 [--since 2010-01-01] [--until 2024-12-31]
    python3 tools/sk_zenodo_votes.py --term 6 --dry-run     # read and check, store nothing

WHY. The NR SR's open data (www.nrsr.sk/opendata/, the only part of the
site programs may read since 20 October 2026: src/robots_guard.OWNER_SCOPES)
gives every vote of every term with its totals (tools/sk_rollcalls.py, the
history backfill's votes plan, --positions none), but not who voted how:
that is on the /web/ vote pages, closed to us. The Žltá Stopa mirror
(tools/sk_positions_mirror.py) covers the 9th term only.

THE DATASET. "National Council of Slovak Republic Parliamentary Voting
Dataset (2002 - 2024)", Vladimír Müller (Univerzita Mateja Bela), Zenodo
record 18818472, doi:10.5281/zenodo.18818472, published 28 February 2026,
CC BY 4.0. Collected from the same vote pages while they were open. Per
term (3 to 9; the 9th ends in December 2024), two CSV files (its README):

  SK_<t>parl_voted_docs.csv       one row a vote: voteID (the parliament's
      own voting ID, our sk_divisions key), url, title, sessionNo, votingNo,
      date_time, final_vote, result (+ - 0 NA), cpt (the print), lawNo
  SK_<t>parl_scraped_votings.csv  one row a member: name ('Surname, First',
      as the NR SR prints it) and a column vote<voteID> per vote holding
      '<code> - <club>': code Z P ? 0 N (the page's own), club 'Klub <name>'
      or 'Poslanci, ktorí nie sú členmi poslaneckých klubov' (no club);
      'NA' or '-' when the person was not a member at that vote (the '-' comes
      with a club, '- - Klub OĽANO', 348 cells in terms 5 to 8: skipped too)

Read through src/zenodo.py: robots.txt asked, its 10 s Crawl-delay kept, the
licence checked on every run, each file downloaded once (md5) and archived
under data/raw/zenodo/.

MEMBERS: name + term, exactly. The dataset carries no member id, so each
name is looked up in the term's own roster from the open data
(MP/MembersOfParliament?termNr=<t>, whose `name` is printed the same way):
the same string after Unicode NFC, collapsed spaces and case folding, and
ONE roster member with it. A name with no roster member, or with two, is a
gap, never a guess, and every vote it took part in is not stored.

NEVER GUESSED, NEVER OVERWRITTEN. A vote's positions are stored only when:
  * the vote is in sk_divisions (the open data's own row: the votes plan's
    period for the term runs first), of the term asked, with the same
    meeting and vote number as voted_docs gives, dated --since..--until;
  * its positions are still owed (positions_at NULL): a vote read from
    nrsr.sk or from the Žltá Stopa mirror is never touched;
  * it is an open vote (not is_secret);
  * every member with a position is matched (above), once; every code is
    one of the five, every club is read exactly;
  * the for, against, abstain and not-voting counts equal the open data's
    totals (sk_rollcalls.check_totals; the absent count is not checked, as
    it is wrong in the open data on 12% of votes).
Then sk_votes gets the positions and sk_divisions positions_at (today) and
positions_src, 'zenodo:18818472/<file>@<md5 12>': the credit and the exact
file. A vote failing a check is counted under its reason; each reason is
ONE gap line with the count and the first vote IDs.

Classification is the open data's: tools/sk_rollcalls.py classified each
division (its label and its print, taxonomy-sk) when it stored it; this
reader adds positions only, so the "on our ground" counts stand as they are.

PERMANENT GAPS (27 October 2026: Chris approved the follow-up to #486).
Every gap line above is the dataset's own (src/history_backfill.
PERMANENT_MARK): a name the term's roster lacks or holds twice, a vote whose
positions disagree with the open data's totals or carry a code or club not
understood, and so on; rereading the same files records the same lines. One
exception: a vote "not in the open data's votes of the term" is permanent
only once the term's open-data period (history backfill 'sk votes term-<t>')
is done, since until then the open data may simply not have been read whole
(the 9th term's open data is the weekly's, so for it this stays transient).
A run that read the window whole with only permanent gap lines ends on
src/history_backfill.permanent_line(): the backfill marks the period done
with its gaps on record instead of rerunning it every night. Secret votes
are counted, not gaps.

Exit 0 when every vote in the window was filled or already had positions,
3 when it stored what it could and recorded gaps, 1 when nothing could be
read. ONE WRITER AT A TIME.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import json
import os
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, drain, sk_store, zenodo  # noqa: E402
from src import history_backfill as hb  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402
import sk_rollcalls as skr  # noqa: E402

FEED = "sk-zenodo-votes"
RECORD = "18818472"
DOI = "10.5281/zenodo.18818472"
CREDIT = ("Vladimír Müller, National Council of Slovak Republic Parliamentary Voting Dataset "
          "(2002 - 2024), Zenodo, doi:10.5281/zenodo.18818472, CC BY 4.0")
VOTINGS = "SK_{0}parl_scraped_votings.csv"
DOCS = "SK_{0}parl_voted_docs.csv"
TERMS = (3, 4, 5, 6, 7, 8, 9)
NOT_MEMBER = ("NA", "-", "")
NO_CLUB = skr.NO_CLUB
CODES = frozenset(sk_store.POSITIONS)
SHOW_IDS = 8
NOT_IN_OPEN_DATA = "not in the open data's votes of the term (sk_divisions)"


def name_key(name):
    """The exact-match key: NFC, spaces collapsed, case folded. Diacritics
    are kept: 'Kováč' and 'Kovac' are different names here."""
    return " ".join(unicodedata.normalize("NFC", name or "").split()).casefold()


def source_tag(key, md5):
    return "zenodo:{0}/{1}@{2}".format(RECORD, key, (md5 or "")[:12])


# --- parsing ---------------------------------------------------------------------------

def parse_docs(fh):
    """{voting_id: {meeting, number, date, title, result, tlac}} from voted_docs."""
    out = {}
    for r in csv.DictReader(fh):
        try:
            vid = int(r["voteID"])
        except (KeyError, TypeError, ValueError):
            continue
        out[vid] = {"meeting": _int(r.get("sessionNo")), "number": _int(r.get("votingNo")),
                    "date": (r.get("date_time") or "")[:10], "title": (r.get("title") or "").strip(),
                    "result": r.get("result"), "tlac": r.get("cpt")}
    return out


def _int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def parse_votings(fh):
    """(names, {voting_id: [(row index, code, club text)]}) from scraped_votings:
    one entry per member who was a member at the vote."""
    reader = csv.reader(fh)
    header = next(reader, [])
    cols = []
    for i, h in enumerate(header):
        if h.startswith("vote") and h[4:].isdigit():
            cols.append((i, int(h[4:])))
    name_col = header.index("name") if "name" in header else 1
    names, by_vote = [], {}
    for row in reader:
        if len(row) <= name_col:
            continue
        idx = len(names)
        names.append(row[name_col].strip())
        for i, vid in cols:
            cell = row[i].strip() if i < len(row) else ""
            if cell in NOT_MEMBER:
                continue
            code, _, club = cell.partition(" - ")
            if code.strip() in NOT_MEMBER:
                # '- - Klub OĽANO': the README's '-' (not a member at the
                # vote), with the club the page still printed beside it.
                continue
            by_vote.setdefault(vid, []).append((idx, code.strip(), club.strip()))
    return names, by_vote


def club_name(raw):
    """'Klub SMER - SD' -> 'SMER - SD'; the no-club group -> None, as
    tools/sk_rollcalls.parse_vote_page stored the pages' own groups.
    Anything else raises: a club we cannot read exactly is not stored."""
    if raw == NO_CLUB:
        return None
    if raw.startswith("Klub ") and raw[5:].strip():
        return raw[5:].strip()
    raise ValueError("club {0!r} not understood".format(raw))


def match_names(names, roster):
    """{row index: mp_id} for the names with exactly one roster member, and
    the gaps: {'not in the roster': [...], 'two roster members': [...]}.
    roster: [{mp_id, name}] of the term (open data)."""
    keyed = {}
    for m in roster:
        keyed.setdefault(name_key(m["name"]), set()).add(int(m["mp_id"]))
    out, missing, shared, seen = {}, [], [], {}
    for idx, name in enumerate(names):
        ids = keyed.get(name_key(name), set())
        if len(ids) == 1:
            mp_id = next(iter(ids))
            if mp_id in seen:                  # two dataset rows, one member
                shared.append(name)
                out.pop(seen[mp_id], None)
                continue
            seen[mp_id] = idx
            out[idx] = mp_id
        elif ids:
            shared.append(name)
        else:
            missing.append(name)
    return out, {"not in the term's roster": missing, "more than one roster member": shared}


def positions_for(entries, matched):
    """[{mp_id, position, club}] for one vote, or (None, reason)."""
    out, seen = [], set()
    for idx, code, club in entries:
        if idx not in matched:
            return None, "a member with a position is not matched"
        if code not in CODES:
            return None, "position code {0!r} not understood".format(code)
        try:
            club = club_name(club)
        except ValueError:
            return None, "club not understood"
        mp_id = matched[idx]
        if mp_id in seen:
            return None, "a member listed twice"
        seen.add(mp_id)
        out.append({"mp_id": mp_id, "position": code, "club": club})
    if not out:
        return None, "no positions"
    return out, None


# --- the store -------------------------------------------------------------------------

def divisions(conn, term):
    cols = ("voting_id", "term", "meeting", "number", "date", "is_secret", "positions_at",
            "areas", "agreed", "disagreed", "abstained", "not_voting", "absent")
    return {r[0]: dict(zip(cols, r)) for r in conn.execute(
        "SELECT {0} FROM sk_divisions WHERE term = ?".format(", ".join(cols)), (term,))}


def store(conn, vid, positions, today, src):
    for p in positions:
        conn.execute("INSERT OR REPLACE INTO sk_votes (voting_id, mp_id, position, club) "
                     "VALUES (?,?,?,?)", (vid, p["mp_id"], p["position"], p["club"]))
    conn.execute("UPDATE sk_divisions SET positions_at=?, positions_src=? "
                 "WHERE voting_id=? AND positions_at IS NULL", (today, src, vid))


def fill(conn, term, docs, names, by_vote, roster, today, src, since, until, dry_run=False,
         budget=None):
    """Store what passes every check. Returns a summary dict."""
    matched, name_gaps = match_names(names, roster)
    have = divisions(conn, term)
    s = {"in_window": 0, "stored": 0, "ours": 0, "already": 0, "secret": 0,
         "rejected": {}, "members": len(names), "matched": len(matched),
         "name_gaps": name_gaps, "by_year": {}, "cut": False}

    def reject(reason, vid):
        s["rejected"].setdefault(reason, []).append(vid)

    done = 0
    for vid in sorted(docs, reverse=True):
        doc = docs[vid]
        if not (since <= doc["date"] <= until):
            continue
        s["in_window"] += 1
        if budget is not None and budget.exhausted():
            s["cut"] = True
            break
        div = have.get(vid)
        if div is None:
            reject(NOT_IN_OPEN_DATA, vid)
            continue
        if (doc["meeting"] is not None and div["meeting"] is not None
                and doc["meeting"] != div["meeting"]) or \
                (doc["number"] is not None and div["number"] is not None
                 and doc["number"] != div["number"]):
            reject("meeting or vote number differs from the open data", vid)
            continue
        if div["positions_at"] is not None:
            s["already"] += 1
            continue
        if div["is_secret"]:
            s["secret"] += 1
            continue
        entries = by_vote.get(vid)
        if not entries:
            reject("no positions in the dataset", vid)
            continue
        positions, why = positions_for(entries, matched)
        if positions is None:
            reject(why, vid)
            continue
        diff = skr.check_totals(positions, div)
        if diff:
            reject("positions disagree with the open data's totals", vid)
            continue
        if not dry_run:
            store(conn, vid, positions, today, src)
        s["stored"] += 1
        year = (div["date"] or doc["date"])[:4]
        s["by_year"][year] = s["by_year"].get(year, 0) + 1
        s["ours"] += skr.on_our_ground(json.loads(div["areas"] or "[]"))
        done += 1
        if not dry_run and done % 500 == 0:
            conn.commit()
    if not dry_run:
        conn.commit()
    return s


def gap_lines(term, s):
    out = []
    for why, names in s["name_gaps"].items():
        if names:
            out.append("term {0}: {1} dataset name(s) {2}: {3}".format(
                term, len(names), why, "; ".join(sorted(names)[:SHOW_IDS])))
    for why, vids in sorted(s["rejected"].items()):
        out.append("term {0}: {1} vote(s) not stored, {2} (e.g. {3})".format(
            term, len(vids), why, ", ".join(str(v) for v in sorted(vids)[:SHOW_IDS])))
    return out


def open_data_done(conn, term):
    """True when the history backfill's open-data period for the term
    ('sk votes term-<t>') is done: every vote the open data lists is in
    sk_divisions."""
    try:
        row = conn.execute("SELECT status FROM history_backfill_progress WHERE cc = 'sk' AND "
                           "kind = 'votes' AND period = ?", ("term-{0}".format(term),)).fetchone()
    except Exception:                                   # noqa: BLE001 (no table: no backfill)
        return False
    return bool(row) and row[0] == "done"


def transient_reasons(conn, term, s):
    """The rejection reasons of this run that a rerun could clear (see
    PERMANENT GAPS above); every other gap line is the dataset's own."""
    return [why for why in s["rejected"]
            if why == NOT_IN_OPEN_DATA and not open_data_done(conn, term)]


def _gap(conn, today, detail, dry_run, log):
    log("  [gap] " + detail)
    if not dry_run:
        conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                     (today, FEED, detail))


def read_dataset(client, raw_dir, term, log=print):
    """(record, {key: (path, md5)}) for the term's two files."""
    rec = zenodo.record(client, RECORD, FEED)
    if not rec.cc_by:
        raise FetchError(zenodo.PAGE.format(RECORD), FEED, "licence", 1,
                         "the record no longer says CC BY 4.0 ({0})".format(rec.licences))
    listing = zenodo.files(client, rec.record_id, FEED)
    got = {}
    for key in (DOCS.format(term), VOTINGS.format(term)):
        if key not in listing:
            raise FetchError(zenodo.FILES.format(rec.record_id), FEED, key, 1,
                             "{0} is not in the record".format(key))
        path, _ = zenodo.fetch(client, raw_dir, FEED, rec.record_id, key,
                               listing[key]["md5"], log=log)
        got[key] = (path, listing[key]["md5"])
    return rec, got


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--term", type=int, required=True, choices=TERMS)
    ap.add_argument("--since", default="2010-01-01")
    ap.add_argument("--until", default="2024-12-31")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--budget-seconds", type=float, default=1800.0)
    ap.add_argument("--dry-run", action="store_true", help="read and check, store nothing")
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    sk_store.ensure_schema(conn)
    client = guard(HttpClient(raw_dir=args.raw_dir), FEED)
    client.set_host_throttle(zenodo.HOST, zenodo.PACE_S)
    client.set_host_throttle("www.nrsr.sk", 5.0)
    try:
        rec, files = read_dataset(client, args.raw_dir, args.term)
        roster = skr.parse_members(skr._od(client, "MP/MembersOfParliament?termNr={0}".format(
            args.term), "members-{0}".format(args.term)))
    except FetchError as exc:
        _gap(conn, today, "Zenodo voting dataset, term {0}: not read: {1}".format(
            args.term, str(exc)[:160]), args.dry_run, print)
        conn.commit()
        print("sk-zenodo-votes: term {0}: nothing read; 1 gap.".format(args.term))
        return 1
    if not args.dry_run:
        for m in roster:
            skr.store_member(conn, m, today)
        conn.commit()
    with zenodo.open_text(files[DOCS.format(args.term)][0]) as fh:
        docs = parse_docs(fh)
    with zenodo.open_text(files[VOTINGS.format(args.term)][0]) as fh:
        names, by_vote = parse_votings(fh)
    vkey = VOTINGS.format(args.term)
    s = fill(conn, args.term, docs, names, by_vote, roster, today,
             source_tag(vkey, files[vkey][1]), args.since, args.until, dry_run=args.dry_run,
             budget=drain.Budget(args.budget_seconds))
    lines = gap_lines(args.term, s)
    for line in lines:
        _gap(conn, today, line, args.dry_run, print)
    if args.dry_run:
        conn.rollback()
    else:
        conn.commit()
    print("sk-zenodo-votes: term {0} ({1}, record {2}, {3}): {4} of {5} member name(s) matched; "
          "{6} vote(s) dated {7} to {8}: {9} {10} ({11} on our ground; by year {12}), {13} "
          "already had positions, {14} secret, {15} not stored; {16} gap line(s){17}.".format(
              args.term, rec.doi, rec.record_id,
              ("v" + rec.version) if rec.version else (rec.published or "-"),
              s["matched"], s["members"],
              s["in_window"], args.since, args.until, s["stored"],
              "would be stored (dry run)" if args.dry_run else "stored", s["ours"],
              json.dumps(dict(sorted(s["by_year"].items()))), s["already"], s["secret"],
              sum(len(v) for v in s["rejected"].values()), len(lines),
              "; stopped by the time budget, the rest next run" if s["cut"] else ""))
    if lines and not s["cut"] and not transient_reasons(conn, args.term, s):
        print(hb.permanent_line(len(lines), "names the term's roster lacks or holds twice, "
                                            "votes the dataset and the open data disagree on"))
    conn.close()
    if s["cut"] or lines:
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
