"""Australia's federal elections: parse, store and work out (29 October 2026,
the Australia Elections page).

    tools/pull_au_elections.py reads the sources; src/country_elections_page.py
    draws the page. This module is the part between them, offline and tested
    on fixtures (tests/test_au_elections.py).

THE SOURCES.

  * The AEC Tally Room's index, results.aec.gov.au/ (robots.txt disallows
    only some polling-place pages, asked at run time): every federal
    election since 2001 (2025 = event 31496) and every by-election since 2005
    (Farrer 2026 = 31633), each a link to its own pages. Results are the
    AEC's, Creative Commons Attribution 4.0 (www.aec.gov.au/footer/
    Copyright.htm), credited on the page.
  * For a general election (2004 on): the event's House downloads menu and
    its HouseMembersElectedDownload CSV, one row per division. 2001 has no
    CSV downloads, so its seats are not counted.
  * For a by-election: from 2017 the Tally Room links the division page
    itself, whose two-candidate-preferred table gives every TCP candidate's
    votes, share and the Elected status; before 2017 the event's
    HouseTcpByCandidateByPollingPlace CSV says who was elected and for which
    party (its votes are ordinary votes only, so no share is stored from it).
    Werriwa 2005 publishes no download at all: its winner is the Handbook's.
  * Polling days are not printed on the Tally Room's pages. A general
    election's is the Parliamentary Handbook's DateElection for the
    Parliament it elected (handbookapi.aph.gov.au/api/parliaments); a
    by-election's is the DateStart of the winner's Handbook service record
    that reads 'at by-election <year>' (recordsofservice, ROSTypeID 9), matched
    by division and year. An event neither dates is stored without one,
    never guessed.

Results are read once (a final result does not change); the index and the
Handbook's two lists are read every run. Nothing here forecasts: the latest
possible polling day is the law's, worked out step by step (latest_general).
"""

from __future__ import annotations

import csv
import datetime
import html as htmllib
import io
import re

FEED = "au-elections"
INDEX_URL = "https://results.aec.gov.au/"
HANDBOOK_PARLIAMENTS = ("https://handbookapi.aph.gov.au/api/parliaments?$select=PID,Name,DateElection,"
                        "DateOpening,DateDissolution,ParliamentEnd")
HANDBOOK_BYELECTIONS = ("https://handbookapi.aph.gov.au/api/recordsofservice?$filter=ROSTypeID%20eq%209%20and%20"
                        "contains(Text1,%27by-election%27)")
FIRST_CSV_YEAR = 2004            # 2001 has no CSV downloads
STATES = {"New South Wales": "NSW", "Victoria": "VIC", "Queensland": "QLD", "Western Australia": "WA",
          "South Australia": "SA", "Tasmania": "TAS", "Australian Capital Territory": "ACT",
          "Northern Territory": "NT"}


class Unreadable(ValueError):
    """A source answered with something that is not what was asked for."""


def fold(text):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).split())


def _plain(fragment):
    return " ".join(htmllib.unescape(re.sub(r"<[^>]+>", " ", fragment or "")).split())


# -- parsing ---------------------------------------------------------------------

_LINK = re.compile(r'<a[^>]+href="(\d{5})/([^"]+)"[^>]*>(.*?)</a>', re.S | re.I)
_GE = re.compile(r"^(\d{4}) federal election$", re.I)
_BY = re.compile(r"^(\d{4}) (.+?) by-election$", re.I)


def parse_index(text):
    """[{event_id, kind 'ge'|'by', year, division, name, url}] from the Tally
    Room's index: federal elections and House by-elections only (the 2023
    referendum and the 2014 WA Senate election are left out)."""
    out, seen = [], set()
    for eid, path, label in _LINK.findall(text or ""):
        name = _plain(label)
        ge, by = _GE.match(name), _BY.match(name)
        if not (ge or by) or eid in seen:
            continue
        seen.add(eid)
        out.append({"event_id": eid, "kind": "ge" if ge else "by", "year": int((ge or by).group(1)),
                    "division": by.group(2).strip() if by else None, "name": name,
                    "url": INDEX_URL + eid + "/" + path})
    if not any(e["kind"] == "ge" for e in out):
        raise Unreadable("no federal election in the Tally Room's index")
    return out


def parse_parliaments(payload):
    """[{pid, election, opening, dissolution, ended}] from the Handbook."""
    rows = payload.get("value") if isinstance(payload, dict) else None
    if not rows:
        raise Unreadable("no Parliaments in the Handbook's answer")
    return [{"pid": r.get("PID"), "election": (r.get("DateElection") or "")[:10] or None,
             "opening": (r.get("DateOpening") or "")[:10] or None,
             "dissolution": (r.get("DateDissolution") or "")[:10] or None,
             "ended": (r.get("ParliamentEnd") or "")[:10] or None} for r in rows]


_AT_BY = re.compile(r"for ([^,]+), ([A-Za-z ]+?)\s+at by-election (\d{4})")


def parse_byelection_records(payload):
    """{(folded division, year): (date, phid, display name)} from the
    Handbook's House service records that read 'at by-election <year>'."""
    rows = payload.get("value") if isinstance(payload, dict) else None
    if rows is None:
        raise Unreadable("no records in the Handbook's answer")
    out = {}
    for r in rows:
        date = (r.get("DateStart1") or "")[:10]
        for division, _state, year in _AT_BY.findall(r.get("Text1") or ""):
            if date.startswith(year):
                out.setdefault((fold(division), int(year)), (date, r.get("PHID"), r.get("DisplayName")))
    return out


def date_events(events, parliaments, byrecords):
    """Give each event its polling day and where it came from, in place."""
    by_year = {}
    for p in parliaments:
        if p["election"]:
            by_year.setdefault(int(p["election"][:4]), p["election"])
    for e in events:
        if e["kind"] == "ge":
            e["poll_date"] = by_year.get(e["year"])
            e["date_source"] = "handbook-parliaments" if e["poll_date"] else None
            e["winner"] = None
        else:
            got = byrecords.get((fold(e["division"]), e["year"]))
            e["poll_date"] = got[0] if got else None
            e["date_source"] = "handbook-service" if got else None
            e["winner"] = got[2] if got else None
    return events


def find_link(text, pattern):
    """The first href in a Tally Room page matching `pattern` (a regex), or None."""
    for href in re.findall(r'href="([^"]+)"', text or "", re.I):
        if re.search(pattern, href, re.I):
            return htmllib.unescape(href)
    return None


def _csv_rows(text):
    """The rows of an AEC download: its first line is a title, the second the header."""
    lines = (text or "").lstrip("﻿").splitlines()
    if len(lines) < 2 or "," not in lines[1]:
        raise Unreadable("not an AEC CSV download")
    return list(csv.DictReader(io.StringIO("\n".join(lines[1:]))))


def parse_members_elected(text):
    """[{division, state, candidate, party, party_ab}] from HouseMembersElectedDownload."""
    out = []
    for r in _csv_rows(text):
        if not r.get("DivisionNm"):
            continue
        out.append({"division": r["DivisionNm"].strip(), "state": (r.get("StateAb") or "").strip(),
                    "candidate": " ".join(x for x in ((r.get("GivenNm") or "").strip(), _surname(r.get("Surname"))) if x),
                    "party": (r.get("PartyNm") or "").strip() or None, "party_ab": (r.get("PartyAb") or "").strip() or None,
                    "votes": None, "share": None, "elected": 1})
    if not out:
        raise Unreadable("no members in the download")
    return out


def _surname(s):
    """'GEORGANAS' -> 'Georganas', 'McBAIN' -> 'McBain'."""
    return re.sub(r"[A-Z]{2,}", lambda m: m.group(0)[0] + m.group(0)[1:].lower(), (s or "").strip())


def parse_tcp_pp(text):
    """[{division, state, candidate, party, party_ab, elected}] from
    HouseTcpByCandidateByPollingPlaceDownload, one row per TCP candidate (its
    votes are ordinary votes only, so none are kept)."""
    out = {}
    for r in _csv_rows(text):
        key = r.get("CandidateID")
        if not key:
            continue
        got = out.setdefault(key, {"division": (r.get("DivisionNm") or "").strip(), "state": (r.get("StateAb") or "").strip(),
                                   "candidate": " ".join(x for x in ((r.get("GivenNm") or "").strip(), _surname(r.get("Surname"))) if x),
                                   "party": (r.get("PartyNm") or "").strip() or None,
                                   "party_ab": (r.get("PartyAb") or "").strip() or None,
                                   "votes": None, "share": None, "elected": 0})
        got["elected"] = got["elected"] or int((r.get("Elected") or "").strip().upper() == "Y")
    if not out:
        raise Unreadable("no candidates in the download")
    return list(out.values())


_TCP_CAPTION = re.compile(r"Two candidate preferred \(TCP\) for ([^(<]+?) \((\w+)\)\s*</caption>(.*?)</table>", re.S)
_TCP_ROW = re.compile(r'<td headers="tcpCnd">(.*?)</td><td headers="tcpPty">(.*?)</td><td headers="tcpVot"[^>]*>(.*?)</td>'
                      r'.*?<td headers="tcpTE"[^>]*>(.*?)</td>.*?<td headers="tcpSts">(.*?)</td>', re.S)


def parse_tcp_page(text):
    """[{division, state, candidate, party, votes, share, elected}] from a
    Tally Room division page's two-candidate-preferred table."""
    m = _TCP_CAPTION.search(text or "")
    if not m:
        raise Unreadable("no two-candidate-preferred table on the page")
    division, state, body = m.group(1).strip(), m.group(2).strip(), m.group(3)
    out = []
    for cand, party, votes, share, status in _TCP_ROW.findall(body):
        surname, _, given = _plain(cand).partition(",")
        try:
            v = int(_plain(votes).replace(",", ""))
            s = float(_plain(share))
        except ValueError:
            v, s = None, None
        out.append({"division": htmllib.unescape(division), "state": state,
                    "candidate": " ".join(x for x in (given.strip(), _surname(surname)) if x),
                    "party": _plain(party) or None, "party_ab": None, "votes": v, "share": s,
                    "elected": int("elected" in _plain(status).lower())})
    if len(out) < 2:
        raise Unreadable("fewer than two TCP candidates on the page")
    return out


# -- storing ---------------------------------------------------------------------

def store_events(conn, events, stamp):
    for e in events:
        conn.execute(
            "INSERT INTO au_elections (event_id, kind, year, name, division, poll_date, date_source, winner, url, "
            "first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(event_id) DO UPDATE SET "
            "kind = excluded.kind, year = excluded.year, name = excluded.name, division = excluded.division, "
            "poll_date = COALESCE(excluded.poll_date, au_elections.poll_date), "
            "date_source = COALESCE(excluded.date_source, au_elections.date_source), "
            "winner = COALESCE(excluded.winner, au_elections.winner), url = excluded.url, last_seen = excluded.last_seen",
            (e["event_id"], e["kind"], e["year"], e["name"], e["division"], e["poll_date"], e["date_source"],
             e.get("winner"), e["url"], stamp, stamp))
    conn.commit()
    return len(events)


def store_results(conn, event_id, rows, source, url, stamp):
    """Replace one event's results (read once: a final result does not move)."""
    conn.execute("DELETE FROM au_election_results WHERE event_id = ?", (event_id,))
    for r in rows:
        conn.execute(
            "INSERT OR REPLACE INTO au_election_results (event_id, division, state, candidate, party, party_ab, votes, "
            "share, elected, source, url, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (event_id, r["division"], r["state"], r["candidate"], r["party"], r["party_ab"], r["votes"], r["share"],
             r["elected"], source, url, stamp))
    conn.execute("UPDATE au_elections SET results_source = ?, results_read = ? WHERE event_id = ?",
                 (source, stamp, event_id))
    conn.commit()
    return len(rows)


def mark_unpublished(conn, event_id, why, stamp):
    """An event the AEC publishes no download for: read once, never again."""
    conn.execute("DELETE FROM au_election_results WHERE event_id = ?", (event_id,))
    conn.execute("UPDATE au_elections SET results_source = ?, results_read = ? WHERE event_id = ?",
                 ("none: " + why, stamp, event_id))
    conn.commit()


# -- working out ------------------------------------------------------------------

def _plus_years(day, years):
    try:
        return day.replace(year=day.year + years)
    except ValueError:                                      # 29 February
        return day.replace(year=day.year + years, day=28)


def latest_general(opening, dissolution, rules):
    """The latest polling day the law allows for the House, step by step:
    {start, start_kind, expiry, writs_by, nominations_by, polling_by, poll}.
    From the dissolution when there is one, else from the House's expiry
    (first meeting + term less a day)."""
    if not (opening or dissolution):
        return None
    h = rules["house"]
    if dissolution:
        start = datetime.date.fromisoformat(dissolution[:10])
        kind, expiry = "dissolution", None
    else:
        first = datetime.date.fromisoformat(opening[:10])
        expiry = _plus_years(first, int(h["term_years"])) - datetime.timedelta(days=1)
        start, kind = expiry, "expiry"
    writs = start + datetime.timedelta(days=int(h["writs_days"]))
    noms = writs + datetime.timedelta(days=int(h["nomination_max_days"]))
    polling_by = noms + datetime.timedelta(days=int(h["polling_max_days"]))
    poll = polling_by - datetime.timedelta(days=(polling_by.weekday() - 5) % 7)
    return {"start": start, "start_kind": kind, "expiry": expiry, "writs_by": writs, "nominations_by": noms,
            "polling_by": polling_by, "poll": poll}


def half_senate_window(rules):
    vacant = datetime.date.fromisoformat(str(rules["senate"]["places_vacant"]))
    return _plus_years(vacant, -1), vacant - datetime.timedelta(days=1)


def load_rules(path=None):
    import os
    import yaml
    path = path or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "au_elections.yaml")
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)
