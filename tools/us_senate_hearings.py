#!/usr/bin/env python3
"""Senate committee hearings and their witnesses, from GovInfo's published hearings.

    python3 tools/us_senate_hearings.py                  # the weekly step (jobs/us-weekly.sh)
    python3 tools/us_senate_hearings.py --since 2025-01-03 --limit 2000   # history, on the Mini
    python3 tools/us_senate_hearings.py --dry-run

Chris, 24 November 2026: "committee hearings and witnesses". The House posts
each hearing's witnesses before it sits (tools/us_schedule.py, us_witnesses);
the Senate does not, and Congress.gov's committee-meeting record for a Senate
hearing has no witness list (probed 24 November 2026). GovInfo publishes the
printed record of each Senate hearing (collection CHRG, docClass shrg),
weeks to months after it sits, and its MODS names every witness (probed 25
November 2026: <witness> under mods/extension, or under a constituent
relatedItem's extension; "Name, Role, Organisation" or "Last, First M").

Each published hearing becomes a Senate meeting (us_meetings, key
'senate-chrg-<package>') with its title, date held and committee, judged on
our issues by the same filter as every meeting, and its witnesses
(us_witnesses) linked to the record. A hearing the Senate's own schedule
already holds (same day, same committee, exactly one) takes the witnesses
instead of a second card. The api.data.gov key (congress_api_key) goes as a
header, never in a URL. Only packages modified since the last run (minus
SINCE_DAYS of overlap) are read, at most --limit. Exit 0 read, 1 gaps.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, filter as filt, robots_guard  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "us-senate-hearings"
LIST = ("https://api.govinfo.gov/collections/CHRG/{0}T00:00:00Z?offsetMark=*&pageSize=100&congress={1}"
        "&docClass=shrg")
MODS = "https://api.govinfo.gov/packages/{0}/mods"
DETAILS = "https://www.govinfo.gov/app/details/{0}"
N = "{http://www.loc.gov/mods/v3}"
SINCE_DAYS = 14
FIRST_SINCE = "2025-01-03"           # the 119th Congress


def _text(el):
    return " ".join((el.text or "").split()) if el is not None else ""


SMALL = {"a", "an", "and", "as", "at", "by", "for", "in", "of", "on", "or", "the", "to", "vs", "with", "from"}


def headline(title):
    """GovInfo prints hearing titles in capitals: 'LIABILITY OR DENIABILITY? ...' to 'Liability or Deniability? ...'."""
    if not title.isupper():
        return title
    out = []
    for i, w in enumerate(title.lower().split()):
        core = w.strip("\"'(:;,.?!")
        out.append(w if (i and core in SMALL) else re.sub(r"[a-z]", lambda m: m.group(0).upper(), w, count=1))
    return " ".join(out)


def split_witness(raw):
    """(name, role) from a MODS witness line: 'Daphne Keller, Director ..., Stanford Law School' or
    'McAtee, David R' (surname first, nothing else)."""
    s = " ".join((raw or "").split()).strip(" ,")
    if not s:
        return None, None
    parts = [p.strip() for p in s.split(",")]
    if len(parts) == 2 and len(parts[0].split()) == 1 and 1 <= len(parts[1].split()) <= 3 \
            and all(w[:1].isupper() for w in parts[1].split()):
        return "{0} {1}".format(parts[1], parts[0]), None
    return parts[0], ", ".join(parts[1:]) or None


def parse_mods(xml_bytes, package):
    """{title, date, committee, witnesses: [{name, role}]} from a hearing's MODS."""
    root = ET.fromstring(xml_bytes)
    title = _text(root.find(N + "titleInfo/" + N + "title"))
    held = [_text(x) for x in root.iter(N + "heldDate") if _text(x)]
    issued = _text(root.find(".//" + N + "dateIssued"))
    cmte = root.find(".//" + N + "congCommittee")
    names = [_text(x) for x in cmte.findall(N + "name")] if cmte is not None else []
    committee = (names[-1] if names else "") or None
    seen, wit = set(), []
    for el in root.iter(N + "witness"):
        name, role = split_witness(el.text)
        if name and name.lower() not in seen:
            seen.add(name.lower())
            wit.append({"name": name, "role": role,
                        "docs": [["Hearing record (GovInfo)", DETAILS.format(package)]]})
    return {"title": headline(title), "date": (held or [issued])[0] or None,
            "committee": committee, "code": (cmte.get("authorityId") or "")[:4].upper() if cmte is not None else "",
            "witnesses": wit}


def _cmte(name):
    s = re.sub(r"^(senate\s+)?(special\s+|select\s+)?committee\s+on\s+(the\s+)?", "", (name or "").lower().strip())
    return " ".join(re.sub(r"[^a-z ]", " ", s).split())


def existing(conn, date, committee):
    """The one Senate meeting the schedule already holds for that day and committee, or None."""
    rows = [k for k, c in conn.execute("SELECT meeting_key, committee FROM us_meetings WHERE chamber = 'senate' AND "
                                       "date = ? AND meeting_key NOT LIKE 'senate-chrg-%'", (date,))
            if _cmte(c) and _cmte(c) == _cmte(committee)]
    return rows[0] if len(rows) == 1 else None


def store(conn, package, h, tax, wl, today):
    import us_schedule
    key = existing(conn, h["date"], h["committee"]) if h["date"] else None
    if key:
        return key, us_schedule.store_witnesses(conn, key, h["witnesses"], today)
    key = "senate-chrg-" + package.split("-", 1)[-1]
    us_schedule.store_meeting(conn, {"meeting_key": key, "chamber": "senate", "committee": h["committee"],
                                     "kind": "hearing", "title": h["title"], "date": h["date"], "status": "held",
                                     "url": DETAILS.format(package), "bills": [], "witnesses": h["witnesses"]},
                              tax, wl, today)
    return key, len(h["witnesses"])


def last_read(conn):
    row = conn.execute("SELECT MAX(first_seen) FROM us_meetings WHERE meeting_key LIKE 'senate-chrg-%'").fetchone()
    return row[0] if row and row[0] else None


def congress_of(day):
    return 119 + (day.year - 2025) // 2 if day.year >= 2025 else 119


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--since", help="packages modified since this date (default: the last run less two weeks)")
    ap.add_argument("--limit", type=int, default=150)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    import pull_ad_spend
    import us_schedule
    conn = db.connect(args.db)
    from src import us_store
    us_store.ensure_schema(conn)
    today = datetime.date.today()
    key = pull_ad_spend.fec_key()
    if not key:
        print("  [gap] us-senate-hearings: no api.data.gov key (congress_api_key); not read")
        return 1
    last = last_read(conn)
    since = args.since or (
        (datetime.date.fromisoformat(last) - datetime.timedelta(days=SINCE_DAYS)).isoformat() if last else FIRST_SINCE)
    client = robots_guard.guard(HttpClient(raw_dir=os.path.join(ROOT, "data", "raw")), FEED)
    headers = {"X-Api-Key": key}
    tax = filt.load_taxonomy(us_schedule.TAXONOMY)
    wl = filt.Watchlist(entities=[], bill_titles=[], act_shorts=[])
    gaps, packages = [], []
    for congress in sorted({congress_of(datetime.date.fromisoformat(since)), congress_of(today)}):
        url = LIST.format(since, congress)
        while url and len(packages) < args.limit:
            try:
                page = json.loads(client.get_bytes(url, FEED, "list", headers=headers))
            except (FetchError, ValueError) as exc:
                gaps.append("list: {0}".format(str(exc)[:120]))
                break
            packages += [p["packageId"] for p in page.get("packages") or [] if p.get("packageId")]
            url = page.get("nextPage")
    packages = packages[:args.limit]
    held = wit = 0
    for pkg in packages:
        try:
            h = parse_mods(client.get_bytes(MODS.format(pkg), FEED, pkg, headers=headers), pkg)
        except (FetchError, ET.ParseError) as exc:
            gaps.append("{0}: {1}".format(pkg, str(exc)[:120]))
            if len(gaps) >= 5:
                print("  [gap] us-senate-hearings: 5 refusals; the rest wait for the next run")
                break
            continue
        held += 1
        if not args.dry_run:
            wit += store(conn, pkg, h, tax, wl, today.isoformat())[1]
    if not args.dry_run:
        for g in gaps:
            db.record_gap(conn, FEED, g, today.isoformat())
        conn.commit()
    print("us-senate-hearings: since {0}: {1} published hearing(s) listed, {2} read, {3} witness row(s), {4} gap(s)"
          .format(since, len(packages), held, wit, len(gaps)))
    return 1 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
