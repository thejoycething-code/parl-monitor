#!/usr/bin/env python3
"""The US House's districts: who holds each, who held it before, and the
votes cast -> us_house_roll, us_seat_terms, us_seat_results (29 October 2026,
for the US Constituencies pages, src/us_constituencies.py).

    python3 tools/pull_us_seat_results.py              # the weekly step (jobs/us-weekly.sh)
    python3 tools/pull_us_seat_results.py --if-empty   # the deploy's: only when the store has no results yet
    python3 tools/pull_us_seat_results.py --full       # read the historical file and every FEC cycle again
    python3 tools/pull_us_seat_results.py --db PATH

Sources (robots.txt asked at run time through src/robots_guard; at least
PACE_S seconds apart on a host, FEC_PACE_S on www.fec.gov, whose robots.txt
asks every agent for a Crawl-delay of 10):

  * The House Clerk's member file, clerk.house.gov/xml/lists/MemberData.xml
    (robots.txt 404, no rules): each district's sitting member (bioguide,
    party, the day elected and sworn), or its vacancy with the member who
    left. One request a week.
  * congress-legislators (unitedstates.github.io, public domain; a documented
    source): every House term of every member since 1789, with its state,
    district number, dates and party: legislators-current.json weekly (one
    request) and legislators-historical.json (13 MB) only when the store has
    none of it yet, or with --full. Not archived: the files are public and
    versioned, and the URL is the provenance.
  * The FEC's "Federal Elections" spreadsheets (www.fec.gov, public domain):
    each general election's House results by state, district and candidate.
    The cycles with an .xlsx (2016, 2018, 2020, 2022) are read once each and
    never again (a result is final). For a later even year the FEC's results
    index is read once a run while that cycle is missing, and its file read
    when the FEC links it (29 October 2026: 2024 has only a candidate list,
    no votes). The older cycles are .xls or print layouts and are not read.
    Not archived (up to 6 MB a file; the URL is the provenance).

A DISTRICT NUMBER IS NOT A PLACE. Seats are keyed on the Clerk's
statedistrict code ('FL20', at large 'AK00'); a district of that number
before the last redistricting covered other ground, which the pages say.
Nothing is matched by name. A refused or unreadable source is a [gap] line
and a gaps row (feed us-seats); its stored rows stand. Exit 3 = stored with
gaps; 0 = all read. No AI, no paid API, nothing posted.
"""

from __future__ import annotations

import argparse
import datetime
import io
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

FEED = "us-seats"
PACE_S = 2.5
FEC_PACE_S = 10.0
MEMBERDATA_URL = "https://clerk.house.gov/xml/lists/MemberData.xml"
LEGISLATORS = "https://unitedstates.github.io/congress-legislators/legislators-{0}.json"
FEC = "https://www.fec.gov"
FEC_INDEX = FEC + "/introduction-campaign-finance/election-results-and-voting-information/"
# The cycles with a results .xlsx, as the FEC links them (read from the Mini, 29 October 2026).
FEC_FILES = {"2016": FEC + "/documents/1890/federalelections2016.xlsx",
             "2018": FEC + "/documents/2706/federalelections2018.xlsx",
             "2020": FEC + "/documents/4228/federalelections2020.xlsx",
             "2022": FEC + "/documents/5676/federalelections2022.xlsx"}
FIRST_UNREAD = 2024          # the first even year whose FEC file is looked for on the index
POLL_DAYS = {"2016": "2016-11-08", "2018": "2018-11-06", "2020": "2020-11-03", "2022": "2022-11-08",
             "2024": "2024-11-05"}
MIN_RESULT_ROWS = 800        # a cycle's House results hold about 1,800 candidates: fewer is a truncated file
TERRITORIES = ("AS", "DC", "GU", "MP", "PR", "VI")
CLERK_STATES = {"AQ": "AS"}  # the Clerk codes American Samoa AQ; the Census Bureau and congress-legislators AS
_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_RNS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


class Unreadable(ValueError):
    """A source answered with something that is not its list."""


def seat(state, district):
    """'FL', 20 -> 'FL20'; at large (0, '00', 'At Large', None) -> 'AK00'."""
    d = str(district if district is not None else "0").strip()
    if not d or d.lower().startswith("at") or not re.match(r"^-?\d+", d):
        d = "0"
    n = int(re.match(r"^-?\d+", d).group(0))
    return "{0}{1:02d}".format(state, max(n, 0))


def _ymd(el):
    raw = el.get("date") if el is not None else None
    return "{0}-{1}-{2}".format(raw[:4], raw[4:6], raw[6:8]) if raw and len(raw) == 8 else None


def parse_memberdata(text):
    """[{seat, bioguide, name, party, caucus, elected_date, sworn_date, vacant,
    predecessor, predecessor_id, vacated, cause}] and the file's publish date."""
    try:
        root = ET.fromstring(text.encode("utf-8") if isinstance(text, str) else text)
    except ET.ParseError as exc:
        raise Unreadable("not XML ({0})".format(exc)) from exc
    members = root.find("members")
    if members is None or len(members) < 400:
        raise Unreadable("{0} members in the file".format(0 if members is None else len(members)))
    out = []
    for m in members:
        code = (m.findtext("statedistrict") or "").strip()
        if not re.match(r"^[A-Z]{2}\d{2}$", code):
            continue
        code = CLERK_STATES.get(code[:2], code[:2]) + code[2:]
        mi = m.find("member-info")
        bio = (mi.findtext("bioguideID") if mi is not None else "") or ""
        pred = m.find("predecessor-info")
        out.append({"seat": code, "bioguide": bio.strip() or None,
                    "name": (mi.findtext("official-name") or "").strip() or None if mi is not None else None,
                    "party": (mi.findtext("party") or "").strip() or None if mi is not None else None,
                    "caucus": (mi.findtext("caucus") or "").strip() or None if mi is not None else None,
                    "elected_date": _ymd(mi.find("elected-date")) if mi is not None else None,
                    "sworn_date": _ymd(mi.find("sworn-date")) if mi is not None else None,
                    "vacant": 0 if bio.strip() else 1,
                    "predecessor": (pred.findtext("pred-official-name") or "").strip() or None if pred is not None else None,
                    "predecessor_id": (pred.findtext("pred-memindex") or "").strip() or None if pred is not None else None,
                    "predecessor_party": (pred.findtext("pred-party") or "").strip() or None if pred is not None else None,
                    "vacated": _ymd(pred.find("pred-vacate-date")) if pred is not None else None,
                    "cause": (pred.findtext("pred-footnote") or "").strip() or None if pred is not None else None})
    return out, root.get("publish-date")


PARTY = {"Republican": "R", "Democrat": "D", "Independent": "I"}


def parse_terms(rows, source):
    """[{seat, bioguide, name, party, start, end, source}]: every House term
    (type 'rep') in a congress-legislators file."""
    if not isinstance(rows, list) or not rows:
        raise Unreadable("the legislators file is empty or not a list")
    out = []
    for m in rows:
        bio = (m.get("id") or {}).get("bioguide")
        nm = m.get("name") or {}
        name = nm.get("official_full") or " ".join(x for x in (nm.get("first"), nm.get("middle") if not nm.get("official_full") else None,
                                                                  nm.get("last"), nm.get("suffix")) if x)
        for t in m.get("terms") or []:
            if t.get("type") != "rep" or not t.get("state") or not t.get("start") or not bio:
                continue
            out.append({"seat": seat(t["state"], t.get("district")), "bioguide": bio, "name": name,
                        "party": PARTY.get(t.get("party"), t.get("party")), "start": t["start"], "end": t.get("end"),
                        "source": source})
    return out


# -- the FEC's spreadsheets (stdlib only) ---------------------------------------------

def xlsx_sheets(blob):
    """{sheet name: worksheet path} and the shared strings of an .xlsx."""
    try:
        zf = zipfile.ZipFile(io.BytesIO(blob))
        wb = ET.fromstring(zf.read("xl/workbook.xml"))
        rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))}
    except (zipfile.BadZipFile, KeyError, ET.ParseError) as exc:
        raise Unreadable("not an .xlsx ({0})".format(exc)) from exc
    shared = []
    if "xl/sharedStrings.xml" in zf.namelist():
        for si in ET.fromstring(zf.read("xl/sharedStrings.xml")).iter(_NS + "si"):
            shared.append("".join(t.text or "" for t in si.iter(_NS + "t")))
    sheets = {}
    for s in wb.iter(_NS + "sheet"):
        target = rels.get(s.get(_RNS + "id")) or ""
        target = target.lstrip("/")
        sheets[s.get("name")] = target if target.startswith("xl/") else "xl/" + target
    return zf, shared, sheets


def xlsx_rows(zf, shared, target):
    out = []
    for row in ET.fromstring(zf.read(target)).iter(_NS + "row"):
        vals = {}
        for c in row.findall(_NS + "c"):
            col = re.match(r"[A-Z]+", c.get("r") or "")
            if not col:
                continue
            v = c.find(_NS + "v")
            kind = c.get("t")
            if kind == "s" and v is not None:
                text = shared[int(v.text)]
            elif kind == "inlineStr":
                text = "".join(t.text or "" for t in c.iter(_NS + "t"))
            else:
                text = v.text if v is not None else None
            vals[col.group(0)] = (text or "").strip()
        out.append(vals)
    return out


def _num(text):
    t = (text or "").replace(",", "").strip()
    return int(float(t)) if re.match(r"^\d+(\.\d+)?$", t) else None


HEADS = {"state": ("STATE ABBREVIATION",), "district": ("DISTRICT", "D"), "fec": ("FEC ID", "FEC ID#"),
         "inc": ("(I)", "(I) INCUMBENT INDICATOR"), "name": ("CANDIDATE NAME",), "party": ("PARTY",),
         "label": ("TOTAL VOTES",), "general": ("GENERAL VOTES",), "runoff": ("GE RUNOFF ELECTION VOTES",),
         "combined": ("COMBINED GE PARTY TOTALS",), "won": ("GE WINNER INDICATOR",)}


def _columns(header):
    cols = {}
    for col, text in header.items():
        t = " ".join((text or "").upper().split())
        for key, names in HEADS.items():
            if key in cols:
                continue
            if any(t == n or (key not in ("name", "party") and n not in ("D", "(I)") and t.startswith(n)) for n in names):
                cols[key] = col
    return cols


def parse_fec_house(blob, election, url):
    """[{seat, election, candidate, fec_id, party, votes, runoff_votes, elected,
    incumbent, note, url}] from one cycle's 'House Results by State' sheet. A
    candidate on several party lines (New York, Connecticut) is one row: the
    combined total where the FEC gives one, else the lines summed, under the
    Republican or Democratic line if any, else the first. Primary-only
    candidates (no general votes, not the winner) and unexpired-term specials
    are left out; write-ins ('Scattered') are kept as one row."""
    zf, shared, sheets = xlsx_sheets(blob)
    name = next((n for n in sheets if "house results" in n.lower()), None)
    if not name:
        raise Unreadable("no 'House Results' sheet")
    rows = xlsx_rows(zf, shared, sheets[name])
    at = next((i for i, r in enumerate(rows) if any((v or "").upper() == "STATE ABBREVIATION" for v in r.values())), None)
    if at is None:
        raise Unreadable("no header row in the House sheet")
    c = _columns(rows[at])
    missing = [k for k in ("state", "district", "name", "party", "general", "won") if k not in c]
    if missing:
        raise Unreadable("House sheet columns not found: " + ", ".join(missing))
    by = {}
    for r in rows[at + 1:]:
        g = lambda k: (r.get(c[k]) or "").strip() if k in c else ""  # noqa: E731
        st, dist, cand = g("state"), g("district"), g("name")
        if not st or not cand or not re.match(r"^\d{2}(\s*-\s*FULL TERM)?$", dist.upper()):
            continue
        if g("label").lower().endswith("votes:"):
            continue
        general, won = g("general"), g("won").upper() == "W"
        votes = _num(general)
        if votes is None and not won and general.lower() != "unopposed":
            continue
        fec = g("fec") if g("fec").lower() != "n/a" else ""
        scattered = cand.lower().startswith("scattered")
        key = (st, dist[:2], fec or ("scattered" if scattered else cand.lower()))
        x = by.setdefault(key, {"seat": seat(st, dist[:2]), "election": election, "fec_id": fec or None,
                                "candidate": "Write-ins" if scattered else re.sub(r"\s+", " ", _first_last(cand)),
                                "lines": [], "votes": 0, "combined": None, "runoff_votes": _num(g("runoff")),
                                "elected": 0, "incumbent": 0, "note": None, "url": url})
        x["lines"].append(g("party"))
        x["votes"] += votes or 0
        x["combined"] = x["combined"] or _num(g("combined"))
        x["elected"] = max(x["elected"], 1 if won else 0)
        x["incumbent"] = max(x["incumbent"], 1 if g("inc").upper().startswith("(I)") else 0)
        x["runoff_votes"] = x["runoff_votes"] or _num(g("runoff"))
        if general.lower() == "unopposed":
            x["note"] = "unopposed: no general election vote held"
    out = []
    for x in by.values():
        lines = [p for p in x.pop("lines") if p]
        main = next((p for p in lines if p.upper() in ("R", "D", "REP", "DEM")), lines[0] if lines else None)
        x["party"] = "W" if x["candidate"] == "Write-ins" else main
        x["votes"] = x.pop("combined") or x["votes"] or None
        out.append(x)
    totals = {}
    for x in out:
        totals[x["seat"]] = totals.get(x["seat"], 0) + (x["votes"] or 0)
    for x in out:
        t = totals.get(x["seat"]) or 0
        x["share"] = round(100.0 * x["votes"] / t, 2) if x["votes"] and t else None
        x["total"] = t or None
    return sorted(out, key=lambda x: (x["seat"], -(x["votes"] or 0)))


def _first_last(name):
    """'Carl, Jerry' -> 'Jerry Carl'; anything else as it stands. The FEC's
    footnote marks ('Bye, Chris #') are dropped."""
    name = re.sub(r"\s*[#*\u2020]+\s*", " ", name).strip()
    if "," in name:
        last, _sep, first = name.partition(",")
        return "{0} {1}".format(first.strip(), last.strip()).strip()
    return name.strip()


def fec_links(page, year):
    """The 'federal-elections-YYYY' page linked on the FEC's results index, or None."""
    m = re.search(r'href="([^"]*federal-elections-{0}/?)"'.format(year), page or "")
    if not m:
        return None
    href = m.group(1)
    return href if href.startswith("http") else FEC + href


def fec_xlsx(page, year):
    m = re.search(r'href="([^"]*federalelections{0}\.xlsx)"'.format(year), page or "", re.I)
    if not m:
        return None
    href = m.group(1)
    return href if href.startswith("http") else FEC + href


# -- store -----------------------------------------------------------------------------

def store_roll(conn, rows, stamp):
    conn.execute("DELETE FROM us_house_roll")
    for r in rows:
        conn.execute("INSERT INTO us_house_roll (seat, bioguide, name, party, caucus, elected_date, sworn_date, vacant, "
                     "predecessor, predecessor_id, predecessor_party, vacated, cause, last_seen) "
                     "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                     (r["seat"], r["bioguide"], r["name"], r["party"], r["caucus"], r["elected_date"], r["sworn_date"],
                      r["vacant"], r["predecessor"], r["predecessor_id"], r["predecessor_party"], r["vacated"], r["cause"],
                      stamp))
    conn.commit()
    return len(rows)


def store_terms(conn, rows, stamp):
    for r in rows:
        conn.execute("INSERT INTO us_seat_terms (seat, bioguide, start, end, name, party, source, last_seen) "
                     "VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(seat, bioguide, start) DO UPDATE SET end = excluded.end, "
                     "name = excluded.name, party = excluded.party, source = excluded.source, last_seen = excluded.last_seen",
                     (r["seat"], r["bioguide"], r["start"], r["end"], r["name"], r["party"], r["source"], stamp))
    conn.commit()
    return len(rows)


def store_results(conn, rows, stamp):
    if not rows:
        return 0
    conn.execute("DELETE FROM us_seat_results WHERE election = ?", (rows[0]["election"],))
    for r in rows:
        conn.execute("INSERT OR REPLACE INTO us_seat_results (seat, election, poll_date, candidate, fec_id, party, votes, "
                     "share, total, runoff_votes, elected, incumbent, note, source, url, last_seen) "
                     "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,'fec',?,?)",
                     (r["seat"], r["election"], POLL_DAYS.get(r["election"]), r["candidate"], r["fec_id"], r["party"],
                      r["votes"], r["share"], r["total"], r["runoff_votes"], r["elected"], r["incumbent"], r["note"],
                      r["url"], stamp))
    conn.commit()
    return len(rows)


def _have(conn, sql, args=()):
    try:
        return conn.execute(sql, args).fetchone()[0]
    except Exception:                                       # noqa: BLE001
        return 0


def run(conn, client, stamp, full=False, log=print, today=None):
    """Returns the gap details (an empty list when all was read)."""
    from src.http import FetchError
    today = today or datetime.date.fromisoformat(stamp[:10])
    gaps = []
    try:
        rows, published = parse_memberdata(client.get_text(MEMBERDATA_URL, FEED, "memberdata"))
        n = store_roll(conn, rows, stamp)
        log("us-seats: the Clerk's roll ({0}): {1} seats, {2} vacant".format(published or "undated", n,
                                                                             sum(r["vacant"] for r in rows)))
    except (FetchError, Unreadable) as exc:
        gaps.append("the Clerk's member file ({0}) unreadable: {1}; the stored roll stands".format(MEMBERDATA_URL, str(exc)[:160]))
    which = ["current"] + (["historical"] if full or not _have(
        conn, "SELECT COUNT(*) FROM us_seat_terms WHERE source = 'historical'") else [])
    for name in which:
        url = LEGISLATORS.format(name)
        try:
            terms = parse_terms(json.loads(client.get_text(url, FEED, "legislators-" + name, archive=False)), name)
        except (FetchError, Unreadable, ValueError) as exc:
            gaps.append("congress-legislators {0} ({1}) unreadable: {2}; stored terms stand".format(name, url, str(exc)[:160]))
            continue
        log("us-seats: congress-legislators {0}: {1} House terms".format(name, store_terms(conn, terms, stamp)))
    have = {r[0] for r in conn.execute("SELECT DISTINCT election FROM us_seat_results").fetchall()}
    files = dict(FEC_FILES)
    missing = [str(y) for y in range(FIRST_UNREAD, today.year + 1, 2) if str(y) not in have
               and POLL_DAYS.get(str(y), "{0}-11-01".format(y)) < today.isoformat()]
    if missing:
        try:
            index = client.get_text(FEC_INDEX, FEED, "fec-index")
            for y in missing:
                page_url = fec_links(index, y)
                if not page_url:
                    log("us-seats: the FEC has not linked a {0} results page yet".format(y))
                    continue
                href = fec_xlsx(client.get_text(page_url, FEED, "fec-{0}".format(y)), y)
                if href:
                    files[y] = href
                else:
                    log("us-seats: the FEC's {0} page has no results .xlsx yet".format(y))
        except FetchError as exc:
            gaps.append("the FEC's results index unreadable: {0}; later cycles wait".format(str(exc)[:160]))
    for year, url in sorted(files.items()):
        if year in have and not full:
            continue
        try:
            rows = parse_fec_house(client.get_bytes(url, FEED, "fec-house-{0}".format(year), archive=False), year, url)
            if len(rows) < MIN_RESULT_ROWS:
                raise Unreadable("only {0} House candidates".format(len(rows)))
        except (FetchError, Unreadable) as exc:
            gaps.append("the FEC's {0} results ({1}) unreadable: {2}; read again next run".format(year, url, str(exc)[:160]))
            continue
        log("us-seats: FEC {0}: {1} candidates in {2} districts".format(year, store_results(conn, rows, stamp),
                                                                     len({r["seat"] for r in rows})))
    if gaps:
        from src import db
        db.record_gaps(conn, FEED, gaps, edition=stamp[:10])
        for g in gaps:
            log("  [gap] {0}: {1}".format(FEED, g))
    conn.commit()
    return gaps


def make_client():
    from src import robots_guard
    from src.http import HttpClient
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    for host in ("clerk.house.gov", "unitedstates.github.io"):
        client.set_host_throttle(host, PACE_S)
    client.set_host_throttle("www.fec.gov", FEC_PACE_S)
    return robots_guard.guard(client, FEED)


def main(argv=None):
    from src import db, us_store
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--full", action="store_true", help="read the historical file and every FEC cycle again")
    ap.add_argument("--if-empty", action="store_true", help="do nothing when the store already has results")
    args = ap.parse_args(argv)
    conn = us_store.ensure_schema(db.init_db(db.connect(args.db)))
    if args.if_empty and _have(conn, "SELECT COUNT(*) FROM us_seat_results"):
        print("us-seats: the store has results; nothing to do")
        return 0
    stamp = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    gaps = run(conn, make_client(), stamp, full=args.full)
    n = lambda sql: conn.execute(sql).fetchone()[0]  # noqa: E731
    print("  store: {0} seats on the roll ({1} vacant); {2} House terms; {3} FEC results in {4} cycle(s)".format(
        n("SELECT COUNT(*) FROM us_house_roll"), n("SELECT COUNT(*) FROM us_house_roll WHERE vacant = 1"),
        n("SELECT COUNT(*) FROM us_seat_terms"), n("SELECT COUNT(*) FROM us_seat_results"),
        n("SELECT COUNT(DISTINCT election) FROM us_seat_results")))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
