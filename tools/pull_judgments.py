#!/usr/bin/env python3
"""UK Supreme Court cases on our issues -> uksc_cases, for the courts page
(src/courts_page.py; Christopher, 26 October 2026: "Courts and judgments").

    python3 tools/pull_judgments.py                # the weekly run: listings + 3 months of permission decisions
    python3 tools/pull_judgments.py --months 12    # a deeper history of permission decisions
    python3 tools/pull_judgments.py --if-empty     # the deploy: only if uksc_cases has no rows yet
    python3 tools/pull_judgments.py --years 2009-2024   # history: walk each year's case numbers
    python3 tools/pull_judgments.py --court jcpc --years 2009-2026   # the Privy Council the same way

SOURCES. The Supreme Court's own website (www.supremecourt.uk; robots.txt
allows all but its room-booking page). Its terms put Crown copyright text under
the Open Government Licence v3.0, so the Court's words can be republished with
the attribution the courts page prints. Read, all as public HTML, one request a
second:

  * the home page's listings, /term-sittings (the hearing list for the term) and
    /news/future-judgment (hand-downs announced about a week ahead);
  * the first page of /cases (the cases most recently updated);
  * the monthly permission-to-appeal decisions, /news/permission-to-appeal-
    <month>-<year>, through the CSV each page offers (case, panel, decision,
    date, reasons);
  * each case's own page, /cases/uksc-<year>-<number>: title, status, area of
    law, the Court's "Issue" (its own one-paragraph statement of the question),
    date of issue, permission decision, hearing dates, judgment date and
    neutral citation, the judgment appealed, and whether reporting restrictions
    apply.

What is classified is the case's title and the Court's Issue, nothing longer
(the narrowest text that says what is decided; src/courts.py). The gate is the
weekly judgments sweep's: a tier-1 term or a watchlist entity. Every case read
is stored (areas '[]' when off our ground), so a decided case is not fetched
again; a pending one is re-read each week until it is decided.

NOT COLLECTED: THE NATIONAL ARCHIVES' FIND CASE LAW (checked 26 October 2026).
Its robots.txt allows our User-Agent, but its terms of use and the Open Justice
Licence v2.0 exclude "computational analysis", which the service defines as
including "automated identification or classification of judgments" and "any
programmatic searching in bulk across Find Case Law records to identify,
extract or enrich contents". Reading each new judgment and matching it against
the taxonomy is exactly that, so it needs the separate (free) licence from
caselawlicence@nationalarchives.gov.uk. Until one is granted this tool does not
touch caselaw.nationalarchives.gov.uk; the courts page shows the judgments the
store already holds (items, feed 'judgment').

No key, no paid API, no AI. Runs in the Sunday pull (jobs/sunday-pull.sh).
"""

from __future__ import annotations

import argparse
import csv
import datetime
import html as htmllib
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

BASE = "https://www.supremecourt.uk"
FEED = "uksc"
LISTINGS = (("home", BASE + "/"), ("sittings", BASE + "/term-sittings"),
            ("future", BASE + "/news/future-judgment"), ("cases", BASE + "/cases"))
MONTHS = 3
MONTHS_FIRST = 12
_ID = re.compile(r"UKSC/(\d{4})/(\d{4})")
# The Judicial Committee of the Privy Council (22 December 2026): the same
# Justices, the same site template at www.jcpc.uk, case ids JCPC/<year>/<n>.
# Its appeals from the Caribbean and Bermuda reach our issues (marriage,
# sexual offences laws, abortion, the death penalty's mandatory form). Its cases
# are stored in uksc_cases under their own ids; the courts page labels them.
SITES = {"UKSC": BASE, "JCPC": "https://www.jcpc.uk"}
_ANY_ID = re.compile(r"(UKSC|JCPC)/(\d{4})/(\d{4})")
_MONTH_NAMES = ("january", "february", "march", "april", "may", "june", "july", "august",
                "september", "october", "november", "december")


def fields(page):
    """The page's visible text as '|'-separated fields."""
    t = re.sub(r"(?is)<(script|style|svg|noscript)\b.*?</\1>", " ", page or "")
    t = re.sub(r"<[^>]+>", "|", t)
    t = re.sub(r"\s+", " ", htmllib.unescape(t))
    t = re.sub(r"(?:\s*\|\s*)+", "|", t)
    return t


def iso(text):
    """'21 October 2026', '21st October 2026', 'July 30, 2026', '05-Oct-2026' -> ISO, or None."""
    s = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", (text or "").strip())
    for fmt in ("%d %B %Y", "%B %d, %Y", "%d-%b-%Y", "%d %b %Y"):
        try:
            return datetime.datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def case_url(case_id):
    m = _ANY_ID.search(case_id or "")
    return "{0}/cases/{1}-{2}-{3}".format(SITES[m.group(1)], m.group(1).lower(), m.group(2), m.group(3)) if m else None


def case_ids(page):
    """Every UKSC case a page names: in its text or in a link to the case page."""
    found = set(_ID.findall(fields(page))) | set(re.findall(r'href="(?:https://www\.supremecourt\.uk)?/cases/uksc-(\d{4})-(\d{4})"',
                                                          page or ""))
    return sorted("UKSC/{0}/{1}".format(a, b) for a, b in found)


def parse_sittings(page):
    """{case id: (start, end)} from the term's hearing table."""
    out = {}
    for start, end, a, b in re.findall(r"(\d\d-[A-Z][a-z]{2}-\d{4})\|(\d\d-[A-Z][a-z]{2}-\d{4})\|[^|]*\|UKSC/(\d{4})/(\d{4})",
                                        fields(page)):
        out.setdefault("UKSC/{0}/{1}".format(a, b), (iso(start), iso(end)))
    return out


def parse_future(page):
    """{case id: hand-down date} from the future judgments page: each dated
    heading is followed by the case's name, and the page's own links pair
    names with case ids."""
    t = fields(page)
    names = {}
    for a, b, name in re.findall(r"UKSC/(\d{4})/(\d{4})\|([^|]+)", t):
        names[name.strip()] = "UKSC/{0}/{1}".format(a, b)
    out = {}
    for m in re.finditer(r"\|(?:Monday|Tuesday|Wednesday|Thursday|Friday) (\d{1,2} [A-Z][a-z]+ \d{4})[^|]*\|", t):
        day = iso(m.group(1))
        for name in t[m.end():].split("|")[:12]:
            cid = names.get(name.strip())
            if cid:
                out.setdefault(cid, day)
            if re.match(r"(?:Monday|Tuesday|Wednesday|Thursday|Friday) \d", name) or name.startswith("Back to top"):
                break
    return out


def pta_slugs(today, months):
    """The monthly permission-to-appeal pages' slugs, newest first: the month
    before this one, and back (the Court publishes each about a month on)."""
    out, y, m = [], today.year, today.month
    for _ in range(months):
        m -= 1
        if m == 0:
            y, m = y - 1, 12
        out.append("permission-to-appeal-{0}-{1}".format(_MONTH_NAMES[m - 1], y))
    return out


def pta_csv_link(page):
    m = re.search(r'href="(/uploads/[^"]+\.csv)"', page or "")
    return BASE + m.group(1) if m else None


def parse_pta_csv(text):
    """[{case_id, title, decision, date, reasons}] from a month's CSV. Its Name
    cell is the case id, the case's name and the judgment appealed, one a line."""
    out = []
    for row in csv.DictReader(io.StringIO(text or "")):
        name = (row.get("Name") or "").strip()
        m = _ID.search(name)
        if not m:
            continue
        lines = [ln.strip() for ln in name.splitlines() if ln.strip()]
        title = lines[1] if len(lines) > 1 else ""
        out.append({"case_id": "UKSC/{0}/{1}".format(m.group(1), m.group(2)), "title": title,
                    "decision": (row.get("Decision") or "").strip(), "date": iso(row.get("Decision Date")),
                    "reasons": (row.get("Reasons") or "").strip()})
    return out


def _after(t, label):
    m = re.search(r"\|" + re.escape(label) + r"\|([^|]+)", t)
    return m.group(1).strip() if m else None


def parse_case(page):
    """One case page -> dict, or None when it is not a case page."""
    t = fields(page)
    # A case page shows its area of law before the title and its status after;
    # a new application may show neither.
    head = re.search(r"\|Cases\|((?:UKSC|JCPC)/\d{4}/\d{4})\|(?:•\|([^|]*)\|)?([^|]+)\|(?:([^|]+)\|)?Contents\|", t)
    if not head:
        return None
    issue = None
    m = re.search(r"\|Issue\|(.*?)\|(?:Facts|Date of issue|Case origin)\|", t)
    if m:
        issue = " ".join(m.group(1).replace("|", " ").split())
    hearing = re.search(r"\|Start date\|([^|]+)\|End date\|([^|]+)", t)
    judgment = re.search(r"\|Judgment date\|([^|]+)\|Neutral citation\|([^|]+)", t)
    appealed = re.search(r"\|Judgment appealed\|Judgment appealed\|([^|]+)", t)
    return {
        "case_id": head.group(1), "area_of_law": (head.group(2) or "").strip().capitalize() or None,
        "title": head.group(3).strip(), "status": (head.group(4) or "").strip() or None, "issue": issue,
        "date_of_issue": iso(_after(t, "Date of issue")),
        "pta_decision": _after(t, "Permission to Appeal decision"),
        "pta_date": iso(_after(t, "Permission to Appeal decision date")),
        "hearing_start": iso(hearing.group(1)) if hearing else None,
        "hearing_end": iso(hearing.group(2)) if hearing else None,
        "judgment_date": iso(judgment.group(1)) if judgment else None,
        "ncn": judgment.group(2).strip() if judgment and judgment.group(2).strip().startswith("[") else None,
        "appealed": appealed.group(1).strip() if appealed and appealed.group(1).strip().startswith("[") else None,
        "restrictions": 1 if "REPORTING RESTRICTIONS" in t.upper() else 0,
    }


def on_our_ground(tax, wl, case):
    """The weekly judgments sweep's gate (run_weekly.sweep_judgments) over the
    title and the Court's Issue: a tier-1 term or a watchlist entity."""
    r = filt.filter_item(tax, wl, case.get("title") or "", case.get("issue") or "")
    if r.matched() and (r.tier == 1 or r.watchlist_hits):
        return r
    return None


def settled(row):
    """A stored case that will not change: judgment given, or permission refused."""
    status = (row["status"] or "").lower()
    return bool(row["judgment_date"]) or status == "judgment given" or "refused" in status


def store(conn, case, r, today, extra=None):
    extra = extra or {}
    prior = conn.execute("SELECT first_seen FROM uksc_cases WHERE case_id = ?", (case["case_id"],)).fetchone()
    conn.execute(
        "INSERT OR REPLACE INTO uksc_cases (case_id, title, status, area_of_law, issue, date_of_issue, pta_decision, "
        "pta_date, pta_reasons, hearing_start, hearing_end, judgment_due, judgment_date, ncn, appealed, restrictions, url, "
        "areas, matched_terms, tier, first_seen, seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (case["case_id"], case.get("title"), case.get("status"), case.get("area_of_law"), case.get("issue"),
         case.get("date_of_issue"), case.get("pta_decision") or extra.get("decision"),
         case.get("pta_date") or extra.get("date"), extra.get("reasons") or None,
         case.get("hearing_start") or (extra.get("sitting") or (None, None))[0],
         case.get("hearing_end") or (extra.get("sitting") or (None, None))[1],
         extra.get("due") if not case.get("judgment_date") else None,
         case.get("judgment_date"), case.get("ncn"), case.get("appealed"), case.get("restrictions") or 0,
         case_url(case["case_id"]), json.dumps(r.issue_areas if r else []), json.dumps((r.matched_terms if r else [])[:8]),
         r.tier if r else None, prior[0] if prior else today, today))


WALK_MAX = 600          # case numbers tried a year at most
WALK_MISSES = 150       # consecutive missing numbers that end a year (applications refused
                        # unpublished leave runs of 404s; 15 December 2026: 2018 reaches 0200+)


def year_range(text):
    """'2009-2024' or '2015' -> [2009, ..., 2024]."""
    m = re.match(r"^(\d{4})(?:-(\d{4}))?$", (text or "").strip())
    if not m:
        raise ValueError("--years takes YYYY or YYYY-YYYY")
    a, b = int(m.group(1)), int(m.group(2) or m.group(1))
    return list(range(min(a, b), max(a, b) + 1))


def walk_ids(year, held, fetch, prefix="UKSC"):
    """Case ids of a year by number: fetch(case_id) -> page or None (missing).
    Yields (case_id, page) for the pages found; held ids are not fetched again."""
    misses = 0
    for n in range(1, WALK_MAX + 1):
        cid = "{0}/{1}/{2:04d}".format(prefix, year, n)
        if cid in held:
            misses = 0
            continue
        page = fetch(cid)
        if page is None:
            misses += 1
            if misses >= WALK_MISSES:
                return
            continue
        misses = 0
        yield cid, page


def history(conn, client, tax, wl, years, today, prefix="UKSC"):
    """15 December 2026: the store held about 20 cases from before 2025, all reached
    through the current listings. The Court's site keeps a page for each case it
    published, by number, from 2009 (not every number: refused applications are not
    published). Each year is walked; decided cases already stored are skipped."""
    held = {r[0] for r in conn.execute("SELECT case_id, status, judgment_date FROM uksc_cases")
            if settled({"status": r[1], "judgment_date": r[2]})}
    gaps = []

    def fetch(cid):
        try:
            return client.get_text(case_url(cid), FEED, "case-" + cid.replace("/", "-"), archive=False)
        except FetchError as exc:
            if "404" in str(exc.cause) or "404" in str(exc):
                return None
            gaps.append("{0} ({1})".format(cid, str(exc)[:120]))
            return None

    for year in years:
        read = kept = 0
        for cid, page in walk_ids(year, held, fetch, prefix):
            case = parse_case(page)
            if not case:
                gaps.append("{0}: not a case page".format(cid))
                continue
            read += 1
            r = on_our_ground(tax, wl, case)
            kept += 1 if r else 0
            store(conn, case, r, today.isoformat())
            conn.commit()
        print("{0} history {1}: {2} case page(s) read, {3} on our issues".format(prefix.lower(), year, read, kept),
              flush=True)
    for g in gaps:
        print("  [gap] " + g)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--months", type=int, default=0, help="months of permission decisions to read (default 3; 12 on a first fill)")
    ap.add_argument("--if-empty", action="store_true", help="do nothing if uksc_cases already has rows (the deploy)")
    ap.add_argument("--limit", type=int, default=0, help="case pages to read at most (0: all)")
    ap.add_argument("--years", help="history: walk the case numbers of these years (YYYY or YYYY-YYYY)")
    ap.add_argument("--court", choices=("uksc", "jcpc"), default="uksc",
                    help="with --years: the Supreme Court (default) or the Privy Council")
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))   # uksc_cases is in src/db.py's schema
    first = not conn.execute("SELECT 1 FROM uksc_cases LIMIT 1").fetchone()
    if args.if_empty and not first:
        print("uksc_cases: already filled; nothing to do")
        return 0
    months = args.months or (MONTHS_FIRST if first else MONTHS)
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"), throttle=1.0)
    today = datetime.date.today()
    if args.years:
        return history(conn, client, tax, wl, year_range(args.years), today, args.court.upper())
    gaps, listed, extra = [], set(), {}

    for slug, url in LISTINGS:
        try:
            page = client.get_text(url, FEED, slug, archive=False)
        except FetchError as exc:
            gaps.append("{0} ({1})".format(slug, exc))
            continue
        listed.update(case_ids(page))
        if slug == "sittings":
            for cid, span in parse_sittings(page).items():
                extra.setdefault(cid, {})["sitting"] = span
        if slug == "future":
            for cid, day in parse_future(page).items():
                extra.setdefault(cid, {})["due"] = day
    pta_seen = 0
    for slug in pta_slugs(today, months):
        try:
            page = client.get_text(BASE + "/news/" + slug, FEED, slug, archive=False)
        except FetchError:
            continue            # not every month has a page under this name; nothing to report
        link = pta_csv_link(page)
        if not link:
            gaps.append("{0}: no CSV".format(slug))
            continue
        try:
            rows = parse_pta_csv(client.get_text(link, FEED, slug + "-csv", archive=False))
        except FetchError as exc:
            gaps.append("{0} CSV ({1})".format(slug, exc))
            continue
        pta_seen += 1
        for row in rows:
            e = extra.setdefault(row["case_id"], {})
            e.setdefault("decision", row["decision"])
            e.setdefault("date", row["date"])
            e.setdefault("reasons", row["reasons"])

    wanted = sorted(listed | set(extra), reverse=True)
    stored = {}
    for r in conn.execute("SELECT case_id, status, judgment_date FROM uksc_cases"):
        stored[r[0]] = {"status": r[1], "judgment_date": r[2]}
    read = kept = skipped = 0
    for cid in wanted:
        if cid in stored and settled(stored[cid]) and cid not in listed:
            skipped += 1
            continue
        if args.limit and read >= args.limit:
            break
        try:
            page = client.get_text(case_url(cid), FEED, "case-" + cid.replace("/", "-"), archive=False)
        except FetchError as exc:
            gaps.append("{0} ({1})".format(cid, exc))
            continue
        case = parse_case(page)
        if not case:
            gaps.append("{0}: not a case page".format(cid))
            continue
        read += 1
        r = on_our_ground(tax, wl, case)
        kept += 1 if r else 0
        store(conn, case, r, today.isoformat(), extra.get(cid))
        conn.commit()           # one case at a time: the store is shared, never hold its write lock for the run
    conn.commit()
    print("uksc cases: {0} listed, {1} permission month(s) read, {2} case page(s) read, {3} on our issues, "
          "{4} already decided and skipped".format(len(wanted), pta_seen, read, kept, skipped))
    for g in gaps:
        print("  [gap] " + g)
    return 0


if __name__ == "__main__":
    sys.exit(main())
