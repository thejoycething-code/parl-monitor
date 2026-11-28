"""Germany's results by Wahlkreis, from the Bundeswahlleiterin's open data:
parse, aggregate and store (29 October 2026, the Germany Constituencies page
and its Wahlkreis pages, src/de_constituencies.py).

    tools/pull_de_seat_results.py reads the files; src/de_constituencies.py
    draws the pages. This module is the part between them, offline and
    tested on fixtures (tests/test_de_constituencies.py).

THREE FILES, read once per election:

  btw_kerg.zip      "Endgültige Ergebnisse nach Wahlkreisen aller
                    Bundestagswahlen" (2 MB): a CSV per election since 1949,
                    first and second votes per party per Wahlkreis, on the
                    Wahlkreise of that election. Before 2017 in the wide
                    layout (a column per party and vote), cp1252; 2017 and
                    2021 in the long one (kerg2: a row per party and vote);
                    2021 is the file with the February 2024 repeat vote in
                    parts of Berlin (btw2021-w_kerg2.csv), the final result.
  csv/kerg2.csv     2025 (the final result of 14 March 2025), long layout,
                    with the 2021 result recalculated by the Bundeswahlleiterin
                    onto the 2025 Wahlkreise (VorpAnzahl) and the column
                    "Gewählt": the party whose candidate took the Wahlkreis,
                    or "–".
  gewaehlte_02.xml  the 630 members elected in 2025 (final): who won each of
                    the 276 Wahlkreise that elected someone, and the Wahlkreis
                    each list member also stood in.

THE 2023 REFORM (Bundeswahlgesetz of 8 June 2023, upheld on this point by the
Federal Constitutional Court, 30 July 2024, 2 BvF 1/23): since 2025 a
Wahlkreis's most-voted candidate takes the seat only if the party's second
votes in the Land cover it (Zweitstimmendeckung). In 2025 23 of the 299 did
not, and those Wahlkreise have no directly elected member. So a 2025 row
says who won the first vote AND whether the seat was taken. Before 2025 the
first-vote winner always sat.

  de_seat_areas    one row per election and Wahlkreis: the number and name
                   of the day, the Land, the electorate, turnout, valid
                   votes, the first-vote winner's party, whether the seat
                   was taken (2025) and, for 2025, the elected member's
                   name (the file's own; the other years' names come from
                   de_mdb_terms when the pages are drawn)
  de_seat_results  one row per election, Wahlkreis and party (or
                   independent): first and second votes and shares; for 2025
                   also the 2021 figures recalculated onto 2025's lines
  de_seat_list     2025's list members, by the Wahlkreis they also stood in
  de_seat_events   one row per election read

Only names, parties and votes are kept: never the birth year, birthplace,
residence, postcode, occupation or sex the members file carries.
Datenlizenz Deutschland - Namensnennung - 2.0; credited on the pages.
"""

from __future__ import annotations

import csv
import functools
import io
import re
import unicodedata
import xml.etree.ElementTree as ET
import zipfile

FEED = "de-seat-results"
HOST = "www.bundeswahlleiterin.de"
BASE = "https://www.bundeswahlleiterin.de"
# The files (29 October 2026). The dam/jcr paths are the site's own links on
# bundestagswahlen/2021/ergebnisse.html and 2025/ergebnisse/opendata.html.
KERG_ZIP = BASE + "/dam/jcr/ce2d2b6a-f211-4355-8eea-355c98cd4e47/btw_kerg.zip"
KERG2_2025 = BASE + "/bundestagswahlen/2025/ergebnisse/opendata/btw25/csv/kerg2.csv"
ELECTED_2025 = BASE + "/bundestagswahlen/2025/ergebnisse/opendata/btw25/daten/gewaehlte_02.xml"
CREDIT = "Die Bundeswahlleiterin, Wiesbaden (Datenlizenz Deutschland – Namensnennung – 2.0)"
LATEST = 2025
# The general elections, the Wahlperiode each began, and the file in the zip.
ELECTIONS = {1949: 1, 1953: 2, 1957: 3, 1961: 4, 1965: 5, 1969: 6, 1972: 7, 1976: 8, 1980: 9, 1983: 10, 1987: 11,
             1990: 12, 1994: 13, 1998: 14, 2002: 15, 2005: 16, 2009: 17, 2013: 18, 2017: 19, 2021: 20, 2025: 21}
ZIP_FILE = {y: "btw{0}_kerg.csv".format(y) for y in ELECTIONS if y < 2017}
ZIP_FILE.update({2017: "btw2017_kerg2.csv", 2021: "btw2021-w_kerg2.csv"})
YEARS = tuple(sorted(ELECTIONS, reverse=True))
LAND = {1: "SH", 2: "HH", 3: "NI", 4: "HB", 5: "NW", 6: "HE", 7: "RP", 8: "BW", 9: "BY", 10: "SL", 11: "BE",
        12: "BB", 13: "MV", 14: "SN", 15: "ST", 16: "TH"}
SYSTEM = {"wahlberechtigte": "eligible", "wähler": "voters", "wählende": "voters", "ungültige": "invalid",
          "ungültige stimmen": "invalid", "gültige": "valid", "gültige stimmen": "valid"}


class Unreadable(ValueError):
    pass


def _int(v):
    v = (v or "").strip().replace(".", "") if isinstance(v, str) else v
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def decode(raw):
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252")


@functools.lru_cache(maxsize=None)
def fold(name):
    """A Wahlkreis name for matching across elections: no case, accents, dashes or spaces."""
    name = unicodedata.normalize("NFD", (name or "").lower().replace("ß", "ss"))
    name = "".join(c for c in name if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "", name)


ROMAN = re.compile(r"^(?:I|II|III|IV|V|VI|VII|VIII|IX|X)$")


def tidy(name):
    """'FLENSBURG – SCHLESWIG' (the 1976-1987 files) -> 'Flensburg – Schleswig'; mixed case kept."""
    name = " ".join((name or "").replace('"', "").split())
    if not name or name != name.upper():
        return name
    def word(w):
        return w if ROMAN.match(w) else "-".join(p[:1] + p[1:].lower() for p in w.split("-"))
    return " ".join(word(w) for w in name.split(" "))


def _land(v):
    v = (v or "").strip().upper()
    if v.isdigit():
        n = int(v)
        return LAND.get(n - 900 if n > 900 else n, "")
    return v


def wide(text):
    """{wkr: area} from a kerg file in the wide layout (1949-2013): a column per
    party and vote; the Vorperiode columns (2005-2013) are skipped."""
    rows = list(csv.reader(io.StringIO(text), delimiter=";"))
    h = next((i for i, r in enumerate(rows[:12]) if r and r[0].strip().lower() in ("nr", "nr.", "wahlkreis")), None)
    if h is None:
        raise Unreadable("no header row")
    width = max(len(r) for r in rows[h:h + 3])
    labels, kinds, periods = rows[h] + [""] * width, rows[h + 1] + [""] * width, [""] * width
    if any(c.strip() in ("Endgültig", "Vorperiode") for c in rows[h + 2]):
        periods = rows[h + 2] + [""] * width
    cols, label, kind = [], "", ""
    for i in range(3, width):
        if labels[i].strip():
            label, kind = labels[i].strip(), ""
        if kinds[i].strip():
            kind = kinds[i].strip()
        cols.append((i, label, "2" if kind.startswith("Zweit") else "1", periods[i].strip()))
    out = {}
    for r in rows[h + 1:]:
        if not r or not r[0].strip().isdigit() or int(r[0]) >= 900 or len(r) < 4 or not r[1].strip():
            continue
        area = {"wkr": int(r[0]), "name": tidy(r[1]), "land": _land(r[2]), "parties": {}, "covered": None}
        for i, lab, vote, period in cols:
            if period == "Vorperiode" or i >= len(r) or not lab:
                continue
            n = _int(r[i])
            if n is None:
                continue
            key = SYSTEM.get(lab.lower())
            if key in ("eligible", "voters"):
                area.setdefault(key, n)
            elif key:
                area[key + vote] = n
            else:
                area["parties"].setdefault(lab, {})["v" + vote] = n
        out[area["wkr"]] = area
    return out


def long(text):
    """{wkr: area} from a kerg2 file (2017-2025): a row per group and vote;
    'prev' holds the 2021 result recalculated onto the day's Wahlkreise
    (VorpAnzahl), 'gewaehlt' the 2025 file's winner column."""
    lines = text.splitlines()
    h = next((i for i, l in enumerate(lines[:20]) if l.startswith("Wahlart;")), None)
    if h is None:
        raise Unreadable("no header row")
    out = {}
    for row in csv.DictReader(io.StringIO("\n".join(lines[h:])), delimiter=";"):
        if row.get("Gebietsart") != "Wahlkreis":
            continue
        wkr = _int(row.get("Gebietsnummer"))
        if wkr is None:
            continue
        area = out.setdefault(wkr, {"wkr": wkr, "name": tidy(row.get("Gebietsname")), "land": _land(row.get("UegGebietsnummer")),
                                    "parties": {}, "covered": None})
        won = (row.get("Gewählt") or "").strip()
        if won:
            area["covered"] = 0 if won in ("–", "-") else 1
            area["gewaehlt"] = None if won in ("–", "-") else won
        vote = (row.get("Stimme") or "").strip()
        n, p = _int(row.get("Anzahl")), _int(row.get("VorpAnzahl"))
        name = (row.get("Gruppenname") or "").strip()
        if row.get("Gruppenart") == "System-Gruppe":
            key = SYSTEM.get(name.lower())
            if key in ("eligible", "voters"):
                area[key], area["prev_" + key] = n, p
            elif key:
                area[key + vote], area["prev_" + key + vote] = n, p
            continue
        if vote not in ("1", "2"):
            continue
        g = area["parties"].setdefault(name, {})
        if row.get("Gruppenart") != "Partei":
            g["ind"] = 1
        if n is not None:
            g["v" + vote] = n
        if p is not None:
            g["p" + vote] = p
    return out


def read_zip(raw):
    """{year: {wkr: area}} for 1949-2021 from btw_kerg.zip (bytes)."""
    out = {}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names = set(z.namelist())
        for year, fname in ZIP_FILE.items():
            if fname not in names:
                raise Unreadable("{0} is not in the zip".format(fname))
            text = decode(z.read(fname))
            out[year] = long(text) if "kerg2" in fname else wide(text)
    return out


def _person(p):
    bits = [p.get("Titel"), p.get("Rufname") or p.get("Vorname"), p.get("Namensbestandteile"), p.get("Name")]
    return " ".join(" ".join(b.split()) for b in bits if b and b.strip())


def elected(raw):
    """{'direct': {wkr: name}, 'list': [{wkr, name, land, place}]} from gewaehlte_02.xml:
    only the name, the Wahlkreis and the list place are read."""
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as exc:
        raise Unreadable("the members file is not XML: {0}".format(exc))
    direct, lists = {}, []
    for k in root.iter("Kandidat"):
        p, w = k.find("Personendaten"), k.find("Wahldaten")
        if p is None or w is None:
            continue
        name = _person(p.attrib)
        d = w.find("Direkt")
        if d is not None and w.get("Gewaehlt") == "E":
            direct[_int(d.get("Gebietsnummer"))] = name
            continue
        li = w.find("Liste")
        link = next((v for v in w.findall("Verknuepfung") if v.get("Gebietsart") == "WAHLKREIS"), None)
        if li is not None and link is not None:
            lists.append({"wkr": _int(link.get("Gebietsnummer")), "name": name, "land": _land(li.get("Gebietsnummer")),
                          "party": (li.get("Gruppenname") or "").strip(), "place": _int(li.get("Listenplatz"))})
    return {"direct": direct, "list": lists}


# -- rows ------------------------------------------------------------------------------

def _pct(n, d):
    return round(100.0 * n / d, 2) if n is not None and d else None


# Spellings that are the files' own artefacts, not a party's label of the day:
# the 1976-1987 files space single letters ('C D U') and spell umlauts out.
ARTEFACT = {"GRUENE": "GRÜNE", "UEBRIGE": "Übrige", "OE D P": "ÖDP"}
KEEP_PCT = 0.5          # a group is stored with 0.5% of a vote at least; the rest is the pages' "others"


def label(name):
    from src import de_parties
    name = de_parties._unspace(name)
    return ARTEFACT.get(name, name)


def rows_for(year, areas, members=None):
    """(area rows, result rows, list rows) for one election."""
    members = members or {"direct": {}, "list": []}
    a_rows, r_rows = [], []
    for wkr in sorted(areas):
        a = areas[wkr]
        merged = {}
        for name, g in a["parties"].items():
            got = merged.setdefault(label(name), {})
            for k, v in g.items():
                got[k] = (got.get(k) or 0) + v if k != "ind" else v
        a = dict(a, parties=merged)
        v1 = a.get("valid1") or sum(g.get("v1") or 0 for g in a["parties"].values())
        v2 = a.get("valid2") or sum(g.get("v2") or 0 for g in a["parties"].values())
        if year == 1949:                      # one vote, counted for the Wahlkreis and the Land list alike
            v2 = None
        ranked = sorted(((g.get("v1") or 0, name) for name, g in a["parties"].items()), reverse=True)
        winner = ranked[0][1] if ranked and ranked[0][0] else None
        margin = ranked[0][0] - ranked[1][0] if len(ranked) > 1 and ranked[0][0] else None
        covered = a.get("covered")
        if covered is None:
            covered = 1 if winner else None    # before 2025 the first-vote winner always sat
        pos = {name: i + 1 for i, (n, name) in enumerate(ranked) if n}
        for name, g in a["parties"].items():
            row = {"year": year, "wkr": wkr, "party": name, "independent": g.get("ind", 0),
                   "erst": g.get("v1"), "erst_pct": _pct(g.get("v1"), v1),
                   "zweit": g.get("v2") if year != 1949 else None, "zweit_pct": _pct(g.get("v2"), v2) if year != 1949 else None,
                   "erst_prev": g.get("p1"), "erst_prev_pct": _pct(g.get("p1"), a.get("prev_valid1")),
                   "zweit_prev": g.get("p2"), "zweit_prev_pct": _pct(g.get("p2"), a.get("prev_valid2")),
                   "position": pos.get(name)}
            if name == winner or max(row[k] or 0 for k in ("erst_pct", "zweit_pct", "erst_prev_pct", "zweit_prev_pct")) >= KEEP_PCT:
                r_rows.append(row)
        a_rows.append({"year": year, "wkr": wkr, "name": a["name"], "land": a["land"], "eligible": a.get("eligible"),
                       "voters": a.get("voters"), "valid_erst": v1, "valid_zweit": v2,
                       "turnout": _pct(a.get("voters"), a.get("eligible")), "winner_party": winner,
                       "margin": margin, "margin_pct": _pct(margin, v1), "covered": covered,
                       "elected": members["direct"].get(wkr) if year == LATEST else None})
    l_rows = [dict(x, year=year) for x in members["list"] if x["wkr"]] if year == LATEST else []
    return a_rows, r_rows, l_rows


def store(conn, year, a_rows, r_rows, l_rows, source, stamp):
    """Replace the election's rows whole and stamp the read."""
    for t in ("de_seat_areas", "de_seat_results", "de_seat_list"):
        conn.execute("DELETE FROM {0} WHERE year = ?".format(t), (year,))
    conn.executemany(
        "INSERT INTO de_seat_areas (year, wkr, name, land, eligible, voters, valid_erst, valid_zweit, turnout, winner_party, "
        "margin, margin_pct, covered, elected, last_seen) VALUES (:year, :wkr, :name, :land, :eligible, :voters, :valid_erst, "
        ":valid_zweit, :turnout, :winner_party, :margin, :margin_pct, :covered, :elected, '{0}')".format(stamp), a_rows)
    conn.executemany(
        "INSERT INTO de_seat_results (year, wkr, party, independent, erst, erst_pct, zweit, zweit_pct, erst_prev, erst_prev_pct, "
        "zweit_prev, zweit_prev_pct, position, last_seen) VALUES (:year, :wkr, :party, :independent, :erst, :erst_pct, :zweit, "
        ":zweit_pct, :erst_prev, :erst_prev_pct, :zweit_prev, :zweit_prev_pct, :position, '{0}')".format(stamp), r_rows)
    conn.executemany(
        "INSERT OR REPLACE INTO de_seat_list (year, wkr, name, party, land, place, last_seen) VALUES "
        "(:year, :wkr, :name, :party, :land, :place, '{0}')".format(stamp), l_rows)
    conn.execute(
        "INSERT INTO de_seat_events (year, read_at, source, wahlkreise, seated, first_seen, last_seen) VALUES (?, ?, ?, ?, ?, ?, ?) "
        "ON CONFLICT(year) DO UPDATE SET read_at = excluded.read_at, source = excluded.source, wahlkreise = excluded.wahlkreise, "
        "seated = excluded.seated, last_seen = excluded.last_seen",
        (year, stamp, source, len(a_rows), sum(1 for a in a_rows if a["covered"] == 1), stamp, stamp))


def due(conn, year):
    """A past election is read once: due while it has no read stamped."""
    try:
        row = conn.execute("SELECT read_at FROM de_seat_events WHERE year = ?", (year,)).fetchone()
    except Exception:                                       # noqa: BLE001 - table absent
        return True
    return not (row and row[0])


def checked(conn, stamp):
    """Re-stamp every election read, so Data health sees the step ran."""
    conn.execute("UPDATE de_seat_events SET last_seen = ? WHERE read_at IS NOT NULL", (stamp,))
