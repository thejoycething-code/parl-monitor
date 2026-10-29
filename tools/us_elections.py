#!/usr/bin/env python3
"""The United States' federal elections to come and just held -> us_elections
(29 October 2026, for the US Elections page, src/us_elections_page.py).

    python3 tools/us_elections.py                # every source (the US weekly)
    python3 tools/us_elections.py --db PATH      # another store
    python3 tools/us_elections.py --offline      # config only: no request

Sources (robots.txt asked at run time through src/robots_guard; at least
PACE_S seconds between requests to a host):

  * The House Clerk's vacancies page, clerk.house.gov/Members/ViewVacancies
    (robots.txt answers 404: no rules): every seat vacated in the current
    Congress, session by session, with the reason and the day ("Resigned
    April 21, 2026", "Passed Away April 22, 2026"), the member who left
    (bioguide from the profile link), and either the successor ("Succeeded
    August 25, 2026": the special election's day; "Oath of Office on
    September 01, 2026") or the special election to come ("Special Election
    / Date TBD", or its date). One request.
  * congress-legislators' legislators-current.json (unitedstates.github.io,
    public domain; a documented source): every sitting member, and each
    senator's class, the end of the term and how they hold it. The seats up at a general election
    are the class whose terms end on the 3 January after it, and any seat an
    appointee holds until a special election that day (`end-type`
    'special-election', ending on polling day: Ohio and Florida in 2026). One
    request.
  * config/us_elections.yaml (by hand): the general election rule (2 U.S.C.
    7, the Tuesday next after the first Monday in November of every even
    year), the last and next polling days, the day the next Congress
    convenes (the Twentieth Amendment) and which Senate class each year
    elects.

NOTHING IS INFERRED. A vacancy is "called" only when the Clerk prints its
special election's date, "filled" once the Clerk prints its successor. Once
a general election's polling day has passed the page says it was held and
that the results are not certified; it never names a winner. Winners reach
the store only through the members' own records (the Clerk's roll and
congress-legislators) once the new Congress meets. Exit 3 when something was
stored with gaps (the house pattern).
"""

from __future__ import annotations

import argparse
import datetime
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

FEED = "us-elections"
PACE_S = 2.5
CLERK = "https://clerk.house.gov"
VACANCIES_URL = CLERK + "/Members/ViewVacancies"
LEGISLATORS_URL = "https://unitedstates.github.io/congress-legislators/legislators-current.json"
CONFIG = os.path.join(ROOT, "config", "us_elections.yaml")
CHALLENGE = ("Just a moment...", "challenge-platform", "cf-chl", "Attention Required! | Cloudflare")

STATES = {
    "Alabama": "AL", "Alaska": "AK", "Arizona": "AZ", "Arkansas": "AR", "California": "CA", "Colorado": "CO",
    "Connecticut": "CT", "Delaware": "DE", "Florida": "FL", "Georgia": "GA", "Hawaii": "HI", "Idaho": "ID",
    "Illinois": "IL", "Indiana": "IN", "Iowa": "IA", "Kansas": "KS", "Kentucky": "KY", "Louisiana": "LA",
    "Maine": "ME", "Maryland": "MD", "Massachusetts": "MA", "Michigan": "MI", "Minnesota": "MN",
    "Mississippi": "MS", "Missouri": "MO", "Montana": "MT", "Nebraska": "NE", "Nevada": "NV",
    "New Hampshire": "NH", "New Jersey": "NJ", "New Mexico": "NM", "New York": "NY", "North Carolina": "NC",
    "North Dakota": "ND", "Ohio": "OH", "Oklahoma": "OK", "Oregon": "OR", "Pennsylvania": "PA",
    "Rhode Island": "RI", "South Carolina": "SC", "South Dakota": "SD", "Tennessee": "TN", "Texas": "TX",
    "Utah": "UT", "Vermont": "VT", "Virginia": "VA", "Washington": "WA", "West Virginia": "WV",
    "Wisconsin": "WI", "Wyoming": "WY", "American Samoa": "AS", "District of Columbia": "DC", "Guam": "GU",
    "Northern Mariana Islands": "MP", "Puerto Rico": "PR", "Virgin Islands": "VI"}
STATE_NAMES = {v: k for k, v in STATES.items()}
MONTHS = {m: i for i, m in enumerate("January February March April May June July August September October "
                                     "November December".split(), 1)}
PARTY = {"Republican": "R", "Democrat": "D", "Independent": "I"}


class Unreadable(ValueError):
    """A source answered with something that is not its list."""


def plain(fragment):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment or "")).split())


def long_date(text):
    """'August 25, 2026' / 'September 01, 2026' -> '2026-08-25'; None otherwise."""
    m = re.search(r"\b([A-Z][a-z]+)\s+(\d{1,2}),\s+(\d{4})\b", text or "")
    if not m or m.group(1) not in MONTHS:
        return None
    try:
        return datetime.date(int(m.group(3)), MONTHS[m.group(1)], int(m.group(2))).isoformat()
    except ValueError:
        return None


def _rep(name):
    return re.sub(r"^(Rep\.|Del\.|Res\. Comm\.|Representative|Delegate)\s+", "", plain(name)).strip()


_TOKEN = re.compile(r'<p class="title"[^>]*>(?P<title>.*?)</p>|<h3 class="library-h3">(?P<h3>.*?)</h3>|'
                    r'href="/members/(?P<id>[A-Z]\d{6})"', re.S)
_SEAT = re.compile(r"^(?P<state>.+?)\s+[–—-]\s+(?:(?P<n>\d+)(?:st|nd|rd|th)\s+District|(?P<al>At[- ]Large)|"
                   r"(?P<del>Delegate|Resident Commissioner))$", re.I)


def parse_vacancies(page):
    """(congress, [{state, district, session, reason, vacancy_date, predecessor,
    predecessor_id, poll_date, poll_note, successor, successor_id, sworn_date,
    status}]) from the Clerk's vacancies page, in its order."""
    if any(m in (page or "") for m in CHALLENGE):
        raise Unreadable("a challenge page, not the vacancies")
    head = re.search(r"Vacancies of the (\d+)(?:st|nd|rd|th) Congress", page or "")
    if not head:
        raise Unreadable("no 'Vacancies of the Nth Congress' heading")
    congress = int(head.group(1))
    out = []
    sessions = [(m.start(), int(m.group(1))) for m in re.finditer(r"<h2>\s*Session\s+(\d+)\s*</h2>", page)]
    parts = re.split(r'<p class="border_bottom"[^>]*>', page)
    pos = len(parts[0])
    for part in parts[1:]:
        at = pos
        pos += len(part) + 1
        seat_text, _sep, body = part.partition("</p>")
        m = _SEAT.match(plain(seat_text))
        if not m:
            continue
        state = STATES.get(m.group("state").strip().title()) or STATES.get(m.group("state").strip())
        if not state:
            continue
        district = m.group("n") or "AL"
        session = next((s for start, s in reversed(sessions) if start < at), None)
        row = {"state": state, "district": district, "session": session, "reason": None, "vacancy_date": None,
               "predecessor": None, "predecessor_id": None, "poll_date": None, "poll_note": None, "successor": None,
               "successor_id": None, "sworn_date": None}
        want, ids = None, []
        for t in _TOKEN.finditer(body):
            if t.group("id"):
                ids.append(t.group("id"))
            elif t.group("title") is not None:
                text = plain(t.group("title"))
                if text.lower().startswith("succeeded"):
                    row["poll_date"], want = long_date(text), "successor"
                elif text.lower().startswith("oath of office"):
                    row["sworn_date"] = long_date(text)
                elif text.lower().startswith("special election"):
                    want = "special"
                elif row["reason"] is None and long_date(text):
                    row["reason"] = re.sub(r"\s+[A-Z][a-z]+\s+\d{1,2},\s+\d{4}.*$", "", text).strip()
                    row["vacancy_date"], want = long_date(text), "predecessor"
            elif t.group("h3") is not None:
                text = plain(t.group("h3"))
                if want == "predecessor":
                    row["predecessor"] = _rep(text)
                elif want == "successor":
                    row["successor"] = _rep(text)
                elif want == "special":
                    row["poll_date"] = long_date(text)
                    row["poll_note"] = None if row["poll_date"] else text
                want = None
        row["predecessor_id"] = ids[0] if ids else None
        row["successor_id"] = ids[1] if row["successor"] and len(ids) > 1 else None
        row["status"] = "filled" if row["successor"] else "called" if row["poll_date"] else "vacant"
        if row["vacancy_date"]:
            out.append(row)
    if not out and "border_bottom" in (page or ""):
        raise Unreadable("vacancy blocks found but none parsed")
    return congress, out


TERRITORIES = ("AS", "DC", "GU", "MP", "PR", "VI")       # a delegate or the resident commissioner: no vote


def seats(rows):
    """[{chamber, state, district, senate_class, holder, holder_id, party, how,
    term_end, special}] of every sitting member in legislators-current.json."""
    if not isinstance(rows, list) or not rows:
        raise Unreadable("legislators-current.json is empty or not a list")
    out = []
    for m in rows:
        t = (m.get("terms") or [{}])[-1]
        if t.get("type") not in ("sen", "rep"):
            continue
        nm = m.get("name") or {}
        district = t.get("district")
        out.append({"chamber": "senate" if t["type"] == "sen" else "house", "state": t.get("state"),
                    "district": None if t["type"] == "sen" else ("AL" if district in (0, None) else str(district)),
                    "senate_class": t.get("class"),
                    "holder": nm.get("official_full") or " ".join(x for x in (nm.get("first"), nm.get("last")) if x),
                    "holder_id": (m.get("id") or {}).get("bioguide"), "party": PARTY.get(t.get("party"), t.get("party")),
                    "how": t.get("how"), "term_end": t.get("end"), "special": t.get("end-type") == "special-election"})
    if sum(1 for x in out if x["chamber"] == "senate") < 90 or sum(1 for x in out if x["chamber"] == "house") < 400:
        raise Unreadable("only {0} members in legislators-current.json".format(len(out)))
    return out


def up_in(seat, cfg):
    """The year of the general election that fills this seat: polling day for
    an appointee's special election, else the even year before the term's
    3 January end."""
    end = seat.get("term_end") or ""
    if seat.get("special") and end:
        return int(end[:4])
    return int(end[:4]) - 1 if end[5:10] == "01-03" else None


# -- config --------------------------------------------------------------------------

def load_config(path=CONFIG):
    import yaml
    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def _iso(value):
    return value.isoformat() if hasattr(value, "isoformat") else (str(value) if value else None)


def config_rows(cfg, seen):
    """The general elections, last and next, as us_elections rows."""
    g = cfg["general"]
    out = []
    for which in ("last", "next", "then"):
        day = _iso(g.get(which))
        if not day:
            continue
        year = int(day[:4])
        out.append({"election_key": "general-" + day, "kind": "general", "congress": (year - 1789) // 2 + 2,
                    "state": None, "district": None, "senate_class": (g.get("senate_class") or {}).get(year),
                    "status": "scheduled", "poll_date": day, "note": g.get("note_" + which), "rule": g.get("rule"),
                    "statute": g.get("statute"), "source": g.get("source"), "url": g.get("url"),
                    "convenes": _iso((g.get("convenes") or {}).get(year)), "last_seen": seen})
    return out


# -- store ----------------------------------------------------------------------------

COLS = ("election_key", "kind", "congress", "state", "district", "senate_class", "session", "status", "poll_date",
        "poll_note", "vacancy_date", "reason", "predecessor", "predecessor_id", "successor", "successor_id",
        "sworn_date", "holder", "holder_id", "party", "how", "up_in", "convenes", "rule", "statute", "note", "source",
        "url", "last_seen")


def store_rows(conn, rows):
    for r in rows:
        conn.execute("INSERT OR REPLACE INTO us_elections ({0}) VALUES ({1})".format(", ".join(COLS), ", ".join("?" * len(COLS))),
                     tuple(r.get(c) for c in COLS))
    conn.commit()
    return len(rows)


def vacancy_rows(congress, vacancies, seen):
    return [dict(v, election_key="house-vacancy-{0}-{1}{2}-{3}".format(congress, v["state"], v["district"], v["vacancy_date"]),
                 kind="house-vacancy", congress=congress, source="Clerk of the House", url=VACANCIES_URL, last_seen=seen)
            for v in vacancies]


def seat_rows(members, cfg, seen):
    """A row per sitting member: kind 'senate-seat' (class, the year the seat
    is next elected) or 'house-seat' (every voting seat is up at each general
    election; a delegate's seat is marked as one)."""
    nxt = _iso(cfg["general"]["next"])
    out = []
    for s in members:
        if s["chamber"] == "house":
            out.append({"election_key": "house-seat-{0}-{1}".format(s["state"], s["district"]), "kind": "house-seat",
                        "state": s["state"], "district": s["district"], "status": "scheduled", "poll_date": nxt,
                        "holder": s["holder"], "holder_id": s["holder_id"], "party": s["party"], "how": s["how"],
                        "up_in": int(nxt[:4]), "note": "non-voting" if s["state"] in TERRITORIES else None,
                        "source": "congress-legislators", "url": LEGISLATORS_URL, "last_seen": seen})
            continue
        year = up_in(s, cfg)
        out.append({"election_key": "senate-seat-{0}-{1}".format(s["state"], s["senate_class"]), "kind": "senate-seat",
                    "state": s["state"], "senate_class": s["senate_class"], "status": "scheduled",
                    "poll_date": nxt if year == int(nxt[:4]) else None,
                    "holder": s["holder"], "holder_id": s["holder_id"], "party": s["party"], "how": s["how"],
                    "up_in": year, "note": "special election for the rest of the term" if s["special"] else None,
                    "source": "congress-legislators", "url": LEGISLATORS_URL, "last_seen": seen})
    return out


class Run:
    def __init__(self, conn, client, today, log=print):
        self.conn, self.client, self.today, self.log = conn, client, today, log
        self.seen = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat() \
            if today == datetime.date.today() else today.isoformat() + "T12:00:00+00:00"
        self.gaps = []

    def gap(self, text):
        self.gaps.append(text)

    def vacancies(self):
        from src.http import FetchError
        try:
            congress, rows = parse_vacancies(self.client.get_text(VACANCIES_URL, FEED, "vacancies"))
        except (FetchError, Unreadable) as exc:
            self.gap("the Clerk's vacancies page ({0}) unreadable: {1}; stored vacancies stand".format(
                VACANCIES_URL, str(exc)[:160]))
            return 0
        n = store_rows(self.conn, vacancy_rows(congress, rows, self.seen))
        self.log("us-elections: {0}th Congress: {1} vacanc{2} ({3} filled, {4} with a special election date, {5} not "
                 "yet called)".format(congress, n, "y" if n == 1 else "ies", sum(r["status"] == "filled" for r in rows),
                                      sum(r["status"] == "called" for r in rows), sum(r["status"] == "vacant" for r in rows)))
        return n

    def seats(self, cfg):
        from src.http import FetchError
        try:
            members = seats(json.loads(self.client.get_text(LEGISLATORS_URL, FEED, "legislators-current")))
        except (FetchError, Unreadable, ValueError) as exc:
            self.gap("congress-legislators ({0}) unreadable: {1}; stored seats stand".format(
                LEGISLATORS_URL, str(exc)[:160]))
            return 0
        rows = seat_rows(members, cfg, self.seen)
        # A complete read replaces the seats: a member who left is no longer one.
        self.conn.execute("DELETE FROM us_elections WHERE kind IN ('senate-seat', 'house-seat')")
        n = store_rows(self.conn, rows)
        nxt = int(str(_iso(cfg["general"]["next"]))[:4])
        sen = [r for r in rows if r["kind"] == "senate-seat"]
        self.log("us-elections: {0} House and {1} Senate seats held; {2} Senate seats up in {3}".format(
            len(rows) - len(sen), len(sen), sum(r["up_in"] == nxt for r in sen), nxt))
        return n

    def config(self, cfg):
        return store_rows(self.conn, config_rows(cfg, self.seen))


def make_client():
    from src import robots_guard
    from src.http import HttpClient
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    for host in ("clerk.house.gov", "unitedstates.github.io"):
        client.set_host_throttle(host, PACE_S)
    return robots_guard.guard(client, FEED)


def main(argv=None):
    from src import db, us_store
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--offline", action="store_true", help="config only: no request")
    args = ap.parse_args(argv)
    conn = us_store.ensure_schema(db.init_db(db.connect(args.db)))
    cfg = load_config()
    run = Run(conn, None if args.offline else make_client(), datetime.date.today())
    run.config(cfg)
    if not args.offline:
        run.vacancies()
        run.seats(cfg)
    if run.gaps:
        db.record_gaps(conn, FEED, run.gaps, edition=run.today.isoformat())
        for g in run.gaps:
            print("  [gap] {0}: {1}".format(FEED, g))
    print("  store: " + "; ".join("{0} {1}".format(n, k) for k, n in conn.execute(
        "SELECT kind, COUNT(*) FROM us_elections GROUP BY kind ORDER BY kind").fetchall()))
    conn.close()
    return 3 if run.gaps else 0


if __name__ == "__main__":
    sys.exit(main())
