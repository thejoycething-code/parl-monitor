#!/usr/bin/env python3
"""Link state positions to past legislators, from Open States' people repository.

    python3 tools/us_states_past_people.py                 # fetch, store, link
    python3 tools/us_states_past_people.py --dry-run       # fetch and count; link nothing
    python3 tools/us_states_past_people.py --tarball x.tar.gz   # an archived copy, no fetch

25 November 2026 (the coordinator, on Chris's "keep things moving"): before
2021 about 29% of the states' positions had no person. The older bulk files
give a voter's name ('JONES', 'Carter, G.', 'BROOKS of Lewiston') with no
id, and the weekly's name link (us_states.link_named_voters) knows only
the legislators sitting now. Open States publishes everyone who has held a
seat (github.com/openstates/people, CC0): data/<st>/legislature/*.yml (sitting)
and data/<st>/retired/*.yml, each with its ocd-person id, names,
other_names and roles (type upper/lower/legislature, start and end dates).

  * ONE REQUEST: the repository's tarball (codeload.github.com, which has no
    robots.txt), through src/http.py, archived to data/raw before it is read.
  * STORED: the retired legislators in uss_people_past (the sitting ones are
    the weekly's uss_people); their roles as JSON.
  * LINKED: an unlinked position (person_id NULL) gets a person only when
    exactly one legislator matches: same state; held a seat in the vote's
    chamber on the vote's date (either chamber when the vote names none);
    the surname matches; and, when the file gives one, the first name (or
    nickname) or the initial matches too. A surname alone is how the older
    files name members, so it counts when it is unique among those sitting
    that day. Anything ambiguous stays unlinked.
  * NEVER changes a position's option or any other column, and never deletes:
    the only write to uss_vote_people is person_id where it is NULL.
  * RECORDED: every link it makes is a row of uss_vote_links (the match kind,
    the day), so --undo surname (or initial, 'full name', all) resets exactly
    those positions' person_id to NULL and nothing else.

Exit 0, or 1 when the tarball could not be fetched or read (a gap).
Separation guarantee: writes uss_people_past, uss_vote_people.person_id
(NULL rows only), gaps and its own source_runs row.
"""

from __future__ import annotations

import argparse
import datetime
import io
import json
import os
import re
import sys
import tarfile
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import yaml  # noqa: E402

from src import db, us_states_store as uss  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "us-states-people"
TARBALL = "https://codeload.github.com/openstates/people/tar.gz/refs/heads/main"
CHAMBERS = ("upper", "lower", "legislature")
SUFFIXES = {"jr", "sr", "ii", "iii", "iv", "v"}
_PATH = re.compile(r"^[^/]+/data/([a-z]{2})/(legislature|retired)/[^/]+\.ya?ml$")

def fold(text):
    t = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", t).strip()


def _words(text):
    return [w for w in re.split(r"[^a-z'\-]+", fold(text)) if w and w not in SUFFIXES]


def parse_voter(name):
    """(surname, first) from a file's voter name; first is a word, a
    one-letter initial, or None. 'Carter, G.' -> ('carter', 'g');
    'BROOKS of Lewiston' -> ('brooks', None); 'Luz Rivas' -> ('rivas', 'luz')."""
    n = fold(name)
    n = re.sub(r"\s+of\s+[a-z .'\-]+$", "", n)            # Maine: 'BROOKS of Lewiston'
    paren = re.search(r"\(([^)]*)\)", n)              # South Dakota: 'Otten (Herman)'
    n = re.sub(r'"[^"]*"|\([^)]*\)', " ", n)
    if paren and "," not in n and _words(paren.group(1)) and len(_words(n)) == 1:
        return _words(n)[0], _words(paren.group(1))[0]
    if "," in n:
        last, rest = n.split(",", 1)
        rest_words = _words(rest)
        last_words = _words(last)
        if not last_words:
            return None, None
        return " ".join(last_words), (rest_words[0] if rest_words else None)
    words = _words(n)
    if not words:
        return None, None
    if len(words) == 1:
        return words[0], None
    return words[-1], words[0]


def _person_keys(name, given, family, others):
    surnames, firsts = set(), set()
    for full in [name] + list(others or []):
        w = _words(re.sub(r'"[^"]*"', " ", full or ""))
        if w:
            surnames.add(w[-1])
            firsts.add(w[0])
        for nick in re.findall(r'"([^"]+)"', full or ""):
            firsts.update(_words(nick)[:1])
    if family:
        fw = _words(family)
        if fw:
            surnames.add(" ".join(fw))
            surnames.add(fw[-1])
    if given:
        gw = _words(re.sub(r'"[^"]*"', " ", given))
        firsts.update(gw[:1])
        for nick in re.findall(r'"([^"]+)"', given):
            firsts.update(_words(nick)[:1])
    return surnames, firsts


def person_from_yaml(doc, st):
    """{person_id, state, name, given_name, family_name, other_names, roles,
    surnames, firsts} for a legislator of `st`, or None."""
    if not isinstance(doc, dict) or not str(doc.get("id", "")).startswith("ocd-person/"):
        return None
    juris = "ocd-jurisdiction/country:us/state:{0}/government".format(st)
    roles = []
    for r in doc.get("roles") or []:
        if not isinstance(r, dict) or r.get("type") not in CHAMBERS:
            continue
        if r.get("jurisdiction") and r["jurisdiction"] != juris:
            continue
        roles.append({"type": r["type"], "district": str(r.get("district") or ""),
                      "start_date": str(r.get("start_date") or ""),
                      "end_date": str(r.get("end_date") or "")})
    if not roles:
        return None
    others = [o.get("name") for o in doc.get("other_names") or [] if isinstance(o, dict) and o.get("name")]
    surnames, firsts = _person_keys(doc.get("name"), doc.get("given_name"), doc.get("family_name"), others)
    return {"person_id": doc["id"], "state": st, "name": doc.get("name"),
            "given_name": doc.get("given_name"), "family_name": doc.get("family_name"),
            "other_names": others, "roles": roles, "surnames": surnames, "firsts": firsts}


def read_tarball(raw):
    """(sitting, retired): lists of people from the repository's tarball."""
    sitting, retired = [], []
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as tar:
        for m in tar:
            hit = _PATH.match(m.name) if m.isfile() else None
            if not hit or hit.group(1) not in uss.STATES:
                continue
            try:
                doc = yaml.safe_load(tar.extractfile(m).read().decode("utf-8"))
            except (yaml.YAMLError, UnicodeDecodeError):
                continue
            p = person_from_yaml(doc, hit.group(1))
            if p:
                (sitting if hit.group(2) == "legislature" else retired).append(p)
    return sitting, retired


def _lo(d):
    return (d + "-01-01")[:10] if len(d) == 4 else (d + "-01")[:10] if len(d) == 7 else d[:10]


def _hi(d):
    return (d + "-12-31")[:10] if len(d) == 4 else (d + "-28")[:10] if len(d) == 7 else d[:10]


def in_seat(person, chamber, date):
    for r in person["roles"]:
        if chamber and r["type"] != chamber:
            continue
        if r["start_date"] and _lo(r["start_date"]) > date:
            continue
        if r["end_date"] and _hi(r["end_date"]) < date:
            continue
        return True
    return False


def match(people, state, chamber, date, voter):
    """(person_id, kind) for the one legislator the voter can be, else (None, why)."""
    last, first = parse_voter(voter)
    if not last or not date:
        return None, "unreadable"
    chamber = chamber if chamber in CHAMBERS else None
    hits = [p for p in people.get(state, ()) if last in p["surnames"] and in_seat(p, chamber, date)]
    kind = "surname"
    if first and len(first) > 1:
        hits = [p for p in hits if first in p["firsts"]]
        kind = "full name"
    elif first:
        hits = [p for p in hits if any(f.startswith(first) for f in p["firsts"])]
        kind = "initial"
    if len(hits) == 1:
        return hits[0]["person_id"], kind
    return None, "ambiguous" if hits else "no match"


def store_retired(conn, retired, today):
    for p in retired:
        conn.execute(
            "INSERT INTO uss_people_past (person_id, state, name, given_name, family_name, "
            "other_names, roles, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(person_id) DO UPDATE SET state=excluded.state, name=excluded.name, "
            "given_name=excluded.given_name, family_name=excluded.family_name, "
            "other_names=excluded.other_names, roles=excluded.roles, last_seen=excluded.last_seen",
            (p["person_id"], p["state"], p["name"], p["given_name"], p["family_name"],
             json.dumps(p["other_names"]), json.dumps(p["roles"]), today, today))


LINK_KIND = "past-people:"


def link(conn, people, dry_run=False, today=None):
    """Link every unlinked position that has one match. Returns ({kind: n}, {why: n})."""
    linked, left = {}, {}
    rows = conn.execute(
        "SELECT p.vote_id, p.seq, p.voter_name, v.state, v.chamber, substr(v.date, 1, 10) "
        "FROM uss_vote_people p JOIN uss_votes v ON v.vote_id = p.vote_id "
        "WHERE p.person_id IS NULL").fetchall()
    for vote_id, seq, voter, st, chamber, date in rows:
        pid, kind = match(people, st, chamber, date, voter)
        if not pid:
            left[kind] = left.get(kind, 0) + 1
            continue
        linked[kind] = linked.get(kind, 0) + 1
        if not dry_run:
            cur = conn.execute("UPDATE uss_vote_people SET person_id=? WHERE vote_id=? AND seq=? "
                               "AND person_id IS NULL", (pid, vote_id, seq))
            if cur.rowcount:
                conn.execute("INSERT OR REPLACE INTO uss_vote_links (vote_id, seq, person_id, "
                             "kind, linked_on) VALUES (?,?,?,?,?)",
                             (vote_id, seq, pid, LINK_KIND + kind, today or ""))
    return linked, left


def undo(conn, kind):
    """Reset person_id to NULL for exactly the positions this tool linked
    with `kind` ('surname', 'initial', 'full name', or 'all'), where the
    person is still the one it set; drop their records. Returns how many."""
    where, args = ("kind LIKE ?", (LINK_KIND + "%",)) if kind == "all" else \
        ("kind = ?", (LINK_KIND + kind,))
    rows = conn.execute("SELECT vote_id, seq, person_id FROM uss_vote_links WHERE " + where,
                        args).fetchall()
    n = 0
    for vote_id, seq, pid in rows:
        n += conn.execute("UPDATE uss_vote_people SET person_id=NULL WHERE vote_id=? AND seq=? "
                          "AND person_id=?", (vote_id, seq, pid)).rowcount
        conn.execute("DELETE FROM uss_vote_links WHERE vote_id=? AND seq=?", (vote_id, seq))
    return n


def unlinked_by_year(conn):
    return conn.execute(
        "SELECT substr(v.date, 1, 4) y, COUNT(*), SUM(p.person_id IS NULL) FROM uss_vote_people p "
        "JOIN uss_votes v ON v.vote_id = p.vote_id GROUP BY y ORDER BY y DESC").fetchall()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--tarball", help="read this local copy of the tarball instead of fetching")
    ap.add_argument("--dry-run", action="store_true", help="count what would be linked; write nothing")
    ap.add_argument("--undo", choices=("surname", "initial", "full name", "all"),
                    help="reset exactly the positions this tool linked by that kind of match")
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    uss.ensure_schema(conn)
    if args.undo:
        n = undo(conn, args.undo)
        conn.commit()
        print("us-states-people: {0} link(s) of kind {1!r} undone; person_id back to NULL".format(
            n, args.undo))
        conn.close()
        return 0
    if args.tarball:
        with open(args.tarball, "rb") as fh:
            raw = fh.read()
    else:
        try:
            raw = HttpClient(raw_dir=args.raw_dir).get_bytes(TARBALL, FEED, "people-main-tarball",
                                                              timeout=600)
        except FetchError as exc:
            print("  [gap] us-states-people: the people repository's tarball was refused ({0})".format(
                getattr(exc.cause, "code", exc.cause)))
            if not args.dry_run:
                db.record_gap(conn, FEED, "openstates/people tarball refused", today)
                conn.commit()
            return 1
    try:
        sitting, retired = read_tarball(raw)
    except (tarfile.TarError, OSError) as exc:
        print("  [gap] us-states-people: the tarball is unreadable ({0})".format(exc))
        if not args.dry_run:
            db.record_gap(conn, FEED, "openstates/people tarball unreadable", today)
            conn.commit()
        return 1
    people = {}
    for p in sitting + retired:
        people.setdefault(p["state"], []).append(p)
    print("us-states-people: {0} sitting and {1} retired legislator(s) with a seat on record, "
          "{2} state(s)".format(len(sitting), len(retired), len(people)))
    before = unlinked_by_year(conn)
    if not args.dry_run:
        store_retired(conn, retired, today)
    linked, left = link(conn, people, dry_run=args.dry_run, today=today)
    if not args.dry_run:
        conn.commit()
    after = unlinked_by_year(conn) if not args.dry_run else before
    for (y, n, u0), (_y, _n, u1) in zip(before, after):
        if y and y >= "2010":
            print("  {0}: {1} position(s); unlinked {2} ({3:.1f}%) before, {4} ({5:.1f}%) after".format(
                y, n, u0, 100.0 * u0 / n if n else 0, u1, 100.0 * u1 / n if n else 0))
    print("us-states-people: {0} {1} position(s): {2}; left unlinked: {3}".format(
        "would link" if args.dry_run else "linked", sum(linked.values()),
        ", ".join("{0} by {1}".format(v, k) for k, v in sorted(linked.items())) or "none",
        ", ".join("{0} {1}".format(v, k) for k, v in sorted(left.items())) or "none"))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
