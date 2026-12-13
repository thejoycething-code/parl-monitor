#!/usr/bin/env python3
"""Hungary's provisional record from the sitting broadcasts (src/hu_captions.py).

    python3 tools/hu_captions.py                      # plenary days of the last three weeks with no official record
    python3 tools/hu_captions.py --since 2026-12-07 --dry-run
    python3 tools/hu_captions.py --words cap.json --date 2026-12-07 --video ID --dry-run   # offline

Reads the Országgyűlés's own YouTube streams (@OrszaggyulesELO) for the sitting days whose speeches and votes
the store does not hold yet (parlament.hu behind its CAPTCHA, 7 December 2026), keeps every speech and every
announced vote result in hu_caption_record, and says which are on our ground. Never asks parlament.hu. Writes the
store, so it runs as a step of jobs/hu-weekly.sh like the other collectors. Exit 3: stored what it could, with gaps.
"""

from __future__ import annotations

import argparse
import datetime
import gzip
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import chamber_store as cs, db, hu_captions as hc, hu_video  # noqa: E402

FEED = "hu-captions"
RAW = os.path.join("data", "raw", "hu-captions")


def classifier(taxes):
    def classify(r):
        if r["kind"] == "vote":
            return cs.classify_title(taxes, r["text"])
        return cs.classify_speech(taxes, r["text"])
    return classify


def day_of(title):
    m = re.match(r"(\d{4})\. (\w+) (\d{1,2})\.", title or "")
    if not m or m.group(2) not in hu_video.HONAPOK:
        return None
    return datetime.date(int(m.group(1)), hu_video.HONAPOK.index(m.group(2)) + 1, int(m.group(3)))


def plenaries(listed, since, until):
    """[(day, video)] of plenary streams in the window, earliest first; scheduled (future) streams left out."""
    out = []
    for video, title in listed:
        day = day_of(title)
        if day and since <= day <= until and re.search(r"Országgyűlés ülés", title):
            out.append((day, video))
    return sorted(out)


def read_one(conn, video, day, words, index, classify, today, dry_run, log=print):
    items = [dict(s, kind="speech") for s in hc.speeches(words, index)] + \
            [dict(v, kind="vote") for v in hc.votes(words)]
    named = sum(1 for s in items if s["kind"] == "speech" and s.get("member_id"))
    n_s = sum(1 for s in items if s["kind"] == "speech")
    n_v = len(items) - n_s
    if dry_run:
        ours = sum(1 for r in items if classify(r))
    else:
        ours = hc.store(conn, video, day.isoformat(), items, classify, today)
    log("  [{0}] {1}: {2} speech(es) ({3} speaker(s) matched), {4} vote result(s), {5} on our ground".format(
        day, video, n_s, named, n_v, ours))
    return n_s, n_v, ours


def _archive(day, video, words):
    folder = os.path.join(ROOT, RAW, day.isoformat())
    os.makedirs(folder, exist_ok=True)
    with gzip.open(os.path.join(folder, video + ".json.gz"), "wt", encoding="utf-8") as fh:
        json.dump(words, fh, ensure_ascii=False)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--since")
    ap.add_argument("--until")
    ap.add_argument("--budget-seconds", type=float, default=900)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--even-if-official", action="store_true", help="read days the official record covers too")
    ap.add_argument("--words", help="offline: a [(seconds, word)] JSON (.gz allowed) instead of YouTube")
    ap.add_argument("--date")
    ap.add_argument("--video", default="offline")
    args = ap.parse_args(argv)
    today = datetime.date.today()
    since = datetime.date.fromisoformat(args.since) if args.since else today - datetime.timedelta(days=21)
    until = datetime.date.fromisoformat(args.until) if args.until else today - datetime.timedelta(days=1)
    conn = db.connect(args.db)
    hc.ensure_schema(conn)
    try:
        index = hc.member_index(conn.execute("SELECT member_id, name FROM hu_members WHERE current=1"))
    except Exception:                                       # noqa: BLE001
        index = []
    classify = classifier(cs.load_taxonomies("hu"))
    if args.words:
        opener = gzip.open if args.words.endswith(".gz") else open
        with opener(args.words, "rt", encoding="utf-8") as fh:
            words = [tuple(w) for w in json.load(fh)]
        read_one(conn, args.video, datetime.date.fromisoformat(args.date), words, index, classify,
                 today.isoformat(), args.dry_run)
        return 0
    covered = set() if args.even_if_official else hc.official_days(conn, since.isoformat())
    gaps, started = 0, time.monotonic()
    try:
        listed = hu_video.listing()
    except Exception as exc:                                # noqa: BLE001
        print("hu-captions: the channel could not be listed: {0}".format(str(exc)[:160]))
        cs.gap(conn, FEED, "channel listing failed: {0}".format(str(exc)[:160]))
        return 3
    todo = [(d, v) for d, v in plenaries(listed, since, until) if d.isoformat() not in covered]
    print("hu-captions: {0} plenary stream(s) since {1} without an official record".format(len(todo), since))
    for day, video in todo:
        if time.monotonic() - started > args.budget_seconds:
            print("  out of time; the rest next run")
            break
        try:
            words = hu_video.captions(video, tag=FEED)
        except Exception as exc:                            # noqa: BLE001  (heard.Queued too: next run)
            gaps += 1
            cs.gap(conn, FEED, "{0} {1}: captions not read: {2}".format(day, video, str(exc)[:160]))
            continue
        if not words:
            gaps += 1
            cs.gap(conn, FEED, "{0} {1}: no captions yet".format(day, video))
            continue
        _archive(day, video, words)
        read_one(conn, video, day, words, index, classify, today.isoformat(), args.dry_run)
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
