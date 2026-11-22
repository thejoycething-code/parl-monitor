"""Italy's 2022 general-election results by collegio, from the Ministero
dell'Interno's open data (29 October 2026, the Italy Constituencies page and
its collegio pages, src/it_constituencies.py).

    tools/pull_it_seat_results.py reads the files; src/it_constituencies.py
    draws the pages. This module is the part between them, offline and
    tested on fixtures (tests/test_it_constituencies.py).

THE ROSATELLUM (Law 165/2017, as cut to 400 deputies and 200 senators by
Constitutional Law 1/2020 and redrawn by Legislative Decree 177/2020). About
three eighths of the seats in Italy are single-member collegi uninominali,
first past the post (147 of the Camera's 400, 74 of the Senato's 200); about
five eighths (245 and 122) are shared by list proportional representation in
collegi plurinominali, and 8 deputies and 4 senators are elected abroad. The
voter marks one ballot: a vote for a list also counts for the single-member
candidate that list backs, and a vote for the candidate alone is shared out
among the lists backing them. So a collegio uninominale's result is its
candidates, each with the lists behind them; a collegio plurinominale's is
votes and seats per list.

TWO ZIPS (one per chamber), dait.interno.gov.it/documenti/opendata/:

  camera/camera-20220925.zip   camera2022_Italia_LivComune.csv: one row per
                               comune (a city split between collegi: per part),
                               collegio and list, with the list's votes and its
                               candidate's; camera2022_VAosta_LivComune.csv: the
                               Valle d'Aosta collegio, by candidate and mark;
                               camera2022_candidatilista.csv: every list
                               candidate in the collegi plurinominali, elected or not
  senato/senato-20220925.zip   the same for the Senato, with Trentino-Alto Adige's
                               six collegi beside Valle d'Aosta's (Senato_VAosta&
                               Trentino_LivComune.csv: one candidate, one mark)

summed into:

  it_seat_results  one row per chamber, collegio uninominale and candidate: the
                   name, the lists backing them, their coalition, votes, share,
                   rank; the most-voted is elected (the files do not flag it: the
                   seat goes to the candidate with the most votes, DPR 361/1957
                   art. 77)
  it_seat_lists    one row per chamber, collegio (uninominale 'U' or
                   plurinominale 'P') and list: votes, share and, for 'P', the
                   seats its candidates won there (CODTIPOELETTO 'E')
  it_seat_events   one row per year and chamber read

Only the candidate's name, lists, votes and outcome are kept: never the
birth date, birthplace or sex the files also carry. Abroad (the circoscrizione
Estero, xlsx at national level only) is not read: it has no collegi.
"""

from __future__ import annotations

import csv
import io
import json
import re
import unicodedata
import zipfile

FEED = "it-seat-results"
YEAR = 2022
CHAMBERS = ("camera", "senato")
HOST = "dait.interno.gov.it"
URLS = {("camera", 2022): "https://dait.interno.gov.it/documenti/opendata/camera/camera-20220925.zip",
        ("senato", 2022): "https://dait.interno.gov.it/documenti/opendata/senato/senato-20220925.zip"}
CREDIT = "Ministero dell'Interno, Dipartimento per gli Affari Interni e Territoriali (DAIT), open data"
# The single-member seats each chamber's files should hold (Legislative Decree 177/2020).
UNINOMINALI = {"camera": 147, "senato": 74}


class Unreadable(ValueError):
    """A zip that is not the shape these readers know."""


def fold(text):
    text = unicodedata.normalize("NFD", (text or "").lower())
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text).split())


def slug(text):
    return fold(text).replace(" ", "-")


def collegio(label, region=""):
    """('PIEMONTE 1', 3, 'COLLEGNO') from 'PIEMONTE 1 - U03 (COLLEGNO)'; the
    Valle d'Aosta and Trentino files print ' U01 (AOSTA)' and the region apart.
    The Camera's file cuts a long name at 100 characters, closing bracket and all."""
    label = " ".join((label or "").split())
    hit = re.match(r"^(?:(.*?) - )?([UP])(\d+)(?: \((.*?)\)?)?$", label)     # a long name is cut, ')' and all
    if not hit:
        raise Unreadable("collegio label not understood: {0!r}".format(label))
    return ((hit.group(1) or region).strip(), int(hit.group(3)), (hit.group(4) or "").strip())


def key(chamber, circ, number, kind="u"):
    """'piemonte-1-u03': the circoscrizione (Camera) or region (Senato) and the
    number. A bilingual name is cut at the slash, so the results' 'TRENTINO-ALTO
    ADIGE/SUDTIROL' and 'VALLE D'AOSTA' meet ISTAT's 'Trentino-Alto Adige/Südtirol'
    and 'Valle d'aosta/Vallée d'Aoste'."""
    return "{0}-{1}{2:02d}".format(slug((circ or "").split("/")[0]), kind, number)


def _csv(raw, wanted):
    """DictReader rows of the member of the zip whose name ends with `wanted` (case-insensitive)."""
    try:
        z = zipfile.ZipFile(io.BytesIO(raw))
    except zipfile.BadZipFile as exc:
        raise Unreadable("not a zip: {0}".format(exc))
    hit = [n for n in z.namelist() if n.lower().endswith(wanted.lower())]
    if not hit:
        raise Unreadable("no {0} in the zip".format(wanted))
    text = io.TextIOWrapper(z.open(hit[0]), encoding="latin-1", newline="")
    return csv.DictReader(text, delimiter=";")


def _int(value):
    try:
        return int(str(value).strip().strip('"') or 0)
    except ValueError:
        return 0


def _name(row):
    return " ".join("{0} {1}".format(row.get("NOME") or row.get("nome") or "", row.get("COGNOME") or row.get("cognome") or "").split())


def aggregate(raw, chamber):
    """{'U': {key: collegio}, 'P': {key: plurinominale}} from one chamber's zip.

    A collegio is {circ, n, name, pluri, electors, voters, blank,
    cands: {name: {votes, lists: [..]}}, lists: {list: votes}}."""
    from src import it_parties
    main = "camera2022_Italia_LivComune.csv" if chamber == "camera" else "Senato_Italia_LivComune.csv"
    out_u, out_p, seen_place = {}, {}, set()
    for row in _csv(raw, main):
        circ, num, name = collegio(row["COLLUNINOM"])
        pcirc, pnum, _pn = collegio(row["COLLPLURI"])
        k, pk = key(chamber, circ, num), key(chamber, pcirc, pnum, "p")
        c = out_u.setdefault(k, {"circ": circ, "n": num, "name": name, "pluri": pk, "electors": 0, "voters": 0,
                                 "blank": 0, "cands": {}, "lists": {}})
        place = (k, row["COMUNE"])
        cand = _name(row)
        lst = it_parties.clean(row["DESCRLISTA"])
        if place not in seen_place:
            seen_place.add(place)
            c["electors"] += _int(row["ELETTORITOT"])
            c["voters"] += _int(row["VOTANTITOT"])
            c["blank"] += _int(row["SKBIANCHE"])
        got = c["cands"].setdefault(cand, {"votes": 0, "lists": [], "places": set()})
        if row["COMUNE"] not in got["places"]:
            got["places"].add(row["COMUNE"])
            got["votes"] += _int(row["VOTICANDIDATO"])
        if lst and lst not in got["lists"]:
            got["lists"].append(lst)
        lv = _int(row["VOTILISTA"])
        c["lists"][lst] = c["lists"].get(lst, 0) + lv
        p = out_p.setdefault(pk, {"circ": pcirc, "n": pnum, "lists": {}, "seats": {}})
        p["lists"][lst] = p["lists"].get(lst, 0) + lv
    # Valle d'Aosta (both chambers) and Trentino-Alto Adige (the Senato): one candidate, one mark
    special = "camera2022_VAosta_LivComune.csv" if chamber == "camera" else "Senato_VAosta&Trentino_LivComune.csv"
    turnout = "camera2022_VAosta_LivComune_Scrutini.csv" if chamber == "camera" else "Senato_VAosta&Trentino_livComune_Scrutini.csv"
    for row in _csv(raw, special):
        region = " ".join(row["REGIONE"].split())
        circ, num, name = collegio(row["COLLEGIO"], region)
        k = key(chamber, circ, num)
        c = out_u.setdefault(k, {"circ": circ, "n": num, "name": name, "pluri": None, "electors": 0, "voters": 0,
                                 "blank": 0, "cands": {}, "lists": {}})
        lst = it_parties.clean(row["CONTRASSEGNO"])
        got = c["cands"].setdefault(_name(row), {"votes": 0, "lists": [], "places": set()})
        got["votes"] += _int(row["TOTVOTI"])
        if lst and lst not in got["lists"]:
            got["lists"].append(lst)
        c["lists"][lst] = c["lists"].get(lst, 0) + _int(row["TOTVOTI"])
    try:
        rows = list(_csv(raw, turnout))
    except Unreadable:
        rows = []
    for row in rows:
        if "COLLEGIO" in row:                     # the Senato's file names the collegio
            circ, num, _n = collegio(row["COLLEGIO"], " ".join(row["REGIONE"].split()))
            k = key(chamber, circ, num)
            electors = _int(row.get("NUMELETTORI"))
        else:                                     # the Camera's: Valle d'Aosta's one collegio
            k = next((x for x, c in out_u.items() if c["circ"].upper().startswith("VALLE D")), None)
            electors = _int(row.get("ELETTORITOTALI"))
        if k in out_u:
            out_u[k]["electors"] += electors
            out_u[k]["voters"] += _int(row.get("VOTANTITOT") or row.get("VOTANTITOTALI"))
            out_u[k]["blank"] += _int(row.get("SKBIANCHE"))
    # who the lists elected in each collegio plurinominale
    cands = "camera2022_candidatilista.csv" if chamber == "camera" else "Senato_2022_candlista.csv"
    for row in _csv(raw, cands):
        if (row.get("CODTIPOELETTO") or "").strip().upper() != "E":
            continue
        pcirc, pnum, _pn = collegio(row["CollPlurinom"])
        pk = key(chamber, pcirc, pnum, "p")
        p = out_p.setdefault(pk, {"circ": pcirc, "n": pnum, "lists": {}, "seats": {}})
        lst = it_parties.clean(row["descrlista"])
        p["seats"][lst] = p["seats"].get(lst, 0) + 1
    if not out_u:
        raise Unreadable("{0}: no collegio in the files".format(chamber))
    return {"U": out_u, "P": out_p}


def results(year, chamber, agg, stamp):
    """(result rows, list rows) for it_seat_results and it_seat_lists."""
    from src import it_parties
    res, lists = [], []
    for k, c in agg["U"].items():
        total = sum(x["votes"] for x in c["cands"].values())
        ranked = sorted(c["cands"].items(), key=lambda kv: (-kv[1]["votes"], kv[0]))
        for pos, (name, x) in enumerate(ranked, 1):
            res.append({"year": year, "chamber": chamber, "collegio": k, "circ": c["circ"], "number": c["n"],
                        "collegio_name": c["name"], "pluri": c["pluri"], "position": pos, "candidate": name,
                        "lists": json.dumps(x["lists"], ensure_ascii=False), "coalition": it_parties.coalition(x["lists"]),
                        "votes": x["votes"], "share": round(100.0 * x["votes"] / total, 2) if total else None,
                        "elected": 1 if pos == 1 and x["votes"] else 0, "electors": c["electors"],
                        "voters": c["voters"], "last_seen": stamp})
        lt = sum(c["lists"].values())
        for lst, v in c["lists"].items():
            lists.append({"year": year, "chamber": chamber, "level": "U", "area": k, "circ": c["circ"], "list": lst,
                          "votes": v, "share": round(100.0 * v / lt, 2) if lt else None, "seats": None, "last_seen": stamp})
    for pk, p in agg["P"].items():
        lt = sum(p["lists"].values())
        for lst in sorted(set(p["lists"]) | set(p["seats"])):
            v = p["lists"].get(lst, 0)
            lists.append({"year": year, "chamber": chamber, "level": "P", "area": pk, "circ": p["circ"], "list": lst,
                          "votes": v, "share": round(100.0 * v / lt, 2) if lt else None,
                          "seats": p["seats"].get(lst, 0), "last_seen": stamp})
    return res, lists


def store(conn, year, chamber, res, lists, stamp):
    """Replace the year's and chamber's rows whole."""
    conn.execute("DELETE FROM it_seat_results WHERE year = ? AND chamber = ?", (year, chamber))
    conn.execute("DELETE FROM it_seat_lists WHERE year = ? AND chamber = ?", (year, chamber))
    rcols = ("year", "chamber", "collegio", "circ", "number", "collegio_name", "pluri", "position", "candidate", "lists",
             "coalition", "votes", "share", "elected", "electors", "voters", "last_seen")
    conn.executemany("INSERT INTO it_seat_results ({0}) VALUES ({1})".format(", ".join(rcols), ", ".join("?" * len(rcols))),
                     [tuple(r[c] for c in rcols) for r in res])
    lcols = ("year", "chamber", "level", "area", "circ", "list", "votes", "share", "seats", "last_seen")
    conn.executemany("INSERT INTO it_seat_lists ({0}) VALUES ({1})".format(", ".join(lcols), ", ".join("?" * len(lcols))),
                     [tuple(r[c] for c in lcols) for r in lists])
    won = sum(1 for r in res if r["elected"])
    pseats = sum(r["seats"] or 0 for r in lists if r["level"] == "P")
    conn.execute("""INSERT INTO it_seat_events (year, chamber, read_at, collegi, list_seats, first_seen, last_seen)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(year, chamber) DO UPDATE SET read_at = excluded.read_at, collegi = excluded.collegi,
                    list_seats = excluded.list_seats, last_seen = excluded.last_seen""",
                 (year, chamber, stamp, won, pseats, stamp, stamp))


def due(conn, year, chamber):
    """A past election is read once: due only when never read."""
    row = conn.execute("SELECT read_at FROM it_seat_events WHERE year = ? AND chamber = ?", (year, chamber)).fetchone()
    return not (row and row[0])


def checked(conn, stamp):
    """Re-stamp every year read, so Data health sees the step ran."""
    conn.execute("UPDATE it_seat_events SET last_seen = ? WHERE read_at IS NOT NULL", (stamp,))
