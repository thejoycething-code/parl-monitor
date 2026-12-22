#!/usr/bin/env python3
"""Tasmanian divisions from the Wayback Machine's copies of the Parliament's
own records (Christopher, 2 December 2026: "Do 1 through 5", the third being
Tasmania from the Wayback Machine while the Parliament's hosts are closed to
us: search.parliament.tas.gov.au's robots.txt disallows everything since
November, and www.parliament.tas.gov.au answers a bot check).

Only web.archive.org is asked; no Parliament of Tasmania host ever is. Two
kinds of archived record are read:

  * the Votes and Proceedings PDFs of each House (both Houses 2018 to 2022
    under /ha|lc/proceedings/<year>/Votes/, and the newer
    /__data/assets/pdf_file/.../v<no>-<ddmmyy>.pdf and VOP<no><yymmdd>.pdf),
    dated by their own head, divisions by src/au_states_votes.parse_tas_votes;
  * the daily Hansard Word files the Parliament's search engine served
    ("HA Wednesday 26 October 2016.docx"; mostly 2014 to 2018), divisions by
    the tas-votes reader's own parse_tas, and the few daily Hansard PDFs the
    older search engine served under www.../ParliamentSearch/isysquery/
    ("HA Thursday 13 April 2017.pdf"), read as the Votes PDFs are.

The Wayback CDX index lists the captures (one query per path); each file is
read once, from its latest capture that serves (older captures, under any
listed path, when the newest is missing), through the raw (id_) form, and noted in
aus_reads as 'tas-wayback:<file name>'. A sitting day another route already
read (the tas-votes reader's Hansard) is never stored twice: its divisions
keep that record. Divisions are stored as the tas-votes reader's are
(aus_divisions 'tas:<date>:<house>:<n>'), with the original URL as source and
'wayback <capture>' in the day's record. 2010 to 2013 are hardly archived.

    python3 tools/au_tas_wayback.py [--db PATH] [--max-files N] [--budget-seconds S]

Exit 3 when files remain (the Mini's backfill runs it again), 0 when every
listed file is read. The Mac Mini only: the cloud proxy refuses archive.org.
"""

from __future__ import annotations

import argparse
import datetime
import os
import re
import shutil
import subprocess
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import au_states_votes as votes, db, drain  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import GuardedClient  # noqa: E402

FEED = "au-tas-wayback"
CDX = "https://web.archive.org/cdx/search/cdx"
RAW = "https://web.archive.org/web/{ts}id_/{url}"
THROTTLE_S = 5.0
MAX_FILES = 120
MAX_CAPTURES = 4
QUERIES = (
    ("www.parliament.tas.gov.au/ha/proceedings/", r".*/[Vv]otes/.*\.pdf"),
    ("www.parliament.tas.gov.au/lc/proceedings/", r".*/[Vv]otes/.*\.pdf"),
    ("www.parliament.tas.gov.au/__data/assets/pdf_file/", r".*/[Vv]([Oo][Pp])?[-0-9.]+\.pdf"),
    ("search.parliament.tas.gov.au/search/isysquery/", r".*/(HA|LC)%20[A-Za-z]+day%20.*\.docx"),
    ("www.parliament.tas.gov.au/ParliamentSearch/isysquery/", r".*/doc/(HA|LC)%20[A-Za-z]+day%20.*\.pdf"),
)
HANSARD_NAME = re.compile(r"^(HA|LC) [A-Za-z]+day (\d{1,2} [A-Za-z]+ \d{4})\.(?:docx|pdf)$")
PAGE_FOOT = re.compile(r"(?m)^[ \t]*\d{1,4}[ \t]{5,}\d{1,2} [A-Z][a-z]+ \d{4}[ \t]*\n")
VOTES_NAME = re.compile(r"^v(op)?[-0-9.]+\.pdf$", re.I)
HOUSES = {"HA": "House of Assembly", "LC": "Legislative Council"}


def parse_cdx(text):
    """[(timestamp, original url)] of a CDX listing (space-separated lines,
    timestamp then original first)."""
    out = []
    for line in (text or "").splitlines():
        parts = line.split()
        if len(parts) >= 2 and re.match(r"^\d{14}$", parts[0]):
            out.append((parts[0], parts[1]))
    return out


def candidates(rows):
    """{file name: {kind, house, ts, url, date}}: every Votes and Proceedings
    PDF and daily Hansard Word file in the listings, its latest capture."""
    out = {}
    for ts, url in rows:
        path = urllib.parse.urlsplit(url).path
        name = urllib.parse.unquote(path.rsplit("/", 1)[-1])
        low = path.lower()
        m = HANSARD_NAME.match(name)
        if m:
            item = {"kind": "hansard", "house": m.group(1), "date": votes.iso_dmy_words(m.group(2))}
        elif name.lower().endswith(".pdf") and ("/votes/" in low or VOTES_NAME.match(name)):
            if "not available" in name.lower():
                continue
            house = "LC" if "/lc/" in low or name.lower().startswith("vop") else "HA"
            item = {"kind": "votes", "house": house, "date": None}
        else:
            continue
        key = "{0}-{1}".format(item["house"], name.lower())
        caps = out[key]["captures"] if key in out else []
        caps.append((ts, url))
        if key not in out or ts > out[key]["ts"]:
            item.update(ts=ts, url=url, name=name)
            out[key] = item
        out[key]["captures"] = caps
    for item in out.values():
        item["captures"] = sorted(set(item["captures"]), reverse=True)
    return out


def pdf_text(raw):
    exe = shutil.which("pdftotext") or next(
        (p for p in ("/opt/homebrew/bin/pdftotext", "/usr/local/bin/pdftotext") if os.path.exists(p)), None)
    if not exe:
        raise RuntimeError("pdftotext (poppler) not installed")
    out = subprocess.run([exe, "-layout", "-enc", "UTF-8", "-", "-"], input=raw, capture_output=True,
                         timeout=120, check=True)
    return out.stdout.decode("utf-8", "replace")


def hansard_pdf_divisions(text):
    """Divisions from a daily Hansard PDF's layout text (the search engine's
    PDF copies, 2017): the Votes and Proceedings layout ("The House divided",
    AYES/NOES columns), so parse_tas_votes reads it once the page footers
    ("63   2 May 2017") that split a column are gone; each result is the first
    line after its division that reads as one ("Motion negatived.")."""
    text = PAGE_FOOT.sub("", text.replace("\f", ""))
    text = re.sub(r"\n(?:[ \t]*\n){2,}", "\n\n", text)
    divs = votes.parse_tas_votes(text)
    lines = text.splitlines()
    heads = [i for i, line in enumerate(lines) if votes.TASV_HEAD.search(line)]
    if len(heads) == len(divs):
        for d, i in zip(divs, heads):
            if d.get("result"):
                continue
            for line in lines[i + 1:i + 60]:
                s = line.strip()
                if s and votes.TAS_RESULT.match(s):
                    d["result"] = s
                    break
    return divs


def read_files(conn):
    return {r[0][len("tas-wayback:"):].lower() for r in conn.execute(
        "SELECT source FROM aus_reads WHERE source LIKE 'tas-wayback:%'")}


def done_days(conn):
    """(date, chamber) days another route has read with a record."""
    return {(d, c) for d, c, t in conn.execute(
        "SELECT date, chamber, toc_id FROM aus_hansard_days WHERE state='tas'") if t}


def note(conn, key, today, n, status):
    conn.execute("INSERT INTO aus_reads (source, last_seen, items, status) VALUES (?,?,?,?) "
                 "ON CONFLICT(source) DO UPDATE SET last_seen=excluded.last_seen, items=excluded.items, "
                 "status=excluded.status", ("tas-wayback:" + key, today, n, status))
    conn.commit()


def store_file(conn, tax, item, divs, date, today):
    """Store one record's divisions unless its day is already held; returns
    (status, on our ground)."""
    import au_states as st
    chamber = HOUSES[item["house"]]
    if (date, chamber) in done_days(conn):
        return "held", 0
    ours = st._store_record(conn, tax, "tas", date, chamber, divs, item["url"], today,
                            "wayback {0} {1}".format(item["ts"], item["name"]))
    return READ_OK, ours


# Reads noted "ok" were made before the Council's Noes column (starting left
# of its head) was cut midway between the heads (22 December 2026): a day of
# theirs whose lists do not fit the counts is forgotten once and read again.
READ_OK = "ok2"


def forget_misread(conn):
    """Forget the days read before READ_OK whose stored lists do not fit
    their counts (a side over its count, or the total short); how many."""
    rows = conn.execute(
        "SELECT DISTINCT h.date, h.chamber, h.toc_id FROM aus_hansard_days h JOIN aus_divisions d "
        "ON d.state=h.state AND d.date=h.date AND d.chamber=h.chamber "
        "WHERE h.state='tas' AND h.toc_id LIKE 'wayback %' AND d.superseded IS NULL AND ("
        "(SELECT COUNT(*) FROM aus_votes v WHERE v.division_key=d.division_key AND v.vote='aye') > d.ayes "
        "OR (SELECT COUNT(*) FROM aus_votes v WHERE v.division_key=d.division_key AND v.vote='no') > d.noes "
        "OR (SELECT COUNT(*) FROM aus_votes v WHERE v.division_key=d.division_key AND v.vote IN ('aye', 'no')) "
        "!= COALESCE(d.ayes, 0) + COALESCE(d.noes, 0))").fetchall()
    n = 0
    for date, chamber, toc in rows:
        parts = toc.split(" ", 2)
        if len(parts) < 3:
            continue
        house = "LC" if chamber == "Legislative Council" else "HA"
        src = "tas-wayback:{0}-{1}".format(house, parts[2]).lower()
        # A file's key keeps the case it was listed under ('LC-VOT003190321.pdf').
        if conn.execute("SELECT 1 FROM aus_reads WHERE LOWER(source)=? AND status='ok'", (src,)).fetchone():
            conn.execute("DELETE FROM aus_reads WHERE LOWER(source)=?", (src,))
            conn.execute("DELETE FROM aus_hansard_days WHERE state='tas' AND date=? AND chamber=? AND toc_id=?",
                         (date, chamber, toc))
            n += 1
    conn.commit()
    return n


def fetch(client, item, tries=MAX_CAPTURES):
    """The file's bytes from its newest capture that serves; an older capture
    (under the same or another path) when the newest is missing, and the
    newest once more at the end. The capture used goes into the item."""
    caps = item.get("captures") or [(item["ts"], item["url"])]
    order = caps[:tries] + caps[:1]
    slug = "tas-wayback-" + re.sub(r"[^A-Za-z0-9.-]+", "-", item["name"])
    err = None
    for ts, url in order:
        try:
            raw = client.get_bytes(RAW.format(ts=ts, url=url), FEED, slug, archive=False)
        except FetchError as e:
            err = e
            continue
        item.update(ts=ts, url=url)
        return raw
    raise err


def read_one(conn, client, tax, item, today):
    raw = fetch(client, item)
    if item["kind"] == "hansard" and item["name"].lower().endswith(".pdf"):
        divs, date = hansard_pdf_divisions(pdf_text(raw)), item["date"]
    elif item["kind"] == "hansard":
        divs, date = votes.parse_tas(votes.docx_body(raw)), item["date"]
    else:
        text = pdf_text(raw)
        divs, date = votes.parse_tas_votes(text), votes.tas_votes_date(text)
    if not date:
        return "no date", 0, 0
    status, ours = store_file(conn, tax, item, divs, date, today)
    return status, len(divs), ours


def make_client(raw_dir=None):
    client = HttpClient(raw_dir=raw_dir or os.path.join(ROOT, "data", "raw"), throttle=THROTTLE_S)
    client.set_host_throttle("web.archive.org", THROTTLE_S)
    return GuardedClient(client, FEED)


def run(conn, client, tax, today, budget, max_files):
    import au_states as st
    rows = []
    for prefix, rx in QUERIES:
        q = urllib.parse.urlencode([("url", prefix), ("matchType", "prefix"), ("filter", "statuscode:200"),
                                    ("filter", "original:" + rx), ("fl", "timestamp,original")])
        try:
            rows += parse_cdx(client.get_text(CDX + "?" + q, FEED, "tas-wayback-cdx-" + prefix.split("/")[1]))
        except FetchError as e:
            st._gap(conn, today, "Tasmania Wayback index {0}: {1}".format(prefix, st._cause(e)))
            return None
    todo = candidates(rows)
    forget_misread(conn)
    seen = read_files(conn)
    left = sorted((k for k in todo if k.lower() not in seen), key=lambda k: (todo[k]["kind"], todo[k]["ts"]))
    stats = {"files": len(todo), "read": 0, "divisions": 0, "ours": 0, "held": 0, "gaps": 0}
    for key in left[:max_files]:
        if budget.exhausted():
            break
        try:
            status, n, ours = read_one(conn, client, tax, todo[key], today)
        except FetchError as e:
            st._gap(conn, today, "Tasmania Wayback {0}: {1}".format(todo[key]["name"], st._cause(e)))
            stats["gaps"] += 1
            continue
        except Exception as e:                                  # noqa: BLE001
            st._gap(conn, today, "Tasmania Wayback {0}: unreadable ({1})".format(todo[key]["name"], str(e)[:80]))
            note(conn, key, today, 0, "unreadable")
            stats["gaps"] += 1
            continue
        note(conn, key, today, n, status)
        stats["read"] += 1
        stats["divisions"] += n if status in ("ok", READ_OK) else 0
        stats["ours"] += ours
        stats["held"] += status == "held"
    stats["left"] = len(left) - stats["read"] - stats["gaps"]
    return stats


def main(argv=None):
    import au_states as st
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--max-files", type=int, default=MAX_FILES)
    ap.add_argument("--budget-seconds", type=float, default=drain.DEFAULT_S)
    ap.add_argument("--raw-dir")
    ap.add_argument("--date")
    args = ap.parse_args(argv)
    today = args.date or datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    from src import au_states_store
    au_states_store.ensure_schema(conn)
    stats = run(conn, make_client(args.raw_dir), st.load_taxonomy(None), today,
                drain.Budget(args.budget_seconds), args.max_files)
    conn.commit()
    conn.close()
    if stats is None:
        return 3
    print("au-tas-wayback: {files} archived records listed; {read} read this run ({held} days already "
          "held), {divisions} divisions stored, {ours} on our ground; {gaps} gap(s); {left} left".format(**stats))
    return 3 if stats["left"] > 0 or stats["gaps"] else 0


if __name__ == "__main__":
    sys.exit(main())
