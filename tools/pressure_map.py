#!/usr/bin/env python3
"""CitizenGO supporters per Westminster seat, for the target lists and briefings.

    python3 tools/pressure_map.py --import ~/Downloads/supporters.csv
    python3 tools/pressure_map.py --import FILE --column "Post Code" --source "CRM, Nov 2026"
    python3 tools/pressure_map.py --counts seats.csv     # already counted: seat,supporters
    python3 tools/pressure_map.py --status

Chris, 22 November 2026 ("build 1"): a target is worth more where many of our
supporters are its MP's constituents, and an email action can go only to the
supporters whose MP is a target.

PRIVACY, which decides the design:
  * The export stays where it is, outside the repo (refused inside it). Only
    one column is read: the postcode. Names, emails and ids are never read.
  * Each distinct postcode is sent once, bare, to postcodes.io's bulk lookup
    (open ONS data; src/robots_guard.DOCUMENTED_APIS), with nothing to say
    whose it is. The replies are not archived (HttpClient.post_json
    archive=False) and not cached.
  * Only the count per constituency is kept, in data/seat-supporters.csv
    (committed, like tools/member_posts.py's hand file, so the counts reach
    the Mini's jobs without a store write). A seat with fewer than MIN_SHOWN
    supporters is written as 0, so no count can point at a handful of people.
  * Prefer --counts when the CRM can count by constituency itself: then no
    postcode leaves CitizenGO at all.

Each run replaces the whole file. Read by src/mp_brief.py. Commit and push
the file afterwards (git add data/seat-supporters.csv).
"""

from __future__ import annotations

import argparse
import csv
import datetime
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


FEED = "postcodes"
API = "https://api.postcodes.io/postcodes"
BATCH = 100                      # postcodes.io's bulk limit
MIN_SHOWN = 5
POSTCODE = re.compile(r"^([A-Z]{1,2}[0-9][A-Z0-9]?)\s*([0-9][A-Z]{2})$")
COLUMNS = ("postcode", "post code", "post_code", "postal code", "postal_code", "zip", "zip code", "zipcode")


def norm_postcode(raw):
    m = POSTCODE.match(re.sub(r"\s+", " ", (raw or "").strip().upper()))
    return "{0} {1}".format(m.group(1), m.group(2)) if m else None


def norm_seat(name):
    """'Ynys Môn' and 'Ynys Mon', 'St Albans' and 'St. Albans' are one seat."""
    import unicodedata
    t = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t.replace("&", " and ")).strip()


def read_postcodes(path, column=None):
    """{postcode: supporters} from one column of a CSV export."""
    counts = {}
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        heads = {h.strip().lower(): h for h in reader.fieldnames or []}
        col = heads.get(column.strip().lower()) if column else next((heads[c] for c in COLUMNS if c in heads), None)
        if not col:
            raise SystemExit("no postcode column in {0}: give --column (the columns are {1})".format(
                os.path.basename(path), ", ".join(reader.fieldnames or [])))
        for row in reader:
            pc = norm_postcode(row.get(col))
            if pc:
                counts[pc] = counts.get(pc, 0) + 1
    return counts


def lookup(client, postcodes, log=print):
    """{postcode: constituency name or None}, BATCH at a time."""
    out, codes = {}, sorted(postcodes)
    for i in range(0, len(codes), BATCH):
        chunk = codes[i:i + BATCH]
        reply = client.post_json(API, json.dumps({"postcodes": chunk}), FEED, "bulk-{0}".format(i // BATCH),
                                 archive=False)
        for r in reply.get("result") or []:
            res = r.get("result") or {}
            out[r.get("query", "").upper()] = (res.get("parliamentary_constituency_2024")
                                               or res.get("parliamentary_constituency"))
        if (i // BATCH) % 50 == 49:
            log("  looked up {0:,} of {1:,} postcodes".format(i + BATCH, len(codes)))
    return out


def by_seat(counts, seats):
    """({seat: supporters}, unmatched supporters)."""
    out, missed = {}, 0
    for pc, n in counts.items():
        seat = seats.get(pc)
        if seat:
            out[seat] = out.get(seat, 0) + n
        else:
            missed += n
    return out, missed


PATH = os.path.join(ROOT, "data", "seat-supporters.csv")


def store(per_seat, source, today, path=PATH):
    tmp = path + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["seat", "supporters", "source", "as_of"])
        for seat, n in sorted(per_seat.items()):
            w.writerow([seat, n if n >= MIN_SHOWN else 0, source, today])
    os.replace(tmp, path)
    return len(per_seat)


def supporters(path=PATH):
    """{normalised seat: supporters}, or {} without the file (src/mp_brief.py)."""
    try:
        with open(path, newline="", encoding="utf-8") as fh:
            return {norm_seat(r["seat"]): int(r["supporters"] or 0) for r in csv.DictReader(fh)}
    except (OSError, KeyError, ValueError):
        return {}


def inside_repo(path):
    return os.path.realpath(path).startswith(os.path.realpath(ROOT) + os.sep)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--import", dest="export", metavar="CSV", help="a supporter export with a postcode column")
    g.add_argument("--counts", metavar="CSV", help="already counted: columns seat and supporters")
    g.add_argument("--status", action="store_true")
    ap.add_argument("--column", help="the postcode column's name, if not an obvious one")
    ap.add_argument("--source", default="CRM export")
    ap.add_argument("--out", default=PATH)
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    if args.status:
        got = supporters(args.out)
        print("{0} seat(s), {1:,} supporters".format(len(got), sum(got.values())))
        for seat, k in sorted(got.items(), key=lambda kv: -kv[1])[:10]:
            print("  {0:>7,}  {1}".format(k, seat))
        return 0
    path = os.path.expanduser(args.export or args.counts)
    if not os.path.isfile(path):
        print("no file at {0}: give the path of the CRM export (a .csv), e.g. ~/Downloads/supporters.csv".format(path))
        return 1
    if inside_repo(path):
        print("refused: {0} is inside the repo. Keep supporter exports outside it (they are personal data).".format(path))
        return 1
    if args.counts:
        per_seat = {}
        with open(path, newline="", encoding="utf-8-sig") as fh:
            for row in csv.DictReader(fh):
                row = {k.strip().lower(): v for k, v in row.items()}
                if row.get("seat") and (row.get("supporters") or "").strip().isdigit():
                    per_seat[row["seat"].strip()] = per_seat.get(row["seat"].strip(), 0) + int(row["supporters"])
        missed = 0
    else:
        from src import robots_guard
        from src.http import HttpClient
        counts = read_postcodes(path, args.column)
        print("{0:,} supporters with a UK postcode, {1:,} distinct postcodes".format(sum(counts.values()), len(counts)))
        client = robots_guard.guard(HttpClient(raw_dir=os.path.join(ROOT, "data", "raw")), FEED)
        per_seat, missed = by_seat(counts, lookup(client, counts))
        del counts
    n = store(per_seat, args.source, today, args.out)
    print("pressure map: {0:,} supporters in {1} seat(s){2}; seats under {3} written as 0. Written to {4}: "
          "commit and push it.".format(sum(per_seat.values()), n, ", {0:,} not placed (postcode unknown)".format(missed)
                                       if missed else "", MIN_SHOWN, args.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
