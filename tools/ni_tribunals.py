#!/usr/bin/env python3
"""Northern Ireland Industrial Tribunals and Fair Employment Tribunal
decisions -> uk_court_rulings (src/ingest/ni_tribunals.py; 22 December 2026).

    python3 tools/ni_tribunals.py                    # the weekly: this year and last
    python3 tools/ni_tribunals.py --from-year 2007   # the back-fill (jobs/ni-tribunals-backfill.sh)

For each year (newest first) and each type of claim in ni_tribunals.CLAIMS,
the tribunal's search is run, every page listed, and each decision not yet
held is downloaded (a postback that answers the PDF), its words matched
through the courts' gate (src/court_gate.py) and stored once, areas '[]' when
off our ground, so a re-run reads only what is new. A decision has no address
of its own, so its row links the search page and names the case reference.
Exit 3 when a lane could not be read to the end (a gap, not a failure);
--gaps-ok exits 0 instead, for the Sunday pull.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import court_gate, db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.ingest import ni_tribunals as nt  # noqa: E402

FEED = "ni-tribunals"
HOST = "oitfet.employmenttribunalsni.co.uk"
# Terms a Fair Employment case cannot rest on: the tribunal's subject is the
# claimant's community background, so "Roman Catholic faith" names a side of
# a sectarian claim, not a belief on our ground (22 December 2026: 5 of the
# first 16 matches were sectarian claims matched on it alone).
DROP = ("catholic faith",)
PACE_SECONDS = 2.0


class Session:
    """One search session: the form's cookies, sent back on every POST."""

    def __init__(self, client):
        self.client = client
        self.cookie = ""

    def start(self):
        page = self.client.get_text(nt.SEARCH, FEED, "form", archive=False, timeout=60)
        self.cookie = "; ".join(c.split(";", 1)[0] for c in self.client.last_set_cookies)
        return page

    def post(self, fields, slug, raw=False, archive=False):
        headers = {"Cookie": self.cookie, "Referer": nt.SEARCH}
        if raw:
            return self.client.post_form(nt.SEARCH, fields, FEED, slug, headers=headers,
                                         encoding="latin-1", timeout=120).encode("latin-1")
        page = self.client.post_form(nt.SEARCH, fields, FEED, slug, headers=headers, timeout=120,
                                     archive=archive)
        if nt.is_error(page):
            raise FetchError(nt.SEARCH, FEED, slug, 1, "the tribunal's site answered its error page")
        return page


def held(conn):
    return {r[0] for r in conn.execute("SELECT key FROM uk_court_rulings WHERE key LIKE 'nit:%'")}


def words(raw):
    """A decision's words. Decisions from about 2020 are PDFs; older ones are
    the tribunal's binary Word .doc files (observed 22 December 2026), read
    through macOS textutil on the Mini or LibreOffice where installed."""
    from src import prov_fetch
    if raw.startswith(b"%PDF"):
        return " ".join(prov_fetch.pdf_text(raw).split())
    if raw.startswith(b"PK"):
        return " ".join(_docx_text(raw).split())
    if raw.startswith(OLE_MAGIC):
        return " ".join(_doc_text(raw).split())
    raise ValueError("neither a PDF nor a Word file")


OLE_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"


def _docx_text(raw):
    import io
    import re
    import zipfile
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        xml = z.read("word/document.xml").decode("utf-8", "replace")
    return re.sub(r"<[^>]+>", " ", xml.replace("</w:p>", "\n"))


def _doc_text(raw):
    import shutil
    import subprocess
    import tempfile
    from src import au_states_votes
    if shutil.which("textutil"):
        return "\n".join(au_states_votes.doc_paragraphs(raw))
    office = shutil.which("soffice") or shutil.which("libreoffice")
    if not office:
        raise ValueError("an old Word .doc needs textutil or LibreOffice")
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, "in.doc")
        with open(src, "wb") as f:
            f.write(raw)
        subprocess.run([office, "--headless", "--convert-to", "txt:Text", "--outdir", d, src],
                       capture_output=True, timeout=180, check=True)
        with open(os.path.join(d, "in.txt"), encoding="utf-8", errors="replace") as f:
            return f.read()


def store(conn, d, text, tax, wl, now):
    hit = court_gate.classify(filt, tax, wl, d.title, text, drop=DROP) if text else None
    if hit:
        res, terms, excerpt = hit
        areas, tier = res.issue_areas, res.tier
    else:
        areas, terms, excerpt, tier = [], [], None, None
    title = "{0} ({1})".format(d.title, d.case_id)
    conn.execute(
        "INSERT INTO uk_court_rulings (key, jurisdiction, court, title, ncn, judges, decided, url, pdf_url, "
        "areas, matched_terms, tier, excerpt, read, first_seen, last_seen) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(key) DO UPDATE SET "
        "court=excluded.court, title=excluded.title, decided=excluded.decided, areas=excluded.areas, "
        "matched_terms=excluded.matched_terms, tier=excluded.tier, excerpt=excluded.excerpt, "
        "read=excluded.read, last_seen=excluded.last_seen",
        (d.key, "northern-ireland", d.court, title, d.case_id, "[]", d.decided or None, nt.SEARCH, None,
         json.dumps(areas), json.dumps(terms[:8]), tier, (excerpt or "")[:400] or None,
         "read" if text else "title", now, now))
    return bool(hit)


def pull_lane(conn, client, tax, wl, year, claim, now, gaps, deadline, have, stats, dry_run=False):
    label = "{0} {1}".format(year, claim)
    print("  {0}".format(label), flush=True)
    s = Session(client)
    try:
        page = s.start()
        page = s.post(nt.add_claim(page, year, claim), "add")
        slug = "{0}-{1}".format(year, "".join(ch for ch in claim.lower() if ch.isalnum())[:24])
        page = s.post(nt.search(page, year), "search-" + slug, archive=True)
    except FetchError as exc:
        gaps.append("{0}: search not run ({1})".format(label, exc.cause))
        return
    listed, n, seen = nt.total(page), 1, 0
    while True:
        for d in nt.parse(page):
            stats["listed"] += 1
            seen += 1
            if d.key in have:
                continue
            if time.time() > deadline:
                gaps.append("{0}: time budget spent on page {1}".format(label, n))
                return
            text = ""
            try:
                text = words(s.post(nt.postback(page, year, d.target), "pdf", raw=True))
            except (FetchError, ValueError, OSError) as exc:  # stored by its listing; read again next run
                gaps.append("{0}: {1} not read ({2})".format(label, d.case_id, getattr(exc, "cause", exc)))
                continue
            have.add(d.key)
            stats["read"] += 1
            if dry_run:
                hit = court_gate.classify(filt, tax, wl, d.title, text, drop=DROP)
                if hit:
                    stats["ours"] += 1
                    print("  OURS {0} {1} {2} {3}".format(d.decided, d.case_id, d.title[:60], hit[1][:4]), flush=True)
                continue
            stats["ours"] += store(conn, d, text, tax, wl, now)
            if stats["read"] % 25 == 0:
                conn.commit()
                print("  ...{0} read, {1} on our ground (at {2})".format(stats["read"], stats["ours"], label),
                      flush=True)
        if not dry_run:
            conn.commit()
        target = nt.next_page(page)
        if not target or (listed is not None and seen >= listed):
            return
        try:
            n += 1
            page = s.post(nt.postback(page, year, target), "search-{0}-p{1}".format(slug, n), archive=True)
        except FetchError as exc:
            gaps.append("{0}: page {1} of {2} records not read ({3})".format(label, n, listed, exc.cause))
            return


def main(argv=None):
    this_year = datetime.date.today().year
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-year", type=int, default=this_year - 1)
    ap.add_argument("--to-year", type=int, default=this_year)
    ap.add_argument("--budget-seconds", type=int, default=3000)
    ap.add_argument("--dry-run", action="store_true", help="read and gate, store nothing")
    ap.add_argument("--regate", action="store_true", help="only narrow the held decisions by their stored terms")
    ap.add_argument("--gaps-ok", action="store_true",
                    help="exit 0 with gaps (recorded in the gaps table): the Sunday pull's step")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    now = datetime.datetime.now().isoformat(timespec="seconds")
    conn = db.init_db(db.connect(args.db))
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    if args.regate:
        held_ours, off = court_gate.regate_held(conn, "nit:", tax, wl, DROP)
        print("NI tribunals re-gate: {0} held on our ground, {1} now off".format(held_ours, off))
        conn.commit()
        return 0
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    client.set_host_throttle(HOST, PACE_SECONDS)
    deadline = time.time() + args.budget_seconds
    have, gaps = held(conn), []
    stats = {"listed": 0, "read": 0, "ours": 0}
    for year in range(args.to_year, max(args.from_year, nt.FIRST_YEAR) - 1, -1):
        for claim in nt.CLAIMS:
            pull_lane(conn, client, tax, wl, year, claim, now, gaps, deadline, have, stats, args.dry_run)
    print("NI tribunals {0}..{1}: {2} listed, {3} read, {4} on our ground".format(
        args.from_year, args.to_year, stats["listed"], stats["read"], stats["ours"]))
    if gaps and not args.dry_run:
        db.record_gaps(conn, FEED, gaps)
    elif gaps:
        print("\n".join(gaps))
    conn.commit()
    conn.close()
    return 3 if gaps and not args.gaps_ok else 0


if __name__ == "__main__":
    sys.exit(main())
