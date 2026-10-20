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

DEBATES (20 October 2026). Speeches, motions and notices on our ground
(au_speeches, tools/au_debates.py: the OpenAustralia Foundation's parse of
the Hansard) are items of kind "speech", one per debate as the chamber
layer makes them for the other countries (src/chamber_store.edition_items):
a debate is one chamber's one heading (the bill or the business), its days
in the window named in the takeaway, and under it up to six speakers, each
with party AT THE TIME, chamber, date and one short verbatim excerpt of
their own words, never the speech. au_speeches has its own shape (no
speech_id, debate_id or speaker column), so the chamber layer reads none
of it (chamber_store.shared_speeches) and this adapter does. On our ground
is the collector's own `areas` (its speaker's own words, or the bill
debated in its two narrow cases, `areas_from`), migration hidden; a debate
on a watched bill is watched. The bills it is on are its `refs`, not its
`watch_key`, so a bill's vote timeline (src/country_votes.py) never takes
a debate for a vote. Before this the Australian tracker
(src/country_site.ground_items) read divisions only and missed every
speech the edition's own Debate section lists: 283 on our ground in the
tracker's 183 days on 20 October 2026 (21 in the 12-15 October sitting),
now 142 debate entries.

WHAT EACH MEMBER ARGUED (20 October 2026). Where the free session judge has
written a speech's one-sentence English line (src/country_whylines.py,
keyed 'au:speech:<speech_key>'), the speaker's line carries it with a
shorter excerpt beside it, exactly as the chamber layer's countries do
(src/chamber_store.edition_items); with no line, the line is as before.
Read-only on the store.
"""

from __future__ import annotations

import json

from src import agenda
from src import chamber_store
from src import country_edition as ce

CHAMBER = {"house": "House", "senate": "Senate"}
KIND = {"motion": ", moving a motion", "notice": ", notice of motion"}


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
    return out + debates(conn, since, until, wl)


def _bills(raw):
    try:
        return [b for b in json.loads(raw or "[]") if b]
    except (TypeError, ValueError):
        return []


def speaker_line(r, many_days=False, said=None):
    """'Name (Party), Senate, 14 Oct, moving a motion: “...”', or with the
    session judge's line from `said` ({item: line}, country_whylines.load):
    'Name (Party), Senate: argued that ... (“...”)'."""
    who = r["name"] or "An unnamed speaker"
    if r["party"]:
        who += " ({0})".format(r["party"])
    who += ", " + CHAMBER.get(r["chamber"], r["chamber"] or "?")
    if many_days:
        who += ", " + ce.short_date(r["date"])
    who += KIND.get(r["kind"], "")
    from src import country_whylines
    line = (said or {}).get(country_whylines.item_key("au", "speech", r["speech_key"]))
    if line:
        return "{0}: {1} (“{2}”)".format(who, line.rstrip("."),
                                         ce.clip(ce.clean(r["excerpt"]), chamber_store.WHYLINE_EXCERPT))
    return "{0}: “{1}”".format(who, ce.clip(ce.clean(r["excerpt"]), chamber_store.EXCERPT))


def debates(conn, since, until, wl):
    """The speeches on our ground in the window, one item per debate (see
    DEBATES in the module docstring)."""
    from src import country_whylines
    said = country_whylines.load(conn, "au")
    groups = {}
    for r in ce.rows(conn, "SELECT * FROM au_speeches WHERE " + ce.window_sql("date")
                     + " ORDER BY date, time, speech_key", (since, until)):
        bills = _bills(r["bill_ids"])
        watched = any(b in wl for b in bills)
        if not ce.on_ground(r["areas"], watched):
            continue
        # One heading is one entry over the window, its days named: a bill's
        # debate runs over several days, and a question-time topic asked
        # on two days would be folded into one entry anyway, by its title
        # (country_edition.collapse_titles), but dated by its first day.
        k = (r["chamber"] or "", ce.clean(r["major_heading"]), ce.clean(r["minor_heading"]))
        groups.setdefault(k, []).append((r, watched))
    out = []
    for (chamber, major, minor), got in groups.items():
        rs = [r for r, _w in got]
        areas = sorted({a for r in rs for a in ce.areas_of(r["areas"])})
        tiers = [r["tier"] for r in rs if r["tier"]]
        days = sorted({r["date"] for r in rs if r["date"]})
        bills = []
        for r in rs:
            bills += [b for b in _bills(r["bill_ids"]) if b not in bills]
        names = []
        for r in rs:
            if (r["name"] or "an unnamed speaker") not in names:
                names.append(r["name"] or "an unnamed speaker")
        lines = [speaker_line(r, len(days) > 1, said) for r in rs[:chamber_store.MAX_SPEAKERS]]
        if len(rs) > chamber_store.MAX_SPEAKERS:
            lines.append("And {0} more speech(es) on our ground in this debate, in the store."
                         .format(len(rs) - chamber_store.MAX_SPEAKERS))
        where = CHAMBER.get(chamber, chamber)
        take = "{0} speech{1} on our ground ({2}){3}: {4}".format(
            len(rs), "" if len(rs) == 1 else "es", where,
            " on {0}".format(", ".join(ce.short_date(d) for d in days)) if len(days) > 1 else "",
            ", ".join(names[:8]) + (" and others" if len(names) > 8 else ""))
        title = minor or major or "(debate heading not published)"
        if minor and major and major.lower() not in minor.lower() and not bills:
            title = "{0}: {1}".format(major, minor)
        out.append(ce.item("au", "speech", "debate-" + chamber_store.short_id(chamber, major, minor),
                           days[-1] if days else rs[0]["date"], title, areas,
                           min(tiers) if tiers else None, any(w for _r, w in got),
                           url=rs[-1]["url"] or rs[-1]["source_url"], lines=lines,
                           terms=rs[0]["matched_terms"], takeaway=take, refs=bills))
    return out


COUNTRY = ce.Country(
    cc="au", name="Australia", chamber="House of Representatives and Senate", language="English",
    taxonomies=(("taxonomy.yaml", None),),
    items=items, flag=":flag-au:",
    week_ahead=agenda.week_ahead_fn("au"), ahead_note=agenda.ahead_note_fn("au"),
    members_note="Divisions record every member's vote with the party at the vote; "
                 "debates name each speaker with the party of that spell.",
    coverage=("A reader for the shared frameworks (the countdown and the shared agenda); "
              "tools/au_monitor.py renders the edition.",),
)
