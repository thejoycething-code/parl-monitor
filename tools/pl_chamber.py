#!/usr/bin/env python3
"""Poland: the Sejm's interpellations, written questions and speeches.

    python3 tools/pl_chamber.py                      # the last three weeks
    python3 tools/pl_chamber.py --since 2026-09-01
    python3 tools/pl_chamber.py --dry-run
    python3 tools/pl_chamber.py --reclassify

Parity layer 5 (docs/country-parity-handover.md), 10 October 2026. From the
Sejm's open API (api.sejm.gov.pl, keyless; the source tools/pl_rollcalls.py
reads); the rest is src/chamber_store.py.

QUESTIONS. Interpelacje (/sejm/term10/interpellations, about 600 a month)
and zapytania poselskie (/writtenQuestions), each with its number, the date
received, the title ("Interpelacja w sprawie ..."), the deputies who signed
it (`from`, API member ids) and the minister asked (`to`), and the replies
received. Read newest first (`sort_by=-receiptDate`, honoured on questions),
a page at a time, until a page reaches back past --since. Classified on the
title alone; a speaker's club is that of their nearest vote (DayClubs), and the askers' come from pl_members (the Polish weekly's
own roster) when it holds them. A reply's arrival is recorded as the date
answered; its text is never read.

THE API IS SLOW on these lists: 2.8 seconds for a page of interpellations
but 80 seconds for two written questions on 10 October 2026 (the list
endpoint sorts the whole term). The timeout here is two and a half minutes
a page; a list that does not answer is a gap and the next run's three-week
lookback reads it again.

SPEECHES (11 October 2026, branch gaps-speeches). The transcripts endpoint
gave no answer within 30 to 45 seconds on 9 and 10 October 2026; retried
politely on 11 October it answered at once: the statement list of a day
(/proceedings/<n>/<date>/transcripts, 55 KB, about 290 statements for 8
October) and each statement alone as HTML (/transcripts/<num>, 15 KB, under
a second): the agenda point(s) debated ("29. i 30. punkt porządku
dziennego" and their titles), the speaker's office and name ("Poseł Mateusz
Morawiecki:") and the words, with the House's interjections in brackets
("(Oklaski)", "(Głos z sali: ...)", "(Poseł Joanna Frydrych: ...)"), which
are cut before matching: they are other members' words. The list gives each
statement's API member id (memberID, pl_members.mp_id), office, times and
whether it was delivered ("unspoken": a statement handed in for the record).
The chair (statement 0, "Marszałek", the whole day) and the secretaries'
readings are never fetched.

BUDGET. A sitting day is about 290 requests, so speeches drain: days newest
first, statements in order, each statement read remembered in
pl_record_reads (feed 'speech-file') so nothing is fetched twice; a day left
part-read is 'partial' and finished next run. The step runs after the
questions. Not a same-day source as measured (the record of Thursday 8
October was there on Sunday 11 October; the delay was not measured), so no
live read.

THE DAY'S RECORD AT ONCE (21 October 2026, branch pl-speeches-fast). A
statement at a time read about one a second: the Mini's run of 21 October
read 789 statements in its 600 seconds and stopped part-way through the
third of six days. The API also serves each sitting day's whole
stenographic record as ONE PDF (/proceedings/<n>/<date>/transcripts/pdf,
the documented endpoint beside the statement list; 3.3 MB and 180 pages
for 8 October, about ten seconds to fetch and ten to read with pypdf). So
a day with work left is now read from that PDF: the statement list still
says who spoke, in order, with their API member id, office and whether
they spoke, and the PDF is cut at each speaker's heading as it prints it
("Poseł Janusz Cichoń:", "Minister Finansów i Gospodarki / Andrzej
Domański:", "Poseł Sprawozdawca Iwona Karolewska:"), found in the list's
order. A statement runs to the next listed speaker's heading or the
chair's ("Wicemarszałek Szymon Hołownia:", "Marszałek:"), whichever comes
first, so the chair's words are never a member's. The page furniture (page
numbers, "66. posiedzenie Sejmu w dniu ...", the running head) is cut and
the typesetter's line-end hyphens are joined. Statements handed in for the
record ('unspoken') are printed in the day's appendix ("Załącznik -- Teksty
wystąpień niewygłoszonych") under "Poseł X" and their club, grouped under
the agenda point ("-- punkt 31. porządku dziennego"); they are cut the
same way, and the point's title printed above each group is cut off the
statement before it.
  The AGENDA POINT is the one thing the PDF does not print per statement,
and the edition groups speeches by it, so it still comes from the
statement's own HTML, exactly as before: that page is fetched for the
first statement of the day and wherever the point may change (the running
head changes, or the chair's words before the statement name a point of
the agenda: "Przystępujemy do rozpatrzenia punktu ... porządku
dziennego"), and every statement after it takes the same point. An
appendix statement takes the point its group names, once a spoken
statement has shown that number's title; else its own page is fetched.
Measured on 8 October: 243 of 243 spoken statements found, 26 pages
fetched for their points; the texts matched the statement pages word for
word to 97 to 100% (the PDF prints en dashes and curly quotes the HTML
does not). Measured live on 21 October 2026 from the laptop, on a fresh
scratch store: the five sitting days since 30 September (6 to 9 and 20
October), 1,546 statements, all of them read in 270 seconds (1,453 from
the PDFs, 93 statement pages), 100 on our ground; the statement-by-statement
route had read 789 in its 600 seconds on the Mini that morning. The
matches agree with that route's on the days both read whole (18 on 8
October, 4 on 9 October).
  FALLBACK. Any statement the PDF does not yield (its heading not found in
order, or nothing between it and the next one) is read the old way, its
own HTML page, and so is the whole day when the PDF cannot be fetched or
read (a [gap]-free log line: the statement route still answers). A day
with fewer than PDF_MIN statements left reads them one at a time: the PDF
costs more than a few pages.
"""

from __future__ import annotations

import datetime
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import html as htmlmod  # noqa: E402
import re  # noqa: E402

from src import chamber_store as cs  # noqa: E402
from src.http import FetchError  # noqa: E402
from src.prov_fetch import Unreadable, pdf_text  # noqa: E402

CC = "pl"
FEED = "pl-chamber"
API = "https://api.sejm.gov.pl/sejm"
TERM = 10
PAGE = 200
# 10 pages (2,000 records) until 22 October 2026: the questions' one-off
# backfill (src/chamber_store.QUESTIONS_FROM) met that cap at 18 March with
# 2,000 interpellations since 1 March; 30 pages leave room for it.
MAX_PAGES = 30
# The whole term, once (23 October 2026: Chris, parity for the leaders;
# src/chamber_store.QUESTIONS_TERM_FROM): about 20,300 interpellations and
# 4,100 written questions since 13 November 2023, so a read reaching back
# before QUESTIONS_FROM may take up to this many pages a list.
BACKFILL_PAGES = 150
TIMEOUT = 150
LISTS = (("interpellation", "interpellations"), ("written", "writtenQuestions"))
# An earlier term, whole (--term, the history backfill; 23 October 2026:
# Chris, "backfill everyone back to 2010"). A term holds some 20,000 to
# 30,000 interpellations; the 6th term's list is empty (asked that day), so
# the earliest is the 7th (from 8 November 2011).
TERM_PAGES = 400


def term_of(run):
    return int(getattr(run, "term", None) or TERM)


def members(conn, term=TERM):
    """{api id: (name, club)} from pl_members, the weekly's roster; {} without it."""
    try:
        return {str(r[0]): (r[1], r[2]) for r in conn.execute(
            "SELECT mp_id, name, club FROM pl_members WHERE term=?", (term,))}
    except Exception:                               # noqa: BLE001
        return {}


class DayClubs:
    """The club a deputy sat in on a day: that of the vote nearest to it in the term
    (pl_votes.club is the club AT THE VOTE). pl_members holds only the last one, so
    whoever ended unaffiliated was 'niez.' on every speech (16 December 2026)."""
    PROBES = 12                     # a deputy with no vote on so many sitting days either side had no seat

    def __init__(self, conn):
        self.conn, self.days = conn, {}             # {term: [(day, a vote of that day)]}
        try:
            for term, day, key in conn.execute(
                    "SELECT term, substr(voted_at, 1, 10), MIN(division_key) FROM pl_divisions "
                    "WHERE voted_at IS NOT NULL AND kind = 'ELECTRONIC' GROUP BY 1, 2").fetchall():
                self.days.setdefault(str(term), []).append((datetime.date.fromisoformat(day), key))
        except Exception:                           # noqa: BLE001 - a store without the Polish votes
            self.days = {}

    def of(self, mp_key, date):
        term = str(mp_key or "").split("/")[0]
        if not date or not self.days.get(term):
            return None
        day = datetime.date.fromisoformat(date[:10])
        for _day, key in sorted(self.days[term], key=lambda v: (abs((v[0] - day).days), v[1]))[:self.PROBES]:
            row = self.conn.execute("SELECT club FROM pl_votes WHERE division_key = ? AND mp_key = ?",
                                    (key, mp_key)).fetchone()
            if row and row[0]:
                return row[0]
        return None


def fill_clubs(conn):
    """Stored deputies' speeches given the club of the day, where a vote shows it."""
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='pl_speeches'").fetchone():
        return 0
    days, n = DayClubs(conn), 0
    for sid, date, key, party in conn.execute(
            "SELECT speech_id, date, person_id, party FROM pl_speeches WHERE person_id IS NOT NULL").fetchall():
        club = days.of(key, date)
        if club and club != party:
            n += conn.execute("UPDATE pl_speeches SET party=? WHERE speech_id=?", (club, sid)).rowcount
    return n


def parse(rec, kind, roster, term=TERM):
    signers = [str(int(x)) if str(x).isdigit() else str(x) for x in rec.get("from") or []]
    first = roster.get(signers[0]) if signers else None
    asker = first[0] if first else ("deputy {0}".format(signers[0]) if signers else None)
    if asker and len(signers) > 1:
        asker = "{0} and {1} other(s)".format(asker, len(signers) - 1)
    # A delay notice ('prolongation') is not an answer (19 October 2026).
    replies = [r for r in rec.get("replies") or [] if r.get("receiptDate")
               and not r.get("prolongation")]
    link = next((l.get("href") for l in rec.get("links") or []
                 if l.get("rel") == "web-description"), None)
    return {"question_id": "{0} {1}/{2}".format("I" if kind == "interpellation" else "Z",
                                                term, rec.get("num")),
            "kind": kind, "date": (rec.get("receiptDate") or "")[:10],
            "title": rec.get("title") or "", "text": None, "asker": asker,
            "party": first[1] if first else None,
            "addressee": "; ".join(rec.get("to") or []) or None,
            "answered": min(r["receiptDate"][:10] for r in replies) if replies else None,
            "url": link}


def questions(run):
    term = term_of(run)
    roster = members(run.conn, term)
    for kind, path in LISTS:
        listed, page, done = [], 0, False
        cap = (TERM_PAGES if term != TERM else
               MAX_PAGES if run.since >= cs.QUESTIONS_FROM else BACKFILL_PAGES)
        while page < cap and not done:
            url = "{0}/term{1}/{2}?limit={3}&offset={4}&sort_by=-receiptDate".format(
                API, term, path, PAGE, page * PAGE)
            try:
                got = run.client.get_json(url, FEED, "{0}-{1}{2}-p{3}".format(
                    path, "" if term == TERM else "t{0}-".format(term), run.since, page),
                    timeout=TIMEOUT)
            except (FetchError, ValueError) as exc:
                run.gap("{0} since {1}, page {2}: {3}".format(path, run.since, page,
                                                              str(exc)[:100]))
                break
            for rec in got or []:
                if (rec.get("receiptDate") or "")[:10] <= run.since:
                    done = True
                    continue
                listed.append(rec)
            if len(got or []) < PAGE:
                done = True
            page += 1
        matched = 0
        for rec in listed:
            q = parse(rec, kind, roster, term)
            m = cs.classify_question(run.taxes, q["title"])
            if not m:
                continue
            matched += 1
            run.question(q, m)
        run.read("{0}:{1}{2}:{3}".format(path, "" if term == TERM else "t{0}:".format(term),
                                         run.since, run.today), "questions", run.today, None,
                 len(listed), matched, 0)
        run.log("  [{0}] {1} received since {2}, {3} on our ground".format(
            path, len(listed), run.since, matched))
        if run.out_of_time("question lists", len(listed)):
            return


# --- speeches ------------------------------------------------------------------------

STATEMENT_TIMEOUT = 60
# The House's reactions and other members' interjections, in brackets.
_NOISE = re.compile(r"\((?:[^()]{1,80}?:[^()]*|(?:Oklaski|Poruszenie|Wesołość|Gwar|Dzwonek|Głos|"
                    r"Głosy|Przerwa|Sygnał|Posłowie|Posłanki|Część|Burzliwe|Okrzyki|Śmiech|"
                    r"Brawa|Wrzawa|Oklaski|Posłanka|Poseł|Marszałek|Wicemarszałek)[^()]*)\)")
_POINT = re.compile(r'(?is)(?:<h2 class="punkt">(.*?)</h2>\s*)?<p class="punkt-tytul">(.*?)</p>|'
                    r'<h2 class="punkt">(.*?)</h2>')
_SPEAKER = re.compile(r'(?is)<h2 class="mowca">(.*?)</h2>')
_PARA = re.compile(r"(?is)<p(?:\s[^>]*)?>(.*?)</p>")


def _plain(fragment):
    return " ".join(htmlmod.unescape(re.sub(r"<[^>]+>", " ", fragment or "")).split())


def parse_statement(page):
    """{'point': 'debate title', 'label': 'Poseł X', 'text': words} from one
    statement's HTML; the interjections and the House's reactions are cut."""
    point = _POINT.search(page or "")
    debate = None
    if point:
        debate = (_plain(point.group(2)) or _plain(point.group(1)) or _plain(point.group(3))
                  ).rstrip(".") or None
    speaker = _SPEAKER.search(page or "")
    body = page[speaker.end():] if speaker else (page or "")
    paras = []
    for p in _PARA.findall(body):
        if 'class="punkt' in p:
            continue
        t = _NOISE.sub(" ", _plain(p)).strip()
        if t:
            paras.append(" ".join(t.split()))
    numbers = _plain(point.group(1) or point.group(3)) if point else ""
    return {"point": debate, "label": _plain(speaker.group(1)).rstrip(":") if speaker else None,
            "text": "\n".join(paras),
            "points": tuple(int(n) for n in re.findall(r"(\d+)\.", numbers))}


def sitting_days(run):
    """[(proceeding number, ISO date)] of sitting days from --since to today,
    newest first."""
    term = term_of(run)
    got = run.client.get_json("{0}/term{1}/proceedings".format(API, term), FEED,
                              "proceedings" if term == TERM else "proceedings-t{0}".format(term),
                              timeout=TIMEOUT)
    out = []
    for p in got or []:
        if not p.get("number"):
            continue
        for d in p.get("dates") or []:
            if run.since <= d <= (getattr(run, "until", None) or run.today):
                out.append((p["number"], d))
    return sorted(out, key=lambda x: x[1], reverse=True)


def wanted(st):
    """A member's or a government speaker's statement: never the chair's day
    record (number 0, 'Marszałek') or a secretary reading the announcements."""
    func = (st.get("function") or "").lower()
    return bool(st.get("num")) and not st.get("secretary") and "marszałek" not in func


def role_of(st):
    func = (st.get("function") or "").strip()
    role = "member" if func.lower() in ("poseł", "posłanka", "") else func
    if st.get("unspoken"):
        role += " (not delivered: handed in for the record)"
    return role


# --- the day's record at once (21 October 2026) --------------------------------------

DAY_PDF_TIMEOUT = 180
# Below this many statements left in a day, read them one at a time: the
# PDF is about twenty seconds, a statement page under one.
PDF_MIN = 25
_PAGE_BREAK = "\n=====PAGE\n"
_PAGE_NO = re.compile(r"^\s*\d{1,4}\s*$")
_SITTING_LINE = re.compile(r"^\s*\d+\.\s+posiedzenie\s+Sejmu\s+w\s+dniu\s.*r\.\s*$")
# The appendix's own running head, wherever pypdf puts it on the page.
_APPENDIX_FURNITURE = re.compile(r"^\s*(?:Teksty wystąpień niewygłoszonych|Załącznik)\s*$")
# The sitting's agenda, printed after the last day's appendix ("Porządek
# dzienny / 66. posiedzenia Sejmu ..."): it and every page after it are cut.
_AGENDA_ANNEX = re.compile(r"(?m)^Porządek dzienny\s*\n\s*\d+\.\s+posiedzenia\s+Sejmu")
# The back cover ("TŁOCZONO Z POLECENIA MARSZAŁKA SEJMU ...").
_COLOPHON = re.compile(r"(?m)^TŁOCZONO Z POLECENIA")
# The chair: "Marszałek:", "Wicemarszałek Szymon Hołownia:", "Marszałek Senior X:".
_CHAIR = re.compile(r"(?m)^(?:Wice)?[Mm]arszałek(?:\s+[^\n:.]{3,60})?:\s*$")
# An appendix group: "– punkt 31. porządku dziennego", "– punkty 29. i 30. ...",
# or the members' statements at the day's end ("Oświadczenia poselskie").
_GROUP = re.compile(r"(?m)^(?:[–-]\s*punkty?\s+([\d.,\si]+?)\s*porządku\s+dziennego|"
                    r"(Oświadczenia)\s+poselskie)\s*$")
# The agenda point of the members' statements, which has no number.
STATEMENTS_POINT = "Oświadczenia"
_LINE_HYPHEN = re.compile(r"(\w) ?-\s*\n(?=[a-ząćęłńóśźż])")
_LINE_COMPOUND = re.compile(r"-\s*\n(?=[A-ZĄĆĘŁŃÓŚŹŻ])")
# What a statement's first appendix lines may be: the club and the kind of text.
_CLUB = re.compile(r"^(?:\w+\s+)?(?:Klub|Koło)\b")


def day_text(raw):
    """The day's PDF as text, its pages joined by _PAGE_BREAK (Unreadable
    when it is not a whole PDF)."""
    return pdf_text(raw, joiner=_PAGE_BREAK)


def _layout(text):
    """(body, [(offset, running head)]): the day's text with the page
    furniture cut, and where each page starts with the running head it
    printed (None on a page without one)."""
    body, heads = [], []
    at = 0
    for page in (text or "").split(_PAGE_BREAK):
        if _AGENDA_ANNEX.search(page):
            break
        if _COLOPHON.search(page):
            continue
        lines = page.split("\n")
        head, keep, skip = None, [], set()
        for i, line in enumerate(lines):
            if i in skip or _PAGE_NO.match(line) or _APPENDIX_FURNITURE.match(line):
                continue
            if _SITTING_LINE.match(line):
                j = i + 1
                while j < len(lines) and _PAGE_NO.match(lines[j]):
                    j += 1
                if j < len(lines) and lines[j].strip():
                    head = lines[j].strip()
                    skip.add(j)
                continue
            keep.append(line)
        chunk = "\n".join(keep) + "\n"
        heads.append((at, head))
        body.append(chunk)
        at += len(chunk)
    return "".join(body), heads


def _heading(st, appendix=False):
    """The speaker's heading as the record prints it: office then name, on
    one line or two, a rapporteur's office with "Sprawozdawca"; a colon in
    the debate, none in the appendix."""
    func = r"\s+".join(re.escape(w) for w in (st.get("function") or "").split())
    name = r"\s+".join(re.escape(w) for w in (st.get("name") or "").split())
    if not name:
        return None
    lead = func + r"\s+(?:Sprawozdawc[ay]\s+)?" if func else ""
    return re.compile(r"(?m)^" + lead + name + (r"[ \t]*\n" if appendix else r"\s*:\s*$"))


def _words(raw):
    """A cut of the record as one line of words: line-end hyphens joined
    ("po -\nsłowie", "Leśnic-\ntwa"), a compound's kept ("Gosek-\nPopiołek"),
    the House's interjections cut as on the statement pages."""
    t = _LINE_HYPHEN.sub(r"\1", raw or "")
    t = _LINE_COMPOUND.sub("-", t)
    t = " ".join(t.split())
    return " ".join(_NOISE.sub(" ", t).split())


def _group_key(m):
    """An appendix group's key: its point numbers, or the members' statements."""
    if m.group(2):
        return (STATEMENTS_POINT,)
    return tuple(int(n) for n in re.findall(r"\d+", m.group(1)))


def _strip_club(raw):
    """An appendix statement's first lines are its club, on one line or
    more ("Klub Parlamentarny Koalicja Obywatelska – Plat-" / "forma
    Obywatelska, Nowoczesna, Inicjatywa Polska," / "Zieloni"; "Koalicyjny
    Klub Parlamentarny Lewicy (Nowa" / "Lewica, PPS, Unia Pracy)"), then
    perhaps the kind of text on a line of its own ("Pytania"); the words
    start after them."""
    lines = raw.split("\n")
    while lines and not lines[0].strip():
        lines.pop(0)
    if not lines or not _CLUB.match(lines[0]):
        return raw
    club = lines.pop(0)
    while lines and (club.rstrip().endswith(("-", "–", ",")) or club.count("(") > club.count(")")):
        club += " " + lines.pop(0)
    if lines and len(lines[0].split()) == 1:
        lines.pop(0)
    return "\n".join(lines)


def _title_block_start(raw):
    """Where the next group's printed title starts inside an appendix cut
    (the lines before "– punkt N. porządku dziennego" that do not end a
    sentence), else None."""
    m = _GROUP.search(raw)
    if not m:
        return None
    lines = raw[:m.start()].split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    at = m.start()
    while lines:
        line = lines[-1]
        if line.rstrip().endswith((".", "?", "!", ")", "”", "\"", "…", ":", ";")):
            break
        at -= len(line) + 1
        lines.pop()
    return max(at, 0)


def split_day(text, statements):
    """{statement num: {'text', 'head', 'before', 'points'}} cut from the
    day's record, for every listed statement the record yields. 'head' is
    the page's running head where the statement starts, 'before' the words
    between it and the statement before (the chair's, usually); 'points' is
    the appendix group's point numbers (an unspoken statement), else ()."""
    body, heads = _layout(text)

    def head_at(pos):
        last = None
        for at, head in heads:
            if at > pos:
                break
            last = head or last
        return last

    chairs = [m.start() for m in _CHAIR.finditer(body)]
    numbered = [st for st in statements if st.get("num")]
    spoken = [st for st in numbered if not st.get("unspoken")]
    unspoken = [st for st in numbered if st.get("unspoken")]
    out, located, cursor = {}, [], 0
    for st in spoken:
        rx = _heading(st)
        m = rx.search(body, cursor) if rx else None
        if m:
            located.append((st, m.start(), m.end()))
            cursor = m.end()
    prev_end = 0
    for k, (st, start, end) in enumerate(located):
        stop = located[k + 1][1] if k + 1 < len(located) else len(body)
        chair = next((c for c in chairs if c > end), None)
        if chair is not None and chair < stop:
            stop = chair
        words = _words(body[end:stop])
        if words:
            out[st["num"]] = {"text": words, "head": head_at(start), "points": (),
                              "before": " ".join(body[prev_end:start].split())}
        prev_end = stop
    # The appendix: after the day's last chair heading and last spoken
    # statement. It is printed by agenda point, not in the list's order (8
    # October 2026: the last listed, a correction of a vote, sits in the
    # middle), so each speaker's k-th listed statement is their k-th
    # heading there, and a statement runs to the next heading of anyone's.
    # It opens with its first group's point line; a "Poseł X" line before
    # that is the debate's footnote to an unspoken text, not the text.
    cursor = max([cursor] + chairs)
    groups = [(m.start(), _group_key(m)) for m in _GROUP.finditer(body, cursor)]
    if groups:
        cursor = groups[0][0]
    seen, found = {}, []
    for st in unspoken:
        rx = _heading(st, appendix=True)
        if rx is None:
            continue
        key = rx.pattern
        hits = seen.setdefault(key, [(m.start(), m.end()) for m in rx.finditer(body, cursor)])
        k = sum(1 for other, _s, _e in found if _heading(other, appendix=True).pattern == key)
        if k < len(hits):
            found.append((st, hits[k][0], hits[k][1]))
    starts = sorted(start for _st, start, _end in found)
    for st, start, end in found:
        stop = next((x for x in starts if x > start), len(body))
        raw = _strip_club(body[end:stop])
        cut = _title_block_start(raw)
        if cut is not None:
            raw = raw[:cut]
        words = _words(raw)
        points = next((p for at, p in reversed(groups) if at < start), ())
        if words:
            out[st["num"]] = {"text": words, "head": None, "points": points, "before": ""}
    return out


def point_changes(seg, last_head):
    """True where the agenda point may change before a spoken statement:
    the running head differs from the statement before's, or the words
    before it name a point of the agenda."""
    return seg["head"] != last_head or "porządku dziennego" in (seg["before"] or "")


def speeches(run):
    # An earlier term (--term, the history backfill, 23 October 2026).
    term = term_of(run)
    roster = members(run.conn, term)
    clubs = DayClubs(run.conn)
    try:
        days = sitting_days(run)
    except (FetchError, ValueError) as exc:
        run.gap("proceedings list unreadable: {0}".format(str(exc)[:100]))
        return
    run.log("  [posiedzenia] {0} sitting day(s) since {1}".format(len(days), run.since))
    fetched = 0
    for num, date in days:
        doc_id = "{0}/{1}".format(num, date)
        if cs.read_state(run.conn, CC, doc_id)[1] == "read":
            if not run.dry_run:
                cs.seen(run.conn, CC, doc_id, run.today)
                # Commit per item: never hold the write lock across a request (24 October 2026: Chris, 'fix the Ecuador lock issue now').
                run.conn.commit()
            continue
        if run.out_of_time("speeches", fetched):
            return
        base = "{0}/term{1}/proceedings/{2}/{3}/transcripts".format(API, term, num, date)
        try:
            listed = run.client.get_json(base, FEED, "transcripts-{0}-{1}".format(num, date),
                                         timeout=STATEMENT_TIMEOUT)
        except (FetchError, ValueError) as exc:
            if cs.not_found(exc):
                continue
            run.gap("statement list {0} unreadable: {1}".format(doc_id, str(exc)[:100]))
            if not run.dry_run:
                run.conn.commit()
            continue
        everyone = (listed or {}).get("statements") or []
        statements = [st for st in everyone if wanted(st)]
        if not statements:
            # Listed before its record is published (Friday 9 October 2026 on
            # the Sunday after): not read, so the next run asks again.
            run.log("  [posiedzenie] {0}: no statements published yet".format(doc_id))
            continue
        left = [st for st in statements
                if cs.read_state(run.conn, CC, "{0}#{1}".format(doc_id, st["num"]))[1] != "read"]
        cut, from_pdf = {}, 0
        if len(left) >= PDF_MIN:
            try:
                raw = run.client.get_bytes(base + "/pdf", FEED, "transcript-pdf-{0}-{1}".format(
                    num, date), timeout=DAY_PDF_TIMEOUT)
                cut = split_day(day_text(raw), everyone)
            except (FetchError, Unreadable) as exc:
                if not cs.not_found(exc):
                    run.log("  [posiedzenie] {0}: the day's PDF not read ({1}); statement by "
                            "statement".format(doc_id, str(exc)[:100]))
        titles, matched, done, chars, pages = {}, 0, 0, 0, 0
        point, by_number, last_head = None, {}, object()
        for st in statements:
            file_id = "{0}#{1}".format(doc_id, st["num"])
            seg = cut.get(st["num"])
            changes = seg is not None and not st.get("unspoken") and point_changes(seg, last_head)
            if seg is not None and not st.get("unspoken"):
                last_head = seg["head"]
            if cs.read_state(run.conn, CC, file_id)[1] == "read":
                done += 1
                if changes:
                    point = None              # a later statement learns it again
                continue
            if run.out_of_time("speeches", fetched):
                break
            url = "{0}/{1}".format(base, st["num"])
            debate = None
            if seg is not None:
                if st.get("unspoken"):
                    named = {by_number.get(n) for n in seg["points"]}
                    debate = named.pop() if len(named) == 1 and None not in named else None
                elif not changes and point is not None:
                    debate = point
            source = None
            if seg is not None and debate is not None:
                got = {"text": seg["text"], "point": debate, "label": None}
                from_pdf += 1
                fetched += 1
                source = "day-pdf"
            else:
                try:
                    page = run.client.get_text(url, FEED, "transcript-{0}-{1}-{2}".format(
                        num, date, st["num"]), timeout=STATEMENT_TIMEOUT)
                except FetchError as exc:
                    if cs.not_found(exc):
                        continue
                    run.gap("statement {0} unreadable: {1}".format(file_id, str(exc)[:80]))
                    if not run.dry_run:
                        run.conn.commit()
                    continue
                fetched += 1
                pages += 1
                got = parse_statement(page)
                if got["point"]:
                    for n in got.get("points") or ((STATEMENTS_POINT,) if got["point"] ==
                                                   STATEMENTS_POINT else ()):
                        by_number[n] = got["point"]
                    if not st.get("unspoken"):
                        point = got["point"]
            done += 1
            chars += len(got["text"])
            debate = got["point"] or "(agenda point not printed)"
            if debate not in titles:
                titles[debate] = cs.classify_title(run.taxes, debate)
            m = cs.classify_speech(run.taxes, got["text"], titles[debate])
            hit = 0
            if m:
                hit = 1
                matched += 1
                mid = str(st.get("memberID") or "")
                member = roster.get(mid) if mid and mid != "0" else None
                run.speech({"speech_id": file_id, "doc_id": doc_id, "date": date,
                            "chamber": None, "debate_id": cs.short_id(num, debate),
                            "debate": debate, "speaker": st.get("name") or got["label"],
                            "party": (clubs.of("{0}/{1}".format(term, mid), date) or member[1])
                            if member else None, "role": role_of(st),
                            "person_id": "{0}/{1}".format(term, mid) if member else None,
                            "text": got["text"], "url": url,
                            "title_areas": titles[debate].areas}, m)
            if not run.dry_run:
                cs.mark_read(run.conn, CC, file_id, "speech-file", date, source, 1, hit,
                             len(got["text"]), run.today)
                run.conn.commit()
        complete = done >= len(statements)
        prior = run.conn.execute("SELECT matched FROM pl_record_reads WHERE doc_id=?",
                                 (doc_id,)).fetchone()
        run.read(doc_id, "speeches", date, None, len(statements),
                 matched + ((prior[0] or 0) if prior else 0), chars,
                 "read" if complete else "partial")
        run.log("  [posiedzenie] {0}: {1} statement(s), {2} read this run ({3} from the day's "
                "PDF, {4} statement page(s)), {5} on our ground{6}".format(
                    doc_id, len(statements), from_pdf + pages, from_pdf, pages, matched,
                    "" if complete else "; part-read, the rest next run"))
        if not complete and run.stopped:
            return



# --- committee sittings (18 December 2026) ------------------------------------------
#
# What was said in the Sejm's committees, from the same API: each term's
# committees (/committees), each committee's sittings (/committees/<code>/sittings:
# date, number, agenda, whether closed) and each sitting's record as one HTML page
# (/committees/<code>/sittings/<num>/html, 20 to 150 KB). Asked on 18 December 2026,
# the record is there for the 7th to the 10th terms (from November 2011); the 6th
# term's lists answered 500. A contribution opens on a bold heading, the speaker's
# office, name and club, and a colon ('<p><b>Poseł Joanna Mucha (Polska2050-TD):
# </b><br>'), and runs to the next. Whoever chairs ('Przewodnicząca poseł ...',
# 'Zastępca przewodniczącego ...') is never stored, as the plenary's chair is not.
# A closed sitting has no record and is not asked for. The debate is the committee
# and the sitting's agenda.

COMMITTEE_TIMEOUT = 90
# A sitting this old with no record published is read as empty, so it is not asked again.
COMMITTEE_PUBLISHED_DAYS = 60
_BOLD = re.compile(r"(?is)<p(?:\s[^>]*)?>\s*<b>(.*?)</b>")
_DEPUTY = re.compile(r"^(?:Poseł|Posłanka)(?:\s+sprawozdaw(?:ca|czyni))?\s+(.+?)\s*(?:\(([^()]+)\))?$")


_OUTSIDE = re.compile(r"\s*(?:[–—-]\s*)?(?:spoza\s+skład(?:u|ów)\s+[Kk]omisji|nie\s*będ[ąa]c[ay]\s+członki?(?:em|nią)\s+[Kk]omisji)\s*$")


def committee_sittings(run):
    """[(code, committee name, sitting number, ISO date, agenda)] of the term's open
    committee sittings from --since to --until (or today), newest first."""
    term = term_of(run)
    until = getattr(run, "until", None) or run.today
    listed = run.client.get_json("{0}/term{1}/committees".format(API, term), FEED,
                                 "committees-t{0}".format(term), timeout=TIMEOUT)
    out = []
    for c in listed or []:
        code = c.get("code")
        if not code:
            continue
        try:
            sittings = run.client.get_json("{0}/term{1}/committees/{2}/sittings".format(API, term, code),
                                           FEED, "committee-sittings-t{0}-{1}".format(term, code),
                                           timeout=TIMEOUT)
        except (FetchError, ValueError) as exc:
            run.gap("committee {0} (term {1}): sittings unreadable: {2}".format(code, term, str(exc)[:80]))
            continue
        for s in sittings or []:
            date = (s.get("date") or "")[:10]
            if s.get("num") and not s.get("closed") and run.since <= date <= until:
                out.append((code, c.get("name") or code, s["num"], date, _plain(s.get("agenda") or "")))
    return sorted(out, key=lambda x: (x[3], x[0], x[2]), reverse=True)


def committee_parts(page):
    """[(heading, words)] of a sitting's record, in order: each bold heading that
    ends in a colon opens a contribution, which runs to the next such heading.
    The House's reactions and interjections in brackets are cut."""
    heads = [m for m in _BOLD.finditer(page or "") if _plain(m.group(1)).endswith(":")]
    out = []
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(page)
        paras = [" ".join(_NOISE.sub(" ", _plain(p)).split())
                 for p in re.split(r"(?i)<p(?:\s[^>]*)?>|<br\s*/?>", page[m.end():end])]
        out.append((_plain(m.group(1)).rstrip(":").strip(), "\n".join(p for p in paras if p)))
    return out


def first_last(name):
    """'iwona arent' of 'Iwona Ewa Arent': the roll of the 7th term prints the middle
    name, the committee records leave it out (20 December 2026)."""
    words = (name or "").casefold().split()
    return " ".join((words[0], words[-1])) if len(words) > 1 else ""


MEP = "Poseł do Parlamentu Europejskiego"
_MEP = re.compile(r"^(?:Poseł|Posłanka)\s+do\s+(?:PE|Parlamentu\s+Europejskiego)\s+(.+?)\s*(?:\(([^()]+)\))?$")


def committee_speaker(head):
    """(name, club, role) of a heading; None for the chair."""
    if "przewodnicząc" in head.lower():
        return None
    # 'Poseł Marek Suski (PiS) – spoza składu Komisji': a deputy who is not on the
    # committee; the note is not part of the name (20 December 2026, 115 unmatched)
    head = _OUTSIDE.sub("", head).strip()
    # 'Poseł do Parlamentu Europejskiego Marek Jurek', 'Poseł do PE ...': a member of the
    # European Parliament, not of the Sejm (20 December 2026)
    m = _MEP.match(head)
    if m:
        return m.group(1).strip(), (m.group(2) or "").strip() or None, MEP
    m = _DEPUTY.match(head)
    if m:
        return m.group(1).strip(), (m.group(2) or "").strip() or None, "member"
    return head, None, head


def committees(run):
    term = term_of(run)
    names, short = {}, {}
    for mid, (name, _club) in members(run.conn, term).items():
        names.setdefault(" ".join((name or "").split()).casefold(), []).append(mid)
        short.setdefault(first_last(name), []).append(mid)
    clubs = DayClubs(run.conn)
    try:
        sittings = committee_sittings(run)
    except (FetchError, ValueError) as exc:
        run.gap("committees list (term {0}) unreadable: {1}".format(term, str(exc)[:100]))
        return
    run.log("  [komisje] {0} committee sitting(s) since {1}".format(len(sittings), run.since))
    old = (datetime.date.fromisoformat(run.today)
           - datetime.timedelta(days=COMMITTEE_PUBLISHED_DAYS)).isoformat()
    fetched = 0
    for code, cname, num, date, agenda in sittings:
        doc_id = "komisja/{0}/{1}/{2}".format(term, code, num)
        if cs.read_state(run.conn, CC, doc_id)[1] == "read":
            continue
        if run.out_of_time("committee sittings", fetched):
            return
        url = "{0}/term{1}/committees/{2}/sittings/{3}/html".format(API, term, code, num)
        try:
            page = run.client.get_text(url, FEED, "committee-t{0}-{1}-{2}".format(term, code, num),
                                       timeout=COMMITTEE_TIMEOUT)
        except FetchError as exc:
            if cs.not_found(exc):
                if date < old:
                    run.read(doc_id, "committee", date, None, 0, 0, 0)
                continue
            run.gap("committee sitting {0} unreadable: {1}".format(doc_id, str(exc)[:80]))
            continue
        fetched += 1
        parts = committee_parts(page)
        if not parts:
            if date < old:
                run.read(doc_id, "committee", date, None, 0, 0, 0)
            continue
        debate = "{0}, posiedzenie nr {1}{2}".format(cname, num, (": " + agenda) if agenda else "")[:400]
        title = cs.classify_title(run.taxes, debate)
        matched = chars = 0
        for i, (head, text) in enumerate(parts, 1):
            who = committee_speaker(head)
            if not who or not text:
                continue
            chars += len(text)
            m = cs.classify_speech(run.taxes, text, title)
            if not m:
                continue
            matched += 1
            name, club, role = who
            ids = (names.get(" ".join(name.split()).casefold()) or short.get(first_last(name), [])
                   if role == "member" else [])
            key = "{0}/{1}".format(term, ids[0]) if len(ids) == 1 else None
            run.speech({"speech_id": "{0}#{1}".format(doc_id, i), "doc_id": doc_id, "date": date,
                        "chamber": None, "debate_id": cs.short_id(doc_id), "debate": debate,
                        "speaker": name, "party": (clubs.of(key, date) if key else None) or club,
                        "role": role, "person_id": key, "text": text, "url": url,
                        "title_areas": title.areas}, m)
        run.read(doc_id, "committee", date, None, len(parts), matched, chars)
        run.log("  [komisja] {0} {1}: {2} contribution(s), {3} on our ground".format(
            doc_id, date, len(parts), matched))

def committee_rematch(run):
    """Join the committee contributions stored without a deputy (20 December 2026):
    headings read before the 'spoza składu Komisji' note was cut (PR 1841) kept the
    note in the name, and names the roll prints with a middle name went unmatched
    (PR 1844). No request is made; each term is one transaction, committed."""
    clubs = DayClubs(run.conn)
    fixed = seen = 0
    for term in sorted({int(r[0]) for r in run.conn.execute(
            "SELECT DISTINCT substr(doc_id, 9, instr(substr(doc_id, 9), '/') - 1) FROM pl_speeches "
            "WHERE doc_id LIKE 'komisja/%' AND person_id IS NULL AND role='member'") if str(r[0]).isdigit()}):
        names, short = {}, {}
        for mid, (name, _club) in members(run.conn, term).items():
            names.setdefault(" ".join((name or "").split()).casefold(), []).append(mid)
            short.setdefault(first_last(name), []).append(mid)
        rows = run.conn.execute(
            "SELECT speech_id, date, speaker, party FROM pl_speeches WHERE doc_id LIKE ? "
            "AND person_id IS NULL AND role='member'", ("komisja/{0}/%".format(term),)).fetchall()
        for speech_id, date, speaker, party in rows:
            seen += 1
            who = committee_speaker("Poseł " + (speaker or ""))
            if not who:
                continue
            name, club, role = who
            ids = (names.get(" ".join(name.split()).casefold()) or short.get(first_last(name), [])
                   if role == "member" else [])
            key = "{0}/{1}".format(term, ids[0]) if len(ids) == 1 else None
            if not key and (name, club or party, role) == (speaker, party, "member"):
                continue
            run.conn.execute("UPDATE pl_speeches SET speaker=?, person_id=?, party=?, role=? WHERE speech_id=?",
                             (name, key, (clubs.of(key, date) if key else None) or club or party, role, speech_id))
            fixed += bool(key)
        run.conn.commit()
    run.log("  [komisje] rematch: {0} contribution(s) without a deputy, {1} now joined".format(seen, fixed))


if __name__ == "__main__":
    sys.exit(cs.main(CC, {"questions": questions, "speeches": speeches,
                                  "committees": committees, "committee-rematch": committee_rematch}, doc=__doc__))
