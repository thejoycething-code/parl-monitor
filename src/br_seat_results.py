"""Brazil's results by state (UF), aggregated from the TSE's open-data files:
parse, aggregate and store (29 October 2026, the Brazil Constituencies page
and its state pages, src/br_constituencies.py).

    tools/pull_br_seat_results.py reads the files; src/br_constituencies.py
    draws the pages. This module is the part between them, offline and
    tested on fixtures (tests/test_br_constituencies.py).

THE STATE IS THE CONSTITUENCY. The 513 federal deputies are elected by
open-list proportional representation, each state (and the Distrito
Federal) one constituency of 8 to 70 seats (Constitution art. 45, Lei
Complementar 78/1993): a party's seats come from its votes in the state, its
list and nominal votes together, and its most-voted candidates take them.
So a state's record is seats per party per election and the deputies
elected, never a single member's seat. The senators (one or two a state each
cycle, art. 46), the governor (art. 28) and the President (art. 77, the
state's own result) are majority elections, shown with every candidate.

THREE FILES A YEAR (src/br_tse.py has their shape):

  consulta_cand_<year>              the outcome: elected, suplente, second round
  votacao_candidato_munzona_<year>  each candidate's votes (455 MB zipped in 2026,
                                    6.4 GB of CSV: streamed, never unpacked)
  votacao_partido_munzona_<year>    each party's nominal and list votes, for the
                                    federal deputies' seats per party

summed over every municipality and zone into:

  br_seat_results  one row per year, round, state, office and candidate: every
                   candidate for President (the state's count), governor and
                   senator; the ELECTED federal deputies only (some 7,000
                   others stand; their votes are in the party totals)
  br_seat_parties  one row per year, state and party for the federal deputies:
                   nominal, list and total votes, share, seats won
  br_seat_events   one row per year read: when, the files' generation date

Only the ballot name, party, federation, office, state, votes and outcome
are kept: never the CPF, electoral title, birth date, e-mail or the rest of
consulta_cand (br_tse.candidacy).
"""

from __future__ import annotations

FEED = "br-seat-results"
YEARS = (2026, 2022, 2018)
# The 2026 files are re-read every run until the results stop moving: the
# TSE rewrites them as courts rule on candidacies (a deputy elected sub
# judice, a recount) up to the diplomas (by 19 December 2026) and the
# President's inauguration on 5 January 2027 (Constitutional Amendment
# 111/2021). From this day the year is read once, like the others.
SETTLE = {2026: "2027-01-05"}
KEEP_ALL = ("president", "governor", "senator")     # every candidate kept; deputies: the elected only
OFFICES = KEEP_ALL + ("federal_deputy",)


def _key(c):
    return (c["year"], c["round"], c["uf"], c["office"], c["sq"])


def outcomes(rows_iter):
    """{sq: candidacy} from consulta_cand rows (br_tse.rows), our offices only;
    a candidate in two rounds keeps both outcomes under (sq, round)."""
    from src import br_tse
    out = {}
    for row in rows_iter:
        c = br_tse.candidacy(row)
        if c and c["office"] in OFFICES:
            out[(c["sq"], c["round"])] = c
    return out


def candidate_votes(rows_iter):
    """{(year, round, uf, office, sq): {name, party, votes, status}} summed over
    every municipality and zone of the votacao_candidato_munzona rows. The
    state of a presidential row is where the votes were cast ('ZZ' abroad)."""
    from src import br_tse
    out = {}
    for row in rows_iter:
        off = br_tse.office(row.get("DS_CARGO"))
        if off not in OFFICES:
            continue
        rnd = int(row.get("NR_TURNO") or 1)
        key = (int(row.get("ANO_ELEICAO") or 0), rnd, row.get("SG_UF", ""), off, row.get("SQ_CANDIDATO", ""))
        got = out.get(key)
        if got is None:
            won, words = br_tse.status(row.get("DS_SIT_TOT_TURNO"))
            got = out[key] = {"name": " ".join((row.get("NM_URNA_CANDIDATO") or row.get("NM_CANDIDATO") or "").split()),
                              "party": (row.get("SG_PARTIDO") or "").strip(), "votes": 0, "elected": won,
                              "status": words}
        got["votes"] += br_tse.votes(row)
    return out


def party_votes(rows_iter):
    """{(year, uf, party): {nominal, list, federation}} for the federal deputies,
    from the votacao_partido_munzona rows (the first round: there is no other)."""
    from src import br_tse
    out = {}
    for row in rows_iter:
        if br_tse.office(row.get("DS_CARGO")) != "federal_deputy":
            continue
        key = (int(row.get("ANO_ELEICAO") or 0), row.get("SG_UF", ""), (row.get("SG_PARTIDO") or "").strip())
        got = out.setdefault(key, {"nominal": 0, "list": 0, "federation": br_tse._clean(row.get("SG_FEDERACAO"))})
        got["nominal"] += br_tse.votes(row)
        got["list"] += br_tse.list_votes(row)
    return out


def results(year, outcome, votes):
    """[row] for br_seat_results: every candidate for the majority offices and
    the elected federal deputies, ranked by votes within each race, with the
    share of the race's valid votes. The outcome is consulta_cand's where it
    has the candidate, else the votes file's own."""
    races = {}
    for (yr, rnd, uf, off, sq), v in votes.items():
        if yr != year or uf in ("", "BR"):
            continue
        races.setdefault((rnd, uf, off), []).append((sq, v))
    out = []
    for (rnd, uf, off), cands in races.items():
        total = sum(v["votes"] for _sq, v in cands)
        cands.sort(key=lambda x: -x[1]["votes"])
        for pos, (sq, v) in enumerate(cands, 1):
            c = outcome.get((sq, rnd)) or {}
            elected = c.get("elected", v["elected"]) if c else v["elected"]
            if off == "federal_deputy" and elected != 1:
                continue
            out.append({"year": year, "round": rnd, "uf": uf, "office": off, "sq": sq,
                        "name": c.get("name") or v["name"], "party": c.get("party") or v["party"],
                        "federation": c.get("federation", ""), "votes": v["votes"],
                        "share": round(100.0 * v["votes"] / total, 2) if total else None,
                        "elected": elected, "status": c.get("status") or v["status"], "position": pos})
    return out


def parties(year, pvotes, result_rows):
    """[row] for br_seat_parties: each party's federal-deputy votes and seats in each state."""
    seats = {}
    for r in result_rows:
        if r["office"] == "federal_deputy" and r["elected"] == 1:
            seats[(r["uf"], r["party"])] = seats.get((r["uf"], r["party"]), 0) + 1
    totals = {}
    for (yr, uf, _p), v in pvotes.items():
        if yr == year:
            totals[uf] = totals.get(uf, 0) + v["nominal"] + v["list"]
    out = []
    keys = {(uf, p) for (yr, uf, p) in pvotes if yr == year} | set(seats)
    for uf, p in sorted(keys):
        v = pvotes.get((year, uf, p), {"nominal": 0, "list": 0, "federation": ""})
        tot = v["nominal"] + v["list"]
        out.append({"year": year, "uf": uf, "office": "federal_deputy", "party": p, "federation": v["federation"],
                    "nominal": v["nominal"], "list_votes": v["list"], "votes": tot,
                    "share": round(100.0 * tot / totals[uf], 2) if totals.get(uf) else None,
                    "seats": seats.get((uf, p), 0)})
    return out


# -- storing ---------------------------------------------------------------------

def store(conn, year, result_rows, party_rows, generated, stamp):
    """Replace the year's rows (a re-read is the TSE's newer count) and stamp the event."""
    conn.execute("DELETE FROM br_seat_results WHERE year = ?", (year,))
    conn.execute("DELETE FROM br_seat_parties WHERE year = ?", (year,))
    conn.executemany(
        "INSERT INTO br_seat_results (year, round, uf, office, sq, name, party, federation, votes, share, elected, "
        "status, position, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [(r["year"], r["round"], r["uf"], r["office"], r["sq"], r["name"], r["party"], r["federation"], r["votes"],
          r["share"], r["elected"], r["status"], r["position"], stamp) for r in result_rows])
    conn.executemany(
        "INSERT INTO br_seat_parties (year, uf, office, party, federation, nominal, list_votes, votes, share, seats, "
        "last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        [(r["year"], r["uf"], r["office"], r["party"], r["federation"], r["nominal"], r["list_votes"], r["votes"],
          r["share"], r["seats"], stamp) for r in party_rows])
    conn.execute(
        "INSERT INTO br_seat_events (year, read_at, generated, deputies, first_seen, last_seen) VALUES (?,?,?,?,?,?) "
        "ON CONFLICT(year) DO UPDATE SET read_at=excluded.read_at, generated=excluded.generated, "
        "deputies=excluded.deputies, last_seen=excluded.last_seen",
        (year, stamp, generated, sum(1 for r in result_rows if r["office"] == "federal_deputy"), stamp, stamp))


def due(conn, year, today):
    """True when the year must be read: never read, or not settled yet (SETTLE)."""
    got = conn.execute("SELECT read_at FROM br_seat_events WHERE year = ?", (year,)).fetchone()
    if not got or not got[0]:
        return True
    settle = SETTLE.get(year)
    return bool(settle and today < settle)


def checked(conn, stamp):
    """Re-stamp every event's last_seen: the step ran and found nothing due
    (Data health watches the step, not the results, which are quiet between
    elections)."""
    conn.execute("UPDATE br_seat_events SET last_seen = ?", (stamp,))
