"""Party summaries for the 5CA sheets (Chris, 14 November 2026: "Feel free to
build in party summaries giving up to date overviews and histories of parties
on our issues").

    overview(rows, party_of)       today's sheet, party by party
    history(conn, area, house)     each party's recorded votes on the area,
                                   year by year, with us and against us
    markdown(label, over, hist)    both, as a page

The handbook's 5CA carries party rows beside the members (the Campaigns
Brief: "Totals as a row, as the Brief does for a party"). A summary never
places anyone: it counts the members' own placements and votes.
"""

from __future__ import annotations

import collections
import json

from src import stance

# Labour (Co-op) MPs take the Labour whip: one party for the summary.
MERGE = {"Labour (Co-op)": "Labour"}


def norm(party):
    party = (party or "").strip() or "Unknown"
    return MERGE.get(party, party)


def overview(rows, party_of):
    """[{party, n, ++, +, 0, -, --, champions, opponents, with_pct, against_pct}],
    biggest party first. `rows`: stance.suggest_rows output; `party_of`:
    {member_id: party}."""
    out = {}
    for r in rows:
        p = norm(party_of.get(r["member_id"]))
        d = out.setdefault(p, {"party": p, "n": 0, "champions": 0, "opponents": 0,
                               **{c: 0 for c in stance.COLUMNS}})
        d["n"] += 1
        d[r["column"]] += 1
        if "LEADING OPPONENT" in (r.get("comments") or ""):
            d["opponents"] += 1
    for d in out.values():
        d["champions"] = d["++"]
        d["with_pct"] = round(100 * (d["++"] + d["+"]) / d["n"]) if d["n"] else 0
        d["against_pct"] = round(100 * (d["-"] + d["--"]) / d["n"]) if d["n"] else 0
    return sorted(out.values(), key=lambda d: (-d["n"], d["party"]))


def _party_on(spans, mid, date):
    for started, ended, party in spans.get(mid, ()):
        if (started or "") <= date <= (ended or "9999"):
            return party
    return None


def history(conn, area, house="Commons", since="2010-01-01"):
    """{party: {year: [with, against]}} over the members' directional votes on
    the area in `house` (party at the date of the vote, member_party)."""
    prefix = "div:c" if house == "Commons" else "div:l"
    spans = {}
    for mid, party, started, ended in conn.execute(
            "SELECT member_id, party, started, ended FROM member_party"):
        spans.setdefault(mid, []).append((started, ended, norm(party)))
    current = {r[0]: norm(r[1]) for r in conn.execute("SELECT id, party FROM members")}
    out = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
    for mid, date, ref, areas, value in conn.execute(
            "SELECT e.member_id, e.date, e.ref, e.areas, s.stance FROM mp_events e "
            "JOIN stance s ON s.ref = e.ref WHERE e.kind = 'vote' AND e.date >= ?", (since,)):
        if not value or not (ref or "").startswith(prefix):
            continue
        if area not in json.loads(areas or "[]"):
            continue
        party = _party_on(spans, mid, date) or current.get(mid) or "Unknown"
        out[party][date[:4]][0 if value > 0 else 1] += 1
    return {p: dict(y) for p, y in out.items()}


def markdown(label, over, hist, house="Commons", min_votes=20):
    lines = ["# {0}: parties in the {1}".format(label, house), "",
             "## Today", "",
             "| Party | Members | ++ | + | 0 | - | -- | With us | Against | Leading opponents |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for d in over:
        lines.append("| {party} | {n} | {pp} | {p} | {z} | {m} | {mm} | {with_pct}% | "
                     "{against_pct}% | {opponents} |".format(
                         pp=d["++"], p=d["+"], z=d["0"], m=d["-"], mm=d["--"], **d))
    lines += ["", "## Votes over the years", "",
              "Share of each party's recorded votes on this issue that went with us "
              "(votes with us / all directional votes). Parties with fewer than "
              "{0} such votes are left out.".format(min_votes), ""]
    years = sorted({y for p in hist.values() for y in p})
    keep = [p for p, ys in hist.items() if sum(a + b for a, b in ys.values()) >= min_votes]
    keep.sort(key=lambda p: -sum(a + b for a, b in hist[p].values()))
    if not keep or not years:
        lines.append("No recorded votes on this issue yet.")
        return "\n".join(lines) + "\n"
    lines.append("| Party | " + " | ".join(years) + " |")
    lines.append("|---|" + "---|" * len(years))
    for p in keep:
        cells = []
        for y in years:
            a, b = hist[p].get(y, (0, 0))
            cells.append("{0}% ({1}/{2})".format(round(100 * a / (a + b)), a, a + b) if a + b else "")
        lines.append("| {0} | {1} |".format(p, " | ".join(cells)))
    return "\n".join(lines) + "\n"
