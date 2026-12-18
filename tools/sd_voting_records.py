"""Senedd named votes of 2014-16 from archived Voting Record PDFs.

    python3 tools/sd_voting_records.py --cdx-file ids.txt [--cache-dir DIR] [--dry-run]

The Senedd's site refuses us its voting records, and the Fourth Assembly's
2014-16 named votes were never in the archived Record pages the other readers
use. Its business site (business.senedd.wales) holds one "Voting Record
dd-mm-yyyy.pdf" per sitting with every Member's vote, and the Internet Archive
kept some of them. Chris approved reading those archived copies on 18 December
2026 ("Yes I want these used"); the live host is never fetched.

Each vote is a block:

    NDM5434 Gwelliant 4                 (Welsh title)
    NDM5434 Amendment 4                 (English title)
    Gwrthodwyd y gwelliant / Amendment not agreed
    O blaid / For: 24   Yn erbyn / Against: 26   Ymatal / Abstain: 0
    Rhun ap Iorwerth    Leighton Andrews          (names in one column per side)

A Stage 3 vote is titled only "Amendment14"; the same day's archived Record
("The Record dd-mm-yyyy.pdf") names the Stage 3 debate in its contents, which
is put in front. Rows go to sd_divisions 'sdvr<yyyymmdd>-<n>' and sd_votes,
names joined to the Senedd's member numbers as the other Wayback readers do.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from sd_speeches_wayback import RAW, THROTTLE_S, name_index, norm, resolve_name  # noqa: E402

FEED = "sd-votes"
_DOC = re.compile(r"/documents/(s\d+)/(Voting|The)%20Record%20(\d{2})-(\d{2})-(20\d\d)\.pdf$", re.I)
_TOTALS = re.compile(r"O blaid\s*/\s*For:\s*(\d+)\s+Yn erbyn\s*/\s*Against:\s*(\d+)\s+Ymatal\s*/\s*Abstain:\s*(\d+)")
_PAGE_HEAD = re.compile(r"Cofnod Pleidleisio \| Voting Record|Senedd Cymru \| Welsh Parliament|"
                        r"National Assembly for Wales|Cynulliad Cenedlaethol Cymru")
_WELSH = re.compile(r"^(?:NDM\d+\s+)?(?:Gwelliant|Gwelliannau|Cynnig|Dadl|Gr\S*p|Bil|Rheoliadau|Gorchymyn|"
                    r"Gwrthodwyd|Derbyniwyd|Cyfnod)", re.I)
_ENGLISH = re.compile(r"^(?:NDM\d+\s+)?(?:Amendment|Amendments|Motion|Debate|Group|Bill|Regulations|Order|"
                      r"Legislative|Supplementary|Stage|Section|The\b)", re.I)
# who the chair's title stands for in the Fourth Assembly (May 2011 to April 2016)
CHAIRS = {"the deputy presiding officer": "David Melding", "the presiding officer": "Rosemary Butler"}


def parse_cdx(text):
    """{iso date: {'Voting'|'The': (timestamp, url)}} of archived Voting Record / Record PDFs, newest capture."""
    out = {}
    for line in (text or "").splitlines():
        parts = line.split()
        if len(parts) < 2 or not parts[0].isdigit():
            continue
        m = _DOC.search(parts[1])
        if not m:
            continue
        day = "{0}-{1}-{2}".format(m.group(5), m.group(4), m.group(3))
        kind = "Voting" if m.group(2).lower() == "voting" else "The"
        have = out.setdefault(day, {}).get(kind)
        if have is None or parts[0] > have[0]:
            out[day][kind] = (parts[0], parts[1])
    return out


def pdf_text(raw):
    with tempfile.NamedTemporaryFile(suffix=".pdf") as fh:
        fh.write(raw)
        fh.flush()
        return subprocess.run(["pdftotext", "-layout", fh.name, "-"], capture_output=True, check=True,
                              timeout=120).stdout.decode("utf-8", "replace")


def _chunks(line):
    """[(start column, text)] of a layout line split on runs of 2+ spaces."""
    return [(m.start(), m.group(0).strip()) for m in re.finditer(r"\S(?:.*?\S)?(?=\s{2,}|\s*$)", line)]


def _clean_name(name):
    name = re.sub(r"^(?:Yr Arglwydd|Y Fonesig|Syr)\s*/\s*", "", name).strip()
    m = re.match(r"^(?:Y Dirprwy Lywydd|Y Llywydd)\s*/\s*(.*)$", name)
    if m:
        name = m.group(1).strip()
    return name


def parse_voting_record(text):
    """[(n, title, result, for, against, abstain, [(name, side)])] of one Voting Record's text."""
    lines = text.replace("\f", "\n").splitlines()
    out, n = [], 0
    for i, line in enumerate(lines):
        t = _TOTALS.search(line)
        if not t:
            continue
        cols = [(line.find("O blaid"), "For"), (line.find("Yn erbyn"), "Against"), (line.find("Ymatal"), "Abstain")]
        # title and result: the non-empty lines back to the page heading
        head = []
        for back in range(i - 1, max(-1, i - 20), -1):
            s = lines[back].strip()
            if not s:
                continue
            if _PAGE_HEAD.search(s) or _TOTALS.search(s):
                break
            head.insert(0, s)
        result = head[-1] if head else ""
        titles = head[:-2] if len(head) > 2 else head[:1]
        english = [k for k, s in enumerate(titles) if k and _ENGLISH.match(s) and not _WELSH.match(s)]
        start = english[0] if english else len(titles) // 2
        title = re.sub(r"\s+", " ", " ".join(titles[start:])).strip()
        title = re.sub(r"^(NDM\d+ )?Amendment(\d+)$", r"\1Amendment \2", title)
        totals = {"For": int(t.group(1)), "Against": int(t.group(2)), "Abstain": int(t.group(3))}
        votes, overflow, pending, paged = [], [], None, False
        for line2 in lines[i + 1:]:
            s = line2.strip()
            if not s:
                continue
            if _TOTALS.search(s):
                break
            if _PAGE_HEAD.search(s):
                paged = True    # a long list runs on over the page, where its columns start again at the margin
                continue
            if paged and (_WELSH.match(s) or _ENGLISH.match(s)):
                break           # the next vote's title
            for start_col, chunk in _chunks(line2):
                if chunk == "Officer" and pending:
                    continue
                name = _clean_name(chunk)
                if name.lower() in ("the deputy presiding", "the presiding"):
                    name += " Officer"
                    pending = True
                name = CHAIRS.get(name.lower(), name)
                if paged:
                    overflow.append(name)
                else:
                    votes.append((name, min(cols, key=lambda c: abs(c[0] - start_col))[1]))
        for side in ("For", "Against", "Abstain"):     # names over the page fill the sides still short, in order
            short = totals[side] - sum(1 for _, x in votes if x == side)
            while short > 0 and overflow:
                votes.append((overflow.pop(0), side))
                short -= 1
        n += 1
        out.append((n, title, result, int(t.group(1)), int(t.group(2)), int(t.group(3)), votes))
    return out


def stage3_items(record_text):
    """English agenda items of the day's Record that are a bill's Stage 3 debate."""
    out = []
    for line in record_text.splitlines()[:200]:
        for _, chunk in _chunks(line):
            m = re.match(r"^\d+\.\s+(Stage 3\b.*)$", chunk)
            if m and "Bill" in m.group(1) and m.group(1) not in out:
                out.append(m.group(1).strip())
    return out


def store(conn, day, votes_list, context, idx, tax, wl, now):
    stored = ours = unplaced = 0
    notes = []
    for n, title, result, f, ag, ab, votes in votes_list:
        if context and not re.search(r"NDM\d+|Motion|Bill|Regulations|Order", title):
            title = "{0}: {1}".format(context, title)
        res = filt.filter_item(tax, wl, title)
        areas = res.issue_areas or []
        key = "sdvr{0}-{1}".format(day.replace("-", ""), n)
        conn.execute(
            "INSERT INTO sd_divisions (key, meeting_id, dated, title, total_for, total_against, total_abstain, "
            "result, areas, matched_terms, tier, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(key) DO UPDATE SET title=excluded.title, result=excluded.result, areas=excluded.areas, "
            "matched_terms=excluded.matched_terms, tier=excluded.tier, last_seen=excluded.last_seen",
            (key, None, day, title, f, ag, ab, result, json.dumps(areas), json.dumps(res.matched_terms or []),
             res.tier, now, now))
        stored += 1
        ours += 1 if areas else 0
        counted = tuple(sum(1 for _, x in votes if x == side) for side in ("For", "Against", "Abstain"))
        if counted != (f, ag, ab):
            notes.append("{0} vote {1}: names {2} != totals {3}".format(day, n, counted, (f, ag, ab)))
        for name, side in votes:
            mid = resolve_name(name, idx, {})
            if not mid:
                unplaced += 1
                mid = "name:" + " ".join(norm(name).split())
            conn.execute("INSERT OR REPLACE INTO sd_votes (division_key, member_id, member_name, result) "
                         "VALUES (?,?,?,?)", (key, mid, name, side))
    return stored, ours, unplaced, notes


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cdx-file", action="append", default=[], help="saved Wayback listings of the documents")
    ap.add_argument("--cache-dir", default="", help="keep each PDF here and read it from here next time")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=args.raw_dir)
    client.set_host_throttle("web.archive.org", THROTTLE_S)
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    now = datetime.datetime.now().isoformat(timespec="seconds")
    docs = {}
    for path in args.cdx_file:
        with open(path, encoding="utf-8") as fh:
            for day, kinds in parse_cdx(fh.read()).items():
                docs.setdefault(day, {}).update(kinds)
    idx = name_index(conn)
    gaps, notes = [], []
    days = stored = ours = unplaced = 0

    def fetch(ts, url):
        name = urllib.parse.unquote(url.rsplit("/documents/", 1)[-1]).replace("/", "_").replace(" ", "_")
        cached = os.path.join(args.cache_dir, name) if args.cache_dir else ""
        if cached and os.path.exists(cached):
            with open(cached, "rb") as fh:
                return fh.read()
        raw = client.get_bytes(RAW.format(ts=ts, url=url), FEED, "sdvr-" + name[:60], timeout=180, archive=False)
        if not raw.startswith(b"%PDF"):
            raise ValueError("not a PDF")
        if cached:
            os.makedirs(args.cache_dir, exist_ok=True)
            with open(cached, "wb") as fh:
                fh.write(raw)
        return raw

    for day in sorted(docs):
        if "Voting" not in docs[day]:
            continue
        try:
            text = pdf_text(fetch(*docs[day]["Voting"]))
        except (FetchError, ValueError, subprocess.SubprocessError) as exc:
            gaps.append("{0}: {1}".format(day, str(exc)[:120]))
            continue
        context = ""
        if "The" in docs[day]:
            try:
                items = stage3_items(pdf_text(fetch(*docs[day]["The"])))
                context = items[0] if len(items) == 1 else ""
            except (FetchError, ValueError, subprocess.SubprocessError) as exc:
                notes.append("{0}: Record not read ({1})".format(day, str(exc)[:80]))
        votes = parse_voting_record(text)
        days += 1
        if args.dry_run:
            stored += len(votes)
            for n, title, result, f, ag, ab, vs in votes:
                counted = tuple(sum(1 for _, x in vs if x == s) for s in ("For", "Against", "Abstain"))
                if counted != (f, ag, ab):
                    notes.append("{0} vote {1}: names {2} != totals {3}".format(day, n, counted, (f, ag, ab)))
            continue
        s, o, u, nn = store(conn, day, votes, context, idx, tax, wl, now)
        stored, ours, unplaced = stored + s, ours + o, unplaced + u
        notes.extend(nn)
        conn.commit()
    for g in gaps:
        print("  [gap] {0}: {1}".format(FEED, g))
    for m in notes[:100]:
        print("  [note] " + m)
    print("sd-voting-records: {0} day(s), {1} vote(s), {2} on our ground, {3} name(s) without a Senedd number, "
          "{4} count mismatch(es); {5} gap(s){6}".format(days, stored, ours, unplaced,
                                                         sum(1 for m in notes if "!=" in m), len(gaps),
                                                         " (dry run)" if args.dry_run else ""))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
