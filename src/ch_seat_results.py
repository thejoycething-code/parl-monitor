"""Switzerland's federal election results by canton, from the Federal
Statistical Office's (BFS) open-data files: parse, aggregate and store (29
October 2026, the Switzerland Constituencies page and its canton pages,
src/ch_constituencies.py).

    tools/pull_ch_seat_results.py reads the files; src/ch_constituencies.py
    draws the pages. This module is the part between them, offline and
    tested on fixtures (tests/test_ch_constituencies.py).

THE CANTON IS THE CONSTITUENCY. The Nationalrat's 200 seats are shared out
among the 26 cantons by population (Federal Constitution art. 149; every
canton has at least one), and each canton elects its members by list
proportional representation (Hagenbach-Bischoff, with list alliances); the
six cantons with one seat (UR, OW, NW, GL, AR, AI) elect by plurality. So a
canton's record is seats and vote share per party at each election, and the
members it elected. The Ständerat's 46 seats (two a canton, one for each
former half-canton: OW, NW, BS, BL, AR, AI) are elected under cantonal law:
by majority in most cantons, often over two rounds, by PR in Jura and
Neuchâtel, and at the Landsgemeinde in Appenzell Innerrhoden (in April, by
show of hands: no vote count).

FIVE FILES, all on dam-api.bfs.admin.ch (opendata.swiss's BFS datasets),
named by their BFS asset number:

  28845369  "Nationalratswahlen: Zeitreihen zu Listen, Kandidierenden,
            Parteistärken, Mandaten ..." (CSV, 170 KB): per canton and party,
            1991-2023: party strength (vote share, %) and members elected
  28845350  "Nationalratswahlen 2023: Kandidierende, erhaltene Stimmen und
            Status" (CSV, 103 MB: every candidate in every commune): the
            canton rows of the 200 ELECTED only are kept
  28845370  "Ständeratswahlen 2023 (1. Wahlgang): Kandidierende ..." (JSON)
  30010704  "Ständeratswahlen 2023 (2. Wahlgang): Kandidierende ..." (JSON)
  28845355  "Nationalratswahlen: Abkürzungen, Parteibezeichnungen ..." (JSON):
            the party names the Ständerat files' party ids refer to

into:

  ch_seat_parties  one row per year, canton and party (canton 'CH': the
                   country): share, seats, lists, candidates (1991-2023)
  ch_seat_results  one row per year, council, round, canton and candidate:
                   the Nationalrat's elected members (2023) and every
                   Ständerat candidate (2023, both rounds)
  ch_seat_events   one row per file read: when, the file's own timestamp, rows

Only the name, party, list, votes and outcome are kept: never the birth
date, sex, profession, place of residence or incumbency the candidate file
also carries. The BFS's terms (opendata.swiss "terms_by"): open use, the
source must be named; the pages name it.

WHEN. Every file holds a past election: each is read once, and re-read only
when a stored row is missing (a refused read). The 2027 election (24 October
2027) will be new BFS assets: add them to FILES when the BFS publishes them.
The 2019 candidate and Ständerat files are under "terms_by_ask" (commercial
use needs permission) and are not read; 2019 is on the pages through the
time series (seats and shares).
"""

from __future__ import annotations

import csv
import io
import json

FEED = "ch-seat-results"
HOST = "dam-api.bfs.admin.ch"
BASE = "https://dam-api.bfs.admin.ch/hub/api/dam/assets/{0}/{1}"
# kind -> (asset, 'appendix' (CSV) or 'master' (JSON), year)
FILES = {
    "nr-parties": ("28845369", "appendix", None),
    "nr-elected-2023": ("28845350", "appendix", 2023),
    "sr-2023-1": ("28845370", "master", 2023),
    "sr-2023-2": ("30010704", "master", 2023),
    "party-names": ("28845355", "master", 2023),
}
CANTONS = ("ZH", "BE", "LU", "UR", "SZ", "OW", "NW", "GL", "ZG", "FR", "SO", "BS", "BL", "SH", "AR", "AI",
           "SG", "GR", "AG", "TG", "TI", "VD", "VS", "NE", "GE", "JU")
CREDIT = ("Federal Statistical Office (BFS), Nationalrat and Ständerat election statistics, via opendata.swiss "
          "(open use, source to be named)")


class Unreadable(ValueError):
    pass


def url(kind):
    asset, part, _year = FILES[kind]
    return BASE.format(asset, part)


def canton(num):
    """'ZH' from the BFS canton number (1-26), '' otherwise."""
    try:
        n = int(num)
    except (TypeError, ValueError):
        return ""
    return CANTONS[n - 1] if 1 <= n <= len(CANTONS) else ""


def _text(raw):
    return raw.decode("utf-8-sig") if isinstance(raw, bytes) else raw


def _num(text, kind=float):
    text = (text or "").strip() if isinstance(text, str) else text
    if text in ("", None):
        return None
    try:
        return kind(text)
    except (TypeError, ValueError):
        return kind(float(text)) if kind is int else None


def _rows(raw):
    reader = csv.DictReader(io.StringIO(_text(raw)), delimiter=";")
    if not reader.fieldnames or len(reader.fieldnames) < 5:
        raise Unreadable("not the BFS's semicolon CSV")
    return reader


def name(first, last):
    """'Alfred Heer' from "'Alfred 'Fredi''" and 'Heer': the BFS quotes a
    nickname inside the first name; the official first name is kept."""
    first = (first or "").strip().strip("'")
    if "'" in first:
        first = first.split("'")[0].strip()
    return " ".join((first + " " + (last or "")).split())


def party_rows(raw, stamp=""):
    """[row] for ch_seat_parties from the time series (28845369)."""
    out = []
    for r in _rows(raw):
        level = r.get("ebene_resultat")
        cd = "CH" if level == "Schweiz" else canton(r.get("kanton_nummer")) if level == "Kanton" else ""
        year = _num(r.get("wahl_jahr"), int)
        if not cd or not year or not (r.get("partei_id") or "").strip():
            continue
        share = _num(r.get("partei_staerke"))
        out.append({"year": year, "canton": cd, "party_id": int(r["partei_id"]),
                    "party": (r.get("partei_bezeichnung_de") or "").strip(),
                    "share": round(share, 2) if share is not None else None,
                    "seats": _num(r.get("anzahl_gewaehlte"), int) or 0,
                    "lists": _num(r.get("anzahl_listen"), int), "candidates": _num(r.get("anzahl_kandidierende"), int),
                    "largest": 1 if (r.get("flag_staerkste_partei") or "").strip() == "1" else 0, "last_seen": stamp})
    if not out:
        raise Unreadable("no canton or country row in the time series")
    return out


def nr_elected(raw, stamp=""):
    """[row] for ch_seat_results: the Nationalrat members elected, from the
    canton rows of the candidate file (28845350). The file is read line by
    line as bytes and only a canton row is decoded (the 941,000 commune rows
    never are: 270 MB of memory at most on the Mini, the download included,
    where decoding the whole file took 660 MB); only the columns named here
    are ever looked at."""
    data = raw if isinstance(raw, bytes) else raw.encode("utf-8")
    lines = iter(io.BytesIO(data))
    head = next(lines, b"").decode("utf-8-sig").strip().split(";")
    if "flag_gewaehlt" not in head or "ebene_resultat" not in head:
        raise Unreadable("not the BFS's candidate CSV")
    at = {k: i for i, k in enumerate(head)}
    out = []
    for line in lines:
        if b";Kanton;" not in line[:16]:
            continue
        cells = next(csv.reader([line.decode("utf-8").rstrip("\r\n")], delimiter=";"))
        if len(cells) < len(head):
            continue
        get = lambda k: cells[at[k]].strip()  # noqa: E731
        if get("ebene_resultat") != "Kanton" or get("flag_gewaehlt") != "1":
            continue
        out.append({"year": _num(get("wahl_jahr"), int), "council": "NR", "round": 1, "canton": canton(get("kanton_nummer")),
                    "name": name(get("vorname"), get("name")), "last_name": get("name"),
                    "party_id": _num(get("kandidat_partei_id"), int), "party": get("partei_bezeichnung_de"),
                    "list_name": get("liste_bezeichnung"), "votes": _num(get("stimmen_kandidat"), int), "elected": 1,
                    "last_seen": stamp})
    if not out:
        raise Unreadable("no elected member in the candidate file")
    return out


def party_names(raw):
    """{party_id: short German name} from the BFS's abbreviations file (28845355)."""
    data = json.loads(_text(raw))
    out = {}
    for p in data.get("parteien") or []:
        short = next((x.get("text") for x in p.get("partei_bezeichnung_kurz") or [] if x.get("langKey") == "de"), "")
        if p.get("partei_id") is not None and short:
            out[int(p["partei_id"])] = short.strip()
    return out


def sr_round(raw, names, stamp=""):
    """([row] for ch_seat_results, generated) from a Ständerat round's JSON
    (every candidate, the votes, elected or not). A tacit election (stille
    Wahl) and Appenzell Innerrhoden's Landsgemeinde carry no vote count."""
    data = json.loads(_text(raw))
    rnd = int(data.get("wahlgang") or 0)
    year = int(data.get("wahl_jahr") or 0)
    if rnd not in (1, 2) or not year or "kandidierende" not in data:
        raise Unreadable("not a BFS Ständerat round")
    tacit = {int(c["kanton_nummer"]) for c in data.get("stand_kantone") or [] if c.get("stille_wahl")}
    out = []
    for c in data["kandidierende"]:
        pid = c.get("kandidat_partei_id")
        out.append({"year": year, "council": "SR", "round": rnd, "canton": canton(c.get("kanton_nummer")),
                    "name": name(c.get("vorname"), c.get("name")), "last_name": (c.get("name") or "").strip(),
                    "party_id": pid, "party": names.get(pid, "") if pid is not None else "",
                    "list_name": "tacit" if int(c.get("kanton_nummer") or 0) in tacit else "",
                    "votes": c.get("stimmen_kandidat"), "elected": 1 if c.get("flag_gewaehlt") else 0, "last_seen": stamp})
    return out, data.get("timestamp") or ""


def rank(rows):
    """Positions by votes within each (year, council, round, canton); the elected first where no votes."""
    races = {}
    for r in rows:
        races.setdefault((r["year"], r["council"], r["round"], r["canton"]), []).append(r)
    for race in races.values():
        total = sum(r["votes"] or 0 for r in race)
        race.sort(key=lambda r: (-(r["votes"] or 0), -r["elected"], r["name"]))
        for i, r in enumerate(race, 1):
            r["position"] = i
            r["share"] = round(100.0 * r["votes"] / total, 1) if r["votes"] is not None and total and r["council"] == "SR" else None
    return rows


RESULT_COLS = ("year", "council", "round", "canton", "name", "last_name", "party_id", "party", "list_name", "votes",
               "share", "elected", "position", "last_seen")
PARTY_COLS = ("year", "canton", "party_id", "party", "share", "seats", "lists", "candidates", "largest", "last_seen")


def store_parties(conn, rows):
    conn.execute("DELETE FROM ch_seat_parties")
    conn.executemany("INSERT OR REPLACE INTO ch_seat_parties ({0}) VALUES ({1})".format(
        ", ".join(PARTY_COLS), ", ".join("?" * len(PARTY_COLS))), [tuple(r[c] for c in PARTY_COLS) for r in rows])


def store_results(conn, council, year, rnd, rows):
    """Replace one race file's rows (a council, year and round) whole."""
    rows = rank(rows)
    conn.execute("DELETE FROM ch_seat_results WHERE council = ? AND year = ? AND round = ?", (council, year, rnd))
    conn.executemany("INSERT OR REPLACE INTO ch_seat_results ({0}) VALUES ({1})".format(
        ", ".join(RESULT_COLS), ", ".join("?" * len(RESULT_COLS))), [tuple(r.get(c) for c in RESULT_COLS) for r in rows])


def mark(conn, kind, stamp, generated="", rows=0):
    conn.execute("""INSERT INTO ch_seat_events (kind, read_at, generated, rows, first_seen, last_seen)
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(kind) DO UPDATE SET read_at = excluded.read_at, generated = excluded.generated,
                      rows = excluded.rows, last_seen = excluded.last_seen""",
                 (kind, stamp, generated, rows, stamp, stamp))


def checked(conn, stamp):
    """Re-stamp every file read, so Data health sees the step ran."""
    conn.execute("UPDATE ch_seat_events SET last_seen = ? WHERE read_at IS NOT NULL", (stamp,))


def due(conn, kind):
    """True when the file has never been read (every file is a past election's)."""
    row = conn.execute("SELECT read_at FROM ch_seat_events WHERE kind = ?", (kind,)).fetchone()
    return not (row and row[0])
