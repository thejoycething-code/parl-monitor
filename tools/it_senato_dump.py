#!/usr/bin/env python3
"""The Senate's bills, votes and senators' positions of the 16th to 18th
legislatures (2008 to 2022), from its open data files on GitHub
(src/it_senato_dump.py, 13 December 2026; the 18th, 2018 to 2022, added 14 December).

    python3 tools/it_senato_dump.py --legislature 17 [--db PATH] [--files DIR]

Five zips a legislature, at one commit of the Senate's repository (100 MB for
the 17th), never dati.senato.it, which refuses us. The archive keeps each
file's address and checksum: a commit never changes.

KEYS are tools/it_rollcalls.py's: 'senato-16-860-2', 'S:25201', '16/S.10'.
POSITIONS are stored for votes on our ground only, and only where the names
listed are as many as the totals printed. Where an open vote's lists are a few
names short and that alone explains it, the names listed are stored and the
vote says so. A secret ballot stores who voted ('secret'), never how. Quorum
checks ('verifica numero legale') are no vote and are left out.

A senator who sits today keeps the group and date the weekly gave them: only
their earlier group spells are added. The others are dated to the
legislature's end, so they never count as sitting.

The bills carry the Senate's own titles and subjects, for both chambers'
readings, so the Camera's stored votes of the legislature are put on our
ground again by them (tools/it_stenografici.py then reads the positions owed).
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import it_rollcalls as rc  # noqa: E402
import it_stenografici  # noqa: E402
from src import db, filter as filt, it_senato_dump as sd, it_stenografici as st  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "it-senato-dump"
SOURCE = "senato: open data files"
SHORT = "senato: open data files; {0} name(s) not listed"
UNTRUSTED = "senato: open data files; names and totals differ"
QUORUM = "verifica numero legale"
# Legislatures whose composition names the senators a file leaves unnamed.
NAMED_IN = (17, 18, 19, 15, 14, 13)


def _gap(conn, today, detail):
    print("  [gap] " + detail)
    conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                 (today, FEED, detail))


def fetch(client, leg, part, folder):
    """The path of one zip, downloaded unless the folder holds it."""
    path = os.path.join(folder, "{0}-{1}.zip".format(part, leg))
    if not os.path.exists(path):
        url = sd.URL.format("{0:02d}".format(leg), part)
        raw = client.get_bytes(url, FEED, "{0}-{1}".format(part, leg), archive=False)
        if not raw.startswith(b"PK"):
            raise ValueError("{0} is not a zip".format(url))
        client.archive(json.dumps({"url": url, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})
                       .encode("utf-8"), FEED, "{0}-{1}".format(part, leg))
        with open(path, "wb") as fh:
            fh.write(raw)
    return path


def store_senators(conn, members, leg, today):
    """New senators dated to the legislature's end; a stored one keeps its
    name, group and date, and gains the earlier spells."""
    for m in members.values():
        row = conn.execute("SELECT groups FROM it_members WHERE member_key=?", (m["key"],)).fetchone()
        if row is None:
            rc.upsert_member(conn, m["key"], "senato", m["name"], m["grp"], m["groups"], st.END[leg])
            conn.execute("UPDATE it_members SET first_seen=? WHERE member_key=?", (today, m["key"]))
            continue
        held = json.loads(row[0] or "[]")
        extra = [s for s in m["groups"] if s not in held]
        if extra:
            spells = sorted(held + extra, key=lambda s: (s.get("from") or "", s.get("to") or "9999"))
            conn.execute("UPDATE it_members SET groups=? WHERE member_key=?",
                         (json.dumps(spells, ensure_ascii=False), m["key"]))
    conn.commit()


def positions(m, lists, date, members):
    """[(member, position, group then)] of one vote."""
    ballot = sd.secret(m)
    rows = sd.position_rows(lists, ballot)
    out = {k: p for k, p in rc.parse_senate_positions(rows)}
    if ballot:
        for who in lists.get("votante", ()):
            out.setdefault("S:{0}".format(who), "secret")
    return [(k, p, rc.group_on((members.get(k) or {}).get("groups"), date)) for k, p in sorted(out.items())]


def run(conn, leg, paths, tax, wl, today, labels=None, others=None):
    """Counts of what one legislature's files gave."""
    n = {"bills": 0, "votes": 0, "ground": 0, "positions": 0, "untrusted": 0, "short": 0, "quorum": 0,
         "unnamed": 0, "gaps": 0}
    readings, rows, terms = sd.bills(paths["ddl"], leg, labels)
    bills = rc.attach_subjects(rc.parse_bills(rows, leg), terms)
    for b in bills.values():
        rc.store_bill(conn, b, rc.classify_bill(tax, wl, b), today)
    n["bills"] = len(bills)
    conn.commit()
    members = rc.parse_senators(sd.senators(paths["composizione"], leg, others))
    store_senators(conn, members, leg, today)
    sitting, acts = sd.sittings(paths["sedute"]), sd.subjects_of(paths["oggetti_trattazione"])
    meta, lists = sd.votes(paths["votazioni"])
    quorum = [u for u, m in meta.items() if (m.get("tipoVotazione") or "") == QUORUM]
    for uri in quorum:
        del meta[uri]
    n["quorum"] = len(quorum)
    parsed = rc.parse_senate_votes(sd.vote_rows(meta, sitting, acts, readings))
    unnamed, months = set(), set()
    for d in sorted(parsed.values(), key=lambda d: (d["sitting"], d["number"])):
        areas = rc.store_division(conn, d, tax, wl, today)
        n["votes"] += 1
        months.add((d["date"] or "")[:7])
        if not rc.on_our_ground(areas):
            continue
        n["ground"] += 1
        m, names = meta[d["uri"]], lists.get(d["uri"], {})
        short = 0 if sd.adds_up(m, names) else sd.short_by(m, names)
        if not short and not sd.adds_up(m, names):
            n["untrusted"] += 1
            conn.execute("UPDATE it_divisions SET positions_source=? WHERE division_key=? "
                         "AND positions_fetched=0", (UNTRUSTED, d["key"]))
            continue
        got = positions(m, names, d["date"], members)
        unnamed |= {k for k, _p, _g in got if k not in members}
        rc.store_positions(conn, d["key"], got)
        conn.execute("UPDATE it_divisions SET positions_source=? WHERE division_key=?",
                     (SHORT.format(short) if short else SOURCE, d["key"]))
        n["positions"] += len(got)
        n["short"] += bool(short)
    conn.commit()
    n["unnamed"] = len(unnamed)
    if unnamed:
        _gap(conn, today, "{0}th: {1} senator number(s) named in no composition file: {2}".format(
            leg, len(unnamed), ", ".join(sorted(unnamed)[:10])))
    if n["untrusted"]:
        _gap(conn, today, "{0}th: {1} vote(s) on our ground whose names and totals differ; their positions "
             "not stored".format(leg, n["untrusted"]))
    holes = silent_months(sitting.values(), months)
    if holes:
        _gap(conn, today, "{0}th: the Senate's files hold no vote of {1}".format(leg, ", ".join(holes)))
    n["gaps"] = bool(unnamed) + bool(n["untrusted"]) + bool(holes)
    conn.commit()
    return n


BUSY = 8    # sittings in a month that surely voted


def silent_months(sittings, voted):
    """Months with BUSY sittings or more and no vote: a hole in the files."""
    count = {}
    for _number, date in sittings:
        count[(date or "")[:7]] = count.get((date or "")[:7], 0) + 1
    return sorted(m for m, c in count.items() if m and c >= BUSY and m not in voted)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--legislature", type=int, choices=(16, 17, 18), required=True)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--files", help="a folder of zips already downloaded (kept)")
    ap.add_argument("--budget-seconds", type=float, help="accepted for the history backfill; one read is whole")
    args = ap.parse_args()
    leg = args.legislature
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"), default_timeout=300)
    today = datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    tax = filt.load_taxonomy(rc.taxonomy_path(), country=rc.TAXONOMY_COUNTRY)
    wl = rc.empty_watchlist()
    with tempfile.TemporaryDirectory() as tmp:
        folder = args.files or tmp
        try:
            paths = {p: fetch(client, leg, p, folder) for p in sd.PARTS}
            others = {}
            for other in NAMED_IN:
                if other != leg:
                    for number, name in sd.names(fetch(client, other, "composizione", folder)).items():
                        others.setdefault(number, name)
        except (FetchError, ValueError) as exc:
            _gap(conn, today, "{0}th: {1}".format(leg, str(exc)[:200]))
            conn.commit()
            return 1
        n = run(conn, leg, paths, tax, wl, today, others=others)
    it_stenografici.reclassify(conn, leg, tax, wl)
    owed = it_stenografici.owed(conn, leg)
    if owed:
        print("  {0} Camera sitting(s) of the {1}th now owe positions on our ground "
              "(tools/it_stenografici.py reads them)".format(len(owed), leg))
    print("it-senato-dump {0}th: {bills} bill reading(s), {votes} vote(s) stored, {ground} on our ground, "
          "{positions} position(s), {short} with a few names missing, {untrusted} that do not add up, "
          "{quorum} quorum check(s) left out, {gaps} gap(s).".format(leg, **n))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
