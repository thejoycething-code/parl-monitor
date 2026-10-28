#!/usr/bin/env python3
"""Canada: every federal riding's election results -> ca_seat_results (the
Canada edition's Constituencies page, 28 October 2026; src/ca_constituencies.py).

    python3 tools/pull_ca_seat_results.py              # full pull if the table is empty, else
                                                       # only when Elections Canada lists a new by-election
    python3 tools/pull_ca_seat_results.py --full       # read everything again
    python3 tools/pull_ca_seat_results.py --if-empty   # the deploy: only if the table is empty

Elections Canada's official results only (Open Government Licence - Canada):

  * each general election's "Table 12" (every candidate, by district) and
    "Table 11" (electors, valid ballots) from its Official Voting Results:
    2025 on the 2023 Representation Order (343 districts), 2021, 2019 and
    2015 on the 2013 order (338);
  * the "Transposition of the Vote from the 44th General Election to the 2023
    Representation Orders" (open.canada.ca): the 2021 result on today's
    lines, stored as '2021 notional', one row per party;
  * every by-election since 2016, found on the Official Voting Results index
    (the heading over each link gives its date).

LINKING, by district number and never by name across orders. A 2025 row,
a notional row and a by-election held since 28 April 2025 carry the 2023
number itself (link 'code'). A result on the 2013 order counts as history
for the 2023 district of the same name in the same province (link 'same
name'), as the UK's pages carry a seat's record by its name: the name may
be today's, its French form, or the one it had at the 2025 election (17
were renamed after it: York Centre is now North York). An older riding whose
name matches no district, or more than one, is reported and left out, never
guessed. Results before 2015 are not here (their files are in another
format); see docs/canada-constituencies.md.

Names in the files spell dashes "--" and give some districts as
"English/French"; the candidate cell carries the party ("Paul Connors
Liberal/Libéral") and "**" for the sitting member. Rows are replaced
whole on each pull, so a re-run corrects without duplicating.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import html
import io
import json
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import GuardedClient  # noqa: E402

FEED = "ca-seat-results"
SOURCE = "elections-canada"
OVR = "https://www.elections.ca/res/rep/off/{0}/{1}/data_donnees/table_tableau{2}.csv"
INDEX = "https://www.elections.ca/content.aspx?section=res&dir=rep/off&document=index&lang=e"
HOME = "https://www.elections.ca/res/rep/off/{0}/home.html"
TRANSPOSITION = ("https://open.canada.ca/data/dataset/08c4ffbc-c513-41a4-b741-d35b41b50c22/resource/"
                 "463aa010-d9c1-470e-b6e3-d18a1c7a6a4a/download/transposition_343_fed_vote_count.csv")
# (label, polling day, folder, event number, representation order)
GENERALS = (("2025", "2025-04-28", "ovrGE45", 62, 2023), ("2021", "2021-09-20", "ovr2021app", 53, 2013),
            ("2019", "2019-10-21", "ovr2019app", 51, 2013), ("2015", "2015-10-19", "ovr2015app", 41, 2013))
NOTIONAL = ("2021 notional", "2021-09-20")
NEW_ORDER_FROM = "2025-04-28"          # the first polling day on the 2023 Representation Order
# The event number under each by-election folder (its home page says it; kept
# here so a known one costs no request).
BYE_NUMBERS = {"ovr_2016": 43, "ovr_2017b": 44, "ovr_2017c": 45, "ovr_2017d": 46, "ovr_2018": 47,
               "ovr_2018b": 48, "ovr_2019": 49, "ovr_2019b": 50, "ovr_2020": 52, "ovr_2022": 54,
               "ovr_2023": 55, "ovr_2023b": 56, "ovr_2024": 57, "ovr_2024b": 58, "ovr_2024c": 59,
               "ovr_2024d": 60, "ovr_2025": 63, "ovr_2026": 64}
MONTHS = ("January February March April May June July August September October November December").split()

# A party as the files print it in English (the candidate cell's suffix before
# "/<French>") -> the name the pages use (the House roster's: ca_members.party).
PARTY_EN = {
    "Liberal": "Liberal", "Conservative": "Conservative", "NDP-New Democratic Party": "NDP",
    "Bloc Québécois": "Bloc Québécois", "Green Party": "Green Party", "People's Party - PPC": "People's Party",
    "People's Party": "People's Party", "Independent": "Independent", "No Affiliation": "No affiliation",
    "Parti Rhinocéros Party": "Rhinoceros", "Rhinoceros": "Rhinoceros", "Animal Protection Party": "Animal Protection",
    "Communist": "Communist", "Libertarian": "Libertarian", "Canadian Future Party": "Canadian Future",
    "Marxist-Leninist": "Marxist-Leninist", "Centrist": "Centrist", "Christian Heritage Party": "Christian Heritage",
    "CHP Canada": "Christian Heritage", "United Party of Canada (UP)": "United Party", "Marijuana Party": "Marijuana",
    "Free Party Canada": "Free Party", "Pour l'Indépendance du Québec": "Pour l'Indépendance du Québec", "VCP": "Veterans Coalition",
    "Parti Patriote": "Parti Patriote", "CFF - Canada's Fourth Front": "Canada's Fourth Front",
    "National Citizens Alliance": "National Citizens Alliance", "Nationalist": "Nationalist", "Maverick Party": "Maverick",
    "Strength in Democracy": "Strength in Democracy", "PC Party": "Progressive Canadian", "Progressive Canadian": "Progressive Canadian",
    "Animal Alliance/Environment Voters": "Animal Alliance", "Pirate Party": "Pirate Party", "Canada Party": "Canada Party",
    "Democratic Advancement": "Democratic Advancement", "Seniors Party": "Seniors Party", "The Bridge": "The Bridge",
    "ATN": "Alliance of the North", "Alliance of the North": "Alliance of the North", "Canadian Action": "Canadian Action",
    "Stop Climate Change": "Stop Climate Change", "Radical Marijuana": "Marijuana", "Christian Heritage": "Christian Heritage",
    "Veterans Coalition": "Veterans Coalition", "Canada's Fourth Front": "Canada's Fourth Front",
    # the 2015 and 2019 files' short forms
    "CAP": "Canadian Action", "ML": "Marxist-Leninist", "Pirate": "Pirate Party", "UPC": "United Party",
    "United Party": "United Party", "National Advancement": "National Advancement", "PACT": "PACT", "CFP": "CFP",
    "Forces et Démocratie - Allier les forces de nos régions": "Strength in Democracy",
}
_SUFFIXES = sorted(PARTY_EN, key=len, reverse=True)


def fold(name):
    """A riding's name as the files and the shapefile both spell it:
    'Halifax West--Bedford' = 'Halifax West—Bedford'; 'Nunavut/Nunavut' = 'Nunavut'."""
    s = (name or "").split("/")[0].replace("--", " ").replace("’", "'")
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch)).casefold()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


def seat_name(name):
    return (name or "").split("/")[0].replace("--", "—").strip()


def _int(v):
    d = re.sub(r"[^\d]", "", v or "")
    return int(d) if d else None


def _float(v):
    try:
        return float((v or "").strip())
    except ValueError:
        return None


def split_candidate(cell, unknown=None):
    """'Sylvie Bérubé ** Bloc Québécois/Bloc Québécois' -> ('Sylvie Bérubé', 'Bloc Québécois', True)."""
    cell = " ".join((cell or "").split())
    for en in _SUFFIXES:            # the longest English label followed by its French one
        at = cell.find(" " + en + "/")
        if at > 0:
            base = cell[:at]
            return " ".join(base.replace("**", " ").split()), PARTY_EN[en], "**" in base
    left = cell.rsplit("/", 1)[0].strip() if "/" in cell else cell
    fr = cell.rsplit("/", 1)[-1].strip() if "/" in cell else ""
    words = left.split()
    k = max(1, len(fr.split()))
    if unknown is not None:
        unknown.add(" ".join(words[-k:]) + "/" + fr)
    base = " ".join(words[:-k])
    return " ".join(base.replace("**", " ").split()), " ".join(words[-k:]), "**" in base


def _rows(text):
    rdr = csv.reader(io.StringIO(text.lstrip("﻿")))
    head = next(rdr, None) or []
    return head, [r for r in rdr if r and len(r) >= len(head) - 1]


def parse_table12(text, unknown=None):
    """{district number: [{seat, candidate, party, incumbent, votes, share, majority}, ...]} by votes."""
    _head, rows = _rows(text)
    out = {}
    for r in rows:
        if len(r) < 9 or not r[2].strip().isdigit():
            continue
        name, party, inc = split_candidate(r[3], unknown)
        out.setdefault(r[2].strip(), []).append({
            "seat": seat_name(r[1]), "candidate": name, "party": party, "incumbent": 1 if inc else 0,
            "votes": _int(r[6]), "share": _float(r[7]), "majority": _int(r[8])})
    for rows_ in out.values():
        rows_.sort(key=lambda x: -(x["votes"] or 0))
    return out


def parse_table11(text):
    """{district number: (electors, valid ballots)}."""
    head, rows = _rows(text)
    col = {h.split("/")[0].strip(): i for i, h in enumerate(head)}
    el, valid = col.get("Electors"), col.get("Valid Ballots")
    out = {}
    for r in rows:
        if len(r) > 2 and r[2].strip().isdigit():
            out[r[2].strip()] = (_int(r[el]) if el is not None else None, _int(r[valid]) if valid is not None else None)
    return out


def notional_party(header):
    en = header.split("/")[0].strip()
    for key, name in (("Liberal Party", "Liberal"), ("Conservative Party", "Conservative"),
                      ("New Democratic Party", "NDP"), ("Bloc", "Bloc Québécois"), ("Green Party", "Green Party"),
                      ("People's Party", "People's Party"), ("Independent", "Independent"),
                      ("No Affiliation", "No affiliation"), ("Rhinoc", "Rhinoceros")):
        if key in en or key in header:
            return name
    return re.sub(r"\s+(Party\s+)?of Canada$", "", en).strip() or en


def parse_transposition(text):
    """{2023 number: {seat, rows: [{party, votes}], electorate, turnout}} from the vote-count file."""
    head, rows = _rows(text)
    skip = {"PROV_ID", "PROV_NAME", "FED_NUM", "FED_FR", "FED_EN", "Rejected_Ballots", "Transposed_Votes",
            "Registered_Electors", "Estimated_Turnout"}
    idx = {h: i for i, h in enumerate(head)}
    out = {}
    for r in rows:
        code = r[idx["FED_NUM"]].strip()
        parties = []
        for h, i in idx.items():
            if h in skip or i >= len(r):
                continue
            v = _int(r[i]) if r[i] not in ("NA", "") else None
            if v:
                parties.append({"party": notional_party(h), "votes": v})
        parties.sort(key=lambda x: -x["votes"])
        valid = sum(p["votes"] for p in parties)
        out[code] = {"seat": r[idx["FED_EN"]].strip(), "rows": parties, "turnout": valid or None,
                     "electorate": _int(r[idx["Registered_Electors"]]) if "Registered_Electors" in idx else None}
    return out


def parse_index(page):
    """[(folder, polling day ISO)] of every by-election on the Official Voting
    Results index: each link under the heading that dates it."""
    out = []
    for m in re.finditer(r'href="[^"]*?/res/rep/off/(ovr_\d{4}\w?)/home\.html"', page):
        heads = re.findall(r"<h\d[^>]*>(.*?)</h\d>", page[max(0, m.start() - 3000):m.start()], re.S)
        title = re.sub(r"<[^>]+>", "", html.unescape(heads[-1])).strip() if heads else ""
        d = re.search(r"(%s) (\d{1,2}), (\d{4})" % "|".join(MONTHS), title)
        if d and m.group(1) not in [f for f, _ in out]:
            out.append((m.group(1), "{0}-{1:02d}-{2:02d}".format(d.group(3), MONTHS.index(d.group(1)) + 1, int(d.group(2)))))
    return out


def event_number(page):
    m = re.search(r'href="(\d+)/', page or "")
    return int(m.group(1)) if m else None


def bye_label(day):
    return "{0} {1} by-election".format(MONTHS[int(day[5:7]) - 1][:3], day[:4])


# -- linking -------------------------------------------------------------------

def current_names(ge2025, geo=None):
    """{2023 number: {folded names}}: the 2025 file's name, and today's English
    and French names from the boundary file where it is there."""
    out = {code: {fold(rows[0]["seat"])} for code, rows in ge2025.items()}
    for f in geo or []:
        p = f.get("properties") or {}
        if p.get("cd"):
            out.setdefault(p["cd"], set()).update(x for x in (fold(p.get("n")), fold(p.get("nf"))) if x)
    return out


def same_name_index(names):
    """{(province prefix, folded name): 2023 number}, a name two districts share left out."""
    seen = {}
    for code, folded in names.items():
        for n in folded:
            seen.setdefault((code[:2], n), set()).add(code)
    return {k: next(iter(v)) for k, v in seen.items() if len(v) == 1}


def build(ge, t11, notional, byes, names):
    """Rows for ca_seat_results. ge: {label: {number: [rows]}}; t11: {label: {number: (electors, valid)}};
    notional: parse_transposition's; byes: [(label, day, url, {number: [rows]})]. Returns (rows, unlinked)."""
    index = same_name_index(names)
    out, unlinked = [], []
    meta = {g[0]: g for g in GENERALS}

    def emit(current, label, day, code, rows, link, url, electorate=None, turnout=None):
        valid = turnout or sum(r["votes"] or 0 for r in rows) or None
        for pos, r in enumerate(rows, 1):
            out.append({"current": current, "election": label, "poll_date": day, "seat": r.get("seat"),
                        "seat_code": code, "candidate": r.get("candidate") or r["party"], "party": r["party"],
                        "votes": r["votes"], "share": r.get("share") if r.get("share") is not None else (
                            round(100.0 * r["votes"] / valid, 1) if valid and r["votes"] is not None else None),
                        "position": pos, "elected": 1 if pos == 1 else 0, "incumbent": r.get("incumbent", 0),
                        "electorate": electorate, "turnout": valid,
                        "majority": (r.get("majority") if r.get("majority") is not None else
                                     (rows[0]["votes"] - rows[1]["votes"] if len(rows) > 1 else None)) if pos == 1 else None,
                        "link": link, "source": SOURCE, "url": url})

    def target(code, rows, day):
        if day >= NEW_ORDER_FROM:
            return (code, "code") if code in names else (None, None)
        hits = {index.get((code[:2], fold(r["seat"]))) for r in rows[:1]}
        hits.discard(None)
        return (hits.pop(), "same name") if len(hits) == 1 else (None, None)

    for label, by in ge.items():
        _l, day, folder, num, _order = meta[label]
        url = OVR.format(folder, num, 12)
        for code, rows in by.items():
            current, link = target(code, rows, day)
            if not current:
                unlinked.append("{0}: {1} ({2})".format(label, rows[0]["seat"], code))
                continue
            el, valid = t11.get(label, {}).get(code, (None, None))
            emit(current, label, day, code, rows, link, url, el, valid)
    for code, n in (notional or {}).items():
        if code in names:
            emit(code, NOTIONAL[0], NOTIONAL[1], code, [dict(r, seat=n["seat"]) for r in n["rows"]],
                 "transposition", TRANSPOSITION, n["electorate"], n["turnout"])
    for label, day, url, by in byes:
        for code, rows in by.items():
            current, link = target(code, rows, day)
            if not current:
                unlinked.append("{0}: {1} ({2})".format(label, rows[0]["seat"], code))
                continue
            emit(current, label, day, code, rows, link, url)
    add_changes(out)
    return out, unlinked


def add_changes(rows):
    """change: points on the same party at the riding's previous general
    election on the same order (the 2021 notional result counts as the one
    before 2025 and before a by-election on the 2023 lines)."""
    by = {}
    for r in rows:
        by.setdefault(r["current"], {}).setdefault(r["election"], []).append(r)
    for elections in by.values():
        def order(label):
            return 2023 if (elections[label][0]["poll_date"] or "") >= NEW_ORDER_FROM or label == NOTIONAL[0] else 2013
        generals = sorted((lab for lab in elections if "by-election" not in lab),
                          key=lambda lab: elections[lab][0]["poll_date"] or "")
        for label, group in elections.items():
            if label == NOTIONAL[0]:
                continue
            day = group[0]["poll_date"] or ""
            prev = [g for g in generals if g != label and (elections[g][0]["poll_date"] or "") < day
                    and order(g) == order(label) and not (g == "2021" and order(label) == 2023)]
            if not prev:
                continue
            share = {}
            for r in elections[prev[-1]]:
                share[r["party"]] = share.get(r["party"], 0) + (r["share"] or 0)
            for r in group:
                if r["party"] in share and r["share"] is not None and r["party"] not in ("Independent", "No affiliation"):
                    r["change"] = round(r["share"] - share[r["party"]], 1)


COLS = ("current", "election", "poll_date", "seat", "seat_code", "candidate", "party", "votes", "share", "change",
        "position", "elected", "incumbent", "electorate", "turnout", "majority", "link", "source", "url", "rev",
        "last_seen")


def store(conn, rows, today):
    """Replace every official row; rows of any other source are left alone."""
    conn.execute("DELETE FROM ca_seat_results WHERE source = ?", (SOURCE,))
    conn.executemany("INSERT OR REPLACE INTO ca_seat_results ({0}) VALUES ({1})".format(", ".join(COLS), ", ".join("?" * len(COLS))),
                     [tuple(dict(r, last_seen=today).get(c) for c in COLS) for r in rows])
    conn.commit()


# -- the run ---------------------------------------------------------------------

def _geo():
    try:
        with open(os.path.join(ROOT, "data", "geo", "ca-fed.geojson"), encoding="utf-8") as handle:
            return json.load(handle)["features"]
    except (OSError, ValueError, KeyError):
        return []


def by_elections(client, log=print):
    """[(folder, day, url, text)] for every by-election on the index."""
    out = []
    page = client.get_text(INDEX, FEED, "index", archive=False)
    for folder, day in parse_index(page):
        num = BYE_NUMBERS.get(folder)
        if num is None:
            num = event_number(client.get_text(HOME.format(folder), FEED, folder + "-home", archive=False))
        if num is None:
            log("  [gap] {0}: no event number on its home page".format(folder))
            continue
        url = OVR.format(folder, num, 12)
        out.append((folder, day, url))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--full", action="store_true", help="read everything again")
    ap.add_argument("--if-empty", action="store_true", help="do nothing if the table has rows (the deploy)")
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    held = {u for (u,) in conn.execute("SELECT DISTINCT url FROM ca_seat_results WHERE source = ?", (SOURCE,))}
    # the newest polling day held: a by-election listed after it is new (one whose
    # riding links to no 2023 district leaves no row, so its URL alone cannot say)
    newest = conn.execute("SELECT MAX(poll_date) FROM ca_seat_results WHERE source = ?", (SOURCE,)).fetchone()[0] or ""
    if held and args.if_empty:
        print("ca_seat_results: already filled; nothing to do")
        return 0
    client = GuardedClient(HttpClient(raw_dir=args.raw_dir, throttle=2.5), FEED)
    gaps = []
    try:
        listed = by_elections(client)
    except FetchError as exc:
        listed = []
        gaps.append("by-election index: {0}".format(exc))
    if held and not args.full:
        new = [x for x in listed if x[1] > newest]
        if not new:
            print("ca_seat_results: {0} by-elections listed, none new; nothing to do".format(len(listed)))
            for g in gaps:
                db.record_gap(conn, FEED, g)
                print("[gap] " + g)
            return 3 if gaps else 0
        print("ca_seat_results: new by-election(s) {0}; reading everything again".format(", ".join(x[0] for x in new)))
    unknown = set()
    ge, t11 = {}, {}
    for label, _day, folder, num, _order in GENERALS:
        try:
            ge[label] = parse_table12(client.get_text(OVR.format(folder, num, 12), FEED, folder + "-t12", archive=False), unknown)
            t11[label] = parse_table11(client.get_text(OVR.format(folder, num, 11), FEED, folder + "-t11", archive=False))
        except FetchError as exc:
            gaps.append("{0} general election: {1}".format(label, exc))
    if "2025" not in ge:
        for g in gaps:
            db.record_gap(conn, FEED, g)
            print("[gap] " + g)
        print("ca_seat_results: no 2025 results read; the store is left as it was")
        return 1
    try:
        notional = parse_transposition(client.get_text(TRANSPOSITION, FEED, "transposition", archive=False))
    except FetchError as exc:
        notional = {}
        gaps.append("2021 transposition: {0}".format(exc))
    byes = []
    for folder, day, url in listed:
        try:
            byes.append((bye_label(day), day, url, parse_table12(client.get_text(url, FEED, folder + "-t12", archive=False), unknown)))
        except FetchError as exc:
            gaps.append("{0} by-election: {1}".format(folder, exc))
    names = current_names(ge["2025"], _geo())
    rows, unlinked = build(ge, t11, notional, byes, names)
    store(conn, rows, datetime.date.today().isoformat())
    seats = {r["current"] for r in rows}
    print("ca_seat_results: {0} rows for {1} ridings; {2} general elections, {3} by-elections, notional {4}".format(
        len(rows), len(seats), len(ge), len(byes), "yes" if notional else "no"))
    for label in [g[0] for g in GENERALS] + [NOTIONAL[0]]:
        n = len({r["current"] for r in rows if r["election"] == label})
        print("  {0}: {1} ridings".format(label, n))
    if unlinked:
        print("  {0} older results name no 2023 riding (left out, not guessed):".format(len(unlinked)))
        for u in unlinked:
            print("    " + u)
    for u in sorted(unknown):
        print("  party label not in PARTY_EN (split by word count): " + u)
    for g in gaps:
        db.record_gap(conn, FEED, g)
        print("[gap] " + g)
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
