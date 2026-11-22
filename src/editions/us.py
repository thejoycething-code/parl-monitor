"""The US Congress: a READER adapter over the us_* tables for the shared
country frameworks (19 October 2026): the countdown layout of the US edition
(src/country_countdown.py through tools/us_monitor.py) and the shared agenda
(src/agenda.py, src/agendas/us.py).

WHY A READER AND NOT AN EDITION. The US edition renders its own document
(tools/us_monitor.py, its own send path and DM); nothing here renders it.

ITEMS are the recorded votes on our ground (us_divisions, the store's own
classification; migration hidden), each carrying its bill's key as
`watch_key`, so a big date on a bill cites the last recorded vote on it.

TIMELINE_EXTRA adds what the agenda table cannot date:

  * THE HOUSE FLOOR LIST, by week: the Majority Leader's list never says
    which day a bill comes up, so its bills on our ground (by the bill's
    stored areas or the line's own words) or watched are "Week of 19 Oct"
    rows, never pinned to an invented day (us_schedule, kind 'floor',
    status 'listed', tools/us_schedule.py);
  * COMMENT PERIODS: Federal Register proposed rules and notices on our
    ground whose comment period closes inside the horizon
    (us_fr_documents.comments_close_on, tools/us_federal_register.py), as
    GOVT (or the agency's own name) rows, "comment period closes".

The watchlist is config/watchlist-us.yaml, keyed '<congress>/<type>/<number>'.
Read-only on the store.
"""

from __future__ import annotations

import datetime
import json

from src import agenda
from src import country_edition as ce

TYPE_LABEL = {"hr": "H.R.", "s": "S.", "hres": "H.Res.", "sres": "S.Res.", "hjres": "H.J.Res.",
              "sjres": "S.J.Res.", "hconres": "H.Con.Res.", "sconres": "S.Con.Res."}
TYPE_URL = {"hr": "house-bill", "s": "senate-bill", "hres": "house-resolution",
            "sres": "senate-resolution", "hjres": "house-joint-resolution",
            "sjres": "senate-joint-resolution", "hconres": "house-concurrent-resolution",
            "sconres": "senate-concurrent-resolution"}
CATEGORY = {"suspension": "floor list, under suspension of the rules", "rule": "floor list, under a rule",
            "may be considered": "floor list, may be considered"}


def bill_label(key):
    _c, btype, number = key.split("/")
    return "{0} {1}".format(TYPE_LABEL.get(btype, btype.upper()), number)


def bill_url(key):
    congress, btype, number = key.split("/")
    return "https://www.congress.gov/bill/{0}th-congress/{1}/{2}".format(
        congress, TYPE_URL.get(btype, btype), number)


def vote_url(r):
    if r["chamber"] == "senate":
        return ("https://www.senate.gov/legislative/LIS/roll_call_votes/vote{0}{1}/"
                "vote_{0}_{1}_{2:05d}.htm").format(r["congress"], r["session"], int(r["roll"] or 0))
    return "https://clerk.house.gov/Votes/{0}{1}".format((r["date"] or "????")[:4], r["roll"])


def items(conn, since, until, wl):
    out = []
    for r in ce.rows(conn, "SELECT * FROM us_divisions WHERE date > ? AND date <= ? ORDER BY date",
                     (since, until)):
        areas = ce.areas_of(r["areas"])
        watched = bool(r["bill_key"] and r["bill_key"] in wl)
        if not areas and not watched:
            continue
        tally = "Tally: {0} yea, {1} nay; {2}".format(r["yeas"] or 0, r["nays"] or 0,
                                                    (r["result"] or "?").lower())
        title = "{0} vote: {1}{2}".format("Senate" if r["chamber"] == "senate" else "House",
                                          ce.clean(r["question"]),
                                          " ({0})".format(r["legis_num"]) if r["legis_num"] else "")
        out.append(ce.vote("us", r["division_key"], r["date"], title, areas, r["tier"], watched,
                           [tally], url=vote_url(r), watch_key=r["bill_key"] or None))
    return out


def _monday(iso):
    d = datetime.date.fromisoformat(iso)
    return d - datetime.timedelta(days=d.weekday())


def floor_rows(conn, today, until, wl):
    """The House floor list's bills on our ground or watched, as pending
    "Week of" rows (see the module docstring)."""
    out = []
    first = _monday(today).isoformat()
    for r in ce.rows(conn, "SELECT s.*, b.title AS bill_title, b.areas AS bill_areas, b.tier AS bill_tier "
                           "FROM us_schedule s LEFT JOIN us_bills b ON b.bill_key = s.bill_key "
                           "WHERE s.kind = 'floor' AND s.chamber = 'house' AND s.status = 'listed' "
                           "AND s.week_of >= ? "
                           "AND s.week_of <= ? ORDER BY s.week_of, s.bill_key", (first, until)):
        areas = sorted(set(ce.areas_of(r["bill_areas"])) | set(ce.areas_of(r["own_areas"])))
        watched = r["bill_key"] in wl
        if not areas and not watched:
            continue
        d = datetime.date.fromisoformat(r["week_of"])
        # The Majority Leader's weekly schedule dates most items (tools/us_schedule.py,
        # 20 October 2026): the day, or "from" the day for "the balance of the week".
        day = r["date"] if "date" in r.keys() else None
        note = (r["day_note"] if "day_note" in r.keys() else None) or ""
        if day:
            dd = datetime.date.fromisoformat(day)
            label = "{0}{1} {2} {3}".format("From " if "BALANCE OF THE WEEK" in note.upper() else "",
                                            dd.strftime("%a"), dd.day, dd.strftime("%b"))
        else:
            label = "Week of {0} {1}".format(d.day, d.strftime("%b"))
        it = ce.item("us", "agenda", "floor:{0}:{1}".format(r["week_of"], r["bill_key"]), day or r["week_of"],
                     "{0} {1}".format(bill_label(r["bill_key"]), ce.clean(r["bill_title"] or r["text"])),
                     areas, r["bill_tier"], watched, url=bill_url(r["bill_key"]),
                     terms=r["matched_terms"], body=r["text"] or "",
                     watch_key=r["bill_key"] if watched else None)
        it.update(where="HOUSE", detail=CATEGORY.get(r["category"], "floor list"), keys=[r["bill_key"]],
                  running=True, running_label=label)
        out.append(it)
    return out


def comment_rows(conn, today, until, wl):
    """Federal Register comment periods on our ground closing today to `until`."""
    from src import country_countdown as ccd
    out = []
    for r in ce.rows(conn, "SELECT * FROM us_fr_documents WHERE comments_close_on >= ? AND "
                           "comments_close_on <= ? ORDER BY comments_close_on", (today, until)):
        areas = ce.areas_of(r["areas"])
        if not areas:
            continue
        try:
            agencies = [a for a in json.loads(r["agencies"] or "[]") if a]
        except (TypeError, ValueError):
            agencies = []
        it = ce.item("us", "agenda", "fr:" + str(r["document_number"]), r["comments_close_on"][:10],
                     r["title"], areas, r["tier"], False, url=r["comment_url"] or r["html_url"],
                     terms=r["matched_terms"], body=r["abstract"] or "")
        it.update(where=ccd.govt_tag(agencies[-1] if agencies else ""), deadline=True, keys=[],
                  detail="comment period closes ({0})".format((r["doc_type"] or "notice").lower()),
                  extra=", ".join(agencies) or None)
        out.append(it)
    return out


def timeline_extra(conn, today, until, wl):
    return floor_rows(conn, today, until, wl) + comment_rows(conn, today, until, wl)


COUNTRY = ce.Country(
    cc="us", name="United States", chamber="House and Senate", language="English",
    taxonomies=(("taxonomy.yaml", None),),
    items=items, flag=":flag-us:",
    week_ahead=agenda.week_ahead_fn("us"), ahead_note=agenda.ahead_note_fn("us"),
    members_note="Roll calls record every member's vote with the party at the vote.",
    coverage=("A reader for the shared frameworks (the countdown and the shared agenda); "
              "tools/us_monitor.py renders the edition.",),
    timeline_extra=timeline_extra,
)
