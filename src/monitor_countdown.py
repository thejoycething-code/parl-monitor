"""The countdown layout for the editions their own monitors render: Canada,
Ireland, the US, Australia and the EU (19 October 2026).

The fifteen country editions took the UK's "A · Countdown" layout through
src/country_countdown.py (PR #214) and Germany through its own monitor
(tools/de_monitor.py, PR #223). The five editions here are rendered by
tools/{ca,ie,us,au,eu}_monitor.py, each with sections of its own, so they
are converted the way Germany was: the monitor renders its classic edition
as before (its `render_classic`), and this module re-assembles it around
the shared countdown:

  * the header as before (title, subtitle, the "how to read" note) and a
    SITTING-DAYS line built only from what the shared agenda says
    (src/country_countdown.sitting_line), plus any line the monitor adds
    from its own collector (the US House's weekly floor list);
  * BIG DATES (rows the free session judge scored 3, at most three, inside
    eight weeks, never a closed sitting), each with a Context line citing
    the last recorded vote on the same bill where the reader adapter has one;
  * THIS WEEK and FURTHER AFIELD tables, When | Where | What | Issue, from
    src/country_countdown.timeline: the latest agenda run
    (country_agenda, src/agendas/<cc>.py), the adapter's timeline_extra
    rows (comment periods, the US floor list, EU feedback windows), the
    regional parliaments' agendas (regional_agenda) and gov_docs;
  * the monitor's own sections that the UK and the fifteen also carry up
    front, PROMOTED in this order: key questions (the monitor's questions
    section), petitions, consultations;
  * REFERENCE: the bills board (watchlist, with Where and Next), then every
    other classic section demoted one level, in the monitor's
    REFERENCE_ORDER (Top lines, the recorded votes, bills, debate and the
    rest), Coverage last with the countdown's own coverage lines at its head.

DROPPED, as the UK dropped them (Chris, 15-16 October 2026): the classic
"Coming up" / week-ahead block (the tables replace it) and any "Latest
votes" block. The window's recorded votes stay, under Reference.

A REWRITE NEVER GOES BACKWARDS (19 October 2026). Germany's edition of 18
October was built by GitHub's backup weekly with a fresh agenda run, whose
store then failed to publish ("the store moved under you"); the Monday
session judge on the Mini re-rendered it from a store that had never seen
that run, and the tables went blank. So every countdown edition records the
agenda run it read (an "(agenda run YYYY-MM-DD)" mark in its Coverage), and
`stale_rewrite` refuses to overwrite an edition with a render from a store
whose latest agenda run is older or missing. The weekly's edition stands and
the job logs a [gap].

Nothing here writes to the store.
"""

from __future__ import annotations

import os
import re

RUN_MARK = re.compile(r"\(agenda run (\d{4}-\d{2}-\d{2})\)")


# --- the rows -------------------------------------------------------------------

def build(conn, country, today, wl=None, extra_missing=(), config_dir=None):
    """{rows, big, line, missing, gone, run}: the countdown of one edition."""
    from src import agenda, country_countdown as ccd, country_edition as ce
    wl = ce.watchlist_of(country, config_dir) if wl is None else wl
    gone = []
    rows = ccd.timeline(conn, country, today, wl, config_dir, gone)
    big = sorted((r for r in rows if r.big), key=lambda r: r.sort_key())
    if big:
        votes = ccd.votes_for_context(conn, country, today, wl)
        year = ccd.windows(today)[0].year
        for r in big:
            r.context = ccd.context_for(r, votes, year)
    line, missing = ccd.sitting_line(conn, country, today, rows)
    run = agenda.latest_run(conn, country.cc)
    return {"rows": rows, "big": big, "line": line, "missing": list(missing) + list(extra_missing),
            "gone": gone, "wl": wl, "run": run[0] if run else None}


# --- the edition ------------------------------------------------------------------

def sections(text):
    """(header lines, [(heading, lines)]) of a Markdown edition, split on '## '."""
    head, secs = [], []
    for ln in text.split("\n"):
        if ln.startswith("## "):
            secs.append((ln[3:], [ln]))
        elif secs:
            secs[-1][1].append(ln)
        else:
            head.append(ln)
    return head, secs


def demote(lines):
    return ["#" + ln if re.match(r"^#{2,5} ", ln) else ln for ln in lines]


def _take(named, prefix):
    for title in list(named):
        if title.startswith(prefix):
            return named.pop(title)
    return None


def notes(conn, country, today, cdn, source=None, extra=()):
    """The countdown's coverage lines (the run's date is machine-readable:
    see A REWRITE NEVER GOES BACKWARDS)."""
    from src import agenda, countdown as cd, country_countdown as ccd, country_edition as ce
    _ws, _we, _fs, he = ccd.windows(today)
    rows = cdn["rows"]
    run = agenda.latest_run(conn, country.cc)
    out = []
    if run:
        out.append("Countdown: the tables read the shared agenda (country_agenda, src/agendas/{0}.py: "
                   "{1}), {2} row(s) on our ground or watched to {3}; agenda read {4} (agenda run {5}), "
                   "{6} point(s), {7} on our ground or watched.".format(
                       country.cc, source or "the national agenda", len(rows),
                       cd.day_label(he.isoformat()), cd.day_label(run[0]), run[0], run[1] or 0,
                       run[2] or 0))
        if run[5]:
            out.append("The agenda's own state: {0}.".format(ce.clean(run[5]).rstrip(".")))
    else:
        out.append("Countdown: no agenda run is stored yet for {0} (tools/country_agenda.py {1}), so "
                   "the tables hold only what other sources date.".format(country.name, country.cc))
    if cdn["missing"]:
        out.append("Sitting days: no published calendar read for {0}, so the line leaves it out."
                   .format(" or ".join(cdn["missing"])))
    if not ccd._table(conn, "regional_agenda"):
        out.append(ccd.REGIONAL_NOTE)
    out += ccd.attribution_notes(rows)
    if cdn["gone"]:
        out.append("Left out of the tables: {0}.".format(ce.dropped_text(cdn["gone"])))
    judged = sum(1 for r in rows if r.score is not None)
    out.append("Big dates are rows the free session judge scored 3 ({0} of {1} row(s) read so far); "
               "a row it has not read shows on its tier and is never a big date.".format(judged, len(rows)))
    out += list(extra)
    return out


def assemble(classic, cdn, today, country, promote=(), reference_order=(), dropped=(),
             coverage="Coverage", note_lines=(), extra_sitting=(), board=True, extra=()):
    """The countdown edition from the monitor's classic Markdown (see the
    module docstring). `promote`: (prefix, new heading or None) pairs moved
    up after the tables, in order; `reference_order`: heading prefixes, the
    rest following in the classic order with `coverage` last; `dropped`:
    heading prefixes left out; `board` False when the monitor keeps its own
    board of watched items (the EU's dossier board); `extra`: Markdown
    blocks (each a whole '## ...' section) placed after the promoted
    sections, before Reference (Ireland's government publications, 20
    October 2026)."""
    from src import countdown as cd, country_countdown as ccd, country_edition as ce
    head, secs = sections(classic)
    named = {}
    for title, body in secs:
        named.setdefault(title, body)
    ws, we, fs, he = ccd.windows(today)
    out = list(head)
    while out and out[-1] == "":
        out.pop()
    out.append("")
    line = " · ".join(x for x in [cdn["line"]] + list(extra_sitting) if x)
    if line:
        out += ["*Sitting this week:* {0}".format(line), ""]
    block = cd.render_big_dates(cdn["big"], ce.AREA_LABELS)
    if block:
        out.append(block)
    this_week, further = ccd.split(cdn["rows"], today)
    out += ["## This week · {0}".format(cd.span_label(ws, we)), ""]
    out += cd.render_table(this_week, ce.AREA_LABELS) if this_week else \
        ["*Nothing on our issues in the published agendas this week.*"]
    out += ["", "## Further afield · {0}".format(cd.span_label(fs, he, long=True)), ""]
    out += cd.render_table(further, ce.AREA_LABELS) if further else \
        ["*Nothing on our issues in the published agendas yet.*"]
    out.append("")
    for prefix, heading in promote:
        got = _take(named, prefix)
        if got:
            if callable(heading):
                got = ["## " + heading(got[0][3:])] + got[1:]
            elif heading:   # '{0}' stands for the classic heading's own words
                got = ["## " + heading.format(got[0][3:])] + got[1:]
            out += got
    for block in extra:
        if block:
            out += block.rstrip("\n").split("\n") + [""]
    for d in dropped:
        _take(named, d)
    ref = []
    block = ccd.render_board(cdn["wl"], cdn["rows"], None) if board else None
    if block:
        ref += block.split("\n")
    for prefix in reference_order:
        got = _take(named, prefix)
        if got:
            ref += got
    cov = _take(named, coverage)
    for title in list(named):
        ref += named.pop(title)
    lines = ["- " + ce.clean(n) for n in note_lines]
    if cov:
        j = 1
        while j < len(cov) and cov[j] == "":
            j += 1
        ref += cov[:j] + lines + cov[j:]
    else:
        ref += ["## Coverage notes", ""] + lines + [""]
    out += ["## Reference", ""] + demote(ref)
    text = "\n".join(out)
    while "\n\n\n" in text:
        text = text.replace("\n\n\n", "\n\n")
    return text.rstrip("\n")


# --- the DM -----------------------------------------------------------------------

def dm_lines(cdn, today, extra_sitting=()):
    """The countdown's lines for a DM, as src/country_countdown.dm_lines:
    the sitting-days line, each big date, this week's first rows."""
    from src import countdown as cd, country_countdown as ccd
    out = []
    line = " · ".join(x for x in [cdn["line"]] + list(extra_sitting) if x)
    if line:
        out.append("_Sitting this week: {0}_".format(line))
    for r in cdn["big"]:
        out.append("*{0}* *{1}* · `{2}` {3}".format(cd.BIG_LABEL, cd.day_label(r.date), r.where,
                                                     cd._mrkdwn_link(ccd._title_cut(r.title, 90), r.url)))
    this_week, further = ccd.split(cdn["rows"], today)
    if this_week:
        out.append("*This week*: {0} row(s) on our issues.".format(len(this_week)))
        for r in this_week[:ccd.DM_WEEK_ROWS]:
            out.append("• {0} · `{1}` {2}".format(r.when, r.where, ccd._title_cut(r.title, 90)))
        if len(this_week) > ccd.DM_WEEK_ROWS:
            out.append("+ {0} more this week, in the edition".format(len(this_week) - ccd.DM_WEEK_ROWS))
    else:
        out.append("*This week*: nothing on our issues in the published agendas.")
    if further:
        out.append("*Further afield*: {0} row(s) to {1}.".format(
            len(further), cd.day_label(ccd.windows(today)[3].isoformat())))
    return out


# --- the rewrite guard ---------------------------------------------------------------

def edition_run(path):
    """The agenda run an edition on disk says it read, or None."""
    if not path or not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        m = RUN_MARK.search(fh.read())
    return m.group(1) if m else None


def stale_rewrite(conn, cc, path):
    """A reason not to overwrite the edition at `path`: it was built from an
    agenda run newer than any this store holds. None when the rewrite may go."""
    from src import agenda
    had = edition_run(path)
    if not had:
        return None
    run = agenda.latest_run(conn, cc)
    if run and run[0] >= had:
        return None
    return ("the edition on disk read agenda run {0}; this store's latest is {1}, so a rewrite "
            "would lose its tables. The edition stands.".format(had, run[0] if run else "none"))


def write_guarded(conn, cc, path, text, log=print):
    """Write `text` to `path` unless stale_rewrite says no; True when written."""
    why = stale_rewrite(conn, cc, path)
    if why:
        log("  [gap] {0} edition not rewritten: {1}".format(cc, why))
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text.rstrip("\n") + "\n")
    return True

