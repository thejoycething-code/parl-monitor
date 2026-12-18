#!/usr/bin/env python3
"""Senedd committee speeches on our ground, 2010 to late 2017, from Wayback
Machine copies of the committee transcripts the Assembly published as PDF
(18 December 2026, thread "Fill all remaining UK gaps").

    python3 tools/sd_committee_pdfs.py --budget-seconds 3600
    python3 tools/sd_committee_pdfs.py --dry-run --limit 5 --db /tmp/x.db

The Record (record.senedd.wales) serves committee contributions only from
November 2017: its pages for earlier meetings list who attended and nothing
else, and business.senedd.wales, which held the transcripts, is behind an
Azure firewall (never got round). The Assembly published each committee
meeting's transcript as a PDF named by the meeting's date ("22 September
2011.pdf") under senedd.assembly.wales/documents/s<doc id>/, and the
Internet Archive holds many of them.

A transcript names its committee and date on page 1, then "Committee members
in attendance" (each member with party lines), then the proceedings: each
turn starts "Name: ", with the words as spoken; a Welsh turn is followed by
its English translation under the same name, so consecutive turns by one
speaker are joined. Only Members in the attendance box are stored (a witness
is never stored); the member number comes from the names the Senedd tables
already hold (tools/sd_speeches_wayback.resolve_name). The heading is the
agenda item the turn falls under, from the contents list.

Writes sd_events ('sdp<doc id>-<n>' keys) and sd_committee_pdf_reads (one row
per document read, so a re-run reads only new ones). Exit 0, 3 (stored with
gaps), 1 (nothing read).
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from tools.sd_speeches_wayback import name_index, resolve_name  # noqa: E402

FEED = "sd-committees"
CDX = "https://web.archive.org/cdx/search/cdx"
RAW = "https://web.archive.org/web/{ts}id_/{url}"
PREFIXES = ("www.senedd.assembly.wales/documents/", "senedd.assembly.wales/documents/")
THROTTLE_S = 3
FLOOR, CEILING = "2010-01-01", "2017-11-21"     # the Record holds contributions from 22 Nov 2017

_MONTHS = {m: i + 1 for i, m in enumerate(
    ("january", "february", "march", "april", "may", "june", "july",
     "august", "september", "october", "november", "december"))}
# A transcript's file: "22 September 2011.pdf", sometimes with a suffix.
_DATED_FILE = re.compile(r"/documents/s(\d+)/(\d{1,2})\s+([A-Za-z]+)\s+(20\d\d)[^/]*\.pdf$", re.I)
_DAY_LINE = re.compile(r"^(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),?\s+"
                       r"(\d{1,2})\s+([A-Z][a-z]+)\s+(20\d\d)$")
_LABEL = re.compile(r"^([A-Z][\w'’.-]*(?:\s+(?:[A-Z][\w'’.-]*|ap|de|van|von|y))*"
                    r"(?:\s+\([^()]{2,80}\))?):\s+(\S.*)$")
_PARTY = re.compile(
    r"^(?:Llafur|Labour|Plaid Cymru|The Party of Wales|Ceidwadwyr Cymreig|Welsh Conservatives|"
    r"Democratiaid Rhyddfrydol Cymru|Welsh Liberal Democrats|UKIP Cymru|UKIP Wales|Annibynnol|"
    r"Independent|Plaid Diddymu|Abolish the Welsh Assembly Party)\b")
_PAGE_NOISE = re.compile(r"^(?:\d{1,3}|\[\d{1,4}\]|Bywgraffiad\|Biography|\d{2}/\d{2}/20\d\d|\d{1,2}[.:]\d{2}\s*(?:a\.m\.|p\.m\.)?)$")


def parse_cdx(text):
    """{doc id: (iso date, [(timestamp, url), ...] newest first)} for dated transcript PDFs."""
    out = {}
    for line in (text or "").splitlines():
        parts = line.split()
        if len(parts) < 2 or not parts[0].isdigit():
            continue
        ts, url = parts[0], parts[1]
        m = _DATED_FILE.search(urllib.parse.unquote(url))
        if not m:
            continue
        month = _MONTHS.get(m.group(3).lower())
        if not month:
            continue
        try:
            dated = datetime.date(int(m.group(4)), month, int(m.group(2))).isoformat()
        except ValueError:
            continue
        if not (FLOOR <= dated <= CEILING):
            continue
        entry = out.setdefault(m.group(1), (dated, []))
        entry[1].append((ts, url))
    return {k: (d, sorted(set(c), reverse=True)) for k, (d, c) in out.items()}


def pdf_lines(raw):
    """The PDF's text in reading order (pdftotext), as stripped lines; None where unreadable."""
    exe = shutil.which("pdftotext") or (
        "/opt/homebrew/bin/pdftotext" if os.path.exists("/opt/homebrew/bin/pdftotext") else None)
    if not exe or not raw or raw[:5] != b"%PDF-":
        return None
    try:
        out = subprocess.run([exe, "-q", "-enc", "UTF-8", "-", "-"], input=raw,
                             capture_output=True, timeout=180, check=True)
    except (OSError, subprocess.SubprocessError):
        return None
    text = out.stdout.decode("utf-8", "replace").replace("\f", "\n")
    return [" ".join(ln.split()) for ln in text.split("\n")]


def _block(lines, start_words, stop_words):
    """Lines after the first line matching start_words, up to one matching stop_words."""
    out, on = [], False
    for ln in lines:
        low = ln.lower()
        if not on:
            if any(w in low for w in start_words):
                on = True
            continue
        if any(w in low for w in stop_words):
            break
        out.append(ln)
    return out


def parse_transcript(lines):
    """(committee, iso date, members, [(name, heading, english-or-spoken text)]) or None when the
    document is not a committee transcript."""
    if not lines or not any("members in attendance" in ln.lower() for ln in lines[:400]):
        return None
    head = [ln for ln in lines[:40] if ln]
    committee, dated = "", None
    for i, ln in enumerate(head):
        if "Committee" in ln and not committee and not re.match(r"(?i)^committee (members|transcripts)", ln):
            committee = ln[4:] if ln.lower().startswith("the ") else ln
            if committee == "Committee" and i:          # an English name wrapped over two lines
                committee = re.sub(r"^The ", "", head[i - 1]) + " Committee"
        n = re.match(r"^(\d{2})/(\d{2})/(20\d\d)$", ln)
        if n and not dated:
            try:
                dated = datetime.date(int(n.group(3)), int(n.group(2)), int(n.group(1))).isoformat()
            except ValueError:
                pass
        m = _DAY_LINE.match(ln)
        if m and not dated and _MONTHS.get(m.group(2).lower()):
            try:
                dated = datetime.date(int(m.group(3)), _MONTHS[m.group(2).lower()],
                                      int(m.group(1))).isoformat()
            except ValueError:
                pass
    # Committee members: names in the attendance box, each followed by party lines.
    box = _block(lines, ("committee members in attendance", "members in attendance"),
                 ("others in attendance", "eraill yn bresennol", "swyddogion", "officials in attendance",
                  "dechreuodd y cyfarfod", "the meeting began"))
    members = []
    for i, ln in enumerate(box):
        if not ln or _PARTY.match(ln) or ln.startswith("(") or "Cadeirydd" in ln or "Chair" in ln:
            continue
        nxt = next((x for x in box[i + 1:i + 3] if x), "")
        words = ln.split()
        if _PARTY.match(nxt) and 2 <= len(words) <= 5 and ln[0].isupper():
            members.append(ln)
    # Contents: English item titles, used as headings.
    contents = []
    for ln in _block(lines, ("contents",), ("members in attendance", "aelodau’r pwyllgor", "aelodau'r pwyllgor")):
        if ln and not _PAGE_NOISE.match(ln) and len(ln) > 12:
            contents.append(ln)
    starts = [c[:40].lower() for c in contents]
    began = next((i for i, ln in enumerate(lines) if ln.lower().startswith("the meeting began")
                  or ln.lower().startswith("dechreuodd y cyfarfod")), None)
    if began is None:
        return committee, dated, members, []
    turns, heading, cur = [], "", None
    for ln in lines[began + 1:]:
        if not ln or _PAGE_NOISE.match(ln):
            continue
        low = ln[:40].lower()
        hit = next((c for c, st in zip(contents, starts)
                    if len(low) > 12 and (st.startswith(low) or low.startswith(st))), None)
        if hit:
            heading, cur = hit, None
            continue
        m = _LABEL.match(ln)
        if m and len(m.group(1).split()) <= 8:
            name = m.group(1)
            if turns and turns[-1][0] == name and turns[-1][1] == heading:
                cur = turns[-1]
                cur[2].append(m.group(2))
            else:
                cur = [name, heading, [m.group(2)]]
                turns.append(cur)
            continue
        if cur is not None:
            cur[2].append(ln)
    return committee, dated, members, [(n, h, " ".join(t)) for n, h, t in turns]


def is_member(name, members, idx=None):
    """True when a speaker label is one of the Members in the attendance box (by full name,
    or by surname when one Member alone has it), or a minister named in brackets whom the
    Senedd tables know ("The First Minister (Carwyn Jones)")."""
    inner = re.search(r"\(([^()]+)\)\s*$", name)
    if inner and idx is not None and resolve_name(inner.group(1).strip(), idx, {}):
        return True
    bare = re.sub(r"\s*\([^()]*\)\s*$", "", name).strip()
    if bare in members:
        return True
    sur = bare.split()[-1] if bare.split() else ""
    hits = [m for m in members if m.split()[-1] == sur]
    return len(hits) == 1 and not re.match(r"^(?:Mr|Mrs|Ms|Miss|Dr|Professor)\b", bare)


def held(conn):
    return {r[0] for r in conn.execute("SELECT doc_id FROM sd_committee_pdf_reads")}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--budget-seconds", type=float, default=3600)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true", help="read and count, store nothing")
    ap.add_argument("--gaps-ok", action="store_true")
    ap.add_argument("--cdx-file", action="append", default=[], help="read a saved CDX listing instead")
    ap.add_argument("--cache-dir", default=os.environ.get("SD_PDFS_CACHE", ""),
                    help="keep each PDF here, so a re-read after a reader fix fetches nothing")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=args.raw_dir)
    client.set_host_throttle("web.archive.org", THROTTLE_S)
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    now = datetime.datetime.now().isoformat(timespec="seconds")
    docs, gaps = {}, []
    listings = [open(p, encoding="utf-8").read() for p in args.cdx_file]
    if not listings:
        for i, prefix in enumerate(PREFIXES):
            q = urllib.parse.urlencode([("url", prefix), ("matchType", "prefix"), ("filter", "statuscode:200"),
                                        ("collapse", "urlkey"), ("fl", "timestamp,original")])
            try:
                listings.append(client.get_text(CDX + "?" + q, FEED, "wayback-cdx-sd-docs-{0}".format(i),
                                                timeout=900, archive=False))
            except FetchError as exc:
                gaps.append("index {0}: {1}".format(prefix, str(exc)[:120]))
    for text in listings:
        for k, (d, caps) in parse_cdx(text).items():
            docs.setdefault(k, (d, []))[1].extend(caps)
    done = set() if os.environ.get("SD_PDFS_REDO") == "1" else held(conn)   # re-read after a reader fix
    todo = sorted((k for k in docs if k not in done), key=lambda k: docs[k][0], reverse=True)
    if args.limit:
        todo = todo[:args.limit]
    print("sd-committee-pdfs: {0} dated document(s) archived, {1} to read".format(len(docs), len(todo)))
    idx = name_index(conn)
    started, read, transcripts, turns_n, ours, unplaced = time.monotonic(), 0, 0, 0, 0, 0
    for k in todo:
        if time.monotonic() - started > args.budget_seconds:
            gaps.append("budget")
            print("  time budget reached after {0} document(s)".format(read))
            break
        dated, caps = docs[k]
        raw, err = None, None
        cached = os.path.join(args.cache_dir, k + ".pdf") if args.cache_dir else None
        if cached and os.path.exists(cached):
            with open(cached, "rb") as fh:
                raw = fh.read()
        for ts, url in ([] if raw else sorted(set(caps), reverse=True)[:3]):
            try:
                raw = client.get_bytes(RAW.format(ts=ts, url=url), FEED, "sd-doc-" + k, timeout=180,
                                        archive=False)
                if cached and raw[:5] == b"%PDF-":
                    os.makedirs(args.cache_dir, exist_ok=True)
                    with open(cached, "wb") as fh:
                        fh.write(raw)
                break
            except FetchError as exc:
                err = exc
        if raw is None:
            gaps.append(k)
            print("  [gap] {0}: document s{1}: {2}".format(FEED, k, str(err)[:120]))
            continue
        read += 1
        parsed = parse_transcript(pdf_lines(raw) or [])
        if parsed is None:
            if not args.dry_run:
                conn.execute("INSERT OR REPLACE INTO sd_committee_pdf_reads (doc_id, dated, committee, turns, "
                             "ours, read_on) VALUES (?,?,?,?,?,?)", (k, dated, None, 0, 0, now))
            continue
        committee, day, members, turns = parsed
        day = day or dated
        transcripts += 1
        n_ours = 0
        titles = {}
        for n, (name, heading, words) in enumerate(turns, 1):
            # "The First Minister (Carwyn Jones)" once, then "The First Minister": carry the name on.
            inner = re.match(r"^(.*?)\s*\(([^()]+)\)\s*$", name)
            if inner:
                titles[inner.group(1).strip().lower()] = inner.group(2).strip()
            elif name.lower() in titles:
                name = "{0} ({1})".format(name, titles[name.lower()])
            if not is_member(name, members, idx):
                continue
            turns_n += 1
            # The agenda item is the title, as the Record reader (tools/sd_committees.py) and the
            # NI and Westminster committee readers do: a Member's turn in an evidence session on
            # a bill on our ground is on our ground.
            matches = filt.match_passages(tax, wl, words, title=heading or "")
            if not matches:
                continue
            areas, terms, excerpt = filt.aggregate_passages(matches)
            if not areas:
                continue
            inner = re.search(r"\(([^()]+)\)\s*$", name)
            shown = inner.group(1).strip() if inner else re.sub(r"\s*\([^()]*\)\s*$", "", name)
            mid = resolve_name(shown, idx, titles)
            if not mid:
                unplaced += 1
                continue
            n_ours += 1
            if args.dry_run:
                continue
            conn.execute(
                "INSERT INTO sd_events (key, member_id, member_name, dated, heading, areas, matched_terms, "
                "excerpt, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT(key) DO UPDATE SET "
                "areas=excluded.areas, matched_terms=excluded.matched_terms, excerpt=excluded.excerpt, "
                "last_seen=excluded.last_seen",
                ("sdp{0}-{1}".format(k, n), mid, shown, day,
                 "{0} -- {1}".format(committee, heading).strip(" -") if heading else committee,
                 json.dumps(areas), json.dumps(terms), excerpt, now, now))
        ours += n_ours
        if not args.dry_run:
            conn.execute("INSERT OR REPLACE INTO sd_committee_pdf_reads (doc_id, dated, committee, turns, ours, "
                         "read_on) VALUES (?,?,?,?,?,?)", (k, day, committee, len(turns), n_ours, now))
            conn.commit()
        if read % 50 == 0:
            print("  ...{0} document(s), {1} transcript(s), {2} on our ground (at {3})".format(
                read, transcripts, ours, day), flush=True)
    print("done: {0} document(s) read, {1} transcript(s), {2} Member turn(s), {3} on our ground, "
          "{4} unplaced; {5} gap(s)".format(read, transcripts, turns_n, ours, unplaced, len(gaps)))
    if not read:
        return 1
    if gaps:
        print("  [gap] {0} recorded gaps; publishing what it stored. Not a failure.".format(FEED))
        return 0 if args.gaps_ok else 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
