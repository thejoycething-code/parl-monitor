"""What the store holds now, country by country and kind by kind: the
earliest and latest date and the row count, so the history backfill's report
can set "we hold from" beside "the source offers from" (23 October 2026:
Chris, "backfill everyone back to 2010").

Offline and read-only. A country's tables are found by their prefix
(<cc>_<suffix>) and sorted into the backfill's kinds by their suffix
(SUFFIX_KIND); the date column is the first of DATE_COLUMNS the table has.
The shared tables carrying a cc column, and the UK's own tables (which have
no prefix), are listed in SHARED and UK. A kind with no dated table shows
its row count only.
"""

from __future__ import annotations

import re

from src.history_backfill import KINDS

# (suffix pattern, kind), first match wins.
SUFFIX_KIND = (
    (r"(^|_)(divisions|votes|vote_days|ek_divisions|ek_votes|tallies|group_votes)$", "votes"),
    (r"(^|_)(members|mandates|mdb|mdb_terms|member_parties|affiliations|group_spells|"
     r"party_spells|senators|roster|fracties|offices)$", "members"),
    (r"(^|_)(questions|interpellations|pqs)$", "questions"),
    (r"(^|_)(speeches|debate_days|protocols|record_speeches|transcripts|hansard_files|"
     r"bill_debates|diario_reads)$", "speeches"),
    (r"(^|_)(bills|initiatives|iniciativas|dossiers|processes|businesses|vorgaenge|papers|"
     r"zaken|prints|items|ek_bills|documents|expedientes)$", "bills"),
    (r"(^|_)(committee\w*|cmte_\w+|committees)$", "committees"),
    (r"(^|_)(instruments|reg_acts|gazette_items|gazette_issues|fr_documents|slovlex)$",
     "secondary"),
    (r"(^|_)(petitions)$", "petitions"),
    (r"(^|_)(interests)$", "registers"),
)

DATE_COLUMNS = ("date", "dated", "voted_at", "datum", "introduced", "introduced_at",
                "submission_date", "first_date", "start_date", "mandate_from", "date_start",
                "date_joining", "start", "gestart", "making_date", "document_date",
                "publication_date", "last_date", "status_date")

# Shared tables: (table, cc column, date expression, kind, where).
SHARED = (
    ("sec_leg", "cc", "stage_date", "secondary", ""),
    ("country_petitions", "cc", "opened", "petitions", ""),
    ("mi_interests", "cc", "start", "registers", ""),
)

# The UK's tables (no prefix): (table, date expression, kind, where).
UK = (
    ("mp_events", "date", "votes", "kind='vote'"),
    ("cv_divisions", "date", "votes", ""),
    ("mp_events", "date", "questions", "kind='pq'"),
    ("mp_events", "date", "speeches", "kind='debate'"),
    ("hansard_sections", "date", "speeches", ""),
    ("bills_board", "last_update", "bills", ""),
    ("petitions", "closing_date", "petitions", ""),
    ("uk_petitions", "closing_date", "petitions", ""),
    ("member_interest", "registered", "registers", ""),
    ("members", None, "members", ""),
)

# Regional editions share a prefix with no country of their own; skipped.
NOT_COUNTRIES = {"mp", "pq", "api", "uk", "un", "sweep", "edition", "judge", "member",
                 "country", "gov", "govuk", "prov", "mxs", "uss", "aus", "ber", "brs", "atl",
                 "att", "arp", "esr", "plr", "mi", "ms", "cv", "dv", "dg", "vote", "session",
                 "stats", "regional", "looker", "campaign", "fundraising", "brief", "publish",
                 "pull", "source", "bill", "clause", "amendment", "appg", "committee",
                 "division", "discards", "edm", "evaluations", "editions", "gaps", "items",
                 "sitting", "stance", "upr", "hansard", "sec", "nic", "ve"}


def kind_of(table):
    if "_" not in table:
        return None
    suffix = table.split("_", 1)[1]
    for pat, kind in SUFFIX_KIND:
        if re.search(pat, suffix):
            return kind
    return None


def _columns(conn, table):
    return [r[1] for r in conn.execute("PRAGMA table_info('{0}')".format(table))]


# A date a source mistyped ('0202-11-04') is not the earliest record.
PLAUSIBLE = "(CASE WHEN {0} GLOB '19[5-9][0-9]*' OR {0} GLOB '20[0-9][0-9]*' THEN {0} END)"


def _span(conn, table, date_expr, where="", args=()):
    d = PLAUSIBLE.format(date_expr) if date_expr else None
    sql = "SELECT {0}, {1}, COUNT(*) FROM {2}{3}".format(
        "MIN({0})".format(d) if d else "NULL", "MAX({0})".format(d) if d else "NULL",
        table, " WHERE " + where if where else "")
    lo, hi, n = conn.execute(sql, args).fetchone()
    return (str(lo)[:10] if lo else None, str(hi)[:10] if hi else None, n)


def held(conn):
    """{(cc, kind): {'from': ISO|None, 'to': ISO|None, 'rows': n, 'tables': [..]}}."""
    out = {}

    def add(cc, kind, table, span):
        lo, hi, n = span
        if not n:
            return
        cur = out.setdefault((cc, kind), {"from": None, "to": None, "rows": 0, "tables": []})
        cur["rows"] += n
        cur["tables"].append(table)
        if lo and (cur["from"] is None or lo < cur["from"]):
            cur["from"] = lo
        if hi and (cur["to"] is None or hi > cur["to"]):
            cur["to"] = hi

    tables = [r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    for t in tables:
        if "_" not in t:
            continue
        cc = t.split("_", 1)[0]
        if len(cc) != 2 or cc in NOT_COUNTRIES:
            continue
        kind = kind_of(t)
        if not kind:
            continue
        cols = _columns(conn, t)
        col = next((c for c in DATE_COLUMNS if c in cols), None)
        add(cc, kind, t, _span(conn, t, col))
    present = set(tables)
    for table, ccol, date_expr, kind, where in SHARED:
        if table not in present:
            continue
        for (cc,) in conn.execute("SELECT DISTINCT {0} FROM {1}".format(ccol, table)).fetchall():
            w = "{0}=?".format(ccol) + (" AND " + where if where else "")
            add(cc, kind, table, _span(conn, table, date_expr, w, (cc,)))
    for table, date_expr, kind, where in UK:
        if table in present:
            add("uk", kind, table, _span(conn, table, date_expr, where))
    return out


def report(conn, plans=None):
    """Lines: cc, kind, held from/to/rows, then the plan's status and source."""
    plans = plans or {}
    have = held(conn)
    ccs = sorted({cc for cc, _ in have} | {cc for cc, _ in plans})
    lines = ["| cc | kind | we hold from | rows | source offers from | status | plan |",
             "|---|---|---|---|---|---|---|"]
    for cc in ccs:
        for kind in KINDS:
            h = have.get((cc, kind))
            p = plans.get((cc, kind))
            if not h and not p:
                continue
            lines.append("| {0} | {1} | {2} | {3} | {4} | {5} | {6} |".format(
                cc, kind, (h or {}).get("from") or ("-" if not h else "undated"),
                (h or {}).get("rows", 0), getattr(p, "history_from", "") or "-",
                getattr(p, "status", "-"), (getattr(p, "source", "") or "")[:70]))
    return lines
