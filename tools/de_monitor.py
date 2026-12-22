#!/usr/bin/env python3
"""The German edition: its own document, and a DM.

    python3 tools/de_monitor.py --edition
    python3 tools/de_monitor.py --edition --dm
    python3 tools/de_monitor.py --dm-full      # the whole edition, as a canvas
    python3 tools/de_monitor.py --edition --dm --no-review   # send at once (review window)

Christopher, 2026-09-21: "We will do a section of the monitor separate for
the German team." Not a Westminster section and not the partner site -- its
own file under editions/, in the EU edition's grammar, because Germany is a
different parliament on a different rhythm.

WHAT THIS RENDERS, AND WHAT IT REFUSES TO
-----------------------------------------
Documents and Vorgänge from DIP lead, because that is where the volume is:
five relevant recorded votes across 230 in two legislatures, against 507
Vorgänge on our ground. A monitor led by roll calls would look empty and be
wrong about why.

Recorded votes carry their tallies and their per-Fraktion splits and NO
VERDICT. Not "the House defended life", not "a defeat" -- the direction of a
German division is a signed human judgement, exactly as it is at Westminster
and in the EU, and the Lords inversion is the reason: a division's question
comes from the motion, never from its title. Nothing here derives one.

THE HONESTY NOTE IS NOT DECORATION. The whole German stack is English
machinery reading German text, judged by a model given an English frame,
through config/taxonomy-de.yaml. Christopher checked and signed the taxonomy
off on 29 September 2026 ("the taxonomy which I have verified"); the German
team has not been through it yet and will send corrections. So the note now
says who signed it off and that it can still change, and every surface takes
that wording from TAXONOMY_STATUS so none of them can drift.

THE LÄNDER SECTION DISCLOSES ITS OWN THINNESS. Sixteen Land parliaments
publish recorded votes in single digits and have no document layer at all, so
a thin Land section means a thin SOURCE, not a strict filter. Said plainly,
because a reader who assumes the filter is at fault will loosen it.

ONE WRITER AT A TIME on data/parl-monitor.db.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, degate, edition_review  # noqa: E402

TAXONOMY = os.path.join(ROOT, "config", "taxonomy-de.yaml")

# Kept in one place so the edition, the DM and any later surface cannot
# drift: the version the note names must be the version the file carries.
TAXONOMY_VERSION = "v0.7"

# Who has checked the taxonomy. One string, shared by the edition, the DM and
# the canvas lead, because the DM is the surface most likely to be forwarded
# on its own.
TAXONOMY_STATUS = ("signed off by Christopher on 29 September 2026 and "
                   "read as German by Claude at his instruction on 28 "
                   "October 2026; the German team may still refine it")

HONESTY = (
    "> **How to read the areas.** Every area on this page comes from "
    "`config/taxonomy-de.yaml` {0}, drafted by Claude and **{1}**. The text "
    "is German and untranslated; the judge scoring it was given a German "
    "frame but reasons in English; the matcher is the same English-built one "
    "Westminster uses. If a German area looks wrong, say so: the correction "
    "goes back into the taxonomy."
).format(TAXONOMY_VERSION, TAXONOMY_STATUS)

LAENDER_NOTE = (
    "The sixteen Land parliaments publish recorded votes in single digits a "
    "year and have **no document layer** -- DIP covers the Bundestag only. A "
    "thin section here is a thin *source*, not a strict filter, so do not "
    "loosen the taxonomy on the strength of it."
)

NO_VERDICT = (
    "**No verdicts.** Tallies and Fraktion splits only. Which way a German "
    "division ran for us is a signed human judgement, never derived from a "
    "title -- the rule the Lords inversion taught."
)


# Migration: collated, never campaigned, shown nowhere. Christopher's
# standing instruction, and a repo-wide rule -- src/partner.py holds the
# original and src/stance.py, src/debateradar.py, src/issuepages.py and
# src/spoke.py each carry the same tuple. Germany is no exception, and the
# German taxonomy shares the English area numbers (a test asserts it), so
# area 11 is Migration in both.
#
# MEASURED, 22 September 2026: this is not hypothetical here. The first
# German triage pass scored 199 items and the top of the list was six
# deportation Vorgänge in a row. Without this rule the German team's first
# edition would have opened on exactly the campaign the org does not run.
HIDDEN_AREAS = (11,)


def area_names():
    from src import intel
    return intel.area_names(TAXONOMY)


def _nums(row):
    try:
        return json.loads(row["areas"] or "[]")
    except (TypeError, ValueError):
        return []


def visible_areas(row):
    """The areas a reader is shown: everything but the collated-only ones."""
    return [a for a in _nums(row) if a not in HIDDEN_AREAS]


def hidden_only(row):
    """Matched, but on collated ground alone -- so it is not rendered.

    A row with migration AND another area still shows, under the other area:
    the rule suppresses the campaign, not the item.
    """
    return bool(_nums(row)) and not visible_areas(row)


def split_hidden(rows):
    """(shown, suppressed) -- never just the shown ones.

    Returned as a pair so every caller has the suppressed count in hand and
    the edition can PRINT it. A filter that drops rows and reports only what
    survived is how real news dies quietly; this repo has paid for that
    lesson more than once and the fix each time was to show the discard.
    """
    shown = [r for r in rows if not hidden_only(r)]
    return shown, len(rows) - len(shown)


def oneline(text):
    """A title on one line. DIP puts a document number on a second line
    ("... Bürgerinitiative ...\nK(2026)3333 endg."), which breaks a markdown
    heading in half and leaves the number floating as body text."""
    return " ".join((text or "").split())


def _clip(text, n):
    """Truncate with an ellipsis. A German title cut mid-word at exactly n
    characters reads as corrupted data rather than as an abbreviation."""
    text = text or ""
    return text if len(text) <= n else text[:n - 1].rstrip() + "\u2026"


def _areas(row, names):
    return ", ".join(names.get(a, str(a)) for a in visible_areas(row))


def _why(row):
    """The judge's why-line, or nothing. Never a fabricated one."""
    try:
        why = row["why_it_matters"]
    except (IndexError, KeyError):
        return ""
    return (" " + why.strip()) if why else ""


def _score(row):
    try:
        return row["triage_score"]
    except (IndexError, KeyError):
        return None


def _band(score):
    if score is None:
        return "unscored"
    return {3: "campaign trigger", 2: "digest", 1: "background"}.get(score, "noise")


# THE REVIEW WINDOW (16 October 2026, branch de-ca-gaps; src/edition_review.py,
# config/edition-review.yaml, the same window as the new countries' editions).
# OFF while the file's default is off (Chris, 11 October 2026): with it off
# nothing here changes the edition or the DM. With `de` switched on, --dm
# writes the edition as a draft and reviews/de-review-<date>.md instead of
# sending, and tools/edition_review.py --publish sends it at the window's end
# honouring the review. A review unit is a Vorgang, a recorded vote or a
# Drucksache (REVIEW_TABLES): `cut` takes the row out of every section and
# the DM; `edit` replaces its why-line (the English line under the title).
# Committee reports, amendments, speeches, petitions and the agenda are the
# store's state and are not reviewed.
REVIEW_TABLES = {"de_vorgaenge": ("vorgang", "vorgang_id"),
                 "de_divisions": ("vote", "vote_id"),
                 "de_documents": ("document", "doc_id")}
_REVIEW = {"review": None}


def unit_id(table, row):
    kind, col = REVIEW_TABLES[table]
    return "de|{0}|{1}".format(kind, row[col])


def reviewed(table, rows, review=None):
    """`rows` with the review honoured: cut rows leave, edited rows carry the
    reviewer's line as their why-line. Unchanged with no review."""
    review = review if review is not None else _REVIEW["review"]
    if review is None or table not in REVIEW_TABLES:
        return rows
    out = []
    for r in rows:
        dec, text = review.decision(unit_id(table, r))
        if dec == "cut":
            continue
        if dec == "edit":
            r = dict(r)
            r["why_it_matters"] = text
        out.append(r)
    return out


class _reviewing:
    """`with _reviewing(review):` every row read inside honours it."""

    def __init__(self, review):
        self.review, self.old = review, None

    def __enter__(self):
        self.old = _REVIEW["review"]
        _REVIEW["review"] = self.review
        return self

    def __exit__(self, *exc):
        _REVIEW["review"] = self.old
        return False


def ours(conn, table, datecol, limit=None):
    """Rows on our ground that clear the digest bar, best first.

    An UNSCORED row is shown (degate.FLOOR's contract): a row the judge has
    not reached is not a row the judge rejected, and hiding it would make a
    stalled triage look like a quiet week.

    THE DATE COLUMN IS PASSED IN, not guessed. The first draft of this
    ordered by COALESCE(datum, date, '') so one query could serve both
    shapes -- but de_vorgaenge has no `date` and de_divisions has no
    `datum`, so EVERY call raised, the broad `except` below swallowed it,
    and the edition rendered "0 Vorgänge on our ground" over a store holding
    507. A green run reporting an empty week is the exact failure this file
    exists to refuse, and it got in through the rescue clause rather than
    the logic. Tests/test_de_monitor.py caught it; nothing else would have.
    """
    sql = ("SELECT * FROM {0} WHERE areas IS NOT NULL AND areas != '[]' "
           "AND {1} ORDER BY COALESCE(triage_score, 99) DESC, "
           "{2} DESC".format(table, degate.SHOWN_SQL, datecol))
    try:
        rows = conn.execute(sql).fetchall()
    except sqlite3.OperationalError as exc:
        # ONLY a table this store predates. Any other operational error is a
        # bug in the query above and must be loud: swallowing it is how the
        # empty edition happened.
        if "no such table" not in str(exc):
            raise
        return []
    got = watched(conn, table)
    if got:
        rows = sorted(list(rows) + got, reverse=True,
                      key=lambda r: (99 if r["triage_score"] is None else r["triage_score"],
                                     r[datecol] or ""))
    rows = reviewed(table, rows)
    return rows[:limit] if limit else rows


WATCH_KEYS = {"de_vorgaenge": "vorgang_id", "de_divisions": "vote_id"}


def watched(conn, table, wl=None):
    """Watched rows the store gave no area (config/watchlist-de.yaml, keyed
    by DIP Vorgang id and poll id, seeded 28 October 2026), as dicts carrying
    the entry's areas, so a watched bill whose title no German term matches
    still reaches the edition. Rows with areas of their own come through
    ours() already, with those areas."""
    col = WATCH_KEYS.get(table)
    if col is None:
        return []
    if wl is None:
        from src import latam
        wl = latam.watchlist("de")
    if not wl:
        return []
    keys = list(wl)
    sql = ("SELECT * FROM {0} WHERE (areas IS NULL OR areas = '[]') AND {1} AND "
           "CAST({2} AS TEXT) IN ({3})".format(table, degate.SHOWN_SQL, col,
                                               ",".join("?" * len(keys))))
    try:
        found = conn.execute(sql, keys).fetchall()
    except sqlite3.OperationalError as exc:
        if "no such table" not in str(exc):
            raise
        return []
    out = []
    for r in found:
        areas = sorted({int(a) for a in (wl[str(r[col])].get("areas") or [])})
        if areas:
            out.append(dict(r, areas=json.dumps(areas)))
    return out


def fraktion_split(conn, vote_id):
    """Per-Fraktion yes/no/abstain/absent for one division.

    Fraktion discipline is the whole story of a German vote: a bill carried
    with the governing parties whipped against a free-vote minority reads
    nothing like the same tally split down the middle. The tallies alone
    cannot show it.
    """
    rows = conn.execute(
        "SELECT COALESCE(m.party, '(unknown)') AS party, v.position, "
        "COUNT(*) AS n FROM de_votes v LEFT JOIN de_members m "
        "ON m.person_id = v.person_id WHERE v.vote_id = ? "
        "GROUP BY 1, 2", (vote_id,)).fetchall()
    out = {}
    for r in rows:
        out.setdefault(r["party"], {})[r["position"]] = r["n"]
    return out


def _split_line(split):
    parts = []
    for party in sorted(split, key=lambda p: -sum(split[p].values())):
        c = split[party]
        parts.append("{0} {1}/{2}/{3}".format(
            party, c.get("yes", 0), c.get("no", 0),
            c.get("abstain", 0) + c.get("no_show", 0)))
    return " · ".join(parts)


BUNDESTAG = "5"     # abgeordnetenwatch's own parliament id


def divisions(conn, bundestag=True):
    """Recorded votes on our ground, the Bundestag's or the Länder's.

    Split on the parliament id rather than taking a list of Land ids: a Land
    whose collector is added later then appears here the day its votes land,
    instead of being silently absent because nobody updated a list.
    """
    test = "=" if bundestag else "!="
    try:
        rows = conn.execute(
            "SELECT * FROM de_divisions WHERE parliament {0} ? AND areas "
            "IS NOT NULL AND areas != '[]' AND {1} ORDER BY date DESC".format(
                test, degate.SHOWN_SQL), (BUNDESTAG,)).fetchall()
    except sqlite3.OperationalError as exc:
        if "no such table" not in str(exc):
            raise           # see ours(): a swallowed query bug reads as calm
        return []
    got = [r for r in watched(conn, "de_divisions")
           if (str(r["parliament"]) == BUNDESTAG) == bundestag]
    if got:
        rows = sorted(list(rows) + got, key=lambda r: r["date"] or "", reverse=True)
    return reviewed("de_divisions", rows)


# WHERE A VORGANG HAS GOT TO, and therefore whether it is still worth a
# reader's attention. Christopher, 22 September 2026: "The focus should be on
# upcoming items and debates with the weekly canvas, not what's in the past."
#
# MEASURED before it was written. Of 294 non-migration items in the store, 215
# are "Beantwortet" -- answered written questions, finished business -- and
# they were filling the Top lines. 24 are genuinely live. A briefing led by
# the 215 is a briefing about last month.
#
# Ordered MOST IMMINENT FIRST: a Beschlussempfehlung is a recommendation
# tabled for decision, so that item is about to be voted; a fresh referral to
# committee may sit for months.
STAGE_LIVE = (
    "beschlussempfehlung",          # recommendation tabled -- a vote is next
    "in der beratung",              # under active consideration
    "überwiesen",                   # referred to committee
    "noch nicht beraten",           # tabled, not yet debated
    "durchgang im bundesrat",       # through one chamber, on to the other
    "noch nicht beantwortet",       # question asked, answer outstanding
)
STAGE_CONCLUDED = ("beantwortet", "angenommen", "abgelehnt", "verkündet",
                   "für erledigt erklärt", "zurückgezogen")
STAGE_LAPSED = ("ablauf der wahlperiode",)


def stage_of(stand):
    """('live', rank) | ('concluded', 0) | ('lapsed', 0) | ('unknown', 0).

    UNKNOWN IS ITS OWN ANSWER and it is shown with the live items, never
    quietly filed under concluded. DIP's Stand is free text and this list was
    built from one store on one day; the stage this code has never seen is
    exactly the one that would vanish, and a vanished item looks identical to
    an item that was never collected.
    """
    s = (stand or "").strip().lower()
    if not s:
        return ("unknown", 0)
    for i, frag in enumerate(STAGE_LIVE):
        if frag in s:
            return ("live", i)
    for frag in STAGE_LAPSED:
        if frag in s:
            return ("lapsed", 0)
    for frag in STAGE_CONCLUDED:
        if frag in s:
            return ("concluded", 0)
    return ("unknown", 0)


def by_stage(rows):
    """Split rows into (live, concluded, lapsed) with live ordered by how
    close each is to a decision, then by score, then most recent.

    DISKONTINUITÄT (26 September 2026). Bundestag business lapses when the
    Bundestag that received it ends, so a Vorgang from an EARLIER
    Wahlperiode whose stage reads live -- or reads nothing -- is lapsed,
    whatever DIP's free-text Stand still says. Found before the backfill to
    2020 landed: 16 Vorgänge of the 20th Bundestag with a blank Stand and one
    "In der Beratung" were being shown among the live items, business the
    2025 election ended presented as upcoming. A concluded stage is kept as
    concluded: "Verkündet" is still true of a law after an election."""
    live, concluded, lapsed = [], [], []
    periods = []
    for r in rows:
        try:
            periods.append(int(r["wahlperiode"]))
        except (IndexError, KeyError, TypeError, ValueError):
            pass
    newest = max(periods) if periods else None
    for r in rows:
        kind, rank = stage_of(r["stand"] if "stand" in r.keys() else None)
        if kind in ("live", "unknown") and newest is not None:
            try:
                if int(r["wahlperiode"]) < newest:
                    kind = "lapsed"
            except (IndexError, KeyError, TypeError, ValueError):
                pass
        if kind == "concluded":
            concluded.append(r)
        elif kind == "lapsed":
            lapsed.append(r)
        else:
            live.append((rank if kind == "live" else len(STAGE_LIVE), r))
    live.sort(key=lambda x: (x[0], -(_score(x[1]) or 0),
                             -(len(x[1]["datum"] or ""))))
    return [r for _, r in live], concluded, lapsed


def edition_number(today):
    """Which edition this is, counted from the editions actually written.

    Deterministic on a re-render: today's date is included in the sort, so
    rendering the same week twice gives the same number rather than walking
    it up one each time.
    """
    import glob
    dates = {os.path.basename(f)[len("de-monitor-"):-len(".md")]
             for f in glob.glob(os.path.join(ROOT, "editions",
                                             "de-monitor-*.md"))}
    dates.add(today)
    return sorted(dates).index(today) + 1


def _dip(vorgang_id, titel=None):
    """A DIP permalink that actually opens (Christopher, 23 September 2026:
    "I get page not found when clicking links in the weekly digest").

    DIP's route is /vorgang/<slug>/<id>, and /vorgang/<id> with no slug
    segment silently bounces to the DIP home page -- it answers 200 and
    renders an SPA shell, so curl saw success and a reader saw nothing. That
    is why three canvases shipped with dead links: nothing a script could
    check was wrong.

    VERIFIED IN A BROWSER, on two ids: the slug is IGNORED. /vorgang/x/336554
    renders the right Vorgang. The id resolves it; the segment merely has to
    exist. A slug is generated anyway so a pasted link reads as something,
    and because a route that tolerates junk today may not tomorrow.
    """
    slug = re.sub(r"[^a-z0-9]+", "-",
                  (titel or "").lower().replace("ä", "ae").replace("ö", "oe")
                  .replace("ü", "ue").replace("ß", "ss")).strip("-")[:60]
    return "https://dip.bundestag.de/vorgang/{0}/{1}".format(
        slug.rstrip("-") or "vorgang", vorgang_id)


def top_lines(vgs, bt, ld, names, cap=6):
    """LIVE items only. Passed the live list by the caller -- a Top lines
    block led by answered written questions is a briefing about last month.

    The handful that matter, Westminster's grammar: a linked item, its
    why-line, and the thing a reader needs to act -- the stage it has
    reached. Capped, because a Top lines block that lists everything is the
    section it was invented to replace.
    """
    out = []
    for r in vgs:
        if (_score(r) or 0) < 3:
            continue
        why = _why(r).strip()
        out.append("- [{0}]({1}){2}{3}".format(
            oneline(r["titel"]) or "?", _dip(r["vorgang_id"], r["titel"]),
            " - " + why if why else "",
            " (Stage: {0})".format(r["stand"]) if r["stand"] else ""))
    for r in list(bt) + list(ld):
        if (_score(r) or 0) < 3:
            continue
        why = _why(r).strip()
        out.append("- **{0}** {1} - {2} ({3} yes / {4} no){5}".format(
            r["parliament_label"] or r["parliament"], r["date"] or "?",
            oneline(r["label"]) or "?", r["yes"] or 0, r["no"] or 0,
            " - " + why if why else ""))
    return out[:cap]


DECISIONS = os.path.join(ROOT, "config", "decisions-de.yaml")

# Vorgangstyp groupings. Taken from the store's own values rather than a
# guess: "Verordnung" returns nothing from DIP, the German for a statutory
# instrument is Rechtsverordnung, and the questions come in four flavours.
BILL_TYPES = ("Gesetzgebung",)
SI_TYPES = ("Rechtsverordnung",)
QUESTION_TYPES = ("Schriftliche Frage", "Kleine Anfrage", "Mündliche Frage",
                  "Große Anfrage")

MOVEMENT_NOTE = (
    "*Movement is measured between COLLECTIONS, not from the Bundestag's own "
    "record: a Vorgang reads \"not seen to move\" until this monitor has "
    "observed it at two different stages. On a young collector that is most "
    "of them, and it means we have not watched it yet -- not that it has "
    "stood still.*")


def _answer_line(conn, vorgang_id):
    """The Bundesregierung's answer to a question, as one line: who answered,
    when, and the answer's key sentence verbatim (src/pq_answers.py,
    tools/pq_answers.py --cc de); '-' while nothing is stored."""
    from src import pq_answers
    try:
        r = conn.execute("SELECT * FROM pq_answers WHERE cc='de' AND question_key=?",
                         (str(vorgang_id),)).fetchone()
    except sqlite3.Error:                               # a store before pq_answers
        return "-"
    if r is None:
        return "-"
    cols = [d[0] for d in conn.execute("SELECT * FROM pq_answers LIMIT 0").description]
    return oneline(pq_answers.edition_line(dict(zip(cols, r)))).replace("|", "/")


def of_type(rows, types):
    return [r for r in rows if (r["vorgangstyp"] or "") in types]


def movement(row):
    """What changed since we last looked, in the Westminster board's words."""
    if row["prev_stand"] and row["prev_stand"] != row["stand"]:
        return "**moved** {0} -> {1}{2}".format(
            row["prev_stand"], row["stand"],
            " on " + row["moved_date"] if row["moved_date"] else "")
    return "not seen to move"


def decisions_block(today, mentions):
    """The decisions the German monitor is waiting on.

    Same machinery as Westminster (src/decisions.py) against its own log, so
    a why-line that calls something an open decision cannot recur unlogged
    week after week.
    """
    try:
        from src import decisions as dec
    except ImportError:
        return None
    try:
        rows = dec.collect(dec.load(DECISIONS), mentions, today)
    except (ValueError, OSError) as exc:                    # noqa: BLE001
        # A malformed log must SAY so. Returning None would render an edition
        # with no decisions block, which is what a healthy week looks like.
        return ("## Decisions needed\n\n*The decisions log could not be "
                "read: {0}. Fix `config/decisions-de.yaml`.*\n".format(
                    str(exc)[:120]))
    return dec.render(rows)


# Christopher decided on 2026-09-07 that WESTMINSTER petitions are collated
# and never rendered in the weekly report. This is a different edition and the
# entire point of the section is that Germany had nothing with a deadline on
# it, so German petitions DO render -- but that is his call to confirm, and
# this is the one line that reverses it.
SHOW_PETITIONS = True


def band(closes, today):
    """Westminster's urgency bands, so a German deadline reads the same way."""
    try:
        days = (datetime.date.fromisoformat(closes)
                - datetime.date.fromisoformat(today)).days
    except (TypeError, ValueError):
        return None, "no date"
    return days, "RED" if days <= 8 else "AMBER" if days <= 21 else "open"


def petitions(conn, today):
    """Open for co-signature, on our ground, closing soonest first.

    The petitions the committee has DECIDED (de_petition_decisions, #544)
    are not in the edition: they are the staff site's petitions page
    (src/country_pages.py), and tools/de_triage.py exempts them."""
    if not SHOW_PETITIONS:
        return []
    try:
        rows = conn.execute(
            "SELECT * FROM de_petitions WHERE closes >= ? AND areas IS NOT "
            "NULL AND areas != '[]' AND {0} ORDER BY closes".format(
                degate.SHOWN_SQL), (today,)).fetchall()
    except sqlite3.OperationalError as exc:
        if "no such table" not in str(exc):
            raise
        return []
    return [r for r in rows if not hidden_only(r)]


def judgments(conn):
    try:
        rows = conn.execute(
            "SELECT * FROM de_judgments WHERE areas IS NOT NULL AND areas != "
            "'[]' AND {0} ORDER BY case_no".format(degate.SHOWN_SQL)).fetchall()
    except sqlite3.OperationalError as exc:
        if "no such table" not in str(exc):
            raise
        return []
    return [r for r in rows if not hidden_only(r)]


def rulings(conn, today, days=28):
    """The Bundesverfassungsgericht's DECISIONS on our ground, newest first
    (de_rulings, tools/country_courts.py de, 22 December 2026): published
    decisions dated in the last four weeks, from Rechtsprechung im Internet."""
    since = (datetime.date.fromisoformat(today) - datetime.timedelta(days=days)).isoformat()
    try:
        rows = conn.execute(
            "SELECT * FROM de_rulings WHERE date >= ? AND date <= ? AND areas IS NOT NULL "
            "AND areas != '[]' AND {0} ORDER BY date DESC".format(degate.SHOWN_SQL),
            (since, today)).fetchall()
    except sqlite3.OperationalError as exc:
        if "no such table" not in str(exc):
            raise
        return []
    return [r for r in rows if not hidden_only(r)]


def amendments(conn):
    try:
        rows = conn.execute(
            "SELECT * FROM de_amendments WHERE areas IS NOT NULL AND areas != "
            "'[]' AND {0} ORDER BY datum DESC".format(
                degate.SHOWN_SQL)).fetchall()
    except sqlite3.OperationalError as exc:
        if "no such table" not in str(exc):
            raise
        return []
    return [r for r in rows if not hidden_only(r)]


def placements(conn):
    """Where members sit, PER AREA -- never one number for a whole member.

    The first version averaged every score a member had into a single
    figure, and it produced "+2.0 Katrin Göring-Eckardt (Greens)". The score
    was right: she condemned violence against journalists, which genuinely
    aligns with defending free speech. The AVERAGE was the lie -- it read as
    "ally" when it meant "aligned on press freedom", and it is exactly how
    this reader misread it before checking the underlying speech.

    A member can be with us on speech and against us on family, and a
    monitor that collapses those into one number will brief someone into a
    meeting with the wrong idea of who they are talking to. Westminster's
    5CA places members per area for the same reason.
    """
    try:
        rows = conn.execute(
            "SELECT s.speaker, s.party, s.areas, st.stance "
            "FROM de_speeches s JOIN stance st "
            "ON st.ref = 'de-speech:' || s.speech_id "
            "WHERE s.person_id IS NOT NULL").fetchall()
    except sqlite3.OperationalError:
        return []
    acc = {}
    for r in rows:
        for area in visible_areas(r):
            key = (r["speaker"], r["party"], area)
            got = acc.setdefault(key, [])
            got.append(r["stance"])
    out = []
    for (speaker, party, area), scores in acc.items():
        out.append({"speaker": speaker, "party": party, "area": area,
                    "avg": sum(scores) / len(scores), "n": len(scores)})
    out.sort(key=lambda x: (-abs(x["avg"]), -x["n"]))
    return out


def committee_reports(conn):
    """Committee recommendations and laid papers on our ground, newest first.

    Returned in two groups because they are two different things: a
    Beschlussempfehlung is the committee telling the House what to do BEFORE
    the vote, and an Unterrichtung is something laid before the House by the
    Government, the Commission or an oversight body. Westminster's section
    names both halves and so does this one.
    """
    try:
        rows = conn.execute(
            "SELECT * FROM de_committee_reports WHERE areas IS NOT NULL AND "
            "areas != '[]' AND {0} ORDER BY datum DESC".format(
                degate.SHOWN_SQL)).fetchall()
    except sqlite3.OperationalError as exc:
        if "no such table" not in str(exc):
            raise
        return [], []
    shown = [r for r in rows if not hidden_only(r)]
    return ([r for r in shown if r["kind"] == "committee report"],
            [r for r in shown if r["kind"] != "committee report"])


def week_ahead(conn, today):
    """Sittings still to come, and how far the feed could actually see.

    Two numbers, not one. The matched sittings are the briefing; the HORIZON
    is the honesty. The Tagesordnungen feed is a rolling window of about
    fifteen items covering the days immediately ahead, so "nothing on our
    ground next month" and "the feed only reaches Friday" produce an
    identical empty section -- and a reader who cannot tell them apart will
    believe the first.
    """
    try:
        rows = conn.execute(
            "SELECT * FROM de_agenda WHERE date >= ? ORDER BY date, time",
            (today,)).fetchall()
        horizon = conn.execute(
            "SELECT MAX(date) FROM de_agenda").fetchone()[0]
    except sqlite3.OperationalError as exc:
        if "no such table" not in str(exc):
            raise
        return [], [], None
    matched = [r for r in rows if not hidden_only(r) and visible_areas(r)]
    return matched, rows, horizon


def speeches(conn, today, days=45):
    """Speeches on our ground, newest first, and the protocols they came from.

    Both are returned. Without the protocol count, "no speeches on our
    ground" and "no sitting day has been read" render as the same empty
    section, and only one of those is news.
    """
    since = (datetime.date.fromisoformat(today)
             - datetime.timedelta(days=days)).isoformat()
    try:
        rows = conn.execute(
            "SELECT * FROM de_speeches WHERE date >= ? AND {0} "
            "ORDER BY date DESC, speech_id".format(degate.SHOWN_SQL),
            (since,)).fetchall()
        read = conn.execute(
            "SELECT COUNT(*), MIN(date), MAX(date) FROM de_protocols "
            "WHERE date >= ?", (since,)).fetchone()
    except sqlite3.OperationalError as exc:
        if "no such table" not in str(exc):
            raise
        return [], (0, None, None)
    return [r for r in rows if not hidden_only(r)], read


# THE DATE WINDOW (Christopher, 26 September 2026: "add a date window to the
# German edition"). Every section below listed every matched row EVER, so a
# backfill to 2020 would have led the edition with ~930 finished Vorgänge from
# 2020-2023, unscored ones first. Each window is the row's OWN date and is the
# collector's own lookback, so the edition shows what the weekly re-sees:
#   Vorgänge 120 days (tools/de_documents.py's term sweep),
#   committee reports 120 too -- NOT their collector's 60: at 60 a report
#   from 7 July on a bill that may still be pending fell out, and a
#   recommendation stays live as long as the Vorgang it recommends on,
#   amendments 365 (tools/de_amendments.py).
# RECORDED VOTES ARE WINDOWED BY LEGISLATURE, not days: a vote is shown if
# it belongs to its parliament's newest legislature in the store -- the
# chamber as it sits now. A day count was tried first and it dropped
# Bavaria's two abortion votes of 24 July 2025, both scored 3, from a
# Landtag whose members still sit; the 2017-2025 Bundestags are the history.
# LIVE Vorgänge are NEVER windowed: a bill still in committee is exactly what
# the canvas exists for, however long ago it was referred. The rest of the
# store is untouched -- the issue pages, the stance placements and the 5CA
# still read every row -- and every windowed section SAYS how many older rows
# it left out, because a section that silently shortens reads as a quiet week.
WINDOW_DAYS = {"vorgaenge": 120, "committee_reports": 120, "amendments": 365}


def windowed(rows, datecol, today, days):
    """(rows dated within `days` of `today`, count left out). A row with no
    date is KEPT: an undated row is not an old one, and dropping it would be
    a silent loss the disclosure line could not explain."""
    since = (datetime.date.fromisoformat(today)
             - datetime.timedelta(days=days)).isoformat()
    kept, older = [], 0
    for r in rows:
        try:
            when = str(r[datecol] or "")[:10]
        except (IndexError, KeyError):
            when = ""
        if when and when < since:
            older += 1
        else:
            kept.append(r)
    return kept, older


def current_legislature(conn, rows):
    """(votes of each parliament's NEWEST legislature in the store, count
    left out). abgeordnetenwatch's legislature ids rise over time, so the
    highest id held for a parliament is the one sitting now."""
    newest = {}
    for p, leg in conn.execute("SELECT parliament, legislature FROM de_divisions "
                               "WHERE legislature IS NOT NULL"):
        try:
            newest[p] = max(newest.get(p, 0), int(leg))
        except (TypeError, ValueError):
            continue
    kept, older = [], 0
    for r in rows:
        try:
            leg = int(r["legislature"])
        except (TypeError, ValueError, IndexError, KeyError):
            kept.append(r)          # unknown legislature: kept, never dropped
            continue
        if leg < newest.get(r["parliament"], leg):
            older += 1
        else:
            kept.append(r)
    return kept, older


def outside(older, days=None):
    """The disclosure line for a windowed section, or None. `days` None means
    the window is the current legislature."""
    if not older:
        return None
    window = ("{0}-day window".format(days) if days
              else "window, the current legislature")
    return ("*{0} older item(s) on our ground sit outside this section's "
            "{1}. They stay in the store, and the issue pages, "
            "stance placements and 5CA still read them.*".format(older, window))


def render_edition(conn, today, review=None, draft_until=None, write=True):
    """The edition, written to editions/de-monitor-<today>.md (its path
    returned), or its text with write=False. `review` honours a review file
    and `draft_until` (ISO) adds the draft line (the review window, above);
    with neither the output is exactly as before."""
    with _reviewing(review):
        text = _render_edition(conn, today, review, draft_until)
    if not write:
        return text
    path = os.path.join(ROOT, "editions", "de-monitor-{0}.md".format(today))
    # Never a rewrite that goes backwards (19 October 2026): the edition of
    # 18 October, built by GitHub's backup weekly from a fresh agenda run whose
    # store then failed to publish, was re-rendered on the Monday by the Mini's
    # session judge from a store without that run, and its tables went blank.
    # An edition built from a newer agenda run than this store holds stands
    # (src/monitor_countdown.stale_rewrite); the job logs a [gap].
    from src import monitor_countdown as mc
    mc.write_guarded(conn, "de", path, text)
    return path


# THE COUNTDOWN LAYOUT (Chris, 16 October 2026): the German edition takes
# the layout of the fifteen country editions (src/country_countdown.py, the
# UK's "A · Countdown" of PRs #205-#210), in this order:
#
#   * the header as before (title, subtitle, draft and review lines, the
#     honesty note) and a SITTING-DAYS line from the shared agenda table
#     (country_agenda, src/agendas/de.py: the Bundestag's plenary
#     Tagesordnung dated by its SITTING days and its committees' sittings),
#     plus the Landtage shown in the edition where regional_agenda holds
#     their business. The Bundesrat's calendar is not collected, so the line
#     leaves it out and Coverage says so; nothing is guessed;
#   * BIG DATES (rows the free session judge scored 3, at most three, inside
#     8 weeks, never a closed sitting; a row the judge has not read takes the
#     score of the stored Vorgang whose papers it takes up, said in its
#     note), THIS WEEK and FURTHER AFIELD (When | Where | What | Issue);
#     de_agenda's committee table, dated by the feed's publication stamp, is
#     no longer the week ahead;
#   * KEY QUESTIONS: Kleine and Große Anfragen on our ground from the last
#     three weeks, scored 2 or 3 (an unscored tier-1 one counts 2);
#   * PETITIONS (the old "Open for co-signature", whose closing dates are
#     also DEADLINE rows of the tables) and GOVERNMENT PUBLICATIONS (gov_docs,
#     when another collector fills it for de);
#   * Decisions needed, then REFERENCE: every section the edition carried,
#     demoted one level: the bills board (now with Where and Next), Top
#     lines, the recorded votes (Bundestag, then the Länder), Coming up,
#     questions, amendments, committee reports, secondary legislation,
#     concluded and lapsed, Karlsruhe, the speakers, Watching and Coverage.
#
# The DM and the review window are unchanged in how they work; the DM gains
# the countdown's lines (sitting days, big dates, this week).

KEY_QUESTION_TYPES = ("Kleine Anfrage", "Große Anfrage")
_BTD = re.compile(r"/btd/(\d{2})/\d+/\d{2}0*(\d+)\.pdf")
_DE_COUNTRY = {}


def _country():
    """The German reader adapter (src/editions/de.py), which the shared
    countdown reads (cc 'de')."""
    if "c" not in _DE_COUNTRY:
        from src.editions import de as de_edition
        _DE_COUNTRY["c"] = de_edition.COUNTRY
    return _DE_COUNTRY["c"]


def drucksache_of(url):
    """'21/3873' from a Bundestag paper's address
    (https://dserver.bundestag.de/btd/21/038/2103873.pdf), or None."""
    m = _BTD.search(url or "")
    return "{0}/{1}".format(m.group(1), m.group(2)) if m else None


def drucksache_vorgaenge(conn):
    """{Drucksache number: {Vorgang ids}}: committee reports (their own
    number and the papers they report on) and amendments name the Vorgang
    they belong to. de_vorgaenge itself carries no Drucksache numbers."""
    out = {}

    def add(num, vid):
        if num and vid:
            out.setdefault(num.replace("drucksache:", "").strip(), set()).add(str(vid))
    for table, extra in (("de_committee_reports", True), ("de_amendments", False)):
        try:
            got = conn.execute("SELECT doc_id, vorgang_id{0} FROM {1}".format(
                ", parent_drucksachen" if extra else "", table)).fetchall()
        except sqlite3.OperationalError:
            continue
        for r in got:
            add(r["doc_id"], r["vorgang_id"])
            if extra:
                try:
                    for p in json.loads(r["parent_drucksachen"] or "[]"):
                        add(str(p), r["vorgang_id"])
                except (TypeError, ValueError):
                    pass
    return out


def _row_vorgaenge(row, dmap):
    keys = list(row.board_keys or row.keys or [])
    return [v for k in keys for v in sorted(dmap.get(str(k), ()))]


def bundestag_votes_for_context(conn, today):
    """The Bundestag's recorded votes of the last year as the country
    countdown's context reads them (src/country_countdown.context_for): the
    Drucksache each voted on is its watch_key, so a plenary point naming the
    same paper finds its last vote."""
    since = (datetime.date.fromisoformat(today) - datetime.timedelta(days=365)).isoformat()
    try:
        got = conn.execute("SELECT * FROM de_divisions WHERE parliament = ? AND date >= ? AND date <= ? "
                           "ORDER BY date DESC, vote_id DESC", (BUNDESTAG, since, today)).fetchall()
    except sqlite3.OperationalError:
        return []
    out = []
    for r in got:
        out.append({"key": str(r["vote_id"]), "watch_key": drucksache_of(r["document_url"]),
                    "date": r["date"], "title": oneline(r["label"]),
                    "url": r["document_url"],
                    "lines": ["Tally: {0} yes, {1} no, {2} abstaining; {3}".format(
                        r["yes"] or 0, r["no"] or 0, r["abstain"] or 0,
                        "angenommen" if r["accepted"] else "abgelehnt")]})
    return out


def countdown(conn, today, vgs=None):
    """The countdown's rows and lines: {rows, big, line, missing, gone,
    board_next, inherited}. `vgs` are the Vorgänge the edition reads (the
    review honoured), for the scores a row takes from its papers."""
    from src import country_countdown as ccd, country_edition as ce
    country = _country()
    wl = ce.watchlist_of(country)
    gone = []
    rows = ccd.timeline(conn, country, today, wl, None, gone)
    if not SHOW_PETITIONS:              # the one-line revert covers the tables' rows too
        rows = [r for r in rows if not str((r.item or {}).get("key") or "").startswith("pet:de:")]
    dmap = drucksache_vorgaenge(conn)
    by_id = {str(r["vorgang_id"]): r for r in (vgs or [])}
    inherited = 0
    for r in rows:
        it = r.item or {}
        if r.score is None and it.get("de_score") is not None:     # a petition the German judge read
            r.score, r.note = it["de_score"], ce.clean(it.get("de_why")) or r.note
            continue
        if r.score is not None:
            continue
        best = None
        for vid in _row_vorgaenge(r, dmap):
            v = by_id.get(vid)
            if v is not None and _score(v) is not None and (best is None or _score(v) > _score(best)):
                best = v
        if best is not None:
            inherited += 1
            r.score = _score(best)
            why = _why(best).strip()
            r.note = "From the Vorgang it takes up, [{0}]({1}): {2}".format(
                _clip(oneline(best["titel"]), 90), _dip(best["vorgang_id"], best["titel"]),
                why or "scored {0} by the judge".format(_score(best)))
    ccd.mark_big(rows, today)
    big = sorted((r for r in rows if r.big), key=lambda r: r.sort_key())
    if big:
        votes = bundestag_votes_for_context(conn, today)
        year = ccd.windows(today)[0].year
        for r in big:
            r.context = ccd.context_for(r, votes, year)
    line, missing = ccd.sitting_line(conn, country, today, rows)
    missing = list(missing) + ["the Bundesrat (its plenary calendar is not collected)"]
    board_next = {}
    for r in sorted(rows, key=lambda r: r.sort_key()):
        if r.running:
            continue
        for vid in _row_vorgaenge(r, dmap):
            board_next.setdefault(vid, r)
    return {"rows": rows, "big": big, "line": line, "missing": missing, "gone": gone,
            "board_next": board_next, "inherited": inherited}


ANSWERED_QUESTION_TYPES = KEY_QUESTION_TYPES + ("Schriftliche Frage", "Mündliche Frage")


def stored_answers(conn):
    """{vorgang id: pq_answers row} for the Bundestag's questions whose answer
    src/pq_answers_de.py has read from DIP; {} when the store has none."""
    if conn is None:
        return {}
    try:
        rows = conn.execute("SELECT question_key, status, answered, due, ministry, answered_by, asker, "
                            "key_line, url FROM pq_answers WHERE cc='de'").fetchall()
    except Exception:                                   # noqa: BLE001 - pre-migration store
        return {}
    return {str(r["question_key"]): dict(r) for r in rows}


def key_questions(vgs, today, limit=6, conn=None):
    """Key questions, as the UK's (src/countdown.key_questions): the questions
    on our ground the Federal Government ANSWERED in the last three weeks, and
    the Kleine and Große Anfragen dated in them, scored 2 or 3 by the judge
    (unscored: tier 1 counts 2), one asker's questions of one day on one area
    as one row, best first; as src/country_countdown.render_key_questions
    reads them. With `conn`, a row's why is the session judge's two-sentence
    line where written (src/country_whylines.py, 19 October 2026).

    THE ANSWERS (23 October 2026: Chris, 'Do whatever else is possible for
    parity'). The 441 answers src/pq_answers_de.py has read from DIP (the
    Antwort Drucksache of a Kleine or Große Anfrage, a Schriftliche Frage's
    block in the week's collected Drucksache, a Mündliche Frage's turn in the
    Plenarprotokoll) now reach the block: a Schriftliche or Mündliche Frage
    answered in the window is a row, dated by its answer, under the member
    who asked, and every row carries the answering ministry and the answer's
    key line, one sentence verbatim (never the answer: CLAUDE.md)."""
    since = (datetime.date.fromisoformat(today) - datetime.timedelta(days=21)).isoformat()
    answers = stored_answers(conn)
    picked = []
    for r in vgs:
        typ = (r["vorgangstyp"] or "")
        if typ not in ANSWERED_QUESTION_TYPES or hidden_only(r):
            continue
        a = answers.get(str(r["vorgang_id"]))
        got = a if a and a["status"] in ("answered", "partial") and a["answered"] else None
        d = str(r["datum"] or "")[:10]
        if got and since <= got["answered"][:10] <= today:
            d = got["answered"][:10]
        elif typ not in KEY_QUESTION_TYPES or not d or d < since or d > today:
            continue
        s = _score(r)
        s = s if s is not None else (2 if r["tier"] == 1 else 1)
        if s >= 2:
            picked.append((s, d, r, a))
    clusters, index = [], {}
    for s, d, r, a in sorted(picked, key=lambda x: (-x[0], x[1])):
        asker = oneline(r["initiative"] or "") or oneline((a or {}).get("asker") or "")
        area = (visible_areas(r) or [0])[0]
        k = (asker.lower() or str(r["vorgang_id"]), d, area)
        c = index.get(k)
        if c is None:
            answered = "beantwortet" == (r["stand"] or "").strip().lower() or (
                a is not None and a["status"] in ("answered", "partial"))
            c = {"date": d, "asker": asker, "party": "", "addressee": "",
                 "answered": "answered" if answered else None,
                 "score": s, "url": _dip(r["vorgang_id"], r["titel"]), "why": _why(r).strip() or None,
                 "areas": visible_areas(r), "refs": [], "titles": [], "where": "BUNDESTAG",
                 "answer": None}
            index[k] = c
            clusters.append(c)
        if a is not None and (c["answer"] is None or (a.get("key_line") and not c["answer"].get("key_line"))):
            c["answer"] = {"status": a["status"], "answered": a["answered"], "due": a["due"],
                           "ministry": a["ministry"], "key_line": a["key_line"]}
        c["refs"].append(str(r["vorgang_id"]))
        t = _clip(oneline(r["titel"]), 160)
        if t and t not in c["titles"]:
            c["titles"].append(t)
    if conn is not None:
        from src import country_whylines
        lines = country_whylines.load(conn, "de")
        for c in clusters:
            line = country_whylines.question_line(lines, "de", c["refs"])
            if line:
                c["why"], c["whyline"] = line, True
    clusters.sort(key=lambda c: c["date"] or "", reverse=True)
    clusters.sort(key=lambda c: -c["score"])
    return clusters[:limit]


def _sections(text):
    """(header lines, [(heading, lines)]) of a rendered Markdown edition,
    split on its '## ' headings."""
    head, secs = [], []
    for ln in text.split("\n"):
        if ln.startswith("## "):
            secs.append((ln[3:], [ln]))
        elif secs:
            secs[-1][1].append(ln)
        else:
            head.append(ln)
    return head, secs


# Reference's order, by heading prefix; a section not named here keeps its
# place at the end, before Watching.
REFERENCE_ORDER = ("Active bills board", "Top lines", "Recorded votes", "The Länder", "Coming up",
                   "Written and oral questions", "Amendments", "Committee reports",
                   "Secondary legislation", "Concluded and lapsed", "Before the Constitutional Court",
                   "Parliamentarians on our issues")
DROPPED = ("Week ahead",)          # the countdown's tables replace it


def _demote(lines):
    return ["#" + ln if re.match(r"^#{2,5} ", ln) else ln for ln in lines]


def _render_edition(conn, today, review=None, draft_until=None):
    """The countdown edition (see THE COUNTDOWN LAYOUT above)."""
    from src import countdown as cd, country_countdown as ccd, country_edition as ce
    vgs, _ = split_hidden(ours(conn, "de_vorgaenge", "datum"))
    cdn = countdown(conn, today, vgs)
    head, secs = _sections(_render_classic(conn, today, review, draft_until,
                                           board_next=cdn["board_next"]))
    named = {}
    for title, body in secs:
        named.setdefault(title, body)

    def take(prefix):
        for title in list(named):
            if title.startswith(prefix):
                return named.pop(title)
        return None

    ws, we, fs, he = ccd.windows(today)
    out = list(head)
    while out and out[-1] == "":
        out.pop()
    out.append("")
    if cdn["line"]:
        out += ["*Sitting this week:* {0}".format(cdn["line"]), ""]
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
    kq = key_questions(vgs, today, conn=conn)
    block = ccd.render_key_questions(kq)
    if block:
        out.append(block.replace("several from one member on one day as one row",
                                 "Kleine and Große Anfragen and the questions the Federal Government "
                                 "answered, several from one Fraktion or member on one day as one row, "
                                 "each with the answer's key line where DIP's answer has been read"))
    pets = take("Open for co-signature")
    if pets:
        pets[0] = pets[0].replace("## Open for co-signature", "## Petitions · open for co-signature", 1)
        out += pets
    pubs, pub_note = ccd.publications(conn, _country(), (ws - datetime.timedelta(days=7)).isoformat(),
                                      today)
    block = ccd.render_publications(pubs, _country())
    if block:
        out.append(block)
    # The UK-style 'Secondary legislation' block (23 October 2026: Chris,
    # parity for the leaders): the Verordnungen on our ground in sec_leg
    # (src/secondary_leg_sources/de.py: every Rechtsverordnung in DIP with its
    # Bundesrat and Bundestag steps and promulgation, the ministries' drafts
    # from gov docs), each with its procedure and status, as the other
    # countdown editions print it (src/country_countdown.secondary_leg_block).
    # When it prints, the older Reference table of Rechtsverordnung Vorgänge
    # (stage words only) is left out, so nothing shows twice.
    block = ccd.secondary_leg_block(conn, ["de"], (ws - datetime.timedelta(days=7)).isoformat(), today)
    if block:
        out.append(block)
        take("Secondary legislation")
    dec = take("Decisions needed")
    if dec:
        out += dec
    for d in DROPPED:
        take(d)

    ref = []
    for prefix in REFERENCE_ORDER:
        got = take(prefix)
        if got:
            ref += got
    watching = take("Watching")
    for title in list(named):
        ref += named.pop(title)
    if watching:
        ref += watching
    notes = countdown_notes(conn, today, cdn, pub_note, kq)
    ref += ["## Coverage notes", ""] + ["- " + n for n in notes] + [""]
    out += ["## Reference", ""] + _demote(ref)
    text = "\n".join(out)
    while "\n\n\n" in text:
        text = text.replace("\n\n\n", "\n\n")
    return text.rstrip("\n") + "\n"


def countdown_notes(conn, today, cdn, pub_note, kq):
    """Coverage lines for the countdown's own blocks."""
    from src import agenda, countdown as cd, country_countdown as ccd
    _ws, _we, _fs, he = ccd.windows(today)
    rows = cdn["rows"]
    run = agenda.latest_run(conn, "de")
    notes = ["Countdown: the tables read the shared agenda (country_agenda, src/agendas/de.py: "
             "the Bundestag's plenary Tagesordnung, dated by its sitting days, and its committees' "
             "sittings), {0} row(s) on our ground to {1}{2}. The committee feed's publication "
             "dates (de_agenda) no longer make the week ahead.".format(
                 len(rows), cd.day_label(he.isoformat()),
                 "; agenda read {0} (agenda run {1})".format(cd.day_label(run[0]), run[0]) if run else
                 "; no agenda run is stored yet, so the tables hold only petition deadlines")]
    if run and run[5]:
        notes.append("The agenda's own state: {0}.".format(oneline(run[5]).rstrip(".")))
    if cdn["missing"]:
        notes.append("Sitting days: no published calendar read for {0}, so the line leaves it out."
                     .format(" or ".join(cdn["missing"])))
    if not ccd._table(conn, "regional_agenda"):
        notes.append("The Landtage's forward agendas: not collected yet (regional_agenda).")
    if pub_note:
        notes.append(pub_note)
    from src import secondary_leg
    notes += secondary_leg.coverage_lines(conn, "de")      # 23 October 2026: Chris, parity for the leaders
    if cdn["gone"]:
        from src import country_edition as ce
        notes.append("Left out of the tables: {0}.".format(ce.dropped_text(cdn["gone"])))
    judged = sum(1 for r in rows if r.score is not None)
    notes.append("Big dates are rows scored 3 ({0} of {1} row(s) carry a score; {2} take it from "
                 "the Vorgang whose papers they take up, until the free session judge reads the "
                 "row itself); a row with no score shows on its tier and is never a big date."
                 .format(judged, len(rows), cdn["inherited"]))
    if not kq:
        notes.append("Key questions: no Kleine or Große Anfrage, and no question answered, on our "
                     "ground scored 2 or 3 (or tier 1 while unread) in the last three weeks.")
    return notes


def dm_countdown_lines(conn, today):
    """The countdown's lines for the DM, as the country editions' DMs carry
    them (src/country_countdown.dm_lines): sitting days, each big date, and
    this week's first rows."""
    from src import countdown as cd, country_countdown as ccd
    try:
        vgs, _ = split_hidden(ours(conn, "de_vorgaenge", "datum"))     # the review, when set, honoured
        cdn = countdown(conn, today, vgs)
    except Exception as exc:                                # noqa: BLE001 - say so, never hide it
        return [":grey_question: countdown unavailable: {0}".format(str(exc)[:120])]
    out = []
    if cdn["line"]:
        out.append("_Sitting this week: {0}_".format(cdn["line"]))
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
    if further:
        out.append("*Further afield*: {0} row(s) to {1}.".format(
            len(further), cd.day_label(ccd.windows(today)[3].isoformat())))
    return out


def _render_classic(conn, today, review=None, draft_until=None, board_next=None):
    """The German edition's sections as they were before the countdown
    (16 October 2026): _render_edition reorders them under Reference.
    `board_next` ({vorgang id: countdown row}) adds the board's Where and
    Next columns.

    The German edition in the WESTMINSTER frame (Christopher, 22 September
    2026: "Can it be framed like the Westminster one?").

    The first draft used the EU's grammar -- a heading per item with bulleted
    detail underneath -- which reads as a list of documents rather than a
    briefing. Westminster's shape is a dated header, Top lines capped at six,
    and then TABLES, so a reader scans a column of why-lines instead of
    twenty-five stacked headings. Germany takes the same shape.

    What Germany keeps that Westminster has no need of: the standing note
    on who has checked the taxonomy, the Länder thinness disclosure, and the
    migration suppression count. Those are not decoration and they do not
    move into a footnote.
    """
    names = area_names()
    docs, docs_hidden = split_hidden(ours(conn, "de_documents", "datum"))
    vgs, vgs_hidden = split_hidden(ours(conn, "de_vorgaenge", "datum"))
    bt, bt_hidden = split_hidden(divisions(conn, bundestag=True))
    ld, ld_hidden = split_hidden(divisions(conn, bundestag=False))
    collated = docs_hidden + vgs_hidden + bt_hidden + ld_hidden
    # The window is applied AFTER the hidden split, so the migration
    # suppression count still covers the whole store, as it always has.
    bt, bt_older = current_legislature(conn, bt)
    ld, ld_older = current_legislature(conn, ld)

    lines = ["# German Monitor",
             "### Week commencing Monday {0} | Edition {1} | TAXONOMY {2} "
             "SIGNED OFF".format(today, edition_number(today),
                                 TAXONOMY_VERSION),
             ""]
    if draft_until:
        lines += [edition_review.draft_line(draft_until), ""]
    if edition_review.note_line(review):
        lines += [edition_review.note_line(review), ""]
    lines.append(HONESTY)
    lines.append("")

    # --- Top lines ---
    live, concluded, lapsed = by_stage(vgs)
    concluded, concluded_older = windowed(concluded, "datum", today,
                                          WINDOW_DAYS["vorgaenge"])
    lapsed, lapsed_older = windowed(lapsed, "datum", today,
                                    WINDOW_DAYS["vorgaenge"])
    tops = top_lines(live, bt, ld, names)
    lines.append("## Top lines")
    lines.append("")
    if tops:
        lines += tops
    else:
        lines.append("*Nothing scored a campaign trigger this week.*")
    lines.append("")

    # --- Decisions needed, directly under Top lines (Westminster's order) ---
    mentions = [(oneline(r["titel"] or ""), _why(r)) for r in live + concluded]
    block = decisions_block(today, mentions)
    if block:
        lines.append(block)
        lines.append("")

    # --- Week ahead: the only section that names a DATE ---
    ahead, all_ahead, horizon = week_ahead(conn, today)
    lines.append("## Week ahead")
    lines.append("")
    if ahead:
        lines.append("| When | Committee | Open? | Areas | On the agenda |")
        lines.append("|---|---|---|---|---|")
        for r in ahead:
            lines.append("| {0}{1} | [{2}]({3}) | {4} | {5} | {6} |".format(
                r["date"] or "?",
                " " + r["time"] if r["time"] else "",
                (r["committee"] or "?").replace("|", "/"), r["url"],
                r["openness"] or "?", _areas(r, names) or "?",
                " ".join((r["excerpt"] or "-").split())[:160].replace("|", "/")))
        lines.append("")
    else:
        lines.append("*No sitting on our ground in the published agendas.*")
        lines.append("")
    if all_ahead or horizon:
        per_day = {}
        for r in all_ahead:
            per_day[r["date"]] = per_day.get(r["date"], 0) + 1
        lines.append("Sittings published ahead: " + (" · ".join(
            "{0} ({1})".format(d, n) for d, n in sorted(per_day.items()))
            or "none") + ". **The feed reaches {0}** -- it is a rolling "
            "window of the days immediately ahead, not a term calendar, so a "
            "quiet section here may mean the Bundestag has published no "
            "further agendas yet rather than that nothing is coming."
            .format(horizon or "no dated sitting"))
        lines.append("")

    # --- THE DEADLINE SECTION. Germany's only one. ---
    pets = petitions(conn, today)
    if pets or SHOW_PETITIONS:
        lines.append("## Open for co-signature ({0})".format(len(pets)))
        lines.append("")
        lines.append("*The only German section with a DATE TO ACT ON. A "
                     "Bundestag e-petition open for co-signature closes on a "
                     "published day; everything else in this edition reports "
                     "what is happening rather than what can still be done "
                     "about it.*")
        lines.append("")
        if pets:
            lines.append("| Petition | Areas | Closes | Signatures | "
                         "Why it matters |")
            lines.append("|---|---|---|---|---|")
            for r in pets:
                days, flag = band(r["closes"], today)
                lines.append("| [{0}]({1}) | {2} | {3} ({4} days, {5}) | {6} "
                             "| {7} |".format(
                                 oneline(r["title"] or "?").replace("|", "/"),
                                 r["url"] or "", _areas(r, names) or "?",
                                 r["closes"] or "?",
                                 "?" if days is None else days, flag,
                                 r["signatures"] if r["signatures"] is not None
                                 else "?",
                                 _why(r).strip().replace("|", "/") or "-"))
            lines.append("")
        else:
            lines.append("*Nothing on our ground is open for co-signature.*")
            lines.append("")

    # --- Coming up: the live items, most imminent first ---
    lines.append("## Coming up ({0} live)".format(len(live)))
    lines.append("")
    lines.append("*Ordered by how close each is to a decision. A "
                 "Beschlussempfehlung is tabled FOR a vote; a fresh referral "
                 "may sit for months. Concluded and lapsed business is "
                 "counted below, not listed.*")
    lines.append("")
    if not live:
        lines.append("Nothing cleared the bar this week. The watching counts "
                     "below are the proof it was looked at, not a filter's "
                     "silence." if not (docs_hidden + vgs_hidden) else
                     "Nothing to show: the {0} item(s) that matched are on "
                     "migration alone, which is collated and never "
                     "campaigned.".format(docs_hidden + vgs_hidden))
        lines.append("")
    else:
        lines.append("| Vorgang | Areas | Type | Stage | Why it matters |")
        lines.append("|---|---|---|---|---|")
        for r in live[:25]:
            score = _score(r)
            lines.append("| {0}[{1}]({2}) | {3} | {4} | {5} | {6} |".format(
                "**[{0}]** ".format(score) if score is not None else "**[-]** ",
                oneline(r["titel"] or "?").replace("|", "/"),
                _dip(r["vorgang_id"], r["titel"]), _areas(r, names) or "?",
                (r["vorgangstyp"] or "?").replace("|", "/"),
                (r["stand"] or "?").replace("|", "/"),
                _why(r).strip().replace("|", "/") or "-"))
        lines.append("")
        if len(live) > 25:
            lines.append("_...and {0} more live on our ground; the store "
                         "holds them all._".format(len(live) - 25))
            lines.append("")
    if docs:
        lines.append("**Papers behind them** (Drucksachen whose *body* "
                     "matched, not just a title):")
        lines.append("")
        lines.append("| Drucksache | Areas | Why it matters |")
        lines.append("|---|---|---|")
        for r in docs[:15]:
            lines.append("| **[{0}]** {1} | {2} | {3} |".format(
                "-" if _score(r) is None else _score(r),
                oneline(r["titel"] or "?").replace("|", "/"),
                _areas(r, names) or "?",
                _why(r).strip().replace("|", "/") or "-"))
        lines.append("")

    # --- Written questions: 216 on our ground and never shown until now ---
    qs = of_type(live + concluded, QUESTION_TYPES)
    if qs:
        top_qs = [r for r in qs if (_score(r) or 0) >= 3]
        lines.append("## Written and oral questions ({0})".format(len(qs)))
        lines.append("")
        lines.append("*A question is a position stated on the record, and an "
                     "ANSWER is the government stating one back. Scored 3 "
                     "below; the rest are counted by type.*")
        lines.append("")
        if top_qs:
            lines.append("| Question | Type | Areas | Stage | Why it matters | Answer |")
            lines.append("|---|---|---|---|---|---|")
            for r in top_qs[:12]:
                lines.append("| [{0}]({1}) | {2} | {3} | {4} | {5} | {6} |".format(
                    oneline(r["titel"] or "?").replace("|", "/"),
                    _dip(r["vorgang_id"], r["titel"]),
                    (r["vorgangstyp"] or "?").replace("|", "/"),
                    _areas(r, names) or "?",
                    (r["stand"] or "?").replace("|", "/"),
                    _why(r).strip().replace("|", "/") or "-",
                    _answer_line(conn, r["vorgang_id"])))
            lines.append("")
            if len(top_qs) > 12:
                lines.append("_...and {0} more scored 3._".format(
                    len(top_qs) - 12))
                lines.append("")
        by_type = {}
        for r in qs:
            by_type[r["vorgangstyp"] or "?"] = by_type.get(
                r["vorgangstyp"] or "?", 0) + 1
        lines.append("By type: " + " · ".join(
            "{0} ({1})".format(k, v)
            for k, v in sorted(by_type.items(), key=lambda x: -x[1])) + ".")
        lines.append("")

    # --- Active bills board ---
    bills = of_type(live + concluded, BILL_TYPES)
    if bills:
        lines.append("## Active bills board ({0})".format(len(bills)))
        lines.append("")
        lines.append("| Bill | Where | Next | Brought by | Areas | Stage | Movement | "
                     "Why it matters |")
        lines.append("|---|---|---|---|---|---|---|---|")
        for r in bills:
            n = (board_next or {}).get(str(r["vorgang_id"]))
            lines.append("| [{0}]({1}) | {2} | {3} | {4} | {5} | {6} | {7} | {8} |".format(
                oneline(r["titel"] or "?").replace("|", "/"),
                _dip(r["vorgang_id"], r["titel"]),
                n.where if n else "-",
                "{0}{1}".format(n.when, ", " + n.detail if n.detail else "").replace("|", "/")
                if n else "none set",
                (r["initiative"] or "?").replace("|", "/"),
                _areas(r, names) or "?",
                (r["stand"] or "?").replace("|", "/"),
                movement(r),
                _why(r).strip().replace("|", "/") or "-"))
        lines.append("")
        lines.append(MOVEMENT_NOTE)
        lines.append("")

    # --- Amendments to those bills ---
    amds, amds_older = windowed(amendments(conn), "datum", today,
                                WINDOW_DAYS["amendments"])
    if amds or amds_older:
        lines.append("## Amendments ({0})".format(len(amds)))
        lines.append("")
        note = outside(amds_older, WINDOW_DAYS["amendments"])
        if note:
            lines.append(note)
            lines.append("")
        if amds:
            lines.append("| Moved | By | To which bill | Areas | Amendment |")
            lines.append("|---|---|---|---|---|")
        for r in amds[:15]:
            bill = oneline(r["vorgang_titel"] or "?").replace("|", "/")
            if r["inherited"]:
                # DISCLOSED: an Änderungsantrag's own title is procedure, so
                # nearly all of these are on our ground because of the BILL
                # they amend, not because of anything they say.
                bill += " _(areas from the bill, not the amendment)_"
            lines.append("| {0} | {1} | {2} | {3} | [{4}]({5}) |".format(
                r["datum"] or "?",
                oneline(r["urheber"] or "?").replace("|", "/"), bill,
                _areas(r, names) or "?",
                r["doc_id"].replace("drucksache:", "Drs. "),
                r["url"] or ""))
        lines.append("")

    # --- Committee reports and what has been laid before the House ---
    reports, laid = committee_reports(conn)
    reports, reports_older = windowed(reports, "datum", today,
                                      WINDOW_DAYS["committee_reports"])
    laid, laid_older = windowed(laid, "datum", today,
                                WINDOW_DAYS["committee_reports"])
    if reports or laid or reports_older or laid_older:
        lines.append("## Committee reports and laid papers ({0})".format(
            len(reports) + len(laid)))
        lines.append("")
        note = outside(reports_older + laid_older, WINDOW_DAYS["committee_reports"])
        if note:
            lines.append(note)
            lines.append("")
        if reports:
            lines.append("*A Beschlussempfehlung is the committee telling the "
                         "House what to do with a bill, published BEFORE the "
                         "vote -- the most actionable moment in a bill's "
                         "life.*")
            lines.append("")
            lines.append("| Published | Committee | Areas | Report | "
                         "Reports on |")
            lines.append("|---|---|---|---|---|")
            for r in reports[:12]:
                title = oneline(r["titel"] or "?").replace("|", "/")
                link = "[{0}]({1})".format(title[:110], r["url"]) if r["url"] \
                    else title[:110]
                if r["inherited"]:
                    link += " _(areas from the paper it reports on)_"
                try:
                    parents = ", ".join(json.loads(
                        r["parent_drucksachen"] or "[]")[:3]) or "-"
                except (TypeError, ValueError):
                    parents = "-"
                lines.append("| {0} | {1} | {2} | {3} | {4} |".format(
                    r["datum"] or "?",
                    oneline(r["committee"] or "not yet published by DIP")
                    .replace("|", "/")[:44],
                    _areas(r, names) or "?", link, parents))
            lines.append("")
        if laid:
            lines.append("**Laid before the House** (Unterrichtungen -- the "
                         "Government, the Commission or an oversight body "
                         "reporting in):")
            lines.append("")
            lines.append("| Published | From | Areas | Paper |")
            lines.append("|---|---|---|---|")
            for r in laid[:8]:
                title = oneline(r["titel"] or "?").replace("|", "/")
                lines.append("| {0} | {1} | {2} | {3} |".format(
                    r["datum"] or "?",
                    oneline(r["committee"] or "?").replace("|", "/")[:36],
                    _areas(r, names) or "?",
                    "[{0}]({1})".format(title[:100], r["url"]) if r["url"]
                    else title[:100]))
            lines.append("")

    # --- Secondary legislation ---
    sis = of_type(live + concluded, SI_TYPES)
    if sis:
        lines.append("## Secondary legislation ({0})".format(len(sis)))
        lines.append("")
        lines.append("| Instrument | Areas | Stage | Why it matters |")
        lines.append("|---|---|---|---|")
        for r in sis:
            lines.append("| [{0}]({1}) | {2} | {3} | {4} |".format(
                oneline(r["titel"] or "?").replace("|", "/"),
                _dip(r["vorgang_id"], r["titel"]),
                _areas(r, names) or "?",
                (r["stand"] or "?").replace("|", "/"),
                _why(r).strip().replace("|", "/") or "-"))
        lines.append("")

    # --- Concluded and lapsed: counted, and the notable ones named ---
    # NOT dropped. A bill that PASSED is finished business and still the most
    # important thing that happened, so anything the judge scored 3 is named
    # even though it is over; the rest are a count. Silence here would mean a
    # law could be adopted and never appear in any edition.
    if concluded or lapsed or concluded_older or lapsed_older:
        lines.append("## Concluded and lapsed ({0} concluded, {1} lapsed)"
                     .format(len(concluded), len(lapsed)))
        lines.append("")
        note = outside(concluded_older + lapsed_older, WINDOW_DAYS["vorgaenge"])
        if note:
            lines.append(note)
            lines.append("")
        notable = [r for r in concluded + lapsed if (_score(r) or 0) >= 3]
        if notable:
            lines.append("*Closed business, so it is below Coming up. An "
                         "answered written question is here because the "
                         "ANSWER is new -- it is the government stating a "
                         "position on the record, which is worth reading "
                         "even though the question itself is finished.*")
            lines.append("")
            lines.append("| Outcome | Vorgang | Areas | Why it mattered |")
            lines.append("|---|---|---|---|")
            for r in notable[:6]:
                lines.append("| {0} | [{1}]({2}) | {3} | {4} |".format(
                    (r["stand"] or "?").replace("|", "/"),
                    oneline(r["titel"] or "?").replace("|", "/"),
                    _dip(r["vorgang_id"], r["titel"]), _areas(r, names) or "?",
                    _why(r).strip().replace("|", "/") or "-"))
            if len(notable) > 6:
                lines.append("")
                lines.append("_...and {0} more scored 3 and closed; the "
                             "outcomes below count everything._".format(
                                 len(notable) - 6))
            lines.append("")
        outcomes = {}
        for r in concluded + lapsed:
            outcomes[(r["stand"] or "?")] = outcomes.get(r["stand"] or "?", 0) + 1
        lines.append("Outcomes: " + " · ".join(
            "{0} ({1})".format(k, v) for k, v in
            sorted(outcomes.items(), key=lambda x: -x[1])) + ".")
        lines.append("")

    # --- Recorded votes, as a table. NO VERDICTS. ---
    lines.append("## Recorded votes · Bundestag ({0})".format(len(bt)))
    lines.append("")
    lines.append(NO_VERDICT)
    lines.append("")
    note = outside(bt_older)
    if note:
        lines.append(note)
        lines.append("")
    if not bt:
        lines.append("No recorded vote on our ground. The Bundestag takes "
                     "them in bursts -- 68 in sixteen months -- so a quiet "
                     "week here is normal and is not evidence of anything."
                     if not bt_hidden else
                     "Nothing shown here: all {0} matched Bundestag vote(s) "
                     "are on migration alone, which is collated and never "
                     "campaigned. That is the standing rule removing them, "
                     "NOT the House being quiet.".format(bt_hidden))
        lines.append("")
    else:
        lines.append("| Date | Vote | Areas | House's result | Tally | "
                     "By Fraktion (yes/no/other) |")
        lines.append("|---|---|---|---|---|---|")
        for r in bt:
            split = fraktion_split(conn, r["vote_id"])
            label = oneline(r["label"] or "?").replace("|", "/")
            if r["inherited_from"]:
                # DISCLOSED in the row itself: a terse vote label that matched
                # nothing took its ground from the paper it voted on, and a
                # reader is entitled to know the classification is second-hand.
                label += " _(areas inherited from {0})_".format(
                    r["inherited_from"])
            lines.append("| {0} | {1} | {2} | {3} | {4}/{5}/{6}/{7} | {8} |"
                         .format(r["date"] or "?", label,
                                 _areas(r, names) or "?",
                                 "accepted" if r["accepted"] else "not accepted",
                                 r["yes"] or 0, r["no"] or 0,
                                 r["abstain"] or 0, r["absent"] or 0,
                                 _split_line(split).replace("|", "/") or "-"))
        lines.append("")
        lines.append("*Tally is yes/no/abstain/absent. The result is the "
                     "House's own, never derived from the tallies.*")
        lines.append("")

    # --- Karlsruhe ---
    jud = judgments(conn)
    if jud:
        lines.append("## Before the Constitutional Court ({0})".format(
            len(jud)))
        lines.append("")
        lines.append("*Cases the Bundesverfassungsgericht has listed to "
                     "decide. The court publishes a STAGE, never a judgment "
                     "date, so this says what is coming and cannot say when.*")
        lines.append("")
        lines.append("| Case | Senate | Areas | Stage | What it is about |")
        lines.append("|---|---|---|---|---|")
        for r in jud[:12]:
            lines.append("| {0} | {1} | {2} | {3} | {4} |".format(
                r["case_no"], (r["senat"] or "?").replace("|", "/"),
                _areas(r, names) or "?",
                oneline(r["stage"] or "?").replace("|", "/"),
                oneline(r["subject"] or "?")[:170].replace("|", "/")))
        lines.append("")

    dec = rulings(conn, today)
    if dec:
        lines.append("## Decided by the Constitutional Court ({0})".format(len(dec)))
        lines.append("")
        lines.append("*Published decisions of the last four weeks, from the federal "
                     "open data (Rechtsprechung im Internet). The tenor is the Court's "
                     "own words.*")
        lines.append("")
        lines.append("| Date | Case | Areas | Subject | Tenor |")
        lines.append("|---|---|---|---|---|")
        for r in dec[:12]:
            lines.append("| {0} | [{1}]({2}) | {3} | {4} | {5} |".format(
                r["date"] or "?", (r["case_no"] or "?").replace("|", "/"), r["url"],
                _areas(r, names) or "?", oneline(r["title"] or "?")[:170].replace("|", "/"),
                oneline(r["decision"] or "-")[:200].replace("|", "/")))
        lines.append("")

    # --- Who spoke, on our issues ---
    sp, (protos, first_read, last_read) = speeches(conn, today)
    # The session judge's English line on what each member argued (the 5CA
    # card's line, src/country_whylines.py, 19 October 2026), in place of the
    # German excerpt where written.
    from src import country_whylines
    said = country_whylines.load(conn, "de")
    lines.append("## Parliamentarians on our issues ({0})".format(len(sp)))
    lines.append("")
    if sp:
        lines.append("| Date | Member | Fraktion | Areas | What they said |")
        lines.append("|---|---|---|---|---|")
        for r in sp[:20]:
            who = oneline(r["speaker"] or "?")
            if r["person_id"] is None:
                # DISCLOSED. An unattributed speaker is usually a minister
                # without a Bundestag mandate or a member who has not voted
                # in a division we hold -- but the reader is entitled to know
                # the name was not matched to anyone, rather than assume it
                # was.
                who += " _(not matched to a member)_"
            lines.append("| {0} | {1} | {2} | {3} | {4} |".format(
                r["date"] or "?", who.replace("|", "/"),
                (r["party"] or "-").replace("|", "/"),
                _areas(r, names) or "?",
                (said.get(country_whylines.item_key("de", "speech", r["speech_id"]))
                 or " ".join((r["excerpt"] or "-").split())[:190]).replace("|", "/")))
        lines.append("")
        if len(sp) > 20:
            lines.append("_...and {0} more in the window._".format(len(sp) - 20))
            lines.append("")
    else:
        lines.append("*No speech on our ground in the protocols read.*")
        lines.append("")
    place = placements(conn)
    if place:
        lines.append("**Where members sit, from their own words** (+2 ally "
                     ".. -2 opponent), PER AREA:")
        lines.append("")
        lines.append("| Member | Fraktion | Area | Stance | Speeches |")
        lines.append("|---|---|---|---|---|")
        for r in place[:12]:
            lines.append("| {0} | {1} | {2} | {3:+.1f} | {4} |".format(
                oneline(r["speaker"] or "?").replace("|", "/"),
                (r["party"] or "-").replace("|", "/"),
                names.get(r["area"], str(r["area"])), r["avg"], r["n"]))
        lines.append("")
        lines.append("*Per area, never one number for a member. A member can "
                     "be with us on free speech and against us on family, and "
                     "a single average would brief you into the room with the "
                     "wrong idea of who you are meeting. A placement resting "
                     "on ONE speech is an anecdote, not a position; the count "
                     "is there so you can tell.*")
        lines.append("")
    lines.append("Sitting days read: **{0}**{1}. A speech is stored only when "
                 "it matches the taxonomy -- the rest are counted, never "
                 "kept, because a hundred speeches a sitting day would be a "
                 "copy of the Bundestag rather than a monitor.".format(
                     protos,
                     " ({0} to {1})".format(first_read, last_read)
                     if first_read else ""))
    lines.append("")

    # --- The Länder ---
    seen = conn.execute("SELECT COUNT(DISTINCT parliament) FROM de_divisions "
                        "WHERE parliament != ?", (BUNDESTAG,)).fetchone()[0]
    lines.append("## The Länder ({0} on our ground, {1} parliaments "
                 "collected)".format(len(ld), seen))
    lines.append("")
    lines.append(LAENDER_NOTE)
    lines.append("")
    note = outside(ld_older)
    if note:
        lines.append(note)
        lines.append("")
    if ld:
        lines.append("| Land | Date | Vote | Tally | Why it matters |")
        lines.append("|---|---|---|---|---|")
        for r in ld:
            lines.append("| {0} | {1} | {2} | {3} yes / {4} no | {5} |".format(
                r["parliament_label"] or r["parliament"], r["date"] or "?",
                oneline(r["label"] or "?").replace("|", "/"),
                r["yes"] or 0, r["no"] or 0,
                _why(r).strip().replace("|", "/") or "-"))
    else:
        lines.append("Nothing on our ground in the Land votes collected.")
    lines.append("")

    # --- Watching, and what the bar hid ---
    def counted(table):
        try:
            total = conn.execute("SELECT COUNT(*) FROM {0}".format(table)).fetchone()[0]
            matched = conn.execute(
                "SELECT COUNT(*) FROM {0} WHERE areas IS NOT NULL AND "
                "areas != '[]'".format(table)).fetchone()[0]
            below = conn.execute(
                "SELECT COUNT(*) FROM {0} WHERE areas IS NOT NULL AND areas "
                "!= '[]' AND triage_score IS NOT NULL AND triage_score < "
                "{1}".format(table, degate.FLOOR)).fetchone()[0]
            unscored = conn.execute(
                "SELECT COUNT(*) FROM {0} WHERE areas IS NOT NULL AND areas "
                "!= '[]' AND triage_score IS NULL".format(table)).fetchone()[0]
            return total, matched, below, unscored
        except sqlite3.OperationalError:
            return 0, 0, 0, 0

    lines.append("## Watching")
    lines.append("")
    lines.append("| Source | Collected | On our ground | Judged below the bar "
                 "| Not yet judged |")
    lines.append("|---|---|---|---|---|")
    pending = 0
    for table, label in (("de_vorgaenge", "Vorgänge (DIP)"),
                         ("de_documents", "Drucksachen (DIP)"),
                         ("de_divisions", "Recorded votes"),
                         ("de_rulings", "Constitutional Court decisions")):
        total, matched, below, unscored = counted(table)
        pending += unscored
        lines.append("| {0} | {1} | {2} | {3} | {4} |".format(
            label, total, matched, below, unscored))
    lines.append("")
    lines.append("*Drucksachen* read 0 because the weekly runs "
                 "`de_documents.py --mode terms`, which drives DIP from the "
                 "tier-1 German terms and writes Vorgänge only. The body-text "
                 "layer is `--mode window`, which is not scheduled. That zero "
                 "is a configuration choice, not a collector that failed.")
    lines.append("")
    lines.append("*Judged below the bar* is the deliberate discard: the judge "
                 "read it and scored it 0 or 1. *Not yet judged* is not a "
                 "discard at all -- those rows are SHOWN above, unscored, "
                 "because a row the judge has not reached is not a row the "
                 "judge rejected.")
    if collated:
        lines.append("")
        lines.append("**{0} item(s) matched on migration alone** and are "
                     "collated, never campaigned (Christopher's standing "
                     "instruction), so they are not shown above. They are in "
                     "the store. An item carrying migration AND another area "
                     "does appear, under the other area.".format(collated))
    if pending:
        lines.append("")
        lines.append("**{0} matched row(s) await the judge.** Run "
                     "`python3 tools/de_triage.py`.".format(pending))
    lines.append("")

    gaps = conn.execute("SELECT feed, detail FROM gaps WHERE feed LIKE 'de-%' "
                        "AND edition = ?", (today,)).fetchall()
    lines.append("Gaps: none." if not gaps else "Gaps: " + "; ".join(
        "{0}: {1}".format(g["feed"], g["detail"]) for g in gaps))
    lines.append("")
    if review is not None and review.changed():
        cut, edited = review.counts()
        lines.append("Review: {0} item(s) cut in review, {1} edited "
                     "(reviews/de-review-{2}.md).".format(cut, edited, today))
        lines.append("")

    return "\n".join(lines)


def dm_summary(conn, today, review=None):
    """The German week in one Slack message, sent as a DM. With `review`
    (the review window), cut rows leave, edited rows carry the reviewer's
    line, and a line says what the review changed."""
    with _reviewing(review):
        text = _dm_summary(conn, today)
    said = edition_review.dm_review_line(review)
    if said:
        text += "\n\n" + said
    return text


def _dm_summary(conn, today):
    """The German week in one Slack message, sent as a DM.

    The channel is deliberately not posted. Scored items lead, the counts keep
    it honest, the edition file carries the rest -- and the honesty note comes
    with it, because a DM is the surface most likely to be forwarded without
    the edition attached.
    """
    names = area_names()
    scored = []
    for table, datecol, titlecol in (("de_vorgaenge", "datum", "titel"),
                                     ("de_documents", "datum", "titel"),
                                     ("de_divisions", "date", "label")):
        try:
            rows = conn.execute(
                "SELECT * FROM {0} WHERE areas IS NOT NULL AND areas != '[]' "
                "AND triage_score IS NOT NULL".format(table)).fetchall()
        except Exception:                                   # noqa: BLE001
            continue
        for r in reviewed(table, rows):
            if hidden_only(r):
                continue        # migration alone: collated, never campaigned
            scored.append((r["triage_score"], r[datecol] or "",
                           r[titlecol] or "?", r["why_it_matters"] or "",
                           _areas(r, names)))
    # Highest score first, then the MOST RECENT. The first draft sorted
    # (-score, date) ascending, which put the oldest item at the top: a
    # weekly DM led with six Vorgänge from 2024.
    scored.sort(key=lambda x: (x[0] or 0, x[1] or ""), reverse=True)

    # One story, one line: a division and the paper it voted on share a
    # subject, and two lines for one story reads as two findings.
    seen, deduped = set(), []
    for item in scored:
        key = (item[2] or "").lower()[:55]
        if key in seen:
            continue
        seen.add(key)
        deduped.append(item)
    scored = deduped

    lines = [":de: *German Monitor - week commencing {0}*".format(today), ""]
    lines.append("_Areas come from the German taxonomy ({0}), {1}._".format(
        TAXONOMY_VERSION, TAXONOMY_STATUS))
    lines.append("")
    # The countdown's lines (16 October 2026), as the country editions' DMs.
    ahead = dm_countdown_lines(conn, today)
    if ahead:
        lines += ahead + [""]

    top = [s for s in scored if (s[0] or 0) >= degate.FLOOR]
    if top:
        lines.append("*On our ground:*")
        for score, date, title, why, areas in top[:6]:
            lines.append("• *[{0}]* {1} ({2})".format(
                score, _clip(oneline(title), 90), date or "?"))
            if why:
                lines.append("   _{0}_".format(why))
    else:
        lines.append("_Nothing cleared the digest bar this week._")

    try:
        bt = conn.execute(
            "SELECT COUNT(*) FROM de_divisions WHERE parliament = ?",
            (BUNDESTAG,)).fetchone()[0]
        vg = conn.execute(
            "SELECT COUNT(*), SUM(areas IS NOT NULL AND areas != '[]') "
            "FROM de_vorgaenge").fetchone()
        lines.append("")
        lines.append("{0} Vorgänge held, {1} on our ground; {2} Bundestag "
                     "recorded votes collected. Full edition: "
                     "`editions/de-monitor-{3}.md`.".format(
                         vg[0] or 0, int(vg[1] or 0), bt, today))
    except Exception as exc:                                # noqa: BLE001
        # SAY SO. A DM that cannot count is worth knowing about; the EU
        # monitor swallowed exactly this and read as "nothing to report".
        lines.append("")
        lines.append(":grey_question: counts unavailable: {0}".format(
            str(exc)[:120]))

    try:
        pending = 0
        for table in ("de_vorgaenge", "de_documents", "de_divisions"):
            pending += conn.execute(
                "SELECT COUNT(*) FROM {0} WHERE areas IS NOT NULL AND areas "
                "!= '[]' AND triage_score IS NULL".format(table)).fetchone()[0]
        if pending:
            lines.append("")
            lines.append(":warning: *{0} matched row(s) await the judge* - "
                         "they render unscored rather than hidden, but "
                         "nothing has said whether they matter.".format(
                             pending))
    except Exception as exc:                                # noqa: BLE001
        lines.append("")
        lines.append(":grey_question: triage backlog uncountable: {0}".format(
            str(exc)[:120]))

    return "\n".join(lines)


def rewrite(conn, today):
    """Rewrite an edition in place, as the Monday session judge does
    (jobs/europe-session-judge.sh): while its review window is open, still a
    draft with the review honoured, and the review file regenerated keeping
    every decision; otherwise exactly render_edition(conn, today)."""
    st = edition_review.state("de", today)
    review = edition_review.load("de", today) if st else None
    draft = st["deadline"] if st and not st.get("published_at") else None
    path = render_edition(conn, today, review=review, draft_until=draft)
    if draft:
        write_review(conn, today, draft)
    return path


def review_items(conn, today):
    """Every row the edition would show before any review, as review units
    (src/edition_review.units): Vorgänge (live ones whatever their age, the
    rest inside the edition's window), the current legislatures' recorded
    votes, and Drucksachen."""
    with _reviewing(None):
        docs, _ = split_hidden(ours(conn, "de_documents", "datum"))
        vgs, _ = split_hidden(ours(conn, "de_vorgaenge", "datum"))
        bt, _ = split_hidden(divisions(conn, bundestag=True))
        ld, _ = split_hidden(divisions(conn, bundestag=False))
    bt, _ = current_legislature(conn, bt)
    ld, _ = current_legislature(conn, ld)
    live, concluded, lapsed = by_stage(vgs)
    concluded, _ = windowed(concluded, "datum", today, WINDOW_DAYS["vorgaenge"])
    lapsed, _ = windowed(lapsed, "datum", today, WINDOW_DAYS["vorgaenge"])
    names = area_names()
    out = []
    for table, rows, kind, datecol, titlecol in (
            ("de_vorgaenge", live + concluded + lapsed, "Vorgang", "datum", "titel"),
            ("de_divisions", list(bt) + list(ld), "recorded vote", "date", "label"),
            ("de_documents", docs, "Drucksache", "datum", "titel")):
        for r in rows:
            uid = unit_id(table, r)
            label = kind
            if table == "de_vorgaenge" and r["vorgangstyp"]:
                label = "Vorgang ({0})".format(r["vorgangstyp"])
            if table == "de_divisions":
                label = "recorded vote, {0}".format(r["parliament_label"] or r["parliament"])
            out.append({"cc": "de", "kind": uid.split("|")[1], "key": uid.split("|", 2)[2],
                        "label": label, "date": str(r[datecol] or "")[:10],
                        "title": oneline(r[titlecol]), "areas": _areas(r, names),
                        "score": _score(r), "why": (_why(r) or "").strip()})
    return out


def review_entry(it):
    """An item as the review file lists it (src/edition_review.units)."""
    flags = "unscored" if it["score"] is None else "score {0}".format(it["score"])
    return (it["label"], it["date"] or "date not recorded", it["title"], it["areas"], flags,
            it["why"])


def write_review(conn, today, deadline_iso, reviews_dir=None):
    """reviews/de-review-<today>.md, merge-preserving."""
    return edition_review.write("de", today, "Germany", review_items(conn, today),
                                review_entry, deadline_iso, reviews_dir)


def main():
    conn = db.init_db(db.connect(os.path.join(ROOT, "data",
                                              "parl-monitor.db")))
    today = datetime.date.today().isoformat()
    # The review window (above): with `de` on in config/edition-review.yaml,
    # --dm opens it instead of sending; --no-review sends at once.
    st = edition_review.state("de", today)
    if (st is None and "--dm" in sys.argv and "--no-review" not in sys.argv
            and edition_review.enabled("de")):
        st = edition_review.open_window("de", today)
    review = edition_review.load("de", today) if st else None
    draft = st["deadline"] if st and not st.get("published_at") else None
    if "--edition" in sys.argv or draft:
        print("edition: {0}".format(render_edition(conn, today, review=review,
                                                   draft_until=draft)))
    if draft:
        rpath, n = write_review(conn, today, draft)
        print("review: wrote {0} ({1} entries); sent at {2} unless held".format(
            os.path.relpath(rpath, ROOT), n, edition_review.when_text(draft)))
    if "--dm-full" in sys.argv:
        # The WHOLE edition, as a Slack canvas shared with the DM recipient
        # alone (Christopher, 22 September 2026: "Dm the full edition"). A
        # canvas rather than a message because the edition is tens of
        # thousands of characters of markdown with headings and tables:
        # pasted into chat it is truncated and its structure is lost, and the
        # repo's rule is that files go to Drive, not Slack. The channel is
        # NOT given access.
        #
        # SAME EDITION, SAME CANVAS (23 September 2026). canvases.create
        # always makes a new document, so three re-sends that day left three
        # canvases standing and the weekly would have added one every Sunday.
        # The id is recorded against the edition DATE and a re-send rewrites
        # that canvas in place, so the link anyone already holds keeps
        # working and stays correct. A new week still gets a new canvas: an
        # edition is a dated record, and a permanent link whose content
        # silently became next week's would make last week's link lie.
        from src import publish
        path = os.path.join(ROOT, "editions",
                            "de-monitor-{0}.md".format(today))
        if not os.path.exists(path):
            path = render_edition(conn, today)
        with open(path, encoding="utf-8") as fh:
            markdown = fh.read()
        secrets = publish.load_secrets()
        held = conn.execute("SELECT canvas_id, revisions FROM de_canvas "
                            "WHERE edition_date = ?", (today,)).fetchone()
        if held:
            result = publish.slack_update_canvas(secrets, held[0], markdown)
            if result.get("updated"):
                conn.execute(
                    "UPDATE de_canvas SET last_updated = ?, "
                    "revisions = revisions + 1 WHERE edition_date = ?",
                    (today, today))
                conn.commit()
                print("dm-full: rewrote canvas {0} in place (revision {1}): "
                      "{2}".format(held[0], held[1] + 1,
                                   result.get("canvas_url")))
            else:
                print("dm-full: {0}".format(result))
        else:
            lead = (":de: *German Monitor - week commencing {0}* - the full "
                    "edition, shared with you alone.\n\n_Areas come from the "
                    "German taxonomy ({1}), {2}._".format(
                        today, TAXONOMY_VERSION, TAXONOMY_STATUS))
            result = publish.slack_preview_canvas(
                secrets, "German Monitor - week commencing {0}".format(today),
                markdown, lead)
            if result.get("canvas_id"):
                conn.execute(
                    "INSERT INTO de_canvas (edition_date, canvas_id, "
                    "first_published, last_updated, revisions) VALUES "
                    "(?,?,?,?,1)", (today, result["canvas_id"], today, today))
                conn.commit()
            print("dm-full: {0}".format(result))

    if "--dm" in sys.argv and draft:
        print("dm: held for review until {0} (tools/edition_review.py --publish sends it)"
              .format(edition_review.when_text(draft)))
    elif "--dm" in sys.argv and st:
        print("dm: not sent again (sent {0} after its review)".format(st.get("published_at")))
    elif "--dm" in sys.argv:
        # The channel is deliberately NOT posted: this goes to Christopher
        # alone until he says otherwise, the same hold the EU edition is
        # under.
        from src import publish
        print("dm: {0}".format(publish.slack_dm(publish.load_secrets(),
                                                dm_summary(conn, today))))
    if not {"--edition", "--dm", "--dm-full"} & set(sys.argv):
        print(dm_summary(conn, today))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
