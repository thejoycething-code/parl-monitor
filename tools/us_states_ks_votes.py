#!/usr/bin/env python3
"""Kansas roll calls by name, from the Legislature's own vote pages (20
December 2026; Chris: "work on scoring them and all of the other issues").

    python3 tools/us_states_ks_votes.py                 # every held Kansas vote
    python3 tools/us_states_ks_votes.py --dry-run       # match and say, store nothing

WHY. Open States gives Kansas no votes; tools/us_states_direct.py reads the
KLISS API, whose bill history prints each final action's tally ("Final Action
- Passed; Yea: 120 Nay: 0") and no names, so 92 Kansas roll calls (62 on our
ground) were totals only and counted for nobody. The Legislature's redesigned
site (2026) lists every recorded vote of the biennium,

    /b2025_26/votes/fragment/?q=SB244&page=N    (the list, ten to a page)
    /b2025_26/vote/?apn=b2025_26/.../vote_records/0132_SB244.odt

and each vote page names every member with Yea, Nay or Absent (and the rest),
linking each to a legislator page /b2025_26/legislators/rep_<surname>_<given>_1/.

THE LINK, by the record's own facts: a stored vote takes a listed vote of the
same bill, chamber and day whose printed tally is the same Yea and Nay; more or
fewer than one such vote is a gap, never a guess. The names are stored as
"<given> <surname>" from the legislator link and linked to uss_people by
tools/us_states.link_named_voters (exact first and last name). positions_ok
is set as for every source (src/us_states_store.positions_state). The KLISS
reader never wipes the names (tools/us_states.store_vote keeps a vote's names
when a source gives totals only). A name whose surname only one sitting member
of the chamber carries is linked on that surname (the page prints "Rep.
Anderson", with an initial where two share one), recorded in uss_vote_links
as 'ks-vote-page:surname' so it can be undone; nicknames ("Mike" for Michael)
are why the exact-name linker alone left a fifth unlinked.
"""

from __future__ import annotations

import argparse
import datetime
import html as htmlmod
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, us_states_store as uss  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
import us_states  # noqa: E402

FEED = "us-states-ks-votes"
SITE = "https://www.kslegislature.gov"
LIST = SITE + "/{0}/votes/fragment/?q={1}&page={2}"
MAX_PAGES = 20
ROW = re.compile(r"<tr\b.*?</tr>", re.S)
VOTE_LINK = re.compile(r'href="(/b\d{4}_\d{2}/vote/\?apn=[^"]+)"')
TALLY = re.compile(r"(\d+)\s*[–-]\s*(\d+)\s*$")
MEMBER = re.compile(r'<li class="vote-member[^"]*"\s+data-status="([^"]*)"\s+data-name="([^"]*)"(.*?)</li>', re.S)
LEG_LINK = re.compile(r'href="/b\d{4}_\d{2}/legislators/(rep|sen)_([a-z0-9_]+?)_\d+/"')
OPTION = {"yea": "yes", "nay": "no"}


def biennium(session):
    """'2025-2026' -> 'b2025_26'."""
    m = re.match(r"(\d{4})-(\d{4})$", session or "")
    return "b{0}_{1}".format(m.group(1), m.group(2)[2:]) if m else None


def text(fragment):
    return " ".join(htmlmod.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def listing_rows(page, ident):
    """[{date, chamber, ident, action, yes, no, url}] from one list page."""
    out = []
    for r in ROW.findall(page or ""):
        link = VOTE_LINK.search(r)
        if not link:
            continue
        cells = [text(c) for c in re.findall(r"<td\b.*?</td>", r, re.S)]
        words = text(r)
        m = re.search(r"([A-Z][a-z]{2}) (\d{1,2}), (\d{4}) (House|Senate) ([A-Z]+ \d+) (.*)$", words)
        if not m:
            continue
        try:
            day = datetime.datetime.strptime("{0} {1} {2}".format(m.group(1), m.group(2), m.group(3)),
                                             "%b %d %Y").date().isoformat()
        except ValueError:
            continue
        rest = m.group(6)
        t = TALLY.search(rest)
        if not t or m.group(5).replace(" ", "") != ident:
            continue
        out.append({"date": day, "chamber": "lower" if m.group(4) == "House" else "upper",
                    "ident": m.group(5), "action": rest[:t.start()].strip(" ;"),
                    "yes": int(t.group(1)), "no": int(t.group(2)),
                    "url": SITE + htmlmod.unescape(link.group(1)), "cells": cells})
    return out


def vote_people(page):
    """[(name, option, surname)] from one vote page, in its order."""
    out = []
    for status, surname, rest in MEMBER.findall(page or ""):
        rest = rest.split(">", 1)[-1]            # the rest of the <li ...> tag's attributes
        link = LEG_LINK.search(rest)
        name = text(re.sub(r"<span class=\"vote-(?:status|party)[^>]*>.*?</span>", " ", rest, flags=re.S))
        name = re.sub(r"^(?:Rep|Sen)\.\s*", "", name)
        if link:
            slug = link.group(2).split("_")
            fam = (surname or "").lower().replace("-", " ").split()
            if fam and slug[:len(fam)] == fam and len(slug) > len(fam):
                given = " ".join(w.capitalize() for w in slug[len(fam):])
                name = "{0} {1}".format(given, name.split(". ")[-1] if ". " in name else name)
        out.append((name, OPTION.get(status.lower(), status.lower() or "other"), (surname or "").lower()))
    return out


def _fold(name):
    return " ".join(re.sub(r"[^a-z ]", " ", (name or "").lower().replace("-", " ")).split())


def surnames(conn, chamber):
    """{surname: person_id} of Kansas's sitting legislators in one chamber
    whose surname no colleague in that chamber shares."""
    got = {}
    for pid, fam in conn.execute("SELECT person_id, family_name FROM uss_people WHERE state = 'ks' "
                                 "AND chamber = ?", (chamber,)):
        got.setdefault(_fold(fam), []).append(pid)
    return {k: v[0] for k, v in got.items() if k and len(v) == 1}


def held(conn):
    """Kansas votes with no names, grouped {(session, ident): [vote]}."""
    out = {}
    for vid, sess, date, chamber, yes, no, other, ident in conn.execute(
            "SELECT v.vote_id, v.session, v.date, v.chamber, v.yes, v.no, v.other, b.identifier "
            "FROM uss_votes v JOIN uss_bills b ON b.bill_id = v.bill_id "
            "WHERE v.state = 'ks' AND COALESCE(v.positions, 0) = 0 ORDER BY v.date"):
        out.setdefault((sess, (ident or "").replace(" ", "")), []).append(
            {"vote_id": vid, "date": (date or "")[:10], "chamber": chamber, "yes": yes, "no": no,
             "other": other or 0})
    return out


def store(conn, vote, url, people, today=None):
    """Rewrite one vote's names. A name whose surname only one sitting member
    of the chamber carries is linked to that member (Kansas prints "Rep.
    Anderson" and an initial where two share it); the link is recorded in
    uss_vote_links ('ks-vote-page:surname') so it can be undone. The rest
    wait for tools/us_states.link_named_voters (exact first and last name)."""
    counts = {"yes": vote["yes"], "no": vote["no"], "other": vote["other"]}
    ok = uss.positions_state(counts, [p[1] for p in people])
    conn.execute("UPDATE uss_votes SET url = ?, positions = ?, positions_ok = ? WHERE vote_id = ?",
                 (url, len(people), ok, vote["vote_id"]))
    conn.execute("DELETE FROM uss_vote_people WHERE vote_id = ?", (vote["vote_id"],))
    conn.execute("DELETE FROM uss_vote_links WHERE vote_id = ?", (vote["vote_id"],))
    by_surname = surnames(conn, vote["chamber"])
    today = today or datetime.date.today().isoformat()
    for i, (name, option, surname) in enumerate(people):
        pid = by_surname.get(_fold(surname))
        conn.execute("INSERT INTO uss_vote_people (vote_id, seq, voter_name, person_id, option) "
                     "VALUES (?,?,?,?,?)", (vote["vote_id"], i, name, pid, option))
        if pid:
            conn.execute("INSERT OR REPLACE INTO uss_vote_links (vote_id, seq, person_id, kind, linked_on) "
                         "VALUES (?,?,?,?,?)", (vote["vote_id"], i, pid, "ks-vote-page:surname", today))
    return ok


def run(conn, client, dry_run=False, log=print):
    stats = {"held": 0, "matched": 0, "stored": 0, "trusted": 0, "gaps": 0}
    for (sess, ident), votes in held(conn).items():
        stats["held"] += len(votes)
        bien = biennium(sess)
        if not bien:
            stats["gaps"] += len(votes)
            continue
        listed = []
        try:
            for n in range(1, MAX_PAGES + 1):
                page = client.get_text(LIST.format(bien, ident, n), FEED, "ks-votes-{0}-{1}-{2}".format(bien, ident, n),
                                       headers={"HX-Request": "true"})
                got = listing_rows(page, ident)
                listed += got
                if len(got) < 10 or "Next" not in text(page)[-300:]:
                    break
        except FetchError as exc:
            log("  [gap] KS {0} {1}: vote list not read ({2})".format(sess, ident, exc))
            stats["gaps"] += len(votes)
            continue
        for v in votes:
            same = [r for r in listed if r["date"] == v["date"] and r["chamber"] == v["chamber"]
                    and (r["yes"], r["no"]) == (v["yes"], v["no"])]
            same = list({r["url"]: r for r in same}.values())
            if len(same) != 1:
                log("  [gap] KS {0} {1} {2} {3}-{4}: {5} listed vote(s) match".format(
                    ident, v["date"], v["chamber"], v["yes"], v["no"], len(same)))
                stats["gaps"] += 1
                continue
            stats["matched"] += 1
            if dry_run:
                continue
            try:
                page = client.get_text(same[0]["url"], FEED, "ks-vote-{0}".format(v["vote_id"].split("/")[-1]))
            except FetchError as exc:
                log("  [gap] KS {0} {1}: vote page not read ({2})".format(ident, v["date"], exc))
                stats["gaps"] += 1
                continue
            people = vote_people(page)
            if not people:
                stats["gaps"] += 1
                continue
            ok = store(conn, v, same[0]["url"], people)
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
    print("us-states KS votes: {0}".format(stats))
    if stats["gaps"]:
        db.record_gap(conn, FEED, "{0} Kansas roll call(s) not matched to a vote page".format(stats["gaps"]))
        conn.commit()
    conn.close()
    return 3 if stats["gaps"] else 0


if __name__ == "__main__":
    sys.exit(main())
