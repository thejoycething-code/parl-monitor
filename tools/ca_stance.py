#!/usr/bin/env python3
"""Where a Canadian parliamentarian stands, from their own words: the stance
pass for speeches and written questions (22 October 2026).

    python3 tools/ca_stance.py --pending                      # what is unscored
    python3 tools/ca_stance.py --queue-out /tmp/q.md --limit 20   # for a session
    python3 tools/ca_stance.py --queue-in /tmp/q.md               # apply its stances
    python3 tools/ca_stance.py --report                       # placements so far, offline
    python3 tools/ca_stance.py --import-rows rows.db          # readings scored on a copy

UK parity (package 'stance', branch ca-judge-stance). Canada's 5CA was read
from recorded votes only: a speech was "activity, not direction" and a
written question was not on the sheets at all. Westminster's stance pass
(src/stance.py, tools/uk_stance_judge.py) and Germany's (tools/de_stance.py)
read a member's own words onto the -2..+2 gradient; this is the same pass
for the House of Commons and the Senate of Canada:

  * SPEECHES on our ground in ca_speeches (House Hansard, the Senate floor,
    and members speaking in committee: tools/ca_hansard.py,
    ca_senate_debates.py, ca_committees.py), attributed to a member or a
    senator (person_id, or a senator's speaker_key). Witnesses never: their
    words are ca_testimony's, and a witness is not on a sheet. Refs
    'ca-speech:<speech_id>'.
  * WRITTEN QUESTIONS on our ground in ca_questions (tools/ca_chamber.py),
    the asker's own words. Refs 'ca-question:<question_id>'. Asking is
    usually information-seeking, so a 0 is common, as at Westminster.

THE WHOLE TEXT, NOT THE MATCHED PASSAGE (tools/de_stance.py says why: Lord
Farmer's excerpt read as support for the bill his speech opposed): the
window stance._evidence_text centres on the excerpt inside the full text.

MIGRATION IS NOT SCORED, nor an area with no stated position
(stance.positioned): nothing to place against.

FREE ONLY. No paid path here at all: the Sunday editions-session-judge
(jobs/editions-session-judge.sh) runs it through tools/session_judge.sh
with uk_stance_judge.STANCE_PROMPT, after the why-lines and only with what
is left of their weekly budget (COUNTRY_WHYLINES_MAX), at most
CA_STANCE_MAX (40) a week, newest first. Stored as the UK pass stores
(stance table, model 'claude-code-session').

WHAT IT CHANGES. tools/ca_5ca.py shows the reading on each speech and
question line of a sheet ("stance pass +2: why"). Since 22 October 2026
(Christopher: "Yes, let speech readings place members like Germany") the
readings PLACE a member on the federal sheets by Germany's rule
(tools/de_5ca.py), under one condition: a signed reading in
config/ca_stance.yaml always wins, so a reading decides only a member no
confirmed vote or sponsorship reading places. Such rows are labelled
[SPEECH READING] on the sheet and on the member's profile
(src/member_profiles.py, "## 5CA placement"). tools/ca_5ca.py's docstring
has the rule in full.

ONE READING PER AREA (9 November 2026). Until then one reading of a
speech counted on every area the speech was tagged with, so Kelly Block's
speech for the Sex-Selective Abortion Act, tagged abortion and surrogacy and
embryology, placed her on the surrogacy sheet. An item on two or more
positioned areas is now queued once PER AREA, under the ref
'<ref>@<area>', and the judge is told to judge it on that area only
(an item that does not speak to the area is a 0). reading_for() takes the
area's own reading for such an item and never the old whole-item one,
which no longer places anyone; those items are simply read again.

EVERYTHING, AUTOMATICALLY, SIGNED OFF (9 November 2026; Chris: "Score
everything and sign off. This should be automated."). Every sitting
member's and senator's items come first (--sitting-first), then the rest,
newest first, by jobs/ca-stance-backfill.sh, nightly on the Mini
(ops/launchd), within its time budget, until the backlog is read; then it
reads what each week adds. The readings are signed off by that instruction
(tools/ca_5ca.READ_LABEL), and still rank below a signed vote or
sponsorship reading.

ONE WRITER AT A TIME on data/parl-monitor.db.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, stance  # noqa: E402

sys.path.insert(0, os.path.join(ROOT, "tools"))
import uk_stance_judge  # noqa: E402  (the stance queue's reader and prompt)

QUEUE_MARKER = "<!-- ca-stance-session-queue v1 -->"
SESSION_MODEL = "claude-code-session"
SPEECH = "ca-speech:{0}"
QUESTION = "ca-question:{0}"

SYSTEM_PROMPT_CA = stance.SYSTEM_PROMPT.replace(
    "You are the stance-classification layer of CitizenGO UK's parliamentary monitor.",
    "You are the stance-classification layer of CitizenGO's CANADIAN parliamentary "
    "monitor, covering the House of Commons and the Senate of Canada. Never mark a member "
    "down for not being British: a Canadian matter in these areas is fully in scope. MAID "
    "(medical assistance in dying) is Canada's statutory name for assisted suicide and "
    "euthanasia. The inputs are a member's or senator's SPEECH in the chamber or a "
    "committee (Hansard, the Debates of the Senate), or a WRITTEN QUESTION they put on the "
    "Order Paper. Judge the speaker's OWN words: a member quoting a petition they present "
    "is not endorsing it (the House's own rule), and a question that only seeks "
    "information is 0.", 1)
assert SYSTEM_PROMPT_CA != stance.SYSTEM_PROMPT


def _areas(raw):
    try:
        areas = json.loads(raw or "[]")
    except (TypeError, ValueError):
        return []
    hidden = set(stance.HIDDEN_AREAS)
    return [a for a in stance.positioned(areas) if a not in hidden]


AREA_REF = "{0}@{1}"


def per_area(areas):
    """True when an item's positioned areas are two or more: it is read once
    per area (9 November 2026)."""
    return len(areas) > 1


def reading_for(read, ref, area, areas_raw):
    """The reading that counts for `ref` on `area`: the area's own reading
    for an item on several positioned areas, else the item's."""
    areas = _areas(areas_raw)
    if per_area(areas):
        return read.get(AREA_REF.format(ref, area))
    return read.get(ref)


_AREA_NAMES = {}


def area_name(area):
    if not _AREA_NAMES:
        try:
            from src import intel
            _AREA_NAMES.update(intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml")))
        except Exception:                               # noqa: BLE001 - a name is a courtesy
            _AREA_NAMES[0] = ""
    return _AREA_NAMES.get(area) or "area {0}".format(area)


def _split(ref, kind, line, areas, text, excerpt, scored, split):
    """The item's Evidence: one, or (split: the item has several positioned
    areas) one per area in `areas`, each left out once read."""
    if not split:
        return [] if ref in scored else [stance.Evidence(
            ref=ref, kind=kind, line=line, areas=areas, text=text, excerpt=excerpt)]
    out = []
    for a in areas:
        aref = AREA_REF.format(ref, a)
        if aref in scored:
            continue
        out.append(stance.Evidence(
            ref=aref, kind=kind, areas=[a], text=text, excerpt=excerpt,
            line="{0} [JUDGE IT ON AREA {1} ONLY ({2}): a {3} that does not speak to it "
                 "is 0]".format(line, a, area_name(a), kind)))
    return out


def scored_refs(conn):
    try:
        return {r[0] for r in conn.execute(
            "SELECT ref FROM stance WHERE ref LIKE 'ca-speech:%' OR ref LIKE 'ca-question:%'")}
    except Exception:                                   # noqa: BLE001 - no stance table
        return set()


def parse_only(text):
    """--only "commons:3,9,10;senate:1,4" -> {"commons": {3, 9, 10}, "senate": {1, 4}}."""
    out = {}
    for part in (text or "").split(";"):
        part = part.strip()
        if not part:
            continue
        chamber, _, areas = part.partition(":")
        chamber = chamber.strip().lower()
        if chamber not in ("commons", "senate") or not areas.strip():
            raise ValueError("--only wants commons:<areas>;senate:<areas>, not {0!r}".format(part))
        out[chamber] = {int(a) for a in areas.split(",") if a.strip()}
    return out


def sitting_ids(conn):
    """Sitting members and senators, as ca_5ca.chamber_members counts them:
    ca_members.sitting for the House; for the Senate, the senators on the
    latest Senate vote whose positions were fetched (its details page lists
    every seated senator)."""
    ids = {r[0] for r in conn.execute("SELECT person_id FROM ca_members WHERE sitting=1")}
    latest = conn.execute(
        "SELECT division_key FROM ca_divisions WHERE chamber='senate' AND "
        "positions_fetched=1 ORDER BY date DESC, number DESC LIMIT 1").fetchone()
    if latest:
        ids |= {r[0] for r in conn.execute(
            "SELECT person_id FROM ca_votes WHERE division_key=?", (latest[0],))}
    return ids


_SEATED_NAMES = {}


def seated_names(conn, seated):
    """The names of the sitting House members, for a written question's asker."""
    key = id(conn)
    if key not in _SEATED_NAMES:
        _SEATED_NAMES[key] = {r[1] for r in conn.execute(
            "SELECT person_id, name FROM ca_members WHERE sitting=1") if r[0] in seated}
    return _SEATED_NAMES[key]


def evidence(conn, limit=None, only=None, sitting_first=False):
    """Unscored Canadian speeches and written questions, newest first, as
    stance.Evidence.

    `only` ({chamber: {areas}}, parse_only; 7 November 2026: Chris, "ship
    Canada"): keep only SITTING members' items on those areas in that
    chamber, so a backfill reads first what can fill a 5CA sheet that places
    nobody (jobs/ca-stance-backfill.sh).
    `only` decides which items come in; an item on several areas is read per
    area (per_area), each area once. A written question is the House's.

    `sitting_first` (9 November 2026): the sitting members' and senators'
    items before everyone else's, each group newest first."""
    stance.ensure_table(conn)
    seated = sitting_ids(conn) if (only or sitting_first) else None
    scored = scored_refs(conn)
    dated = []
    for r in conn.execute(
            "SELECT s.* FROM ca_speeches s WHERE s.areas IS NOT NULL AND s.areas != '[]' "
            "AND (s.person_id IS NOT NULL OR s.speaker_key IS NOT NULL)"):
        areas = _areas(r["areas"])
        split = per_area(areas)
        if only is not None:
            if r["person_id"] not in seated:
                continue
            want = only.get("senate" if r["chamber"] == "senate" else "commons", set())
            areas = [a for a in areas if a in want] if split else areas
            if not want.intersection(areas):
                continue
        if not areas:
            continue
        chamber = "Senate" if r["chamber"] == "senate" else "House of Commons"
        where = ("committee {0}".format(r["committee"]) if (r["forum"] or "floor") == "committee"
                 else chamber)
        line = "{0}{1} in the {2}, {3}: {4}".format(
            (r["speaker"] or "?").split(" (")[0], " ({0})".format(r["party"]) if r["party"] else "",
            where, r["date"] or "?", " ".join((r["subject"] or r["rubric"] or "").split())[:120])
        first = bool(seated) and r["person_id"] in seated
        for ev in _split(SPEECH.format(r["speech_id"]), "speech", line, areas,
                         r["text"] or "", r["excerpt"] or "", scored, split):
            dated.append(((r["date"] or "", r["time"] or ""), ev, first))
    try:
        qs = conn.execute(
            "SELECT q.* FROM ca_questions q WHERE q.areas IS NOT NULL AND q.areas != '[]'").fetchall()
    except Exception:                                   # noqa: BLE001 - an older store
        qs = []
    for r in qs:
        areas = _areas(r["areas"])
        split = per_area(areas)
        if only is not None:
            # The asker is a name as printed; the question has no person_id.
            want = only.get("commons", set())
            areas = [a for a in areas if a in want] if split else areas
            if ((r["asker"] or "") not in seated_names(conn, seated)
                    or not want.intersection(areas)):
                continue
        if not areas:
            continue
        line = "{0}{1}, written question {2} on the Order Paper, {3}: {4}".format(
            r["asker"] or "?", " ({0})".format(r["party"]) if r["party"] else "",
            str(r["question_id"]).split("/")[-1].upper(), r["date"] or "?",
            " ".join((r["title"] or "").split())[:120])
        first = bool(seated) and (r["asker"] or "") in seated_names(conn, seated)
        for ev in _split(QUESTION.format(r["question_id"]), "question", line, areas,
                         r["text"] or "", (r["text"] or "")[:400], scored, split):
            dated.append(((r["date"] or "", ""), ev, first))
    dated.sort(key=lambda d: ((d[2] if sitting_first else False), d[0], d[1].ref), reverse=True)
    out = []
    for when, ev, _first in dated:
        ev.date = when[0][:10]          # for --pending's weekly count only
        out.append(ev)
    return out[:limit] if limit else out


def readings(conn):
    """{ref: (stance, why)} for every Canadian reading stored."""
    try:
        return {r[0]: (r[1], r[2]) for r in conn.execute(
            "SELECT ref, stance, why FROM stance WHERE ref LIKE 'ca-speech:%' "
            "OR ref LIKE 'ca-question:%'")}
    except Exception:                                   # noqa: BLE001 - no stance table
        return {}


def tag(reading):
    """'stance pass +2: why' for a sheet line, or None."""
    if not reading or reading[0] is None:
        return None
    why = " ".join((reading[1] or "").split())[:120]
    return "stance pass {0:+d}{1}".format(int(reading[0]), ": " + why if why else "")


def queue_out(conn, path, today, limit, log=print, only=None, sitting_first=False):
    """The newest `limit` unscored items, for a Claude Code session."""
    allev = evidence(conn, only=only, sitting_first=sitting_first)
    chosen = allev[:max(0, limit)]
    head = uk_stance_judge.HEADER.replace("# UK stance queue", "# Canadian stance queue")
    blocks = [head.format(today=today, marker=QUEUE_MARKER, system_prompt=SYSTEM_PROMPT_CA.strip())]
    for ev in chosen:
        blocks += ["### item: {0}".format(ev.ref),
                   "- kind: {0} | areas: {1}".format(ev.kind, ", ".join(str(a) for a in ev.areas) or "-"),
                   "- line: {0}".format(" ".join((ev.line or "").split())),
                   "- text: {0}".format(" ".join(stance._evidence_text(ev).split())),
                   "STANCE: ", "WHY: ", ""]
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(blocks))
    log("ca-stance: session queue: {0} item(s) written to {1}; {2} unscored in all "
        "({3} speech(es), {4} question(s)).".format(
            len(chosen), path, len(allev), sum(e.kind == "speech" for e in allev),
            sum(e.kind == "question" for e in allev)))
    return len(chosen)


def queue_in(conn, path, today, log=print, only=None):
    """Store a filled-in queue's stances strictly. None if not our file."""
    results, refused, blank = uk_stance_judge.read_queue(path, QUEUE_MARKER)
    if refused and refused[0][0] == "(file)":
        log("  [gap] session queue {0} refused: {1}".format(path, refused[0][1]))
        return None
    open_refs = {ev.ref for ev in evidence(conn, only=only)}
    good = []
    for res in results:
        if res.ref in open_refs:
            good.append(res)
        else:
            refused.append((res.ref, "not an unscored Canadian speech or question"))
    stance.store_scores(conn, good, today, model=SESSION_MODEL)
    conn.commit()
    for ref, why in refused:
        log("  [gap] queue item refused: {0}: {1}".format(ref, why))
    log("ca-stance: session queue: {0} item(s) scored, {1} refused, {2} left blank.".format(
        len(good), len(refused), len(blank)))
    return len(good)


def import_rows(conn, path, log=print):
    """Store readings scored elsewhere against a COPY of this store (11
    November 2026: Chris had the Air score the backlog beside the Mini, "and
    merge over"). PATH is a SQLite file holding a `stance` table (ref, stance,
    why, model, scored_at), cut from that copy. Only a Canadian speech or
    question reading this store still lacks is taken: one the Mini has read
    meanwhile keeps the Mini's, an unknown or foreign ref is refused, and a
    stance outside -2..+2 or not a whole number is refused. The model and the
    day travel with each row. None if the file has no stance table."""
    src = sqlite3.connect(path)
    try:
        try:
            rows = src.execute("SELECT ref, stance, why, model, scored_at FROM stance").fetchall()
        except sqlite3.Error as exc:
            log("  [gap] import {0} refused: {1}".format(path, exc))
            return None
    finally:
        src.close()
    open_refs = {ev.ref for ev in evidence(conn)}
    taken, kept, refused = 0, 0, 0
    for ref, value, why, model, when in rows:
        if not isinstance(ref, str) or not ref.startswith((SPEECH.format(""), QUESTION.format(""))):
            refused += 1
            continue
        if ref not in open_refs:
            kept += 1                     # read here already, or not an item of ours
            continue
        if isinstance(value, bool) or not isinstance(value, int) or not -2 <= value <= 2:
            refused += 1
            continue
        conn.execute("INSERT INTO stance (ref, stance, why, model, scored_at) VALUES (?, ?, ?, ?, ?)",
                     (ref, value, why or "", model or SESSION_MODEL, when or ""))
        open_refs.discard(ref)
        taken += 1
    conn.commit()
    log("ca-stance: import: {0} reading(s) stored, {1} already read here or not open, "
        "{2} refused.".format(taken, kept, refused))
    return taken


def report(conn, log=print, top=8):
    """Members and senators with a reading, by average. Read-only."""
    rows = conn.execute(
        "SELECT COALESCE(s.person_id, s.speaker_key) AS who, MAX(s.speaker) AS speaker, "
        "AVG(st.stance) AS avg, COUNT(*) AS n FROM ca_speeches s JOIN stance st "
        "ON st.ref = 'ca-speech:' || s.speech_id GROUP BY who ORDER BY avg DESC").fetchall()
    log("ca-stance: {0} speaker(s) read.".format(len(rows)))
    for r in list(rows)[:top]:
        log("  {0:+.1f}  {1}  from {2} speech(es)".format(r["avg"], (r["speaker"] or "?")[:40], r["n"]))
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    ap.add_argument("--queue-out", metavar="PATH")
    ap.add_argument("--queue-in", metavar="PATH")
    ap.add_argument("--import-rows", metavar="PATH",
                    help="store readings from a SQLite file's stance table (scored on a copy)")
    ap.add_argument("--limit", type=int, default=20)
    ap.add_argument("--pending", action="store_true", help="count what is unscored, offline")
    ap.add_argument("--report", action="store_true", help="the readings so far, offline")
    ap.add_argument("--only", metavar="SPEC", help='sitting members only, these areas per chamber: '
                    '"commons:3,9,10;senate:1,4" (jobs/ca-stance-backfill.sh)')
    ap.add_argument("--sitting-first", action="store_true",
                    help="sitting members' and senators' items first (jobs/ca-stance-backfill.sh)")
    args = ap.parse_args(argv)
    only = parse_only(args.only) if args.only else None
    conn = db.init_db(db.connect(args.db))
    try:
        if args.queue_out:
            queue_out(conn, args.queue_out, args.date, args.limit, only=only,
                      sitting_first=args.sitting_first)
            return 0
        if args.queue_in:
            return 1 if queue_in(conn, args.queue_in, args.date, only=only) is None else 0
        if args.import_rows:
            return 1 if import_rows(conn, args.import_rows) is None else 0
        if args.report:
            report(conn)
            return 0
        ev = evidence(conn, only=only, sitting_first=args.sitting_first)
        week = (datetime.date.fromisoformat(args.date) - datetime.timedelta(days=7)).isoformat()
        print("ca-stance: {0} unscored ({1} speech(es), {2} question(s)); {3} dated in the last "
              "seven days. Free session judge only: nothing is sent from here.".format(
                  len(ev), sum(e.kind == "speech" for e in ev), sum(e.kind == "question" for e in ev),
                  sum(1 for e in ev if e.date > week)))
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
