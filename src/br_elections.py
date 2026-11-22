"""Brazil's general elections: aggregate, store and read (29 October 2026, the
Brazil Elections page).

    tools/pull_br_elections.py reads the TSE's files; src/country_elections_page.py
    draws the page. This module is the part between them, offline and tested
    on fixtures (tests/test_br_elections.py). The files and their columns:
    src/br_tse.py.

WHAT IS STORED: aggregates only, never a row of the TSE's files as such.

  br_elections          one row per year and round: the polling day, the
                        TSE's election code, when its files were generated
                        and when we read them.
  br_election_totals    per year, round, office and state (and 'BR', the
                        country): electorate, turnout, abstentions, valid,
                        blank and null votes (detalhe_votacao_munzona summed
                        over municipalities and zones).
  br_election_results   per year, round, office, state (and 'BR') and party:
                        votes (votacao_partido_munzona summed: for the Chamber
                        nominal plus list votes) and seats won (consulta_cand's
                        outcomes counted); for the President and governors one
                        row per candidate, the candidate's ballot name and
                        number beside the party's votes.

THE CANDIDATE'S VOTES ARE THE PARTY'S. A presidential or gubernatorial
candidate's ballot number is the party's number (CF; Lei 9.504/97 art. 15),
and each party runs at most one candidate in a race, so votacao_partido's
nominal votes for that party in that race are the candidate's (checked on
the 2026 first round: the two leading presidential candidates' party rows
equal their published totals). Senators are stored by party only: in 2026
two seats were filled per state and a party may run two candidates.

READ ONCE, BUT THE CURRENT CYCLE. A past year's results do not move: read
once. The current cycle's (config/br_elections.yaml `current`) are re-read
every run until `reread_until` (the diplomação plus two weeks), then once
more. A year whose files cannot all be read keeps what is stored: the new
read replaces the year's rows only when all three files parsed and the
Chamber's elected count is plausible (MIN_DEPUTIES).
"""

from __future__ import annotations

import datetime
import os

from src import br_tse

FEED = "br-elections"
FILES = ("consulta_cand", "votacao_partido_munzona", "detalhe_votacao_munzona")
# A complete general election elects 513 federal deputies; a read that finds
# far fewer is a truncated file, not a result.
MIN_DEPUTIES = 400
NATIONAL = "BR"
STORED = ("president", "governor", "senator", "federal_deputy")
CANDIDATE_OFFICES = ("president", "governor")


def load_config(path=None):
    import yaml
    path = path or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "br_elections.yaml")
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def _day(value):
    if isinstance(value, datetime.date):
        return value.isoformat()
    return str(value or "")[:10]


def due(conn, year, config, today):
    """Whether `year` is to be read this run: never read, or the current
    cycle up to `reread_until` and once after it."""
    got = conn.execute("SELECT MAX(results_read) FROM br_elections WHERE year = ?", (year,)).fetchone()
    last = (got[0] or "") if got else ""
    if not last:
        return True
    if int(year) != int(config.get("current") or 0):
        return False
    until = _day(config.get("reread_until"))
    return not until or last[:10] <= until or today.isoformat() <= until


# -- aggregating -----------------------------------------------------------------

def ordinary(row):
    """The general election itself, not a supplementary one held the same
    year (the 2022 files carry a June 2026 eleição suplementar, CD_ELEICAO
    6278): CD_TIPO_ELEICAO 2 is 'Eleição Ordinária'."""
    return (row.get("CD_TIPO_ELEICAO") or "2").strip() == "2"


def candidacies(rows):
    """{(round, office, uf, number): candidacy} for the President's and
    governors' candidates, and {(round, office, uf, party): seats} for every
    stored office; plus {round: (date, election code)} and the files' date."""
    cands, seats, rounds, generated = {}, {}, {}, ""
    for row in rows:
        if not ordinary(row):
            continue
        c = br_tse.candidacy(row)
        if not c or c["office"] not in STORED:
            continue
        rounds.setdefault(c["round"], (c["date"], (row.get("CD_ELEICAO") or "").strip()))
        generated = max(generated, c["generated"])
        if c["elected"] == 1:
            key = (c["round"], c["office"], c["uf"], c["party"])
            seats[key] = seats.get(key, 0) + 1
        if c["office"] in CANDIDATE_OFFICES:
            key = (c["round"], c["office"], c["uf"], c["number"])
            old = cands.get(key)
            # a replaced or refused candidacy leaves a row with no outcome: keep the one with one
            if old is None or (not old["status"] and c["status"]):
                cands[key] = c
    return cands, seats, rounds, generated


def party_votes(rows):
    """{(round, office, uf, party): [votes, party number, full name, federation]}."""
    out = {}
    for row in rows:
        off = br_tse.office(row.get("DS_CARGO"))
        if off not in STORED or not ordinary(row):
            continue
        rnd = int(row.get("NR_TURNO") or 1)
        party = (row.get("SG_PARTIDO") or "").strip()
        key = (rnd, off, (row.get("SG_UF") or "").strip(), party)
        v = br_tse.votes(row) + (br_tse.list_votes(row) if off == "federal_deputy" else 0)
        got = out.get(key)
        if got is None:
            out[key] = [v, (row.get("NR_PARTIDO") or "").strip(), " ".join((row.get("NM_PARTIDO") or "").split()),
                        br_tse._clean(row.get("SG_FEDERACAO"))]
        else:
            got[0] += v
    return out


TOTAL_COLUMNS = (("electorate", "QT_APTOS"), ("turnout", "QT_COMPARECIMENTO"), ("abstentions", "QT_ABSTENCOES"),
                 ("valid", "QT_TOTAL_VOTOS_VALIDOS"), ("blank", "QT_VOTOS_BRANCOS"), ("null", "QT_TOTAL_VOTOS_NULOS"))


def totals(rows):
    """{(round, office, uf): {electorate, turnout, abstentions, valid, blank, null}}, with 'BR' sums."""
    out = {}
    for row in rows:
        off = br_tse.office(row.get("DS_CARGO"))
        if off not in STORED or not ordinary(row):
            continue
        rnd = int(row.get("NR_TURNO") or 1)
        for uf in ((row.get("SG_UF") or "").strip(), NATIONAL):
            got = out.setdefault((rnd, off, uf), {k: 0 for k, _c in TOTAL_COLUMNS})
            for k, col in TOTAL_COLUMNS:
                got[k] += br_tse._int(row.get(col) or row.get("QT_VOTOS_NULOS" if k == "null" else col))
    return out


def results(cands, seats, votes):
    """[row dicts for br_election_results], with the national ('BR') rows the
    page needs: the President's candidates, the Chamber's and the Senate's parties.

    consulta_cand lists a presidential candidacy once, under SG_UF 'BR';
    votacao_partido gives its votes per state (and 'ZZ', abroad). A state's
    presidential row carries no outcome (elected NULL); the national one the
    TSE's."""
    out = {}

    def add(rnd, off, uf, party, cand, number, v, n, full, fed, won, status):
        key = (rnd, off, uf, party, cand)
        got = out.get(key)
        if got:
            got["votes"] += v or 0
            got["seats"] += n or 0
            return
        out[key] = {"round": rnd, "office": off, "uf": uf, "party": party, "candidate": cand, "number": number,
                    "votes": v or 0, "seats": n or 0, "party_name": full, "federation": fed, "elected": won,
                    "status": status}

    for (rnd, off, uf, party), (v, number, full, fed) in sorted(votes.items()):
        if off in CANDIDATE_OFFICES:
            c = cands.get((rnd, off, NATIONAL if off == "president" else uf, number))
            name = c["name"] if c else "(party {0}: no candidacy in the TSE's file)".format(party)
            won = c["elected"] if c else 0
            fed = fed or (c["federation"] if c else "")
            if off == "president":
                add(rnd, off, uf, party, name, number, v, 0, full, fed, None, "")
                add(rnd, off, NATIONAL, party, name, number, v, 0, full, fed, won, c["status"] if c else "")
                out[(rnd, off, NATIONAL, party, name)]["seats"] = 1 if won == 1 else 0
            else:
                add(rnd, off, uf, party, name, number, v, 1 if won == 1 else 0, full, fed, won, c["status"] if c else "")
            continue
        n = seats.get((rnd, off, uf, party), 0)
        add(rnd, off, uf, party, "", "", v, n, full, fed, None, "")
        add(rnd, off, NATIONAL, party, "", "", v, n, full, fed, None, "")
    # seats a party won with no vote row (never in a complete file; kept rather than lost)
    for (rnd, off, uf, party), n in sorted(seats.items()):
        if off in CANDIDATE_OFFICES or (rnd, off, uf, party, "") in out:
            continue
        add(rnd, off, uf, party, "", "", 0, n, "", "", None, "")
        add(rnd, off, NATIONAL, party, "", "", 0, n, "", "", None, "")
    return list(out.values())


# -- storing ---------------------------------------------------------------------

def store_year(conn, year, cands, seats, rounds, generated, votes, tots, stamp):
    """Replace the year's rows with this read. Returns (rows, deputies elected)."""
    rows = results(cands, seats, votes)
    deputies = sum(n for (rnd, off, uf, _p), n in seats.items() if off == "federal_deputy")
    conn.execute("DELETE FROM br_election_results WHERE year = ?", (year,))
    conn.execute("DELETE FROM br_election_totals WHERE year = ?", (year,))
    for r in rows:
        conn.execute("INSERT INTO br_election_results (year, round, office, uf, party, candidate, number, votes, seats, "
                     "party_name, federation, elected, status, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                     (year, r["round"], r["office"], r["uf"], r["party"], r["candidate"], r["number"], r["votes"],
                      r["seats"], r["party_name"] or None, r["federation"] or None, r["elected"], r["status"] or None, stamp))
    for (rnd, off, uf), t in tots.items():
        conn.execute("INSERT INTO br_election_totals (year, round, office, uf, electorate, turnout, abstentions, valid, "
                     "blank, null_votes, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                     (year, rnd, off, uf, t["electorate"], t["turnout"], t["abstentions"], t["valid"], t["blank"],
                      t["null"], stamp))
    for rnd, (date, code) in sorted(rounds.items()):
        conn.execute("INSERT INTO br_elections (year, round, poll_date, election_code, generated, results_read, "
                     "first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(year, round) DO UPDATE SET "
                     "poll_date=excluded.poll_date, election_code=excluded.election_code, generated=excluded.generated, "
                     "results_read=excluded.results_read, last_seen=excluded.last_seen",
                     (year, rnd, date or None, code or None, generated or None, stamp, stamp, stamp))
    return len(rows), deputies


def touch(conn, stamp):
    """Re-stamp every stored year (a run that had nothing to read still read the config and saw them)."""
    conn.execute("UPDATE br_elections SET last_seen = ?", (stamp,))


# -- reading (the page) ------------------------------------------------------------

def _dicts(conn, sql, args=()):
    try:
        cur = conn.execute(sql, args)
    except Exception:                                       # noqa: BLE001 - table absent
        return []
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def years(conn):
    """{year: {round: poll_date}} newest first."""
    out = {}
    for r in _dicts(conn, "SELECT year, round, poll_date, results_read, generated FROM br_elections ORDER BY year DESC, round"):
        out.setdefault(r["year"], {})[r["round"]] = r
    return out


def seats_by_party(conn, year, office, uf=NATIONAL):
    """[(party, seats, votes)] most seats first (round 1: the Chamber and the Senate have no second round)."""
    rows = _dicts(conn, "SELECT party, SUM(seats) AS s, SUM(votes) AS v FROM br_election_results WHERE year = ? AND "
                        "round = 1 AND office = ? AND uf = ? AND candidate = '' GROUP BY party", (year, office, uf))
    return sorted(((r["party"], r["s"] or 0, r["v"] or 0) for r in rows), key=lambda x: (-x[1], -x[2], x[0]))


def candidates(conn, year, rnd, office, uf):
    """[row] most votes first."""
    return sorted(_dicts(conn, "SELECT * FROM br_election_results WHERE year = ? AND round = ? AND office = ? AND uf = ? "
                               "AND candidate != ''", (year, rnd, office, uf)), key=lambda r: -(r["votes"] or 0))


def governors(conn, year):
    """{uf: {'winner': row, 'round': 1|2, 'first': [rows], 'second': [rows]}}."""
    out = {}
    for uf, _n in br_tse.UFS:
        first = candidates(conn, year, 1, "governor", uf)
        second = candidates(conn, year, 2, "governor", uf)
        win = next((r for r in second if r["elected"] == 1), None) or next((r for r in first if r["elected"] == 1), None)
        if first or second:
            out[uf] = {"winner": win, "round": 2 if second else 1, "first": first, "second": second}
    return out


def total(conn, year, rnd, office, uf=NATIONAL):
    got = _dicts(conn, "SELECT * FROM br_election_totals WHERE year = ? AND round = ? AND office = ? AND uf = ?",
                 (year, rnd, office, uf))
    return got[0] if got else None
