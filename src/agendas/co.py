"""Colombia: the Cámara's and the Senate's sittings ahead, plenary and
committee (added 21 October 2026, branch co-committees).

Colombia had no forward agenda in the store: docs/colombia-scope.md
("Agenda", 9 October 2026) found both chambers' orders of the day reachable
and left them for phase 2. The Latam monitor's countdown
(src/latam_countdown.py) reads the shared agenda for any Latam country with
a module here, so these points are its THIS WEEK and FURTHER AFIELD rows for
Colombia; the agenda never decides what a body will do, it says what is on
the paper and when.

TWO SOURCES, each the chamber's own site, asked through src/robots_guard on
every request (tools/country_agenda.py wraps the client). Measured 21
October 2026:

  * THE CÁMARA's events calendar (www.camara.gov.co, WordPress). The site's
    REST API (/wp-json/wp/v2/evento, robots.txt disallows only /wp-admin/)
    lists every event newest first: its title, the committee or room it
    belongs to (comision_evento), its kind (evento_tipo: 'Orden del día',
    'Plenaria del día', 'Audiencia pública', 'Control político', or
    'Eventos', the room bookings, ceremonies and caucus breakfasts that are
    left out), its state (evento-estado: 'Vigente', 'Programado',
    'Aplazado', 'Cancelado') and the sitting's date and time
    (meta.evento_datetime_start). An order of the day is a PDF attached to
    the event: it is read (pypdf) for the bills it lists and their quoted
    titles. About 100 events a fortnight, of which some 40 are sittings;
    each sitting ahead costs one PDF. Postponed and cancelled sittings are
    left out and counted in the note. The date is the event's own; a date
    entered wrongly (one posted on 20 October for 8 January, another for
    20 October 2025) is replaced by the date its title prints, and when the
    title prints none the event is left out and counted.
  * THE SENATE's weekly Agenda Legislativa (www.senado.gov.co, the press
    office's documents, /index.php/documentos/senado-prensa/agenda-
    legislativa-actual): one PDF a week, published by the Monday, a day
    heading ('MARTES 20 DE OCTUBRE DE 2026') over each sitting (an upper-case
    'COMISIÓN SEGUNDA', 'PLENARIA', 'COMISIONES ECONÓMICAS CONJUNTAS' with
    its 'Hora:' and 'Lugar:') and the sitting's numbered business. Read with
    pypdf's layout mode, which keeps the headings in reading order (the
    plain mode does not). The week's PDF, and next week's when it is out:
    one request for the list and one or two for the files. The documents'
    own page answers 303 to its '/file' link, which is asked directly.

NOT READ: the Senate's Secretaría General (secretariasenado.gov.co, the
plenary's orden del día the scoping linked): its robots.txt timed out on
every attempt from the laptop on 21 October 2026 (four tries, both host
names), which the guard reads as Disallow: / for the host (RFC 9309), so it
is never fetched; the Senate's weekly agenda above carries the plenary's
sittings. The Senate's committee pages list orders of the day from 2023
only. A [gap] line and a gaps row ('co-agenda') say when either source
fails; the other is still read.

REFS. A bill is printed as 'Proyecto de Ley No. 296 de 2026 Senado - 433 de
2026 Cámara', 'P.L.E. 041/26 Cámara', 'P.A.L. 017/26 Cámara' or, in a file
name, 'P.L. 216-2026C': each number with its year and chamber becomes the
store's key ('senado/2026/296', 'camara/2026/433', 'camara/2026/41';
src/co_store.py), matched in co_bills by key (never by title) and against
config/watchlist-co.yaml. A Gaceta number ('Gaceta No. 1516/2026') names no
chamber and is never read as a bill. A point is classified on its title and
the quoted titles of the bills it lists (the sitting's business), not the
authors, rapporteurs or publication lines.
"""

from __future__ import annotations

import datetime
import hashlib
import html
import io
import json
import re
from urllib.parse import quote

from src import agenda
from src.http import FetchError

CC = "co"
SOURCE = "the Cámara's events calendar and the Senate's weekly Agenda Legislativa"
BILLS = ("co_bills", "bill_key", "title")
FEED = "co-agenda"

CAMARA = "https://www.camara.gov.co"
CAMARA_EVENTS = (CAMARA + "/wp-json/wp/v2/evento?per_page=100&page={0}&_fields=id,date,link,title,"
                 "content,comision_evento,evento_tipo,evento-estado,meta.evento_datetime_start")
CAMARA_TERMS = CAMARA + "/wp-json/wp/v2/{0}?per_page=100&_fields=id,name,slug"
CAMARA_PAGES = 3                 # 300 events: about six weeks of postings
CAMARA_LOOKBACK = 30             # events posted up to 30 days before today can still be ahead
MAX_PDFS = 40
DETAIL_MAX = 1500
SENADO = "https://www.senado.gov.co"
SENADO_LIST = SENADO + "/index.php/documentos/senado-prensa/agenda-legislativa-actual"
SENADO_DOCS = 2

# The Cámara's event kinds that are sittings; 'eventos' (room bookings,
# ceremonies, caucus meetings), 'foro', 'mesa-tecnica' and 'asamblea' are not.
SITTING_KINDS = {"orden-del-dia", "plenaria", "audiencia-publica", "control-politico",
                 "debates-de-control-politico", "sesiones-conjuntas"}
UNTYPED_SITTING = re.compile(r"(?i)orden del d[ií]a|audiencia p[úu]blica|sesi[óo]n|plenaria")
GONE = re.compile(r"(?i)\b(cancelad[ao]|aplazad[ao]|reprogramad[ao]|se cancela|suspendid[ao])\b")

MONTHS = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7,
          "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11,
          "diciembre": 12}
_MONTH = "|".join(MONTHS)
WEEKDAY = r"(?:lunes|martes|mi[ée]rcoles|jueves|viernes|s[áa]bado|domingo)"

# '296 de 2026 Senado', '433 de 2026 Cámara', '041/26 Cámara', '216-2026C'.
BILL = re.compile(r"(?<![\d/.])(\d{1,4})\s*(?:de|/|-)\s*(20\d{2}|\d{2})\s*(?:\.\s*)?"
                  r"(?:(C[áa]mara|Senado)\b|([CS])(?![A-Za-zÁÉÍÓÚáéíóú]))", re.I)
QUOTED = re.compile(r"[“\"]([^”\"]{15,700})[”\"]")
NOISE_LINE = re.compile(r"(?i)^\s*(autor|ponente|coordinador|publicaci|gaceta|fecha de radicaci|"
                        r"radicado|lugar|hora|edificio|tel[ée]fono|correo|conmutador|p[áa]gina \d|"
                        r"proposiciones|para ver|https?:)")


# --- shared ---------------------------------------------------------------------

def text_of(fragment):
    t = re.sub(r"<[^>]+>", " ", fragment or "")
    return " ".join(html.unescape(t).replace("\xa0", " ").split())


def join_years(text):
    """'20 26' and '202 6' (a PDF's split runs) -> '2026'."""
    return re.sub(r"\b2\s?0\s?[0-9]\s?[0-9]\b", lambda m: m.group(0).replace(" ", ""), text or "")


def refs_of(text):
    """Store keys for the bills a text names, in order, once each."""
    out = []
    for number, year, word, letter in BILL.findall(join_years(text)):
        y = int(year)
        y = y + 2000 if y < 100 else y
        if y < 2010:
            continue
        chamber = "camara" if (word or letter).lower().startswith("c") else "senado"
        key = "{0}/{1}/{2}".format(chamber, y, int(number))
        if key not in out:
            out.append(key)
    return out


def business(text):
    """(quoted titles, the text to classify): the bills' quoted titles when the
    paper prints any, else its lines without authors, rapporteurs and
    publication details."""
    t = join_years(text or "")
    quoted = [" ".join(q.split()) for q in QUOTED.findall(t)]
    if quoted:
        return quoted, " ".join(quoted)
    lines = [ln for ln in t.splitlines() if ln.strip() and not NOISE_LINE.match(ln)]
    return [], " ".join(" ".join(lines).split())[:6000]


def pdf_text(raw, layout=False):
    import pypdf
    reader = pypdf.PdfReader(io.BytesIO(raw))
    if layout:
        return "\n".join((p.extract_text(extraction_mode="layout") or "") for p in reader.pages)
    return "\n".join((p.extract_text() or "") for p in reader.pages)


def _clock(text):
    """'Hora: 9: 30 A.M.' / '12: 00. M.' / '2026-10-21T10:30' -> 'HH:MM'."""
    m = re.search(r"(\d{1,2})\s*:\s*(\d{2})\s*\.?\s*(a\.?\s*m|p\.?\s*m|m)?", text or "", re.I)
    if not m:
        return None
    h, mins = int(m.group(1)), m.group(2)
    if m.group(3) and m.group(3).lower().startswith("p") and h < 12:
        h += 12
    return "{0:02d}:{1}".format(h, mins) if h < 24 else None


def _date_in(text, year_hint=None):
    """The first date a title prints: '21 de octubre de 2026', '(20/10/2026)',
    '2026.10.21', 'Octubre 21 de 2026'; None when it prints none."""
    t = join_years(text or "").lower()
    for pat, order in ((r"(\d{1,2})\s+de\s+(" + _MONTH + r")(?:\s+(?:de|del)?\s*(\d{4}))?", "dmy"),
                       (r"(" + _MONTH + r")\s+(\d{1,2})\s+(?:de\s+)?(\d{4})", "mdy"),
                       (r"(\d{1,2})/(\d{1,2})/(\d{4})", "dmy#"),
                       (r"(\d{4})\.(\d{1,2})\.(\d{1,2})", "ymd#")):
        m = re.search(pat, t)
        if not m:
            continue
        try:
            if order == "dmy":
                y = int(m.group(3) or year_hint or 0)
                return datetime.date(y, MONTHS[m.group(2)], int(m.group(1))).isoformat()
            if order == "mdy":
                return datetime.date(int(m.group(3)), MONTHS[m.group(1)], int(m.group(2))).isoformat()
            if order == "dmy#":
                return datetime.date(int(m.group(3)), int(m.group(2)), int(m.group(1))).isoformat()
            return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3))).isoformat()
        except (ValueError, KeyError):
            continue
    return None


# --- the Cámara -------------------------------------------------------------------

def term_names(terms):
    """{id: (name, slug)} from a taxonomy listing."""
    return {int(t["id"]): (text_of(t.get("name")), t.get("slug") or "") for t in terms or []}


def event_date(ev):
    """The sitting's (date, time): the event's own datetime, unless it falls
    more than a week before the event was posted or more than 120 days
    after, in which case the date the title prints (with the event's time);
    (None, None) when neither holds."""
    start = ((ev.get("meta") or {}).get("evento_datetime_start") or "").strip()
    posted = (ev.get("date") or "")[:10]
    try:
        p = datetime.date.fromisoformat(posted)
    except ValueError:
        p = None
    when = start[:10] if re.match(r"\d{4}-\d{2}-\d{2}", start) else None
    time = _clock(start[11:]) if len(start) > 11 else None

    def plausible(iso):
        if not iso or not p:
            return bool(iso)
        d = datetime.date.fromisoformat(iso)
        return p - datetime.timedelta(days=7) <= d <= p + datetime.timedelta(days=120)

    if plausible(when):
        return when, time
    titled = _date_in(text_of((ev.get("title") or {}).get("rendered")), p.year if p else None)
    return (titled, time) if plausible(titled) else (None, None)


def pdf_links(ev):
    """The order of the day's PDF first ('orden', 'citaci'), never a ponencia."""
    links = list(dict.fromkeys(re.findall(r'href="([^"]+\.pdf)"',
                                          ((ev.get("content") or {}).get("rendered") or ""), re.I)))
    links = [quote(html.unescape(u), safe=":/?&=%#~+") for u in links if "ponencia" not in u.lower()]
    links.sort(key=lambda u: 0 if re.search(r"[o0]rden|citaci|agenda", u, re.I) else 1)
    return links


def parse_camara_events(events, committees, kinds, states, today, end):
    """(sittings, left_out) from the REST events: each sitting a dict with
    id, date, time, body, kind, title, status, url, pdf, refs; left_out a
    Counter-like dict of why events dated in the window were dropped."""
    out, dropped = [], {}
    for ev in events or []:
        kind_slugs = {kinds.get(int(k), ("", ""))[1] for k in ev.get("evento_tipo") or []}
        title = text_of((ev.get("title") or {}).get("rendered"))
        # An event posted without a kind is a sitting when its title says so
        # ('C4- AUDIENCIA PÚBLICA «Proyecto de Ley No. 422 de 2026 Cámara ...»').
        untyped = not kind_slugs and UNTYPED_SITTING.search(title)
        if not (kind_slugs & SITTING_KINDS or untyped):
            continue
        if untyped and re.search(r"(?i)audiencia p[úu]blica", title):
            kind_slugs = {"audiencia-publica"}
        date, time = event_date(ev)
        if not date:
            dropped["no usable date"] = dropped.get("no usable date", 0) + 1
            continue
        if not today <= date <= end:
            continue
        status = ", ".join(states.get(int(s), ("", ""))[0] for s in ev.get("evento-estado") or []
                           if states.get(int(s)))
        if GONE.search(status) or GONE.search(title):
            dropped["postponed or cancelled"] = dropped.get("postponed or cancelled", 0) + 1
            continue
        bodies = [committees.get(int(c), ("", ""))[0] for c in ev.get("comision_evento") or []]
        bodies = [b for b in bodies if b]
        plenary = "plenaria" in kind_slugs or bool(re.search(r"(?i)\bplenaria\b", title))
        if plenary:
            body, kind = "Cámara, Plenaria", "plenary"
        else:
            name = next((b for b in bodies if b.lower().startswith("comisi")), bodies[0] if bodies else "")
            if re.search(r"(?i)sesi[óo]n(es)? conjunta|comisiones econ[óo]micas conjunta", title):
                name = (name + " (sesión conjunta)").strip() if name else "Sesión conjunta"
            body = "Cámara, " + (name or "committee")
            kind = "hearing" if "audiencia-publica" in kind_slugs else "committee"
        pdfs = pdf_links(ev)
        refs = refs_of(title + " " + " ".join(u.rsplit("/", 1)[-1] for u in pdfs))
        out.append({"id": "camara-{0}".format(ev["id"]), "date": date, "time": time, "body": body,
                    "kind": kind, "title": title, "status": status or None, "url": ev.get("link"),
                    "pdf": pdfs[0] if pdfs else None, "refs": refs})
    return out, dropped


def camara_point(s, paper=None):
    """An agenda point from a sitting and (optionally) its order of the day's text."""
    quoted, text = business(paper) if paper else ([], "")
    refs = list(dict.fromkeys(s["refs"] + refs_of(paper or "")))
    detail = ("; ".join(quoted) or text)[:DETAIL_MAX] or None
    return agenda.point(s["id"], s["date"], s["title"], s["body"], s["kind"], s["time"], detail,
                        refs=refs, url=s["url"], status=s["status"],
                        text=" ".join(x for x in (s["title"], text) if x))


def fetch_camara(client, today, end, log=print):
    names = {}
    for tax in ("comision_evento", "evento_tipo", "evento-estado"):
        names[tax] = term_names(client.get_json(CAMARA_TERMS.format(tax), FEED, "camara-" + tax))
    floor = (datetime.date.fromisoformat(today) - datetime.timedelta(days=CAMARA_LOOKBACK)).isoformat()
    events = []
    for page in range(1, CAMARA_PAGES + 1):
        got = client.get_json(CAMARA_EVENTS.format(page), FEED, "camara-eventos-{0}".format(page))
        events += got or []
        if not got or len(got) < 100 or min(e.get("date", "") for e in got)[:10] < floor:
            break
    sittings, dropped = parse_camara_events(events, names["comision_evento"], names["evento_tipo"],
                                            names["evento-estado"], today, end)
    points, gaps, unread = [], [], 0
    for n, s in enumerate(sittings):
        paper = None
        if s["pdf"] and n < MAX_PDFS:
            try:
                paper = pdf_text(client.get_bytes(s["pdf"], FEED, "camara-orden-" + s["id"], timeout=90))
                if len(paper.strip()) < 40:           # a scan: no text layer, title only
                    paper, unread = None, unread + 1
            except FetchError as exc:
                gaps.append("Cámara order of the day for {0} unreadable: {1}".format(
                    s["id"], str(exc)[:80]))
            except Exception as exc:              # noqa: BLE001 - a damaged PDF costs its text only
                unread += 1
                log("  co-agenda: {0}'s PDF not read ({1})".format(s["id"], str(exc)[:80]))
        elif s["pdf"]:
            unread += 1
        points.append(camara_point(s, paper))
    note = "Cámara: {0} sitting(s) ahead from {1} event(s) read".format(len(points), len(events))
    if dropped:
        note += " ({0})".format(", ".join("{0} {1}".format(v, k) for k, v in sorted(dropped.items())))
    if unread:
        note += "; {0} order(s) of the day not read (scanned, damaged or past the cap)".format(unread)
    return points, gaps, note


# --- the Senate -------------------------------------------------------------------

_DOC = re.compile(r'href="(/index\.php/documentos/senado-prensa/agenda-legislativa-actual/'
                  r'(\d+)-agenda-legislativa-([a-z0-9-]+?)(?:-\d)?/file)"')


def senado_docs(page):
    """[(doc id, file path, first day, last day)] the agenda list links, newest first."""
    out = {}
    for path, doc_id, slug in _DOC.findall(page or ""):
        span = senado_span(slug)
        if span and doc_id not in out:
            out[doc_id] = (doc_id, path, span[0], span[1])
    return sorted(out.values(), key=lambda d: d[2], reverse=True)


def senado_span(slug):
    """'del-19-al-23-de-octubre-de-2026' / 'del-28-de-septiembre-al-2-de-octubre-de-2026'
    -> ('2026-10-19', '2026-10-23')."""
    m = re.match(r"del-(\d{1,2})(?:-de-(" + _MONTH + r"))?-al-(\d{1,2})-de-(" + _MONTH +
                 r")-de-(\d{4})", slug or "")
    if not m:
        return None
    y, m2 = int(m.group(5)), MONTHS[m.group(4)]
    m1 = MONTHS[m.group(2)] if m.group(2) else m2
    try:
        first = datetime.date(y - 1 if m1 > m2 else y, m1, int(m.group(1)))
        last = datetime.date(y, m2, int(m.group(3)))
    except ValueError:
        return None
    return first.isoformat(), last.isoformat()


_DAY = re.compile(r"^" + WEEKDAY + r"\s+(\d{1,2})\s+de\s+(" + _MONTH + r")\s+(?:de\s+)?(\d{4})$", re.I)
_HEAD = re.compile(r"^(COMISI[OÓÒ]N|COMISIONES|PLENARIA|SESI[OÓ]N|AUDIENCIA)\b")


_SMALL = {"de", "del", "la", "las", "los", "y", "e", "para", "a", "en", "el"}


def spanish_title(head):
    """'COMISIÓN DE ORDENAMIENTO TERRITORIAL' -> 'Comisión de Ordenamiento Territorial'."""
    words = head.lower().split()
    return " ".join(w if (i and w in _SMALL) else w[:1].upper() + w[1:] for i, w in enumerate(words))


def senado_title(body, quoted, paper):
    """What the sitting is for, in the paper's words: its first bill's title
    (and how many more), the object of a control debate, or the kind of
    session."""
    if quoted:
        more = len(quoted) - 1
        return "{0}: “{1}”{2}".format(body, quoted[0][:220], " and {0} more bill(s)".format(more)
                                      if more else "")
    flat = " ".join((paper or "").split())
    m = re.search(r"(?i)objeto del debate\s*:\s*(.{20,260}?)(?:\.\s|citante|$)", flat)
    if m:
        return "{0}: control político, {1}".format(body, m.group(1).strip())
    m = re.search(r"(?i)\b(audiencia p[úu]blica|debate de control pol[íi]tico|control pol[íi]tico|"
                  r"sesi[óo]n (?:ordinaria|extraordinaria|conjunta|presencial|virtual|descentralizada)"
                  r"|foro)\b", flat)
    return "{0}: {1}".format(body, m.group(1).lower() if m else "sitting")


def parse_senado_agenda(text, doc_id):
    """Points from the Senate's weekly agenda (pypdf layout text): a sitting
    is an upper-case heading with a 'Hora:' line within the next six lines,
    dated by the last day heading above it; its business runs to the next
    sitting or day heading."""
    lines = [" ".join(join_years(ln).split()) for ln in (text or "").splitlines()]
    lines = [ln for ln in lines if ln and not ln.startswith("=====PAGE")]
    marks = []                                    # (index, 'day' | 'sitting', value)
    for i, ln in enumerate(lines):
        d = _DAY.match(ln)
        if d:
            try:
                marks.append((i, "day", datetime.date(int(d.group(3)), MONTHS[d.group(2).lower()],
                                                      int(d.group(1))).isoformat()))
            except ValueError:
                pass
            continue
        if _HEAD.match(ln) and ln == ln.upper() and len(ln) < 100 and \
                any(re.match(r"(?i)^hora\s*:", x) for x in lines[i + 1:i + 7]):
            marks.append((i, "sitting", ln))
    out, day = [], None
    for n, (i, what, value) in enumerate(marks):
        if what == "day":
            day = value
            continue
        if not day:
            continue
        stop = next((j for j, w, _v in marks[n + 1:]), len(lines))
        block = lines[i + 1:stop]
        hora = next((x for x in block[:6] if re.match(r"(?i)^hora\s*:", x)), "")
        lugar = next((x for x in block[:8] if re.match(r"(?i)^lugar\s*:", x)), "")
        head = re.sub(r"\s*-\s*COT$", "", value).strip()
        plenary = head.startswith("PLENARIA")
        body = "Senado, " + ("Plenaria" if plenary else spanish_title(head))
        paper = "\n".join(block)
        quoted, text_ = business(paper)
        title = senado_title(body, quoted, paper)
        if "AUDIENCIA" in head:
            kind = "hearing"
        else:
            kind = "plenary" if plenary else "committee"
        time = _clock(hora)
        item = "senado-{0}-{1}".format(day, hashlib.sha1(
            "{0}|{1}".format(head, time).encode("utf-8")).hexdigest()[:10])
        detail = ("; ".join(quoted) or text_)[:DETAIL_MAX] or None
        place = re.sub(r"(?i)^lugar\s*:\s*", "", lugar)
        out.append(agenda.point(item, day, title, body, kind, time,
                                "; ".join(x for x in (place and "Lugar: " + place, detail) if x) or None,
                                refs=refs_of(paper), url=None, status=None,
                                text=" ".join(x for x in (head, text_) if x)))
    return out


def fetch_senado(client, today, end, log=print):
    docs = [d for d in senado_docs(client.get_text(SENADO_LIST, FEED, "senado-agenda-lista"))
            if d[3] >= today and d[2] <= end][:SENADO_DOCS]
    if not docs:
        return [], [], "Senate: no weekly agenda reaching {0} published yet".format(today)
    points = []
    for doc_id, path, first, last in docs:
        raw = client.get_bytes(SENADO + path, FEED, "senado-agenda-{0}".format(doc_id), timeout=120)
        for p in parse_senado_agenda(pdf_text(raw, layout=True), doc_id):
            if today <= p["date"] <= end:
                p["url"] = SENADO + path
                points.append(p)
    return points, [], "Senate: {0} sitting(s) ahead from {1} weekly agenda(s) ({2})".format(
        len(points), len(docs), ", ".join("{0} to {1}".format(d[2], d[3]) for d in docs))


# --- the module's entry point ---------------------------------------------------------

def fetch(client, today, days, log=print):
    end = (datetime.date.fromisoformat(today) + datetime.timedelta(days=days)).isoformat()
    points, gaps, notes = [], [], []
    for label, reader in (("Cámara", fetch_camara), ("Senate", fetch_senado)):
        try:
            got, g, note = reader(client, today, end, log)
        except (FetchError, ValueError, KeyError, ImportError, json.JSONDecodeError) as exc:
            gaps.append("{0} agenda unreadable: {1}".format(label, str(exc)[:120]))
            log("  [gap] co-agenda: the {0}'s agenda unreadable: {1}".format(label, str(exc)[:120]))
            continue
        points += got
        gaps += g
        notes.append(note)
    plenaries = sorted(p["date"] for p in points if p["kind"] == "plenary" and p["date"])
    return agenda.fetched(points, next_sitting=plenaries[0] if plenaries else None,
                          note="; ".join(notes) or None, gaps=gaps)
