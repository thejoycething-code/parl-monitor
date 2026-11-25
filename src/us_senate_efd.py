"""US Senators' annual financial disclosure reports, from the Senate's eFD.

    python3 tools/us_senate_efd.py            # GitHub's Senate half of the US weekly
    python3 tools/us_senate_efd.py --probe    # what the site serves, no store (efd-probe.yml)

The Senate counterpart of src/us_disclosures.py (the House Clerk's PDFs),
into the same mi_interests table (cc 'us', source 'us-efd'), shown on the
same member pages with the same 5 U.S.C. 13107(c) notice.

THE TERMS (Chris, 25 November 2026: "Accept then"). efdsearch.senate.gov
lets a visitor search only after ticking "I understand the prohibitions on
obtaining and use of financial disclosure reports" (a form, prohibition_agreement=1,
posted once per session). The reader posts it in code, on Chris's word.
The prohibitions are the statute's: 5 U.S.C. 13107(c) makes it unlawful to
obtain or use a report for any unlawful purpose, any commercial purpose
other than news dissemination, determining anyone's credit rating, or
soliciting money for any political, charitable or other purpose.
SO SENATE DISCLOSURE DATA IS NEVER USED IN A DONATION ASK, a fundraising
list, donor targeting or anything sold. Every page that shows a row from
here carries us_disclosures.NOTICE.

THE SOURCE (probed from GitHub's runners 25 November 2026). efdsearch
answers GitHub (robots.txt 404, so no rules); every other senate.gov host
refuses the Mini and the laptop (Akamai 403) and challenges GitHub. So this
runs in the Senate half GitHub runs for the Mini (jobs/us-weekly.sh,
US_SENATE_ONLY), and on the Mini only if efdsearch ever answers it. The
search is a Django form: GET /search/home/ (csrftoken cookie and form
token), POST the agreement, then POST /search/report/data/ (a DataTables
endpoint: start, length, report_types, filer_types, submitted dates) which
answers JSON rows [first, last, "Last, First (Senator)", link, filed]. A link
to /search/view/annual/<uuid>/ is an electronically filed report (HTML
tables, one per Part); /search/view/paper/<uuid>/ is a scanned paper filing,
listed as filed and not read.

WHAT IS KEPT (the House reader's schedules, under the Senate's Part names):
honoraria paid to charity, earned and non-investment income, assets (the
asset, its type, its value band), gifts, travel paid by others, liabilities,
positions held outside the Senate, agreements; and one 'Report filed' row
per report. Transactions (Parts 4a and 4b) and compensation from a single
source are not read.

THE FAMILY RULE, as for the House. Each Part's owner column (Owner, Who
Was Paid, Debtor, Recipient, Traveler) names whose the entry is: only
the Senator's own (Self, Filer, or blank) is kept; Spouse, Joint, Dependent
Child and the rest are dropped whole, and any entry whose text names a
spouse, partner, child or relative is dropped too (member_registers.keep).
Report pages are fetched with archive=False and never written to data/raw.

INCREMENTAL. A report already read (its URL among the stored rows) is not
fetched again; new ones are read within a budget, the rest next week with
a [gap] line. Only the latest annual report (or amendment) per Senator per
year is read, for the last two calendar years.
"""

from __future__ import annotations

import datetime
import html as htmllib
import json
import re
import sqlite3

from src import member_intel as mi

SOURCE = "us-efd"
FEED = mi.FEED
SITE = "https://efdsearch.senate.gov"
HOME = SITE + "/search/home/"
SEARCH = SITE + "/search/"
DATA = SITE + "/search/report/data/"
ANNUAL_TYPE = "7"          # the search form's report_types value for an annual report
SENATOR_FILER = "1"        # filer_types: Senator
PAGE = 100
BUDGET_S = 900

# A Part's title -> (kept?, the category's short name). Matched on words, so
# 'Part 3. Assets' and 'Part 3: Assets and Unearned Income' both count.
PARTS = [
    (re.compile(r"transaction", re.I), None),
    (re.compile(r"compensation", re.I), None),
    (re.compile(r"honorari|charit", re.I), "Payments to charity in lieu of honoraria"),
    (re.compile(r"earned|non-investment income", re.I), "Earned and non-investment income"),
    (re.compile(r"asset", re.I), "Assets and unearned income"),
    (re.compile(r"gift", re.I), "Gifts"),
    (re.compile(r"travel|reimburs", re.I), "Travel paid by others"),
    (re.compile(r"liabilit", re.I), "Liabilities"),
    (re.compile(r"position", re.I), "Positions"),
    (re.compile(r"agreement|arrangement", re.I), "Agreements"),
]
OWNER_HEAD = re.compile(r"^(owner|who was paid|debtor|recipient|traveler|held by|who)\b", re.I)
SELF = {"", "self", "filer", "senator", "--", "n/a"}
HEADING = re.compile(r"<h[1-6][^>]*>(.*?)</h[1-6]>", re.I | re.S)
PART = re.compile(r"^Part\s+(\d+[A-Za-z]?)\s*[.:]?\s*(.*)$", re.I)
TABLE = re.compile(r"<table\b.*?</table>", re.I | re.S)
ROW = re.compile(r"<tr\b.*?</tr>", re.I | re.S)
CELL = re.compile(r"<t([hd])\b[^>]*>(.*?)</t[hd]>", re.I | re.S)
HREF = re.compile(r'href="([^"]+)"', re.I)
DATE = re.compile(r"(\d{1,2}/\d{1,2}/\d{4})")
YEAR = re.compile(r"\b(19|20)\d{2}\b")
SUFFIXES = {"jr", "sr", "ii", "iii", "iv"}
FAMILY = re.compile(r"\b(child(ren)?'?s?|dependent'?s?|spouse'?s?|husband|wife)\b", re.I)


def text_of(fragment):
    """An HTML fragment as plain text, its tags made spaces."""
    t = re.sub(r"<(br|/div|/p|/li)\b[^>]*>", " ", fragment or "", flags=re.I)
    return mi.clean(htmllib.unescape(re.sub(r"<[^>]+>", " ", t)))


def us_date(text):
    try:
        return datetime.datetime.strptime(text.strip(), "%m/%d/%Y").date().isoformat()
    except (AttributeError, ValueError):
        return None


# --- the session --------------------------------------------------------------------------

def form_token(page):
    """The csrfmiddlewaretoken of the page's form, or None."""
    m = re.search(r'name="csrfmiddlewaretoken"\s+value="([^"]+)"', page or "") or \
        re.search(r'value="([^"]+)"\s+name="csrfmiddlewaretoken"', page or "")
    return m.group(1) if m else None


def agreement_form(page):
    """True when the page is the terms form (the agreement not yet posted)."""
    return 'name="prohibition_agreement"' in (page or "")


def form_options(page, name):
    """{label: value} of the search form's checkboxes called `name`
    (report_types, filer_types), for the probe and to confirm ANNUAL_TYPE."""
    out = {}
    for m in re.finditer(r"<input\b[^>]*>", page or "", re.I):
        tag = m.group(0)
        if 'name="{0}"'.format(name) not in tag:
            continue
        v = re.search(r'value="([^"]*)"', tag)
        rest = (page[m.end():m.end() + 200])
        label = text_of(re.split(r"<input\b|</label>", rest, flags=re.I)[0])
        out[label or (v.group(1) if v else "")] = v.group(1) if v else None
    return out


def search_fields(token, start, since, length=PAGE):
    """The DataTables POST for the Senators' annual reports filed since `since`."""
    return [("draw", "1"), ("start", str(start)), ("length", str(length)),
            ("report_types", "[{0}]".format(ANNUAL_TYPE)),
            ("filer_types", "[{0}]".format(SENATOR_FILER)),
            ("submitted_start_date", datetime.date.fromisoformat(since).strftime(
                "%m/%d/%Y 00:00:00")),
            ("submitted_end_date", ""), ("candidate_state", ""), ("senator_state", ""),
            ("office_id", ""), ("first_name", ""), ("last_name", ""),
            ("csrfmiddlewaretoken", token)]


def parse_listing(raw):
    """(total, [{'first', 'last', 'office', 'title', 'url', 'kind', 'filed', 'year'}])
    from the search's JSON reply."""
    data = json.loads(raw) if isinstance(raw, (str, bytes)) else raw
    out = []
    for row in data.get("data") or []:
        if len(row) < 5:
            continue
        first, last, office, link, filed = row[:5]
        href = HREF.search(link or "")
        url = href.group(1) if href else ""
        if url.startswith("/"):
            url = SITE + url
        title = text_of(link)
        kind = ("annual" if "/view/annual/" in url else "paper" if "/view/paper/" in url
                else "other")
        y = re.search(r"(?:CY|for)\s*((?:19|20)\d{2})", title)
        out.append({"first": text_of(first), "last": text_of(last), "office": text_of(office),
                    "title": title, "url": url, "kind": kind, "filed": us_date(text_of(filed)),
                    "year": y.group(1) if y else None,
                    "amended": bool(re.search(r"amend", title, re.I))})
    return int(data.get("recordsFiltered") or data.get("recordsTotal") or len(out)), out


def latest(reports):
    """Per Senator and report year, the latest filing (an amendment filed after
    the original replaces it)."""
    best = {}
    for r in reports:
        if r["kind"] not in ("annual", "paper"):
            continue
        k = (mi.fold(r["last"]), mi.fold(r["first"]), r["year"])
        if k not in best or (r["filed"] or "") > (best[k]["filed"] or ""):
            best[k] = r
    return list(best.values())


# --- a report -----------------------------------------------------------------------------

def parts(page):
    """[(number, title, headers, [[cell text]])] for each Part of a report page:
    the table that follows the Part's heading (none when 'None disclosed')."""
    heads = [(m.start(), m.end(), text_of(m.group(1))) for m in HEADING.finditer(page or "")]
    out = []
    for i, (s, e, title) in enumerate(heads):
        m = PART.match(title)
        if not m:
            continue
        stop = heads[i + 1][0] if i + 1 < len(heads) else len(page)
        # The next Part's heading ends this one, however the page nests it.
        for j in range(i + 1, len(heads)):
            if PART.match(heads[j][2]):
                stop = heads[j][0]
                break
        chunk = page[e:stop]
        t = TABLE.search(chunk)
        headers, rows = [], []
        if t:
            for tr in ROW.findall(t.group(0)):
                cells = CELL.findall(tr)
                if cells and all(k.lower() == "h" for k, _ in cells):
                    headers = [text_of(c) for _, c in cells]
                elif cells:
                    rows.append([text_of(c) for _, c in cells])
        out.append((m.group(1), mi.clean(m.group(2)), headers, rows))
    return out


def category(title):
    """The kept category's name for a Part title, or None (not read)."""
    for rx, name in PARTS:
        if rx.search(title or ""):
            return name
    return None


def _col(headers, rx):
    for i, h in enumerate(headers):
        if re.search(rx, h or "", re.I):
            return i
    return None


def _cell(row, i):
    return row[i] if i is not None and i < len(row) else ""


def entries(number, title, headers, rows):
    """(text, role, start, end) per row of one Part, the Senator's own only."""
    owner = next((i for i, h in enumerate(headers) if OWNER_HEAD.match(h or "")), None)
    num = _col(headers, r"^#$|^no\.?$")
    out = []
    for row in rows:
        if owner is not None and _cell(row, owner).strip().lower() not in SELF:
            continue
        if len(row) == 1 and re.match(r"none|no ", row[0], re.I):
            continue
        cat = category(title)
        if cat == "Assets and unearned income":
            a = _col(headers, r"^asset$|^asset name|description")
            a = 1 if a is None and len(row) > 1 else a
            typ = _cell(row, _col(headers, r"asset type|^type$"))
            val = _cell(row, _col(headers, r"^value"))
            text = _cell(row, a) + (" [{0}]".format(typ) if typ else "")
            out.append((text, "value " + val if val and val.lower() != "none" else None, None,
                        None))
            continue
        # The page's first column has no header (a toggle or the row number).
        skip = {owner, num} | {i for i, h in enumerate(headers) if not (h or "").strip()}
        start = end = None
        d = _col(headers, r"date")
        if cat == "Travel paid by others" and d is not None:
            dates = DATE.findall(_cell(row, d))
            start = us_date(dates[0]) if dates else None
            end = us_date(dates[-1]) if len(dates) > 1 else start
            skip.add(d)
        cells = [(headers[i] if i < len(headers) else "", c) for i, c in enumerate(row)
                 if i not in skip and c and c.strip()]
        if not cells:
            continue
        text = cells[0][1]
        role = "; ".join("{0}: {1}".format(h, c) if h else c for h, c in cells[1:]) or None
        out.append((text, role, start, end))
    return out


def parse_report(page, report, member_key=None):
    """mi_interests rows for one report (an annual report's HTML; None for a
    paper filing): the Senator's own entries only."""
    from src import member_registers as mr
    name = mi.clean("{0} {1}".format(report.get("first"), report.get("last")))
    year = report.get("year")
    base = dict(member_key=member_key, member_ref=report["url"].rstrip("/").rsplit("/", 1)[-1],
                name=name, start="{0}-01-01".format(year) if year else None,
                end="{0}-12-31".format(year) if year else None, declared=report.get("filed"),
                url=report["url"])
    kind = "Amended annual report" if report.get("amended") else "Annual report"
    found = parts(page) if page else []
    rows = [mi.interest(category="Report filed", text="{0} for {1}".format(kind, year or "?"),
                        role=None if found else "a paper filing (scanned): its contents are "
                        "not read", **base)]
    for number, title, headers, cells in found:
        cat = category(title)
        if not cat:
            continue
        for text, role, start, end in entries(number, title, headers, cells):
            row = mi.interest(category="Part {0}: {1}".format(number, cat), text=text, role=role,
                              **base)
            if start:
                row["start"], row["end"] = start, end
            rows.append(row)
    return [r for r in mr.keep(rows)
            if not any(FAMILY.search(r.get(f) or "") for f in ("text", "role"))]


# --- matching -----------------------------------------------------------------------------

def senate_keys(conn):
    """[(bioguide, folded name tokens)] for the Senators the store holds,
    most recently seen first."""
    try:
        rows = conn.execute("SELECT bioguide, name FROM us_members WHERE chamber='senate' "
                            "ORDER BY last_seen DESC").fetchall()
    except sqlite3.Error:
        return []
    return [(b, set(mi.fold(n).replace("-", " ").split())) for b, n in rows if b and n]


def match(report, keys):
    """The bioguide of the one Senator whose name holds the report's last name
    (every word of it) and its first name; failing the first name, the one
    Senator of that last name. None when not exactly one."""
    last = [w for w in re.sub(r"[^a-z ]", " ", mi.fold(report["last"]).replace("-", " ")).split()
            if w not in SUFFIXES]
    first = (re.sub(r"[^a-z ]", " ", mi.fold(report["first"])).split() or [""])[0]
    if not last:
        return None
    by_last = {b for b, toks in keys if all(w in toks for w in last)}
    both = {b for b, toks in keys if b in by_last and first in toks}
    if len(both) == 1:
        return next(iter(both))
    return next(iter(by_last)) if len(by_last) == 1 else None
