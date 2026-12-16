#!/usr/bin/env python3
"""Northern Ireland Assembly committee evidence sessions on our ground
(16 December 2026, thread "Fill all remaining UK gaps").

    python3 tools/ni_committee_evidence.py                    # every session the list offers
    python3 tools/ni_committee_evidence.py --sessions latest  # the current session only (the weekly)
    python3 tools/ni_committee_evidence.py --dry-run --limit 5
    python3 tools/ni_committee_evidence.py --archive          # sessions 2009-10 to 2013-14, from the website

The AIMS list starts at session 2014-2015. The sessions before it are on
www.niassembly.gov.uk (Committee-Minutes-of-Evidence/Session-YYYY-YYYY/,
month pages, one page per report). There a member speaks as "Mr Givan:" or
"The Chairperson:", and the page's "Members present" box links each member
with their PersonId ("Givan, Paul (Chairperson)"): a label is matched to that
box by surname (or by the chair role), and a surname that a witness of the
same report also bears is left out as ambiguous ('nicw<page digest>-<n>' keys).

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
        # The name is the link text; the link's popup attribute itself holds
        # markup ('<img ... />'), so stripping tags alone left "');">" behind.
        inner = b.group(1) if b else ""
        a = re.search(r">([^<>]*)</a>\s*$", inner)
        speaker = _html.unescape(a.group(1) if a else re.sub(r"<[^>]+>", "", inner)).strip().rstrip(":")
        if b:
            text = _html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body.replace(b.group(0), "", 1)))).strip()
        out.append((anchor, per.group(1), speaker, heading, text))
    return committee, out


WEB = "https://www.niassembly.gov.uk"
ARCHIVE_SESSIONS = ("2009-2010", "2010-2011", "2011-2012", "2012-2013", "2013-2014")
ARCHIVE_SESSION_URL = WEB + "/assembly-business/official-report/committee-minutes-of-evidence/session-{0}/"


def archive_reports(client, log, floor="2010-01-01"):
    """{report path: session} from the website's month pages; and gaps."""
    out, gaps = {}, []
    for sess in ARCHIVE_SESSIONS:
        try:
            page = client.get_text(ARCHIVE_SESSION_URL.format(sess), FEED, "web-{0}".format(sess), archive=False)
        except FetchError as exc:
            gaps.append("session {0}: {1}".format(sess, exc.cause))
            continue
        months = sorted(set(re.findall(r'href="(/assembly-business/official-report/committee-minutes-of-evidence/'
                                       r'session-{0}/[a-z]+-(\d{{4}})/)"'.format(sess), page, re.I)))
        n0 = len(out)
        for path, year in months:
            if year < floor[:4]:
                continue
            # Ten reports a page; the month's pages run ?pageNo=2, 3, ...
            for page_no in range(1, 60):
                url = WEB + path + ("?pageNo={0}".format(page_no) if page_no > 1 else "")
                try:
                    mpage = client.get_text(url, FEED, "web-{0}-{1}-p{2}".format(
                        path.strip("/").rsplit("/", 1)[-1], sess, page_no), archive=False)
                except FetchError as exc:
                    gaps.append("{0} page {1}: {2}".format(path, page_no, exc.cause))
                    break
                new = [rp for rp in re.findall(r'href="({0}[^"?]+/)"'.format(re.escape(path)), mpage)
                       if rp not in out]
                for rp in new:
                    out[rp] = sess
                if not new or "?pageNo={0}".format(page_no + 1) not in mpage:
                    break
        log("archive session {0}: {1} report(s)".format(sess, len(out) - n0))
    return out, gaps


def parse_archive_report(page):
    """(iso date, committee, [(n, person id, label, heading, text)]) of one website report."""
    dm = re.search(r"<strong>Date:</strong>(?:&nbsp;|\s)*(\d{1,2}) (\w+) (\d{4})", page)
    dated = "{0}-{1:02d}-{2:02d}".format(dm.group(3), MONTHS[dm.group(2)], int(dm.group(1))) \
        if dm and dm.group(2) in MONTHS else None
    main = page[page.find("<main"):page.find("</main>")] if "<main" in page else page
    side = page[page.find("Members present"):] if "Members present" in page else ""
    box = []
    for per, name in re.findall(r'details\.aspx\?[^"]*?per=(\d+)[^"]*"\s*>\s*([^<]+?)\s*</a>', side):
        name = _html.unescape(name).strip()
        role = re.search(r"\(([^)]*)\)", name)
        surname = name.split(",")[0].strip().lower()
        box.append((per, surname, (role.group(1).lower() if role else "")))
    h2 = re.search(r"<h2>([^<]+)</h2>", main)
    committee = _html.unescape(h2.group(1)).strip() if h2 else ""
    paras = re.findall(r"<(h3|p)>(.*?)</\1>", main, re.S)
    witnesses = set()
    for _tag, body in paras:
        lab = re.match(r"\s*<strong>([^<]+?):?\s*</strong>", body)
        if lab and "(" in lab.group(1):
            witnesses.add(lab.group(1).split("(")[0].split()[-1].lower())
    out, heading, cur = [], "", None
    for tag, body in paras:
        text = _html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body))).replace("\xa0", " ").strip()
        if tag == "h3":
            heading, cur = text, None
            continue
        if not text:
            continue
        lab = re.match(r"\s*<strong>([^<]+?)\s*</strong>", body)
        if lab:
            label = _html.unescape(lab.group(1)).replace("\xa0", " ").strip().rstrip(":").strip()
            words = _html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body[lab.end():]))).replace(
                "\xa0", " ").strip()
            per = None
            low = label.lower()
            if "(" not in label:
                if low == "the chairperson":
                    per = next((p for p, _s, r in box if r == "chairperson"), None)
                elif low == "the deputy chairperson":
                    per = next((p for p, _s, r in box if r == "deputy chairperson"), None)
                else:
                    sur = low.split()[-1] if low.split() else ""
                    hits = [p for p, s2, _r in box if s2 == sur]
                    if len(hits) == 1 and sur not in witnesses:
                        per = hits[0]
            cur = [len(out) + 1, per, label, heading, words] if per else None
            if cur:
                out.append(cur)
        elif cur is not None:
            cur[4] += " " + text
    return dated, committee, [tuple(c) for c in out]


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


def run_archive(conn, client, tax, wl, today, deadline, args):
    import hashlib
    reports, gaps = archive_reports(client, print)
    held = {r[0] for r in conn.execute("SELECT agenda_id FROM ni_committee_reads WHERE agenda_id LIKE 'web:%'")}
    todo = [p for p in sorted(reports, reverse=True) if "web:" + p not in held]
    print("{0} archived report(s) listed, {1} to read".format(len(reports), len(todo)), flush=True)
    if args.limit:
        todo = todo[:args.limit]
    read = contributions = ours = 0
    for path in todo:
        if time.time() > deadline:
            gaps.append("time budget spent: {0} report(s) left for the next run".format(len(todo) - read))
            break
        try:
            page = client.get_text(WEB + path, FEED, "web-report-" + hashlib.sha1(path.encode()).hexdigest()[:12],
                                   archive=False)
        except FetchError as exc:
            gaps.append("{0}: {1}".format(path, exc.cause))
            continue
        dated, committee, rows = parse_archive_report(page)
        if not dated:
            gaps.append("{0}: no date".format(path))
            continue
        read += 1
        digest = hashlib.sha1(path.encode()).hexdigest()[:10]
        n = 0
        for k, person, speaker, heading, text in rows:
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
                ("nicw{0}-{1}".format(digest, k), dated, person, speaker,
                 "{0} -- {1}".format(committee or "Committee", heading or "?"), json.dumps(sorted(areas)),
                 json.dumps(terms), excerpt, today, today))
        ours += n
        if not args.dry_run:
            conn.execute("INSERT OR REPLACE INTO ni_committee_reads VALUES (?,?,?,?,?,?)",
                         ("web:" + path, dated, committee, len(rows), n, today))
            conn.commit()
        if read % 100 == 0:
            print("  ...{0} report(s), {1} on our ground (at {2})".format(read, ours, dated), flush=True)
    for g in gaps[:100]:
        print("  [gap] " + g)
    if gaps and not args.dry_run:
        db.record_gaps(conn, FEED, gaps)
    print("done (archive): {0} report(s) read, {1} member contribution(s), {2} on our ground{3}; {4} gap(s)".format(
        read, contributions, ours, " (dry run, nothing stored)" if args.dry_run else "", len(gaps)))
    conn.close()
    return 3 if gaps and not args.gaps_ok else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--sessions", default="", help="comma list of the form's session values (e.g. 29), or 'latest'")
    ap.add_argument("--archive", action="store_true",
                    help="read sessions 2009-10 to 2013-14 from the website instead of the AIMS list")
    ap.add_argument("--budget-seconds", type=float, default=18000)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--gaps-ok", action="store_true")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    today = datetime.date.today().isoformat()
    deadline = time.time() + args.budget_seconds
    # Rows stored before 16 December 2026 09:15 kept the popup's tail in the name.
    conn.execute("UPDATE ni_speeches SET speaker = substr(speaker, instr(speaker, '\">') + 2) "
                 "WHERE speech_key LIKE 'nic%' AND instr(speaker, '\">') > 0")
    conn.commit()
    if args.archive:
        return run_archive(conn, client, tax, wl, today, deadline, args)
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
