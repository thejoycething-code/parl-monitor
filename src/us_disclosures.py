"""US House Members' financial disclosure reports: the Member's own entries.

    from src import us_disclosures as fd
    reports = fd.latest_reports(fd.parse_index(xml_bytes), year)
    rows = fd.parse_report(fd.report_text(pdf_bytes), report)

    python3 tools/member_intel.py us          # the weekly step, before make_us_votes.py

Chris's decision of 20 October 2026 (branch country-member-records): keep
US financial disclosures in, the US analogue of the UK's register of
members' financial interests, into the shared mi_interests table (cc 'us',
source 'us-fd'), shown on the US member pages (src/us_profiles.py,
templates/us-votes.html until 23 October 2026; since then the shared
template's member section, src/older_vote_pages.py).

THE LAW, SHOWN WHEREVER THE DATA IS. 5 U.S.C. 13107(c) makes it unlawful to
obtain or use these reports for any commercial purpose (other than news
dissemination) or in the solicitation of money for any political,
charitable or other purpose. Every page that shows a row from here carries
NOTICE, verbatim, and nothing downstream may use the rows for fundraising
or targeting donors.

THE SOURCE (probed 20 October 2026). The Clerk of the House
(disclosures-clerk.house.gov; robots.txt answers 404, so no rules) publishes
a bulk index per reporting year, public_disc/financial-pdfs/<year>FD.zip
(one XML of every filing: name, filing type, state and district, filing
date, DocID; about 100 KB), and each report as a PDF at
public_disc/financial-pdfs/<year>/<DocID>.pdf. The reader takes the bulk
index, never the search form, and per sitting Member their latest annual
report (filing type O, or an amendment A filed after it) for the last
reporting year, falling back to the year before. 432 originals for 2025.
Electronically filed reports (DocID 100...) carry text, read with pypdf;
about 30 paper filings are scans with none: they are listed as filed, their
contents not read. Periodic transaction reports (filing type P, stock
trades) are not read.

WHAT IS KEPT. One row per entry, verbatim, from the schedules the Member
reports on themselves:
  A  assets and unearned income (the asset, its type code, the value band);
  C  earned income;  D  liabilities;  E  positions held outside Congress;
  F  agreements;  G  gifts;  H  travel paid by others (sponsor, dates,
  itinerary);  I  payments to charity in lieu of honoraria;
and one 'Report filed' row per report with its date and the PDF.
Schedule B (transactions) is not read.

THE FAMILY RULE. The forms mark each asset, transaction and liability with
its owner: SP (spouse), DC (dependent child), JT (joint, with the spouse).
Rows owned SP, DC or JT are dropped whole, as Canada's joint holdings are;
any row whose text names a spouse, partner or relative is dropped too
(member_registers.family_entry: 'spouse salary', 'dependent child salary').
The investment vehicle details and the exclusions section are never read.
The PDFs are fetched with archive=False and never written to data/raw.

INCREMENTAL, WITHIN A BUDGET. A report already read (its PDF URL among the
rows) is not fetched again; new reports are read until US_FD_BUDGET seconds
(default 900) are spent, the rest on the next run, a [gap] line naming how
many wait. The Senate's reports (efdsearch.senate.gov) are read by
src/us_senate_efd.py (25 November 2026: Chris approved accepting the eFD's
terms in code), on GitHub's Senate half of the weekly, as source 'us-efd'.
"""

from __future__ import annotations

import datetime
import io
import os
import re
import sqlite3
import time
import xml.etree.ElementTree as ET
import zipfile

from src import member_intel as mi

SOURCE = "us-fd"
FEED = mi.FEED
SITE = "https://disclosures-clerk.house.gov/public_disc/financial-pdfs/"
INDEX = SITE + "{0}FD.zip"
PDF = SITE + "{0}/{1}.pdf"
NOTICE = ("Financial disclosure data: by law (5 U.S.C. 13107(c)) not for any commercial use or "
          "for soliciting money for any political, charitable or other purpose.")
# Until 25 November 2026 a [gap] line every run; the Senate is now src/us_senate_efd.py.
SENATE_GAP = ("Senate financial disclosures are read separately (tools/us_senate_efd.py, "
              "source us-efd, on GitHub's Senate half)")
BUDGET_S = 900
FAMILY_OWNERS = {"SP", "DC", "JT"}
SCHEDULES = {"A": "Assets and unearned income", "C": "Earned income", "D": "Liabilities",
             "E": "Positions", "F": "Agreements", "G": "Gifts",
             "H": "Travel paid by others", "I": "Payments to charity in lieu of honoraria"}
FILING_TYPES = {"O": "Annual report", "A": "Amended annual report"}

SCHED = re.compile(r"^S\s+([A-I]):")
END = re.compile(r"^(S\s+A\s+B\s+I|E\s{4,}S|C\s{6,}S|I CERTIFY|Digitally Signed)")
FURNITURE = re.compile(
    r"^(Filing ID #|Asset\s+Owner\s+Value|\$1,000\?|\* Investment Vehicle|https?://|Position\s+"
    r"Name\s+of\s+Organization|Source\s+Type\s+Amount|Owner\s+Creditor|Trip\s+Details|Source\s+"
    r"Start\s+Date|Lodging\?|Exp\.|None disclosed\.|Date\s+Parties|Source\s+Description|"
    r"Source\s+\(Name|Source\s+Activity|Date\s+Incurred|Liability$|Clerk of the House|"
    r"Days at Own|Inclusions$|Source Start$|Date$|End Date\b|Type$|Amount$)", re.I)
DETAIL = re.compile(r"^[LDC]\s+:")           # an asset's location, description or comment
# An asset type code ('[ST]', '[5F]', '[OL]'); a footnote number ('[10]') is not one.
CODE = re.compile(r"\[([A-Z][A-Z0-9]|[0-9][A-Z])\]")
OWNER = re.compile(r"^(SP|DC|JT)\b")
VALUE = re.compile(r"(\$[\d,]+(?:\s*-\s*\$[\d,]+)?|Over \$[\d,]+|Undetermined|Spouse/DC Over "
                   r"\$1,000,000)")
# The value band's second half, an income column, on lines of their own.
TAIL = re.compile(r"^(\$[\d,]+|-\s*\$|None$|Undetermined|Over \$|Not Applicable|N/A$|[A-Za-z0-9 ,/&()-]{3,40}"
                  r"\s?\$[\d,]+(\s*-\s*(\$[\d,]+)?)?$|(Interest|Dividends|Rent|Capital Gains|"
                  r"Tax-Deferred|Royalties|Distributions?)\b)")
DATES = re.compile(r"(\d{2}/\d{2}/\d{4})\s*(\d{2}/\d{2}/\d{4})")
MONTH_START = re.compile(r"^(January|February|March|April|May|June|July|August|September|October|"
                         r"November|December|\d{1,2}/\d{4}|\d{1,2}/\d{1,2}/\d{4})\b")
# The forms also name a child's account without an owner code ('Child savings
# account', a 529 plan): a dependant's, never stored.
US_FAMILY = re.compile(r"\b(child(ren)?'?s?|dependent'?s?|spouse'?s?)\b", re.I)


def us_date(text):
    """'08/06/2025' (US order) -> '2025-08-06'."""
    try:
        return datetime.datetime.strptime(text, "%m/%d/%Y").date().isoformat()
    except (TypeError, ValueError):
        return None


# --- the index ------------------------------------------------------------------------

def parse_index(raw):
    """[{'last', 'first', 'type', 'state_dst', 'year', 'filed', 'doc'}] from a
    <year>FD.zip (or its XML)."""
    if raw[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            name = next(n for n in z.namelist() if n.lower().endswith(".xml"))
            raw = z.read(name)
    root = ET.fromstring(raw.decode("utf-8-sig"))
    out = []
    for m in root:
        filed = (m.findtext("FilingDate") or "").strip()
        try:
            filed = datetime.datetime.strptime(filed, "%m/%d/%Y").date().isoformat()
        except ValueError:
            filed = None
        out.append({"last": (m.findtext("Last") or "").strip(),
                    "first": (m.findtext("First") or "").strip(),
                    "type": (m.findtext("FilingType") or "").strip(),
                    "state_dst": (m.findtext("StateDst") or "").strip(),
                    "year": (m.findtext("Year") or "").strip(),
                    "filed": filed, "doc": (m.findtext("DocID") or "").strip()})
    return out


def latest_reports(entries):
    """Per Member (name and seat), their latest annual report or amendment."""
    best = {}
    for e in entries:
        if e["type"] not in FILING_TYPES or not e["doc"]:
            continue
        k = (mi.fold(e["last"]), mi.fold(e["first"]), e["state_dst"])
        if k not in best or (e["filed"] or "") > (best[k]["filed"] or ""):
            best[k] = e
    return list(best.values())


# --- a report -------------------------------------------------------------------------

def report_text(raw):
    """The PDF's text with the form's NUL padding made spaces ('' for a scan)."""
    import pypdf
    reader = pypdf.PdfReader(io.BytesIO(raw))
    text = "\n".join((p.extract_text() or "") for p in reader.pages)
    return text.replace("\x00", " ")


def _sections(text):
    """{'A': [lines], 'C': [...], ...}: each schedule's lines, furniture dropped."""
    out, cur = {}, None
    for line in (text or "").split("\n"):
        ln = line.strip()
        if not ln:
            continue
        if END.match(ln):
            cur = None
            continue
        m = SCHED.match(ln)
        if m:
            cur = m.group(1)
            out.setdefault(cur, [])
            continue
        if cur and not FURNITURE.match(ln):
            out[cur].append(ln)
    return out


def _value(text):
    m = VALUE.search(text or "")
    return re.sub(r"\s+", " ", m.group(1)) if m else None


def _assets(lines):
    """Schedule A: (description, type code, owner, value) per asset. An asset
    ends at its [XX] type code; its owner (SP/DC/JT, blank for the Member) and
    value follow on that line or the next. An owner code seen anywhere in an
    asset's lines (the PDF's text order is not always the form's) marks it."""
    out, desc, owner_seen, in_detail, i = [], [], "", False, 0
    pending_value = None
    while i < len(lines):
        ln = lines[i]
        if DETAIL.match(ln):
            in_detail = not ln.rstrip().endswith(".")
            i += 1
            continue
        m = CODE.search(ln)
        if in_detail and not m and ln[:1].islower():
            # a description or comment running on (it starts in lower case)
            i += 1
            continue
        in_detail = False
        o = OWNER.match(ln)
        if o and not m:
            owner_seen = o.group(1)
            i += 1
            continue
        if not m:
            # At a page break the form prints 'Parent ⇒ SP $1 - $1,000 Tax-Deferred'
            # and the asset's name after the page header.
            split = re.match(r"^(.*⇒)\s+((?:SP|DC|JT)\b.*|\$.*|None.*|Undetermined.*|Over.*)$", ln)
            if split:
                desc.append(split.group(1))
                first = split.group(2).split()[0]
                if first in FAMILY_OWNERS:
                    owner_seen = first
                pending_value = _value(split.group(2))
            else:
                o = re.search(r"(?:^|[\s)\]])(SP|DC|JT)\s+(?=\$|None|Undetermined|Over)", ln)
                if o:                     # an owner column printed mid-line
                    owner_seen = o.group(1)
                if not TAIL.match(ln):
                    desc.append(ln)
            i += 1
            continue
        part = ln[:m.start()]
        # The PDF's text order can put the owner and value columns before the
        # asset's name on its line: 'SP None Tax-Deferred Vanguard ... [MF]'.
        o = re.search(r"(?:^|[\s)\]])(SP|DC|JT)\s+(?=\$|None|Undetermined|Over)", part)
        if o:
            owner_seen = o.group(1)
        lead = re.match(r"^\s*(?:(?:SP|DC|JT)\s+)?(\$[\d,]+(?:\s*-\s*\$[\d,]+)?|None|Undetermined|"
                        r"Over \$[\d,]+)\s*(?:Tax-Deferred|Interest|Dividends|Capital Gains,?|Rent|"
                        r"None)?\s*(?:\$[\d,]+(?:\s*-\s*(?:\$[\d,]+)?)?)?\s*", part)
        lead_value = None
        if lead and lead.end() > 0 and lead.group(1):
            lead_value, part = lead.group(1), part[lead.end():]
        desc.append(part)
        after = ln[m.end():].strip()
        if (not after or after.endswith("-")) and i + 1 < len(lines) and (
                OWNER.match(lines[i + 1]) or lines[i + 1].startswith("$")
                or re.match(r"^(Undetermined|None)", lines[i + 1])):
            i += 1
            after = (after + " " + lines[i]).strip()
        if after.rstrip().endswith("-") and i + 1 < len(lines) and lines[i + 1].startswith("$"):
            i += 1
            after += " " + lines[i]
        first = after.split()[0] if after.split() else ""
        owner = first if first in FAMILY_OWNERS else owner_seen
        name = mi.clean(" ".join(desc))
        # Income columns that the text order put before the name: 'K-1, LP
        # Income$2,501 - Broad River/MP, LP'.
        cut = re.sub(r"^.*\$[\d,]+(?:\s*-\s*(?:\$[\d,]+)?)?\s*", "", name)
        if cut and cut != name:
            name = cut
        out.append((name, m.group(1), owner, _value(after) or lead_value or pending_value))
        desc, owner_seen, pending_value = [], "", None
        i += 1
        while i < len(lines) and TAIL.match(lines[i]) and not CODE.search(lines[i]):
            i += 1
    return out


def _rows(lines, starts):
    """Lines joined into rows, a new row at each line `starts` matches."""
    out = []
    for ln in lines:
        if DETAIL.match(ln):
            continue
        if not out or (starts(ln) and not ln[:1].islower()):
            out.append(ln)
        else:
            out[-1] = out[-1] + " " + ln
    return [mi.clean(r) for r in out]


def _liabilities(lines, end=r"\$[\d,]+$"):
    """Schedule D (and C) rows: a row ends at its amount ('$250,001 - $500,000',
    '$13,941.00', 'N/A')."""
    out, cur = [], []
    for k, ln in enumerate(lines):
        if DETAIL.match(ln):
            continue
        cur.append(ln)
        nxt = lines[k + 1] if k + 1 < len(lines) else ""
        if re.search(end, ln) and not ln.rstrip().endswith("-") \
                and not nxt.startswith("$"):
            out.append(mi.clean(" ".join(cur)))
            cur = []
    if cur:
        out.append(mi.clean(" ".join(cur)))
    return out


def _open(itinerary):
    """True while an itinerary is still running on: it ends on a dash, or it
    has not come back to where it began (most trips are round trips)."""
    it = itinerary.strip()
    if not it or it.endswith("-"):
        return True
    legs = [x.strip() for x in it.split(" - ")]
    return len(legs) < 2 or fold_place(legs[0]) != fold_place(legs[-1])


def fold_place(text):
    return re.sub(r"[^a-z]", "", mi.fold(text))


def _trips(lines):
    """Schedule H: (sponsor, start, end, itinerary) per trip. A trip's dates
    sit on its sponsor's last line; the itinerary follows, its legs joined
    by ' - '."""
    trips, pending = [], []
    for ln in lines:
        if DETAIL.match(ln) or re.fullmatch(r"([YN]|\d+)(\s+([YN]|\d+))*", ln):
            continue
        d = DATES.search(ln)
        if d:
            trips.append([mi.clean(" ".join(pending + [ln[:d.start()]])), us_date(d.group(1)),
                          us_date(d.group(2)), ln[d.end():].strip()])
            pending = []
        elif trips and not pending and _open(trips[-1][3]):
            trips[-1][3] = (trips[-1][3] + " " + ln).strip()
        else:
            pending.append(ln)
    for t in trips:
        t[3] = mi.clean(re.sub(r"(\s+([YN]|\d+))+\s*$", "", t[3]))
    return trips


def parse_report(text, report, member_key=None, url=None):
    """mi_interests rows for one report: the Member's own entries only."""
    name = mi.clean("{0} {1}".format(report.get("first"), report.get("last")))
    year = report.get("year")
    base = dict(member_key=member_key, member_ref=report.get("doc"), name=name,
                start="{0}-01-01".format(year) if year else None,
                end="{0}-12-31".format(year) if year else None,
                declared=report.get("filed"), url=url)
    kind = FILING_TYPES.get(report.get("type"), "Report")
    sections = _sections(text)
    rows = [mi.interest(category="Report filed", text="{0} for {1}".format(kind, year),
                        role=None if sections else "a paper filing (scanned): its contents "
                        "are not read", **base)]
    for code, lines in sections.items():
        if code not in SCHEDULES:      # B: transactions, not read
            continue
        cat = "Schedule {0}: {1}".format(code, SCHEDULES[code])
        if code == "A":
            for desc, typ, owner, value in _assets(lines):
                if owner in FAMILY_OWNERS or not desc or re.search(
                        r"(?:^|[\s)\]])(SP|DC|JT)\s+(\$|None|Undetermined|Over)", desc):
                    continue
                rows.append(mi.interest(category=cat, text="{0} [{1}]".format(desc, typ),
                                        role="value " + value if value else None, **base))
        elif code == "D":
            for row in _liabilities(lines):
                if OWNER.match(row):
                    continue
                rows.append(mi.interest(category=cat, text=row, **base))
        elif code == "C":
            for row in _liabilities(lines, r"(\$[\d,.]+|N/A)$"):
                rows.append(mi.interest(category=cat, text=row, **base))
        elif code == "H":
            for source, start, end, itinerary in _trips(lines):
                row = mi.interest(category=cat, text=source, role=itinerary or None, **base)
                row["start"], row["end"] = start, end
                rows.append(row)
        elif code == "F":
            for row in _rows(lines, lambda ln: bool(MONTH_START.match(ln))):
                rows.append(mi.interest(category=cat, text=row, **base))
        else:   # E, G, I: one entry a line
            for row in _rows(lines, lambda ln: True):
                rows.append(mi.interest(category=cat, text=row, **base))
    from src import member_registers as mr
    return [r for r in mr.keep(rows)
            if not any(US_FAMILY.search(r.get(f) or "") for f in ("text", "role"))]


# --- matching and the run ---------------------------------------------------------------

def house_keys(conn):
    """{(state, district): [(bioguide, folded name)]} for House members."""
    out = {}
    try:
        rows = conn.execute("SELECT bioguide, name, state, district FROM us_members "
                            "WHERE chamber='house'").fetchall()
    except sqlite3.Error:
        return {}
    for bid, name, state, dist in rows:
        d = str(dist or "").upper()
        d = "0" if d in ("AL", "00", "0", "") else str(int(d)) if d.isdigit() else d
        out.setdefault((state, d), []).append((bid, mi.fold(name)))
    return out


def match(report, keys):
    sd = report["state_dst"]
    state, dist = sd[:2], sd[2:]
    dist = "0" if dist in ("AL", "00", "0", "") else str(int(dist)) if dist.isdigit() else dist
    last = mi.fold(report["last"]).split()
    hits = {b for b, n in keys.get((state, dist), []) if last and last[-1] in n.split()}
    return next(iter(hits)) if len(hits) == 1 else None


def fetch_us(conn, client, today, log=print, budget=None, **_):
    from src.robots_guard import guard
    g = guard(client, FEED)
    log("  us-fd: " + SENATE_GAP)
    year = int(today[:4])
    reports = []
    for y in (year - 1, year - 2):
        got = latest_reports(parse_index(g.get_bytes(INDEX.format(y), FEED,
                                                     "us-fd-index-{0}".format(y))))
        seen = {(mi.fold(r["last"]), mi.fold(r["first"]), r["state_dst"]) for r in reports}
        reports += [r for r in got
                    if (mi.fold(r["last"]), mi.fold(r["first"]), r["state_dst"]) not in seen]
    keys = house_keys(conn)
    reports = [dict(r, member_key=match(r, keys)) for r in reports]
    sitting = [r for r in reports if r["member_key"]]
    old = {}
    if mi.has_tables(conn):
        conn.row_factory = sqlite3.Row
        for r in conn.execute("SELECT * FROM mi_interests WHERE cc='us' AND source=?", (SOURCE,)):
            old.setdefault(r["url"], []).append({k: r[k] for k in r.keys()})
    budget = float(os.environ.get("US_FD_BUDGET", budget or BUDGET_S))
    started, rows, read, kept, waiting, scans = time.time(), [], 0, 0, 0, 0
    for r in sorted(sitting, key=lambda r: r["filed"] or "", reverse=True):
        url = PDF.format(r["year"], r["doc"])
        if url in old:
            rows += old[url]
            kept += 1
            continue
        if time.time() - started > budget:
            waiting += 1
            continue
        # archive=False: the report carries the spouse's and children's holdings.
        text = report_text(g.get_bytes(url, FEED, "us-fd-" + r["doc"], archive=False,
                                       timeout=120))
        got = parse_report(text, r, r["member_key"], url)
        scans += 0 if len(got) > 1 or text.strip() else 1
        rows += got
        read += 1
    if waiting:
        log("  [gap] us-fd: {0} report(s) left for the next run (budget {1:.0f} s)".format(
            waiting, budget))
    log("  us: {0} House report(s) indexed, {1} matched to a sitting Member; {2} read now, {3} "
        "kept from earlier runs, {4} scan(s) without text; {5} row(s)".format(
            len(reports), len(sitting), read, kept, scans, len(rows)))
    return {SOURCE: ([], rows, not waiting, "House annual reports {0}; {1}".format(
        year - 1, "Senate in us-efd"))}
