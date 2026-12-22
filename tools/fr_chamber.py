#!/usr/bin/env python3
"""France: what was said in the Assemblée nationale, and the questions put.

    python3 tools/fr_chamber.py                      # the last three weeks
    python3 tools/fr_chamber.py --since 2026-09-01 --budget-seconds 600
    python3 tools/fr_chamber.py --only questions
    python3 tools/fr_chamber.py --dry-run
    python3 tools/fr_chamber.py --reclassify

Parity layer 5 (docs/country-parity-handover.md), 10 October 2026. From the
Assemblée's open data (Licence Ouverte, robots.txt allows everything; the
host tools/fr_rollcalls.py reads); the rest is src/chamber_store.py.

SPEECHES: the compte rendu intégral, one XML document per sitting, fetched by
its uid from /dyn/opendata/<uid>.xml (0.5 to 0.9 MB): CRSANR5L17S2027O1N012
is the 12th sitting of the ordinary session 2026-2027 (O1, October to June;
E1, E2 the extraordinary sessions of July and September). Numbers run on
without gaps, so each run walks a session from the last sitting read until
the next number is not there (404). A session never read is entered by a
binary search on the sitting date, so the first run does not read July to
reach September. Inside, each `paragraphe` carries its speaker (`orateur`:
name, quality, `id_acteur`); consecutive paragraphs by one speaker are one
speech, the presiding officer's are never stored, and the debate is the
title of the enclosing top-level `point`. The speaker's group comes from
fr_members / fr_groups (the French weekly's roster) when it holds them.
The whole-legislature Syceron dump (57 MB) is not used.

QUESTIONS: questions écrites (QE, Questions_ecrites.json.zip, 49 MB, about
800 a month) and questions au gouvernement (QG, 5.4 MB), the nightly dumps
of the whole legislature, read whole once a week; and the Sénat's (below). A question is classified
on the Assemblée's own index of it (rubrique, tête d'analyse, analyse),
never its full text: the index is the subject, the text cites much else.
The minister asked is `minInt`; the asker's name is the text's own opening
("Mme Mathilde Hignet appelle l'attention de ..."), the group `auteur.groupe`.
A published answer is recorded by its date in the Journal officiel; its text
is never read.

THE WHOLE LEGISLATURE, EVERY WEEK (23 October 2026: Chris, parity for the
leaders). The dumps hold the whole 17th legislature whatever the window, so
the questions step no longer drops what was published before --since: it
keeps every question on our ground since the legislature opened
(LEGISLATURE_START, 18 July 2024), as the UK keeps every written question
of the session, and an answer published this week to a question of last
year updates its row. Measured on a copy of store f71c0c8b0384: 446 questions
écrites and 56 questions au gouvernement on our ground, where the three-week
window had kept 22. No extra request: the same two dumps.

THE SÉNAT (23 October 2026: Chris, parity for the leaders). Its questions
come from data.senat.fr's open data (Licence Ouverte; /data/ is in
src/robots_guard.DOCUMENTED_APIS): questions-depuis-un-an.csv (1.8 MB,
Windows-1252, ';'), one row per question écrite (QE), orale sans débat
(QOSD) and d'actualité au Gouvernement (QG) published in the last year,
with the Sénat's own reference ('SEQ251006348', the key), the title, the
senator, the group, the ministry asked, the dates of publication and of the
answer in the JO, the Sénat's themes and the question's page. Classified on
the title and themes (as the Assemblée's on its own index), stored with the
kinds 'senate written', 'senate oral' and 'senate government'. The CSV
gives no text: src/pq_answers_fr.py reads the question and the answer from
the question's page on www.senat.fr (robots.txt asked). The 283 MB SQL dump
of every question since 1978 is not read. Measured on 23 October 2026: 5,157
questions in the year, 72 on our ground. One request.

RAW ARCHIVE. The sitting documents are archived. The two question dumps are
NOT (55 MB a week of a file rebuilt nightly and re-fetchable at the same
URL; the store keeps every question on our ground), as tools/ie_questions.py
does not archive its weeks.
"""

from __future__ import annotations

import bisect
import csv
import datetime
import io
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import chamber_store as cs  # noqa: E402
from src.http import FetchError  # noqa: E402

CC = "fr"
FEED = "fr-chamber"
LEG = 17
OPENDATA = "https://www.assemblee-nationale.fr/dyn/opendata/{0}.xml"
DUMPS = "https://data.assemblee-nationale.fr/static/openData/repository/{0}/questions/".format(LEG)
QUESTION_DUMPS = (("written", DUMPS + "questions_ecrites/Questions_ecrites.json.zip"),
                  ("government", DUMPS + "questions_gouvernement/Questions_gouvernement.json.zip"))
QUESTION_PAGE = "https://questions.assemblee-nationale.fr/q{0}/{0}-{1}{2}.htm"
LEGISLATURE_START = "2024-07-18"         # the 17th legislature's first sitting
SENATE_CSV = "https://data.senat.fr/data/questions/questions-depuis-un-an.csv"
SENATE_KINDS = {"QE": "senate written", "QOSD": "senate oral", "QG": "senate government"}
SENATE_CLOSED = ("Retirée", "Caduque", "Transformée")
CHAIR = re.compile(r"^(?:M\. le président|Mme la présidente)\b", re.I)
MAX_WALK = 60


# --- sessions and sittings -----------------------------------------------------------

def sessions_for(since, today):
    """Session codes that can hold sittings between since and today:
    'S2027O1' (October 2026 to June 2027), 'S2026E1', 'S2026E2'."""
    out = []
    d = datetime.date.fromisoformat(since)
    end = datetime.date.fromisoformat(today)
    while d <= end:
        if d.month >= 10:
            codes = ["S{0}O1".format(d.year + 1)]
        elif d.month <= 6:
            codes = ["S{0}O1".format(d.year)]
        else:
            codes = ["S{0}E1".format(d.year), "S{0}E2".format(d.year)]
        for c in codes:
            if c not in out:
                out.append(c)
        d = (d.replace(day=1) + datetime.timedelta(days=32)).replace(day=1)
    return out


def uid(session, n, leg=None):
    return "CRSANR5L{0}{1}N{2:03d}".format(leg or LEG, session, n)


def leg_of(run):
    """An earlier legislature (--term, the history backfill, 23 October 2026:
    Chris, "backfill everyone back to 2010"). Asked live that day: the 15th's
    comptes rendus are at the same /dyn/opendata/ address
    (CRSANR5L15S2018O1N100, 1.4 MB); the 14th's are not (404)."""
    return int(getattr(run, "term", None) or LEG)


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def _first(el, name):
    for e in el.iter():
        if _local(e.tag) == name:
            return e
    return None


def sitting_date(root):
    d = _first(root, "dateSeance")
    t = (d.text or "") if d is not None else ""
    return "{0}-{1}-{2}".format(t[:4], t[4:6], t[6:8]) if len(t) >= 8 else None


def _text(el):
    return " ".join("".join(el.itertext()).split()) if el is not None else ""


def parse_sitting(xml_bytes):
    """(date, [(debate, actor, name, quality, text)]): one entry per speech,
    consecutive paragraphs by one speaker joined; the chair's left out.

    The points of the agenda are SIBLINGS, not nested (measured on the
    2026-2027 session): a level-1 point opens a debate ("Questions au
    gouvernement", a bill's title) and the level-2 points after it are its
    parts ("Discussion générale", "Article 3"), or, under questions, each
    question ("Mobilisation lycéenne"), which is then the debate's own title."""
    date, speeches = parse_sitting_timed(xml_bytes)
    return date, [sp[:5] for sp in speeches]


def parse_sitting_timed(xml_bytes):
    """parse_sitting's speeches, in the same order (so the same '<doc>#<i>'
    speech ids), each with two more fields: the `stime` of its first and of its
    last paragraph, in seconds into the sitting's video on
    videos.assemblee-nationale.fr (None where the paragraph carries none).

    Additive, 11 October 2026, for the speech clips (src/country_clips.py):
    measured on sitting N016 (9 October 2026), the video file
    hemi_20261009084518 began recording at 08:45:18 and "La seance est
    ouverte" carries stime 895.39, i.e. 09:00:13, the opening the record gives."""
    root = ET.fromstring(xml_bytes)
    date = sitting_date(root)
    contenu = _first(root, "contenu")
    out, current = [], None
    level1 = level2 = None

    def title_of(point):
        return _text(next((c for c in point if _local(c.tag) == "texte"), None)) or None

    def debate_now():
        if level1 and level2 and level1.lower().startswith("questions"):
            return "{0}: {1}".format(level1, level2)
        return level1

    for block in (contenu if contenu is not None else []):
        if _local(block.tag) == "point":
            if block.get("nivpoint") == "1":
                level1, level2 = title_of(block) or level1, None
            else:
                level2 = title_of(block) or level2
        debate = debate_now()
        for child in block.iter():
            if _local(child.tag) != "paragraphe":
                continue
            orateur = _first(child, "orateur")
            name = _text(_first(orateur, "nom")) if orateur is not None else ""
            quality = _text(_first(orateur, "qualite")) if orateur is not None else ""
            actor = child.get("id_acteur") or ""
            texte = next((c for c in child if _local(c.tag) == "texte"), None)
            words = _text(texte)
            if not words:
                continue
            try:
                stime = float(texte.get("stime")) if texte is not None and texte.get("stime") else None
            except ValueError:
                stime = None
            if current and current[1] == actor and current[0] == debate and actor:
                current[4].append(words)
                if stime is not None:
                    current[6] = stime
                    if current[5] is None:
                        current[5] = stime
                continue
            current = [debate, actor, name, quality, [words], stime, stime]
            out.append(current)
    speeches = [(d, a, n, q, "\n".join(ws), t0, t1) for d, a, n, q, ws, t0, t1 in out
                if n and not CHAIR.match(n)]
    return date, speeches


def sitting_number_of_day(xml_bytes):
    """numSeanceJour: 1 for the day's first sitting (the video portal's
    "1ere seance"), 2, 3 ..., or None."""
    el = _first(ET.fromstring(xml_bytes), "numSeanceJour")
    try:
        return int((el.text or "").strip()) if el is not None else None
    except ValueError:
        return None


SUFFIX = re.compile(r"\s*\(([^)]{1,20})\)$")


def split_name(name):
    """'Mme Sandrine Josso (Dem)' -> ('Mme Sandrine Josso', 'Dem'): the
    compte rendu prints a speaker's group after the name on first mention."""
    m = SUFFIX.search(name or "")
    return (name[:m.start()], m.group(1)) if m else (name, None)


def groups(conn):
    """{acteur_ref: group abbreviation} from the French weekly's roster."""
    try:
        return {r[0]: r[1] for r in conn.execute(
            "SELECT m.acteur_ref, COALESCE(g.abbr, m.group_ref) FROM fr_members m "
            "LEFT JOIN fr_groups g ON g.organe_ref = m.group_ref")}
    except Exception:                               # noqa: BLE001
        try:
            return {r[0]: r[1] for r in conn.execute("SELECT acteur_ref, group_ref FROM fr_members")}
        except Exception:                           # noqa: BLE001
            return {}


def fetch(run, session, n):
    """The sitting's XML, or None when it is not (yet) there."""
    try:
        leg = leg_of(run)
        return run.client.get_bytes(OPENDATA.format(uid(session, n, leg)), FEED,
                                    "cr-{0}".format(uid(session, n, leg)))
    except FetchError as exc:
        if cs.not_found(exc):
            return None
        raise


def first_after(run, session):
    """The first sitting number dated after --since in a session never read:
    a binary search on the sitting date, so a first run does not read the
    whole session to reach its window. 1 when the session starts after."""
    lo, hi, top = 1, 1, None
    while hi < 512:
        blob = fetch(run, session, hi)
        if blob is None:
            top = hi
            break
        if (sitting_date(ET.fromstring(blob)) or "") > run.since:
            top = hi
            break
        lo, hi = hi, hi * 2
    if top is None:
        return hi
    while lo < top:
        mid = (lo + top) // 2
        blob = fetch(run, session, mid)
        if blob is not None and (sitting_date(ET.fromstring(blob)) or "") <= run.since:
            lo = mid + 1
        else:
            top = mid
    return lo


# The first day of each legislature since the 13th.
LEGISLATURES = ("2007-06-20", "2012-06-20", "2017-06-21", "2022-06-22", "2024-07-08")
# Who speaks for the government; a deputy named to it has given up the seat.
GOVERNMENT = re.compile(r"(?i)ministre|secr[ée]taire d.[ÉEé]tat|garde des sceaux|haut.commissaire")


class DayGroups:
    """The group a deputy sat in on a day: the one their recorded vote nearest
    to it, in the same legislature, was cast in (fr_votes keeps the group of
    each scrutin). The roster above holds only each sitting deputy's latest, so
    every deputy who had left was without one, and a speech of 2013 by one who
    stayed carried the group of today (16 December 2026)."""

    def __init__(self, conn):
        self.conn, self.votes = conn, {}
        try:
            self.abbr = {r[0]: r[1:] for r in conn.execute(
                "SELECT organe_ref, abbr, date_start, date_end FROM fr_groups WHERE abbr IS NOT NULL")}
            conn.execute("SELECT 1 FROM fr_votes LIMIT 1")
        except Exception:                           # noqa: BLE001 - a store without the French votes
            self.abbr = {}

    def of(self, actor, date):
        if not actor or not date or not self.abbr:
            return None
        if actor not in self.votes:
            self.votes[actor] = sorted(
                (d, g) for d, g in self.conn.execute(
                    "SELECT DISTINCT d.date, v.group_ref FROM fr_votes v JOIN fr_divisions d "
                    "ON d.division_key = v.division_key WHERE v.acteur_ref = ?", (actor,))
                if d and g in self.abbr)
        term = bisect.bisect_right(LEGISLATURES, date)
        day = datetime.date.fromisoformat(date[:10])

        def rank(vote):
            _abbr, start, end = self.abbr[vote[1]]
            held = (not start or start <= date) and (not end or date <= end)
            return (not held, abs((datetime.date.fromisoformat(vote[0][:10]) - day).days))
        cast = [v for v in self.votes[actor] if bisect.bisect_right(LEGISLATURES, v[0]) == term]
        return self.abbr[min(cast, key=rank)[1]][0] if cast else None


def group_of(roster, days, actor, name, quality, date):
    """The group to store: the day's, else the roster's (right only for the
    sitting legislature), else the one printed after the name."""
    if not GOVERNMENT.search(quality or ""):
        day = days.of(actor, date)
        if day:
            return day
    return (roster.get(actor) if date >= LEGISLATURES[-1] else None) or split_name(name)[1]


def fill_groups(conn):
    """Stored speeches given the group of the day, where a vote shows it: the
    blanks, and those that carried the group of today. Ministers are left."""
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='fr_speeches'").fetchone():
        return 0
    days, n = DayGroups(conn), 0
    for sid, date, actor, party, role in conn.execute(
            "SELECT speech_id, date, person_id, party, role FROM fr_speeches "
            "WHERE person_id IS NOT NULL").fetchall():
        group = None if GOVERNMENT.search(role or "") else days.of(actor, date)
        if group and group != party:
            n += conn.execute("UPDATE fr_speeches SET party=? WHERE speech_id=?", (group, sid)).rowcount
    return n


CRI14 = "https://www.assemblee-nationale.fr/14/cri/{0}/"
# The 14th's sessions, as /14/debats/index.asp lists them (10 December 2026).
SESSIONS_14 = ("2011-2012-extra", "2011-2012-extra2", "2012-2013", "2012-2013-extra",
               "2012-2013-extra2", "2012-2013-extra3", "2013-2014", "2013-2014-extra",
               "2013-2014-extra2", "2013-2014-extra3", "2014-2015", "2014-2015-extra",
               "2014-2015-extra2", "2015-2016", "2015-2016-extra", "2015-2016-extra2", "2016-2017")


def speeches_14(run):
    """The 14th legislature (2012-2017) from its sitting pages (src/fr_cri14.py):
    each session's index, then each sitting not yet read, kept when its date
    falls between --since and --until. Stored as the later legislatures'
    speeches are; doc ids 'CRI14-<session>-<page>'."""
    from src import fr_cri14
    roster, days = groups(run.conn), DayGroups(run.conn)
    until = getattr(run, "until", None) or run.today
    for session in SESSIONS_14:
        y0 = int(session[:4])
        if "{0}-07-01".format(y0 + 1) < run.since[:10] or "{0}-06-01".format(y0) > until:
            continue                       # a session (July to the next September) outside the window
        try:
            index = run.client.get_bytes(CRI14.format(session), FEED, "cri14-index-{0}".format(session))
        except FetchError as exc:
            run.gap("14th sitting index {0} unreadable: {1}".format(session, str(exc)[:100]))
            continue
        pages = fr_cri14.sittings(fr_cri14.decode(index))
        done = {r[0] for r in run.conn.execute(
            "SELECT doc_id FROM fr_record_reads WHERE doc_id LIKE ? AND status='read'",
            ("CRI14-{0}-%".format(session),))}
        todo = [p for p in pages if "CRI14-{0}-{1}".format(session, p[:-4]) not in done]
        run.log("  [compte rendu 14] {0}: {1} sitting(s) listed, {2} to read".format(
            session, len(pages), len(todo)))
        for page in todo:
            if run.out_of_time("sittings", run.docs):
                return
            doc_id = "CRI14-{0}-{1}".format(session, page[:-4])
            url = CRI14.format(session) + page
            try:
                blob = run.client.get_bytes(url, FEED, "cri14-{0}-{1}".format(session, page[:-4]))
            except FetchError as exc:
                run.gap("compte rendu {0}: {1}".format(doc_id, str(exc)[:100]))
                continue
            date, items = fr_cri14.parse(blob)
            if not date or (not items and not fr_cri14.chair_only(blob)):
                run.gap("compte rendu {0}: no date or no speech read".format(doc_id))
                continue
            if not (run.since[:10] <= date <= until):
                continue
            if not items:
                # Only the chair spoke (a session opened or closed, a sitting
                # adjourned): read, nothing to keep (10 December 2026).
                run.read(doc_id, "speeches", date, None, 0, 0, len(blob))
                run.log("  [compte rendu 14] {0} {1}: only the chair spoke".format(doc_id, date))
                continue
            titles, kept, matched = {}, [], 0
            for i, (debate, actor, name, quality, text) in enumerate(items):
                if debate not in titles:
                    titles[debate] = cs.classify_title(run.taxes, debate)
                m = cs.classify_speech(run.taxes, text, titles[debate])
                if not m:
                    continue
                sid = "{0}#{1}".format(doc_id, i)
                kept.append(sid)
                matched += 1
                run.speech({"speech_id": sid, "doc_id": doc_id, "date": date,
                            "debate_id": cs.short_id(debate or doc_id), "debate": debate,
                            "speaker": split_name(name)[0],
                            "party": group_of(roster, days, actor, name, quality, date),
                            "role": quality or "member", "person_id": actor or None,
                            "text": text, "url": url,
                            "title_areas": titles[debate].areas}, m)
            if not run.dry_run:
                cs.forget_speeches(run.conn, CC, doc_id, kept)
            run.read(doc_id, "speeches", date, None, len(items), matched, len(blob))
            run.log("  [compte rendu 14] {0} {1}: {2} speech(es), {3} on our ground".format(
                doc_id, date, len(items), matched))


def speeches(run):
    if leg_of(run) == 14:
        return speeches_14(run)
    roster, days = groups(run.conn), DayGroups(run.conn)
    leg = leg_of(run)
    for session in sessions_for(run.since, getattr(run, "until", None) or run.today):
        prefix = "CRSANR5L{0}{1}N".format(leg, session)
        row = run.conn.execute("SELECT MAX(doc_id) FROM fr_record_reads WHERE doc_id LIKE ? "
                               "AND status='read'", (prefix + "%",)).fetchone()
        n = int(row[0][len(prefix):]) + 1 if row and row[0] else first_after(run, session)
        misses = 0
        for _ in range(MAX_WALK):
            if run.out_of_time("sittings", run.docs):
                return
            try:
                blob = fetch(run, session, n)
            except FetchError as exc:
                run.gap("compte rendu {0}: {1}".format(uid(session, n, leg), str(exc)[:100]))
                break
            if blob is None:
                misses += 1
                if misses >= 2:
                    break
                n += 1
                continue
            misses = 0
            doc_id = uid(session, n, leg)
            try:
                date, items = parse_sitting(blob)
            except ET.ParseError as exc:
                run.gap("compte rendu {0} unreadable: {1}".format(doc_id, exc))
                n += 1
                continue
            titles, kept, matched = {}, [], 0
            for i, (debate, actor, name, quality, text) in enumerate(items):
                if debate not in titles:
                    titles[debate] = cs.classify_title(run.taxes, debate)
                m = cs.classify_speech(run.taxes, text, titles[debate])
                if not m:
                    continue
                sid = "{0}#{1}".format(doc_id, i)
                kept.append(sid)
                matched += 1
                run.speech({"speech_id": sid, "doc_id": doc_id, "date": date,
                            "debate_id": cs.short_id(debate or doc_id), "debate": debate,
                            "speaker": split_name(name)[0],
                            "party": group_of(roster, days, actor, name, quality, date),
                            "role": quality or "member", "person_id": actor or None,
                            "text": text, "url": OPENDATA.format(doc_id),
                            "title_areas": titles[debate].areas}, m)
            if not run.dry_run:
                cs.forget_speeches(run.conn, CC, doc_id, kept)
            run.read(doc_id, "speeches", date, None, len(items), matched, len(blob))
            run.log("  [compte rendu] {0} {1}: {2} speech(es), {3} on our ground".format(
                doc_id, date, len(items), matched))
            n += 1
        else:
            # The walk's cap, not the session's end: said, so a history
            # backfill period is not taken for finished.
            run.log("  [compte rendu] {0}: {1} sitting(s) walked this run; the rest next "
                    "run".format(session, MAX_WALK))


# --- questions -----------------------------------------------------------------------

ASKER = re.compile(r"^\s*((?:M\.|Mme)\s+[^,]{2,60}?)\s+(?:appelle|attire|interroge|demande|"
                   r"alerte|souhaite|sollicite|rappelle|signale|expose|questionne|porte)\b")


def _one(x):
    return x[0] if isinstance(x, list) and x else x


def jo_date(value):
    """A JO date as ISO: the current dumps print '2025-01-14...', the archived
    legislatures' '14/01/2015' (23 October 2026)."""
    v = (value or "").strip()
    m = re.match(r"^(\d{2})/(\d{2})/(\d{4})", v)
    return "{0}-{1}-{2}".format(m.group(3), m.group(2), m.group(1)) if m else v[:10]


def parse_question(q, kind, leg=None):
    num = (q.get("identifiant") or {}).get("numero")
    idx = q.get("indexationAN") or {}
    analyses = (idx.get("analyses") or {}).get("analyse")
    if not analyses:
        # The 15th legislature's dump spells it {"ANALYSE": {"ANA": ...}}
        # (15 December 2026): read as missing, its 45,665 questions were
        # classified on the one-word rubrique alone (0.7% on our ground,
        # against 2 to 3% in the 14th and 16th).
        analyses = (idx.get("ANALYSE") or {}).get("ANA") if isinstance(idx.get("ANALYSE"), dict) else None
    analyses = [a for a in analyses if isinstance(a, str)] if isinstance(analyses, list) else analyses
    analyse = "; ".join(analyses) if isinstance(analyses, list) else (analyses or "")
    tq = _one((q.get("textesQuestion") or {}).get("texteQuestion")) or {}
    rep = _one((q.get("textesReponse") or {}).get("texteReponse")) or {}
    # A QG of an archived legislature has no texteQuestion: its date is the
    # sitting's, in the answer's JO (the exchange is one text).
    date = jo_date((tq.get("infoJO") or {}).get("dateJO")
                   or ((_one((q.get("minAttribs") or {}).get("minAttrib")) or {}).get("infoJO") or {})
                   .get("dateJO")
                   or ((rep.get("infoJO") or {}).get("dateJO") if kind == "government" else None))
    text = re.sub(r"<[^>]+>", " ", tq.get("texte") or "")
    m = ASKER.match(text)
    answered = jo_date((rep.get("infoJO") or {}).get("dateJO")) or None
    group = ((q.get("auteur") or {}).get("groupe") or {}).get("abrege")
    code = q.get("type") or ("QE" if kind == "written" else "QG")
    # An earlier legislature's key carries it (src/pq_answers_fr.KEY).
    qid = "{0} {1}".format(code, num) if not leg or leg == LEG else "{0} {1}/{2}".format(
        code, leg, num)
    return {"question_id": qid, "kind": kind, "date": date,
            "title": analyse or idx.get("rubrique") or "",
            "text": "; ".join(t for t in (idx.get("rubrique"), idx.get("teteAnalyse")) if t),
            "asker": " ".join(m.group(1).split()) if m else None, "party": group,
            "addressee": (q.get("minInt") or {}).get("developpe"),
            "answered": answered if kind == "written" else "untracked",
            "url": QUESTION_PAGE.format(leg or LEG, num, code)}


def parse_senate_row(r):
    """One row of the Sénat's one-year CSV -> a question record, or None for a
    row with no reference."""
    ref = (r.get("Référence") or "").strip()
    if not ref:
        return None
    who = " ".join(x for x in ((r.get("Civilité") or "").strip(), (r.get("Prénom") or "").strip(),
                               (r.get("Nom") or "").strip()) if x)
    sort = (r.get("Sort") or "").strip()
    answered = (r.get("Date de réponse JO") or "").strip()[:10] or None
    if sort.startswith(SENATE_CLOSED):
        answered = None
    url = (r.get("URL Question") or "").strip().replace("http://", "https://", 1) or None
    return {"question_id": ref, "kind": SENATE_KINDS.get((r.get("Nature") or "").strip(), "senate written"),
            "date": (r.get("Date de publication JO") or "").strip()[:10],
            "title": (r.get("Titre") or "").strip(), "text": (r.get("Thème(s)") or "").strip(),
            "asker": who or None, "party": (r.get("Groupe") or "").strip() or None,
            "addressee": (r.get("Ministère de dépôt") or "").strip() or None,
            "answered": answered, "url": url}


def senate_rows(blob):
    """The CSV's rows as dicts (Windows-1252, ';')."""
    try:
        text = blob.decode("utf-8")
    except UnicodeDecodeError:
        text = blob.decode("cp1252", errors="replace")
    return list(csv.DictReader(io.StringIO(text), delimiter=";"))


def senate_questions(run):
    """The Sénat's questions of the last year (see THE SÉNAT above)."""
    try:
        blob = run.client.get_bytes(SENATE_CSV, FEED, "senat-questions-un-an", archive=False, timeout=120)
        rows = senate_rows(blob)
    except (FetchError, ValueError, csv.Error) as exc:
        run.gap("Sénat questions (data.senat.fr) unreadable: {0}".format(str(exc)[:100]))
        return
    if rows and "Référence" not in rows[0]:
        run.gap("Sénat questions CSV: no 'Référence' column (has the file changed?)")
        return
    listed = matched = 0
    for r in rows:
        q = parse_senate_row(r)
        if not q or not q["date"]:
            continue
        listed += 1
        m = cs.classify_question(run.taxes, q["title"], q["text"])
        if not m:
            continue
        matched += 1
        run.question(q, m)
    run.read("senat:{0}".format(run.today), "questions", run.today, None, listed, matched, len(blob))
    run.log("  [questions sénat] {0} published in the last year, {1} on our ground".format(listed, matched))


def past_questions(run, leg):
    """An earlier legislature's questions (--term, the history backfill, 23
    October 2026: Chris, "backfill everyone back to 2010"), from its own
    dumps, between --since and --until; the Sénat's are not in this read."""
    from src import pq_answers_fr as ans
    until = getattr(run, "until", None) or run.today
    for kind, code in (("written", "QE"), ("government", "QG")):
        if run.out_of_time("question dumps", run.questions):
            return
        try:
            # In Range parts (9 December 2026): the host drops the connection
            # 3 to 12 MB into the 14th's 134 MB QE dump on every whole GET,
            # which failed the 2 and 3 December runs after 4 attempts.
            url, slug = ans.dump_url(leg, code), "questions-{0}-{1}".format(kind, leg)
            parts = getattr(run.client, "get_bytes_in_parts", None)
            blob = (parts(url, FEED, slug, timeout=45) if callable(parts)
                    else run.client.get_bytes(url, FEED, slug, archive=False, timeout=600))
            zf = zipfile.ZipFile(io.BytesIO(blob))
        except (FetchError, zipfile.BadZipFile) as exc:
            run.gap("{0} questions dump of the {1}th unreadable: {2}".format(kind, leg,
                                                                           str(exc)[:100]))
            continue
        listed = matched = 0
        for obj in ans.dump_records(zf):
            try:
                q = parse_question(obj, kind, leg)
            except (KeyError, ValueError, TypeError, AttributeError):
                continue
            if not q["date"] or not (run.since <= q["date"] <= until):
                continue
            listed += 1
            m = cs.classify_question(run.taxes, q["title"], q["text"])
            if not m:
                continue
            matched += 1
            run.question(q, m)
        run.read("{0}:{1}:{2}:{3}".format(kind, leg, run.since, until), "questions", run.today,
                 None, listed, matched, len(blob))
        run.log("  [questions {0}, {1}th] {2} published {3} to {4}, {5} on our ground".format(
            kind, leg, listed, run.since, until, matched))


def questions(run):
    if getattr(run, "term", None) and int(run.term) != LEG:
        return past_questions(run, int(run.term))
    # The whole legislature every week (23 October 2026: Chris, parity for the
    # leaders): the dumps hold it all, so nothing before --since is dropped.
    since = min(run.since, LEGISLATURE_START)
    for kind, url in QUESTION_DUMPS:
        if run.out_of_time("question dumps", run.questions):
            return
        try:
            from src import pq_answers_fr
            blob = pq_answers_fr.cached_dump(url)
            if blob is None:
                blob = run.client.get_bytes(url, FEED, "questions-" + kind, archive=False,
                                            timeout=180)
            zf = zipfile.ZipFile(io.BytesIO(blob))
            pq_answers_fr.keep_dump(url, blob)      # the answers reader uses this copy
        except (FetchError, zipfile.BadZipFile) as exc:
            run.gap("{0} questions dump unreadable: {1}".format(kind, str(exc)[:100]))
            continue
        listed = matched = 0
        for name in zf.namelist():
            if not name.endswith(".json"):
                continue
            try:
                q = parse_question(json.loads(zf.read(name))["question"], kind)
            except (KeyError, ValueError, TypeError):
                continue
            if not q["date"] or q["date"] <= since:
                continue
            listed += 1
            m = cs.classify_question(run.taxes, q["title"], q["text"])
            if not m:
                continue
            matched += 1
            run.question(q, m)
        run.read("{0}:{1}:{2}".format(kind, since, run.today), "questions", run.today,
                 None, listed, matched, len(blob))
        run.log("  [questions {0}] {1} published since {2}, {3} on our ground".format(
            kind, listed, since, matched))
    if not run.out_of_time("Sénat questions", run.questions):
        senate_questions(run)


if __name__ == "__main__":
    sys.exit(cs.main(CC, {"speeches": speeches, "questions": questions}, doc=__doc__))
