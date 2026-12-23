#!/usr/bin/env python3
"""Croatia: what was said in the Hrvatski sabor, speech by speech.

    python3 tools/hr_chamber.py                      # the last three weeks
    python3 tools/hr_chamber.py --since 2026-09-01 --budget-seconds 600
    python3 tools/hr_chamber.py --dry-run
    python3 tools/hr_chamber.py --reclassify

Remaining speech coverage (11 October 2026, branch gaps-speeches), on the
shared chamber layer (src/chamber_store.py). The source is the one the
profiles' party history already reads (tools/hr_party_history.py, X6): the
Sabor's e-Doc transcripts, edoc.sabor.hr/Views/FonogramView.aspx?tdrid=<id>,
keyless; robots.txt on edoc.sabor.hr is absent (404, measured 10 and 11
October 2026) and www.sabor.hr's disallows none of it.

THE SOURCE, measured 11 October 2026. One transcript per agenda item (or
per joint debate of several items, "20; 21"): the item's title, then the
day's date ("24.09.2026."), then each contribution headed "Surname, Name
(PARTY)" (a state secretary or guest has no party: "Nekić, Darko"),
followed by its paragraphs. The House's and the chair's interruptions are
printed inline as "…/Upadica predsjednik: Hvala kolega …/…" and are cut
before matching: they are someone else's words. A page is about 1.1 MB
(mostly page furniture) and answers in about a second. The newest transcript
on 11 October 2026 was of 29 September: the record follows the sitting by
days, so Croatia is not a same-day source (no live read).

THE CHAIR. The transcript does not label the presiding officer, who opens,
calls each speaker and rules on points of order. The chair is told by the
shape of the record: the presiding officer's turns alternate with everyone
else's (X, chair, Y, chair, Z), so a turn whose speaker also holds the turn
two places before or after it, around someone else's, is the chair's when
that speaker does so in at least half their turns, around at least two
different people who are not themselves chairs (a member answering back and
forth around the chair holds turns around the chair only), or, where only
two people speak, when theirs are the short turns (chair_turns). A vice-president who later speaks from the floor between
other chairs' turns is kept: that turn is not sandwiched.

WHICH TRANSCRIPTS. Ids are one sequence across e-Doc, numbered when an item
is put on the agenda, not when it is debated. Each run reads ids from just
above the newest known (the list page's frontier, or the newest
hr_transcripts row) down SPAN ids, skipping a transcript already read whose
last day is a week old, and one tools/hr_party_history.py has read with a
last day before --since. A transcript whose last day is under a week old is
read again (a debate can continue). Each page read is also handed to the
party history's own store (hr_transcripts, hr_party_seen), so the profiles'
walk never fetches it twice; this step runs before it in the weekly.

QUESTIONS (19 October 2026): the members' questions (zastupnička pitanja),
e-Doc question cards by their sequential id, newest first, into hr_questions;
see questions() below and src/pq_answers_hr.py, which reads the answers.

ROLES. A speaker matched to exactly one hr_members name of the 11th Sabor is
a member, with that slug as person_id; a member whose mandate is on hold
('U mirovanju': a minister, as a rule) is 'Government (mandate on hold)', and
a speaker with no party heading is 'Government or guest'.
"""

from __future__ import annotations

import datetime
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import chamber_store as cs  # noqa: E402
from src import pq_answers_hr as pqa_hr  # noqa: E402
from src.http import FetchError  # noqa: E402
import hr_party_history as hph  # noqa: E402

CC = "hr"
FEED = hph.FEED                     # the same feed and slugs: one raw archive
HOST = hph.HOST
SPAN = 150                          # ids read below the newest, each run
LOOKAHEAD = 10
SETTLED_DAYS = 7                    # a transcript whose last day is older is not re-read

_HEAD = re.compile(r"^(?P<name>[A-ZČĆŽŠĐ][\w'’.-]+(?:[ -][A-ZČĆŽŠĐ][\w'’.-]+)*,"
                   r"\s*[A-ZČĆŽŠĐ][\w'’.-]+(?:\s+[A-ZČĆŽŠĐ][\w'’.-]+){0,2})"
                   r"(?:\s*\((?P<party>[^()\n<>]{1,40})\))?$")
_UPADICA = re.compile(r"…?\s*/\s*Upadica\b[^/]*/\s*…?")
_ITEMS = re.compile(r"^\d+(?:\s*;\s*\d+)*$")


def turns_of(page):
    """{'saziv', 'session_no', 'titles', 'turns': [{'speaker', 'party', 'date',
    'text'}]} from one transcript page, or None when it holds no transcript."""
    m = hph._SAZIV.search(page or "")
    if not m:
        return None
    lines = hph.lines_of(page)
    titles, turns, day, cur, started = [], [], None, None, False
    head = "Svi govornici" in lines
    after = not head
    for ln in lines:
        d = hph._DAY.match(ln)
        if d:
            try:
                day = datetime.date(int(d.group(3)), int(d.group(2)),
                                    int(d.group(1))).isoformat()
            except ValueError:
                pass
            started = True
            continue
        if not started:
            # The item's title follows the "Svi govornici" link (and the item
            # numbers of a joint debate, "20; 21"): "Aktualno prijepodne" is
            # question time.
            if ln == "Svi govornici":
                after = True
            elif after and ln not in ("-", "PDF") and not _ITEMS.match(ln) and (
                    head or (len(ln) > 25 and not ln.startswith(("Saziv", "Rasprave",
                                                                  "Povratak", ".")))):
                titles.append(ln)
            continue
        if ln in ("PDF", "Učitavanje"):
            continue
        h = _HEAD.match(ln)
        if h and len(ln) <= 90:
            cur = {"speaker": " ".join(h.group("name").split()),
                   "party": (h.group("party") or "").strip() or None, "date": day,
                   "lines": []}
            turns.append(cur)
            continue
        if cur is None:
            continue
        text = _UPADICA.sub(" ", ln).strip(" …")
        if text:
            cur["lines"].append(text)
    for t in turns:
        t["text"] = "\n".join(t.pop("lines"))
    return {"saziv": m.group(1), "session_no": m.group(2), "titles": titles, "turns": turns}


def chair_turns(turns):
    """Indexes of the presiding officer's turns (module docstring, THE CHAIR)."""
    names = [t["speaker"] for t in turns]
    sandwich, around = set(), {}
    for i, who in enumerate(names):
        for j in (i - 2, i + 2):
            mid = (i + j) // 2
            if 0 <= j < len(names) and names[j] == who and names[mid] != who:
                sandwich.add(i)
                around.setdefault(who, set()).add(names[mid])
    count, held, size = {}, {}, {}
    for i, who in enumerate(names):
        count[who] = count.get(who, 0) + 1
        size[who] = size.get(who, 0) + len(turns[i]["text"])
        if i in sandwich:
            held[who] = held.get(who, 0) + 1
    able = [w for w, n in held.items() if n >= 2 and n * 2 >= count[w]]
    # A member answering back and forth (A, chair, A, chair, A) also holds
    # turns around someone: the chair holds them around SEVERAL people. A
    # member who answers two chairs in turn holds turns around two people,
    # both of them chairs, so the chairs (who hold the most) come first.
    # Peeled in order of turns held: the chairs found so far are discounted.
    chairs = set()
    for w in sorted(able, key=lambda x: (-held[x], x)):
        if len(around.get(w, set()) - chairs) >= 2:
            chairs.add(w)
    if not chairs and able:
        # Two speakers only: the chair is the one whose turns are short.
        w = min(able, key=lambda x: size[x] / count[x])
        if size[w] / count[w] < 400:
            chairs = {w}
    return {i for i in sandwich if names[i] in chairs}


def roster(conn):
    """{folded 'Surname, Name': (slug, mandate)} of the 11th Sabor; a shared
    name maps to None."""
    out = {}
    try:
        rows = conn.execute("SELECT slug, name, mandate FROM hr_members WHERE saziv = ?",
                            (hph.SAZIV_NO,)).fetchall()
    except Exception:                               # noqa: BLE001
        return {}
    for slug, name, mandate in rows:
        k = hph.fold(name)
        out[k] = None if k in out else (slug, mandate)
    return out


def role_of(turn, member):
    if member and (member[1] or "").startswith("U mirovanju"):
        return "Government (mandate on hold)"
    if not turn["party"]:
        return "Government or guest"
    return "member"


def candidates(run, newest):
    """[(tdrid, why)] to read this run, newest first."""
    known = {r[0]: (r[1], r[2]) for r in run.conn.execute(
        "SELECT tdrid, saziv, last_date FROM hr_transcripts WHERE tdrid >= ?",
        (hph.START,)).fetchall()}
    found = [t for t, (s, _d) in known.items() if s]
    top = max([hph.START] + found + ([newest] if newest else []))
    settled = (datetime.date.fromisoformat(run.today)
               - datetime.timedelta(days=SETTLED_DAYS)).isoformat()
    out = []
    for t in range(top + LOOKAHEAD, max(hph.START, top - SPAN) - 1, -1):
        saziv, last = known.get(t, (None, None))
        ver, status = cs.read_state(run.conn, CC, "tdrid-{0}".format(t))
        if saziv and last and last < run.since:
            if status and not run.dry_run:
                cs.seen(run.conn, CC, "tdrid-{0}".format(t), run.today)
            continue
        if status == "read" and ver and ver.split("|")[0] < settled:
            if not run.dry_run:
                cs.seen(run.conn, CC, "tdrid-{0}".format(t), run.today)
            continue
        if t in known and not saziv and t < top - 40:
            continue                                # an item never debated; the walk rechecks it
        out.append(t)
    return out


# EARLIER SAZIVI (the history backfill, --until; 23 October 2026: Chris,
# "backfill everyone back to 2010"). Transcript ids (tdrid) run below the
# 11th Sabor's first (hph.START) through the earlier sazivi. A backfill run
# walks down from the lowest id an earlier backfill run reached (the read
# 'fonogrami-floor', its id in `segments`), TD_MAX_BACKFILL ids a run, keeps
# transcripts of any saziv whose days fall between --since and --until, and
# ends when TD_OLD_STREAK transcripts in a row predate --since.
TD_MAX_BACKFILL = 1500
TD_OLD_STREAK = 40
# "-v2" (8 December 2026): e-Doc had been sending every transcript gzipped
# with no Content-Encoding, so the first walk (to id 1998676 by 8 December)
# parsed nothing and stored nothing; src/http.py now unpacks such replies,
# and the new name starts the walk again from the 11th Sabor's first id.
TD_FLOOR_DOC = "fonogrami-floor-v2"
# THE 5TH TO 7TH SABOR (15 December 2026). Their transcripts are not below the
# high ids at all: e-Doc numbers them from about 3,000 (V, 2006) to 15,660 (VII,
# September 2015), and nothing answers from there to the VIII's 2,012,500. The
# walk above would reach the III-IV block (2,000,000 to 2,006,300, 1996-2003),
# stop on its streak of old transcripts and never come down to them. A window
# that names a top of its own (HR_TD_TOP) walks from there with a floor of its
# own, so 2010 to 2015 is read from the low block.
TD_TOP_ENV = "HR_TD_TOP"


def td_walk():
    """(top id, floor doc) of this run's walk: the high block's, or the one
    HR_TD_TOP names."""
    named = (os.environ.get(TD_TOP_ENV) or "").strip()
    if named:
        return int(named), "{0}-from-{1}".format(TD_FLOOR_DOC, int(named))
    return hph.START - 1, TD_FLOOR_DOC


def past_speeches(run):
    members = roster(run.conn)
    start, floor_doc = td_walk()
    row = run.conn.execute("SELECT segments FROM hr_record_reads WHERE doc_id=?",
                           (floor_doc,)).fetchone()
    top = int(row[0]) - 1 if row and row[0] else start
    low, old, walked = top + 1, 0, 0
    for tdrid in range(top, max(0, top - TD_MAX_BACKFILL), -1):
        if run.out_of_time("transcripts", walked):
            break
        low = tdrid
        walked += 1
        try:
            page = run.client.get_text(hph.VIEW.format(tdrid), FEED, "fonogram-{0}".format(tdrid))
        except FetchError as exc:
            if cs.not_found(exc):
                continue
            run.gap("transcript {0} unreadable: {1}".format(tdrid, str(exc)[:100]))
            if getattr(exc, "host_skipped", False):
                break
            continue
        got = turns_of(page)
        if got is None or not got["turns"]:
            continue
        days = sorted(t["date"] for t in got["turns"] if t["date"])
        if days and days[-1] < run.since:
            old += 1
            if old >= TD_OLD_STREAK:
                break
            continue
        old = 0
        if days and days[0] > run.until:
            continue
        process(run, tdrid, got, members)
    if not run.dry_run:
        cs.mark_read(run.conn, CC, floor_doc, "speeches", run.today, None, low, 0, 0,
                     run.today)
    if old < TD_OLD_STREAK and low > 1:
        run.log("  [fonogrami] walked down to id {0}; the rest next run".format(low))


# THE SITTING SABOR'S OWN PAST (14 December 2026). The party-history walk stored every
# 11th-Sabor transcript's metadata (hr_transcripts), so the weekly's candidates skip
# them as dated before its window, and the backfill walks only below the 11th's first
# id: 901 transcripts of May 2024 to August 2026 were never read for speeches. A
# backfill window that starts on or after the 11th's first sitting reads those the
# store knows and has not read, newest first.
SITTING_FROM = "2024-05-22"


def sitting_speeches(run):
    run.client.enable_gzip(HOST)
    members = roster(run.conn)
    todo = [t for (t,) in run.conn.execute(
        "SELECT tdrid FROM hr_transcripts WHERE tdrid >= ? AND saziv = ? "
        "AND last_date >= ? AND last_date <= ? ORDER BY tdrid DESC",
        (hph.START, hph.SAZIV, run.since, run.until))]
    todo = [t for t in todo if cs.read_state(run.conn, CC, "tdrid-{0}".format(t))[1] != "read"]
    run.log("  [fonogrami] {0} transcript(s) of the sitting Sabor never read".format(len(todo)))
    fetched = 0
    for tdrid in todo:
        if run.out_of_time("transcripts", fetched):
            return
        try:
            page = run.client.get_text(hph.VIEW.format(tdrid), FEED, "fonogram-{0}".format(tdrid))
        except FetchError as exc:
            if cs.not_found(exc):
                continue
            run.gap("transcript {0} unreadable: {1}".format(tdrid, str(exc)[:100]))
            if getattr(exc, "host_skipped", False):
                return
            continue
        fetched += 1
        got = turns_of(page)
        if got is None or not got["turns"]:
            continue
        process(run, tdrid, got, members)


def speeches(run):
    if getattr(run, "until", None):
        if run.since >= SITTING_FROM:
            return sitting_speeches(run)
        return past_speeches(run)
    run.client.enable_gzip(HOST)
    members = roster(run.conn)
    party_roster = hph.members(run.conn) if members else {}
    try:
        newest = hph.frontier(run.client.get_text(hph.LIST, FEED, "fonogrami"))
    except FetchError as exc:
        if getattr(exc, "host_skipped", False):
            # robots.txt unreachable (src/robots_guard): one gap, no walk.
            run.gap("edoc.sabor.hr not read: {0}".format(exc))
            return
        run.log("  [hr-chamber] transcript list unreadable ({0}); walking from the newest id "
                "read".format(str(exc)[:80]))
        newest = None
    todo = candidates(run, newest)
    run.log("  [fonogrami] {0} transcript id(s) to read (newest {1})".format(len(todo), newest))
    fetched = 0
    for tdrid in todo:
        if run.out_of_time("transcripts", fetched):
            return
        try:
            page = run.client.get_text(hph.VIEW.format(tdrid), FEED, "fonogram-{0}".format(tdrid))
        except FetchError as exc:
            if cs.not_found(exc):
                continue
            run.gap("transcript {0} unreadable: {1}".format(tdrid, str(exc)[:100]))
            if getattr(exc, "host_skipped", False):
                return
            continue
        fetched += 1
        if not run.dry_run and party_roster:
            hph.store(run.conn, tdrid, hph.parse(page), party_roster, run.today)
        got = turns_of(page)
        if got is None or got["saziv"] != hph.SAZIV or not got["turns"]:
            continue
        process(run, tdrid, got, members)


def process(run, tdrid, got, members):
    """Classify and store one transcript's speeches; mark it read."""
    turns = got["turns"]
    days = sorted({t["date"] for t in turns if t["date"]})
    debate = " / ".join(got["titles"]) or "(agenda item {0})".format(tdrid)
    title = cs.classify_title(run.taxes, debate)
    chair = chair_turns(turns)
    url = hph.VIEW.format(tdrid)
    doc_id = "tdrid-{0}".format(tdrid)
    keep, matched, chars = [], 0, 0
    for i, t in enumerate(turns):
        if i in chair:
            continue
        chars += len(t["text"])
        m = cs.classify_speech(run.taxes, t["text"], title)
        if not m:
            continue
        member = members.get(hph.fold(t["speaker"]))
        # Keyed on the words, not the page: a joint debate is printed whole
        # under each of its items' ids (2017599 to 2017602, measured), and
        # must be stored once.
        sid = "{0}#{1}".format(t["date"], cs.short_id(t["speaker"], t["text"][:400]))
        keep.append(sid)
        matched += 1
        run.speech({"speech_id": sid, "doc_id": doc_id, "date": t["date"], "chamber": None,
                    "debate_id": cs.short_id(debate), "debate": debate, "speaker": t["speaker"],
                    "party": t["party"], "role": role_of(t, member),
                    "person_id": member[0] if member else None, "text": t["text"],
                    "url": url, "title_areas": title.areas}, m)
    if not run.dry_run:
        cs.forget_speeches(run.conn, CC, doc_id, keep)
    run.read(doc_id, "speeches", days[-1] if days else None,
             "{0}|{1}".format(days[-1] if days else "", len(turns)), len(turns) - len(chair),
             matched, chars)
    run.log("  [fonogram] {0} ({1}): {2} speech(es), {3} chair turn(s) left out, {4} on our "
            "ground".format(tdrid, days[-1] if days else "?", len(turns) - len(chair), len(chair),
                            matched))


# --- questions (19 October 2026) -------------------------------------------------------

Q_LIST = "https://edoc.sabor.hr/ZastupnickaPitanja.aspx"
Q_VIEW = pqa_hr.VIEW
Q_FEED = "hr-questions"
Q_LOOKAHEAD = 15            # ids above the list's newest, asked in case the list lags
Q_OLD_STREAK = 25           # consecutive ids dated before --since: the walk stops
Q_MAX = 1500                # ids walked at most in one run (the 11th Sabor: about 1,150)
parse_question = pqa_hr.parse_question     # one card -> record (src/pq_answers_hr.py)
# THE HISTORY BACKFILL (--until, 23 October 2026: Chris, "backfill everyone
# back to 2010"): the walk resumes below the lowest id an earlier backfill run
# reached (kept as the read 'pitanja-floor', its id in `segments`), up to
# Q_MAX_BACKFILL ids a run, and ends when Q_OLD_STREAK ids in a row were
# tabled before --since. Cards tabled after --until are walked, not stored.
Q_MAX_BACKFILL = 3000
Q_FLOOR_DOC = "pitanja-floor"
# The ids are not in date order all the way down (14 December 2026): below
# 10,889 (September 2020) the 9th Sabor's cards run back to 2012, but blocks
# of 2000-2001 cards sit among them (ids near 10,200 and 10,826), and the
# 25-in-a-row stop ended the walk at the first such block with nothing
# before 2020 stored. A history walk stops only after this many.
Q_OLD_STREAK_HISTORY = 600
# A second history window walks from the top again with a floor of its own
# (HR_Q_FLOOR names it), e.g. the 11th Sabor's questions, which the first
# window walked past as tabled after its --until.
Q_FLOOR_ENV = "HR_Q_FLOOR"
# UNTITLED CARDS (23 December 2026). Cards with no subject line (most of
# 2010-11 and 2014-15) are classified on the question's own text: a written
# card's PDF (OCR 'hrv' where it is a scan; without OCR a gap, never a
# guess), an oral card's per-question transcript. The first since-2010 walk
# passed them all by, so a window with this floor walks every id again and
# reads only untitled cards, skipping any card already stored.
Q_UNTITLED_FLOOR = "pitanja-floor-untitled"
OCR_MOD = None              # src/ocr by default; a test's stand-in otherwise


def q_frontier(page):
    ids = [int(x) for x in re.findall(r"ZastupnickoPitanjeKarticaView\.aspx\?id=(\d+)", page or "")]
    return max(ids) if ids else None


def untitled_text(run, q):
    """(text, why) for an untitled card: its question's own words, from the
    question's PDF or the oral question's transcript. text None when there is
    nothing to read; why names a document that could not be read (a gap)."""
    from src import pq_scan
    if q.get("question_doc"):
        try:
            raw = run.client.get_bytes(pqa_hr.DOC.format(q["question_doc"]), Q_FEED,
                                       "pitanje-doc-{0}".format(q["question_doc"]))
            text, _method = pq_scan.pdf_text(raw, "hrv", OCR_MOD)
        except FetchError as exc:
            return None, "question {0}'s document unreadable: {1}".format(q["question_id"],
                                                                           str(exc)[:100])
        except pq_scan.Unreadable as exc:
            return None, "question {0}'s document: {1}".format(q["question_id"], str(exc)[:120])
        return pqa_hr.question_body(text) or None, None
    if q.get("fonogram"):
        try:
            page = run.client.get_text(pqa_hr.FONO.format(q["fonogram"]), Q_FEED,
                                       "pitanje-fonogram-{0}".format(q["question_id"]))
        except FetchError as exc:
            return None, "question {0}'s transcript unreadable: {1}".format(q["question_id"],
                                                                             str(exc)[:100])
        text = pqa_hr.fonogram_question(page, q.get("asker"))
        return (text, None) if text else (None, "question {0}'s transcript has none of {1}'s "
                                          "words".format(q["question_id"], q.get("asker")))
    return None, None


def questions(run):
    """Members' questions (zastupnička pitanja) from e-Doc, newest first.

    The list (ZastupnickaPitanja.aspx) pages by ASP.NET postback, so only its
    first page is read, for the newest id; the cards are plain GETs by their
    sequential id (Views/ZastupnickoPitanjeKarticaView.aspx?id=<n>), walked
    down from just above it until Q_OLD_STREAK ids in a row were tabled
    before --since. Classified on the question's own subject line ("vezano
    uz ..."), as Poland's and Portugal's titles are; the Sabor's policy fields
    ("Obrazovanje i znanost") are context, never matched. A card with no
    subject line is classified on its question's own TEXT instead (the first
    pqa_hr.CLASSIFY_CHARS of it, untitled_text), never on the policy fields,
    and stored with the first sentence of that text as its title. Whether and
    when it was answered is recorded; the answer is read by src/pq_answers_hr.py."""
    run.client.enable_gzip(HOST)
    try:
        newest = q_frontier(run.client.get_text(Q_LIST, Q_FEED, "pitanja"))
    except FetchError as exc:
        run.gap("question list unreadable: {0}".format(str(exc)[:100]))
        return
    if not newest:
        run.gap("question list: no question ids on the first page")
        return
    walked, stored, matched, old, top = 0, 0, 0, 0, newest + Q_LOOKAHEAD
    until = getattr(run, "until", None)
    cap, streak, floor_doc = Q_MAX, Q_OLD_STREAK, Q_FLOOR_DOC
    untitled_only, untitled_read = False, 0
    if until:
        floor_doc = os.environ.get(Q_FLOOR_ENV) or Q_FLOOR_DOC
        untitled_only = floor_doc == Q_UNTITLED_FLOOR
        row = run.conn.execute("SELECT segments FROM hr_record_reads WHERE doc_id=?",
                               (floor_doc,)).fetchone()
        if row and row[0]:
            top = int(row[0]) - 1
        cap, streak = Q_MAX_BACKFILL, Q_OLD_STREAK_HISTORY
    stored_ids = ({str(r[0]) for r in run.conn.execute("SELECT question_id FROM hr_questions")}
                  if untitled_only else set())
    low = top + 1
    for qid in range(top, max(0, top - cap), -1):
        if run.out_of_time("questions", walked):
            break
        low = qid
        if str(qid) in stored_ids:
            continue                    # stored already: the untitled window never reads it again
        walked += 1
        try:
            page = run.client.get_text(Q_VIEW.format(qid), Q_FEED, "pitanje-{0}".format(qid))
        except FetchError as exc:
            if cs.not_found(exc):
                continue
            run.gap("question {0} unreadable: {1}".format(qid, str(exc)[:100]))
            continue
        q = parse_question(page, qid)
        if q is None:
            continue
        if q["date"] and q["date"] < run.since:
            old += 1
            if old >= streak:
                break
            continue
        old = 0
        if until and q["date"] and q["date"] > until:
            continue
        if untitled_only and not q.get("untitled"):
            continue
        stored += 1
        if q.get("untitled"):
            text, why = untitled_text(run, q)
            if why:
                run.gap(why)
            if not text:
                continue
            untitled_read += 1
            q["text"] = text
            q["title"] = pqa_hr.untitled_title(text)
            m = cs.classify_question(run.taxes, text[:pqa_hr.CLASSIFY_CHARS])
        else:
            m = cs.classify_question(run.taxes, q["title"])
        if not m:
            continue
        matched += 1
        run.question(q, m)
        if not run.dry_run:
            run.conn.commit()           # never hold the store's write lock across the walk
    if until and not run.dry_run:
        cs.mark_read(run.conn, CC, floor_doc, "questions", run.today, None, low, 0, 0,
                     run.today)
        if old < streak and low > 1:
            run.log("  [pitanja] walked down to id {0}; the rest next run".format(low))
            run.stopped = True          # the period is partial, not done
    run.read("pitanja:{0}:{1}".format(run.since, run.today), "questions", run.today, None,
             stored, matched, 0)
    run.log("  [pitanja] ids {0} down: {1} card(s) read, {2} tabled since {3}, {4} on our "
            "ground; {5} untitled card(s) read from their text{6}".format(
                top, walked, stored, run.since, matched, untitled_read,
                " (untitled cards only)" if untitled_only else ""))


if __name__ == "__main__":
    # Questions first: a few dozen small cards, before the transcripts' long walk.
    sys.exit(cs.main(CC, {"questions": questions, "speeches": speeches}, doc=__doc__))
