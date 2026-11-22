#!/usr/bin/env python3
"""Canada's elections to come and just held -> ca_elections, ca_election_results
(28 October 2026, for the Canada Elections page, src/country_elections_page.py).

    python3 tools/ca_elections.py                # every source (the Canada weekly)
    python3 tools/ca_elections.py --db PATH      # another store
    python3 tools/ca_elections.py --offline      # config only: no request

Sources (robots.txt asked at run time through src/robots_guard; at least two
seconds between requests to a host, more where its Crawl-delay asks):

  * Elections Canada (www.elections.ca; robots.txt disallows only
    /pol/can/sof/efr/, never asked):
      - the news releases index (and, January to June, last year's archive):
        each "A federal seat is vacant in X" release, read once, gives the
        seat, the day the Chief Electoral Officer was notified, the window in
        which the by-election must be called and its earliest polling day;
        each "By-elections now under way" release of the last 120 days gives
        the polling day of a called by-election;
      - the elections index (content.aspx?section=ele): the by-elections
        under way or just held, by polling day and district number;
      - the Official Voting Results index, and each results page published
        after the 45th general election, read once: table 12 (every
        candidate's votes), as for the 45th general election itself (read
        once, for each seat's last result, which the page shows as the party
        defending a vacant seat).
    Results are Open Government Licence - Canada: the page credits "Contains
    information licensed under the Open Government Licence - Canada".
  * config/ca_elections.yaml (by hand): the federal and provincial fixed-date
    rules, with each statute, and any provincial by-election cheaply known.
    Each provincial date is looked for on its agency's page where robots.txt
    allows (Elections BC's disallows all crawling: never asked).

Nothing is inferred. A vacancy is "called" only when Elections Canada lists
its by-election, "held" once its polling day has passed; a fixed date is shown
"on or before" (a dissolution can bring it forward). parl.ca and lop.parl.ca
are never asked. Exit 3 when something was stored with gaps (the house
pattern), 1 on failure.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import html
import io
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

FEED = "ca-elections"
THROTTLE_S = 2.0
EC = "https://www.elections.ca"
NEWS = EC + "/content.aspx?section=med&dir=pre&document=index&lang=e"
NEWS_ARCHIVE = EC + "/content.aspx?section=med&dir=pre&document=releases{0}&lang=e"
ELE_INDEX = EC + "/content.aspx?section=ele&document=index&lang=e"
ELE_PAGE = EC + "/content.aspx?section=ele&dir={0}/{1}&document=index&lang=e"
OVR_INDEX = EC + "/content.aspx?section=res&dir=rep/off&document=index&lang=e"
GE45_HOME = EC + "/res/rep/off/ovrGE45/home.html"
GE45_CSV = EC + "/res/rep/off/ovrGE45/62/data_donnees/table_tableau12.csv"
GE45_DATE = "2025-04-28"
CONFIG = os.path.join(ROOT, "config", "ca_elections.yaml")
UNDERWAY_DAYS = 120
GE45_MIN_ROWS = 1000      # the full table holds about 1,950 candidates: fewer is a truncated download
OGL = "Contains information licensed under the Open Government Licence – Canada"

MONTHS = {m: i for i, m in enumerate(("january february march april may june july august september october "
                                      "november december").split(), 1)}
MOIS = {m: i for i, m in enumerate(("janvier février mars avril mai juin juillet août septembre octobre "
                                    "novembre décembre").split(), 1)}
PROVINCES = {"AB": "Alberta", "BC": "British Columbia", "MB": "Manitoba", "NB": "New Brunswick",
             "NL": "Newfoundland and Labrador", "NS": "Nova Scotia", "NT": "Northwest Territories",
             "NU": "Nunavut", "ON": "Ontario", "PE": "Prince Edward Island", "QC": "Quebec",
             "SK": "Saskatchewan", "YT": "Yukon"}

# Table 12 glues the party to the candidate ("Larry Brock ** Conservative/
# Conservateur"); the French label after the last slash names the English one
# to cut off the end (every label of the 45th general election and the 2026
# by-elections). An unknown label keeps the French one as the party.
PARTIES = {
    "Libéral": "Liberal", "Conservateur": "Conservative", "NPD-Nouveau Parti démocratique": "NDP-New Democratic Party",
    "Bloc Québécois": "Bloc Québécois", "Parti Vert": "Green Party", "Parti populaire - PPC": "People's Party - PPC",
    "Indépendant(e)": "Independent", "Aucune appartenance": "No Affiliation", "Marxiste-Léniniste": "Marxist-Leninist",
    "Parti de l'Héritage Chrétien": "Christian Heritage Party", "Parti Rhinocéros Party": "Parti Rhinocéros Party",
    "Communiste": "Communist", "Centriste": "Centrist", "Parti Avenir Canadien": "Canadian Future Party",
    "Libertarien": "Libertarian", "Parti Uni du Canada (UP)": "United Party of Canada (UP)",
    "Parti Protection Animaux": "Animal Protection Party", "Parti Marijuana": "Marijuana Party",
}


# -- text helpers -----------------------------------------------------------------

def plain(fragment):
    fragment = re.sub(r"(?s)<!--.*?-->", " ", fragment or "")
    fragment = re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", fragment)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def fold(name):
    """A riding's name for matching: accents, case and every dash ('--', '–',
    '—') folded, so 'North Vancouver–Capilano' = 'North Vancouver--Capilano'."""
    s = unicodedata.normalize("NFKD", name or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower().replace("’", "'")
    s = re.sub(r"\s*(?:-{1,2}|[‐-―])\s*", "-", s)
    return " ".join(s.split())


def display(name):
    """Elections Canada's CSV spelling 'Battle River--Crowfoot' as its pages print it."""
    return re.sub(r"\s*--\s*", "–", (name or "").strip())


def long_date(text):
    """'Monday, September 21, 2026' or 'September 21, 2026' -> '2026-09-21'; None otherwise."""
    m = re.search(r"([A-Za-z]+)\.? (\d{1,2}),? (\d{4})", text or "")
    if not m or m.group(1).lower() not in MONTHS:
        return None
    try:
        return datetime.date(int(m.group(3)), MONTHS[m.group(1).lower()], int(m.group(2))).isoformat()
    except ValueError:
        return None


def date_forms(iso):
    """The ways an agency's page may print a date, English and French."""
    d = datetime.date.fromisoformat(iso)
    month = d.strftime("%B")
    mois = [k for k, v in MOIS.items() if v == d.month][0]
    return [d.isoformat(), "{0} {1}, {2}".format(month, d.day, d.year), "{0} {1} {2}".format(d.day, month, d.year),
            "{0}. {1}, {2}".format(month[:3], d.day, d.year), "{0} {1}, {2}".format(month[:3], d.day, d.year),
            "{0} {1}{2}, {3}".format(month, d.day, {1: "st", 2: "nd", 3: "rd", 21: "st", 22: "nd", 23: "rd", 31: "st"}.get(d.day, "th"), d.year),
            "{0} {1} {2}".format(d.day, mois, d.year), "{0}er {1} {2}".format(d.day, mois, d.year)]


# -- Elections Canada: news releases ---------------------------------------------------

def parse_news_index(page, base=EC):
    """The releases index (or a year's archive) -> [{doc, date, title, url}], newest first."""
    out = []
    for m in re.finditer(r"<strong>\s*([^<]+?)\s*</strong>\s*<a[^>]*href=\"([^\"]*document=(\w+)&(?:amp;)?lang=e)\"[^>]*>(.*?)</a>",
                         page or "", re.S):
        when = long_date(plain(m.group(1)))
        if not when:
            continue
        href = html.unescape(m.group(2))
        out.append({"doc": m.group(3), "date": when, "title": plain(m.group(4)),
                    "url": href if href.startswith("http") else base + "/" + href.lstrip("/")})
    return out


def is_vacancy(title):
    return bool(re.search(r"\bseats? (?:is|are) vacant\b", title or "", re.I))


def is_underway(title):
    return bool(re.search(r"\bby-elections? (?:is |are )?now under ?way\b", title or "", re.I))


def _seats(segment):
    """'North Vancouver–Capilano (British Columbia) and Saint-Hyacinthe–Bagot–Acton (Quebec)'
    -> [('North Vancouver–Capilano', 'British Columbia'), ...]."""
    return [(n.strip(" ,").replace("—", "–"), p.strip()) for n, p in re.findall(r"(?:^|,|\band\b)\s*([^,()]+?)\s*\(([^)]+)\)", segment)]


def _numbers(page):
    """{fold(riding): district number} from the release's map links (…&d=35015…)."""
    out = {}
    for m in re.finditer(r"<a[^>]*href=\"[^\"]*[?&;]d=(\d{5})[^\"]*\"[^>]*>(.*?)</a>", page or "", re.S):
        out[fold(re.sub(r"\s*\([^)]*\)\s*$", "", plain(m.group(2))))] = m.group(1)
    return out


def parse_vacancy(page):
    """A "seat is vacant" release -> {seats: [{district, province, number}], vacancy_date,
    call_from, call_by, earliest_poll}; None when the text is not the usual one."""
    text = plain(page)
    seg = re.search(r"that the seats? for (.+?) (?:is|are) vacant", text)
    notified = re.search(r"On (?:[A-Za-z]+, )?([A-Za-z]+ \d{1,2}, \d{4}), the Chief Electoral Officer", text)
    if not seg or not notified:
        return None
    # "between October 2, 2026, and March 20, 2027"; older releases drop the
    # first year when it is the second's ("between January 20 and July 8, 2026")
    window = re.search(r"must be announced between ([A-Za-z]+ \d{1,2})(, \d{4})?,? and ([A-Za-z]+ \d{1,2}, \d{4})", text)
    earliest = re.search(r"can be held is (?:[A-Za-z]+, )?([A-Za-z]+ \d{1,2}, \d{4})", text)
    nums = _numbers(page)
    seats = [{"district": n, "province": p, "number": nums.get(fold(n))} for n, p in _seats(seg.group(1))]
    if not seats:
        return None
    return {"seats": seats, "vacancy_date": long_date(notified.group(1)),
            "call_from": _window_start(window) if window else None,
            "call_by": long_date(window.group(3)) if window else None,
            "earliest_poll": long_date(earliest.group(1)) if earliest else None}


def _window_start(m):
    end = long_date(m.group(3))
    if m.group(2) or not end:
        return long_date(m.group(1) + (m.group(2) or ""))
    start = long_date("{0}, {1}".format(m.group(1), end[:4]))
    return start if start and start <= end else long_date("{0}, {1}".format(m.group(1), int(end[:4]) - 1))


def parse_underway(page):
    """A "by-elections now under way" release -> {poll_date, seats: [{district, province}]}; None otherwise."""
    text = plain(page)
    # "in the electoral districts of A (Ontario) and B (Quebec) to fill ...",
    # or, from 1 November 2026, "in the ridings (electoral districts) of
    # A (Ontario) , ... and F (Saskatchewan) . Elections Canada will ...".
    m = re.search(r"by-elections? will be held on (?:[A-Za-z]+, )?([A-Za-z]+ \d{1,2}, \d{4}),? in the "
                  r"(?:electoral districts?|ridings? \(electoral districts?\)) of (.+?\))\s*(?:to fill|\.)",
                  text, re.I)
    if not m:
        return None
    return {"poll_date": long_date(m.group(1)),
            "seats": [{"district": n, "province": p} for n, p in _seats(m.group(2))]}


def parse_ele_index(page):
    """The elections index -> [{poll_date, number, district, province, url}]: each
    by-election it lists under its "<date> by-elections in:" heading. Commented-out
    notices (an old cancelled by-election) are ignored."""
    page = re.sub(r"(?s)<!--.*?-->", " ", page or "")
    heads = [(m.start(), long_date(m.group(1))) for m in
             re.finditer(r"([A-Z][a-z]+ \d{1,2}, \d{4}),? by-elections? in", plain_keep_pos(page))]
    out = []
    for m in re.finditer(r"<a[^>]*href=\"[^\"]*section=ele&(?:amp;)?dir=(\d{4})/(\d{5})&[^\"]*\"[^>]*>(.*?)</a>\s*(\([A-Z]{2}\))?",
                         page, re.S):
        when = None
        for pos, d in heads:
            if pos < m.start():
                when = d
        label = plain(m.group(3)) + " " + (m.group(4) or "")
        prov = re.search(r"\(([A-Z]{2})\)\s*$", label)
        out.append({"poll_date": when, "number": m.group(2), "district": re.sub(r"\s*\([A-Z]{2}\)\s*$", "", label).strip(),
                    "province": PROVINCES.get(prov.group(1)) if prov else None, "url": ELE_PAGE.format(m.group(1), m.group(2))})
    return [r for r in out if r["poll_date"]]


def plain_keep_pos(page):
    """The page with tags blanked to spaces of the same length, so a match's
    position in it is its position in the markup."""
    return re.sub(r"<[^>]+>", lambda m: " " * len(m.group(0)), page)


# -- Elections Canada: official results --------------------------------------------------

def parse_ovr_index(page):
    """The Official Voting Results index -> every results home page's URL, as listed."""
    out = []
    for m in re.finditer(r"href=\"(?:https?://www\.elections\.ca)?(/res/rep/off/ovr_?[\w]+/home\.html)\"", page or ""):
        url = EC + m.group(1)
        if url not in out:
            out.append(url)
    return out


def parse_ovr_home(page):
    """A results home page -> (polling day, table 12 CSV URL relative to it, by-election?) or None."""
    text = plain(page)
    m = re.search(r"Official Voting Results ([A-Z][a-z]+ \d{1,2}, \d{4}),? (By-elections?|General Election)", text, re.I)
    folder = re.search(r"href=\"(\d+)/table12E\.html\"", page or "")
    if not m or not folder:
        return None
    return long_date(m.group(1)), "{0}/data_donnees/table_tableau12.csv".format(folder.group(1)), m.group(2).lower().startswith("by")


def split_candidate(field):
    """'Larry Brock ** Conservative/Conservateur' -> ('Larry Brock', 'Conservative', True)."""
    before, _, fr = (field or "").rpartition("/")
    if not before:
        before, fr = field or "", ""
    en = PARTIES.get(fr.strip())
    if en and before.endswith(en):
        name, party = before[:-len(en)], en
    else:
        name, party = before, fr.strip() or None
    incumbent = "**" in name
    return " ".join(name.replace("**", " ").split()), party, incumbent


def parse_results_csv(text, election, poll_date, url, seen):
    """Table 12 -> ca_election_results rows; the most votes in a district is elected."""
    rows = []
    reader = csv.reader(io.StringIO((text or "").lstrip("﻿")))
    for r in reader:
        if len(r) < 9 or r[0].startswith("Province") or not re.fullmatch(r"\d{5}", r[2].strip()):
            continue
        name, party, inc = split_candidate(r[3])
        try:
            votes = int(r[6])
        except ValueError:
            votes = None
        try:
            share = float(r[7])
        except ValueError:
            share = None
        maj = re.sub(r"[^\d]", "", r[8] or "")
        rows.append({"election": election, "poll_date": poll_date, "district_number": r[2].strip(),
                     "district": display(r[1].split("/")[0]), "province": r[0].split("/")[0].strip(),
                     "candidate": name, "party": party, "votes": votes, "share": share,
                     "majority": int(maj) if maj else None, "elected": 0, "incumbent": 1 if inc else 0,
                     "url": url, "last_seen": seen})
    best = {}
    for row in rows:
        b = best.get(row["district_number"])
        if row["votes"] is not None and (b is None or row["votes"] > b["votes"]):
            best[row["district_number"]] = row
    for row in best.values():
        row["elected"] = 1
    return rows


# -- config -------------------------------------------------------------------------

def load_config(path=CONFIG):
    import yaml
    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def _iso(value):
    return value.isoformat() if isinstance(value, datetime.date) else (str(value) if value else None)


def found_on(page, iso):
    text = plain(page).lower()
    return next((f for f in date_forms(iso) if f.lower() in text), None)


def config_rows(cfg, seen, pages=None, read_on=None):
    """ca_elections rows for the fixed-date general elections and the hand-kept
    provincial by-elections. pages: {check url: page text, or an Exception}."""
    pages = pages or {}
    out = []

    def agency(entry, iso):
        """(confirmed?, what the agency's page said)."""
        url = entry.get("check")
        if not url:
            return False, entry.get("why") or "no agency page to check"
        got = pages.get(url)
        if got is None:
            return False, "{0}'s page not checked this run".format(entry.get("agency"))
        if isinstance(got, Exception):
            return False, "{0}'s page did not answer ({1})".format(entry.get("agency"), str(got)[:80])
        hit = found_on(got, iso)
        if hit:
            return True, "confirmed on {0}'s page ('{1}'), read {2}".format(entry.get("agency"), hit, read_on or seen[:10])
        return False, "not printed on {0}'s page (read {1})".format(entry.get("agency"), read_on or seen[:10])

    def verified(entry, iso):
        """Statute read (config statute_url, 28 October 2026) and/or the date on the
        agency's page; "check by hand" only where neither could be read."""
        ok, said = agency(entry, iso)
        if entry.get("statute_url"):
            return ("rule read in the statute; " + said) if ok else "rule read in the statute; date worked out from it"
        if ok:
            return said
        return "check by hand: statute not readable ({0}); {1}".format(entry.get("statute_note") or "no source", said)

    fed = cfg.get("federal") or {}
    if fed.get("next"):
        nxt = _iso(fed["next"])
        out.append({"election_key": "fed-ge", "kind": "fed-ge", "jurisdiction": "ca", "district_number": None,
                    "district": fed.get("name") or "Canada", "province": None, "status": "scheduled", "poll_date": nxt,
                    "date_rule": "on or before", "last_date": _iso(fed.get("last")), "vacancy_date": None, "call_from": None,
                    "call_by": None, "earliest_poll": None, "statute": fed.get("statute"), "verified": verified(fed, nxt), "shift": fed.get("shift"),
                    "source": fed.get("agency"), "url": fed.get("check"), "last_seen": seen})
    for p in cfg.get("provinces") or []:
        nxt = _iso(p.get("next"))
        if not nxt:
            continue
        out.append({"election_key": "prov-ge-" + p["code"], "kind": "prov-ge", "jurisdiction": p["code"], "district_number": None,
                    "district": p["name"], "province": p["name"], "status": "scheduled", "poll_date": nxt, "date_rule": "on or before",
                    "last_date": _iso(p.get("last")), "vacancy_date": None, "call_from": None, "call_by": None, "earliest_poll": None,
                    "statute": p.get("statute"), "verified": verified(p, nxt), "shift": p.get("shift"), "source": p.get("agency"), "url": p.get("check"),
                    "last_seen": seen})
    names = {p["code"]: p for p in cfg.get("provinces") or []}
    for b in cfg.get("by_elections") or []:
        d = _iso(b.get("date"))
        prov = names.get(b.get("code"), {})
        out.append({"election_key": "prov-by-{0}-{1}-{2}".format(b.get("code"), fold(b.get("district")).replace(" ", "-"), d or "tbc"),
                    "kind": "prov-by", "jurisdiction": b.get("code"), "district_number": None, "district": b.get("district"),
                    "province": prov.get("name"), "status": "called" if d else "vacant", "poll_date": d, "date_rule": None,
                    "last_date": None, "vacancy_date": None, "call_from": None, "call_by": None, "earliest_poll": None,
                    "statute": None, "verified": "the agency's notice (by hand)", "shift": None, "source": prov.get("agency"), "url": b.get("url"),
                    "last_seen": seen})
    return out


# -- federal by-elections ------------------------------------------------------------

def district_lookup(conn):
    """{fold(name): number} from the stored results (the 45th general election and since)."""
    out = {}
    for num, name in conn.execute("SELECT DISTINCT district_number, district FROM ca_election_results"):
        out[fold(name)] = num
    return out


def number_for(name, lookup, given=None):
    """A release's riding -> district number: the release's own map link, the
    stored name, else the one stored name it begins ('Brantford–Brant South' ->
    'Brantford–Brant South–Six Nations'). None when not exactly one."""
    if given:
        return given
    k = fold(name)
    if k in lookup:
        return lookup[k]
    hits = {n for s, n in lookup.items() if s.startswith(k + "-") or s.startswith(k + " ")}
    return hits.pop() if len(hits) == 1 else None


def merge_byelections(vacancies, called, results, today, seen):
    """Vacancies (from releases), called by-elections (elections index and
    under-way releases) and held results -> ca_elections rows for federal
    seats. A vacancy is matched to the first by-election in its seat polled
    after it; a called by-election with no known vacancy gets a row of its own."""
    t = today.isoformat()
    rows, used = [], set()
    by_seat = {}
    for c in called:
        if c.get("number") and c.get("poll_date"):
            by_seat.setdefault(c["number"], {})[c["poll_date"]] = c
    held = {}
    for r in results:
        if r.get("poll_date"):
            held.setdefault(r["district_number"], set()).add(r["poll_date"])
    for v in vacancies:
        num = v.get("number")
        polls = sorted(d for d in by_seat.get(num, {}) if not v["vacancy_date"] or d > v["vacancy_date"])
        done = sorted(d for d in held.get(num, ()) if v["vacancy_date"] and d > v["vacancy_date"])
        poll = polls[0] if polls else (done[0] if done else None)
        status = "vacant" if not poll else ("called" if poll >= t else "held")
        c = by_seat.get(num, {}).get(poll) if poll else None
        if c:
            used.add((num, poll))
        rows.append({"election_key": "fed-by-{0}-{1}".format(num or fold(v["district"]).replace(" ", "-"), v["vacancy_date"]),
                     "kind": "fed-by", "jurisdiction": "ca", "district_number": num, "district": v["district"],
                     "province": v.get("province"), "status": status, "poll_date": poll, "date_rule": None, "last_date": None,
                     "vacancy_date": v["vacancy_date"], "call_from": v.get("call_from"), "call_by": v.get("call_by"),
                     "earliest_poll": v.get("earliest_poll"), "statute": "Canada Elections Act, s. 57", "shift": None,
                     "verified": "Elections Canada news release" + ("; polling day from its elections index" if c else ""),
                     "source": "Elections Canada", "url": v.get("url"), "last_seen": seen})
    for num, polls in by_seat.items():
        for poll, c in polls.items():
            if (num, poll) in used:
                continue
            rows.append({"election_key": "fed-by-{0}-p{1}".format(num, poll), "kind": "fed-by", "jurisdiction": "ca",
                         "district_number": num, "district": c["district"], "province": c.get("province"),
                         "status": "called" if poll >= t else "held", "poll_date": poll, "date_rule": None, "last_date": None,
                         "vacancy_date": None, "call_from": None, "call_by": None, "earliest_poll": None,
                         "statute": "Canada Elections Act, s. 57", "shift": None, "verified": "Elections Canada elections index",
                         "source": "Elections Canada", "url": c.get("url"), "last_seen": seen})
    return rows


COLS = ("election_key", "kind", "jurisdiction", "district_number", "district", "province", "status", "poll_date",
        "date_rule", "last_date", "vacancy_date", "call_from", "call_by", "earliest_poll", "statute", "shift", "verified",
        "source", "url", "last_seen")
RCOLS = ("election", "poll_date", "district_number", "district", "province", "candidate", "party", "votes", "share",
         "majority", "elected", "incumbent", "url", "last_seen")


def store_rows(conn, rows):
    conn.executemany("INSERT OR REPLACE INTO ca_elections ({0}) VALUES ({1})".format(
        ", ".join(COLS), ", ".join(":" + c for c in COLS)), rows)


def store_results(conn, rows):
    conn.executemany("INSERT OR REPLACE INTO ca_election_results ({0}) VALUES ({1})".format(
        ", ".join(RCOLS), ", ".join(":" + c for c in RCOLS)), rows)


# -- the run ---------------------------------------------------------------------------

class Run:
    def __init__(self, conn, client, today, log=print):
        self.conn, self.client, self.today, self.log = conn, client, today, log
        self.seen = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
        self.gaps = []
        self.pages = 0

    def gap(self, detail):
        self.gaps.append(detail)
        self.log("  [gap] {0}".format(detail))

    def get(self, url, slug):
        from src.http import FetchError
        try:
            self.pages += 1
            return self.client.get_text(url, FEED, slug)
        except FetchError as exc:
            self.gap("{0}: {1}".format(url, str(exc)[:160]))
            return None

    # results first: the vacancies' district numbers and defending parties come from them
    def results(self):
        have = {u for (u,) in self.conn.execute("SELECT DISTINCT url FROM ca_election_results")}
        if GE45_HOME not in have:
            text = self.get(GE45_CSV, "ec-ge45-table12")
            if text:
                rows = parse_results_csv(text, "ge45", GE45_DATE, GE45_HOME, self.seen)
                if len(rows) < GE45_MIN_ROWS:
                    self.gap("the 45th general election's table 12 held {0} rows; not stored".format(len(rows)))
                else:
                    with self.conn:
                        store_results(self.conn, rows)
                    self.log("ca_election_results: the 45th general election, {0} candidates in {1} districts".format(
                        len(rows), len({r["district_number"] for r in rows})))
        index = self.get(OVR_INDEX, "ec-ovr-index")
        if not index:
            return
        for home in parse_ovr_index(index):
            if home in have or "ovrGE" in home:
                continue
            m = re.search(r"/ovr_(\d{4})", home)
            if not m or int(m.group(1)) < 2025:
                continue
            page = self.get(home, "ec-" + home.split("/")[-2])
            got = parse_ovr_home(page) if page else None
            if not got:
                if page:
                    self.gap("{0}: no polling day or table 12 link on the results page".format(home))
                continue
            poll, rel, by = got
            if not by or poll <= GE45_DATE:
                continue
            text = self.get(home.rsplit("/", 1)[0] + "/" + rel, "ec-" + home.split("/")[-2] + "-table12")
            if not text:
                continue
            rows = parse_results_csv(text, "by-" + poll, poll, home, self.seen)
            if not rows:
                self.gap("{0}: table 12 read but no candidate rows".format(home))
                continue
            with self.conn:
                store_results(self.conn, rows)
            self.log("ca_election_results: by-elections of {0}, {1} candidates in {2} districts".format(
                poll, len(rows), len({r["district_number"] for r in rows})))

    def byelections(self):
        lookup = district_lookup(self.conn)
        ele = self.get(ELE_INDEX, "ec-ele-index")
        current = parse_ele_index(ele) if ele else []
        for c in current:                       # its riding names, as Elections Canada spells them now
            lookup.setdefault(fold(c["district"]), c["number"])
        listed = []
        index = self.get(NEWS, "ec-news-index")
        if index is None:
            return
        listed += parse_news_index(index)
        if self.today.month <= 6:
            old = self.get(NEWS_ARCHIVE.format(self.today.year - 1), "ec-news-{0}".format(self.today.year - 1))
            listed += parse_news_index(old or "")
        vacancies = []
        # every vacancy already read stays (its release is never re-read); new releases are read once
        for (num, district, prov, vd, cf, cb, ep, url) in self.conn.execute(
                "SELECT district_number, district, province, vacancy_date, call_from, call_by, earliest_poll, url "
                "FROM ca_elections WHERE kind = 'fed-by' AND vacancy_date IS NOT NULL"):
            vacancies.append({"number": num, "district": district, "province": prov, "vacancy_date": vd, "call_from": cf,
                              "call_by": cb, "earliest_poll": ep, "url": url})
        read = {v["url"] for v in vacancies}
        called = []
        cutoff = (self.today - datetime.timedelta(days=UNDERWAY_DAYS)).isoformat()
        for item in listed:
            if is_vacancy(item["title"]):
                if item["url"] in read:
                    continue
                page = self.get(item["url"], "ec-release-" + item["doc"])
                got = parse_vacancy(page) if page else None
                if page and not got:
                    self.gap("{0}: a vacancy release in an unexpected form; not read".format(item["url"]))
                if not got:
                    continue
                for s in got["seats"]:
                    num = number_for(s["district"], lookup, s["number"])
                    if not num:
                        self.gap("{0}: no district number for '{1}'".format(item["url"], s["district"]))
                    vacancies.append({"number": num, "district": s["district"], "province": s["province"],
                                      "vacancy_date": got["vacancy_date"], "call_from": got["call_from"], "call_by": got["call_by"],
                                      "earliest_poll": got["earliest_poll"], "url": item["url"]})
            elif is_underway(item["title"]) and item["date"] >= cutoff:
                page = self.get(item["url"], "ec-release-" + item["doc"])
                got = parse_underway(page) if page else None
                if page and not got:
                    self.gap("{0}: a by-election release in an unexpected form; not read".format(item["url"]))
                for s in (got or {}).get("seats", []):
                    called.append({"poll_date": got["poll_date"], "number": number_for(s["district"], lookup),
                                   "district": s["district"], "province": s["province"], "url": item["url"]})
        # the index's own page for a by-election is the better link than its release
        idx = {(c["number"], c["poll_date"]) for c in current}
        called = [c for c in called if (c["number"], c["poll_date"]) not in idx] + current
        results = [{"district_number": n, "poll_date": d} for n, d in self.conn.execute(
            "SELECT DISTINCT district_number, poll_date FROM ca_election_results WHERE election LIKE 'by-%'")]
        rows = merge_byelections(vacancies, called, results, self.today, self.seen)
        with self.conn:
            store_rows(self.conn, rows)
        self.log("ca_elections: {0} federal by-election rows ({1} vacant, {2} called, {3} held)".format(
            len(rows), sum(r["status"] == "vacant" for r in rows), sum(r["status"] == "called" for r in rows),
            sum(r["status"] == "held" for r in rows)))

    def config(self, cfg, offline=False):
        pages = {}
        entries = [cfg.get("federal") or {}] + list(cfg.get("provinces") or [])
        if not offline:
            from src.http import FetchError
            for p in entries:
                url = p.get("check")
                if not url or url in pages:
                    continue
                try:
                    self.pages += 1
                    pages[url] = self.client.get_text(url, FEED, "agency-" + (p.get("code") or "ca"))
                except FetchError as exc:
                    pages[url] = exc
                    self.gap("{0} ({1}): {2}".format(p.get("agency"), url, str(exc)[:120]))
        rows = config_rows(cfg, self.seen, pages)
        with self.conn:
            self.conn.execute("DELETE FROM ca_elections WHERE kind IN ('fed-ge', 'prov-ge', 'prov-by')")
            store_rows(self.conn, rows)
        self.log("ca_elections: {0} general elections and {1} provincial by-elections from config/ca_elections.yaml; "
                 "{2} dates confirmed on the agency's page".format(
                     sum(r["kind"] != "prov-by" for r in rows), sum(r["kind"] == "prov-by" for r in rows),
                     sum(1 for r in rows if "confirmed on" in (r["verified"] or ""))))


def main(argv=None):
    from src import ca_store, db
    from src.http import HttpClient
    from src.robots_guard import guard
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--offline", action="store_true", help="config/ca_elections.yaml only, no request")
    ap.add_argument("--config", default=CONFIG)
    args = ap.parse_args(argv)
    conn = ca_store.ensure_schema(db.init_db(db.connect(args.db)))
    client = guard(HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"), throttle=THROTTLE_S), FEED)
    today = datetime.date.today()
    run = Run(conn, client, today)
    try:
        cfg = load_config(args.config)
    except Exception as exc:                                # noqa: BLE001
        print("ca-elections: config/ca_elections.yaml unreadable: {0}".format(exc))
        return 1
    if not args.offline:
        run.results()
        run.byelections()
    run.config(cfg, offline=args.offline)
    if run.gaps:
        db.record_gaps(conn, FEED, run.gaps, edition=today.isoformat())
    print("ca-elections: {0} page(s) asked, {1} gap(s).".format(run.pages, len(run.gaps)))
    conn.close()
    return 3 if run.gaps else 0


if __name__ == "__main__":
    sys.exit(main())
