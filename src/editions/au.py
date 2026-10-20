"""Australia (Commonwealth): a READER adapter over the au_* tables for the
shared country frameworks (19 October 2026): the countdown layout of the
Australian edition (src/country_countdown.py through tools/au_monitor.py)
and the shared agenda (src/agenda.py, src/agendas/au.py, whose points are
the Register's sitting days and last days to disallow an instrument).

WHY A READER AND NOT AN EDITION. tools/au_monitor.py renders the edition,
its send path and its DM; nothing here renders it.

ITEMS are the divisions on our ground (au_divisions, the store's own
classification; migration hidden), each carrying the first bill it names
(au_bills' 'r7512'-style id) as `watch_key`, so a big date on a bill can cite
the last division on it. The watchlist is config/watchlist-au.yaml.
Read-only on the store.
"""

from __future__ import annotations

import json

from src import agenda
from src import country_edition as ce


def items(conn, since, until, wl):
    out = []
    for r in ce.rows(conn, "SELECT * FROM au_divisions WHERE date > ? AND date <= ? ORDER BY date",
                     (since, until)):
        try:
            bills = [b for b in json.loads(r["bill_ids"] or "[]") if b]
        except (TypeError, ValueError):
            bills = []
        areas = ce.areas_of(r["areas"])
        watched = any(b in wl for b in bills)
        if not areas and not watched:
            continue
        tally = "Tally: {0} ayes, {1} noes".format(r["ayes"] or 0, r["noes"] or 0)
        title = "{0} division: {1}".format("Senate" if r["chamber"] == "senate" else "House",
                                          ce.clean(r["minor_heading"] or r["major_heading"] or r["question"]))
        out.append(ce.vote("au", r["division_key"], r["date"], title, areas, r["tier"], watched,
                           [tally], url=r["source_url"] or None,
                           watch_key=bills[0] if bills else None))
    return out


COUNTRY = ce.Country(
    cc="au", name="Australia", chamber="House of Representatives and Senate", language="English",
    taxonomies=(("taxonomy.yaml", None),),
    items=items, flag=":flag-au:",
    week_ahead=agenda.week_ahead_fn("au"), ahead_note=agenda.ahead_note_fn("au"),
    members_note="Divisions record every member's vote with the party at the vote.",
    coverage=("A reader for the shared frameworks (the countdown and the shared agenda); "
              "tools/au_monitor.py renders the edition.",),
)
