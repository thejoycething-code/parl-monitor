"""Loose-match verdicts: the session judge's word on rows matched by a term.

The Parliament & Government pages (EDMs, statements, committees,
consultations, courts, SIs) take a row when src/filter.py finds one of our
terms in its title or text. A term is not a topic: "foster care" turns up in
a motion about tax credits, "abortion" in a list of NHS services. The Mini's
session judge (tools/loose_judge.py, on the plan through
tools/session_judge.sh, never the paid API; Chris, 27 October 2026, option 4)
reads each matched row once and scores it 0-3 into loose_verdicts. Pages call
verdicts() and hide a 0 behind a "show off-topic" switch; a row not yet
judged shows as before.

SOURCES says, per table, which rows a page shows (so which to judge), how to
read their title and text, and the date that orders the queue.
"""

from __future__ import annotations

import json

HIDDEN = (11,)                   # partner.HIDDEN_AREAS: migration, left off every page

# table: (key column, WHERE for the rows a page shows, title SQL, text SQL, date SQL)
SOURCES = {
    "edms": ("id", "areas NOT IN ('', '[]')", "title",
             "COALESCE(motion_text, '')", "date_tabled"),
    "statements": ("id", "areas NOT IN ('', '[]')", "title",
                   "COALESCE(department, '') || ': ' || COALESCE(excerpt, '')", "made"),
    "committee_business": ("id", "kept = 1", "title",
                           "COALESCE(committee, '') || ': ' || COALESCE(scope, '')", "open_date"),
    "committee_calls": ("id", "areas NOT IN ('', '[]')", "title",
                        "COALESCE(committees, '') || ': ' || COALESCE(scope, '')", "opened"),
    "uk_sis": ("id", "reason = 'taxonomy'", "name",           # an SI under a board Act stays regardless
               "'Made under: ' || COALESCE(acts, '') || '. Matched: ' || COALESCE(matched, '')", "laid"),
    "uksc_cases": ("case_id", "areas NOT IN ('', '[]')", "title",
                   "COALESCE(area_of_law, '') || ': ' || COALESCE(issue, '')", "date_of_issue"),
    "govuk_docs": ("base_path", "areas NOT IN ('', '[]')", "title",
                   "COALESCE(organisation, '') || ' (' || COALESCE(doc_type, '') || '): ' || "
                   "COALESCE(NULLIF(excerpt, ''), description, '')", "public_updated_at"),
}


def item_id(table, key):
    return "{0}:{1}".format(table, key)


def verdicts(conn):
    """{item id: (score, why)}; empty when the table is not there yet."""
    try:
        return {r[0]: (r[1], r[2] or "") for r in conn.execute("SELECT item, score, why FROM loose_verdicts")}
    except Exception:
        return {}


def off_topic(found, table, key):
    """True when the judge scored this row 0."""
    got = found.get(item_id(table, key))
    return bool(got) and got[0] == 0


def set_aside(found, table, key, hidden, title, url):
    """True, noting (title, url, why) in `hidden` when a list is passed, when
    the judge scored this row 0; the caller then leaves it off the page."""
    if not off_topic(found, table, key):
        return False
    if hidden is not None:
        hidden.append((title, url, found[item_id(table, key)][1]))
    return True


def areas(raw):
    try:
        got = json.loads(raw or "[]")
    except ValueError:
        return []
    return got if isinstance(got, list) else [got]


def hidden_html(hidden, noun="item", plural=None):
    """The page's footnote for rows judged off our issues: closed by default,
    each with its link and the judge's reason, so nothing is lost unseen.
    `hidden` is [(title, url, why)]."""
    if not hidden:
        return ""
    from html import escape as e
    n = len(hidden)
    items = "".join(
        '<li><a href="{0}" target="_blank" rel="noopener">{1} ↗</a>{2}</li>'.format(
            e(u or "#"), e(t or "(untitled)"), ' <span>{0}</span>'.format(e(w)) if w else "")
        for t, u, w in hidden)
    return ('<details class="lj-off" style="margin:1rem 0;background:#fff;border-radius:14px;box-shadow:0 1px 3px #2B2F3314;'
            'padding:.7rem 1rem;font-size:.84rem;color:#3A4048"><summary style="cursor:pointer;font-weight:700;color:#2F6FE0">'
            'Show {0} {1}{2} judged off our issues</summary>'
            '<p style="color:#5F6670;margin:.5rem 0">These matched one of our search terms, but the weekly judge read them and '
            'found they are not about our issues, so they are left out above.</p>'
            '<ul style="margin:.3rem 0 0;padding-left:1.1rem;line-height:1.6">{3}</ul></details>').format(
                n, e(noun if n == 1 else plural or noun + "s"), "", items)
