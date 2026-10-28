"""Decisions needed: the block under Top lines that stops a question recurring.

Christopher, 2026-09-07: "Build the decisions block." Two why-lines in
Edition 6 said a supporter response was "still an open decision", one of
them for the second week. A why-line can flag a decision; it cannot carry
an owner or a date, so the same sentence returns every Monday until
someone happens to act. config/decisions.yaml holds the owner and the
decide-by date; this module pairs the log with the week's items and
renders both the logged decisions (counting down, marking overdue) and
any why-line that calls something an open decision WITHOUT a log entry --
so the recurrence is made visible, never quietly accepted.
"""

from __future__ import annotations

import datetime
import os
import re

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "config", "decisions.yaml")

# The phrasings the judge and the reviewer use for "nobody has decided yet".
OPEN_PHRASE = re.compile(
    r"open decision|still to (be )?decide|yet to (be )?decide|undecided|"
    r"decision (is )?(still )?pending|not yet decided|awaits a decision",
    re.IGNORECASE)
SHOW_DECIDED_DAYS = 14

# DRAFT LOGS (23 October 2026, Chris: "Draft the decisions logs for me"). A
# log Claude drafted from the record for Chris to review carries a top-level
# `draft: true` (and the header DRAFT_HEADER); an entry appended to a live
# log for review carries its own `draft: true`. A draft is never confirmed:
# a draft log that also says `confirmed` is refused. Draft entries may add
# the review keys below to the schema; the country home labels them, and an
# edition's block leaves them out (render) until Chris confirms them.
# An entry Chris has answered carries `draft: false` and stays out of the
# file's draft (28 October 2026: he answered every open question on the
# decisions page; the entries Claude drafted as already decided await his
# review, so the files stay drafts).
DRAFT_HEADER = "# DRAFT for Chris's review"
DRAFT_KEYS = ("options", "recommended", "reason", "source", "draft")


def _read(path):
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def meta(path=PATH):
    """{"draft": bool, "drafted": "YYYY-MM-DD" or None} for a log file."""
    cfg = _read(path)
    return {"draft": bool(cfg.get("draft")), "drafted": _iso(cfg.get("drafted"))}


def load(path=PATH):
    cfg = _read(path)
    file_draft = bool(cfg.get("draft"))
    if file_draft and cfg.get("confirmed"):
        raise ValueError("decisions log: a draft cannot also be confirmed")
    out = []
    for d in cfg.get("decisions") or []:
        if not d.get("id") or not d.get("decision"):
            raise ValueError("decisions.yaml: every entry needs an id and a decision")
        if file_draft and d.get("draft") is not False:
            d = dict(d, draft=True)
        out.append(d)
    return out


def _iso(value):
    if isinstance(value, datetime.date):
        return value.isoformat()
    return str(value)[:10] if value else None


def collect(log, mentions, week_commencing, today=None):
    """-> {"open": [...], "decided": [...], "unlogged": [...]}.

    `mentions` are (title, why) pairs for the items the edition renders;
    a why-line matching OPEN_PHRASE whose title matches no log entry's
    `about` is unlogged. `today` defaults to week_commencing, so a
    re-render of an old edition counts down from its own Monday.
    """
    today = today or datetime.date.fromisoformat(week_commencing)
    open_rows, decided_rows = [], []
    for d in log:
        row = dict(d)
        row["decide_by"] = _iso(d.get("decide_by"))
        row["decided_on"] = _iso(d.get("decided_on"))
        row["opened"] = _iso(d.get("opened"))
        if (d.get("status") or "open") == "decided":
            if row["decided_on"]:
                age = (today - datetime.date.fromisoformat(row["decided_on"])).days
                if age <= SHOW_DECIDED_DAYS:
                    decided_rows.append(row)
            continue
        if row["decide_by"]:
            left = (datetime.date.fromisoformat(row["decide_by"]) - today).days
            row["days_left"] = left
            row["overdue"] = left < 0
        else:
            row["days_left"] = None
            row["overdue"] = False
        open_rows.append(row)
    open_rows.sort(key=lambda r: (r["days_left"] is None, r["days_left"] or 0))

    abouts = [(d.get("about") or "").lower() for d in log if d.get("about")]
    unlogged, seen = [], set()
    for title, why in mentions or []:
        if not why or not OPEN_PHRASE.search(why):
            continue
        t = (title or "").lower()
        if any(a and a in t for a in abouts):
            continue
        key = t[:80]
        if key in seen:
            continue
        seen.add(key)
        unlogged.append({"title": title, "why": why})
    return {"open": open_rows, "decided": decided_rows, "unlogged": unlogged}


def _status(row):
    if row["days_left"] is None:
        return "no date set"
    if row["overdue"]:
        n = -row["days_left"]
        return "**OVERDUE by {0} day{1}**".format(n, "" if n == 1 else "s")
    if row["days_left"] == 0:
        return "**today**"
    return "{0} day{1} left".format(row["days_left"], "" if row["days_left"] == 1 else "s")


def _drafts_line(n):
    return ("{0} draft {1} Chris's review in the decisions log (docs/decisions-review-2026-10-23.md); "
            "not shown until confirmed.".format(n, "entry awaits" if n == 1 else "entries await"))


def render(rows):
    """Markdown for the block, or None when there is nothing to decide.

    Draft entries (awaiting Chris's review) are left out of the edition and
    counted in one line, so an unconfirmed question is never presented as a
    decision the edition is waiting on."""
    if rows:
        drafts = sum(1 for k in ("open", "decided") for r in rows[k] if r.get("draft"))
        rows = dict(rows, open=[r for r in rows["open"] if not r.get("draft")],
                    decided=[r for r in rows["decided"] if not r.get("draft")])
    else:
        drafts = 0
    if not rows or not (rows["open"] or rows["decided"] or rows["unlogged"]):
        return None if not drafts else (
            "## Decisions needed\n\n*{0}*\n".format(_drafts_line(drafts)))
    out = ["## Decisions needed", ""]
    if rows["open"]:
        out.append("| Decision | Owner | Decide by | Status |")
        out.append("|---|---|---|---|")
        for r in rows["open"]:
            out.append("| {0} | {1} | {2} | {3} |".format(
                (r["decision"] or "").replace("|", "/"),
                r.get("owner") or "*unassigned*", r["decide_by"] or "*none*", _status(r)))
        out.append("")
    if rows["decided"]:
        out.append("*Decided since last edition:*")
        for r in rows["decided"]:
            out.append("- {0} — **{1}** ({2}{3})".format(
                r["decision"], r.get("outcome") or "decided", r["decided_on"],
                ", " + r["owner"] if r.get("owner") else ""))
        out.append("")
    if rows["unlogged"]:
        out.append("*Called an open decision this week but not yet logged in config/decisions.yaml "
                   "(needs an owner and a date):*")
        for u in rows["unlogged"]:
            out.append("- {0}".format(u["title"]))
        out.append("")
    if drafts:
        out.append("*{0}*".format(_drafts_line(drafts)))
        out.append("")
    return "\n".join(out)
