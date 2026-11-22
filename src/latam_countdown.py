"""The countdown layout for the monthly Latam monitor (21 October 2026).

The UK weekly's "A · Countdown" layout (src/countdown.py) reached the
fifteen country editions through src/country_countdown.py and Germany,
Canada, Ireland, the US, Australia and the EU through their own monitors
(src/monitor_countdown.py). The Latam monitor (tools/latam_monitor.py), one
monthly edition for every Latin American country CitizenGO Latam works in,
was the one edition left on its older layout: the UK-parity audit of 21
October 2026 (work package 4) moves it onto the same countdown, so every
edition opens the same way. Its classic sections are unchanged and follow
under Reference (src/monitor_countdown.assemble does the re-assembly, as for
the monitors), in this order:

  * the header as before (title, edition line, the "how to read" note);
  * BIG DATES: rows the free session judge scored 3, at most three, inside
    eight weeks, nearest first, never a closed sitting
    (src/country_countdown.mark_big, unchanged);
  * THIS WEEK (the edition day to the Sunday of the coming week) and
    FURTHER AFIELD (the next Monday to eight weeks on), When | Where | What |
    Issue, every row tagged with its country and where it happens
    ("COLOMBIA GOVT", "HONDURAS CONGRESO");
  * SITTING THIS WEEK (23 October 2026: Chris, "Do whatever else is possible
    for parity"): one line per chamber from the sittings sources the store
    holds (sitting_line below), as the other editions' line;
  * REFERENCE: This month, the country sections, Venezuela, Nicaragua and
    Coverage, demoted one level, with the countdown's coverage lines at the
    head of Coverage.

WHERE THE ROWS COME FROM, read only, and only what a source dates. Nothing
here invents a date: a country whose sources publish no forward dates has
no rows, and Coverage says so.

  * Honduras: the Congress's session agenda (hn_agenda_items joined to
    hn_sessions; tools/hn_rollcalls.py), the one Latam chamber whose
    collector stores scheduled sessions. A session dated ahead of the
    edition is a row; one in the past is the classic section's business.
  * The shared forward sources, for every collected country, the same
    readers the other countdowns use (src/country_countdown): the shared
    agenda (country_agenda, when a Latam country gets a src/agendas module),
    regional parliaments' agendas (regional_agenda), gov_docs consultations,
    secondary legislation's deadlines and country_petitions closing dates
    (Colombia's draft-regulation consultations, src/petition_sources/co.py,
    are the rows on 21 October 2026).

The rows are edition items of kind "agenda", keyed as the other countdowns'
(src/country_countdown.forward_items), so the session judge's queue reads
them (tools/edition_judge.py country_items, for the Latam countries too) and
a row it scored 3 becomes a big date. The Latam noise filters
(src/latam_noise.py) and the judge's 0 apply as to the classic items.

Nothing here writes to the store.
"""

from __future__ import annotations

from src import countdown as cd
from src import country_countdown as ccd
from src import country_edition as ce
from src import country_whylines, edition_judge, latam

# Countries whose national chamber tag is not "CONGRESO".
CHAMBER = {"ec": "ASAMBLEA", "pa": "ASAMBLEA", "sv": "ASAMBLEA", "bo": "ASAMBLEA"}


def tag(cc, where):
    """'COLOMBIA GOVT': the country's name before the row's own tag."""
    return "{0} {1}".format(latam.NAMES.get(cc, cc).upper(), where or ccd.DEADLINE).strip()


def hn_agenda_items(conn, today, until, wl):
    """Honduras's scheduled sessions dated today to `until`: one item per
    agenda point on our ground or watched, keyed as the classic edition's
    agenda items (src/latam.items_hn), so a score holds for both."""
    out = []
    for r in latam.rows(conn, "SELECT a.*, s.schedule, s.name AS session FROM hn_agenda_items a "
                              "JOIN hn_sessions s USING (room_id) WHERE substr(s.schedule,1,10) >= ? "
                              "AND substr(s.schedule,1,10) <= ? ORDER BY s.schedule", (today, until)):
        key = r["project_number"] or "agenda-{0}".format(r["room_item_id"])
        watched = (r["project_number"] or "") in wl
        if not latam.on_ground(r["areas"], watched):
            continue
        it = ce.item("hn", "agenda", key, r["schedule"], r["name"], latam.areas_of(r["areas"]),
                     r["tier"], watched, status=latam.clean(r["list_name"]) or None,
                     terms=r["matched_terms"], watch_key=key if watched else None)
        it.update(where=CHAMBER.get("hn", "CONGRESO"), detail=latam.clean(r["session"]) or "session",
                  keys=[key] if r["project_number"] else [])
        out.append(it)
    return out


def forward_items(conn, cc, today, wl, until=None):
    """Every forward item of one Latam country before the noise filters and
    the judge (the session judge's queue reads these too)."""
    until = until or ccd.windows(today)[3].isoformat()
    got = []
    if cc == "hn":
        got += hn_agenda_items(conn, today, until, wl)
    got += ccd.agenda_items(conn, cc, today, until, wl)
    got += ccd.regional_items(conn, cc, today, until)
    gov = ccd.gov_consultation_items(conn, cc, today, until)
    got += gov
    shown = {it["key"] for it in gov}
    got += [it for it in ccd.secondary_leg_items(conn, cc, today, until, wl)
            if not shown.intersection(it.get("gov_doc_ids") or ())]
    got += ccd.petition_deadline_items(conn, cc, today, until, wl)
    for it in got:
        it["where"] = tag(cc, it.get("where") or CHAMBER.get(cc, "CONGRESO"))
        if not it.get("takeaway"):
            it["takeaway"] = "Coming up: {0}, {1} on {2}".format(
                it["where"].title(), it.get("detail") or "dated", cd.day_label(it["date"]))
    return got


def scored_items(conn, cc, today, config_dir=None, dropped=None):
    """One country's forward items after the Latam noise filters, annotated
    with the session judge's scores (a consultation it read as a petition
    keeps that score) and its why-lines; an unwatched item it scored 0 goes
    to `dropped`. The judge's queue reads these too (tools/edition_judge.py)."""
    from src import latam_noise
    wl = latam.watchlist(cc, config_dir)
    got = forward_items(conn, cc, today, wl)
    if not got:
        return [], wl
    kept, out = latam_noise.split(got, config_dir)
    scores = edition_judge.load(conn, {cc})
    for it in kept:
        if it.get("petition_id") and edition_judge.item_id(it) not in scores:
            alt = scores.get(edition_judge.item_id(dict(it, kind="petition", key=it["petition_id"])))
            if alt:
                scores[edition_judge.item_id(it)] = alt
    kept, judged_out = edition_judge.split(edition_judge.annotate(conn, kept, scores))
    if dropped is not None:
        dropped.extend(out + judged_out)
    lines = country_whylines.load(conn, cc)
    for it in kept:
        it["whyline"] = lines.get(edition_judge.item_id(it))
    return kept, wl


def timeline(conn, today, config_dir=None, dropped=None, ccs=None):
    """The countdown rows of every collected Latam country: noise-filtered,
    scored by the session judge where it has read them (an unwatched row it
    scored 0 leaves, counted), deduplicated and folded, big dates marked."""
    rows = []
    for cc in ccs or latam.COLLECTED:
        kept, wl = scored_items(conn, cc, today, config_dir, dropped)
        rows += [ccd.row_of(it, wl) for it in kept]
    rows = ccd.fold(ccd.dedupe(rows), today)
    ccd.mark_big(rows, today)
    return rows


# --- the sitting-days line (23 October 2026) ---------------------------------------
#
# Chris, 23 October 2026: "Do whatever else is possible for parity". The UK's
# and the country editions' "Sitting this week" line, for the Latam monitor,
# from what the store already holds and only that: the shared agenda of the
# countries with an agenda module (Colombia's Cámara and Senate, Chile's
# Cámara sittings 'Citada', Peru's two chambers' and the Dominican Cámara's
# orders of the day: src/country_countdown.sitting_line, per chamber), the
# Panamanian Asamblea's orders of the day (pa_agenda: one per plenary sitting,
# dated) and Honduras's sessions (hn_sessions, the Congress's own schedule).
# A country whose source has not been read is left out of the line and named
# in `missing`; nothing is inferred from a past sitting pattern.

def _table(conn, name):
    return ccd._table(conn, name)


SITTING_ORDER = ("co", "cl", "pe", "do", "pa", "hn")


def _pa_line(conn, ws, we):
    if not _table(conn, "pa_agenda"):
        return None
    got = ccd._select(conn, "pa_agenda", ("date", "last_seen"), "WHERE date IS NOT NULL")
    if not got:
        return None
    import datetime
    week = sorted({g["date"][:10] for g in got if ws.isoformat() <= g["date"][:10] <= we.isoformat()})
    if week:
        return "Asamblea sitting (plenary {0})".format(
            ccd._days_text([datetime.date.fromisoformat(d) for d in week]))
    latest = max(g["date"][:10] for g in got)
    return "Asamblea: no order of the day posted for this week yet (latest {0})".format(
        cd.day_label(latest))


def _hn_line(conn, ws, we):
    if not _table(conn, "hn_sessions"):
        return None
    got = ccd._select(conn, "hn_sessions", ("list_name", "schedule", "last_seen"), "WHERE schedule IS NOT NULL")
    if not got:
        return None
    import datetime
    week = [g for g in got if ws.isoformat() <= g["schedule"][:10] <= we.isoformat()]
    plen = [datetime.date.fromisoformat(g["schedule"][:10]) for g in week
            if (g["list_name"] or "").strip().lower().startswith("plenari")]
    other = [datetime.date.fromisoformat(g["schedule"][:10]) for g in week
             if not (g["list_name"] or "").strip().lower().startswith("plenari")]
    if plen:
        return "Congreso sitting (plenary {0})".format(ccd._days_text(plen))
    later = sorted(g["schedule"][:10] for g in got if g["schedule"][:10] > we.isoformat()
                   and (g["list_name"] or "").strip().lower().startswith("plenari"))
    text = "Congreso: no plenary on the published schedule this week"
    if other:
        text += " (committees meeting {0})".format(ccd._days_text(other))
    if later:
        text += ", next plenary {0}".format(cd.day_label(later[0]))
    else:
        latest = max(g["schedule"][:10] for g in got)
        read = max((g["last_seen"] or "")[:10] for g in got)
        if latest < ws.isoformat():
            text += " (latest session {0}{1})".format(
                cd.day_label(latest), ", schedule read {0}".format(cd.day_label(read)) if read else "")
    return text


def sitting_line(conn, today, ccs=None):
    """(line, missing): who sits this week across the Latam countries whose
    store holds a forward sitting source, each part led by the country's
    name ('Chile, Cámara sitting (plenary Mon 26, Tue 27 and Wed 28 Oct)')."""
    import types
    ws, we, _fs, _he = ccd.windows(today)
    want = [cc for cc in SITTING_ORDER if cc in (ccs or latam.COLLECTED)]
    parts, missing = [], []
    for cc in want:
        name = latam.NAMES.get(cc, cc)
        if cc == "pa":
            got = _pa_line(conn, ws, we)
        elif cc == "hn":
            got = _hn_line(conn, ws, we)
        else:
            line, miss = ccd.sitting_line(conn, types.SimpleNamespace(cc=cc), today)
            got = None if (miss and not line) else line
            if not got and miss:
                missing.append("{0}: {1}".format(name, "; ".join(miss)))
                continue
        if got:
            parts += ["{0}, {1}".format(name, p) for p in got.split(" · ")]
        else:
            missing.append("{0}: its sittings source has not been read".format(name))
    return (" · ".join(parts) if parts else None), missing


def build(conn, today, config_dir=None):
    """{rows, big, line, missing, gone, wl, run}: the shape
    src/monitor_countdown.assemble and dm_lines read. The sitting-days line
    (23 October 2026) is sitting_line's, from the sittings sources the store
    holds."""
    gone = []
    rows = timeline(conn, today, config_dir, gone)
    # No Context line from a recorded vote: the eleven stores keep no shared
    # bill key for a consultation or a session point; the judge's why-line shows.
    big = sorted((r for r in rows if r.big), key=lambda r: r.sort_key())
    line, missing = sitting_line(conn, today)
    return {"rows": rows, "big": big, "line": line, "missing": missing, "gone": gone, "wl": {},
            "run": None}


def notes(conn, today, cdn):
    """The countdown's coverage lines."""
    _ws, _we, _fs, he = ccd.windows(today)
    rows = cdn["rows"]
    by = {}
    for r in rows:
        cc = (r.item or {}).get("cc")
        by[cc] = by.get(cc, 0) + 1
    out = ["Countdown: the tables read only what a source dates ahead: Honduras's scheduled "
           "sessions, and for every collected country the shared agenda, regional agendas, "
           "government consultations, secondary-legislation deadlines and petition closing dates; "
           "{0} row(s) on our ground or watched to {1}{2}.".format(
               len(rows), cd.day_label(he.isoformat()),
               " ({0})".format(", ".join("{0} {1}".format(latam.NAMES.get(c, c), n)
                                         for c, n in sorted(by.items(), key=lambda x: str(x[0]))))
               if by else ""),
           # 23 October 2026 (Chris, 'source the data where we are short'):
           # Peru, the Dominican Republic and Chile joined Colombia.
           "Chambers' forward agendas are collected for Honduras (sessions), Colombia, Peru and "
           "the Dominican Republic (orders of the day) and Chile (the Cámara's sittings, no "
           "business); a country with nothing dated ahead has no rows; no date is inferred."]
    if cdn["gone"]:
        out.append("Left out of the tables: {0}.".format(ce.dropped_text(cdn["gone"])))
    judged = sum(1 for r in rows if r.score is not None)
    out.append("Big dates are rows the free session judge scored 3 ({0} of {1} row(s) read so far); "
               "a row it has not read shows on its tier and is never a big date.".format(
                   judged, len(rows)))
    return out
