"""Drafted asks to persuadable members on live bills: the queue the free session judge fills, and the pages.

    from src import target_asks
    items = target_asks.pending(conn, chambers, today, limit)   # who still needs an ask
    target_asks.pages(conn, chambers)                           # {bill_id: Markdown} for the MCP

Chris, 22 November 2026 ("build 2"). A target list says whom to work on; an
ask says what to put to them. For each of the top persuadable members on a
live bill, the session judge (tools/target_asks.py through
tools/session_judge.sh, the plan allowance, never the paid API) drafts a short
email in CitizenGO's voice that starts from what the member has said or done
on the issue, taken only from the record given to it.

DRAFTS ONLY. Nothing here sends, posts or emails anything: Chris reads them
(the MCP's get_bill_targets with asks, or tools/target_asks.py --list) and
marks each approved or rejected. A rejected ask is never drafted again for
that member and bill; an approved one is the campaign team's to use.
"""

from __future__ import annotations

import datetime

from src import db

PER_BILL = 10                # the top of each list
REDRAFT_DAYS = 60            # a draft older than this is drafted again (the record moves)


def _has(conn, table):
    return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (table,)).fetchone())


def our_side(person_votes, title):
    """'oppose' or 'support' the bill, read from any vote on it whose verdict is known."""
    from src import mp_brief
    want = mp_brief._norm_title(title)[:30]
    for v in person_votes:
        if want and mp_brief._norm_title(v.get("bill")).startswith(want) and v.get("v") in ("good", "bad") \
                and "reading" in (v.get("stage") or "").lower():
            aye = (v.get("word") or "").lower().startswith(("aye", "content"))
            return "support" if aye == (v["v"] == "good") else "oppose"
    return None


def pending(conn, chambers, today, limit):
    """[(bill, person, openings)] needing an ask: the top PER_BILL persuadable on each live
    bill with no ask, or only a draft older than REDRAFT_DAYS; never a rejected one."""
    from src import mp_brief, target_outcomes
    conn.execute(db.TARGET_ASKS_SQL)
    today = today if hasattr(today, "isoformat") else datetime.date.fromisoformat(str(today))
    stale = (today - datetime.timedelta(days=REDRAFT_DAYS)).isoformat()
    have = {(b, m): (st, d) for b, m, st, d in conn.execute(
        "SELECT bill_id, member_id, status, drafted_on FROM target_asks")}
    weights = target_outcomes.learned_weights(conn)
    by_slug = {ch["slug"]: ch["people"] for ch in chambers}
    everyone = [p for ch in chambers for p in ch["people"]]
    out = []
    for bill in mp_brief.live_bills(conn):
        people = by_slug.get(mp_brief.HOUSE_SLUG[bill["house"].lower()])
        if not people:
            continue
        side = None
        for p in everyone:
            side = our_side(p.get("votes") or [], bill["title"])
            if side:
                break
        bill = dict(bill, side=side)
        persuadable, _allies = mp_brief.rank(bill, people, today, weights)
        for _score, p, ops, _w, _b in persuadable[:PER_BILL]:
            if not str(p.get("key", "")).isdigit():
                continue
            st = have.get((bill["bill_id"], int(p["key"])))
            if st and (st[0] != "draft" or st[1] > stale):
                continue
            out.append((bill, p, ops))
    return out[:max(0, limit)]


def context(bill, person, ops):
    """The record the drafter may use, as plain lines: nothing else is to be claimed."""
    from src import mp_brief
    issues = ", ".join(mp_brief._area(a) for a in bill["areas"])
    lines = ["- member: {0}, {1}, {2}".format(person.get("name"), person.get("party") or "party not recorded",
                                              person.get("seat") or "House of Lords"),
             "- bill: {0} ({1}, {2}); our issues on it: {3}".format(bill["title"], bill["house"],
                                                                   bill.get("stage") or "stage not recorded", issues),
             "- our position on the bill: {0}".format(
                 {"oppose": "we oppose it", "support": "we support it"}.get(bill.get("side"),
                                                                            "not stated: ask them to stand with us on " + issues)),
             "- where the bill applies: " + mp_brief.extent_note(bill.get("extent"))]
    for v in mp_brief.on_this_bill(person, bill["title"])[:4]:
        lines.append("- their vote on this bill: " + v)
    for _w, _k, s in ops[:4]:
        lines.append("- on the record: " + s)
    words = sorted(((d, st, item) for a, items in (person.get("words") or {}).items() if a in bill["areas"]
                    for d, st, item in items), key=lambda x: x[0], reverse=True)
    for d, st, item in words[:4]:
        lines.append("- their words, {0} ({1}, read as {2} us): {3}".format(
            item["date"], mp_brief.pol_label(item), "with" if st > 0 else "against", mp_brief._clip(item["line"], 240)))
    for q in (person.get("said") or [])[:2]:
        text, d, topic = (list(q) + [None, None, None])[:3]
        lines.append('- a quotation, {0}, {1}: "{2}"'.format(d, topic, mp_brief._clip(text, 300)))
    return lines


def pages(conn, chambers):
    """{bill_id: Markdown} of every non-rejected ask, for the MCP (uk-asks/)."""
    if not _has(conn, "target_asks"):
        return {}
    names = {str(p.get("key")): p for ch in chambers for p in ch["people"]}
    titles = {}
    if _has(conn, "bills_board"):
        titles = dict(conn.execute("SELECT bill_id, title FROM bills_board"))
    out = {}
    for bid, mid, ask, status, drafted in conn.execute(
            "SELECT bill_id, member_id, ask, status, drafted_on FROM target_asks WHERE status != 'rejected' "
            "ORDER BY bill_id, status, member_id"):
        p = names.get(str(mid), {})
        page = out.setdefault(bid, ["# Asks: {0}".format(titles.get(bid, "bill {0}".format(bid))), "",
                                    "_Drafted by the free session judge from the record alone. DRAFTS until Chris "
                                    "approves them: check every fact against the linked record before use._", ""])
        page += ["## {0} ({1}{2})".format(p.get("name") or "member {0}".format(mid), status,
                                          ", " + p["seat"] if p.get("seat") else ""),
                 "", "Drafted {0}. Member id {1}.".format(drafted, mid), "", ask.strip(), ""]
    return {bid: "\n".join(lines).rstrip() + "\n" for bid, lines in out.items()}
