"""Mexico, Cámara de Diputados: the plenary's orden del día and the committees'
convocatorias from the Gaceta Parlamentaria, in the shared agenda table
(src/agenda.py). Added 23 October 2026 (Chris, 'Try everything here now').

READ ON GITHUB'S RUNNERS ONLY. gaceta.diputados.gob.mx refuses UK addresses
(X9, docs/mexico-scope.md), so this module runs inside tools/mx_gaceta.py,
a step of jobs/mx-collect.sh in the fortnightly mx-weekly.yml run; it is not
in tools/country_agenda.py's list (the Mini could not reach it).

THE SOURCE. Every day issue of the Gaceta (static HTML, ISO-8859-1):

    https://gaceta.diputados.gob.mx/Gaceta/66/<yyyy>/<mon>/<yyyymmdd>.html

(a 404 is a day with no issue) lists its anexos, among them

  * Anexo O, "Orden del día de la sesión ordinaria del <date>" (and OV, the
    vespertina): /Gaceta/66/<yyyy>/<mon>/<yyyymmdd>-O.html. The Gaceta
    publishes it "la noche previa a la sesión" (its own note), subject to the
    Mesa Directiva's changes. One <p class="Titulito"> per section
    (MINUTAS, INICIATIVAS DE CC. SENADORES, DECLARATORIA DE PUBLICIDAD DE
    DICTÁMENES, DICTÁMENES A DISCUSIÓN, INICIATIVAS (383), PROPOSICIONES
    ...) and one <p class="Indice"> per item. Every item becomes a point
    dated the sitting, its section the detail; the pending iniciativas it
    carries (hundreds) are classified like the rest, and only those on our
    ground reach the edition.

and, in the issue itself, its Convocatorias and Citatorios: each committee
meeting called ("De la Comisión de Justicia, a la decimocuarta reunión de
junta directiva, que se celebrará el martes 13 de octubre, a las 9:00
horas"), with the meeting's own orden del día under it. These are the
forward agenda: measured on the issues of 7 to 13 October 2026 (the raw
archive of the 21 October run), they reach one to seven days ahead.

THE WALK. Issues from tomorrow (the orden del día of a sitting appears the
night before) back LOOKBACK_DAYS, one request a day plus one per Anexo O/OV:
about 15 requests a run. A Saturday run (the Mini's slot) therefore sees the
last sitting's orden del día (dated in the past: stored, not "ahead") and the
convocatorias for the next week's committee meetings. The issues read are
kept in ISSUES for tools/mx_gaceta.py's other readers (proposiciones and the
actas' seat changes), so no page is asked twice.

REFS: none. The orden del día names an iniciativa by its Gaceta date and
title, never its number, and mx_iniciativas is matched by key only
(CLAUDE.md), so an item is on our ground by its own words.

Built and tested on the archived day issues of the 21 October 2026 run
(data/raw, mx-reservas_gaceta-*) and a Wayback copy of the orden del día of
2 December 2025 (20251202-O.html).
"""

from __future__ import annotations

import datetime
import hashlib
import html
import re

from src import agenda
from src.http import FetchError

CC = "mx"
SOURCE = "the Gaceta Parlamentaria's orden del día and committee convocatorias (Cámara de Diputados)"
BILLS = None
FEED = "mx-agenda"
BASE = "https://gaceta.diputados.gob.mx"
LEGISLATURE = 66
LOOKBACK_DAYS = 10
MONTH_PATH = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
MONTHS = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7,
          "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11,
          "diciembre": 12}
WEEKDAY = r"(?:lunes|martes|miércoles|miercoles|jueves|viernes|sábado|sabado|domingo)"
# Sections of the orden del día that are procedure, not business.
SKIP_SECTIONS = re.compile(r"^(ACTAS? DE LA|EFEM[ÉE]RIDES|INTERVENCI[ÓO]N DESDE LA TRIBUNA|"
                           r"\++$|[A-Z][a-z]+ año de ejercicio|[A-Z][a-z]+ periodo de sesiones)",
                           re.I)

# tools/mx_gaceta.py reads the issues fetched here: {iso date: (url, html)}.
ISSUES = {}


def day_url(iso):
    y, m, d = iso.split("-")
    return "{0}/Gaceta/{1}/{2}/{3}/{2}{4}{5}.html".format(BASE, LEGISLATURE, y,
                                                         MONTH_PATH[int(m) - 1], m, d)


def text_of(markup):
    t = html.unescape(re.sub(r"<[^>]+>", " ", markup or ""))
    return re.sub(r"\s+", " ", t).strip()


def decode(raw):
    """The Gaceta serves ISO-8859-1 without always saying so."""
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace")


def _fold(s):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", s or "")
                   if unicodedata.category(c) != "Mn").lower()


def spanish_date(text, issue_date=None):
    """'martes 13 de octubre' (year from the issue: a month before the issue's
    is next year) or 'martes 2 de diciembre de 2025' -> ISO; None if none."""
    m = re.search(r"(\d{1,2})(?:º|°)?\s+de\s+([A-Za-zÁÉÍÓÚáéíóú]+)(?:\s+(?:de|del)\s+(\d{4}))?",
                  text or "")
    if not m:
        return None
    month = MONTHS.get(_fold(m.group(2)))
    if not month:
        return None
    if m.group(3):
        year = int(m.group(3))
    elif issue_date:
        base = datetime.date.fromisoformat(issue_date)
        year = base.year + (1 if month < base.month - 6 else 0)
    else:
        return None
    try:
        return datetime.date(year, month, int(m.group(1))).isoformat()
    except ValueError:
        return None


def time_of(text):
    m = re.search(r"a las (\d{1,2})(?::|\.)(\d{2})\s*horas", text or "")
    return "{0:02d}:{1}".format(int(m.group(1)), m.group(2)) if m else None


# --- the day issue -------------------------------------------------------------------

ANEXO = re.compile(r'<a href="([^"]+)"[^>]*>\s*Anexo ([A-Z0-9-]+)\s*</a>(.*?)</p>', re.S | re.I)


def anexos(page):
    """[(code, href, title)] in the issue's order: ('O', '/Gaceta/66/...-O.html',
    'Orden del día de la sesión ordinaria del martes 13 de octubre de 2026')."""
    return [(code, href, text_of(rest)) for href, code, rest in ANEXO.findall(page or "")]


def _blocks(page, names):
    """{(name, n): block html} for the issue's <a name="<Name><n>"> sections."""
    out = {}
    marks = list(re.finditer(r'<a name="([A-Za-z]+?)(\d*)"\s*>\s*</a>', page or ""))
    for i, m in enumerate(marks):
        if m.group(1) in names and m.group(2):
            end = marks[i + 1].start() if i + 1 < len(marks) else len(page)
            out[(m.group(1), int(m.group(2)))] = page[m.end():end]
    return out


def convocatorias(page, issue_date, url=None):
    """The committee meetings the issue calls: [point]. The index line is the
    title; the block under it (the meeting's own orden del día) is the text
    classified, so a meeting on a dictamen on our ground is found by its
    business, not by the committee's name."""
    out = []
    index = {(k, int(n)): text_of(t) for k, n, t in re.findall(
        r'class="Indice" href="#(Convocatoria|Citatorio)(\d+)">(.*?)</a>', page or "", re.S)}
    blocks = _blocks(page, ("Convocatoria", "Citatorio"))
    for (kind, n), title in sorted(index.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        when = re.search(r"(?:el|del)\s+" + WEEKDAY + r"\s+\d{1,2}\s+de\s+[A-Za-zÁÉÍÓÚáéíóú]+"
                         r"(?:\s+de\s+\d{4})?", title, re.I)
        date = spanish_date(when.group(0) if when else "", issue_date)
        if not date:
            continue
        body_m = re.match(r"(?:De la|Del|De los|De las)\s+(.+?),\s+a\s", title)
        body = body_m.group(1) if body_m else "Comisión"
        block = text_of(blocks.get((kind, n), ""))
        out.append(agenda.point(
            "conv-{0}-{1}".format(date, hashlib.sha1(title.encode("utf-8")).hexdigest()[:10]),
            date, title, body=body, kind="committee", time=time_of(title),
            detail=block[:600] or None, url="{0}#{1}{2}".format(url, kind, n) if url else None,
            status="Cancelada" if re.search(r"se cancela|cancelad", block[:200] + title, re.I)
            else "Convocada", text="{0} {1}".format(title, block)))
    return out


# --- the orden del día (Anexo O, OV) ---------------------------------------------------

ITEM_NUMBER = re.compile(r"^\d{1,4}\.\s*(?:\d{1,2}/[A-Za-z]{3}\s*\(\d+\)\s*)?")
TURNO = re.compile(r"\s*\((?:Turno a Comisi[óo]n|Dispensa de tr[áa]mites|[^)]{0,40}lectura)\)\s*$",
                   re.I)


def orden(page, url=None, anexo="O"):
    """(sitting date, [point]) of one orden del día. Sections are the
    Titulito lines; every Indice line under a business section is a point."""
    sitting, section, out, n = None, None, [], 0
    for cls, inner in re.findall(r'<p class="(Titulito|Indice)">(.*?)</p>', page or "", re.S):
        t = text_of(inner)
        if not t:
            continue
        if cls == "Titulito":
            if sitting is None and re.match(r"Orden del d[íi]a de la sesi[óo]n", t, re.I):
                sitting = spanish_date(t)
                continue
            if re.fullmatch(r"\++", t):
                continue                            # the separators between the days' iniciativas
            section = t
            continue
        if not sitting or not section or SKIP_SECTIONS.match(section):
            continue
        n += 1
        title = TURNO.sub("", ITEM_NUMBER.sub("", t)).strip()
        status = (re.search(r"\(([^)]{3,40})\)\s*$", t) or [None, None])[1]
        kind_word = re.sub(r"\s*\(\d+\)$", "", section).capitalize()
        if not title:
            continue
        # Keyed by section and words, not by sitting: the pending iniciativas
        # are reprinted at every sitting (383 on 2 December 2025), so a point
        # carried over is the same row, dated its latest sitting.
        out.append(agenda.point(
            "od-{0}".format(hashlib.sha1("{0}|{1}".format(kind_word, title).encode(
                "utf-8")).hexdigest()[:14]),
            sitting, title, body="Pleno ({0})".format(
                "sesión vespertina" if anexo == "OV" else "sesión ordinaria"),
            kind="plenary", detail=kind_word, url=url, status=status))
    return sitting, out


# --- the walk ------------------------------------------------------------------------

def fetch(client, today, days, log=print):
    """Issues from tomorrow back LOOKBACK_DAYS: their convocatorias, and each
    Anexo O and OV's points. `days` bounds how far ahead a point is kept."""
    from src import chamber_store as cs
    points, gaps, read = [], [], 0
    ISSUES.clear()
    t0 = datetime.date.fromisoformat(today)
    horizon = (t0 + datetime.timedelta(days=days)).isoformat()
    next_sitting = None
    for back in range(-1, LOOKBACK_DAYS + 1):
        iso = (t0 - datetime.timedelta(days=back)).isoformat()
        url = day_url(iso)
        try:
            page = decode(client.get_bytes(url, FEED, "gaceta-{0}".format(iso)))
        except FetchError as exc:
            if cs.not_found(exc):
                continue                        # no issue that day
            gaps.append("Gaceta issue of {0} unreadable: {1}".format(iso, str(exc)[:100]))
            continue
        read += 1
        ISSUES[iso] = (url, page)
        points += [p for p in convocatorias(page, iso, url) if p["date"] <= horizon]
        for code, href, _title in anexos(page):
            if code not in ("O", "OV"):
                continue
            ourl = BASE + href if href.startswith("/") else href
            try:
                opage = decode(client.get_bytes(ourl, FEED, "gaceta-{0}-{1}".format(iso, code)))
            except FetchError as exc:
                gaps.append("orden del día {0} of {1} unreadable: {2}".format(
                    code, iso, str(exc)[:100]))
                continue
            sitting, got = orden(opage, ourl, code)
            if not got:
                gaps.append("orden del día {0} of {1} had no items read".format(code, iso))
            points += got
            if sitting and sitting >= today and (not next_sitting or sitting < next_sitting):
                next_sitting = sitting
    # A point carried from sitting to sitting (or in both O and OV) is one
    # row, dated its latest sitting.
    latest = {}
    for p in points:
        if p["item_id"] not in latest or (p["date"] or "") > (latest[p["item_id"]]["date"] or ""):
            latest[p["item_id"]] = p
    points = list(latest.values())
    note = "{0} Gaceta issue(s) read from {1} back {2} days".format(read, (
        t0 + datetime.timedelta(days=1)).isoformat(), LOOKBACK_DAYS)
    log("  mx-agenda: " + note + "; {0} point(s)".format(len(points)))
    future = [p["date"] for p in points if p["date"] and p["date"] >= today]
    return agenda.fetched(points, horizon=max(future) if future else None,
                          next_sitting=next_sitting, note=note, gaps=gaps)


# --- the committees' own meetings (tools/mx_committees.py) ---------------------------

def fill_from_store(conn, today, days, fetched, log=print):
    """The committee meetings tools/mx_committees.py stored from the Chamber's
    GraphQL API (29 October 2026, Chris approved), dated today to the window's
    end, added to the Gaceta's points; a meeting the Gaceta's convocatorias
    already carry (same day, the committee's name in the convocatoria's body or
    title) is left out. No request: that step runs before this one."""
    end = (datetime.date.fromisoformat(today) + datetime.timedelta(days=days)).isoformat()
    try:
        rows = conn.execute(
            "SELECT oid, committee, name, date, time, convocatoria, orden_dia FROM mx_committee_meetings "
            "WHERE date >= ? AND date <= ? ORDER BY date, time", (today, end)).fetchall()
    except Exception:                                       # noqa: BLE001 - table not there yet
        return fetched
    have = {}
    for p in fetched.points:
        if p.get("kind") == "committee" and p.get("date"):
            have.setdefault(p["date"], []).append(_fold("{0} {1}".format(p.get("body") or "", p.get("title") or "")))
    extra = []
    for oid, committee, name, date, hm, conv, orden_url in rows:
        bare = re.sub(r"^comision\s+(?:de\s+|del\s+)?", "", _fold(committee or ""))
        if bare and any(bare in t for t in have.get(date, [])):
            continue
        title = " ".join(x for x in (name, "({0})".format(committee) if committee else None) if x) or "Reunión"
        extra.append(agenda.point(
            "gql-{0}".format(oid), date, title, body=committee or "Comisión", kind="committee",
            time=hm, url=conv or orden_url or "https://web.diputados.gob.mx/inicio/comisiones",
            status="Convocada", text=name or None))
    if not extra:
        return fetched
    log("  mx-agenda: {0} committee meeting(s) added from the committees' API".format(len(extra)))
    pts = list(fetched.points) + extra
    future = [p["date"] for p in pts if p.get("date") and p["date"] >= today]
    return fetched._replace(points=pts, horizon=max(future) if future else fetched.horizon)
