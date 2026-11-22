"""Electoral Commission donations to MPs from groups on our issues -> ec_donations
(G4; 22 November 2026).

    python3 tools/pull_ec_donations.py [--db PATH] [--today YYYY-MM-DD]

The Electoral Commission's register search (search.electoralcommission.org.uk)
answers a CSV for any query: /api/csv/Donations?query=<text>&et=rd&register=gb
is every donation to a regulated donee (MPs, peers, members' associations)
that mentions the text. Asked once per name of each group on our issues
(src/issue_orgs, both sides): about 30 small requests a week. Answered
GitHub's runners on 22 November 2026 (probe-hosts.yml runs 79 and 80; its
robots.txt is a 404, so nothing is disallowed), header:
ECRef, RegulatedEntityName, RegulatedEntityType, Value, AcceptedDate,
AccountingUnitName, DonorName, ..., DonorStatus, RegulatedDoneeType, ...

A row is kept when the DONOR is the group (issue_orgs.match on DonorName),
and joined to a member by name (titles taken off). Each politician page
lists them beside the Register's own entries (src/politicians.py
donations_from_groups). Run by the Sunday pull; a failure is a gap.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import io
import os
import re
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, issue_orgs, robots_guard  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "ec_donations"
CSV_URL = "https://search.electoralcommission.org.uk/api/csv/Donations"
RECORD = "https://search.electoralcommission.org.uk/English/Donations/{0}"
TITLES = re.compile(r"\b(rt\.? hon\.?|the|sir|dame|dr|mr|mrs|ms|miss|mx|prof(essor)?|lord|baroness|baron|"
                    r"viscount|earl|mp|msp|ms|kc|qc|cbe|obe|mbe|kbe|dbe)\b\.?", re.I)


def url_for(name):
    return CSV_URL + "?" + urllib.parse.urlencode([
        ("query", name), ("sort", "AcceptedDate"), ("order", "desc"), ("et", "rd"), ("register", "gb")])


def norm_name(text):
    t = TITLES.sub(" ", (text or "").replace(",", " "))
    words = [w for w in re.sub(r"[^a-z' -]", " ", t.lower()).split() if w]
    return " ".join(words)


def member_index(conn):
    idx = {}
    for mid, name in conn.execute("SELECT id, name FROM members WHERE name IS NOT NULL"):
        n = norm_name(name).split()
        if len(n) >= 2:
            idx.setdefault((n[0], n[-1]), []).append(mid)
    return idx


def member_for(idx, donee):
    n = norm_name(donee).split()
    if len(n) < 2:
        return None
    got = idx.get((n[0], n[-1])) or []
    return got[0] if len(got) == 1 else None


def parse_csv(text):
    return list(csv.DictReader(io.StringIO((text or "").lstrip("﻿"))))


def _value(v):
    try:
        return float(re.sub(r"[^\d.]", "", v or "") or 0)
    except ValueError:
        return None


def run(client, conn, today, orgs=None, log=print):
    orgs = issue_orgs.load() if orgs is None else orgs
    idx = member_index(conn)
    gaps, kept, asked = [], 0, set()
    for o in orgs:
        for name in o["names"]:
            if name.lower() in asked:
                continue
            asked.add(name.lower())
            try:
                text = client.get_text(url_for(name), FEED, "q-" + re.sub(r"\W+", "-", name.lower())[:40])
            except FetchError as exc:
                gaps.append("{0}: {1}".format(name, str(exc)[:120]))
                continue
            for r in parse_csv(text):
                ref = (r.get("ECRef") or "").strip()
                donor = r.get("DonorName") or ""
                if not ref or (o["name"], o["side"]) not in issue_orgs.match(donor, [o]):
                    continue
                donee = r.get("RegulatedEntityName") or ""
                conn.execute(
                    "INSERT OR REPLACE INTO ec_donations (ec_ref, donee, donee_type, member_id, donor, org, side, "
                    "value, accepted, nature, url, seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (ref, donee, r.get("RegulatedDoneeType") or r.get("RegulatedEntityType") or "",
                     member_for(idx, donee), donor, o["name"], o["side"], _value(r.get("Value")),
                     (r.get("AcceptedDate") or "")[:10], r.get("NatureOfDonation") or "", RECORD.format(ref),
                     today.isoformat()))
                kept += 1
    conn.commit()
    for g in gaps:
        log("  [gap] {0}: {1}".format(FEED, g))
    log("ec_donations: {0} name(s) asked, {1} donation(s) from groups on our issues, {2} gap(s)".format(
        len(asked), kept, len(gaps)))
    return gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--today", help="YYYY-MM-DD")
    args = ap.parse_args(argv)
    today = datetime.date.fromisoformat(args.today) if args.today else datetime.date.today()
    conn = db.init_db(db.connect(args.db))
    client = robots_guard.guard(HttpClient(raw_dir=os.path.join(ROOT, "data", "raw")), FEED)
    try:
        return 1 if run(client, conn, today) else 0
    except Exception as exc:                                # noqa: BLE001
        print("  [gap] {0}: failed: {1}".format(FEED, str(exc)[:200]))
        return 1


if __name__ == "__main__":
    sys.exit(main())
