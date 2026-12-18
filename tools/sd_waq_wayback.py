"""Senedd written questions before November 2017, from archived copies of the old site.

    python3 tools/sd_waq_wayback.py --budget-seconds 3600

record.senedd.wales, where tools/sd_pull.py reads written questions, starts at
WAQ75000 (2 November 2017; checked 15 December 2026: every lower id is a miss).
The Third and Fourth Assemblies published each day's questions and answers as
web pages on assemblywales.org, and the Internet Archive kept a few hundred of
them:

  * bus-home/bus-chamber/bus-chamber-third-assembly-written.htm?act=dis&id=N
    (to April 2011: "Written Assembly Questions for answer on <date>");
  * bus-home/bus-business-fourth-assembly-written-questions.htm?act=dis&id=N
    (2011 to 2016: "... tabled on <date> for answer on <date>", each question
    followed by its answer).

Each question is a paragraph "<strong>Name (Constituency): </strong>text
(WAQ66177)", under an h2 "To ask the Minister for ...". Rows go into sd_items
exactly as sd_pull writes them (id 'sd-question:<number>', every question
stored, its answer kept only when it is on our ground); the number series is
the same one, so nothing collides with the newer rows.

--senedd-archive FROM TO (18 December 2026): the Senedd's own site keeps the
days of mid-2014 to November 2017 at
senedd.wales/archive/written-questions/<dd-mm-yyyy>-written-assembly-questions-and-answers/
(same layout, "Answer received on <date>"), and answers us there. No index
lists them, so every calendar day in the range is tried; a 404 is a day with
no questions, not a gap.
"""

from __future__ import annotations

import argparse
import datetime
import html
import json
import os
import re
import sys
import time
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import chamber_store as cs, db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from sd_speeches_wayback import CDX, RAW, THROTTLE_S, parse_html_cdx  # noqa: E402

FEED = "sd-questions"
FLOOR = "2010-01-01"     # the project's window
PREFIXES = ("assemblywales.org/bus-home/bus-chamber/bus-chamber-third-assembly-written.htm",
            "assemblywales.org/bus-home/bus-business-fourth-assembly-written-questions.htm")
_PARA = re.compile(r"<(h1|h2|p)\b[^>]*>(.*?)</\1>", re.S | re.I)
_WAQ = re.compile(r"\((WAQ(\d+))\)\s*$")
_ASKER = re.compile(r"^\s*<strong>\s*(.*?)\s*\(([^()]*)\)\s*:?\s*</strong>\s*:?\s*(.*)$", re.S | re.I)
_DATE = r"(\d{1,2} [A-Z][a-z]+ \d{4})"
ARCHIVE = "https://senedd.wales/archive/written-questions/{0}-written-assembly-questions-and-answers/"
ARCHIVE_THROTTLE_S = 2


def _plain(fragment):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment or "")).split())


def _iso(text):
    try:
        return datetime.datetime.strptime(text, "%d %B %Y").date().isoformat()
    except (TypeError, ValueError):
        return None


def parse_page(page):
    """[dict(number, reference, member_name, constituency, dated, welsh, body, answered,
    answered_by, answer, minister)] of one archived day of written questions."""
    tabled = due = None
    minister, out, cur = "", [], None
    page = (page or "").replace("&#58;", ":")
    body = page.find('class="body-text"')
    if body >= 0:   # the Senedd's archive pages: leave out the side bar
        end = page.find('content-page__right-col', body)
        page = page[body:end if end > 0 else len(page)]
    for tag, inner in _PARA.findall(page):
        text = _plain(inner)
        tag = tag.lower()
        if tag == "h1":
            m = re.search(r"tabled on " + _DATE, text)
            tabled = _iso(m.group(1)) if m else tabled
            m = re.search(r"for answer on " + _DATE, text)
            due = _iso(m.group(1)) if m else due
            continue
        if tag == "h2":
            minister, cur = text, None
            continue
        m = re.match(r"Answer received (?:for publication )?on " + _DATE, text)
        if m and cur is not None:
            cur["answered"] = _iso(m.group(1))
            continue
        w = _WAQ.search(text)
        if w:
            a = _ASKER.match(inner)
            name, seat, body = (_plain(a.group(1)), _plain(a.group(2)), _plain(a.group(3))) if a else ("", "", text)
            body = _WAQ.sub("", body).strip()
            welsh = 1 if re.search(r"\[W\]|\(W\)", name) else 0
            name = re.sub(r"\s*[\[(][WR][\])]\s*", " ", name).strip()
            cur = {"number": int(w.group(2)), "reference": w.group(1), "member_name": name or None,
                   "constituency": seat or None, "dated": tabled or due, "welsh": welsh, "body": body,
                   "answered": None, "answered_by": None, "answer": "", "minister": minister}
            out.append(cur)
            continue
        if cur is None:
            continue
        if cur["answered"] is not None or cur["answer"]:
            if not cur["answer"]:
                by = re.match(r"^[^:()]*\(([^()]+)\)\s*:", text)
                if by:
                    cur["answered_by"] = by.group(1).strip()
                    text = text[by.end():].strip()
            cur["answer"] = (cur["answer"] + " " + text).strip()
    return out


def store(conn, q, tax, wl, now):
    res = filt.filter_item(tax, wl, q["body"] or "")
    areas = res.issue_areas or []
    conn.execute(
        "INSERT INTO sd_items (id, kind, reference, member_name, constituency, "
        "dated, welsh, body, answered, answered_by, answer, areas, "
        "matched_terms, tier, first_seen, last_seen) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(id) DO UPDATE SET answered=COALESCE(excluded.answered, sd_items.answered), "
        "answered_by=COALESCE(excluded.answered_by, sd_items.answered_by), "
        "answer=COALESCE(excluded.answer, sd_items.answer), "
        "areas=excluded.areas, matched_terms=excluded.matched_terms, "
        "tier=excluded.tier, last_seen=excluded.last_seen",
        ("sd-question:{0}".format(q["number"]), "question", q["reference"],
         q["member_name"], q["constituency"], q["dated"], q["welsh"], q["body"],
         q["answered"], q["answered_by"], ((q["answer"] or None) if areas else None),
         json.dumps(areas), json.dumps(res.matched_terms or []), res.tier, now, now))
    return bool(areas)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--budget-seconds", type=float, default=3600)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--senedd-archive", nargs=2, metavar=("FROM", "TO"),
                    help="read the Senedd's own archive day by day, ISO dates (no Wayback)")
    args = ap.parse_args(argv)
    if args.senedd_archive:
        return archive_main(args)
    started = time.monotonic()
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=args.raw_dir)
    client.set_host_throttle("web.archive.org", THROTTLE_S)
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    now = datetime.datetime.now().isoformat(timespec="seconds")
    pages, gaps = {}, []
    for i, prefix in enumerate(PREFIXES):
        q = urllib.parse.urlencode([("url", prefix), ("matchType", "prefix"), ("filter", "statuscode:200"),
                                    ("fl", "timestamp,original")])
        try:
            for k, v in parse_html_cdx(client.get_text(CDX + "?" + q, FEED, "wayback-cdx-waq-" + str(i),
                                                       timeout=300)).items():
                pages.setdefault(k, []).extend(v)
        except FetchError as exc:
            gaps.append("index {0}: {1}".format(i, str(exc)[:120]))
    pages = {k: sorted(set(v), reverse=True) for k, v in pages.items()}
    print("sd-waq-wayback: {0} archived day page(s)".format(len(pages)), flush=True)
    read = stored = ours = 0
    for pid in sorted(pages, key=int):
        if time.monotonic() - started > args.budget_seconds:
            gaps.append("budget")
            break
        page, err = None, None
        for ts, url in pages[pid][:3]:
            try:
                page = client.get_text(RAW.format(ts=ts, url=url), FEED, "waq-page-" + pid, timeout=180,
                                       archive=False)
                break
            except FetchError as exc:
                err = exc
        if page is None:
            gaps.append("page {0}: {1}".format(pid, str(err)[:120]))
            continue
        read += 1
        for q in parse_page(page):
            if q["number"] >= 75000 or not q["dated"] or q["dated"] < FLOOR:
                continue
            stored += 1
            ours += 1 if store(conn, q, tax, wl, now) else 0
        conn.commit()
        if read % 50 == 0:
            print("  ...{0} page(s), {1} question(s), {2} on our ground".format(read, stored, ours), flush=True)
    for g in gaps[:100]:
        print("  [gap] {0}: {1}".format(FEED, g))
    print("sd-waq-wayback: {0} page(s) read, {1} question(s) stored, {2} on our ground; {3} gap(s)".format(
        read, stored, ours, len(gaps)))
    conn.close()
    return 3 if gaps else 0


def archive_days(start, end):
    """Every calendar day from start to end (ISO), as the archive spells it (dd-mm-yyyy)."""
    day = datetime.date.fromisoformat(start)
    stop = datetime.date.fromisoformat(end)
    while day <= stop:
        yield day.isoformat(), day.strftime("%d-%m-%Y")
        day += datetime.timedelta(days=1)


def archive_main(args):
    started = time.monotonic()
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=args.raw_dir)
    client.set_host_throttle("senedd.wales", ARCHIVE_THROTTLE_S)
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    now = datetime.datetime.now().isoformat(timespec="seconds")
    have = {r[0] for r in conn.execute("SELECT id FROM sd_items WHERE kind='question'")}
    tried = read = stored = ours = 0
    gaps = []
    for iso, spelt in archive_days(*args.senedd_archive):
        if time.monotonic() - started > args.budget_seconds:
            gaps.append("budget at " + iso)
            break
        if datetime.date.fromisoformat(iso).weekday() >= 5:
            continue   # nothing is answered on a Saturday or Sunday
        tried += 1
        try:
            page = client.get_text(ARCHIVE.format(spelt), FEED, "waq-archive-" + iso, timeout=60, archive=False)
        except FetchError as exc:
            if not cs.not_found(exc):
                gaps.append("{0}: {1}".format(iso, str(exc)[:120]))
            continue
        read += 1
        for q in parse_page(page):
            if q["number"] >= 75000 or not q["dated"] or q["dated"] < FLOOR:
                continue
            stored += 0 if "sd-question:{0}".format(q["number"]) in have else 1
            ours += 1 if store(conn, q, tax, wl, now) else 0
        conn.commit()
        if read % 50 == 0:
            print("  ...{0} day(s) at {1}, {2} new question(s), {3} on our ground".format(read, iso, stored, ours),
                  flush=True)
    for g in gaps[:100]:
        print("  [gap] {0}: {1}".format(FEED, g))
    print("sd-waq-archive: {0} weekday(s) tried, {1} day page(s) read, {2} new question(s), {3} on our ground; "
          "{4} gap(s)".format(tried, read, stored, ours, len(gaps)))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
