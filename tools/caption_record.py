#!/usr/bin/env python3
"""Speeches from a chamber's broadcast captions while its written record can't be read (src/caption_record.py).

    python3 tools/caption_record.py --cc ca-yt                 # Yukon, sitting days of the last three weeks
    python3 tools/caption_record.py --cc pt --since 2026-12-01
    python3 tools/caption_record.py --cc pt --words cap.json.gz --date 2026-12-10 --video ID --dry-run   # offline

Asks YouTube only (the chamber's own channel), never the chamber's site. Writes the store's caption_record table,
so it runs as a step of the chamber's weekly job. Exit 3: stored what it could, with gaps.
"""

from __future__ import annotations

import argparse
import datetime
import gzip
import json
import os
import re
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import caption_record as cr, chamber_store as cs, db  # noqa: E402

TAXONOMY = {"ca-yt": "ca", "pt": "pt"}      # the country whose list classifies each chamber's speeches
RAW = os.path.join("data", "raw", "captions")


def classifier(cc):
    taxes = cs.load_taxonomies(TAXONOMY[cc]) if TAXONOMY[cc] != "ca" else _canada()
    return lambda text: cs.classify_speech(taxes, text)


def _canada():
    """The provinces' own list (src/prov_classify.load_taxonomy), the one Yukon's Hansard is read with."""
    from src import prov_classify
    return [prov_classify.load_taxonomy()]


def sittings(cc, listed, since, until):
    """[(day, video)] of the chamber's sitting videos in the window, earliest first."""
    from src import es_youtube as yt
    rx = yt.SITTING.get(cc)
    if rx:
        listed = [(i, t) for i, t in listed if re.search(rx, t, re.I)]
    out, day = [], since
    while day <= until:
        out += [(day, v) for v, _t in yt.on_day(listed, day, cc)]
        day += datetime.timedelta(days=1)
    return out


def _archive(cc, day, video, words):
    folder = os.path.join(ROOT, RAW, cc, day.isoformat())
    os.makedirs(folder, exist_ok=True)
    with gzip.open(os.path.join(folder, video + ".json.gz"), "wt", encoding="utf-8") as fh:
        json.dump(words, fh, ensure_ascii=False)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cc", required=True, choices=sorted(TAXONOMY))
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--since")
    ap.add_argument("--until")
    ap.add_argument("--budget-seconds", type=float, default=900)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--words", help="offline: a [(seconds, word)] JSON (.gz allowed) instead of YouTube")
    ap.add_argument("--date")
    ap.add_argument("--video", default="offline")
    args = ap.parse_args(argv)
    cc, today = args.cc, datetime.date.today()
    since = datetime.date.fromisoformat(args.since) if args.since else today - datetime.timedelta(days=21)
    until = datetime.date.fromisoformat(args.until) if args.until else today - datetime.timedelta(days=1)
    conn = db.connect(":memory:" if args.dry_run and args.words else args.db)
    cr.ensure_schema(conn)
    members = cr.roster(conn, cc)
    classify = classifier(cc)

    def one(day, video, words):
        turns = cr.member_turns(cc, words, members)
        if args.dry_run:
            ours = sum(1 for a, b, _k, _n in turns if classify(cr.text_between(words, a, b)))
            n = len(turns)
        else:
            n, ours = cr.store(conn, cc, video, day.isoformat(), turns, words, classify, today.isoformat())
        print("  [{0}] {1} {2}: {3} member turn(s) of {4} on the roster, {5} on our ground".format(
            cc, day, video, n, len(members), ours))

    if args.words:
        opener = gzip.open if args.words.endswith(".gz") else open
        with opener(args.words, "rt", encoding="utf-8") as fh:
            one(datetime.date.fromisoformat(args.date), args.video, [tuple(w) for w in json.load(fh)])
        return 0
    if not members:
        print("caption-record {0}: no roster in the store; nothing read".format(cc))
        return 0
    from src import es_youtube as yt
    channel, _house, lang = yt.CHANNELS[cc]
    written = cr.written_days(conn, cc, since.isoformat())
    gaps, started = 0, time.monotonic()
    try:
        todo = [(d, v) for d, v in sittings(cc, yt.listing(channel, lang), since, until)
                if d.isoformat() not in written]
    except Exception as exc:                                # noqa: BLE001
        cs.gap(conn, "{0}-captions".format(cc), "channel listing failed: {0}".format(str(exc)[:160]))
        return 3
    print("caption-record {0}: {1} sitting video(s) since {2} without a written record".format(cc, len(todo), since))
    for day, video in todo:
        if time.monotonic() - started > args.budget_seconds:
            print("  out of time; the rest next run")
            break
        try:
            with tempfile.TemporaryDirectory() as folder:
                words = yt.captions(video, lang, folder)
        except Exception as exc:                            # noqa: BLE001
            gaps += 1
            cs.gap(conn, "{0}-captions".format(cc), "{0} {1}: captions not read: {2}".format(day, video, str(exc)[:160]))
            continue
        if not words:
            continue                                        # captions come a few hours after the stream
        _archive(cc, day, video, words)
        one(day, video, words)
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
