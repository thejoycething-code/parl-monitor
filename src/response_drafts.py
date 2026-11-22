"""Drafted CitizenGO UK responses to open consultations and calls for evidence on our issues.

    from src import response_drafts as rd
    rd.open_calls(conn, today)        # what is open, soonest deadline first
    rd.pending(conn, today, limit)    # open calls with no draft yet
    rd.pages(conn, today)             # {file: Markdown} for the MCP (uk-responses/)

Chris, 22 November 2026: "Definitely build 2, this will be big for us." The
calendar (src/moments.py) already lists the GOV.UK consultations and the
select committees' calls for evidence on our issues; this drafts a response
to each, weeks before its deadline, through the free session judge
(tools/response_drafts.py, run weekly by jobs/bluesky-posts.sh), for Chris to
edit and submit. Nothing here submits anything.

What a call is:
  * consultation: govuk_docs with a closing date at least MIN_LEAD_DAYS away,
    on our issues (areas, never migration alone), not judged off our issues
    by the loose judge (loose_verdicts score 0).
  * evidence: committee_business kept on our issues with a written-evidence
    period open (open: true, or an end date at least MIN_LEAD_DAYS away).
A call is drafted once; a rejected or skipped one is never drafted again.
"""

from __future__ import annotations

import datetime
import json
import re

MIN_LEAD_DAYS = 3
HIDDEN = (11,)                       # migration: collated, never campaigned
MAX_TEXT = 3000


def _areas(raw):
    try:
        got = json.loads(raw) if str(raw or "").strip().startswith("[") else \
            [int(x) for x in re.findall(r"\d+", str(raw or ""))]
    except ValueError:
        return []
    return [a for a in got if isinstance(a, int) and a not in HIDDEN]


def _has(conn, table):
    return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (table,)).fetchone())


def _plain(text):
    return " ".join(re.sub(r"<[^>]+>", " ", text or "").split())


def _off_topic(conn):
    if not _has(conn, "loose_verdicts"):
        return set()
    return {r[0] for r in conn.execute("SELECT item FROM loose_verdicts WHERE score = 0")}


def open_calls(conn, today):
    """[{key, kind, title, body, closes, url, areas, text}] soonest deadline first (no deadline last)."""
    today = today if hasattr(today, "isoformat") else datetime.date.fromisoformat(str(today))
    floor = (today + datetime.timedelta(days=MIN_LEAD_DAYS)).isoformat()
    off = _off_topic(conn)
    out = []
    if _has(conn, "govuk_docs"):
        for path, title, kind, org, closing, url, areas, desc in conn.execute(
                "SELECT base_path, title, doc_type, organisation, closing_date, url, areas, description FROM govuk_docs "
                "WHERE closing_date >= ?", (floor,)):
            a = _areas(areas)
            if a and "consult" in (kind or "consultation") and "govuk_docs:" + path not in off:
                out.append({"key": "govuk:" + path, "kind": "consultation", "title": title, "body": org or "GOV.UK",
                            "closes": closing[:10], "url": url or "https://www.gov.uk" + path, "areas": a,
                            "text": _plain(desc)[:MAX_TEXT]})
    if _has(conn, "committee_business"):
        for bid, title, committee, house, periods, scope, areas, url in conn.execute(
                "SELECT id, title, committee, house, evidence_periods, scope, areas, url FROM committee_business "
                "WHERE kept = 1"):
            a = _areas(areas)
            if not a or "committee_business:{0}".format(bid) in off:
                continue
            try:
                periods = json.loads(periods or "[]")
            except ValueError:
                periods = []
            for p in periods:
                end = (p.get("end") or "")[:10] or None
                if (p.get("type") or "WrittenEvidence") != "WrittenEvidence":
                    continue
                if (end and end >= floor) or (not end and p.get("open")):
                    out.append({"key": "committee:{0}".format(bid), "kind": "evidence", "title": title,
                                "body": "{0} ({1})".format(committee, house) if committee else "a select committee",
                                "closes": end, "url": url or "https://committees.parliament.uk/work/{0}/".format(bid),
                                "areas": a, "text": _plain(scope)[:MAX_TEXT]})
                    break
    return sorted(out, key=lambda c: (c["closes"] is None, c["closes"] or "", c["title"]))


def pending(conn, today, limit):
    """Open calls never drafted (any status counts as drafted), soonest first."""
    from src import db
    conn.execute(db.RESPONSE_DRAFTS_SQL)
    have = {r[0] for r in conn.execute("SELECT key FROM response_drafts")}
    return [c for c in open_calls(conn, today) if c["key"] not in have][:limit]


def positions(areas):
    """CitizenGO's position on these areas, in the stance prompt's own words."""
    from src import stance
    text = stance.SYSTEM_PROMPT.split("CitizenGO's positions:", 1)[1].split("\n\n", 1)[0]
    return " ".join(text.split())


def context(call):
    from src import mp_brief
    lines = ["- kind: {0}".format({"consultation": "Government consultation",
                                    "evidence": "select committee call for written evidence"}[call["kind"]]),
             "- title: " + call["title"], "- from: " + call["body"],
             "- closes: " + (call["closes"] or "no deadline given"), "- link: " + call["url"],
             "- our issues on it: " + ", ".join(mp_brief._area(a) for a in call["areas"]),
             "- CitizenGO's positions (all areas; use only those on its issues): " + positions(call["areas"]),
             "- what it asks (the source's own words): " + (call["text"] or "not recorded: read the link")]
    return lines


def _file(key):
    return re.sub(r"[^a-z0-9]+", "-", key.lower()).strip("-")[:90] + ".md"


def pages(conn, today):
    """{file: Markdown}: index.md (every open call and its draft's status) and one page per draft."""
    from src import db
    conn.execute(db.RESPONSE_DRAFTS_SQL)
    drafts = {r[0]: r[1:] for r in conn.execute(
        "SELECT key, status, drafted_on, draft, title, url, closes, kind FROM response_drafts WHERE status != 'skipped'")}
    calls = open_calls(conn, today)
    out = {}
    idx = ["# Consultations and calls for evidence on our issues", "",
           "Open now, soonest deadline first, with our drafted response. Drafts until Chris approves and submits "
           "them; read one with get_response_draft and its key.", "",
           "| Closes | Kind | Title | Draft | Key |", "|---|---|---|---|---|"]
    for c in calls:
        d = drafts.get(c["key"])
        idx.append("| {0} | {1} | [{2}]({3}) | {4} | {5} |".format(
            c["closes"] or "open", c["kind"], c["title"].replace("|", "/"), c["url"],
            "{0}, {1}".format(d[0], d[1]) if d else "not yet drafted", c["key"]))
    if not calls:
        idx.append("| | | None open | | |")
    out["index.md"] = "\n".join(idx) + "\n"
    for key, (status, drafted_on, draft, title, url, closes, kind) in drafts.items():
        out[_file(key)] = "\n".join([
            "# {0}".format(title), "",
            "{0}, closes {1}. {2}. Key: {3}.".format("Consultation" if kind == "consultation" else "Call for evidence",
                                                    closes or "with no deadline given", url, key), "",
            "_Draft by the session judge on {0}, status: {1}. Check every fact against the source before submitting; "
            "lines marked [CHECK] need your input._".format(drafted_on, status), "", draft]) + "\n"
    return out
