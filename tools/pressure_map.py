#!/usr/bin/env python3
"""CitizenGO supporters per Westminster seat, for the target lists and briefings.

    python3 tools/pressure_map.py --import ~/Downloads/supporters.csv
    python3 tools/pressure_map.py --import ~/Downloads/signatures_*.csv   # several: each person once
    python3 tools/pressure_map.py --import FILE --column "Post Code" --source "CRM, Nov 2026"
    python3 tools/pressure_map.py --import iterable.csv   # an Iterable export with email and geolocations
                                                          # (and eligibility: marketable counted too)
    python3 tools/pressure_map.py --counts seats.csv     # already counted: seat,supporters
    python3 tools/pressure_map.py --status

Chris, 22 November 2026 ("build 1"): a target is worth more where many of our
supporters are its MP's constituents, and an email action can go only to the
supporters whose MP is a target.

PRIVACY, which decides the design:
  * The export stays where it is, outside the repo (refused inside it). Only
    one column is read for counting: the postcode. Names and ids are never
    read. The email column is read only to count a person once when they are
    in several files (or twice in one): each address is reduced to a keyed
    hash with a key made fresh for the run, held in memory, and dropped at
    the end. No address is written, printed or sent anywhere.
  * An Iterable export has no postcode column of its own, only geolocations
    (JSON with city, region and country too). Only its postalCode is read
    (cell_postcode); the rest of each cell is dropped as the row is read.
  * An export with Iterable's subscribedMessageTypeIds column
    is read for one yes or no per person: may we email them for the UK
    (EN_GB)? Only the count of yeses per seat is kept, beside the total.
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
EMAILS = ("email", "e-mail", "email address", "email_address", "emailaddress", "mail")
COLUMNS = ("postcode", "post code", "post_code", "postal code", "postal_code", "zip", "zip code", "zipcode",
           "geolocations.postalcode", "geolocations")
GB = {"gb", "uk", "united kingdom", "great britain", "england", "scotland", "wales", "northern ireland"}
# Marketable (Chris, 22 November 2026: "some of those will be non marketable so
# it'd be good if that is distinguishable"): a supporter Iterable may email in
# English for the UK, message type EN_GB (id 4968). Iterable's export dialog
# calls the field "Is eligible to receive message types"; the CSV heads it
# subscribedMessageTypeIds. An export carrying it marks each row; one without
# it leaves marketable unknown.
ELIGIBLE = ("subscribedmessagetypeids", "is eligible to receive message types")
MARKETABLE = {"4968", "en_gb"}


def cell_marketable(raw):
    """True when an eligibility cell (ids or names, in any list form) holds EN_GB."""
    return any(t.lower() in MARKETABLE for t in re.findall(r"[A-Za-z0-9_]+", raw or ""))


def cell_postcode(raw):
    """The postcode in one cell: a plain postcode, or an Iterable geolocations
    export (JSON, one object or a list), where only postalCode is read: the
    newest UK entry that holds a valid postcode. City, region and the rest
    are never kept."""
    text = (raw or "").strip()
    if not text.startswith(("[", "{")):
        return norm_postcode(text)
    try:
        got = json.loads(text)
    except ValueError:
        return None
    entries = [g for g in (got if isinstance(got, list) else [got]) if isinstance(g, dict)]
    found = []
    for g in entries:
        pc = norm_postcode(str(g.get("postalCode") or ""))
        country = str(g.get("country") or "").strip().lower()
        if pc and (not country or country in GB):
            found.append((str(g.get("date") or g.get("createdAt") or ""), pc))
    return max(found)[1] if found else None


def norm_postcode(raw):
    m = POSTCODE.match(re.sub(r"\s+", " ", (raw or "").strip().upper()))
    return "{0} {1}".format(m.group(1), m.group(2)) if m else None


def norm_seat(name):
    """'Ynys Môn' and 'Ynys Mon', 'St Albans' and 'St. Albans' are one seat."""
    import unicodedata
    t = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t.replace("&", " and ")).strip()


def _rows(path, column=None, seen=None, key=None):
    """(postcode, marketable or None) for each person in one CSV export.

    With seen (a set) and key, a person whose email is already in seen is
    skipped; seen holds only keyed hashes. marketable is None for every row
    when the file has no eligibility column."""
    import hashlib
    import hmac
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        heads = {h.strip().lower(): h for h in reader.fieldnames or []}
        col = heads.get(column.strip().lower()) if column else next((heads[c] for c in COLUMNS if c in heads), None)
        if not col:
            raise SystemExit("no postcode column in {0}: give --column (the columns are {1})".format(
                os.path.basename(path), ", ".join(reader.fieldnames or [])))
        mail = next((heads[c] for c in EMAILS if c in heads), None) if seen is not None else None
        elig = next((heads[c] for c in ELIGIBLE if c in heads), None)
        for row in reader:
            pc = cell_postcode(row.get(col))
            if not pc:
                continue
            if mail and (row.get(mail) or "").strip():
                h = hmac.new(key, row[mail].strip().lower().encode("utf-8"), hashlib.sha256).digest()
                if h in seen:
                    continue
                seen.add(h)
            yield pc, (cell_marketable(row.get(elig)) if elig else None)


def read_postcodes(path, column=None, seen=None, key=None):
    """{postcode: supporters} from one column of a CSV export, each person once (see _rows)."""
    counts = {}
    for pc, _mk in _rows(path, column, seen, key):
        counts[pc] = counts.get(pc, 0) + 1
    return counts


def read_many(paths, column=None, marketable=None):
    """(counts, files without an email column): every file's postcodes, each person once.

    Given a dict as marketable, it is filled with {postcode: marketable
    supporters} from the files that carry the eligibility column."""
    seen, key, counts, no_mail = set(), os.urandom(32), {}, []
    for path in paths:
        before, got = len(seen), 0
        for pc, mk in _rows(path, column, seen, key):
            got += 1
            counts[pc] = counts.get(pc, 0) + 1
            if mk and marketable is not None:
                marketable[pc] = marketable.get(pc, 0) + 1
            elif mk is not None and marketable is not None:
                marketable.setdefault(pc, 0)
        if got and len(seen) == before:
            no_mail.append(os.path.basename(path))
    seen.clear()
    return counts, no_mail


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


def count_seats(paths, column=None, log=print, client=None):
    """({seat: supporters}, unplaced, {seat: marketable} or None) from supporter
    exports: read, each person once, postcodes looked up bare, nothing kept but
    the counts. The third is None when no export carries the eligibility column."""
    mk = {}
    counts, no_mail = read_many(paths, column, mk)
    log("{0:,} supporters with a UK postcode across {1} file(s), {2:,} distinct postcodes{3}".format(
        sum(counts.values()), len(paths), len(counts),
        ", {0:,} of them marketable".format(sum(mk.values())) if mk else ""))
    if no_mail and len(paths) > 1:
        log("  note: no email column in {0}, so a person there who is also in another file may count "
            "twice".format(", ".join(no_mail)))
    if client is None:
        from src import robots_guard
        from src.http import HttpClient
        client = robots_guard.guard(HttpClient(raw_dir=os.path.join(ROOT, "data", "raw")), FEED)
    seats = lookup(client, counts)
    per_seat, missed = by_seat(counts, seats)
    return per_seat, missed, (by_seat(mk, seats)[0] if mk else None)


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


def store(per_seat, source, today, path=PATH, marketable=None):
    """The whole file, replaced. marketable ({seat: n}) fills its column; without
    it the column is left blank (unknown, not none). Under MIN_SHOWN is 0."""
    tmp = path + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["seat", "supporters", "marketable", "source", "as_of"])
        for seat, n in sorted(per_seat.items()):
            mk = "" if marketable is None else marketable.get(seat, 0)
            w.writerow([seat, n if n >= MIN_SHOWN else 0, mk if mk == "" or mk >= MIN_SHOWN else 0, source, today])
    os.replace(tmp, path)
    return len(per_seat)


def supporters(path=PATH):
    """{normalised seat: supporters}, or {} without the file (src/mp_brief.py)."""
    try:
        with open(path, newline="", encoding="utf-8") as fh:
            return {norm_seat(r["seat"]): int(r["supporters"] or 0) for r in csv.DictReader(fh)}
    except (OSError, KeyError, ValueError):
        return {}


def split(path=PATH):
    """{normalised seat: (supporters, marketable, not marketable)} for the tracker
    map; marketable and not are None when the file does not know. A part under
    MIN_SHOWN is 0, as in the file, so no figure points at a handful of people."""
    out = {}
    try:
        with open(path, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                n, raw = int(r["supporters"] or 0), (r.get("marketable") or "").strip()
                mk = min(int(raw), n) if raw else None
                rest = None if mk is None else n - mk
                out[norm_seat(r["seat"])] = (n, mk, rest if rest is None or rest >= MIN_SHOWN else 0)
    except (OSError, KeyError, ValueError):
        return {}
    return out


def inside_repo(path):
    return os.path.realpath(path).startswith(os.path.realpath(ROOT) + os.sep)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--import", dest="export", metavar="CSV", nargs="+",
                   help="one or more supporter exports with a postcode column; a person in several counts once")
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
    paths = [os.path.expanduser(p) for p in (args.export or [args.counts])]
    for path in paths:
        if not os.path.isfile(path):
            print("no file at {0}: give the path of the CRM export (a .csv), e.g. ~/Downloads/supporters.csv".format(path))
            return 1
        if inside_repo(path):
            print("refused: {0} is inside the repo. Keep supporter exports outside it (they are personal data).".format(path))
            return 1
    path = paths[0]
    if args.counts:
        per_seat = {}
        with open(path, newline="", encoding="utf-8-sig") as fh:
            for row in csv.DictReader(fh):
                row = {k.strip().lower(): v for k, v in row.items()}
                if row.get("seat") and (row.get("supporters") or "").strip().isdigit():
                    per_seat[row["seat"].strip()] = per_seat.get(row["seat"].strip(), 0) + int(row["supporters"])
        missed, marketable = 0, None
    else:
        per_seat, missed, marketable = count_seats(paths, args.column)
    n = store(per_seat, args.source, today, args.out, None if args.counts else marketable)
    print("pressure map: {0:,} supporters in {1} seat(s){2}; seats under {3} written as 0. Written to {4}: "
          "commit and push it.".format(sum(per_seat.values()), n, ", {0:,} not placed (postcode unknown)".format(missed)
                                       if missed else "", MIN_SHOWN, args.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
