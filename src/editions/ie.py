"""Ireland: a READER adapter over the ie_* tables for the shared country
frameworks (19 October 2026): the countdown layout of the Irish edition
(src/country_countdown.py through tools/ie_monitor.py) and the shared agenda
(src/agenda.py, src/agendas/ie.py; tools/country_agenda.py ie classifies its
points with this adapter's taxonomy and watchlist).

WHY A READER AND NOT AN EDITION. The Irish edition renders its own document
(tools/ie_monitor.py, its own send path and DM); this module does not render
it and is not in src/edition_review.OWN.

ITEMS are the recorded divisions on our ground (ie_divisions, the store's own
classification; migration hidden), each keyed by its division and carrying
its bill's key as `watch_key`, so a big date on a bill can cite the last
recorded vote on that bill (src/country_countdown.context_for). The
watchlist is config/watchlist-ie.yaml, keyed '<year>/<number>' as ie_bills.

Read-only on the store.
"""

from __future__ import annotations

from src import agenda
from src import courts
from src import country_edition as ce

CHAMBER = {"dail": "Dáil", "seanad": "Seanad", "committee": "Committee"}


def items(conn, since, until, wl):
    out = []
    for r in ce.rows(conn, "SELECT * FROM ie_divisions WHERE date > ? AND date <= ? ORDER BY date",
                     (since, until)):
        areas = ce.areas_of(r["areas"])
        watched = bool(r["bill_key"] and r["bill_key"] in wl)
        if not areas and not watched:
            continue
        tally = "Tally: {0} Tá, {1} Níl, {2} Staon; {3}".format(
            r["ta"] or 0, r["nil"] or 0, r["staon"] or 0, (r["outcome"] or "?").lower())
        title = "{0} division: {1}".format(CHAMBER.get(r["chamber"], r["chamber"]),
                                          ce.clean(r["subject"] or r["debate_title"]))
        out.append(ce.vote("ie", r["division_key"], r["date"], title, areas, r["tier"], watched,
                           [tally], url=r["debate_uri"] or None, watch_key=r["bill_key"] or None))
    return out


COUNTRY = ce.Country(
    cc="ie", name="Ireland", chamber="Dáil and Seanad", language="English",
    taxonomies=(("taxonomy.yaml", None),),
    items=courts.with_rulings("ie", items), flag=":flag-ie:",
    week_ahead=agenda.week_ahead_fn("ie"), ahead_note=agenda.ahead_note_fn("ie"),
    members_note="Divisions record every member's vote with the party at the vote.",
    coverage=("A reader for the shared frameworks (the countdown and the shared agenda); "
              "tools/ie_monitor.py renders the edition.",),
)
