#!/usr/bin/env python3
"""Northern Ireland Assembly committee evidence sessions on our ground
(16 December 2026, thread "Fill all remaining UK gaps").

    python3 tools/ni_committee_evidence.py                    # every session the list offers
    python3 tools/ni_committee_evidence.py --sessions latest  # the current session only (the weekly)
    python3 tools/ni_committee_evidence.py --dry-run --limit 5

The open data's Hansard is plenary only (tools/ni_committees.py), so NI
committee scrutiny was a gap Scotland and Wales do not have. The Assembly's
AIMS portal lists every published committee Official Report ("Minutes of
Evidence") at aims.niassembly.gov.uk/officialreport/minutesofevidence.aspx,
one session and committee at a time through its ASP.NET form (a read-only
listing postback, as for Quebec's sittings). Each report
(minutesofevidencereport.aspx?AgendaId=N) marks every MLA's contribution
with a link carrying the member's AIMS PersonId (per=N), the same id the
open data's plenary speeches use; witnesses and officials carry no link and
are skipped.

Contributions are classified passage by passage (src/filter.match_passages)
and stored only with an area, in ni_speeches with 'nic<AgendaId>-<anchor>'
keys and a "Committee -- item" heading; ni_committee_reads records each
report read, so a re-run reads only new ones. A failed fetch is a gap.

Exit 0, 3 (stored with gaps), 1 (nothing read).
"""

from __future__ import annotations

import argparse
import datetime
import html as _html
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "ni-committee-evidence"
LIST_URL = "https://aims.niassembly.gov.uk/officialreport/minutesofevidence.aspx"
REPORT_URL = "https://aims.niassembly.gov.uk/officialreport/minutesofevidencereport.aspx?AgendaId={0}"
P = "ctl00$MainContentPlaceHolder$"
GRID = P + "MinutesOfEvidenceGridView"
MONTHS = {m: i for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July",
                                      "August", "September", "October", "November", "December"], 1)}


def _options(page, name):
    """[(value, label)] of a select, and the selected value."""
    m = re.search(r'<select name="{0}"[^>]*>(.*?)</select>'.format(re.escape(P + name)), page, re.S)
    if not m:
        return [], None
    opts = [(v, _html.unescape(t).strip()) for v, t in
            re.findall(r'<option(?: selected="selected")? value="([^"]*)">([^<]*)', m.group(1))]
    sel = re.search(r'<option selected="selected" value="([^"]*)"', m.group(1))
    return opts, (sel.group(1) if sel else (opts[0][0] if opts else None))


def form_state(page):
    """The form's hidden fields and both dropdowns' current values."""
    f = {n: _html.unescape(v) for n, v in
         re.findall(r'<input type="hidden" name="([^"]+)" id="[^"]*" value="([^"]*)"', page)}
    for name in ("SessionDropDownList", "CommitteeDropDownList"):
        _opts, sel = _options(page, name)
        if sel is not None:
            f[P + name] = sel
    return f


def list_rows(page):
    """[(agenda id, iso date)] of a listing page."""
    out, seen = [], set()
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S):
        a = re.search(r"AgendaId=(\d+)", row)
        d = re.search(r'DateLabel">\s*(\d{1,2}) (\w+) (\d{4})', row)
        if a and d and d.group(2) in MONTHS and a.group(1) not in seen:
            seen.add(a.group(1))
            out.append((a.group(1), "{0}-{1:02d}-{2:02d}".format(d.group(3), MONTHS[d.group(2)], int(d.group(1)))))
    return out


def grid_pages(page):
    return sorted({int(n) for n in re.findall(r"Page\$(\d+)", page)})


def parse_report(page):
    """(committee title, [(anchor, person id, speaker, item heading, text)]) of one report."""
    h2 = re.search(r"<h2>([^<]+)</h2>", page)
    title = _html.unescape(h2.group(1)).strip() if h2 else ""
    committee = re.split(r", meeting on ", title)[0]
    out, heading = [], ""
    for kind, anchor, body in re.findall(
            r"<div class='(Report|Contribution)'><a name='(\d+)'></a>(.*?)</div>", page, re.S):
        text = _html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body))).strip()
        if kind == "Report":
            heading = text
            continue
        per = re.search(r"details\.aspx\?[^\"']*?per=(\d+)", body)
        if not per:
            continue
        b = re.search(r"<b>(.*?)</b>", body, re.S)
        speaker = _html.unescape(re.sub(r"<[^>]+>", "", b.group(1))).strip().rstrip(":") if b else ""
        if b:
            text = _html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body.replace(b.group(0), "", 1)))).strip()
        out.append((anchor, per.group(1), speaker, heading, text))
    return committee, out


def agendas(client, sessions, log):
    """{agenda id: (iso date, committee label)} for the sessions asked for; and gaps."""
    gaps, out = [], {}
    first = client.get_text(LIST_URL, FEED, "list", archive=False)
    all_sessions, current = _options(first, "SessionDropDownList")
    if sessions == {"latest"}:
        sessions = {current}
    for sess, label in all_sessions:
        if sessions and sess not in sessions:
            continue
        try:
            f = form_state(first)
            f.update({P + "SessionDropDownList": sess, "__EVENTTARGET": P + "SessionDropDownList",
                      "__EVENTARGUMENT": ""})
            spage = client.post_form(LIST_URL, f, FEED, "list-s{0}".format(sess))
        except FetchError as exc:
            gaps.append("session {0}: {1}".format(label, exc.cause))
            continue
        committees, _ = _options(spage, "CommitteeDropDownList")
        n0 = len(out)
        for cid, cname in committees:
            try:
                f = form_state(spage)
                f.update({P + "CommitteeDropDownList": cid, "__EVENTTARGET": P + "CommitteeDropDownList",
                          "__EVENTARGUMENT": ""})
                cpage = client.post_form(LIST_URL, f, FEED, "list-s{0}-c{1}".format(sess, cid))
                pages = [cpage]
                for n in [p for p in grid_pages(cpage) if p > 1]:
                    f = form_state(pages[-1])
                    f.update({"__EVENTTARGET": GRID, "__EVENTARGUMENT": "Page${0}".format(n)})
                    pages.append(client.post_form(LIST_URL, f, FEED, "list-s{0}-c{1}-p{2}".format(sess, cid, n)))
            except FetchError as exc:
                gaps.append("session {0} {1}: {2}".format(label, cname, exc.cause))
                continue
            for pg in pages:
                for aid, day in list_rows(pg):
                    out.setdefault(aid, (day, cname))
        log("session {0}: {1} report(s) listed across {2} committee(s)".format(label, len(out) - n0, len(committees)))
    return out, gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--sessions", default="", help="comma list of the form's session values (e.g. 29), or 'latest'")
    ap.add_argument("--budget-seconds", type=float, default=18000)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--gaps-ok", action="store_true")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    conn.execute("CREATE TABLE IF NOT EXISTS ni_committee_reads (agenda_id TEXT PRIMARY KEY, dated TEXT, "
                 "committee TEXT, contributions INTEGER, ours INTEGER, read_on TEXT)")
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    today = datetime.date.today().isoformat()
    deadline = time.time() + args.budget_seconds
    try:
        listed, gaps = agendas(client, {s for s in args.sessions.split(",") if s}, print)
    except FetchError as exc:
        print("  [gap] list page: {0}".format(exc.cause))
        db.record_gap(conn, FEED, "list page: {0}".format(exc.cause))
        return 0 if args.gaps_ok else 1
    held = {r[0] for r in conn.execute("SELECT agenda_id FROM ni_committee_reads")}
    todo = sorted((a for a in listed if a not in held), key=lambda a: listed[a][0], reverse=True)
    print("{0} report(s) listed, {1} already read, {2} to read".format(len(listed), len(listed) - len(todo), len(todo)),
          flush=True)
    if args.limit:
        todo = todo[:args.limit]
    reports = contributions = ours = 0
    for aid in todo:
        if time.time() > deadline:
            gaps.append("time budget spent: {0} report(s) left for the next run".format(len(todo) - reports))
            break
        day, cname = listed[aid]
        try:
            page = client.get_text(REPORT_URL.format(aid), FEED, "report-{0}".format(aid), archive=False)
        except FetchError as exc:
            gaps.append("report {0}: {1}".format(aid, exc.cause))
            continue
        committee, rows = parse_report(page)
        committee = committee or cname
        reports += 1
        n = 0
        for anchor, person, speaker, heading, text in rows:
            contributions += 1
            matches = filt.match_passages(tax, wl, text, title=heading or "")
            if not matches:
                continue
            areas, terms, excerpt = filt.aggregate_passages(matches)
            if not areas:
                continue
            n += 1
            if args.dry_run:
                continue
            conn.execute(
                "INSERT INTO ni_speeches (speech_key, dated, person_id, speaker, heading, areas, "
                "matched_terms, excerpt, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?) "
                "ON CONFLICT(speech_key) DO UPDATE SET areas=excluded.areas, "
                "matched_terms=excluded.matched_terms, excerpt=excluded.excerpt, "
                "heading=excluded.heading, last_seen=excluded.last_seen",
                ("nic{0}-{1}".format(aid, anchor), day, person, speaker,
                 "{0} -- {1}".format(committee, heading or "?"), json.dumps(sorted(areas)),
                 json.dumps(terms), excerpt, today, today))
        ours += n
        if not args.dry_run:
            conn.execute("INSERT OR REPLACE INTO ni_committee_reads VALUES (?,?,?,?,?,?)",
                         (aid, day, committee, len(rows), n, today))
            conn.commit()
        if reports % 100 == 0:
            print("  ...{0} report(s), {1} on our ground (at {2})".format(reports, ours, day), flush=True)
    for g in gaps[:100]:
        print("  [gap] " + g)
    if gaps and not args.dry_run:
        db.record_gaps(conn, FEED, gaps)
    print("done: {0} report(s) read, {1} MLA contribution(s), {2} on our ground{3}; {4} gap(s)".format(
        reports, contributions, ours, " (dry run, nothing stored)" if args.dry_run else "", len(gaps)))
    conn.close()
    if not reports and todo:
        return 1
    return 3 if gaps and not args.gaps_ok else 0


if __name__ == "__main__":
    sys.exit(main())
