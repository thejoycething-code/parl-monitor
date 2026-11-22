"""France's results by circonscription législative, from data.gouv.fr's
tabular API: query, assemble and store (29 October 2026, the France
Constituencies page and its seat pages, src/fr_constituencies.py).

    tools/pull_fr_seat_results.py makes the requests; src/fr_constituencies.py
    draws the pages. This module is the part between them, offline and
    tested on fixtures (tests/test_fr_constituencies.py).

THE 577 CIRCONSCRIPTIONS elect one deputy each in two rounds: a candidate is
elected in the first round with more than half the votes cast and a quarter
of the registered electors; otherwise the candidates with 12.5% of the
registered electors (or the top two) may stand in the second, where the
most votes wins (Code électoral L.126). The boundaries are the 2010
redistricting (ordonnance 2009-935, ratified by loi 2010-165), used at every
general election from 2012 to 2024, so the 2017, 2022 and 2024 results here
are all on the same 577 seats and a seat's history is like for like.

WHY THE TABULAR API. data.gouv.fr's robots.txt (served on www. and on
static.data.gouv.fr alike) disallows /resources and /datasets/r/, so the
Ministry's files cannot be downloaded by a robot. tabular-api.data.gouv.fr,
data.gouv.fr's own API over the same files, has no robots.txt (a 404: no
rules), so the results are read through it, 2.5 s apart:

  2024   the Ministère de l'Intérieur's final results "par circonscription
         législative", both rounds (resources OFFICIAL), read row by row:
         one row a seat, candidates in column groups "<field> 1", "<field> 2"
         ..., with the Ministry's own "élu"
  2022,  data.gouv.fr's "Données des élections agrégées" (dataset
  2017   6481e741d4cf002ec0efec9d, the Ministry's polling-station results in
         one table): the API sums them per seat (general results, grouped by
         department and circonscription) and per candidate (grouped by
         department, panel number, name and nuance). A candidate stands in
         every polling station of one seat, so the seat is the one whose
         first polling station (id_brut_miom__min) is the candidate's. Who
         was elected is not in that table: the first round's winner is the
         one over half the votes cast and a quarter of the registered, the
         second round's the most votes (a tie, which the law gives to the
         elder, is left undecided and reported). Sums of polling stations
         can differ by a vote or two from the Ministry's proclaimed totals;
         the pages say so.

Department codes are normalised to INSEE's ('01', '2A', '971', '988'): the
aggregated table codes the overseas departments 'ZA' ... 'ZW' and the 2024
file writes Ariège '9'; 'ZX' is Saint-Martin and Saint-Barthélemy and 'ZZ'
the French abroad. A seat is '<department>-<number>' ('01-01', 'ZZ-11').

Stored: the candidate's first name and surname, nuance, votes, share of the
votes cast and whether elected; the seat's registered, voters, votes cast,
blank and spoilt. Never the sex column or anything else about a person.
Licence Ouverte / Open Licence (Etalab), credited as CREDIT.
"""

from __future__ import annotations

import re
import urllib.parse

FEED = "fr-seat-results"
HOST = "tabular-api.data.gouv.fr"
API = "https://tabular-api.data.gouv.fr/api/resources/"
CREDIT = ("Ministère de l'Intérieur, résultats des élections législatives 2017, 2022 and 2024, through data.gouv.fr "
          "(the 2024 circonscription files; \"Données des élections agrégées\" for 2017 and 2022), Licence Ouverte / Open Licence")
# 2024: the Ministry's circonscription files (datasets 6682d0c255dcda5df20b1d90, 668b4092826ddcf70e9e62cd)
OFFICIAL = {2024: {1: "5163f2e3-1362-4c35-89a0-1934bb74f2d9", 2: "41ed46cd-77c2-4ecc-b8eb-374aa953ca39"}}
# "Données des élections agrégées" (dataset 6481e741d4cf002ec0efec9d): general results and results by candidate
GENERAL = "b8703c69-a18f-46ab-9e7f-3a8368dcb891"
CANDIDATES = "52a11762-45b4-414f-b6a2-eaa290217dc6"
AGGREGATED = (2022, 2017)
YEARS = (2024, 2022, 2017)
DAYS = {2024: ("2024-06-30", "2024-07-07"), 2022: ("2022-06-12", "2022-06-19"), 2017: ("2017-06-11", "2017-06-18")}
SEATS = 577
PAGE = 200
# The aggregated table's overseas codes -> INSEE's
Z_CODES = {"ZA": "971", "ZB": "972", "ZC": "973", "ZD": "974", "ZM": "976", "ZN": "988", "ZP": "987",
           "ZS": "975", "ZW": "986", "ZX": "ZX", "ZZ": "ZZ"}
_GENERAL_Q = ("code_departement__groupby", "libelle_departement__groupby", "code_circonscription__groupby",
              "libelle_circonscription__groupby", "id_brut_miom__min", "inscrits__sum", "votants__sum", "exprimes__sum",
              "blancs__sum", "nuls__sum", "code_departement__sort=asc")
_CAND_Q = ("code_departement__groupby", "no_panneau__groupby", "nom__groupby", "prenom__groupby", "nuance__groupby",
           "voix__sum", "id_brut_miom__min", "code_departement__sort=asc")


def query(year, rnd, kind):
    """The first page's URL: kind 'official' (2024), 'general' or 'candidates' (2017, 2022)."""
    if kind == "official":
        return "{0}{1}/data/?page_size={2}".format(API, OFFICIAL[year][rnd], PAGE)
    rid, extra = (GENERAL, _GENERAL_Q) if kind == "general" else (CANDIDATES, _CAND_Q)
    return "{0}{1}/data/?page_size={2}&id_election__exact={3}_legi_t{4}&{5}".format(
        API, rid, PAGE, year, rnd, "&".join(extra))


def next_page(payload):
    """The API's next page URL, kept on its own host, or None."""
    nxt = ((payload or {}).get("links") or {}).get("next")
    if nxt and urllib.parse.urlparse(nxt).netloc == HOST:
        return nxt
    return None


class Unreadable(ValueError):
    pass


def dept_code(raw):
    """'1' / '01' / '9' -> '01' / '09'; 'ZA' -> '971'; '2A', '971', 'ZZ' unchanged."""
    raw = (raw or "").strip().upper()
    if raw in Z_CODES:
        return Z_CODES[raw]
    if raw.isdigit() and len(raw) < 2:
        return raw.zfill(2)
    return raw


def seat_key(dept, number):
    """('01', '1') -> '01-01'; the number is the last two digits of the file's code."""
    num = re.sub(r"\D", "", str(number or ""))[-2:].zfill(2)
    return "{0}-{1}".format(dept_code(dept), num)


def _int(text):
    t = re.sub(r"[\s \xa0]", "", str(text or ""))
    if re.match(r"^\d+(\.0+)?$", t):
        return int(float(t))
    return None


def _won(text):
    return 1 if (text or "").strip().lower() in ("élu", "elu", "élue", "elue") else 0


def _name(first, last):
    return " ".join(" ".join((first or "", last or "")).split())


# -- assembling ---------------------------------------------------------------------

def _seat(dept, dept_name, code, label, registered, voters, blank, null, expressed, cands):
    cands = [c for c in cands if c["name"] or c["votes"]]
    cands.sort(key=lambda c: (-(c["votes"] or 0), c["panel"]))
    for pos, c in enumerate(cands, 1):
        c["position"] = pos
        c["share"] = round(100.0 * c["votes"] / expressed, 2) if expressed and c["votes"] is not None else None
    return {"circ": seat_key(dept, code), "dept": dept_code(dept), "dept_name": (dept_name or "").strip(),
            "num": int(re.sub(r"\D", "", str(code))[-2:] or 0), "circ_name": (label or "").strip(),
            "registered": registered, "voters": voters, "blank": blank, "null": null, "expressed": expressed,
            "cands": cands}


def official_seats(rows):
    """[seat] from the 2024 circonscription file's rows (the API's dicts, keyed by the file's own headings)."""
    out = []
    for r in rows:
        if "Code circonscription législative" not in r:
            raise Unreadable("not the 2024 circonscription file (columns: {0})".format(", ".join(list(r)[:5])))
        g = lambda name: r.get(name)  # noqa: E731
        cands = []
        i = 1
        while "Voix {0}".format(i) in r:
            votes = _int(g("Voix {0}".format(i)))
            if votes is not None or g("Nom candidat {0}".format(i)):
                cands.append({"panel": _int(g("Numéro de panneau {0}".format(i))) or i,
                              "name": _name(g("Prénom candidat {0}".format(i)), g("Nom candidat {0}".format(i))),
                              "nuance": (g("Nuance candidat {0}".format(i)) or "").strip(), "votes": votes or 0,
                              "elected": _won(g("Elu {0}".format(i)))})
            i += 1
        out.append(_seat(g("Code département"), g("Libellé département"), g("Code circonscription législative"),
                         g("Libellé circonscription législative"), _int(g("Inscrits")), _int(g("Votants")),
                         _int(g("Blancs")), _int(g("Nuls")), _int(g("Exprimés")), cands))
    return out


def aggregated_seats(general, candidates, rnd):
    """([seat], [problem]) from the aggregated table's grouped rows: the seats' sums and the candidates' sums,
    a candidate put in the seat that shares its first polling station; the winners decided by the rules of L.126."""
    seats, by_first, problems = {}, {}, []
    for g in general:
        s = _seat(g.get("code_departement"), g.get("libelle_departement"), g.get("code_circonscription"),
                  g.get("libelle_circonscription"), _int(g.get("inscrits__sum")), _int(g.get("votants__sum")),
                  _int(g.get("blancs__sum")), _int(g.get("nuls__sum")), _int(g.get("exprimes__sum")), [])
        seats[s["circ"]] = s
        by_first[g.get("id_brut_miom__min")] = s["circ"]
    seen = set()
    for c in candidates:
        key = (c.get("code_departement"), c.get("no_panneau"), c.get("nom"), c.get("prenom"), c.get("nuance"))
        if key in seen:                  # the API's pages overlapped: once only
            continue
        seen.add(key)
        circ = by_first.get(c.get("id_brut_miom__min"))
        if not circ:
            problems.append("{0} {1} ({2}): no seat starts at polling station {3}".format(
                c.get("prenom"), c.get("nom"), c.get("code_departement"), c.get("id_brut_miom__min")))
            continue
        seats[circ]["cands"].append({"panel": _int(c.get("no_panneau")) or 0, "name": _name(c.get("prenom"), c.get("nom")),
                                     "nuance": (c.get("nuance") or "").strip(), "votes": _int(c.get("voix__sum")) or 0,
                                     "elected": 0})
    out = []
    for circ in sorted(seats):
        s = seats[circ]
        s = _seat(s["dept"], s["dept_name"], circ.split("-")[1], s["circ_name"], s["registered"], s["voters"],
                  s["blank"], s["null"], s["expressed"], s["cands"])
        total = sum(c["votes"] for c in s["cands"])
        if s["expressed"] and abs(total - s["expressed"]) > max(5, s["expressed"] // 1000):
            problems.append("{0} round {1}: candidates' votes {2} against {3} cast".format(circ, rnd, total, s["expressed"]))
        c = s["cands"]
        if c:
            if rnd == 1:
                if c[0]["votes"] * 2 > (s["expressed"] or 0) and c[0]["votes"] * 4 >= (s["registered"] or 0):
                    c[0]["elected"] = 1
            elif len(c) == 1 or c[0]["votes"] > c[1]["votes"]:
                c[0]["elected"] = 1
            else:
                problems.append("{0}: a tie in the second round, left undecided".format(circ))
        out.append(s)
    return out, problems


def elected(rounds):
    """{seat: candidate} elected in the year, from {round: [seat]}: the second round's winner, else the first's."""
    out = {}
    for rnd in sorted(rounds):
        for s in rounds[rnd]:
            w = next((c for c in s["cands"] if c["elected"]), None)
            if w:
                out[s["circ"]] = w
    return out


# -- storing ---------------------------------------------------------------------

def store(conn, year, rounds, stamp):
    """Replace the year's rows ({round: [seat]}) and stamp the event."""
    conn.execute("DELETE FROM fr_seat_results WHERE year = ?", (year,))
    conn.execute("DELETE FROM fr_seat_totals WHERE year = ?", (year,))
    for rnd, seats in sorted(rounds.items()):
        conn.executemany(
            "INSERT OR REPLACE INTO fr_seat_totals (year, round, circ, dept, dept_name, num, circ_name, registered, voters, "
            "expressed, blank, spoilt, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            [(year, rnd, s["circ"], s["dept"], s["dept_name"], s["num"], s["circ_name"], s["registered"], s["voters"],
              s["expressed"], s["blank"], s["null"], stamp) for s in seats])
        conn.executemany(
            "INSERT OR REPLACE INTO fr_seat_results (year, round, circ, panel, name, nuance, votes, share, elected, position, "
            "last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            [(year, rnd, s["circ"], c["panel"], c["name"], c["nuance"], c["votes"], c["share"], c["elected"], c["position"],
              stamp) for s in seats for c in s["cands"]])
    seats = {s["circ"] for ss in rounds.values() for s in ss}
    conn.execute(
        "INSERT INTO fr_seat_events (year, read_at, circonscriptions, elected, first_seen, last_seen) VALUES (?,?,?,?,?,?) "
        "ON CONFLICT(year) DO UPDATE SET read_at=excluded.read_at, circonscriptions=excluded.circonscriptions, "
        "elected=excluded.elected, last_seen=excluded.last_seen",
        (year, stamp, len(seats), len(elected(rounds)), stamp, stamp))


def due(conn, year):
    """True when the year has never been read: a past election's final results are read once."""
    got = conn.execute("SELECT read_at FROM fr_seat_events WHERE year = ?", (year,)).fetchone()
    return not (got and got[0])


def checked(conn, stamp):
    """Re-stamp every event's last_seen: the step ran (Data health watches the
    step, not the results, which are quiet between elections)."""
    conn.execute("UPDATE fr_seat_events SET last_seen = ?", (stamp,))
