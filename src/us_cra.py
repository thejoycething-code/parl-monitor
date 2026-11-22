"""Rules received by Congress under the Congressional Review Act (23 October
2026: Chris, parity for the leaders).

THE GAP. The UK's statutory instruments carry the day each was laid before
Parliament; the US block (src/secondary_leg_sources/us.py) had the Federal
Register's proposal, publication and effective dates and Congress's
disapproval resolutions, but not the day a rule reached Congress, which is
when the Congressional Review Act's review window opens (5 U.S.C. 801(a)(1)(A):
an agency submits each rule to both Houses before it takes effect; 802 gives
each House its period to disapprove it).

THE SOURCE. The Congressional Record, keyless on GovInfo, as tools/us_record.py
reads it: each day's package metadata (www.govinfo.gov/metadata/pkg/
<package>/mods.xml) names its granules, and each House prints the
communications it received in one granule a day:

    House   "EXECUTIVE COMMUNICATIONS, ETC."         "EC-4854. A letter from the
            ..., transmitting the Department's final rule -- <title> (RIN:
            ...) received October 1, 2026, pursuant to 5 U.S.C. 801(a)(1)(A);
            ...; to the Committee on ..."
    Senate  "EXECUTIVE AND OTHER COMMUNICATIONS"      "EC-3456. A communication
            from the ..., transmitting, pursuant to law, the report of a rule
            entitled "<title>" (RIN...) received in the Office of the
            President of the Senate on October 1, 2026; to the Committee on ..."

Each entry that transmits a rule (it cites 801(a)(1), or says "rule entitled"
or "final rule") is a row of us_cra_receipts: the chamber, the EC number,
the rule's title as printed, the date received as printed (else none), the
sender and the committee. Nothing is classified here: the US adapter joins a
receipt to a stored rule ON OUR GROUND by its title, exactly (case and
punctuation folded, as it joins a disapproval resolution), and adds a 'laid'
step for that House. No window's end is invented: the Act counts days of
continuous session and session days, which no source we read prints.

INCREMENTAL. Each Record day the speeches reader has listed (us_record_days)
is read here once (us_cra_days), newest first, at most DAYS_A_RUN a run (three
requests a day: the metadata and the two granules), so the Congress's earlier
days are caught up over a few runs. A failed fetch is a gap and the day is
read again next run. Runs from tools/us_record.py, after the speeches.
"""

from __future__ import annotations

import datetime
import html
import re

FEED = "us-cra"
MODS = "https://www.govinfo.gov/metadata/pkg/{0}/mods.xml"
PAGE = "https://www.govinfo.gov/content/pkg/{0}/html/{1}.htm"
GRANULES = {"EXECUTIVE COMMUNICATIONS, ETC.": "House", "EXECUTIVE AND OTHER COMMUNICATIONS": "Senate"}
DAYS_A_RUN = 30
_ENTRY = re.compile(r"\bEC-(\d+)\.\s+")
_RULE = re.compile(r"801\(a\)\(1\)|rule entitled|\bfinal rule\b|\binterim rule\b|direct final rule", re.I)
# The Record prints the Senate's quotation marks as `` and '' (TeX style).
_SENATE_TITLE = re.compile(r"entitled\s+(?:``|[\"“])(.+?)(?:''|[\"”])", re.S)
# The House: "transmitting the Department's final rule -- <title> [Docket ...]
# (RIN: ...) received ...", and so for interim rules and temporary regulations.
_HOUSE_TITLE = re.compile(r"transmitting\b.*?\s(?:--|—|–)\s*(.+?)\s*(?:\[|\((?:RIN|Docket|FRL|EPA)|"
                          r"\breceived\b|, pursuant to)", re.S | re.I)
_PAGE_BREAK = re.compile(r"\[\[Page [A-Z]?\d+\]\]")
_RECEIVED = re.compile(r"received(?: during adjournment of the Senate)?(?: in the Office of the President "
                       r"of the Senate)?(?: on)?\s+([A-Z][a-z]+\.? \d{1,2}, \d{4})")
_FROM = re.compile(r"^A (?:letter|communication) from the (.+?), transmitting", re.S)
_COMMITTEE = re.compile(r"to the Committee on ([^;.]+)")
_TAG = re.compile(r"<[^>]+>")


def page_text(raw):
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8", errors="replace")
    m = re.search(r"<pre>(.*?)</pre>", raw or "", re.S | re.I)
    return _PAGE_BREAK.sub(" ", html.unescape(_TAG.sub("", m.group(1) if m else raw or "")))


def _date(text):
    for fmt in ("%B %d, %Y", "%b. %d, %Y", "%b %d, %Y"):
        try:
            return datetime.datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def parse_entries(text, chamber):
    """[{ec_number, title, received, agency, committee, text}] for the entries
    of a communications granule that transmit a rule."""
    flat = " ".join((text or "").split())
    parts = _ENTRY.split(flat)
    out = []
    for i in range(1, len(parts) - 1, 2):
        num, body = parts[i], parts[i + 1].strip()
        if not _RULE.search(body):
            continue
        m = (_SENATE_TITLE if chamber == "Senate" else _HOUSE_TITLE).search(body) or \
            _SENATE_TITLE.search(body) or _HOUSE_TITLE.search(body)
        title = " ".join(m.group(1).split()).rstrip(" ,") if m else None
        r = _RECEIVED.search(body)
        a = _FROM.search(body)
        c = _COMMITTEE.search(body)
        out.append({"ec_number": "EC-" + num, "title": title, "received": _date(r.group(1)) if r else None,
                    "agency": " ".join(a.group(1).split()) if a else None,
                    "committee": " ".join(c.group(1).split()) if c else None, "text": body[:2000]})
    return out


def store(conn, chamber, congress, record_date, pkg, granule, entries, today):
    for e in entries:
        conn.execute(
            "INSERT INTO us_cra_receipts (chamber, congress, ec_number, record_date, received, title, agency, "
            "committee, text, package_id, granule_id, first_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(chamber, congress, ec_number) DO UPDATE SET received=excluded.received, "
            "title=excluded.title, agency=excluded.agency, committee=excluded.committee, text=excluded.text",
            (chamber, congress, e["ec_number"], record_date, e["received"], e["title"], e["agency"],
             e["committee"], e["text"], pkg, granule, today))


_ITEM = re.compile(r'<relatedItem type="constituent" ID="id-([^"]+)".*?</relatedItem>', re.S)
_TITLE = re.compile(r"<title>(.*?)</title>", re.S)


def communication_granules(mods):
    """[(granule id, chamber)] of a day's communications granules, from its
    package metadata."""
    if isinstance(mods, bytes):
        mods = mods.decode("utf-8", errors="replace")
    out = []
    for m in _ITEM.finditer(mods or ""):
        t = _TITLE.search(m.group(0))
        chamber = GRANULES.get(" ".join(html.unescape(t.group(1)).split()).upper()) if t else None
        if chamber:
            out.append((m.group(1), chamber))
    return out


def read(conn, client, today, budget=None, limit=DAYS_A_RUN, log=print):
    """Read the communications of the Record days not yet read here, newest
    first. Returns (days read, receipts found, gaps)."""
    from src import db, us_store
    from src.http import FetchError
    us_store.ensure_schema(conn)
    days = conn.execute(
        "SELECT d.package_id, d.date, d.congress FROM us_record_days d LEFT JOIN us_cra_days c "
        "ON c.package_id = d.package_id WHERE c.package_id IS NULL OR c.status != 'read' "
        "ORDER BY d.date DESC LIMIT ?", (int(limit),)).fetchall()
    n = found = gaps = 0
    for pkg, date, congress in days:
        if budget is not None and budget.exhausted():
            log(budget.disclose("Record days' communications", n))
            break
        try:
            granules = communication_granules(client.get_bytes(MODS.format(pkg), FEED, "mods-" + pkg,
                                                               archive=False))
            got = 0
            for gid, chamber in granules:
                text = page_text(client.get_bytes(PAGE.format(pkg, gid), FEED, "page-" + gid, archive=False))
                entries = parse_entries(text, chamber)
                store(conn, chamber, congress, date, pkg, gid, entries, today)
                got += len(entries)
            status = "read"
        except (FetchError, ValueError) as exc:
            db.record_gap(conn, FEED, "{0} communications: {1}".format(pkg, str(exc)[:160]), today)
            gaps += 1
            got, status = 0, "gap"
        conn.execute("INSERT INTO us_cra_days (package_id, date, receipts, status, read_at) VALUES (?,?,?,?,?) "
                     "ON CONFLICT(package_id) DO UPDATE SET receipts=excluded.receipts, status=excluded.status, "
                     "read_at=excluded.read_at", (pkg, date, got, status, today))
        conn.commit()
        n += 1
        found += got
    log("us-cra: {0} Record day(s) read for their communications, {1} rule receipt(s), {2} gap(s)".format(
        n, found, gaps))
    return n, found, gaps
