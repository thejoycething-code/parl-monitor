"""Argentina: the Cámara de Diputados' committee agenda, as the scheduled
Mac Mini monitor reads it (29 October 2026: Chris, "Extend ... the Argentina
Diputados agenda").

`https://www.hcdn.gob.ar/comisiones/agenda/` is the committees' weekly agenda
("Agenda Parlamentaria", linked from the HCDN home page as the monitor read it
on 24 October 2026). docs/argentina-scope.md (9 October 2026) noted it "lists
the week's committee meetings (11 on 9 October), each with a page giving the
room, the committee and the subject".

WHO READS IT. Only tools/ar_hcdn_actas.py, the scheduled Argentina monitor on
the Mac Mini (rule AR4: www.hcdn.gob.ar is read by the scheduled monitor, never
by a Claude session nor by GitHub). It asks robots.txt first (src/robots_guard),
keeps its 10 s floor (or the host's Crawl-delay) and never retries; it reads the
agenda page once a run and at most MAX_DETAILS meeting pages not read before,
then writes what it parsed to CACHE (data/ar-hcdn-agenda.json, committed with
data/ by mini_run). This module holds the parsing and the cache only; it fetches
nothing.

HOW IT REACHES country_agenda. jobs/ar-weekly.sh runs the monitor before
tools/country_agenda.py ar. src/agendas/ar.py's fill_from_store adds the cached
Diputados meetings (dated today to the fetch window's end) to the Senate's
points, so the one agenda step classifies and stores both chambers under cc
'ar' (a second writer of cc 'ar' rows would have its rows' last_seen cleared by
the Senate's store, src/agenda.store). A cache older than STALE_DAYS is not
used: meetings get cancelled.

BUILT BLIND. No page of www.hcdn.gob.ar was fetched to write this (AR4). The
parser reads the agenda's text, not its markup: day headings ('Martes 3 de
noviembre', '03/11/2026'), a meeting's committee line ('Comisión de ...',
'Comisiones de ... y de ...', 'Plenario de las comisiones ...'), its time
('11:00 hs', '11 hs') and the lines after it as the subject, table rows or
blocks alike; expedientes ('1234-D-2026', 'S-123/26') become store keys as the
Senate agenda's do. A page that parses to nothing is a gap, and the monitor's
own raw archive keeps the page (data/raw/<date>/ar-hcdn-actas_agenda.json.gz)
for the parser to be fitted on the first real copy.
"""

from __future__ import annotations

import datetime
import hashlib
import html as htmllib
import json
import os
import re
import urllib.parse

from src import agenda

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
AGENDA_URL = "https://www.hcdn.gob.ar/comisiones/agenda/"
CACHE = os.path.join(ROOT, "data", "ar-hcdn-agenda.json")
BODY = "Diputados, committee"
MAX_DETAILS = 12          # meeting pages read per run, newest unread first
STALE_DAYS = 8            # a cache older than this is not shown
KEEP_DAYS = 14            # past meetings kept in the cache
SUBJECT_CAP = 1500
NO_TEMARIO = "(temario no publicado en la agenda)"

MONTHS = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
          "julio": 7, "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10,
          "noviembre": 11, "diciembre": 12}
WEEKDAYS = r"(?:lunes|martes|mi[eé]rcoles|jueves|viernes|s[aá]bado|domingo)"
DATE_LONG = re.compile(r"(?i)\b(?:" + WEEKDAYS + r"\s*,?\s*)?(\d{1,2})\s+de\s+([a-záéíóú]+)"
                       r"(?:\s+(?:de|del)\s+(\d{4}))?")
DATE_NUM = re.compile(r"\b(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?\b")
TIME = re.compile(r"(?i)\b(\d{1,2})(?:[:.](\d{2}))?\s*(?:hs\b|h\b|horas\b)|\b(\d{1,2}):(\d{2})\b")
COMMITTEE = re.compile(r"(?i)\b(comisi[oó]n(?:es)?\s+(?:de|del|bicameral|especial|permanente)|"
                       r"plenario\s+de\s+(?:las\s+)?comisiones|reuni[oó]n\s+(?:conjunta|de\s+(?:la|las)\s+"
                       r"comisi[oó]n))")
NAV = re.compile(r"(?i)^(?:comisiones|agenda(?: parlamentaria| de comisiones)?|comisiones permanentes|"
                 r"comisiones especiales|comisiones bicamerales|ver m[aá]s|volver)$")
LABEL = re.compile(r"(?i)^(?:temario|asunto|tema|orden del d[ií]a|objeto)\s*:\s*")
NOT_SUBJECT = re.compile(r"(?i)^(?:sala\b|anexo\b|lugar\b|edificio\b|piso\b|ver (?:citaci[oó]n|m[aá]s|detalle)|"
                         r"citaci[oó]n\b|descargar|imprimir|compartir|transmisi[oó]n|en vivo|"
                         r"presidente\b|presidenta\b|secretari[oa]\b)")
LINK = re.compile(r"⟦([^⟧]+)⟧")
BOT_MARKERS = ("just a moment", "cf-chl", "challenge-platform", "attention required", "captcha",
               "_incapsula_resource", "request unsuccessful", "are you a robot",
               "the requested url was rejected")


# --- text ----------------------------------------------------------------------------

def _fold(text):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", text or "")
                   if unicodedata.category(c) != "Mn").lower()


def _squash(text):
    return " ".join((text or "").replace("\xa0", " ").split())


def lines_of(page, base=AGENDA_URL):
    """The page's text, a line per block; a table row is one line with its
    cells joined by ' | '; every link's target follows its text as ⟦url⟧."""
    body = page or ""
    m = re.search(r"(?is)<main\b.*?</main>", body)
    if m:
        body = m.group(0)
    body = re.sub(r"(?is)<(script|style|head|nav|header|footer|noscript)\b.*?</\1>", " ", body)

    def link(mm):
        href = re.search(r"""(?i)href\s*=\s*["']([^"']+)["']""", mm.group(1))
        inner = mm.group(2)
        if not href or href.group(1).startswith(("#", "javascript:", "mailto:")):
            return inner
        return "{0} ⟦{1}⟧".format(inner, urllib.parse.urljoin(base, htmllib.unescape(href.group(1))))

    body = re.sub(r"(?is)<a\b([^>]*)>(.*?)</a>", link, body)
    body = re.sub(r"(?i)</t[dh]\s*>", " | ", body)
    body = re.sub(r"(?i)<\s*(br|/p|/div|/li|/h\d|/tr|/dt|/dd|/article|/section)\b[^>]*>", "\n", body)
    body = htmllib.unescape(re.sub(r"<[^>]+>", " ", body))
    out = []
    for ln in body.split("\n"):
        ln = _squash(ln).strip(" |")
        ln = re.sub(r"(?:\s*\|\s*)+", " | ", ln)
        if ln:
            out.append(ln)
    return out


def is_bot_page(text):
    head = _fold((text or "")[:6000])
    return any(m in head for m in BOT_MARKERS)


def _plain(line):
    return _squash(LINK.sub(" ", line))


def _year_for(day, month, today):
    t = datetime.date.fromisoformat(today)
    for y in (t.year, t.year + 1, t.year - 1):
        try:
            d = datetime.date(y, month, day)
        except ValueError:
            continue
        if abs((d - t).days) <= 182:
            return d.isoformat()
    return None


def date_in(line, today):
    """The ISO date a line names, or None."""
    t = _plain(line)
    m = DATE_LONG.search(t)
    if m and _fold(m.group(2)) in MONTHS:
        day, month = int(m.group(1)), MONTHS[_fold(m.group(2))]
        if m.group(3):
            try:
                return datetime.date(int(m.group(3)), month, day).isoformat()
            except ValueError:
                return None
        return _year_for(day, month, today)
    m = DATE_NUM.search(t)
    if m:
        day, month = int(m.group(1)), int(m.group(2))
        if not 1 <= month <= 12:
            return None
        if m.group(3):
            year = int(m.group(3))
            year += 2000 if year < 100 else 0
            try:
                return datetime.date(year, month, day).isoformat()
            except ValueError:
                return None
        return _year_for(day, month, today)
    return None


def time_in(line):
    """'HH:MM' from '11:00 hs', '11 hs', '11.30 h' or a bare '11:00'."""
    for m in TIME.finditer(_plain(line)):
        h = int(m.group(1) or m.group(3))
        mi = int(m.group(2) or m.group(4) or 0)
        if 0 <= h <= 23 and 0 <= mi <= 59:
            return "{0:02d}:{1:02d}".format(h, mi)
    return None


def _committee_text(line):
    """The committee's words in a line ('Comisión de Familia, Niñez y
    Juventudes'), without the date, time and room cells around it."""
    cells = [c.strip() for c in _plain(line).split(" | ")]
    for c in cells:
        m = COMMITTEE.search(c)
        if m:
            text = c[m.start():]
            text = re.split(r"(?i)\s+-\s+(?=sala|anexo|lugar)|\s+(?=sala\s+\d)", text)[0]
            return text.strip(" .-:")
    return None


def _subject_cells(line, committee):
    out = []
    for c in (x.strip() for x in _plain(line).split(" | ")):
        if not c or (committee and committee in c) or NAV.match(c) or NOT_SUBJECT.match(c):
            continue
        if re.fullmatch(r"[\d:.\shs/-]+", c) or (date_in(c, "2026-01-01") and len(c) < 40):
            continue
        out.append(LABEL.sub("", c))
    return out


def _links(lines):
    return [u for ln in lines for u in LINK.findall(ln)]


def meeting_id(date, time, committee):
    h = hashlib.sha1("|".join((date or "", time or "", _fold(committee or ""))).encode("utf-8"))
    return "hcdn/{0}/{1}".format(date, h.hexdigest()[:10])


def parse_listing(page, today, base=AGENDA_URL):
    """The agenda page -> [{id, date, time, committee, subject, room, url,
    doc}]: one per meeting found under a dated heading (or with a date of its
    own). Raises ValueError on a bot-check page."""
    if is_bot_page(page):
        raise ValueError("bot-check page served in place of the agenda")
    lines = lines_of(page, base)
    out, cur_date, meeting, pending_time = [], None, None, None

    def close():
        if meeting is None:
            return
        subj = [s for s in meeting.pop("_subject") if s]
        meeting["subject"] = _squash(" ".join(subj))[:SUBJECT_CAP] or None
        urls = [u for u in _links(meeting.pop("_lines")) if _on_hcdn(u)]
        docs = [u for u in urls if urllib.parse.urlsplit(u).path.lower().endswith(".pdf")]
        pages = [u for u in urls if u not in docs and _is_detail(u)]
        meeting["url"] = pages[0] if pages else None
        meeting["doc"] = docs[0] if docs else None
        meeting["id"] = meeting_id(meeting["date"], meeting["time"], meeting["committee"])
        out.append(meeting)

    for ln in lines:
        plain = _plain(ln)
        if NAV.match(plain):
            continue
        d = date_in(ln, today)
        committee = _committee_text(ln)
        if d and not committee:
            # A day heading ('Martes 3 de noviembre'): a new day, a new meeting next.
            if len(plain) <= 60:
                close()
                meeting, cur_date = None, d
                pending_time = time_in(ln)
                continue
        if committee and len(committee) > 14:
            close()
            date = d or cur_date
            if date is None:
                meeting = None
                continue
            room = next((c.strip() for c in plain.split(" | ")
                         if re.match(r"(?i)^(sala|anexo|lugar|edificio)\b", c.strip())), None)
            meeting = {"date": date, "time": time_in(ln) or pending_time, "committee": committee,
                       "room": room, "_subject": _subject_cells(ln, committee), "_lines": [ln]}
            pending_time = None
            continue
        if meeting is None:
            t = time_in(ln)
            if t and len(plain) <= 20:
                pending_time = t
            continue
        if time_in(ln) and len(plain) <= 20:
            # A time on its own line: this meeting's when it has none yet,
            # else the next meeting's (a 'hora' printed above the committee).
            if meeting["time"] is None:
                meeting["time"] = time_in(ln)
            else:
                pending_time = time_in(ln)
            continue
        meeting["_lines"].append(ln)
        if re.match(r"(?i)^(sala|anexo|lugar|edificio)\b", plain):
            meeting["room"] = meeting["room"] or plain[:120]
            continue
        meeting["_subject"] += _subject_cells(ln, meeting["committee"])
    close()
    seen, uniq = set(), []
    for m in out:
        if m["id"] not in seen:
            seen.add(m["id"])
            uniq.append(m)
    return uniq


def _on_hcdn(url):
    host = urllib.parse.urlsplit(url).netloc.lower()
    return host == "hcdn.gob.ar" or host.endswith(".hcdn.gob.ar")


def _is_detail(url):
    """A meeting's own page: on www.hcdn.gob.ar, under /comisiones/, not the
    agenda itself, not a committee's home page (/comisiones/permanentes/<c>/)."""
    parts = urllib.parse.urlsplit(url)
    if parts.netloc.lower() != "www.hcdn.gob.ar":
        return False
    path = parts.path.lower()
    if not path.startswith("/comisiones/") or path.rstrip("/") == "/comisiones/agenda":
        return False
    if re.fullmatch(r"/comisiones/(?:permanentes|especiales|bicamerales)/[^/]+/?", path):
        return False
    return "agenda" in path or "reunion" in path or bool(parts.query)


def parse_detail(page):
    """A meeting's own page -> {subject, room}: the words after a 'Temario',
    'Asunto' or 'Orden del día' label, else the page's longest lines."""
    if is_bot_page(page):
        raise ValueError("bot-check page served in place of a meeting page")
    lines = [_plain(ln) for ln in lines_of(page)]
    room = next((ln[:120] for ln in lines if re.match(r"(?i)^(sala|lugar)\b", ln)), None)
    subject = []
    for i, ln in enumerate(lines):
        if LABEL.match(ln):
            rest = LABEL.sub("", ln)
            subject = ([rest] if rest else []) + [x for x in lines[i + 1:i + 30]
                                                  if not NOT_SUBJECT.match(x) and not NAV.match(x)]
            break
    if not subject:
        subject = [ln for ln in lines if len(ln) > 60 and not NOT_SUBJECT.match(ln)][:6]
    return {"subject": _squash(" ".join(subject))[:SUBJECT_CAP] or None, "room": room}


# --- the cache ---------------------------------------------------------------------

def load_cache(path=None):
    try:
        with open(path or CACHE, encoding="utf-8") as fh:
            got = json.load(fh)
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError):
        return {}


def save_cache(meetings, today, status, path=None, details=None):
    path = path or CACHE
    keep_from = (datetime.date.fromisoformat(today) - datetime.timedelta(days=KEEP_DAYS)).isoformat()
    kept = sorted((m for m in meetings if (m.get("date") or "") >= keep_from),
                  key=lambda m: (m["date"], m.get("time") or "", m["committee"]))
    urls = {m.get("url") for m in kept if m.get("url")}
    out = {"about": "The Cámara de Diputados' committee agenda (www.hcdn.gob.ar/comisiones/agenda/) "
                    "as the scheduled Argentina monitor on the Mac Mini last read it "
                    "(tools/ar_hcdn_actas.py, src/agendas/ar_hcdn.py; AR4). Read into country_agenda "
                    "by src/agendas/ar.py fill_from_store.",
           "url": AGENDA_URL, "read_on": today, "status": status, "meetings": kept,
           "details": {u: v for u, v in (details or {}).items() if u in urls}}
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1, sort_keys=True)
        fh.write("\n")
    return out


def points(cache, today, days):
    """agenda.point()s for the cached meetings dated today to today+days."""
    from src.agendas import ar
    read_on = cache.get("read_on")
    if not read_on or not 0 <= (datetime.date.fromisoformat(today)
                                - datetime.date.fromisoformat(read_on)).days <= STALE_DAYS:
        return []
    end = (datetime.date.fromisoformat(today) + datetime.timedelta(days=days)).isoformat()
    out = []
    for m in cache.get("meetings") or []:
        if not (today <= (m.get("date") or "") <= end):
            continue
        subject = m.get("subject")
        out.append(agenda.point(
            m["id"], m["date"], m["committee"], BODY, "committee", m.get("time"),
            detail=subject, refs=ar.refs_of(subject or ""), url=m.get("url") or AGENDA_URL,
            # A committee is classified on its subject alone, as the Senate's
            # are on their Temario: its name ('Familia, Niñez y Juventudes')
            # is not its business.
            text=subject or NO_TEMARIO))
    return out
