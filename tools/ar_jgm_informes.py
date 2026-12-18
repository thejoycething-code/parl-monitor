#!/usr/bin/env python3
"""Argentina: the Jefe de Gabinete's written answers to Congress, from the
Cámara de Diputados' own copies of the Informes de Gestión (13 November 2026).

    python3 tools/ar_jgm_informes.py                    # the weekly step (Mac Mini only)
    python3 tools/ar_jgm_informes.py --probe-only       # list and read, never store
    python3 tools/ar_jgm_informes.py --db /tmp/ar.db --raw-dir /tmp/raw --state /tmp/jgm.json

WHY. Under articles 71 and 101 of the Constitution the Jefe de Gabinete
reports to each chamber in turn, and each report (an "Informe", numbered
across both chambers: N° 140 in 2024, N° 145 in 2025) answers in writing
the questions the blocs sent in beforehand, often well over a thousand. It
is Argentina's nearest thing to written questions, and the monitor had none
of it: argentina.gob.ar publishes the PDFs, but its robots.txt disallows
every PDF (Disallow: /*.pdf$), and the Senate's statistics page lists the
informes only to N° 125 (2020). On 13 November 2026 Chris asked for a
permission email to the Jefatura (drafted; no public address found) AND for
this reader.

THE SOURCE. The Cámara's Dirección de Información Parlamentaria keeps every
informe: an index at INDEX (found through a search engine, never fetched by a
Claude session) and the PDFs on www3.hcdn.gob.ar (e.g. .../dip/informes/
informe_142.pdf; older ones informe-32.pdf). These are hcdn hosts, so under
AR4 only the scheduled monitor on the Mac Mini reads them, never a Claude
session and never GitHub's runner (this step exits at once there).

BUILT BLIND. Nothing here was measured on a real informe. The question
layout is the one the informes are known to use from public copies and
analyses (CIPPEC, Universidad Austral): questions grouped under the asking
bloc ("BLOQUE ..."), each "PREGUNTA N° n" followed by its text and then
"RESPUESTA" and the Executive's answer. Every run records what it saw in
STATE (links found, informes read, questions parsed, on our ground), and the
PDF stays in the raw archive, so the parser can be fitted to the first real
informe. An informe that parses to no question is a gap, never a silent
empty read, and is not marked read (the next run tries again with the next
reader version).

WHAT ONE RUN DOES. robots.txt of each host first (src/robots_guard; a 5xx
or no answer is a refusal), our honest UA, no retries, a 10 s floor. The
index page, then at most MAX_PER_RUN informe PDFs not yet read by this
reader version, newest first, back to MIN_NUMBER (informe 77, 2010: the
history goal). Any refusal, timeout or bot page is a gap row (feed
'ar-jgm-informes') and the step stops for the run.

WHAT IT STORES. Only questions on our ground (src/chamber_store
classify_question on the question's own words): one ar_questions row each,
question_id 'JGM-<informe>-<n>', kind 'jgm-informe', the bloc as asker and
party, addressee 'Jefatura de Gabinete de Ministros', answered = the
informe's date when a RESPUESTA is printed; and the answer in pq_answers
(src/pq_answers.process: the key line, answer-only terms), exactly as the
Senate's pedidos de informes are answered. src/pq_answers_ar.py leaves these
rows alone (they have no Senate expediente page).
"""

from __future__ import annotations

import argparse
import datetime
import io
import json
import os
import re
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import ar_store, chamber_store as cs, db, drain, pq_answers  # noqa: E402
from src.http import FetchError, HttpClient, RobotsRefused  # noqa: E402
from src.robots_guard import guard  # noqa: E402

import ar_hcdn_actas as hca  # noqa: E402  (link, date and refusal helpers)

CC = "ar"
FEED = "ar-jgm-informes"
KIND = "jgm-informe"
READER = "jgm-6"                     # bump when the parser changes: informes are read again
# earlier readers whose reads still stand, but for the informes listed (read again)
# jgm-6 (18 Dec): the dashed layout ('25- ...'); only N° 83 is read again
STILL_GOOD = {"jgm-5": {83}}
KIND_REPLACED = "jgm-informe-replaced"
INDEX = "https://www.hcdn.gob.ar/secparl/dgral_info_parlamentaria/informes/index.html"
HOSTS = ("www.hcdn.gob.ar", "www2.hcdn.gob.ar", "www3.hcdn.gob.ar", "www4.hcdn.gob.ar")
# 15 December 2026: the Jefatura's own list. Its page (argentina.gob.ar/jefatura/
# asuntos-estrategicos/relaciones-parlamentarias-e-institucionales/informes-al-congreso)
# draws its table from this public sheet: year, chamber, number, note, PDF link on
# www.argentina.gob.ar, every informe from N° 1 to the newest (146 in 2026). Not an
# hcdn host, so it answers wherever the Chamber's sites do not; its robots.txt
# PDF rule is set aside under the project's 7 December 2026 robots decision.
JEFATURA_LIST = ("https://docs.google.com/spreadsheets/d/1mIdBUktztBamiB12FRcX7LbmubRo0QtYGlLUuc_gaRA"
                 "/gviz/tq?tqx=out:csv&sheet=Hoja%201")
JEFATURA_HOSTS = ("www.argentina.gob.ar", "argentina.gob.ar")
STATE = os.path.join(ROOT, "data", "ar-jgm-informes.json")
MAX_PER_RUN = 2
MISSING = object()                   # fetch(): the file is not there (404); skip it
MIN_NUMBER = 77                      # 2010, the history goal
THROTTLE_S = 10.0
TIMEOUT_S = 120                      # an informe runs to hundreds of pages
BUDGET_S = 600.0
GAPS_EXIT = 3
ADDRESSEE = "Jefatura de Gabinete de Ministros"

_NUM_IN_URL = re.compile(r"(?i)informe[\s_\-]*(?:n[°º.o]*\s*)?(\d{2,3})(?!\d)")
_NUM_IN_LABEL = re.compile(r"(?i)\binforme\s*(?:n[°º.o]*\s*)?(\d{2,3})\b|^\s*(?:n[°º.o]*\s*)?(\d{2,3})\s*$")
_PREGUNTA = re.compile(r"(?im)^[ \t]*PREGUNTA[ \t]+(?:N[°º.o]*[ \t]*)?(\d{1,4})\b[ \t.:-]*")
_RESPUESTA = re.compile(r"(?im)^[ \t]*RESPUESTA\b[ \t.:-]*")
_BLOQUE = re.compile(r"(?im)^[ \t]*BLOQUE[ \t]+([^\n]{2,120})$")
_MULTI = re.compile(r"\n{3,}")
# Informes before about 2016 number the questions plainly ('5. ¿Está en la agenda...')
# and print 'RESPUESTA: MINISTERIO DE ...' under each.
_NUMBERED = re.compile(r"(?m)^[ \t]*(\d{1,4})[ \t]*[.)][ \t]+(?=\S)")
# N° 83 (2014) numbers them '25- Acompañe cuadro...', restarting per senator.
_DASHED = re.compile(r"(?m)^[ \t]*(\d{1,4})[ \t]*[-\u2013][ \t]+(?=\S)")
_ANY_DATE = re.compile(r"\b(\d{1,2})\s+de\s+([a-z]+)\s+(?:de|del)\s+(\d{4})\b|\b(\d{1,2})/(\d{1,2})/(\d{4})\b")


# --- the index ---------------------------------------------------------------------

def informe_links(page, base=INDEX):
    """{number: pdf url} for every informe PDF the index links (the first link
    for a number wins; a second volume is not read)."""
    out = {}
    for url, label in hca._links(page, base):
        if urllib.parse.urlsplit(url).hostname not in HOSTS:
            continue
        if not urllib.parse.urlsplit(url).path.lower().endswith(".pdf"):
            continue
        m = _NUM_IN_URL.search(urllib.parse.unquote(urllib.parse.urlsplit(url).path))
        n = m and m.group(1)
        if not n:
            lm = _NUM_IN_LABEL.search(label or "")
            n = lm and (lm.group(1) or lm.group(2))
        if n and int(n) not in out:
            out[int(n)] = url
    return out


def jefatura_links(text):
    """({number: [pdf url, ...]}, {number: year}) from the Jefatura's sheet (CSV).
    An informe in parts ('Parte n°1', 'Parte n°2') keeps every part, in order."""
    import csv
    links, years = {}, {}
    rows = list(csv.reader(io.StringIO(text or "")))
    for row in rows[1:]:
        if len(row) < 5:
            continue
        year, num, url = row[0].strip(), row[2].strip(), row[4].strip()
        if not num.isdigit() or not url.lower().startswith("http"):
            continue
        if urllib.parse.urlsplit(url).hostname not in JEFATURA_HOSTS:
            continue
        links.setdefault(int(num), [])
        if url not in links[int(num)]:
            links[int(num)].append(url)
        if year.isdigit():
            years[int(num)] = int(year)
    return links, sane_years(years)


def sane_years(years):
    """Drop a year the sheet gets wrong: informes are numbered in time order,
    so a year later than the next informe's or earlier than the previous
    one's (N° 84 listed as 2017 between 2014s) is not trusted."""
    out = dict(years)
    nums = sorted(years)
    for i, n in enumerate(nums):
        prev = years[nums[i - 1]] if i else None
        nxt = years[nums[i + 1]] if i + 1 < len(nums) else None
        if (prev is not None and years[n] < prev) or (nxt is not None and years[n] > nxt):
            if prev is not None and nxt is not None and prev <= nxt:
                out[n] = None
    return {k: v for k, v in out.items() if v}


def due(links, done, max_n=MAX_PER_RUN, min_number=MIN_NUMBER):
    """The informe numbers to read this run: not read by this reader, newest first."""
    todo = sorted((n for n in links if n >= min_number and str(n) not in done), reverse=True)
    return todo[:max_n]


# --- one informe ----------------------------------------------------------------------

def pdf_text(data):
    import logging
    import pypdf
    logging.getLogger("pypdf").setLevel(logging.CRITICAL)
    reader = pypdf.PdfReader(io.BytesIO(data))
    out = []
    for page in reader.pages:
        try:
            out.append(page.extract_text() or "")
        except Exception:  # noqa: BLE001 - one broken font (no /DescendantFonts) loses a page, not the informe
            out.append("")
    return "\n".join(out)


def _clean(text):
    return _MULTI.sub("\n\n", (text or "").strip())


def questions_in(text):
    """[{n, bloc, question, answer}] in print order. The bloc is the last
    'BLOQUE ...' heading above the question; the answer is what follows the
    question's first RESPUESTA (None when no RESPUESTA is printed)."""
    marks = list(_PREGUNTA.finditer(text or ""))
    blocs = [(m.start(), " ".join(m.group(1).split()).strip(" .:-")) for m in _BLOQUE.finditer(text or "")]
    out = []
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        body = text[m.end():end]
        # a bloc heading inside this body belongs to the next question
        nxt = [b for b in blocs if m.end() <= b[0] < end]
        if nxt:
            body = text[m.end():nxt[0][0]]
        bloc = None
        for pos, name in blocs:
            if pos < m.start():
                bloc = name
        r = _RESPUESTA.search(body)
        q = _clean(body[:r.start()] if r else body)
        a = _clean(body[r.end():]) if r else None
        if q:
            out.append({"n": int(m.group(1)), "bloc": bloc, "question": q, "answer": a or None})
    return out


def questions_numbered(text):
    """The longest numbered run: an informe whose index lists the topics
    '1. POLITICA LABORAL ...' before the body numbers them again from 1
    (N° 82-87) is read from the body's own '1.'."""
    t = text or ""
    starts = [m.start() for m in _NUMBERED.finditer(t) if m.group(1) == "1"][:25]
    best = _numbered_from(t, 0)
    for at in starts:
        got = _numbered_from(t, at)
        if len(got) > len(best):
            best = got
    return best


SKIP = 12          # numbers a grouped answer may skip (N° 84: 86 then 97)


def _numbered_from(text, start):
    """questions_in for the older layout: '<n>. question' then 'RESPUESTA:'.
    A number counts only as the next question (n = last + 1, or a short skip)
    with a RESPUESTA before the next one, so lists inside answers are not
    taken for questions."""
    t = text or ""
    cands = [m for m in _NUMBERED.finditer(t) if m.start() >= start]
    out, last, i = [], 0, 0
    while i < len(cands):
        m = cands[i]
        n = int(m.group(1))
        if not (last < n <= last + SKIP):
            i += 1
            continue
        j = i + 1
        while j < len(cands) and not (n < int(cands[j].group(1)) <= n + SKIP):
            j += 1
        end = cands[j].start() if j < len(cands) else len(t)
        body = t[m.end():end]
        r = _RESPUESTA.search(body) or re.search(r"(?m)^[ \t]*RESPUESTA", body)
        if r is None and n > last + 3:
            i += 1
            continue
        if r is None and len(body.strip()) < 150:
            i += 1
            continue
        if r is None:
            # unanswered (N° 82: 'answered with question 5'): taken only in
            # strict sequence, n = last + 1 and the next one n + 1
            if not (n == last + 1 and j < len(cands) and int(cands[j].group(1)) == n + 1
                    and last > 0 or n == 1 and j < len(cands) and int(cands[j].group(1)) == 2):
                i += 1
                continue
        q = _clean(body[:r.start()] if r else body)
        a = _clean(body[r.end():]) if r else None
        if q:
            out.append({"n": n, "bloc": None, "question": q, "answer": a or None})
            last = n
        i = j
    return out


_HEADING = re.compile(r"^[^\n]{2,140}$")


def answers_only(text):
    """The 2018-19 layout (N° 109-124): a topic heading, 'PREGUNTA N° 467',
    then the ANSWER, with no RESPUESTA and the question not printed. The
    heading line(s) above each mark stand in for the question; the body is
    the answer, less the next question's heading at its foot."""
    t = text or ""
    marks = list(_PREGUNTA.finditer(t))
    heads = []
    for m in marks:
        before = t[:m.start()].rstrip().split("\n")
        lines = []
        for line in reversed(before[-4:]):
            line = line.strip()
            if not line:
                if lines:
                    break
                continue
            if not _HEADING.match(line) or line.endswith((".", ",", ";")) and len(line) > 60:
                break
            lines.insert(0, line)
            if len(lines) == 2:
                break
        heads.append(lines)
    out = []
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(t)
        body = t[m.end():end].rstrip()
        nxt = heads[i + 1] if i + 1 < len(marks) else []
        for line in reversed(nxt):
            k = body.rfind(line)
            if k >= 0 and not body[k + len(line):].strip():
                body = body[:k].rstrip()
        q = " ".join(heads[i]).strip()
        a = _clean(body)
        if a:
            out.append({"n": int(m.group(1)), "bloc": None,
                        "question": "{0}: {1}".format(q, a) if q else a,
                        "answer": a})
    return out


_NMARK = re.compile(r"(?m)^[ \t]*N[°º][ \t]*(\d{1,4})[ \t]*$")
_BLOC_LINE = re.compile(r"(?im)^[ \t]*(?:Inter)?bloque[ \t]+([^\n.]{2,100}?)[ \t]*$")


def questions_nmark(text):
    """The N° 93 layout (2016): a line 'N°3', then 'Bloque X', the ministry,
    the question, 'RESPUESTA' and the answer."""
    t = text or ""
    marks = list(_NMARK.finditer(t))
    out = []
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(t)
        body = t[m.end():end]
        r = _RESPUESTA.search(body)
        if r is None:
            continue
        head = body[:r.start()]
        b = _BLOC_LINE.search(head[:300])
        bloc = " ".join(b.group(1).split()) if b else None
        if b:
            head = head[b.end():]
        q = _clean(head)
        a = _clean(body[r.end():])
        if q:
            out.append({"n": int(m.group(1)), "bloc": bloc, "question": q, "answer": a or None})
    return out


LONG_Q = 2000      # a longer dashed question has swallowed the answer before it


def questions_anchored(text, numbered=_NUMBERED):
    """questions_numbered for an informe not printed in number order (N° 84:
    questions 59-77 answered 2,000 pages later): each RESPUESTA is the
    answer to the numbered question just before it. Between two RESPUESTAs
    the question is the numbered line closest above the last one taken
    (the answer before it may hold its own '1.' lists), else the highest."""
    t = text or ""
    resp = list(_RESPUESTA.finditer(t))
    cands = list(numbered.finditer(t))
    out, prev_end, last, ci = [], 0, 0, 0
    for k, r in enumerate(resp):
        inside = []
        while ci < len(cands) and cands[ci].start() < r.start():
            if cands[ci].start() >= prev_end:
                inside.append(cands[ci])
            ci += 1
        nxt = resp[k + 1].start() if k + 1 < len(resp) else len(t)
        if inside:
            up = [m for m in inside if int(m.group(1)) > last]
            m = min(up, key=lambda x: int(x.group(1))) if up else max(inside, key=lambda x: int(x.group(1)))
            q = _clean(t[m.end():r.start()])
            if numbered is _DASHED and len(q) > LONG_Q:
                # the question's own number was not printed: the window holds
                # the answer before it too; keep the tail, from a sentence start
                tail = q[-LONG_Q:]
                cut = max(tail.find(". ") + 2, 0)
                q = tail[cut:] if 0 < cut < len(tail) // 2 else tail
            # the answer runs to the next question's number, not the next RESPUESTA
            stop = nxt
            later = [c for c in cands[ci:] if c.start() < nxt]
            if later:
                stop = later[-1].start() if len(later) == 1 else later[0].start()
            a = _clean(t[r.end():stop])
            if q:
                out.append({"n": int(m.group(1)), "bloc": None, "question": q, "answer": a or None})
                last = int(m.group(1))
        prev_end = r.end()
    return out


def parse_questions(text):
    """The informe's questions in whichever layout it uses."""
    marked = questions_nmark(text)
    if len(marked) >= 20:
        return marked
    items = questions_in(text)
    if len(items) >= 20 and sum(1 for i in items if i["answer"]) < len(items) / 10:
        return answers_only(text)
    if len(items) >= 20:
        return items
    old = questions_numbered(text)
    anchored = questions_anchored(text)
    if len(anchored) > 1.3 * len(old):
        old = anchored
    dashed = questions_anchored(text, _DASHED)
    if len(dashed) > 1.3 * max(len(old), len(items)):
        old = dashed
    if len(old) <= len(items):
        return items
    ranges = bloc_ranges(text)
    for it in old:
        for a, b, name in ranges:
            if a <= it["n"] <= b:
                it["bloc"] = name
                break
    return old


def latest_date_in_year(text, year, before=None):
    """A stand-in for the informe's date when its cover prints none: the
    answers are dated up to the report, so the 90th-percentile date of `year`
    printed in it (a few later deadlines are mentioned too). None when no date
    of that year is printed."""
    if not year:
        return None
    seen = []
    for m in _ANY_DATE.finditer(hca._fold(text or "")):
        try:
            if m.group(1):
                mo = hca.MONTHS.get(m.group(2))
                if not mo:
                    continue
                d = datetime.date(int(m.group(3)), mo, int(m.group(1)))
            else:
                d = datetime.date(int(m.group(6)), int(m.group(5)), int(m.group(4)))
        except ValueError:
            continue
        if d.year == year and (before is None or d.isoformat() <= before):
            seen.append(d)
    if not seen:
        return None
    seen.sort()
    return seen[int(0.9 * (len(seen) - 1))].isoformat()


_COVER_MONTH = re.compile(r"\b(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|setiembre|octubre|"
                          r"noviembre|diciembre)\s+(?:de\s+|del\s+)?(\d{4})\b")


def cover_month(text):
    """'SEPTIEMBRE DE 2010' on the cover (first 3000 characters) as 2010-09-01."""
    m = _COVER_MONTH.search(hca._fold((text or "")[:3000]))
    if not m:
        return None
    mo = hca.MONTHS.get(m.group(1)) or (9 if m.group(1) == "setiembre" else None)
    return "{0}-{1:02d}-01".format(m.group(2), mo) if mo else None


def _day_before_cover(text):
    """True when a full day date is printed before the cover's month line."""
    head = hca._fold((text or "")[:3000])
    c = _COVER_MONTH.search(head)
    d = re.search(r"\b\d{1,2}\s+de\s+[a-z]+\s+(?:de|del)\s+\d{4}\b|\b\d{1,2}/\d{1,2}/\d{4}\b", head)
    return bool(c and d and d.start() < c.start())


_RANGE = re.compile(r"(?im)^[ \t]*Preguntas?[ \t]+(\d{1,4})(?:[ \t]+a[ \t]+(\d{1,4}))?[ \t]*$")


def bloc_ranges(text):
    """[(first, last, bloc)] from an older informe's index: a bloc name on the
    line above 'Preguntas 1 a 21' (or 'Pregunta 453')."""
    head = (text or "")[:12000]
    lines = head.splitlines()
    out = []
    for i, ln in enumerate(lines):
        m = _RANGE.match(ln)
        if not m:
            continue
        j = i - 1
        while j >= 0 and not lines[j].strip():
            j -= 1
        if j < 0:
            continue
        name = " ".join(lines[j].split()).strip(" .:-")
        name = re.sub(r"(?i)^bloque\s+", "", name)
        a = int(m.group(1))
        out.append((a, int(m.group(2) or a), name))
    return out


def pdf_made(data):
    """The PDF's CreationDate as ISO, or None: the Jefatura makes the file
    days before the informe is presented (N° 135: 28 March 2023)."""
    try:
        import logging
        import pypdf
        logging.getLogger("pypdf").setLevel(logging.CRITICAL)
        meta = pypdf.PdfReader(io.BytesIO(data)).metadata or {}
        m = re.match(r"D:(\d{4})(\d{2})(\d{2})", str(meta.get("/CreationDate") or ""))
        if m:
            return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3))).isoformat()
    except Exception:  # noqa: BLE001 - no metadata is no date
        return None
    return None


def informe_date(text, fallback, year=None, before=None, made=None):
    """The first date printed on the first pages when it is of the informe's
    year (or no year is known); else the cover's month ('SEPTIEMBRE DE 2010');
    else a late date of that year in the text (latest_date_in_year);
    else 1 January of the year; else `fallback`."""
    first = hca.iso_date((text or "")[:4000])
    cover = cover_month(text)
    if cover and (not year or cover.startswith(str(year))):
        # the cover's month wins over a day date printed after it (an answer's)
        if not first or first[:7] != cover[:7] and not _day_before_cover(text):
            return cover
    if made and year and made.startswith(str(year)) and (not before or made <= before):
        # the file's own date when it is of the informe's year (files remade
        # in 2016 for older informes are not)
        return made
    if first and (not year or first.startswith(str(year))):
        return first
    if cover and (not year or cover.startswith(str(year))):
        return cover
    if year:
        return latest_date_in_year(text, year, before) or "{0}-01-01".format(year)
    return first or fallback


class JgmReader(pq_answers.Reader):
    """The pq_answers side: the answer is already in hand (process(), as Ireland)."""
    cc = "ar"
    version = READER
    table, key_col = "ar_questions", "question_id"
    language = "es"

    def candidates(self, conn):
        return []

    def fetch(self, row):
        return pq_answers.unreadable("read with its informe (tools/ar_jgm_informes.py)")


def store(conn, number, url, date, items, taxes, today, log=print):
    """Store the questions on our ground; returns how many."""
    reader = JgmReader()
    _, wl, mask = reader.taxonomy()
    kept, keys = 0, set()
    for it in items:
        m = cs.classify_question(taxes, it["question"])
        if not m:
            continue
        kept += 1
        key = "JGM-{0}-{1}".format(number, it["n"])
        keys.add(key)
        first = " ".join(it["question"].split())
        title = "Informe JGM N° {0}, pregunta {1}: {2}".format(number, it["n"], first)[:600]
        rec = {"question_id": key, "kind": KIND, "date": date, "title": title,
               "text": it["question"], "asker": it["bloc"], "party": it["bloc"],
               "addressee": ADDRESSEE, "answered": date if it["answer"] else None, "url": url}
        cs.store_question(conn, CC, rec, m, today)
        a = pq_answers.Answer("answered" if it["answer"] else "unanswered",
                              question_text=it["question"], answer_text=it["answer"],
                              answered=date if it["answer"] else None, ministry=ADDRESSEE,
                              asker=it["bloc"], url=url, refs=[key], language="es")
        row = {"key": key, "date": date, "title": title, "text": it["question"],
               "asker": it["bloc"], "addressee": ADDRESSEE, "url": url,
               "areas": cs.dumps(m.areas)}
        pq_answers.process(conn, reader, row, a, taxes, wl, mask, today=today)
    retire(conn, number, keys, log)
    conn.commit()
    return kept


def retire(conn, number, keys, log=print):
    """Rows an earlier read of informe `number` stored that this read does not
    keep (a misread layout, 15 December 2026) are marked replaced, never
    deleted: kind 'jgm-informe-replaced' and no areas, so editions and
    profiles skip them. Returns how many."""
    rows = [r[0] for r in conn.execute(
        "SELECT question_id FROM ar_questions WHERE question_id LIKE ? AND kind = ?",
        ("JGM-{0}-%".format(number), KIND)).fetchall()]
    old = [k for k in rows if k not in keys]
    for k in old:
        conn.execute("UPDATE ar_questions SET kind=?, areas='[]', matched_terms='[]' WHERE question_id=?",
                     (KIND_REPLACED, k))
        try:
            conn.execute("UPDATE pq_answers SET areas='[]', answer_areas='[]', reader_version=? "
                         "WHERE cc='ar' AND question_key=?", (READER + "-replaced", k))
        except Exception:  # noqa: BLE001 - no pq_answers table
            pass
    if old:
        log("  informe N° {0}: {1} earlier row(s) marked replaced".format(number, len(old)))
    return len(old)


# --- the run ------------------------------------------------------------------------

class Run:
    def __init__(self, conn, client, today, state=None, log=print, budget=None, store_rows=True,
                 max_per_run=MAX_PER_RUN, no_hcdn=False):
        self.conn, self.client, self.today = conn, client, today
        self.no_hcdn = no_hcdn
        self.state = state or {}
        self.log, self.budget, self.store_rows = log, budget, store_rows
        self.max_per_run = max_per_run
        self.gaps = []
        self.r = {"date": today, "reader": READER, "index_url": INDEX, "index_status": None,
                  "links": 0, "newest": None, "read": [], "gaps": [], "requests": 0}

    def gap(self, detail):
        self.gaps.append(detail)
        self.r["gaps"].append(detail)
        self.log("  [gap] {0}: {1}".format(FEED, detail))
        if self.conn is not None:
            self.conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                              (self.today, FEED, detail))
            self.conn.commit()

    def fetch(self, url, slug, what):
        if self.budget is not None and self.budget.exhausted():
            self.gap("{0} not asked: the step's time budget ran out".format(what))
            return None
        if not self.client.allowed(url):
            self.gap("{0}: robots.txt refuses {1}; the step stops for this run".format(what, url))
            return None
        self.r["requests"] += 1
        try:
            data = self.client.get_bytes(url, FEED, slug, timeout=TIMEOUT_S)
        except RobotsRefused as exc:
            self.gap("{0} refused by robots.txt ({1}); the step stops for this run".format(
                what, str(getattr(exc, "reason", exc))[:160]))
            return None
        except FetchError as exc:
            if hca._why(exc) in ("HTTP 404", "HTTP 410"):
                self.gap("{0} not at {1} ({2}); skipped, the run goes on".format(
                    what, url, hca._why(exc)))
                return MISSING
            self.gap("{0} not read ({1}); the step stops for this run, never retried".format(
                what, hca._why(exc)))
            return None
        if hca.sniff(data) == "html" and hca.is_bot_page(data[:8000].decode("utf-8", "replace")):
            self.gap("{0}: a bot-check page was served; the step stops for this run".format(what))
            return None
        return data

    def jefatura(self):
        """The Jefatura's own list, or ({}, {}) when it cannot be read."""
        if self.budget is not None and self.budget.exhausted():
            return {}, {}
        self.r["requests"] += 1
        try:
            text = self.client.get_text(JEFATURA_LIST, FEED, "jgm-jefatura-list")
        except FetchError as exc:
            self.log("  {0}: the Jefatura's list not read ({1}); the Chamber's index instead".format(
                FEED, hca._why(exc)))
            return {}, {}
        links, years = jefatura_links(text)
        if links:
            self.r["index_url"] = JEFATURA_LIST
            self.r["index_status"] = "read"
        return links, years

    def run(self):
        done = dict(self.state.get("read") or {})
        done = {k: v for k, v in done.items() if current(k, v)}
        done.update(read_marks(self.conn))
        links, years = self.jefatura()
        if not links and self.no_hcdn:
            self.gap("the Jefatura's list gave no informe and www.hcdn.gob.ar is held; nothing read this run")
            return self.r
        if not links:
            page = self.fetch(INDEX, "jgm-index", "the informes index")
            if page is None:
                return self.r
            page = page.decode("utf-8", "replace")
            self.r["index_status"] = "read"
            links = {n: [u] for n, u in informe_links(page).items()}
        self.r["links"] = len(links)
        self.r["newest"] = max(links) if links else None
        self.log("{0}: the index links {1} informe PDF(s), newest N° {2}".format(
            FEED, len(links), self.r["newest"]))
        if not links:
            self.gap("the informes index links no informe PDF ({0}); the page is in the raw "
                     "archive for the parser to be fitted".format(INDEX))
            return self.r
        taxes = cs.load_taxonomies(CC)
        stop = False
        for n in due(links, done, self.max_per_run):
            url = links[n][0]
            texts, size = [], 0
            made = None
            for k, part in enumerate(links[n]):
                slug = "jgm-informe-{0}".format(n) + ("-part{0}".format(k + 1) if k else "")
                data = self.fetch(part, slug, "informe N° {0}".format(n))
                if data is None:
                    stop = True
                    break
                if data is MISSING:
                    texts = None
                    break
                if hca.sniff(data) != "pdf":
                    self.gap("informe N° {0} is not a PDF ({1})".format(n, part))
                    texts = None
                    break
                if not k:
                    made = pdf_made(data)
                try:
                    texts.append(pdf_text(data))
                except Exception as exc:                # noqa: BLE001 - a bad PDF is a gap
                    self.gap("informe N° {0}: no text ({1})".format(n, type(exc).__name__))
                    texts = None
                    break
                size += len(data)
            if stop:
                break
            if texts is None:
                continue
            text = "\n".join(texts)
            items = parse_questions(text)
            later = [v.get("date") for k, v in done.items()
                     if str(k).isdigit() and int(k) > n and (v or {}).get("date")]
            date = informe_date(text, self.today, years.get(n), min(later) if later else None, made)
            rec = {"reader": READER, "url": url, "date": date, "bytes": size,
                   "chars": len(text), "questions": len(items),
                   "answered": sum(1 for i in items if i["answer"]),
                   "blocs": sorted({i["bloc"] for i in items if i["bloc"]})[:20],
                   "sample": " ".join(text[:600].split())}
            if not items:
                self.gap("informe N° {0}: no 'PREGUNTA N°' found in {1} characters; the PDF is in "
                         "the raw archive for the parser to be fitted".format(n, len(text)))
                rec["on_ground"] = 0
                self.r["read"].append(dict(rec, number=n))
                continue
            rec["on_ground"] = store(self.conn, n, url, date, items, taxes, self.today,
                                     self.log) if self.store_rows else None
            done[str(n)] = rec
            mark_read(self.conn, n, rec, self.today)
            self.r["read"].append(dict(rec, number=n))
            self.log("{0}: informe N° {1} ({2}): {3} question(s), {4} answered, {5} on our "
                     "ground".format(FEED, n, date, len(items), rec["answered"], rec["on_ground"]))
        self.state["read"] = done
        return self.r


def read_marks(conn):
    """{number: rec} of the informes this reader version has read, from the
    store (ar_reads 'jgm-informe/<n>'), so a run whose state file is not
    published (the Mini backfill) is remembered."""
    out = {}
    if conn is None:
        return out
    try:
        rows = conn.execute("SELECT read_key, payload FROM ar_reads WHERE read_key LIKE 'jgm-informe/%'").fetchall()
    except Exception:  # noqa: BLE001 - no ar_reads yet
        return out
    for key, payload in rows:
        try:
            rec = json.loads(payload or "{}")
        except ValueError:
            continue
        n = key.rsplit("/", 1)[-1]
        if current(n, rec):
            out[n] = rec
    return out


def current(n, rec):
    """True when informe `n`'s read by `rec` still stands."""
    r = (rec or {}).get("reader")
    if r == READER:
        return True
    # a read that found under 50 questions is read again (N° 93's layout, jgm-3)
    return (r in STILL_GOOD and str(n).isdigit() and int(n) not in STILL_GOOD[r]
            and (rec.get("questions") or 0) >= 50)


def mark_read(conn, n, rec, today):
    if conn is None:
        return
    ar_store.ensure_schema(conn)
    small = {k: rec.get(k) for k in ("reader", "url", "date", "questions", "answered", "on_ground")}
    conn.execute("INSERT INTO ar_reads (read_key, kind, payload, read_on) VALUES (?,?,?,?) "
                 "ON CONFLICT(read_key) DO UPDATE SET payload=excluded.payload, read_on=excluded.read_on",
                 ("jgm-informe/{0}".format(n), KIND, json.dumps(small), today))
    conn.commit()


def save_state(path, state, result):
    out = {"about": "The Jefe de Gabinete's Informes read from the Camara de Diputados' copies by "
                    "the scheduled Argentina weekly on the Mac Mini (tools/ar_jgm_informes.py; "
                    "AR4). Built blind on 13 November 2026.",
           "latest": result, "read": state.get("read") or {},
           "history": ([{k: result.get(k) for k in ("date", "index_status", "links", "newest",
                                                     "requests")}] +
                       list(state.get("history") or []))[:12]}
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1, sort_keys=True)
        fh.write("\n")
    return out


def make_client(raw_dir=None):
    client = guard(HttpClient(raw_dir=raw_dir or os.path.join(ROOT, "data", "raw"), max_retries=0,
                              default_timeout=TIMEOUT_S, throttle=THROTTLE_S), FEED)
    for host in HOSTS + JEFATURA_HOSTS + ("docs.google.com",):
        client.set_host_throttle(host, THROTTLE_S)
    return client


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir")
    ap.add_argument("--state", default=STATE)
    ap.add_argument("--probe-only", action="store_true", help="read and count, never store")
    ap.add_argument("--max", type=int, default=MAX_PER_RUN)
    ap.add_argument("--budget-seconds", type=float, default=BUDGET_S)
    ap.add_argument("--no-hcdn", action="store_true", help="never fall back to the Chamber's index")
    ap.add_argument("--backfill", action="store_true",
                    help="the Mini backfill (jobs/ar-jgm-backfill.sh): --max is not capped")
    args = ap.parse_args(argv)
    # AR4 as changed by Chris on 22 November 2026 ("Yes, change AR4"): on
    # GitHub only as the weekly's half, when www.hcdn.gob.ar does not
    # answer the Mini (jobs/ar-weekly.sh sets AR_HCDN_HALF).
    if os.environ.get("GITHUB_ACTIONS") == "true" and os.environ.get("AR_HCDN_HALF") != "true":
        print("{0}: not run on GitHub (AR4: hcdn hosts are read by the Mac Mini's scheduled "
              "monitor only)".format(FEED))
        return 0
    today = datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    cs.ensure_schema(conn, [CC])
    state = hca.load_state(args.state)
    run = Run(conn, make_client(args.raw_dir), today, state=state,
              budget=drain.Budget(args.budget_seconds), store_rows=not args.probe_only,
              max_per_run=args.max if args.backfill else min(args.max, MAX_PER_RUN), no_hcdn=args.no_hcdn)
    result = run.run()
    save_state(args.state, state, result)
    conn.close()
    return GAPS_EXIT if run.gaps else 0


if __name__ == "__main__":
    sys.exit(main())
