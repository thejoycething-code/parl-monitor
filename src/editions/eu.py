"""The European Union: a READER adapter for the shared country frameworks
(19 October 2026): the countdown layout of the EU edition
(src/country_countdown.py through tools/eu_monitor.py) and the shared agenda
(src/agenda.py, src/agendas/eu.py: plenary debates and votes, committee
meetings).

WHY A READER AND NOT AN EDITION. tools/eu_monitor.py renders the edition and
its DM; nothing here renders it.

ITEMS are the plenary divisions on our ground (eu_divisions; migration
hidden), each carrying the dossier its label names ('2022-0155') as
`watch_key`, for a big date's Context line.

TIMELINE_EXTRA: Commission initiatives open for feedback on the Better
Regulation portal whose window closes inside the horizon (eu_consultations,
tools/eu_monitor's own collector), on our ground, as COMMISSION rows,
"feedback closes".

THE WATCHLIST is config/eu_watchlist.yaml's dossiers, keyed by the API's
process id ('2022-0155'), as eu_dossiers is.
Read-only on the store.
"""

from __future__ import annotations

import os

from src import agenda
from src import country_edition as ce

COMMISSION = "COMMISSION"


def watchlist(config_dir=None):
    import yaml
    path = os.path.join(config_dir or ce.CONFIG, "eu_watchlist.yaml")
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}
    return {str(d["process_id"]): d for d in raw.get("dossiers") or [] if d.get("process_id")}


def items(conn, since, until, wl):
    from src.agendas import eu as eu_agenda
    out = []
    for r in ce.rows(conn, "SELECT * FROM eu_divisions WHERE date > ? AND date <= ? ORDER BY date",
                     (since, until)):
        refs = eu_agenda.refs_of(r["label"])
        areas = ce.areas_of(r["areas"])
        watched = any(k in wl for k in refs)
        if not areas and not watched:
            continue
        tally = "Tally: {0} for, {1} against, {2} abstaining".format(
            r["favor"] or 0, r["against"] or 0, r["abstention"] or 0)
        out.append(ce.vote("eu", r["vote_id"], r["date"], ce.clean(r["label"]), areas, r["tier"],
                           watched, [tally], watch_key=refs[0] if refs else None))
    return out


def feedback_rows(conn, today, until, wl):
    out = []
    for r in ce.rows(conn, "SELECT * FROM eu_consultations WHERE closes >= ? AND closes <= ? "
                           "ORDER BY closes", (today, until)):
        areas = ce.areas_of(r["areas"])
        if not areas:
            continue
        it = ce.item("eu", "agenda", "hys:" + str(r["key"]), r["closes"][:10], r["title"], areas,
                     r["tier"], False, url=r["url"], terms=r["matched_terms"], body=r["summary"] or "")
        it.update(where=COMMISSION, detail="feedback closes", deadline=True, keys=[], extra=None)
        out.append(it)
    return out


COUNTRY = ce.Country(
    cc="eu", name="the European Union", chamber="European Parliament", language="English",
    taxonomies=(("taxonomy.yaml", None),),
    items=items, flag=":flag-eu:", watchlist=watchlist,
    week_ahead=agenda.week_ahead_fn("eu"), ahead_note=agenda.ahead_note_fn("eu"),
    members_note="Roll-call votes record every MEP's position with the political group.",
    coverage=("A reader for the shared frameworks (the countdown and the shared agenda); "
              "tools/eu_monitor.py renders the edition.",),
    timeline_extra=feedback_rows,
)
