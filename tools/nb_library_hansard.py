#!/usr/bin/env python3
"""New Brunswick Hansard 2009-2019 from the Legislative Library's PDFs.

    python3 tools/nb_library_hansard.py --dir ~/runner/nb-library-hansard
    python3 tools/nb_library_hansard.py --dir DIR --dry-run       # list, store nothing
    python3 tools/nb_library_hansard.py --dir DIR --refresh       # re-read days read cleanly

legnb.ca publishes Hansard from session 58-3 (November 2016) on; the Library
emailed everything before that as PDFs on 16 November 2026, and the 89 days
missing from the site after it on 14 December 2026 (the reader,
src/ingest/prov_nb_library.py, says what they look like). This reads every
PDF in --dir into the same tables the weekly's NB reader writes
(prov_speeches, prov_speech_sittings, gaps feed prov-nb-speeches), keyed
the same way (nb-<legislature>-<session>-<date>), so a day is never stored
twice and a day read cleanly is skipped on the next run: drop new PDFs in
the folder as more emails arrive and run it again.

French turns are stored as 'fr' and matched against the French layer
(config/taxonomy-qc.yaml, Quebec's: the only French one); English turns
against the English taxonomy, as the weekly does.

On the Mac Mini through jobs/prov-backfill.sh (ONE_OFF=nb-library); the PDFs
live on the SSD under ~/runner/nb-library-hansard, not in data/raw (30-day
retention) and not in the repo. Exit 3 when gaps were recorded.
"""

from __future__ import annotations

import argparse
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, drain, prov_classify as pc, prov_names as pn, prov_speeches as sp, prov_store as ps  # noqa: E402
from src.ingest import prov_nb as nb, prov_nb_hansard as nbh, prov_nb_library as lib  # noqa: E402
from src.prov_fetch import Context, Unreadable, pdf_text  # noqa: E402

PROV = "nb"



def sitting_members(conn, legislature, date):
    """{member_key: (given names, surname)} of those the Journals' rosters
    have sitting that day."""
    return {k: (name[:-len(sur)] if sur and name.endswith(sur) else name, sur) for k, name, sur in conn.execute(
        "SELECT DISTINCT m.member_key, m.name, m.surname FROM prov_members m JOIN prov_member_terms t "
        "USING (prov, member_key) WHERE m.prov=? AND t.legislature=? AND t.source NOT LIKE 'party%' "
        "AND (t.start IS NULL OR t.start<=?) AND (t.end IS NULL OR t.end>=?)", (PROV, legislature, date, date))}


def read_parties(ctx, days, log=print):
    """Party at the vote from the "List of Members by Constituency" in the
    Library's copy of a division day whose votes have none (8 and 9 February
    2018: legnb.ca lists no Hansard for either). Stored as the same dated
    terms the weekly's reader makes from a list online (prov_nb.
    fetch_party_lists), then written onto the votes. Returns days read.

    56-4 and the 57th (2009-2014, 1,777 votes) stayed without a party on
    Chris's word of 7 October 2026, for want of a source; these PDFs, which
    came five weeks later, are one (December 2026)."""
    conn, read = ctx.conn, 0
    owed = {r[0] for r in conn.execute(
        "SELECT DISTINCT d.date FROM prov_divisions d JOIN prov_votes v USING (division_key) "
        "WHERE d.prov=? AND v.member_key IS NOT NULL AND v.party_at_vote IS NULL", (PROV,))}
    for day in days:
        if day["date"] not in owed:
            continue
        with open(day["path"], "rb") as f:
            raw = f.read()
        try:
            if day["legislature"] < 58:
                session, rows = lib.member_list(nbh.fragments(raw))
                parsed = {"session": session, "rows": rows}
            else:
                parsed = nb.parse_member_list(pdf_text(raw, pages=range(10)))
        except Unreadable as exc:
            ctx.gap("nb library {0}: {1}; no member list read".format(day["date"], exc))
            continue
        here = (day["legislature"], day["session"])
        if not parsed or not parsed["rows"] or (parsed["session"] and parsed["session"] != here):
            ctx.gap("nb library {0}: no list of members for {1}-{2}".format(day["date"], *here))
            continue
        if day["legislature"] < 58:
            found, problems = lib.match_members(rows, sitting_members(conn, here[0], day["date"]))
            pairs = sorted(found.items())
        else:
            pairs, problems = nb.resolve_member_list(parsed, pn.Resolver.from_conn(conn, PROV), day["date"], here[0])
        for p in problems:
            ctx.gap("nb library {0}: member list: {1}".format(day["date"], p))
        for key, party in pairs:
            ps.extend_term(conn, PROV, key, here[0], party, None, day["date"], nb.PARTY_SOURCE, party_dated=True)
        n, with_party = ps.refresh_party(conn, PROV, pn.Resolver.from_conn(conn, PROV), *here)
        conn.commit()
        read += 1
        log("  nb {0}: party of {1} member(s) read; {2}/{3} votes of {4}-{5} now carry one".format(
            day["date"], len(pairs), with_party, n, *here))
    return read


def read_votes(ctx, days, log=print):
    """The recorded votes of each day legnb.ca serves no Journal for (no
    prov_sittings row at all), from the Library's Hansard, under the keys the
    Journal would give them. Returns (days, votes) stored. 16 December 2026:
    26 March 2015, three votes, one of them the third reading of Bill 9."""
    conn = ctx.conn
    tax, wl, resolver, n_days, n = pc.load_taxonomy(), pc.load_watchlist(PROV), None, 0, 0
    have = {d for (d,) in conn.execute("SELECT date FROM prov_sittings WHERE prov=?", (PROV,))}
    for day in days:
        date, leg, sess = day["date"], day["legislature"], day["session"]
        if date in have:
            continue
        try:
            with open(day["path"], "rb") as f:
                text = pdf_text(f.read())
        except (OSError, Unreadable) as exc:
            ctx.gap("nb library {0}: {1}; its votes were not read".format(date, exc))
            continue
        votes = lib.parse_votes(text)
        printed, bad = len(re.findall(r"recorded\s+as\s+follows", text)), 0
        if printed != len(votes):
            bad += 1
            ctx.gap("nb library {0}: {1} recorded vote(s) printed, {2} read".format(date, printed, len(votes)))
        resolver = resolver or nb.make_resolver(conn)
        for d in votes:
            rows, ok, note = nb.resolve_division(d, resolver, date, leg)
            key = ps.division_key(PROV, leg, sess, date, d["seq"])
            if not ok:
                bad += 1
                ctx.gap("{0}: tally check failed ({1}); positions not trusted".format(key, note))
            bkey = ps.bill_key(PROV, leg, sess, d["bill_number"]) if d["bill_number"] else None
            areas, terms, tier = ps.bill_areas(conn, bkey)
            res = pc.classify(tax, wl, PROV, texts=[d["question"]], bill_key=bkey,
                              inherit=pc.Result(areas, terms, tier) if areas else None)
            ps.store_division(conn, {
                "division_key": key, "prov": PROV, "legislature": leg, "session": sess, "date": date,
                "seq": d["seq"], "kind": "recorded", "question": d["question"], "vote_on": d["vote_on"],
                "bill_key": bkey, "stage": d["stage"], "result": d["result"], "yeas": d["yeas"], "nays": d["nays"],
                "abstentions": None, "source_url": None, "areas": res.areas, "matched_terms": res.terms,
                "tier": res.tier, "excerpt": res.excerpt, "positions_ok": 1 if ok else 0,
                "tally_note": note or "from the Legislative Library's Hansard; legnb.ca serves no Journal for the day",
                "votes": rows})
            n += 1
        ps.store_sitting(conn, PROV, ps.sitting_key(PROV, leg, sess, date), date, None, divisions=len(votes),
                         status="gap" if bad else "ok")
        conn.commit()
        n_days += 1
        log("  nb {0}: no Journal served; {1} recorded vote(s) read from the Library's Hansard".format(date, len(votes)))
    return n_days, n


def run(conn, folder, limit=None, budget_seconds=drain.DEFAULT_S, dry_run=False, refresh=False,
        since=None, until=None, log=print):
    ctx = Context(conn, None, PROV, feed=sp.feed(PROV), since=since, until=until, limit=limit,
                  budget=drain.Budget(budget_seconds), dry_run=dry_run, refresh=refresh, log=log,
                  robots=False)
    days = lib.list_days(folder)
    bad = [d for d in days if not d.get("key")]
    good = sorted((d for d in days if d.get("key")), key=lambda d: d["date"])
    for d in bad:
        ctx.gap("nb library {0}: {1}".format(os.path.basename(d["path"]), d["problem"]))
    sessions = sorted({"{0}-{1}".format(d["legislature"], d["session"]) for d in good})
    log("nb library: {0} PDF(s) in {1}: {2} day(s), sessions {3}{4}".format(
        len(days), folder, len(good), " ".join(sessions) or "none",
        ", {0} unreadable".format(len(bad)) if bad else ""))
    tax, fr_tax, wl = pc.load_taxonomy(), pc.load_french_taxonomy("qc"), pc.load_watchlist(PROV)
    stats = sp.collect_days(ctx, good, lib.read_day, lambda day: lib.InitialM(nbh.resolver(ctx)), tax, wl,
                            language="en", fr_tax=fr_tax)
    if not dry_run:
        read_votes(ctx, good, log)
        read_parties(ctx, good, log)
        db.record_gaps(conn, ctx.feed, ctx.gaps)
        conn.commit()
        n_fr = conn.execute("SELECT COUNT(*) FROM prov_speeches WHERE prov='nb' AND language='fr' "
                            "AND source_url IS NULL").fetchone()[0]
        n = conn.execute("SELECT COUNT(*) FROM prov_speeches WHERE prov='nb' AND source_url IS NULL").fetchone()[0]
        log("nb library: this run {0}".format(", ".join("{0}={1}".format(k, v) for k, v in sorted(stats.items()))))
        log("  store: {0} NB speech(es) on our ground from the Library's PDFs, {1} of them in French".format(n, n_fr))
    return stats, ctx.gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", required=True, help="the folder of Library PDFs")
    ap.add_argument("--since", help="first day to read, YYYY-MM-DD")
    ap.add_argument("--until", help="last day to read, YYYY-MM-DD")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--budget-seconds", type=float, default=drain.DEFAULT_S)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    folder = os.path.expanduser(args.dir)
    if not os.path.isdir(folder):
        ap.error("no such folder: {0}".format(folder))
    conn = db.init_db(db.connect(":memory:" if args.dry_run else args.db))
    _stats, gaps = run(conn, folder, limit=args.limit, budget_seconds=args.budget_seconds,
                       dry_run=args.dry_run, refresh=args.refresh, since=args.since, until=args.until)
    conn.close()
    if gaps:
        print("  {0} gap(s): exit 3".format(len(gaps)))
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
