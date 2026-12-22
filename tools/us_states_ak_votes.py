#!/usr/bin/env python3
"""Alaska roll calls held as totals only, named from the House and Senate Journals (22 December 2026).

Open States lists 112 Alaska floor roll calls on our ground (2020-2024) with a tally and no names: its
motion reads "(H) AM NO 11 ADOPTED Y21 N18 E1" and its link points into the Journal on akleg.gov:

    https://www.akleg.gov/basis/Journal/Pages/32?Chamber=H&Bill=HB76&Page=00445#AM11

That page serves the day's Journal, whose roll calls read

    Amendment No. 11
    YEAS:  21   NAYS:  18   EXCUSED:  1   ABSENT:  0
    Yeas:  Cronk, Eastman, Gillham, ...
    Nays:  Claman, Drummond, ...

A vote's roll call is the one with its Yes, No and other counts, narrowed by the amendment number its
motion names and then by the Journal page of its link (that page or the next); one only, or it is a gap.
Names are stored as the Journal prints them (surnames), as Open States stores Alaska's, and each is given
the person Open States gives that surname in the same Legislature and chamber, or the state's one
legislator of that surname in the chamber; otherwise it is kept unlinked. The lists must add up to the
tally exactly. Nothing is deleted: a held vote has no names to replace.

    python3 tools/us_states_ak_votes.py [--dry-run]       # exit 3: some not matched (gaps, not failures)
"""

from __future__ import annotations

import argparse
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, us_states_store as uss  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
import us_states  # noqa: E402

FEED = "us-states-ak-votes"
TALLY = re.compile(r"YEAS:\s+(\d+|-)\s+NAYS:\s+(\d+|-)\s+EXCUSED:\s+(\d+|-)\s+ABSENT:\s+(\d+|-)")
SECTION = re.compile(r"^(Yeas|Nays|Excused|Absent):\s*(.*)$")
OPTION = {"Yeas": "yes", "Nays": "no", "Excused": "excused", "Absent": "absent"}
RUNNING_HEAD = re.compile(r"^(?:\d{4}-\d{2}-\d{2}\s+(?:House|Senate) Journal|Page \d{3,5})\s*$")
PAGE = re.compile(r"^Page (\d{3,5})\s*$", re.M)
PAGE_URL = re.compile(r"/Journal/Pages/(\d+)\?[^#]*?Page=(\d+)")
AMEND = re.compile(r"\bAM (?:NO )?(\d+)(?: TO AM (?:NO )?(\d+))?")


def journal_text(page_html):
    """The Journal's text with tags gone (line breaks kept)."""
    return html.unescape(re.sub(r"<[^>]+>", "", page_html or "")).replace("\r", "")


def count(s):
    return 0 if s == "-" else int(s)


def roll_calls(text):
    """[{tally: (yes, no, excused, absent), page, header, lists: {option: [names]}}] from a Journal day."""
    pages = [(m.start(), int(m.group(1))) for m in PAGE.finditer(text)]
    out = []
    for m in TALLY.finditer(text):
        page = next((p for s, p in reversed(pages) if s < m.start()), None)
        header = [ln.strip() for ln in text[max(0, m.start() - 400):m.start()].splitlines() if ln.strip()][-4:]
        lists, current, started, stray = {}, None, False, 0
        for line in text[m.end():].splitlines()[1:]:
            ln = line.strip()
            if RUNNING_HEAD.match(ln):
                continue
            if not ln:
                if not (current and lists[current] and lists[current][-1].rstrip().endswith(",")):
                    current = None       # a list ends at a blank line, unless it broke across a page
                continue
            s = SECTION.match(ln)
            if s:
                current, started = OPTION[s.group(1)], True
                lists.setdefault(current, []).append(s.group(2))
            elif current:
                lists[current].append(ln)
            else:
                stray += 1
                if started or stray > 2:
                    break
        names = {o: [n.strip() for n in ", ".join(v).split(",") if n.strip()] for o, v in lists.items()}
        out.append({"tally": tuple(count(g) for g in m.groups()), "page": page, "header": " ".join(header),
                    "lists": names})
    return out


def pick(calls, vote, page):
    """The one roll call for a held vote, or None."""
    same = [c for c in calls if c["tally"][:2] == (vote["yes"], vote["no"])
            and c["tally"][2] + c["tally"][3] == vote["other"]]
    m = AMEND.search(vote["motion"])
    if m and len(same) > 1:
        want = "Amendment No. {0}".format(m.group(1)) + (" to Amendment No. {0}".format(m.group(2)) if m.group(2) else "")
        same = [c for c in same if want in c["header"] and (m.group(2) or " to Amendment" not in c["header"])]
    if len(same) > 1 and page:
        on = [c for c in same if c["page"] == page] or [c for c in same if c["page"] == page + 1]
        same = on
    return same[0] if len(same) == 1 else None


def people(call):
    """[(name, option)] when the lists add up to the roll call's own tally, else None."""
    y, n, e, a = call["tally"]
    got = call["lists"]
    if (len(got.get("yes", [])), len(got.get("no", [])), len(got.get("excused", [])), len(got.get("absent", []))) \
            != (y, n, e, a):
        return None
    return [(name, option) for option in ("yes", "no", "excused", "absent") for name in got.get(option, [])]


def held(conn):
    out = {}
    for vid, session, date, chamber, yes, no, other, motion, url in conn.execute(
            "SELECT vote_id, session, date, chamber, yes, no, other, motion, url FROM uss_votes "
            "WHERE state = 'ak' AND COALESCE(positions, 0) = 0 AND COALESCE(yes, 0) + COALESCE(no, 0) > 0 "
            "ORDER BY date"):
        page_url = (url or "").split("#")[0]
        m = PAGE_URL.search(page_url)
        out.setdefault(page_url, []).append({
            "vote_id": vid, "session": str(session or ""), "chamber": chamber, "yes": yes or 0, "no": no or 0,
            "other": other or 0, "motion": " ".join((motion or "").split()), "page": int(m.group(2)) if m else None})
    return out


def people_index(conn):
    """{(session, chamber, surname): {person_id}} from Alaska names Open States has already linked, and
    {(chamber, surname): {person_id}} from the state's legislators."""
    seen, family = {}, {}
    for session, chamber, name, pid in conn.execute(
            "SELECT v.session, v.chamber, p.voter_name, p.person_id FROM uss_vote_people p "
            "JOIN uss_votes v ON v.vote_id = p.vote_id WHERE v.state = 'ak' AND p.person_id IS NOT NULL"):
        seen.setdefault((str(session), chamber, name.strip().lower()), set()).add(pid)
    for pid, fam, chamber in conn.execute(
            "SELECT person_id, family_name, chamber FROM uss_people WHERE state = 'ak'"):
        if fam:
            family.setdefault((chamber, fam.strip().lower()), set()).add(pid)
    return seen, family


def person_for(index, vote, name):
    seen, family = index
    for hits in (seen.get((vote["session"], vote["chamber"], name.lower())),
                 family.get((vote["chamber"], name.lower()))):
        if hits and len(hits) == 1:
            return next(iter(hits))
        if hits:
            return None
    return None


def store(conn, vote, rows, index):
    counts = {"yes": vote["yes"], "no": vote["no"], "other": vote["other"]}
    ok = uss.positions_state(counts, [r[1] for r in rows])
    conn.execute("UPDATE uss_votes SET positions = ?, positions_ok = ? WHERE vote_id = ?",
                 (len(rows), ok, vote["vote_id"]))
    conn.execute("DELETE FROM uss_vote_people WHERE vote_id = ?", (vote["vote_id"],))
    for i, (name, option) in enumerate(rows):
        conn.execute("INSERT INTO uss_vote_people (vote_id, seq, voter_name, person_id, option) "
                     "VALUES (?,?,?,?,?)", (vote["vote_id"], i, name, person_for(index, vote, name), option))
    return ok


def run(conn, client, dry_run=False, log=print):
    stats = {"held": 0, "matched": 0, "stored": 0, "trusted": 0, "gaps": 0}
    index = people_index(conn)
    for url, votes in held(conn).items():
        stats["held"] += len(votes)
        if not PAGE_URL.search(url):
            stats["gaps"] += len(votes)
            continue
        m = PAGE_URL.search(url)
        try:
            text = journal_text(client.get_text(url, FEED, "ak-journal-{0}-{1}".format(m.group(1), m.group(2))))
        except FetchError as exc:
            log("  [gap] AK {0}: Journal not read ({1})".format(url, exc))
            stats["gaps"] += len(votes)
            continue
        calls = roll_calls(text)
        for v in votes:
            call = pick(calls, v, v["page"])
            rows = people(call) if call else None
            if not rows or not uss.positions_state({"yes": v["yes"], "no": v["no"], "other": v["other"]},
                                                   [r[1] for r in rows]):
                log("  [gap] AK {0} {1}: {2}".format(url, v["motion"][:50],
                                                     "no one roll call" if not call else "lists don't add up"))
                stats["gaps"] += 1
                continue
            stats["matched"] += 1
            if dry_run:
                continue
            ok = store(conn, v, rows, index)
            stats["stored"] += 1
            stats["trusted"] += 1 if ok else 0
        conn.commit()
    if not dry_run:
        stats["linked"] = us_states.link_named_voters(conn)
        conn.commit()
    return stats


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    stats = run(conn, HttpClient(raw_dir=args.raw_dir), args.dry_run)
    print("us-states AK votes: {0}".format(stats))
    if stats["gaps"]:
        db.record_gap(conn, FEED, "{0} Alaska roll call(s) not named from the Journal".format(stats["gaps"]))
        conn.commit()
    conn.close()
    return 3 if stats["gaps"] else 0


if __name__ == "__main__":
    sys.exit(main())
