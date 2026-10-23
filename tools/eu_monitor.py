"""EU monitor, phase 1: Commission initiatives open for public feedback.

    python3 tools/eu_monitor.py           # pull + classify + print the monitor
    python3 tools/eu_monitor.py --pull    # pull only, no rendering

The European analogue of the devolved consultations collector, built on the
Commission's Better Regulation portal ("Have your say"). Everything the EU
is PROMOTING passes through it: legislative proposals, delegated and
implementing acts, evaluations and fitness checks all take public feedback
there in defined windows -- which makes it the one EU source where the
action-window rule (docs/parl-monitor-devolved-fix.md) transfers unchanged:
open window, stated closing date, open to anyone.

Live-probed 2026-09-01 (data/raw/eu-probe-2026-09-01/): 4,101 initiatives
on the portal, 41 with feedback OPEN via the server-side filter
`feedbackStatus=OPEN` -- one page weekly. The listing carries the current
window's dates; ONE detail fetch per new initiative adds the EN dossier
summary for classification. Classification is the same taxonomy pass the
devolved monitors run, over title + summary.

THE COUNTDOWN LAYOUT (Chris, 19 October 2026: the UK's and the other
editions' layout). render_edition is now src/monitor_countdown.assemble over
render_classic: the sitting-days line, big dates, This week and Further
afield from the shared agenda (country_agenda, src/agendas/eu.py: the
plenary's foreseen debates and votes from tools/eu_agenda.py and the watched
committees' meetings from tools/eu_committees.py; feedback windows closing
inside eight weeks as COMMISSION rows, src/editions/eu.py), then the
written questions as Key questions, the citizens' initiatives, and the
feedback windows on our ground as Consultations, then Reference (the
dossier board, the plenary divisions, adopted texts, the court judgments,
the committees, the watching list). Since 20 October 2026 the questions
(the countdown's Key questions table, with the answer's line), the
initiatives (with their collection deadline) and the court judgments
(Luxembourg and Strasbourg, one entry per case) are read through the reader
adapter, src/editions/eu.py, as the EU tracker reads them. "Coming up in plenary" is dropped: the
tables replace it. A rewrite from a store with an older agenda run keeps the
edition on disk.

Separation guarantee, as for every devolved source: this tool writes
eu_consultations ONLY -- never items or mp_events, so nothing here can
reach the published Westminster digest until Christopher wires it in
deliberately.

ONE WRITER AT A TIME on data/parl-monitor.db.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, eugate, filter as filt
from src.http import FetchError, HttpClient

SEARCH = ("https://ec.europa.eu/info/law/better-regulation/brpapi/"
          "searchInitiatives?feedbackStatus=OPEN&language=EN&size=200")
DETAIL = ("https://ec.europa.eu/info/law/better-regulation/brpapi/"
          "groupInitiatives/{0}")
PAGE = "https://ec.europa.eu/info/law/better-regulation/have-your-say/initiatives/{0}"


def iso(hys_date):
    """'2026/08/31 08:24:00' -> '2026-08-31'; None stays None."""
    if not hys_date:
        return None
    return str(hys_date)[:10].replace("/", "-")


def parse_listing(payload):
    """The OPEN-feedback initiatives, one dict each, dates ISO."""
    page = payload.get("initiativeResultDtoPage") or {}
    out = []
    for item in page.get("content") or []:
        cur = next((s for s in item.get("currentStatuses") or []
                    if s.get("isCurrent")), None) or {}
        if cur.get("receivingFeedbackStatus") != "OPEN":
            continue    # the filter is server-side, but never trust it alone
        key = str(int(item["id"]))
        out.append({
            "key": key,
            "reference": item.get("reference"),
            "title": item.get("shortTitle"),
            "url": PAGE.format(key),
            "act_type": item.get("foreseenActType"),
            "topics": [t.get("label") for t in item.get("topics") or []],
            "stage": cur.get("frontEndStage"),
            "opened": iso(cur.get("feedbackStartDate")),
            "closes": iso(cur.get("feedbackEndDate")),
        })
    return out, page.get("totalElements")


def pull(conn, client, today, log=print):
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    try:
        listing = client.get_json(SEARCH, "eu-consultations", "open",
                                  archive=False)
    except FetchError as exc:
        conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) "
                     "VALUES (?,?,?)",
                     (today, "eu-consultations", str(exc.cause)))
        conn.commit()
        log("  [gap] eu-consultations: {0}".format(exc.cause))
        return 0, 0, 0
    found, total = parse_listing(listing)
    if total and total > len(found):
        log("  [gap] {0} open initiatives but one page holds {1} -- raise "
            "size or page".format(total, len(found)))
    known = {r[0]: r[1] for r in conn.execute(
        "SELECT key, summary FROM eu_consultations")}
    new = ours = 0
    for c in found:
        summary = known.get(c["key"]) or ""
        if c["key"] not in known or not summary:
            # One detail fetch per new initiative: the EN dossier summary,
            # without which classification would run on the title alone.
            try:
                det = client.get_json(DETAIL.format(c["key"]),
                                      "eu-consultations", "detail",
                                      archive=False)
                summary = (det.get("dossierSummary") or "").strip()
                # The portal returns HTML in dossierSummary (4 of 45
                # measured 2026-09-03). Tags reaching the classifier can
                # split a phrase -- "<b>gender</b> equality" never
                # matches "gender equality" -- so strip before storing;
                # the stored text is also what the edition prints.
                summary = " ".join(re.sub(r"<[^>]+>", " ", summary).split())
            except FetchError as exc:
                log("  [gap] detail {0}: {1}".format(c["key"], exc.cause))
        res = filt.filter_item(tax, wl, "{0} {1}".format(c["title"], summary))
        areas = res.issue_areas or []
        if areas:
            ours += 1
        if c["key"] not in known:
            new += 1
        conn.execute(
            "INSERT INTO eu_consultations (key, reference, title, url, "
            "summary, act_type, topics, stage, opened, closes, areas, "
            "matched_terms, tier, first_seen, last_seen) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(key) DO UPDATE SET title=excluded.title, "
            "summary=CASE WHEN excluded.summary != '' THEN excluded.summary "
            "ELSE summary END, act_type=excluded.act_type, "
            "topics=excluded.topics, stage=excluded.stage, "
            "opened=COALESCE(excluded.opened, opened), "
            "closes=COALESCE(excluded.closes, closes), "
            "areas=excluded.areas, matched_terms=excluded.matched_terms, "
            "tier=excluded.tier, last_seen=excluded.last_seen",
            (c["key"], c["reference"], c["title"], c["url"], summary,
             c["act_type"], json.dumps(c["topics"]), c["stage"], c["opened"],
             c["closes"], json.dumps(areas),
             json.dumps(res.matched_terms or []), res.tier, today, today))
    conn.commit()
    return len(found), new, ours


def render(conn, today, out=print):
    """The watching brief: our ground first, then the rest, deadline order.

    Prints EVERY open initiative -- the suppression lesson (never a hidden
    filter): what did not match the taxonomy is listed under its own
    heading, not silently dropped.
    """
    rows = conn.execute(
        "SELECT * FROM eu_consultations WHERE closes >= ? "
        "ORDER BY closes", (today,)).fetchall()
    ours = [r for r in rows if json.loads(r["areas"] or "[]")]
    rest = [r for r in rows if not json.loads(r["areas"] or "[]")]
    out("\nEU MONITOR - initiatives open for public feedback ({0})".format(today))
    out("=" * 68)
    out("\nON OUR GROUND ({0}):".format(len(ours)) if ours
        else "\nON OUR GROUND: none this week.")
    for r in ours:
        days = (datetime.date.fromisoformat(r["closes"])
                - datetime.date.fromisoformat(today)).days
        out("  [{0}] {1}".format(", ".join(
            str(a) for a in json.loads(r["areas"])), r["title"]))
        out("      closes {0} ({1} days) - {2} - {3}".format(
            r["closes"], days, r["act_type"] or "?", r["url"]))
    out("\nWATCHING - no taxonomy match ({0}):".format(len(rest)))
    for r in rest:
        out("  - {0} (closes {1})".format((r["title"] or "?")[:84],
                                          r["closes"]))


def _short_label(label):
    """What DISTINGUISHES this division, not what it shares.

    Amendment divisions carry the subject as a prefix, so truncating the
    head printed the same 55 characters six times ("Ongoing persecution
    of Christians in Nigeria, notably t..."). The decision label after
    the em-dash is the part that differs.
    """
    label = label or "?"
    if " \u2014 " in label:
        head, tail = label.split(" \u2014 ", 1)
        return "{0}: {1}".format(head[:26].rstrip(), tail[:40])
    return label[:55]


TEXT_SCORE_FLOOR = eugate.FLOOR   # the digest bar, shared with the tracker and the queue


def _why(r):
    """The triage judge's line, when the row has been scored."""
    try:
        w = r["why_it_matters"]
        s = r["triage_score"]
    except (IndexError, KeyError):
        return ""
    if not w:
        return ""
    return " **Why it matters:** {0}{1}".format(
        w, " (score {0})".format(s) if s is not None else "")


# --- courts, questions, citizens' initiatives (20 October 2026) ------------------
#
# Read through the reader adapter (src/editions/eu.py: ruling_items,
# questions, eci_items), so the edition, its tracker and the countdown say
# the same thing about each. Before this they were read here row by row:
# "Strasbourg watch (ECtHR)" listed Luxembourg's judgments under
# Strasbourg's name, the questions were a list without the countdown's Key
# questions table, and an initiative showed no deadline.

COURT_DAYS = 90
QUESTION_LIST = 8


def _adapter():
    from src import country_edition as ce
    from src.editions import eu as eu_edition
    return ce, eu_edition, ce.watchlist_of(eu_edition.COUNTRY)


def court_lines(conn, today):
    """Court judgments on our ground over COURT_DAYS: court, case number,
    date, issue and one line, one entry per case."""
    import sqlite3
    ce, eu_edition, wl = _adapter()
    conn.row_factory = sqlite3.Row
    since = (datetime.date.fromisoformat(today) - datetime.timedelta(days=COURT_DAYS)).isoformat()
    got = sorted(eu_edition.ruling_items(conn, since, today, wl),
                 key=lambda i: (i["date"] or "", i["key"]), reverse=True)
    if not got:
        return []
    out = ["## Court judgments on our ground (Court of Justice, General Court, ECtHR; "
           "last {0} days)".format(COURT_DAYS), "",
           "*One entry per case: the court, the case number, the date and one line. Titles are "
           "the courts' own; a Luxembourg title is often only the formation and the date, and "
           "the case is at the link.*", ""]
    for it in got:
        out.append("- **{0}** {1}, {2}{3}: *{4}* *Issue: {5}.* {6}".format(
            ce.short_date(it["date"]), it["status"], it["document"],
            ", " + it["case"] if it.get("case") else "",
            ce.clip(ce.clean(it["source_title"]), 140).rstrip(".").replace("|", "/"),
            ce.area_text(it["areas"]), it["url"] or ""))
        for ln in it["lines"]:
            out.append("  - " + ln)
    return out + [""]


def question_lines(conn, today):
    """The written questions: the countdown's Key questions table (score 2
    or 3, or tier 1 while unread, last three weeks, with the answer's line),
    then the latest others on our ground, each with its answer's line."""
    import sqlite3
    from src import country_countdown as ccd
    ce, eu_edition, wl = _adapter()
    conn.row_factory = sqlite3.Row
    kq = ccd.key_questions(conn, eu_edition.COUNTRY, today)
    conn.row_factory = sqlite3.Row
    shown = {k for c in kq for k in c["refs"]}
    from src import pq_answers
    items = pq_answers.annotate(conn, "eu", eu_edition.questions(conn, "0000-00-00", today, wl))
    rest = sorted((it for it in items if it["kind"] == "question" and it["key"] not in shown),
                  key=lambda i: (i["date"] or "", i["key"]), reverse=True)[:QUESTION_LIST]
    if not kq and not rest:
        return []
    out = ["## Written questions on our ground", ""]
    table = ccd.render_key_questions(kq)
    if table:
        out += table.split("\n")[2:]          # the table without its own heading
    if rest:
        out += ["*{0} on our ground:*".format("Other recent questions" if table else
                                              "The latest questions"), ""]
        for it in rest:
            out.append("- **{0}** {1}: *{2}* {3}".format(
                it["date"], it["takeaway"].split(". ")[0], ce.clean(it["title"]).replace("|", "/"),
                it["url"] or ""))
            for ln in it["lines"]:
                out.append("  - " + ln)
    return out + [""]


def eci_lines(conn, today):
    """European Citizens' Initiatives on our ground the register lists now:
    signatures, the week's movement and, while collecting, the deadline."""
    import sqlite3
    ce, eu_edition, wl = _adapter()
    conn.row_factory = sqlite3.Row
    got = eu_edition.eci_items(conn, "0000-00-00", today, wl)
    if not got:
        return []
    got.sort(key=lambda i: -int(re.sub(r"\D", "", i["lines"][0]) or 0))
    out = ["## Citizens' initiatives on our ground", "",
           "*European Citizens' Initiatives on the Commission's register, with their signatures. "
           "{0}*".format(eu_edition.ECI_RULE), ""]
    for it in got:
        out.append("- **{0}** *{1}* ({2}) {3}".format(
            it["status"], ce.clean(it["title"]).replace("|", "/"), it["key"], it["url"] or ""))
        for ln in it["lines"]:
            if ln != eu_edition.ECI_RULE:
                out.append("  - " + ln)
    return out + [""]


def render_classic(conn, today):
    """The weekly EU edition, its own document (Christopher, 2026-09-01:
    'a separate one for the EU edition'). Same grammar as the Westminster
    edition -- our ground first with urgency-banded deadlines, then the
    complete watching list, then gaps -- but its own file, because the EU
    is a different parliament on a different rhythm, not a section of
    Westminster's week."""
    from src import intel
    names = intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml"))
    rows = conn.execute("SELECT * FROM eu_consultations WHERE closes >= ? "
                        "ORDER BY closes", (today,)).fetchall()
    ours = [r for r in rows if json.loads(r["areas"] or "[]")]
    rest = [r for r in rows if not json.loads(r["areas"] or "[]")]
    t = datetime.date.fromisoformat(today)

    def band(closes):
        days = (datetime.date.fromisoformat(closes) - t).days
        flag = "RED" if days <= 8 else "AMBER" if days <= 21 else "open"
        return days, flag

    lines = ["# EU Monitor - week commencing {0}".format(today), ""]
    lines.append("> Commission initiatives open for public feedback on the "
                 "Better Regulation portal, classified with taxonomy v1.5. "
                 "Generated by tools/eu_monitor.py; feedback windows are "
                 "open to anyone, so every item here is actionable by "
                 "definition. An on-our-ground consultation generates a "
                 "Campaigns Brief draft through the normal generator, gated "
                 "by its Asana approval task; good ones are passed to team "
                 "members by hand. No Top lines, no Slack (Christopher, "
                 "2026-09-01).")
    lines.append("")
    lines.append("## On our ground ({0})".format(len(ours)))
    lines.append("")
    if not ours:
        lines.append("Nothing this week matched the taxonomy. The full "
                     "watching list below is the proof it was looked at, "
                     "not a filter's silence.")
        lines.append("")
    for r in ours:
        days, flag = band(r["closes"])
        areas = ", ".join(names.get(a, str(a))
                          for a in json.loads(r["areas"]))
        lines.append("### {0}".format(r["title"]))
        lines.append("")
        lines.append("- **Areas:** {0} | **Closes:** {1} ({2} days, {3}) | "
                     "**Type:** {4}".format(areas, r["closes"], days, flag,
                                            r["act_type"] or "?"))
        if r["summary"]:
            lines.append("- {0}".format(r["summary"][:600]))
        if _why(r):
            lines.append("-{0}".format(_why(r)))
        lines.append("- Respond: {0}".format(r["url"]))
        lines.append("")
    # Coming up in plenary (phase 2b): the foreseen agenda inside 60 days,
    # written by tools/eu_agenda.py. Matched items in full; the rest
    # counted per sitting day -- 65 rows of vineyard votes would bury the
    # one debate that matters, but a count is not suppression.
    ag = conn.execute("SELECT * FROM eu_agenda WHERE date >= ? "
                      "ORDER BY date, activity_id", (today,)).fetchall()
    if ag:
        ag_matched = [r for r in ag if json.loads(r["areas"] or "[]")]
        per_day = {}
        for r in ag:
            per_day[r["date"]] = per_day.get(r["date"], 0) + 1
        lines.append("## Coming up in plenary ({0} days ahead)".format(90))
        lines.append("")
        for r in ag_matched:
            areas = ", ".join(names.get(a, str(a))
                              for a in json.loads(r["areas"]))
            lines.append("- **{0}** - {1} ({2}) - {3}{4}".format(
                r["date"], r["label"],
                (r["activity_type"] or "").replace("PLENARY_", "").lower(),
                areas, " -" + _why(r) if _why(r) else ""))
        if not ag_matched:
            lines.append("Nothing on our ground in the published agendas.")
        lines.append("")
        lines.append("Published agendas checked: " + ", ".join(
            "{0} ({1} items)".format(d, n)
            for d, n in sorted(per_day.items())) + ". Agendas publish "
            "closer to the sitting; later sittings appear as they do.")
        lines.append("")
    # Divisions on our ground (phase 2d, collection only): the roll calls
    # exist in the store for the eventual EU 5CA; the edition names the
    # votes and their tallies. NO verdicts: meanings are signed off per
    # division, never derived from a title (the Lords inversion lesson).
    dv_all = conn.execute("SELECT * FROM eu_divisions ORDER BY date DESC"
                          ).fetchall()
    # Which of them Christopher has actually signed: the config is the
    # authority, not the store.
    signed_ids = set()
    try:
        import yaml
        _cfg = yaml.safe_load(open(os.path.join(ROOT, "config",
                                                "eu_divisions.yaml"),
                                   encoding="utf-8")) or {}
        signed_ids = {k for k, v in (_cfg.get("divisions") or {}).items()
                      if v.get("signed_off")}
    except Exception:
        pass
    # Same bar as the adopted texts: an inherited vote carries its text's
    # score, so a country report the judge scored 0 does not bring its 65
    # amendment votes into the edition. A SIGNED division is always shown:
    # the judge scored the two § 85 splits 1 ("minor wording") on 20 Sept
    # 2026, the day after Christopher signed them; his verdict outranks it.
    dv = [r for r in dv_all if r["vote_id"] in signed_ids or eugate.shown(r)]
    if dv:
        lines.append("## Plenary divisions on our ground (last 60 days)")
        lines.append("")
        for r in dv:
            areas = ", ".join(names.get(a, str(a))
                              for a in json.loads(r["areas"] or "[]"))
            n = conn.execute("SELECT COUNT(*) FROM eu_votes WHERE "
                             "vote_id = ?", (r["vote_id"],)).fetchone()[0]
            lines.append("- **{0}** - {1} - {2}-{3}-{4}{5} - {6}{7}".format(
                r["date"], r["label"], r["favor"], r["against"],
                r["abstention"],
                " ({0} recorded positions)".format(n) if n else
                " (totals only, no roll call)", areas,
                " -" + _why(r) if _why(r) else ""))
        lines.append("")
        unsigned = [r for r in dv if r["vote_id"] not in signed_ids]
        lines.append("Tallies are favor-against-abstention. {0} of {1} stored "
                     "divisions shown (signed, or judge score {2}+ or not yet scored)."
                     .format(len(dv), len(dv_all), eugate.FLOOR))
        if unsigned:
            lines.append("")
            lines.append("**{0} division(s) await a verdict.** Until a "
                         "meaning is signed off they render on the MEP "
                         "page without judgement, so the 5CA cannot use "
                         "them: {1}".format(
                             len(unsigned),
                             "; ".join(_short_label(r["label"])
                                       for r in unsigned[:6])))
        lines.append("")
    # Adopted by the Parliament (phase 2c): the last 60 days' resolutions
    # on our ground; the full count keeps the window honest.
    tx = conn.execute("SELECT * FROM eu_texts ORDER BY date DESC").fetchall()
    if tx:
        tx_matched = [r for r in tx if json.loads(r["areas"] or "[]")]
        # Gated on the judge (18 Sept 2026). Body matching took the matched
        # texts from 8 to 44 of 145, and most of the gain is omnibus noise
        # the judge scores 0 or 1. Score 2+ is the digest bar everywhere
        # else; a row the judge has not reached yet is shown, not hidden.
        tx_shown = [r for r in tx_matched
                    if r["triage_score"] is None or r["triage_score"] >= TEXT_SCORE_FLOOR]
        lines.append("## Adopted by the Parliament (last 60 days)")
        lines.append("")
        for r in tx_shown:
            areas = ", ".join(names.get(a, str(a))
                              for a in json.loads(r["areas"]))
            lines.append("- **{0}** - {1} ({2}) - {3}{4}".format(
                r["date"], r["title"], r["identifier"], areas,
                " -" + _why(r) if _why(r) else ""))
        lines.append("")
        lines.append("{0} of {1} adopted texts in the window matched the "
                     "taxonomy; {2} shown (judge score {3}+ or not yet "
                     "scored).".format(len(tx_matched), len(tx), len(tx_shown),
                                       TEXT_SCORE_FLOOR))
        lines.append("")
    lines += court_lines(conn, today)
    lines += question_lines(conn, today)
    lines += eci_lines(conn, today)
    # In committee (2026-09-02): upcoming watched-committee meetings and
    # the taxonomy-matched pipeline documents -- draft reports and opinions
    # live in committee for months before plenary, the deepest forward
    # look there is.
    try:
        mts = conn.execute("SELECT committee, date, COUNT(*) AS n FROM "
                           "eu_cmte_meetings WHERE date >= ? GROUP BY 1, 2 "
                           "ORDER BY date LIMIT 20", (today,)).fetchall()
        cutoff = (datetime.date.fromisoformat(today)
                  - datetime.timedelta(days=548)).isoformat()
        docs = conn.execute("SELECT * FROM eu_cmte_docs WHERE areas != '[]' "
                            "AND date >= ? ORDER BY date DESC LIMIT 12",
                            (cutoff,)).fetchall()
    except Exception:
        mts, docs = [], []
    # Agenda points on our ground or on a watched dossier (20 October 2026,
    # src/eu_cmte_agenda.py: eMeeting's agendas, every committee, one to
    # three weeks ahead as the Parliament publishes them).
    from src import eu_cmte_agenda
    points = eu_cmte_agenda.upcoming(conn, today, limit=12)
    if mts or docs or points:
        lines.append("## In committee")
        lines.append("")
        if mts:
            lines.append("Meetings ahead: " + " · ".join(
                "{0} {1}".format(r["committee"], r["date"]) for r in mts))
            lines.append("")
        if points:
            lines.append("Agenda points on our ground (committee agendas as published, "
                         "one to three weeks ahead):")
            lines.append("")
            for r in points:
                lines.append(eu_cmte_agenda.line(r, names))
            lines.append("")
            lines.append("Pipeline documents (drafts and opinions inside 18 "
                         "months) on our ground:")
            lines.append("")
        for r in docs:
            areas_lbl = ", ".join(names.get(a, str(a))
                                  for a in json.loads(r["areas"]))
            lines.append("- **{0}** {1} ({2}) - {3} - {4}".format(
                r["committee"], r["date"], r["work_type"] or "?",
                (r["title"] or "").replace("|", "/"), areas_lbl))
        lines.append("")
    # Delegated acts (20 October 2026, src/secondary_leg_sources/eu.py): the
    # objection periods ahead on our ground, with the coverage line. The end
    # of each period is COUNTED from the Observatory's printed transmission
    # date and period, and says so.
    from src import secondary_leg
    far = (datetime.date.fromisoformat(today) + datetime.timedelta(days=120)).isoformat()
    dls = secondary_leg.deadline_rows(conn, "eu", today, far)
    cover = secondary_leg.coverage_lines(conn, "eu")
    if dls or cover:
        lines.append("## Delegated acts: objection periods")
        lines.append("")
        for r in dls:
            areas_lbl = ", ".join(names.get(a, str(a)) for a in json.loads(r["areas"] or "[]"))
            lines.append("- **{0}** {1} - {2} - {3} {4}".format(
                r["deadline_date"], r["what"], secondary_leg.no_dash(r["title"]).replace("|", "/"),
                areas_lbl or "watched", r["url"] or ""))
        if dls:
            lines.append("")
            lines.append("End dates counted from the transmission date and the period the Legislative "
                         "Observatory prints; no source prints the date itself.")
            lines.append("")
        for c in cover:
            lines.append(c)
        lines.append("")
    # The dossier board (phase 2a): watched EP procedures with movement,
    # tracked by tools/eu_dossiers.py from config/eu_watchlist.yaml.
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "eu_dossiers", os.path.join(ROOT, "tools", "eu_dossiers.py"))
        eud = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(eud)
        board = eud.board_rows(conn, today)
    except Exception:
        board = []
    if board:
        lines.append("## Dossier board ({0} watched)".format(len(board)))
        lines.append("")
        lines.append("| Dossier | Why we track it | Stage | Movement |")
        lines.append("|---|---|---|---|")
        for b in board:
            lines.append("| [{0}]({1}) {2} | {3} | {4} | {5} |".format(
                b["label"], b["url"],
                (b["title"] or "").replace("|", "/"),
                (b["why"] or "").replace("|", "/").replace("\n", " "),
                b["stage"], b["movement"]))
        lines.append("")
    lines.append("## Watching - no taxonomy match ({0})".format(len(rest)))
    lines.append("")
    lines.append("| Initiative | Type | Closes |")
    lines.append("|---|---|---|")
    for r in rest:
        lines.append("| [{0}]({1}) | {2} | {3} |".format(
            (r["title"] or "?").replace("|", "/"), r["url"],
            r["act_type"] or "?", r["closes"]))
    lines.append("")
    gaps = conn.execute("SELECT detail FROM gaps WHERE feed = "
                        "'eu-consultations' AND edition = ?",
                        (today,)).fetchall()
    lines.append("Gaps: none." if not gaps else
                 "Gaps: " + "; ".join(g["detail"] for g in gaps))
    lines.append("")
    return "\n".join(lines)


REFERENCE_ORDER = ("Dossier board", "Plenary divisions", "Adopted by the Parliament",
                   "Court judgments", "In committee", "Watching")
PROMOTE = (("Written questions", "Key questions · {0}"),
           ("Citizens' initiatives", "Petitions · {0}"),
           ("On our ground", lambda old: "Consultations · Commission feedback windows " + old.lower()))
DROPPED = ("Coming up in plenary",)


def countdown(conn, today):
    from src import monitor_countdown as mc
    from src.editions import eu as eu_edition
    return mc.build(conn, eu_edition.COUNTRY, today)


def render_edition(conn, today):
    """The countdown edition (see THE COUNTDOWN LAYOUT in the module
    docstring), written to editions/eu-monitor-<date>.md unless the edition
    there was built from a newer agenda run; returns the path."""
    import sqlite3
    from src import monitor_countdown as mc
    from src.agendas import eu as eu_agenda
    from src.editions import eu as eu_edition
    conn.row_factory = sqlite3.Row
    cdn = countdown(conn, today)
    conn.row_factory = sqlite3.Row
    notes = mc.notes(conn, eu_edition.COUNTRY, today, cdn, eu_agenda.SOURCE)
    text = mc.assemble(render_classic(conn, today), cdn, today, eu_edition.COUNTRY,
                       promote=PROMOTE, reference_order=REFERENCE_ORDER, dropped=DROPPED,
                       coverage="Coverage notes", note_lines=notes, board=False,
                       extra=secondary_leg_blocks(conn, today))
    path = os.path.join(ROOT, "editions", "eu-monitor-{0}.md".format(today))
    mc.write_guarded(conn, "eu", path, text)
    return path


SPLIT_MARK = re.compile(r"§|\bAm\b|Recital|Amendment", re.I)


def is_split(label):
    """True for a recital, paragraph or amendment split rather than the vote on
    the text itself. EP labels put the split after an en dash:
    "... - Tomas Tobe - Motion for a resolution (as a whole)" against
    "... - Tomas Tobe - Recital B" or "- § 17" or "- After § 88 - Am 94"."""
    parts = re.split(r"\s+[-\u2013\u2014]\s+", label or "")
    if "as a whole" in (label or "").lower():
        return False
    return len(parts) > 1 and bool(SPLIT_MARK.search(parts[-1]))


def plenary_lines(conn, today, days=30):
    """The DM's opening block: what the Parliament actually voted on our ground.

    Christopher, 17 September 2026: "fix the weekly DM to lead with the
    plenary". It opened on Commission feedback windows and reached divisions
    only through the triage-scored list, so the 15 September sitting -- 86 roll
    calls on our ground, the Democracy Shield report adopted 420-220-26 --
    would not have appeared in the DM at all. Westminster's edition leads with
    the vote; this now does too.

    Splits are counted, not listed: one report generates dozens. The vote on
    the text as a whole is what carries the verdict, and the verdict is shown
    only where a meaning line is signed -- an unsigned division is reported as
    a result and nothing more.
    """
    cutoff = (datetime.date.fromisoformat(today)
              - datetime.timedelta(days=days)).isoformat()
    try:
        rows = conn.execute(
            "SELECT vote_id, date, label, favor, against, abstention FROM "
            "eu_divisions WHERE areas != '[]' AND date >= ? AND " + eugate.SHOWN_SQL +
            " ORDER BY date DESC",
            (cutoff,)).fetchall()
    except Exception:                                       # noqa: BLE001
        return []
    if not rows:
        return []
    signed = {}
    try:
        import yaml as _y
        cfg = (_y.safe_load(open(os.path.join(ROOT, "config", "eu_divisions.yaml"),
                                 encoding="utf-8")) or {}).get("divisions") or {}
        signed = {k: v for k, v in cfg.items()
                  if v.get("signed_off") and v.get("our_side")}
    except Exception:                                       # noqa: BLE001
        pass
    # The Mac Mini's AUTOMATIC verdicts where nothing is signed (23 October
    # 2026: Chris, "Just go for the Mac Mini suggestions"), always labelled.
    try:
        from src import vote_verdicts as _vv
        auto = _vv.automatic(conn, "eu")
    except Exception:                                       # noqa: BLE001
        auto = {}
    by_date = {}
    for r in rows:
        by_date.setdefault(r["date"], []).append(r)
    out = []
    for date in sorted(by_date, reverse=True)[:2]:
        day = by_date[date]
        whole = [r for r in day if not is_split(r["label"])]
        whole.sort(key=lambda r: -((r["favor"] or 0) + (r["against"] or 0)
                                   + (r["abstention"] or 0)))
        out.append("*Plenary {0}:* {1} roll call(s) on our ground.".format(
            date, len(day)))
        for r in whole[:3]:
            f, a = r["favor"] or 0, r["against"] or 0
            carried = f > a
            head = re.split(r"\s+[-\u2013\u2014]\s+", r["label"] or "")[0][:95]
            line = "• {0} - *{1}* {2}-{3}-{4}".format(
                head, "adopted" if carried else "rejected", f, a,
                r["abstention"] or 0)
            c = signed.get(r["vote_id"])
            if c:
                ours = (c["our_side"] == "favor") == carried
                line += "  -> *{0}* (signed: our side {1})".format(
                    "WENT OUR WAY" if ours else "WENT AGAINST US", c["our_side"])
            elif auto.get(str(r["vote_id"])):
                v = auto[str(r["vote_id"])]
                ours = (v["side"] == "yes") == carried
                line += "  -> *{0}** (automatic verdict, not signed off: our side {1})".format(
                    "WENT OUR WAY" if ours else "WENT AGAINST US",
                    "favor" if v["side"] == "yes" else "against")
            else:
                line += "  -> _no verdict signed; places nobody_"
            out.append(line)
        rest = len(day) - len(whole[:3])
        if rest > 0:
            out.append("   _{0} further roll call(s) that day: recital, "
                       "paragraph and amendment splits._".format(rest))
    return out


def secondary_leg_blocks(conn, today):
    """The UK-style 'Secondary legislation' block (23 October 2026: Chris,
    'source the data where we are short'): the delegated acts and RPS measures (the Parliament's objection periods) on our ground in
    sec_leg (src/secondary_leg_sources/eu.py) that moved in the edition's
    week, then those still live, each with its procedure and its status read
    from its recorded steps, through the countdown editions' own renderer
    (src/country_countdown.secondary_leg_block), as the UK's
    src/digest.render_si and as tools/us_monitor.py and ca_monitor.py do.
    Nothing on our ground: no block."""
    from src import country_countdown as ccd
    since = (datetime.date.fromisoformat(today) - datetime.timedelta(days=7)).isoformat()
    try:
        block = ccd.secondary_leg_block(conn, ["eu"], since, today)
    except Exception:                       # noqa: BLE001 - the block never costs the edition
        return ()
    return (block,) if block else ()


def dm_summary(conn, today):
    """The EU week in one Slack message, sent as a DM.

    Christopher, 2026-09-01: hold the channel, DM the proof of concept.
    Triage-scored items lead (the judge's why lines are the substance);
    counts keep it honest; the edition file carries the rest.
    """
    scored = []
    for table, datecol in (("eu_consultations", "closes"),
                           ("eu_agenda", "date"), ("eu_divisions", "date"),
                           ("eu_texts", "date")):
        try:
            for r in conn.execute(
                    "SELECT * FROM {0} WHERE areas != '[]' AND "
                    "triage_score IS NOT NULL".format(table)).fetchall():
                title = (r["title"] if "title" in r.keys() else None) or \
                        (r["label"] if "label" in r.keys() else "?")
                scored.append((r["triage_score"], r[datecol], title,
                               r["why_it_matters"] or ""))
        except Exception:
            continue
    scored.sort(key=lambda x: (-(x[0] or 0), x[1] or ""))
    # One story, one line: a division and its adopted text share a subject;
    # the higher-scored row (first after the sort) represents it.
    seen_titles = set()
    deduped = []
    for item in scored:
        key = (item[2] or "").lower()[:55]
        if key in seen_titles:
            continue
        seen_titles.add(key)
        deduped.append(item)
    scored = deduped
    nc = conn.execute("SELECT COUNT(*), SUM(areas != '[]') FROM "
                      "eu_consultations WHERE closes >= ?",
                      (today,)).fetchone()
    lines = [":eu: *EU Monitor - week commencing {0}*".format(today), ""]
    # THE PLENARY LEADS (17 Sept 2026). What the Parliament voted comes first;
    # feedback windows and the dossier board follow it.
    plenary = plenary_lines(conn, today)
    if plenary:
        lines += plenary + [""]
    else:
        lines.append("_No plenary business on our ground in the last 30 days._")
        lines.append("")
    try:                                    # the countdown's lines (19 October 2026)
        import sqlite3
        from src import monitor_countdown as mc
        lines += mc.dm_lines(countdown(conn, today), today) + [""]
        conn.row_factory = sqlite3.Row
    except Exception as exc:                # noqa: BLE001 - say so, never hide it
        lines.append(":grey_question: countdown unavailable: {0}".format(str(exc)[:120]))
    lines.append("{0} Commission feedback windows open, {1} on our ground. "
                 "Full edition: editions/eu-monitor-{2}.md in the repo."
                 .format(nc[0] or 0, int(nc[1] or 0), today))
    if scored:
        lines.append("")
        lines.append("*Scored by triage (same rubric as Westminster):*")
        for score, date, title, why in scored[:6]:
            lines.append("• *[{0}]* {1} ({2})".format(score, title[:90],
                                                      date or "?"))
            if why:
                lines.append("   _{0}_".format(why))
    board = []
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "eu_dossiers", os.path.join(ROOT, "tools", "eu_dossiers.py"))
        eud = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(eud)
        board = eud.board_rows(conn, today)
    except Exception as exc:                                # noqa: BLE001
        # SAY SO (17 Sept 2026). Both of these swallowed every failure, so a
        # broken dossier board or a broken backlog count read as "nothing to
        # report" -- the same silence that let five EU tables sit empty for
        # eight days. A DM that cannot count is worth knowing about.
        lines.append("")
        lines.append(":grey_question: dossier board unavailable: {0}".format(str(exc)[:120]))
    try:
        import yaml as _y
        _c = _y.safe_load(open(os.path.join(ROOT, "config",
                                            "eu_divisions.yaml"),
                               encoding="utf-8")) or {}
        _signed = {k for k, v in (_c.get("divisions") or {}).items()
                   if v.get("signed_off")}
        _total = conn.execute("SELECT COUNT(*) FROM eu_divisions"
                              ).fetchone()[0]
        _await = _total - len([s for s in _signed])
        if _await > 0:
            lines.append("")
            lines.append(":warning: *{0} division(s) await your verdict* "
                         "- unsigned votes render without judgement and "
                         "the 5CA ignores them.".format(_await))
    except Exception as exc:                                # noqa: BLE001
        lines.append("")
        lines.append(":grey_question: verdict backlog uncountable: {0}".format(str(exc)[:120]))
    if board:
        lines.append("")
        lines.append("*Dossier board:* " + " · ".join(
            "{0} at {1} ({2})".format(b["label"], b["stage"], b["movement"])
            for b in board))
    return "\n".join(lines)


def main():
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    conn = db.init_db(db.connect(os.path.join(ROOT, "data",
                                              "parl-monitor.db")))
    today = datetime.date.today().isoformat()
    n, new, ours = pull(conn, client, today)
    print("eu-consultations: {0} open, {1} new, {2} on our ground.".format(
        n, new, ours))
    if "--edition" in sys.argv:
        print("edition: {0}".format(render_edition(conn, today)))
    elif "--pull" not in sys.argv:
        render(conn, today)
    if "--dm" in sys.argv:
        # The channel is deliberately NOT posted (Christopher, 2026-09-01:
        # hold on publishing the Slack for now); the weekly summary goes to
        # him alone as a DM until he says otherwise.
        from src import publish
        result = publish.slack_dm(publish.load_secrets(),
                                  dm_summary(conn, today))
        print("dm: {0}".format(result))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
