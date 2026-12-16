#!/usr/bin/env python3
"""Sum the Mini's fetch timing (src/http.py fetch_report) by job and host.

Every collector process appends one JSON line to PM_FETCH_STATS
(~/runner/logs/fetch-stats.jsonl, set by tools/mini_run.sh) with, per host,
its requests, bytes, seconds on the wire and seconds spent waiting on purpose
(throttle, the Mini's shared per-host gap, retry backoff). This reads them
back to say where collection time goes: the planning input for sweeping
every parliament daily (16 December 2026).

    python3 tools/fetch_stats.py [--days 7] [--by job|host] [--top 30] [FILE]
    python3 tools/fetch_stats.py --trim 30     # keep only the last 30 days
"""

import argparse
import datetime
import json
import os
import sys

DEFAULT = os.path.expanduser("~/runner/logs/fetch-stats.jsonl")


def read(path, since=None):
    out = []
    try:
        handle = open(path, encoding="utf-8")
    except OSError:
        return out
    with handle:
        for line in handle:
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if since and rec.get("at", "") < since:
                continue
            out.append(rec)
    return out


def summarise(records, by="job"):
    """{key: {requests, bytes, net_s, wait_s, retries, errors, not_modified, runs}}."""
    out = {}
    for rec in records:
        seen = set()
        for host, t in (rec.get("hosts") or {}).items():
            key = (rec.get("job") or rec.get("argv") or "?") if by == "job" else host
            row = out.setdefault(key, {"requests": 0, "bytes": 0, "net_s": 0.0, "wait_s": 0.0,
                                       "retries": 0, "errors": 0, "not_modified": 0, "runs": 0,
                                       "repeats": 0, "repeat_bytes": 0, "offers": 0})
            for k in ("requests", "bytes", "net_s", "wait_s", "retries", "errors", "not_modified",
                      "repeats", "repeat_bytes", "offers"):
                row[k] += t.get(k) or 0
            if key not in seen:
                row["runs"] += 1
                seen.add(key)
    return out


def lines(summary, top=30):
    rows = sorted(summary.items(), key=lambda kv: -(kv[1]["net_s"] + kv[1]["wait_s"]))
    net = sum(r["net_s"] for r in summary.values())
    wait = sum(r["wait_s"] for r in summary.values())
    out = ["{0:.1f} h on the wire, {1:.1f} h waiting on purpose, {2} request(s)".format(
        net / 3600, wait / 3600, sum(r["requests"] for r in summary.values()))]
    for key, r in rows[:top]:
        out.append("{0:<40} {1:>7} req {2:>8.1f} MB {3:>7.1f} min wire {4:>7.1f} min waiting"
                   "{5}".format(key[:40], r["requests"], r["bytes"] / 1e6, r["net_s"] / 60,
                                r["wait_s"] / 60,
                                "  304: {0}".format(r["not_modified"]) if r["not_modified"] else ""))
    return out


# A host is worth conditional requests (config/conditional-hosts.txt) when
# it offers validators on most replies and at least this share of its
# requests came back byte-identical, over at least MIN_REQUESTS requests.
MIN_REPEAT_SHARE = 0.3
MIN_REQUESTS = 50


def conditional_candidates(by_host):
    """[(host, repeat share, MB repeated, minutes on the wire)], best first."""
    out = []
    for host, r in by_host.items():
        if r["requests"] < MIN_REQUESTS or not r["requests"]:
            continue
        share = r["repeats"] / r["requests"]
        if share >= MIN_REPEAT_SHARE and r["offers"] >= r["requests"] / 2:
            out.append((host, share, r["repeat_bytes"] / 1e6, r["net_s"] / 60))
    return sorted(out, key=lambda x: -(x[2] + x[3]))


def trim(path, days, now=None):
    now = now or datetime.datetime.utcnow()
    since = (now - datetime.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    keep = read(path, since)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        for rec in keep:
            fh.write(json.dumps(rec, sort_keys=True) + "\n")
    os.replace(tmp, path)
    return len(keep)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("file", nargs="?", default=os.environ.get("PM_FETCH_STATS") or DEFAULT)
    ap.add_argument("--days", type=float, default=7)
    ap.add_argument("--by", choices=("job", "host"), default="job")
    ap.add_argument("--top", type=int, default=30)
    ap.add_argument("--trim", type=float, metavar="DAYS")
    ap.add_argument("--conditional", action="store_true",
                    help="hosts worth conditional requests (config/conditional-hosts.txt)")
    args = ap.parse_args(argv)
    if args.trim:
        print("kept {0} record(s)".format(trim(args.file, args.trim)))
        return 0
    since = (datetime.datetime.utcnow() - datetime.timedelta(days=args.days)).strftime(
        "%Y-%m-%dT%H:%M:%SZ")
    if args.conditional:
        for host, share, mb, wire in conditional_candidates(
                summarise(read(args.file, since), by="host")):
            print("{0:<40} {1:>4.0%} same as last time, {2:.1f} MB repeated, {3:.1f} min "
                  "on the wire".format(host, share, mb, wire))
        return 0
    for line in lines(summarise(read(args.file, since), by=args.by), top=args.top):
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
