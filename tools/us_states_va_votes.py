#!/usr/bin/env python3
"""Virginia roll calls held as totals only, named from LIS's public vote pages (22 December 2026).

Open States lists 267 Virginia roll calls on our ground (2017-2019 sessions) with a tally and no names. Each
links LIS's old vote page (lis.virginia.gov/cgi-bin/legp604.exe?181+vot+H0802V0031+HB1218, over plain
HTTP), which is read over HTTPS from the legacy LIS host:

    https://legacylis.virginia.gov/cgi-bin/legp604.exe?181+vot+H0802V0031+HB1218

whose text reads "YEAS--Habeeb, Kilgore, Campbell, Miyares--4. NAYS--Toscano, Bourne--2. ABSTENTIONS--0.
NOT VOTING--Leftwich, Hope--2." Lists are split at commas, and a piece with a full stop ("Robert B.", "J.L.")
is joined to the surname before it, as LIS names members who share one ("Bell, Robert B."). The Yes and No
lists must give the tally Open States holds. Names are stored as LIS prints them, as Open States stores
Virginia's, and each gets the person Open States gives that name in the same session and chamber, or the
state's one legislator of that surname in the chamber; otherwise it is kept unlinked. Nothing is deleted.

    python3 tools/us_states_va_votes.py [--dry-run]       # exit 3: some not matched (gaps, not failures)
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

FEED = "us-states-va-votes"
LEGACY = "https://legacylis.virginia.gov/cgi-bin/"
LIST = re.compile(r"(YEAS|NAYS|ABSTENTIONS|RULE 36|NOT VOTING)--(?:(\d+)\.|((?:(?!--).)*?)--(\d+)\.)")
OPTION = {"YEAS": "yes", "NAYS": "no", "ABSTENTIONS": "abstain", "RULE 36": "rule 36", "NOT VOTING": "not voting"}


def page_url(url):
    m = re.search(r"/cgi-bin/(legp604\.exe\?.+)$", url or "")
    return LEGACY + m.group(1) if m else None


def page_text(page_html):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", page_html or "")).split())


def split_names(text, known=()):
    """LIS's comma list as member labels: "Bell, Robert B., Bell, Richard P., Ward" -> three."""
    out = []
    for piece in [p.strip() for p in (text or "").split(",") if p.strip()]:
        if out and ("." in piece or "{0}, {1}".format(out[-1], piece) in known):
            out[-1] = "{0}, {1}".format(out[-1], piece)
        else:
            out.append(piece)
    return out


def lists(text, known=()):
    """{option: [labels]} and {option: count} from a vote page's text."""
    names, counts = {}, {}
    for m in LIST.finditer(text):
        o = OPTION[m.group(1)]
        names[o] = split_names(m.group(3) or "", known)
        counts[o] = int(m.group(2) or m.group(4))
    return names, counts


def held(conn):
    for vid, session, chamber, yes, no, other, url in conn.execute(
            "SELECT vote_id, session, chamber, yes, no, other, url FROM uss_votes "
            "WHERE state = 'va' AND COALESCE(positions, 0) = 0 AND COALESCE(yes, 0) + COALESCE(no, 0) > 0 "
            "ORDER BY date").fetchall():
        yield {"vote_id": vid, "session": str(session or ""), "chamber": chamber, "yes": yes or 0, "no": no or 0,
               "other": other or 0, "url": url}


def people_index(conn):
    seen, family = {}, {}
    for session, chamber, name, pid in conn.execute(
            "SELECT v.session, v.chamber, p.voter_name, p.person_id FROM uss_vote_people p "
            "JOIN uss_votes v ON v.vote_id = p.vote_id WHERE v.state = 'va' AND p.person_id IS NOT NULL"):
        seen.setdefault((str(session), chamber, name.strip()), set()).add(pid)
    for pid, fam, chamber in conn.execute("SELECT person_id, family_name, chamber FROM uss_people WHERE state = 'va'"):
        if fam:
            family.setdefault((chamber, fam.strip().lower()), set()).add(pid)
    return seen, family


def person_for(index, vote, name):
    seen, family = index
    for hits in (seen.get((vote["session"], vote["chamber"], name)),
                 family.get((vote["chamber"], name.lower())) if "," not in name else None):
        if hits and len(hits) == 1:
            return next(iter(hits))
        if hits:
            return None
    return None


def rows_for(text, vote, known):
    names, counts = lists(text, known)
    if (counts.get("yes"), counts.get("no")) != (vote["yes"], vote["no"]):
        return None
    if any(len(names.get(o, [])) != counts.get(o, 0) for o in counts):
        return None
    return [(n, o) for o in ("yes", "no", "abstain", "rule 36", "not voting") for n in names.get(o, [])]


def run(conn, client, dry_run=False, log=print):
    stats = {"held": 0, "matched": 0, "stored": 0, "trusted": 0, "gaps": 0}
    index = people_index(conn)
    known = {k[2] for k in index[0] if "," in k[2]}
    for v in held(conn):
        stats["held"] += 1
        url = page_url(v["url"])
        if not url:
            stats["gaps"] += 1
            continue
        try:
            text = page_text(client.get_text(url, FEED, "va-vote-" + re.sub(r"[^\w]+", "-", url.split("?", 1)[1])))
        except FetchError as exc:
            log("  [gap] VA {0}: page not read ({1})".format(url, exc))
            stats["gaps"] += 1
            continue
        rows = rows_for(text, v, known)
        if not rows or not uss.positions_state({"yes": v["yes"], "no": v["no"], "other": v["other"]},
                                               [r[1] for r in rows]):
            log("  [gap] VA {0}: lists don't give the tally {1}-{2}".format(url, v["yes"], v["no"]))
            stats["gaps"] += 1
            continue
        stats["matched"] += 1
        if dry_run:
            continue
        ok = uss.positions_state({"yes": v["yes"], "no": v["no"], "other": v["other"]}, [r[1] for r in rows])
        conn.execute("UPDATE uss_votes SET positions = ?, positions_ok = ? WHERE vote_id = ?",
                     (len(rows), ok, v["vote_id"]))
        conn.execute("DELETE FROM uss_vote_people WHERE vote_id = ?", (v["vote_id"],))
        for i, (name, option) in enumerate(rows):
            conn.execute("INSERT INTO uss_vote_people (vote_id, seq, voter_name, person_id, option) "
                         "VALUES (?,?,?,?,?)", (v["vote_id"], i, name, person_for(index, v, name), option))
        conn.commit()
        stats["stored"] += 1
        stats["trusted"] += 1 if ok else 0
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
    print("us-states VA votes: {0}".format(stats))
    if stats["gaps"]:
        db.record_gap(conn, FEED, "{0} Virginia roll call(s) not named from LIS".format(stats["gaps"]))
        conn.commit()
    conn.close()
    return 3 if stats["gaps"] else 0


if __name__ == "__main__":
    sys.exit(main())
