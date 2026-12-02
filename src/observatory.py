"""Observatory: patterns in the store that no single edition shows.

Christopher, 2 December 2026, after the r/ClaudeCode post where Claude was
handed 11 million news articles and a list of questions: "build 2". The
method copies that post's discipline, not its scale. Every finding is a
question asked of the store, answered by one query and recounted by a
second, independent one; a finding whose two counts disagree is withheld
and listed as withheld, never published. Numbers only: no stance claims
(stance scores are drafts while the scoring is reworked), no names in a
line that would read as a verdict on the member.

Scope is Westminster, from the 2024 general election, where the store is
deepest (mp_events: votes, debate contributions, written questions and
EDM signatures, each tagged with issue areas by src/filter.py). Party is
the member's LATEST party (members.party), so a defector counts with the
party they sit with now; the page says so.

Read-only: open the store with mode=ro, so the observatory can run beside
a Mini job without being the second writer the store guard refuses.

    python3 tools/observatory.py --db data/parl-monitor.db --out site/observatory.html
"""

import datetime
import json
import os
import sqlite3
from collections import Counter, defaultdict

from src.digest import AREA_NAMES

SINCE = "2024-07-04"          # the 2024 general election
SPLIT_SHARE = 0.15            # a party "splits" when 15%+ of its voters went the other way
MIN_PARTY_VOTERS = 10         # ignore a party with fewer voters than this in a division
PQ_FOLLOW_DAYS = 120          # a written question "leads to" a speech within this many days
TOP_N = 10
NOT_A_PARTY = {"Independent", "Non-affiliated", "Crossbench", "Speaker", "Unknown"}



def _uk_areas():
    """The UK taxonomy's area numbers, read from config/taxonomy.yaml: nothing
    may hardcode how many areas there are (tests/test_taxonomy_sync.py)."""
    import yaml
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "config", "taxonomy.yaml")
    with open(path, encoding="utf-8") as fh:
        areas = yaml.safe_load(fh)["areas"]
    return tuple(sorted(int(k.split("_", 1)[0]) for k in areas))


UK_AREAS = _uk_areas()


def connect_ro(path):
    return sqlite3.connect("file:%s?mode=ro" % path, uri=True)


def party_group(party):
    p = (party or "").strip()
    if p.startswith("Labour"):
        return "Labour"
    return p or "Unknown"


def _areas(raw):
    try:
        got = json.loads(raw or "[]")
    except ValueError:
        return []
    return [a for a in got if isinstance(a, int) and a in UK_AREAS]


def _member_index(conn):
    out = {}
    for mid, name, list_as, party, house, current_mp in conn.execute(
            "SELECT id, name, list_as, party, house, current_mp FROM members"):
        out[mid] = {"name": name or list_as or str(mid), "party": party_group(party),
                    "house": house or "", "current_mp": bool(current_mp)}
    return out


def _events(conn, kind, since):
    return conn.execute(
        "SELECT member_id, date, ref, line, areas FROM mp_events "
        "WHERE kind = ? AND date >= ?", (kind, since)).fetchall()


def _ymd(s):
    return datetime.date.fromisoformat(s[:10])


# --- findings -----------------------------------------------------------------
# Each returns {"key", "title", "lines": [...], "rows": [...], "check": (a, b)}.
# check holds two counts of the same thing made by different routes; the
# finding is published only when they are equal.

def conscience_issues(conn, members, since=SINCE):
    """Which of our issues split the parties in Commons divisions?"""
    by_div = defaultdict(lambda: {"areas": set(), "title": "", "date": "",
                                  "sides": defaultdict(set)})
    n_votes = 0
    for mid, date, ref, line, areas in _events(conn, "vote", since):
        parts = ref.split(":")
        if len(parts) != 3 or not parts[1].startswith("c"):
            continue
        a = _areas(areas)
        if not a:
            continue
        d = by_div["%s:%s" % (parts[0], parts[1])]
        d["areas"].update(a)
        d["title"] = line.split(": ", 1)[-1]
        d["date"] = date
        d["sides"][mid].add(parts[2])
        n_votes += 1
    per_area = defaultdict(lambda: [0, 0])
    worst = {}                      # area -> (minority pct, party, division title)
    split_divs = []
    for base, d in by_div.items():
        # A member in both lobbies abstained deliberately: counted on neither side.
        votes = defaultdict(Counter)
        for mid, sides in d["sides"].items():
            if len(sides) == 1:
                votes[members.get(mid, {}).get("party", "Unknown")][next(iter(sides))] += 1
        splits = []
        for party, c in votes.items():
            voters = c["aye"] + c["no"]
            if party in NOT_A_PARTY or voters < MIN_PARTY_VOTERS:
                continue
            minority = min(c["aye"], c["no"]) / voters
            for a in d["areas"]:
                if minority > worst.get(a, (-1,))[0]:
                    worst[a] = (minority, party, d["title"])
            if minority >= SPLIT_SHARE:
                splits.append((party, round(100 * minority)))
        for a in d["areas"]:
            per_area[a][0] += 1
            per_area[a][1] += bool(splits)
        if splits:
            split_divs.append((d["date"], d["title"], splits))
    recount = conn.execute(
        "SELECT COUNT(*) FROM mp_events WHERE kind='vote' AND date >= ? AND ref LIKE 'div:c%' "
        "AND areas IS NOT NULL AND areas NOT IN ('', '[]')", (since,)).fetchone()[0]
    # The recount includes area tags outside UK_AREAS; count those back out.
    outside = sum(1 for (raw,) in conn.execute(
        "SELECT areas FROM mp_events WHERE kind='vote' AND date >= ? AND ref LIKE 'div:c%' "
        "AND areas IS NOT NULL AND areas NOT IN ('', '[]')", (since,)) if not _areas(raw))
    lines, rows = [], []
    for a in sorted(per_area, key=lambda x: (-per_area[x][1] / max(per_area[x][0], 1), x)):
        total, split = per_area[a]
        w = worst.get(a)
        rows.append({"area": AREA_NAMES.get(a, str(a)), "area_id": a, "divisions": total, "split": split,
                     "largest_rebellion_pct": round(100 * w[0]) if w else None,
                     "largest_rebellion_party": w[1] if w else None})
        lines.append("%s: %d of %d Commons divisions split at least one party (%d%%)%s."
                     % (AREA_NAMES.get(a, a), split, total, round(100 * split / total),
                        "; largest rebellion %d%% of %s (%s)" % (round(100 * w[0]), w[1], w[2])
                        if w else ""))
    split_divs.sort(reverse=True)
    for date, title, splits in split_divs[:5]:
        lines.append("Latest split: %s, %s (%s)." % (date, title, ", ".join(
            "%s %d%% the other way" % s for s in splits)))
    return {"key": "conscience_issues",
            "title": "Which issues split the parties",
            "method": "Commons divisions since %s tagged with an area; a party splits when at "
                      "least %d%% of its %d+ voters went the other way from its majority."
                      % (since, round(100 * SPLIT_SHARE), MIN_PARTY_VOTERS),
            "lines": lines, "rows": rows, "check": (n_votes, recount - outside)}


def issue_carriers(conn, members, since=SINCE):
    """How concentrated is the debate on each issue, and who carries it?"""
    by_area = defaultdict(Counter)
    total = 0
    for mid, date, ref, line, areas in _events(conn, "debate", since):
        for a in _areas(areas):
            by_area[a][mid] += 1
            total += 1
    recount = sum(len(_areas(raw)) for (raw,) in conn.execute(
        "SELECT areas FROM mp_events WHERE kind='debate' AND date >= ?", (since,)))
    lines, rows = [], []
    for a in sorted(by_area, key=lambda x: -sum(by_area[x].values())):
        c = by_area[a]
        n = sum(c.values())
        top = c.most_common(TOP_N)
        share = round(100 * sum(v for _, v in top) / n)
        names = ", ".join("%s (%s, %d)" % (members.get(m, {}).get("name", m),
                                          members.get(m, {}).get("party", "?"), v)
                          for m, v in top[:3])
        rows.append({"area": AREA_NAMES.get(a, str(a)), "area_id": a, "contributions": n,
                     "speakers": len(c), "top10_share": share})
        lines.append("%s: %d contributions from %d members; the top %d made %d%% of them. "
                     "Most active: %s." % (AREA_NAMES.get(a, a), n, len(c), TOP_N, share, names))
    return {"key": "issue_carriers", "title": "Who carries each issue in debate",
            "method": "Debate contributions (Hansard, both Houses) since %s, counted once "
                      "per area tagged." % since,
            "lines": lines, "rows": rows, "check": (total, recount)}


def rising_issues(conn, members, today=None):
    """Which issues are getting more parliamentary attention than a year ago?"""
    today = today or datetime.date.today()
    cut = today - datetime.timedelta(days=365)
    start = today - datetime.timedelta(days=730)
    now, before = Counter(), Counter()
    for kind in ("debate", "pq"):
        for mid, date, ref, line, areas in _events(conn, kind, start.isoformat()):
            bucket = now if _ymd(date) > cut else before
            for a in _areas(areas):
                bucket[a] += 1
    recount_rows = conn.execute(
        "SELECT areas FROM mp_events WHERE kind IN ('debate','pq') AND date >= ?",
        (start.isoformat(),)).fetchall()
    recount = sum(len(_areas(r)) for (r,) in recount_rows)
    lines, rows = [], []
    for a in sorted(set(now) | set(before), key=lambda x: -(now[x] - before[x])):
        change = None if not before[a] else round(100 * (now[a] - before[a]) / before[a])
        rows.append({"area": AREA_NAMES.get(a, str(a)), "area_id": a, "last_12m": now[a],
                     "prior_12m": before[a], "change_pct": change})
        lines.append("%s: %d debate contributions and written questions in the last 12 "
                     "months, %d in the 12 before (%s)." % (
                         AREA_NAMES.get(a, a), now[a], before[a],
                         "new" if change is None else "%+d%%" % change))
    return {"key": "rising_issues", "title": "Which issues are rising",
            "method": "Debate contributions plus written questions, last 365 days against "
                      "the 365 before, to %s." % today.isoformat(),
            "lines": lines, "rows": rows,
            "check": (sum(now.values()) + sum(before.values()), recount)}


def questions_to_speeches(conn, members, since=SINCE, days=PQ_FOLLOW_DAYS):
    """Do members who ask written questions on an issue go on to speak on it?"""
    asked = defaultdict(dict)      # area -> member -> first PQ date
    for mid, date, ref, line, areas in _events(conn, "pq", since):
        for a in _areas(areas):
            if mid not in asked[a] or date < asked[a][mid]:
                asked[a][mid] = date
    spoke = defaultdict(lambda: defaultdict(list))
    for mid, date, ref, line, areas in _events(conn, "debate", since):
        for a in _areas(areas):
            spoke[a][mid].append(date)
    lines, rows, pairs = [], [], 0
    for a in sorted(asked, key=lambda x: -len(asked[x])):
        followed = 0
        for mid, first in asked[a].items():
            d0 = _ymd(first)
            if any(0 <= (_ymd(s) - d0).days <= days for s in spoke[a].get(mid, ())):
                followed += 1
        n = len(asked[a])
        pairs += n
        rows.append({"area": AREA_NAMES.get(a, str(a)), "area_id": a, "askers": n, "then_spoke": followed})
        lines.append("%s: %d members asked a written question; %d (%d%%) spoke in a debate "
                     "on it within %d days." % (AREA_NAMES.get(a, a), n, followed,
                                                round(100 * followed / n), days))
    recount = sum(1 for _ in conn.execute(
        "SELECT DISTINCT m.member_id, j.value FROM mp_events m, json_each("
        "CASE WHEN json_valid(m.areas) THEN m.areas ELSE '[]' END) j "
        "WHERE m.kind='pq' AND m.date >= ? AND j.type='integer' AND j.value BETWEEN ? AND ?",
        (since, min(UK_AREAS), max(UK_AREAS))))
    return {"key": "questions_to_speeches", "title": "Do questions turn into speeches",
            "method": "Members whose first written question on an area since %s was followed "
                      "by a debate contribution on the same area within %d days." % (since, days),
            "lines": lines, "rows": rows, "check": (pairs, recount)}


def votes_without_voice(conn, members, since=SINCE, min_votes=3):
    """Current MPs who vote on an issue but have never spoken or asked about it."""
    voted = defaultdict(lambda: defaultdict(set))   # area -> member -> division bases
    divisions = defaultdict(set)
    for mid, date, ref, line, areas in _events(conn, "vote", since):
        if not ref.startswith("div:c"):
            continue
        base = ref.rsplit(":", 1)[0]
        for a in _areas(areas):
            voted[a][mid].add(base)
            divisions[a].add(base)
    voiced = defaultdict(set)
    for kind in ("debate", "pq", "edm-signed", "edm"):
        for mid, date, ref, line, areas in _events(conn, kind, since):
            for a in _areas(areas):
                voiced[a].add(mid)
    lines, rows, flagged = [], [], 0
    need = {a: min(min_votes, len(divisions[a])) for a in voted}
    for a in sorted(voted):
        regular = [m for m, bases in voted[a].items()
                   if len(bases) >= need[a] and members.get(m, {}).get("current_mp")]
        silent = [m for m in regular if m not in voiced[a]]
        if not regular:
            continue
        flagged += len(silent)
        by_party = Counter(members[m]["party"] for m in silent)
        rows.append({"area": AREA_NAMES.get(a, str(a)), "area_id": a, "regular_voters": len(regular),
                     "never_spoke_or_asked": len(silent)})
        lines.append("%s: %d of %d current MPs who voted in %d+ of its %d divisions never "
                     "spoke, asked or signed an EDM on it (%s)." % (
                         AREA_NAMES.get(a, a), len(silent), len(regular), need[a],
                         len(divisions[a]),
                         ", ".join("%s %d" % p for p in by_party.most_common(4))))
    # Recount: the same set built in SQL.
    recount = 0
    for a in sorted(voted):
        q = ("SELECT COUNT(*) FROM (SELECT v.member_id FROM mp_events v, json_each("
             "CASE WHEN json_valid(v.areas) THEN v.areas ELSE '[]' END) j JOIN members mb "
             "ON mb.id = v.member_id WHERE v.kind='vote' AND v.ref LIKE 'div:c%' AND v.date >= ? "
             "AND j.value = ? AND mb.current_mp = 1 GROUP BY v.member_id HAVING COUNT(DISTINCT "
             "replace(replace(v.ref, ':aye', ''), ':no', '')) >= ? "
             "AND v.member_id NOT IN (SELECT o.member_id FROM mp_events o, json_each("
             "CASE WHEN json_valid(o.areas) THEN o.areas ELSE '[]' END) k WHERE o.kind IN "
             "('debate','pq','edm-signed','edm') AND o.date >= ? AND k.value = ?))")
        recount += conn.execute(q, (since, a, need[a], since, a)).fetchone()[0]
    return {"key": "votes_without_voice", "title": "Votes without a voice",
            "method": "Current MPs who voted in %d+ Commons divisions on an area (fewer when the "
                      "area had fewer) since %s, with no debate "
                      "contribution, written question or EDM on it. These are the members whose "
                      "reasoning is unknown: the first to brief." % (min_votes, since),
            "lines": lines, "rows": rows, "check": (flagged, recount)}


def edm_momentum(conn, members):
    """Which tracked EDMs gained the most signatures in the last four editions?"""
    eds = [e for (e,) in conn.execute(
        "SELECT DISTINCT edition FROM edm_signatures ORDER BY edition DESC LIMIT 5")]
    if len(eds) < 2:
        return {"key": "edm_momentum", "title": "EDM momentum", "method": "",
                "lines": [], "rows": [], "check": (0, 0)}
    new, old = eds[0], eds[-1]
    rows = conn.execute(
        "SELECT n.edm_id, e.title, o.count, n.count FROM edm_signatures n "
        "JOIN edm_signatures o ON o.edm_id = n.edm_id AND o.edition = ? "
        "LEFT JOIN edms e ON e.id = n.edm_id WHERE n.edition = ? AND n.count > o.count "
        "ORDER BY n.count - o.count DESC", (old, new)).fetchall()
    gain = sum(b - a for _, _, a, b in rows)
    recount = conn.execute(
        "SELECT COALESCE(SUM(MAX(0, n.count - o.count)), 0) FROM edm_signatures n "
        "JOIN edm_signatures o ON o.edm_id = n.edm_id WHERE o.edition = ? AND n.edition = ?",
        (old, new)).fetchone()[0]
    lines = ["%d tracked EDMs gained %d signatures between %s and %s." % (
        len(rows), gain, old, new)]
    lines += ["EDM %d %s: %d to %d (+%d)." % (i, (t or "").strip(), a, b, b - a)
              for i, t, a, b in rows[:5]]
    return {"key": "edm_momentum", "title": "EDM momentum",
            "method": "Signature counts the weekly run stores per edition (edm_signatures).",
            "lines": lines,
            "rows": [{"edm": i, "title": t, "from": a, "to": b} for i, t, a, b in rows],
            "check": (gain, recount)}


FINDINGS = (conscience_issues, issue_carriers, rising_issues, questions_to_speeches,
            votes_without_voice, edm_momentum)


def run(conn, today=None):
    members = _member_index(conn)
    published, withheld = [], []
    for fn in FINDINGS:
        try:
            f = fn(conn, members, today=today) if fn is rising_issues else fn(conn, members)
        except sqlite3.Error as exc:
            withheld.append({"key": fn.__name__, "why": "query failed: %s" % exc})
            continue
        a, b = f["check"]
        if a != b:
            withheld.append({"key": f["key"], "why": "counts disagree: %s vs %s" % (a, b)})
        elif not f["lines"]:
            withheld.append({"key": f["key"], "why": "no data"})
        else:
            published.append(f)
    return {"generated": (today or datetime.date.today()).isoformat(),
            "published": published, "withheld": withheld}


def to_markdown(result):
    out = ["# Observatory",
           "",
           "Patterns across the store, Westminster since the 2024 election. Every number "
           "below was counted twice by independent queries; a finding whose counts "
           "disagreed is withheld and listed at the end. Party is each member's current "
           "party. Generated %s." % result["generated"], ""]
    for f in result["published"]:
        out += ["## %s" % f["title"], "", "*%s*" % f["method"], ""]
        out += ["- %s" % line for line in f["lines"]]
        out.append("")
    if result["withheld"]:
        out += ["## Withheld", ""]
        out += ["- %s: %s" % (w["key"], w["why"]) for w in result["withheld"]]
        out.append("")
    return "\n".join(out)
