#!/usr/bin/env python3
"""A 5CA sheet for the Parliament of Canada: one chamber, one issue area, CSV.

    python3 tools/ca_5ca.py --area 2                    # House of Commons, MAID
    python3 tools/ca_5ca.py --area 8 --chamber senate
    python3 tools/ca_5ca.py --all                       # every area, both chambers
    python3 tools/ca_5ca.py --area 2 --db /tmp/ca.db --out-dir /tmp/5ca

PHASE 3 of docs/canada-scope.md (26 September 2026). Reads the store only;
fetches nothing and posts nothing.

HOW A COLUMN GETS FILLED. Exactly as in Northern Ireland (tools/ni_5ca.py):
config/ca_stance.yaml is where a HUMAN writes what a Yea on one division
meant, and this tool applies it. An entry still carrying `draft: true`
places nobody. So does one marked `placeable: false` (unanimous, or
procedure), and so does one with only `read_first:`. Every Canadian entry was
drafted by Claude on 26 September 2026, so until Christopher confirms
readings, every column is blank and the sheet is an evidence list. That is
the design, not a bug.

Two kinds of act can place a member once confirmed (SIGNED acts):
  * a recorded VOTE (weight 5): the only act with a recorded direction;
  * SPONSORING a private member's bill (weight 3): a chosen act of
    advancing a text. A minister sponsoring a government bill is office,
    not choice, and the stance file gives those no value.
Two more place below them, unsigned:
  * a SPEECH or WRITTEN QUESTION READING (since 22 October 2026; see
    SPEECH READINGS below): the free session judge's stance pass on the
    member's own words. It places only where no signed reading does.
Everything else is evidence and never places anyone:
  * SPEECHES and WRITTEN QUESTIONS the stance pass has not read yet
    (Hansard, the Senate floor, committees; ca_questions with the asker
    from pq_answers): activity, not direction, until read.
  * PETITIONS an MP presented or authorised. The House's own disclaimer: an
    MP presenting a petition does not endorse it.
  * A PAIRED vote or a Senate ABSTENTION: no direction recorded.

THE ABSENCE RULE (the Westminster lesson of 21 September 2026). ++ means
"will vote with us", and a member who missed the latest decisive division
is the opposite: they are the contact list. So a member placed at ++ who has
no recorded Yea/Nay on the area's latest DECISIVE signed division (confirmed,
our side scoring +2), having voted elsewhere in that session, is capped at +
with the reason in Comments. The
run also prints ++ against the size of our lobby on that division: ++
exceeding the lobby is the cheap check that absences leaked through.

EVERYONE WHO VOTED IS LISTED ([[parl-monitor-everyone-who-voted]]): sitting
members, plus anyone who cast a vote on the area, labelled FORMER. Cathay
Wagantall, who sponsored C-311, is not on the House's current roster
(26 September 2026), and her seat has no member; she is listed, labelled.

Sign conflicts are FLAGGED, never averaged. Target is always blank: that is
the campaigner's call.

AUTOMATIC VERDICTS (21 October 2026, src/readings5ca.py). A division with no
confirmed reading (no entry, a draft or an unread one) and an automatic
verdict from our settled positions (src/vote_verdicts.py; Christopher, 20
October 2026: "Apply scores for me based on our settled positions. No human
check needed.") scores its Yea and Nay at +1 / -1, never +/-2, weighs under
every confirmed act (KIND_WEIGHT), is never decisive for the absence rule,
and is labelled AUTOMATIC on its lines and on any row it decides; the sheet
then ends with a row saying so.

SPEECH READINGS PLACE MEMBERS (22 October 2026; Christopher: "Yes, let speech
readings place members like Germany"). tools/ca_stance.py reads speeches
and written questions onto -2..+2 (the free session judge, at most 40 a
week). Germany's rule (tools/de_5ca.py place()) is applied to them as it
stands there, with one difference Christopher set: a SIGNED reading in
config/ca_stance.yaml always wins. So the order of precedence is
    1. signed acts (a confirmed vote or sponsorship reading), as before,
       by the rule above: nothing a speech reading says moves them;
    2. speech readings (Germany's tier 2), then written-question readings
       (Germany's tier 0, under speeches), only where no signed act points
       either way;
    3. automatic verdicts (Germany's lowest tier), only where neither does.
Within the readings, Germany's rule unchanged:
  * SIDE: the side with at least two more EVENTS (same kind, same day = one
    event), else the side of the most recent reading (a same-day tie goes
    to the stronger one). One reading must not outvote several the other way.
  * COLUMN: the strongest reading on that side, so ++ / -- need a +2 / -2.
  * No minimum: one reading places, as one speech does in Germany, and the
    row says "thin (only 1 evidence item on record)".
  * NEUTRAL: a member with no directional act anywhere and a speech read 0
    sits in 0 "neutral (spoke, no stance)" (a question read 0 says nothing).
  * Anything pointing the other way, at any tier, is FLAGGED (MIXED RECORD),
    never averaged.
A row a reading decides is labelled [SPEECH READING]; Based on says "a
speech reading (stance pass, signed off automatically ...), N weeks ago"
(9 November 2026, Chris: "Score everything and sign off"; until then
"not signed off"). Each area has its own reading of an item tagged with
several (tools/ca_stance.reading_for), so a speech on abortion places
nobody on the surrogacy sheet. The
sheet's last row counts them. The absence rule caps a reading's ++ as any
other. Provincial sheets (tools/prov_5ca.py) are unchanged: their speeches
(prov_speeches) have no stance pass.

Output: data/5ca/ca-5ca-<chamber>-<area-slug>.csv, a STABLE filename per
sheet, so reruns overwrite rather than accumulate (data/5ca is in git; see
[[parl-monitor-5ca-surfaces]]).
"""

from __future__ import annotations

import argparse
import csv
import datetime
import json
import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import ca_store, db, intel, stance  # noqa: E402
from src import core_votes as cv  # noqa: E402
from src import readings5ca as r5  # noqa: E402

sys.path.insert(0, os.path.join(ROOT, "tools"))
import ca_stance  # noqa: E402  (the stance pass's readings of speeches and questions)

STANCE_PATH = os.path.join(ROOT, "config", "ca_stance.yaml")
OUT_DIR = os.path.join(ROOT, "data", "5ca")
HEADER = ["Decision-Maker", "++", "+", "0", "-", "--", "Target (Y/N)",
          "Based on", "Confidence", "Evidence items", "Profile", "Comments",
          "Party", "Province"]
KIND_WEIGHT = {"vote": 5, "bill": 3, r5.AUTO_KIND: r5.AUTO_WEIGHT}
DIRECTIONAL = ("Yea", "Nay")
SIGNED = ("vote", "bill")
# Speech and written-question readings (22 October 2026): Germany's tiers
# (tools/de_5ca.TIER: a speech 2, a question 0), below every signed act and
# above an automatic verdict.
READ_TIER = {"speech": 2, "question": 0}
# Signed off automatically since 9 November 2026 (Chris: "Score everything
# and sign off. This should be automated."): the readings are no longer
# drafts, though a signed vote or sponsorship reading still outranks them.
SIGNED_OFF = "signed off automatically (Chris, 9 November 2026)"
READ_LABEL = {"speech": "a speech reading (stance pass, {0})".format(SIGNED_OFF),
              "question": "a written question reading (stance pass, {0})".format(SIGNED_OFF)}
READ_TAG = " [SPEECH READING]"
READ_LINE = "a reading, " + SIGNED_OFF
READ_NOTE = ("Rows marked [SPEECH READING] are placed by the stance pass's readings of the "
             "member's own speeches or written questions (tools/ca_stance.py, the free session "
             "judge, one reading per area), " + SIGNED_OFF + ": only where no signed vote or "
             "sponsorship reading places them.")


def load_stance(path=STANCE_PATH, section="divisions"):
    """{key: entry} for one section of config/ca_stance.yaml, drafts included."""
    import yaml
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as handle:
        cfg = yaml.safe_load(handle) or {}
    return {str(e["key"]): e for e in (cfg.get(section) or []) if e.get("key")}


def status(entry):
    """'confirmed', 'draft', 'unplaceable', 'unread' or 'none' for one entry."""
    if not entry:
        return "none"
    if entry.get("placeable") is False:
        return "unplaceable"
    # Unread outranks draft: a read_first entry carries no values, so deleting
    # its draft flag must not make it look confirmed -- there is nothing to apply.
    if entry.get("yea") is None and entry.get("nay") is None and entry.get("sponsored") is None:
        return "unread"
    if entry.get("draft"):
        return "draft"
    return "confirmed"


def vote_stance(entry, position):
    """(stance, why) for a vote against a CONFIRMED entry, else (None, None)."""
    if status(entry) != "confirmed":
        return None, None
    if position == "Yea":
        return entry.get("yea"), entry.get("why_yea")
    if position == "Nay":
        return entry.get("nay"), entry.get("why_nay")
    return None, None


NOT_PLACED = {"draft": "reading DRAFT -- not placed",
              # A confirmed entry may give only ONE side a value on purpose:
              # C-62's reasoned amendment (commons-44-1-640) scores the Bloc's
              # Yea, and its Nay was the rest of the House. That was a
              # KeyError, found the first time such an entry was previewed.
              "confirmed": "this side carries no value -- its lobby tells no member apart",
              "unplaceable": "never places: {reason}",
              "unread": "not read yet -- not placed",
              "none": "no reading -- not placed"}



def false_positive(entry):
    """A reading that found the division is not on our ground at all: the
    taxonomy matched its title, the text says otherwise (`placeable: false`,
    reason "TAXONOMY FALSE POSITIVE ..."). Such a division is left off the
    sheet entirely, not listed as evidence (23 October 2026: C-16's divisions
    showed in members' evidence trails)."""
    return bool(entry) and entry.get("placeable") is False and \
        "TAXONOMY FALSE POSITIVE" in str(entry.get("reason") or "").upper()

def not_placed(entry):
    st = status(entry)
    return NOT_PLACED[st].format(reason=(entry or {}).get("reason") or "")


def place(scored, read=()):
    """(column, conflict, decided) -- the ni_5ca rule: most directional,
    then evidence weight, then recency. Never averaged.

    `read` (22 October 2026): speech and written-question readings, as
    (stance, date, label, 'speech' | 'question'). They decide only where no
    SIGNED act points either way, by Germany's rule (read_place); an
    automatic verdict decides only where they do not either. Every
    directional item counts for the conflict flag."""
    real = [s for s in scored if s[0] is not None]
    read_dir = [s for s in read if s[0]]
    signs = {(1 if s[0] > 0 else -1) for s in real + read_dir if s[0]}
    # A signed reading always wins (Christopher, 22 October 2026), even one
    # valuing this lobby at 0 (none does yet): nothing below it is consulted.
    signed = [s for s in real if s[3] in SIGNED]
    if read_dir and not signed:
        column, decided = read_place(read_dir)
        return column, len(signs) > 1, decided
    if not signed and not any(s[0] for s in real):
        # Nothing directional: a speech read neutral is a stance (Germany's
        # "neutral (spoke, no stance)"); a question read 0 is not.
        neutral = sorted((s for s in read if s[0] == 0 and s[3] == "speech"),
                         key=lambda s: s[1] or "", reverse=True)
        if neutral:
            return "0", False, neutral[0]
    if not real:
        return "0", False, None
    best = max(real, key=lambda s: (abs(s[0] or 0), KIND_WEIGHT.get(s[3], 0), s[1] or ""))
    # A mixed voting record is + or -, or 0 when evenly split (stance.place_mixed).
    column, best, _note = stance.place_mixed(stance.stance_to_column(best[0]), best, real)
    return column, len(signs) > 1, best


def read_place(items):
    """(column, deciding reading) over directional readings: Germany's rule
    (tools/de_5ca.place) within the strongest tier present. SIDE: the side
    with at least two more events (same kind, same day = one event), else
    the most recent reading's (a same-day tie to the stronger); COLUMN: the
    strongest reading on that side."""
    top = max(READ_TIER[s[3]] for s in items)
    pool = [s for s in items if READ_TIER[s[3]] == top]
    ours = [s for s in pool if s[0] > 0]
    theirs = [s for s in pool if s[0] < 0]
    n_ours = len({(s[3], (s[1] or "")[:10]) for s in ours})
    n_theirs = len({(s[3], (s[1] or "")[:10]) for s in theirs})
    if n_ours - n_theirs >= 2:
        side = ours
    elif n_theirs - n_ours >= 2:
        side = theirs
    else:
        lead = max(pool, key=lambda s: ((s[1] or "")[:10], abs(s[0])))
        side = ours if lead[0] > 0 else theirs
    strong = any(abs(s[0]) >= 2 for s in side)
    positive = side is ours
    column = ("++" if strong else "+") if positive else ("--" if strong else "-")
    return column, max(side, key=lambda s: s[1] or "")


def _in_area(areas, area):
    return area in json.loads(areas or "[]")


_DATE = __import__("re").compile(r"\d{4}-\d{2}-\d{2}")


def _line_date(line):
    hit = _DATE.search(line)
    return hit.group(0) if hit else ""


def chamber_members(conn, chamber):
    """{person_id: {name, party, province, riding, sitting}}."""
    if chamber == "commons":
        return {r["person_id"]: {"name": r["name"], "party": r["party"],
                                 "province": r["province"], "riding": r["constituency"],
                                 "sitting": r["sitting"]}
                for r in conn.execute("SELECT * FROM ca_members")}
    # The details page of a Senate vote lists EVERY seated senator, so the
    # latest fetched vote is the seated list as at its date.
    latest = conn.execute(
        "SELECT division_key FROM ca_divisions WHERE chamber='senate' AND "
        "positions_fetched=1 ORDER BY date DESC, number DESC LIMIT 1").fetchone()
    seated = {r[0] for r in conn.execute(
        "SELECT person_id FROM ca_votes WHERE division_key=?", (latest[0],))} if latest else set()
    return {r["person_id"]: {"name": r["name"], "party": r["affiliation"],
                             "province": r["province"], "riding": None,
                             "sitting": 1 if r["person_id"] in seated else 0}
            for r in conn.execute("SELECT * FROM ca_senators")}


def _prayer_key(p):
    """What makes two petitions THE SAME petition: their own words, folded.
    A petition with no stored prayer is only ever the same as itself."""
    text = " ".join((p["prayer"] or "").lower().split())[:400]
    return text or "id:" + (p["petition_id"] or "")


def petition_lines(conn, area):
    """[(mp_person_id, evidence line)] for the area's petitions, GROUPED.

    Canadian MPs present one petition many times: after the backfill to 2020,
    the judge's 967 score-3 petitions were 115 distinct texts, one of them
    presented 85 times. One line per copy buried each MP's record under
    identical rows. So each MP gets ONE line per distinct text -- how many
    times they presented it, over what dates, how many signatures in all, the
    judge's score and why-line -- and how many MPs presented that text in
    total, because an organised drive carried by many members is a different
    fact from one member's constituency mail. Still evidence, never direction:
    presenting a petition does not mean endorsing it."""
    groups, carriers = {}, {}
    for p in conn.execute("SELECT * FROM ca_petitions WHERE mp_person_id IS NOT NULL"):
        if not _in_area(p["areas"], area):
            continue
        key = _prayer_key(p)
        groups.setdefault((p["mp_person_id"], key), []).append(p)
        carriers.setdefault(key, set()).add(p["mp_person_id"])
    out, omitted = [], {}
    for (mp, key), rows in groups.items():
        dates = sorted(d for d in ((r["presented"] or r["opened"] or "") for r in rows) if d)
        sigs = sum(r["signatures"] or 0 for r in rows)
        scores = [r["triage_score"] for r in rows if "triage_score" in r.keys()
                  and r["triage_score"] is not None]
        why = next((r["why_it_matters"] for r in rows if "why_it_matters" in r.keys()
                    and r["why_it_matters"]), None)
        # A text the judge scored 0 is irrelevant to every area: counted per
        # MP below, not listed line by line in a sheet about one area.
        if scores and max(scores) == 0:
            omitted[mp] = omitted.get(mp, 0) + len(rows)
            continue
        first = rows[0]
        span = (dates[0] if len(set(dates)) == 1 else "{0} to {1}".format(dates[0], dates[-1])) \
            if dates else "?"
        others = len(carriers[key]) - 1
        line = "{0} PETITION {1} ({2}, {3} signatures{4}){5}{6} [presenting a petition " \
               "does not imply endorsement]".format(
                   dates[-1] if dates else "?",
                   first["presented_number"] or first["petition_id"] if len(rows) == 1
                   else "{0} copies, {1}".format(len(rows), span),
                   first["category"] or "?", sigs,
                   ", also presented by {0} other MP(s)".format(others) if others else "",
                   " judge {0}".format(max(scores)) if scores else "",
                   ": " + " ".join(why.split())[:110] if why else "")
        out.append((mp, line))
    for mp, n in omitted.items():
        out.append((mp, "PETITIONS NOT LISTED: {0} presented that the judge scored 0 "
                        "(irrelevant to every area)".format(n)))
    return out


def build_rows(conn, area, chamber, entries, bill_entries, today=None, automatic=None):
    """(rows, divisions, the latest decisive division). `automatic`:
    {division key: verdict} from src/readings5ca.automatic_verdicts (None:
    confirmed readings only, as before 21 October 2026)."""
    automatic = automatic or {}
    today = today or datetime.date.today().isoformat()
    members = chamber_members(conn, chamber)
    divisions = [dict(r) for r in conn.execute(
        "SELECT * FROM ca_divisions WHERE chamber=? AND positions_fetched=1 "
        "ORDER BY date", (chamber,)) if _in_area(r["areas"], area)
        and not false_positive(entries.get(r["division_key"]))]
    votes = {}
    for d in divisions:
        votes[d["division_key"]] = {r["person_id"]: (r["position"], r["party"]) for r in conn.execute(
            "SELECT person_id, position, party FROM ca_votes WHERE division_key=?",
            (d["division_key"],))}
    # Who served in which session: anyone with a row on any division of it.
    served = {}
    for r in conn.execute("SELECT v.person_id, d.parliament, d.session FROM ca_votes v "
                          "JOIN ca_divisions d USING (division_key) WHERE d.chamber=?", (chamber,)):
        served.setdefault(r[0], set()).add((r[1], r[2]))

    per = {pid: {"scored": [], "read": [], "lines": [], "voted_on_area": False} for pid in members}

    def rec(pid):
        return per.setdefault(pid, {"scored": [], "read": [], "lines": [], "voted_on_area": False})

    for d in divisions:
        entry = entries.get(d["division_key"])
        label_base = "{0} {1} ({2})".format((d["date"] or "?")[:10],
                                            (d["subject"] or "?")[:70], d["result"] or "?")
        for pid, (position, party) in votes[d["division_key"]].items():
            r = rec(pid)
            if position == "Did not vote":
                r["lines"].append("{0} DID NOT VOTE: {1}".format((d["date"] or "?")[:10],
                                                                  (d["subject"] or "?")[:70]))
                continue
            r["voted_on_area"] = True
            label = "VOTE {0}: {1}".format((position or "?").upper(), label_base)
            if position not in DIRECTIONAL:
                r["lines"].append(label + " [no direction recorded]")
                continue
            s, why = vote_stance(entry, position)
            kind = "vote"
            if s is None:
                s, why = r5.automatic_value(entry, automatic.get(d["division_key"]),
                                            "yea" if position == "Yea" else "nay", status)
                kind = r5.AUTO_KIND
            if s is not None:
                r["scored"].append((s, d["date"] or "", label, kind))
                r["lines"].append("{0} [{1:+d}: {2}]".format(label, s, " ".join((why or "").split())[:120]))
                rule = cv.match(cv.load(), "ca", area, key=d["division_key"]) if s else None
                if rule and (s < 0 or cv.wants_both_sides(rule)):
                    cv.hit(r.setdefault("core", {}), rule, label, date=d["date"], against=s < 0)
            else:
                r["lines"].append("{0} [{1}]".format(label, not_placed(entry)))
        # A Commons division lists only those who voted or paired, so a member
        # who served that session and has no row simply did not vote.
        if chamber == "commons":
            session = (d["parliament"], d["session"])
            for pid in members:
                if pid not in votes[d["division_key"]] and session in served.get(pid, ()):
                    rec(pid)["lines"].append("{0} NO RECORDED VOTE: {1}".format(
                        (d["date"] or "?")[:10], (d["subject"] or "?")[:70]))

    if chamber == "commons":
        for b in conn.execute("SELECT * FROM ca_bills WHERE sponsor_person_id IS NOT NULL"):
            if not _in_area(b["areas"], area):
                continue
            entry = bill_entries.get(b["bill_key"])
            label = "SPONSORED {0} {1}".format(b["bill_key"], (b["long_title"] or "")[:70])
            r = rec(b["sponsor_person_id"])
            st = entry.get("sponsored") if status(entry) == "confirmed" else None
            if st is not None:
                # Bills stored before 15 November 2026 carry LEGISinfo's
                # '0001-01-01' placeholder: the latest stage date stands in.
                when = b["latest_event_at"] or ""
                if not when or when.startswith("0001"):
                    when = b["last_stage_at"] or b["introduced_at"] or ""
                r["scored"].append((st, when, label, "bill"))
                r["lines"].append("{0} [{1:+d}: {2}]".format(
                    label, st, " ".join((entry.get("why_sponsored") or "").split())[:120]))
            else:
                r["lines"].append("{0} [{1}]".format(label, not_placed(entry)))
        for line_mp, line in petition_lines(conn, area):
            rec(line_mp)["lines"].append(line)

    # SPEECHES, both chambers: activity, never direction. Only this
    # chamber's (2 Oct 2026): Senate floor debates (tools/ca_senate_debates.py)
    # and committee evidence share the table, and a senator's speech on a
    # Commons sheet would list someone the sheet never counts -- nor an MP's
    # (a minister answering in the Senate) on a Senate sheet, since only
    # ca_senators make its rows.
    # 22 October 2026: the stance pass's reading of the speech, where the free
    # session judge has read it (tools/ca_stance.py), is shown on the line,
    # and (same day, Christopher: "let speech readings place members like
    # Germany") places the member where no signed reading does (place()).
    read = ca_stance.readings(conn)
    for s in conn.execute("SELECT * FROM ca_speeches WHERE person_id IS NOT NULL "
                          "AND COALESCE(chamber, 'commons') = ?", (chamber,)):
        if _in_area(s["areas"], area):
            where = ("COMMITTEE {0}".format(s["committee"] or "?")
                     if (s["forum"] or "floor") == "committee" else "SPEECH")
            reading = ca_stance.reading_for(read, ca_stance.SPEECH.format(s["speech_id"]),
                                            area, s["areas"])
            got = ca_stance.tag(reading)
            label = "{0} {1} {2}: \"{3}\"".format(
                s["date"] or "?", where, (s["subject"] or s["rubric"] or "")[:50],
                " ".join((s["excerpt"] or "").split())[:100])
            r = rec(s["person_id"])
            if got:
                r["read"].append((int(reading[0]), s["date"] or "", label, "speech"))
            r["lines"].append("{0} [{1}]".format(
                label, "{0}; {1}".format(got, READ_LINE) if got
                else "activity, not direction"))
    # Written questions (22 October 2026), a member's own words: evidence
    # with the stance pass's reading where read, placing under speeches.
    if chamber == "commons":
        try:
            qs = conn.execute("SELECT q.*, a.asker_id FROM ca_questions q LEFT JOIN pq_answers a "
                              "ON a.cc = 'ca' AND a.question_key = q.question_id").fetchall()
        except sqlite3.Error:
            qs = []
        for q in qs:
            if q["asker_id"] and _in_area(q["areas"], area):
                reading = ca_stance.reading_for(read, ca_stance.QUESTION.format(q["question_id"]),
                                                area, q["areas"])
                got = ca_stance.tag(reading)
                label = "{0} WRITTEN QUESTION {1}: \"{2}\"".format(
                    q["date"] or "?", str(q["question_id"]).split("/")[-1].upper(),
                    " ".join((q["title"] or "").split())[:100])
                r = rec(q["asker_id"])
                if got:
                    r["read"].append((int(reading[0]), q["date"] or "", label, "question"))
                r["lines"].append("{0} [{1}]".format(
                    label, "{0}; {1}".format(got, READ_LINE) if got else "not yet read"))

    # The absence rule: the latest DECISIVE signed division -- confirmed, and
    # OUR side scoring +2 (C-62's Nay scores -2, but its Yea only +1, so it is
    # not decisive for us; the abs() version of this test capped 14 anyway). Missing a +1 vote (C-62's delay) says little
    # about a member who voted for C-314; the first preview capped Chris
    # Warkentin for exactly that, and the Westminster rule was always about
    # the decisive division.
    decisive = [d for d in divisions
                if status(entries.get(d["division_key"])) == "confirmed"
                and max(entries[d["division_key"]].get("yea") or 0,
                        entries[d["division_key"]].get("nay") or 0) >= 2]
    latest = decisive[-1] if decisive else None

    rows = []
    for pid, r in per.items():
        m = members.get(pid)
        if m is None:
            continue                  # a speaker or sponsor we hold no member row for
        sitting = bool(m["sitting"])
        if not sitting and not r["voted_on_area"] and not r["scored"]:
            continue                  # a former member with nothing to show stays off
        column, conflict, decided = place(r["scored"], r["read"])
        comments = sorted(r["lines"], key=_line_date, reverse=True)   # newest first
        capped = False
        # ++ is a champion (Chris, 14 November 2026; stance.champion_cap).
        column, champ = stance.champion_cap(column, list(r["scored"]) + list(r["read"]))
        champ = champ or stance.opponent_tag(column, list(r["scored"]) + list(r["read"]))
        if champ:
            comments.insert(0, champ)
        shift = stance.shift_note(stance._votes_of(r["scored"]))
        if shift:
            comments.insert(0, shift)
        if column == "++" and latest is not None:
            got = votes[latest["division_key"]].get(pid, (None,))[0]
            if got not in DIRECTIONAL and (latest["parliament"], latest["session"]) in served.get(pid, ()):
                column, capped = "+", True
                comments.insert(0, "CAPPED at +: no Yea/Nay on the latest signed recorded division "
                                   "({0}, {1}). ++ means 'will vote with us'; a member who "
                                   "missed it is the contact list.".format(
                                       (latest["date"] or "")[:10], (latest["subject"] or "")[:50]))
        # Chris's disqualifying votes (src/core_votes.py, 27 October 2026): a
        # vote for MAID (C-14, C-7) caps the member at +.
        column, note = cv.apply(column, r.get("core"))
        if note:
            capped = True
            comments.insert(0, note)
        if conflict:
            comments.insert(0, "MIXED RECORD: directional evidence on both sides -- read the "
                               "acts, not the column")
        auto = bool(decided) and decided[3] == r5.AUTO_KIND
        by_reading = bool(decided) and decided[3] in READ_TIER
        if by_reading:
            based = stance.based_on(READ_LABEL[decided[3]], decided[1][:10] or today)
            directional = [s for s in r["scored"] + r["read"] if s[0]]
            against = [s for s in directional if decided[0] and (s[0] > 0) != (decided[0] > 0)]
            if column == "0":
                confidence = "neutral (spoke, no stance)"
            elif against:
                confidence = "conflicting ({0} item{1} point the other way)".format(
                    len(against), "s" if len(against) > 1 else "")
            elif len(directional) == 1:
                confidence = "thin (only 1 evidence item on record)"
            else:
                confidence = "consistent ({0} items)".format(len(directional))
        elif auto:
            based = "AUTOMATIC verdict from our settled positions, {0}".format(decided[1][:10] or today)
            confidence = "weak (automatic verdict, not signed off)"
        elif decided:
            based = stance.based_on({"vote": "vote", "bill": "edm"}.get(decided[3], decided[3]),
                                    decided[1][:10] or today)
            confidence = ("strong (recorded vote, human-confirmed reading)" if decided[3] == "vote"
                          else "moderate (bill sponsorship, human-confirmed reading)")
        elif r["lines"]:
            based, confidence = "no confirmed reading", "n/a (evidence only)"
        else:
            based, confidence, comments = "no evidence", "", ["No recorded activity on this area"]
        who = m["name"] or pid
        where = m["riding"] or m["province"] or ""
        rows.append({
            "person_id": pid, "column": column, "conflict": conflict, "capped": capped,
            "decision_maker": "{0} ({1}){2}{3}{4}".format(
                who, m["party"] or "?", " - " + where if where else "",
                "" if sitting else " [FORMER]",
                " [AUTOMATIC]" if auto else READ_TAG if by_reading else ""),
            "speech_reading": by_reading,
            "n_events": len(r["lines"]), "based_on": based, "confidence": confidence,
            "comments": comments, "party": m["party"] or "", "province": m["province"] or "",
            "sitting": sitting})
    order = {c: i for i, c in enumerate(stance.COLUMNS)}
    rows.sort(key=lambda x: (order[x["column"]], not x["sitting"], -x["n_events"], x["decision_maker"]))
    return rows, divisions, latest


def lobby_check(rows, latest, entries, votes_for):
    """(sitting ++, our lobby, our side's value) on the latest confirmed division.

    Only meaningful when our side of that division scores +2: then every
    sitting ++ should be IN our lobby, and ++ exceeding it means absences
    leaked (the Westminster check of 21 September 2026). When our side scores
    +1 -- C-9's third reading -- ++ rests on older votes and the comparison
    says nothing, so the caller reports it as such rather than raising a
    false alarm (the first preview did exactly that)."""
    if latest is None:
        return None
    entry = entries.get(latest["division_key"])
    yea, nay = entry.get("yea") or 0, entry.get("nay") or 0
    ours, value = ("Yea", yea) if yea > nay else ("Nay", nay)
    lobby = sum(1 for p, _ in votes_for.values() if p == ours)
    return sum(1 for r in rows if r["column"] == "++" and r["sitting"]), lobby, value


def write_sheet(path, rows, footer=None):
    """Write the sheet. The Totals row counts SITTING members only: a former
    member is listed, labelled, because they cast the vote, but they are not a
    decision-maker any more, and counting the 44th Parliament's departed into
    today's columns would overstate every one of them."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tally = {c: 0 for c in stance.COLUMNS}
    sitting = sum(1 for r in rows if r["sitting"])
    with open(path, "w", newline="", encoding="utf-8") as handle:
        w = csv.writer(handle)
        w.writerow(HEADER)
        for r in rows:
            if r["sitting"]:
                tally[r["column"]] += 1
            w.writerow([r["decision_maker"], *("1" if r["column"] == c else "" for c in stance.COLUMNS),
                        "", r["based_on"], r["confidence"], r["n_events"], "",
                        " | ".join(r["comments"]), r["party"], r["province"]])
        w.writerow(["Totals - {0} sitting decision-makers ({1} former listed, not counted)".format(
                        sitting, len(rows) - sitting),
                    *(tally[c] for c in stance.COLUMNS), "", "", "", "", "", "", "", ""])
        if footer:
            w.writerow([footer] + [""] * (len(HEADER) - 1))
    return tally


def run(conn, area, chamber, entries, bill_entries, names, out_dir, log=print, automatic=None):
    rows, divisions, latest = build_rows(conn, area, chamber, entries, bill_entries,
                                         automatic=automatic)
    evidence = sum(1 for r in rows if r["n_events"])
    if not evidence:
        return None
    slug = names.get(area, "area-{0}".format(area)).lower().replace(" ", "-").replace(",", "")
    path = os.path.join(out_dir, "ca-5ca-{0}-{1}.csv".format(chamber, slug))
    auto = r5.automatic_count([d["division_key"] for d in divisions], entries, automatic, status)
    by_reading = sum(1 for r in rows if r.get("speech_reading") and r["sitting"])
    footer = " ".join(x for x in (
        "{0} recorded division(s) here carry an AUTOMATIC verdict. {1}".format(auto, r5.AUTO_NOTE)
        if auto else "",
        "{0} sitting row(s) rest on speech readings. {1}".format(by_reading, READ_NOTE)
        if by_reading else "") if x)
    tally = write_sheet(path, rows, footer or None)
    placed = sum(1 for r in rows if r["column"] != "0" and r["sitting"])
    sitting = sum(1 for r in rows if r["sitting"])
    log("{0} {1}: {2} sitting (+{3} former), {4} with evidence, {5} sitting placed, "
        "{6} division(s){8} -> {7}".format(
        chamber, names.get(area, area), sitting, len(rows) - sitting, evidence, placed, len(divisions),
        os.path.relpath(path, ROOT) if path.startswith(ROOT) else path,
        ", {0} with an automatic verdict".format(auto) if auto else ""))
    log("    " + "  ".join("{0} x{1}".format(c, tally[c]) for c in stance.COLUMNS))
    if latest is not None:
        votes_for = {r[0]: (r[1], r[2]) for r in conn.execute(
            "SELECT person_id, position, party FROM ca_votes WHERE division_key=?",
            (latest["division_key"],))}
        pp, lobby, value = lobby_check(rows, latest, entries, votes_for)
        if value >= 2:
            flag = "  <-- ++ EXCEEDS our lobby: absences leaked" if pp > lobby else ""
            log("    check: sitting ++ {0} against our lobby of {1} on {2}{3}".format(
                pp, lobby, latest["division_key"], flag))
        else:
            log("    check: not applicable -- our side of {0} scores {1:+d}, so ++ rests "
                "on older votes".format(latest["division_key"], value))
    if by_reading:
        log("    {0} sitting row(s) placed by speech or question readings, no signed reading "
            "(tools/ca_stance.py)".format(by_reading))
    capped = sum(1 for r in rows if r["capped"])
    if capped:
        log("    {0} capped from ++ to + for missing the latest signed division".format(capped))
    return path


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--area", type=int)
    ap.add_argument("--all", action="store_true", help="every 5CA area, both chambers")
    ap.add_argument("--chamber", choices=("commons", "senate"), default="commons")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--out-dir", default=OUT_DIR)
    ap.add_argument("--stance", default=STANCE_PATH,
                    help="a different stance file -- to preview readings without editing the real one")
    args = ap.parse_args()
    if not args.all and args.area is None:
        ap.error("--area N or --all")
    import yaml
    with open(os.path.join(ROOT, "config", "stance_overrides.yaml"), encoding="utf-8") as h:
        excluded = {int(a) for a in (yaml.safe_load(h) or {}).get("excluded_from_5ca") or []}
    names = intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml"))
    conn = ca_store.ensure_schema(db.init_db(db.connect(args.db)))
    entries = load_stance(args.stance, section="divisions")
    bill_entries = load_stance(args.stance, section="bills")
    automatic = r5.automatic_verdicts(conn, "ca")
    areas = sorted(a for a in names if a not in excluded) if args.all else [args.area]
    if args.area in excluded:
        print("area {0} is collated only, not a 5CA area".format(args.area))
        return 1
    chambers = ("commons", "senate") if args.all else (args.chamber,)
    written = 0
    for chamber in chambers:
        for area in areas:
            written += run(conn, area, chamber, entries, bill_entries, names, args.out_dir,
                           automatic=automatic) is not None
    every = list(entries.values()) + list(bill_entries.values())
    counts = {k: sum(1 for e in every if status(e) == k)
              for k in ("confirmed", "draft", "unread", "unplaceable")}
    print("\n{0} sheet(s). config/ca_stance.yaml: {confirmed} confirmed, {draft} draft, "
          "{unread} unread, {unplaceable} never-placeable.".format(written, **counts))
    print("  {0} automatic verdict(s) from our settled positions (src/vote_verdicts.py) place at "
          "+ or - only, never ++ or --.".format(len(automatic)))
    if counts["draft"] or counts["unread"]:
        print("  A draft or unread entry places NOBODY: its votes appear as evidence only.\n"
              "  Confirm a reading by deleting its `draft: true` line; read_first entries\n"
              "  need their text read and yea/nay values written first.")
    print("  Target is blank: the campaigner's call. Never posted anywhere.")
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
