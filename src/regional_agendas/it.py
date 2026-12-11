"""Italy: the regional councils' forward agendas (16 October 2026; the past
business is tools/it_regions.py, whose codes these reuse: lom, cam, mar,
tn; the others follow the same three-letter pattern).

Routes read (each probed live on 16 October 2026, robots.txt asked):

    laz  Lazio: the home page's agenda (next week's committee meetings,
         ?vw=homeCommissioni&cid=N links) and each committee's home page,
         which prints its next sittings with the full 'ordine del giorno'.
         The Aula's agendas (?vw=elencolavoriaula, tbl_lavori_aula_odg2)
         are disallowed by robots.txt: an Aula sitting on the home agenda
         is kept as a booked slot only.
    cam  Campania: 'Ordine del giorno prossime sedute' (Drupal view) lists
         the convened Council sittings with the convocation (a PDF from
         the council's document service, read with pypdf when installed).
         robots.txt asks a crawl delay of 10 s (THROTTLES).
    sic  Sicilia (ARS): the agenda pages' calendar (the dates with events
         are in the page's Drupal settings) and the per-day listing the
         page loads (/agenda/aula/YYYYMMDD, /agenda/commissione/YYYYMMDD,
         JSON with an HTML fragment): Aula sittings and committee meetings
         (cancelled ones dropped) as booked slots; the order of the day is
         a PDF 'foglio notizie', not read.
    emr  Emilia-Romagna: the Assembly's Plone agenda as iCalendar
         (/agenda/ics_view): every Aula and committee event with a subject
         line written as its summary ('Progetti di legge su celiachia e
         interrogazioni in Commissione Salute').
    tos  Toscana: 'Prossime sedute del Consiglio' (the Council's calendar,
         about three months ahead) and 'Ordine del giorno di seduta' (the
         next sitting's full order of the day, one table per section).
    mar  Marche: the index of sittings and the convened sitting's order of
         the day (odg.php?convocazione=N, Latin-1 HTML).
    tn   Provincia autonoma di Trento: 'Convocazioni per data' (the
         Council's and committees' convocations, two weeks or more ahead)
         as booked slots; the order of the day is loaded by script.
    cal  Calabria: the home page links each committee's next sitting
         (VisualizzaOdG?Comm=...&DataSeduta=...), whose page prints the
         numbered order of the day.
    abr  Abruzzo (10 December 2026, through the Italian in-country route,
         config/geo_routes.yaml: the council's site does not answer the UK):
         'Calendario sedute' (the convened Council sittings, Drupal view)
         and each one's 'Ordine del giorno', the convocation PDF (numbered
         points, then the resolutions put down under art. 158 of the
         Rules). robots.txt asks a crawl delay of 10 s. Committees publish
         no forward agenda there (the 'Calendario dei lavori' is the weekly
         pattern of slots, not dates).
    sar  Sardegna (10 December 2026): www.consregsardegna.it, which answers
         the UK (consiglio.regione.sardegna.it is an old name whose
         certificate does not match). 'Convocazioni' of the Assembly (every
         convocation of the legislature, newest first, with its order of
         business) and the committees' weekly convocations ('Convocazione
         settimanale 14-19 dicembre 2026', one panel per committee, newest
         notice first). A notice that moves, cancels or adds to a sitting
         is applied to the one it names.
    lom  Lombardia, pug Puglia, bas Basilicata, fvg Friuli Venezia Giulia,
         vda Valle d'Aosta
         (11 December 2026): see each reader below.

Every other council is declared with what was tried (status no-route or
blocked). Classification: taxonomy-it for it; Bolzano would need German.
"""

from __future__ import annotations

import datetime
import html as _html
import json
import re
from zoneinfo import ZoneInfo

from src import regional_agenda as ra
from src.http import FetchError

CC = "it"
ROME = ZoneInfo("Europe/Rome")
TAXONOMIES = (("taxonomy-it.yaml", "it"),)
THROTTLES = {"www.cr.campania.it": 10.0, "www.consiglio.regione.lazio.it": 1.5,
             "www.ars.sicilia.it": 1.5, "www.assemblea.emr.it": 1.5,
             "www.consiglio.regione.toscana.it": 1.5, "www.consiglio.marche.it": 1.5,
             "www.consiglio.provincia.tn.it": 1.5, "www.consiglioregionale.calabria.it": 1.5,
             "www.consiglio.regione.abruzzo.it": 10.0, "www.consregsardegna.it": 1.5,
             "giac.consiglio.puglia.it": 1.5, "atticonsiglio.consiglio.basilicata.it": 1.5,
             "www.consiglio.regione.lombardia.it": 2.0, "www.consiglio.regione.fvg.it": 1.5,
             "wdd.consiglio.vda.it": 1.5}
HTML = {"Accept": "text/html"}
MAX_MEETINGS = 30


def _feed():
    return ra.feed(CC)


def pdf_text(blob):
    """The text layer of a PDF; None without pypdf."""
    try:
        import io
        import pypdf
    except ImportError:
        return None
    try:
        reader = pypdf.PdfReader(io.BytesIO(blob))
        return "\n".join(p.extract_text() or "" for p in reader.pages)
    except Exception:                                   # noqa: BLE001 - a bad PDF is a gap
        return None


def _year_for(day, mon, today):
    """ISO date for a day and month printed without a year: this year, or
    the next when the month is well behind today's."""
    t = datetime.date.fromisoformat(today)
    m = ra.month(mon) if not str(mon).isdigit() else int(mon)
    if not m:
        return None
    year = t.year + (1 if m < t.month - 6 else 0)
    return ra.iso(day, m, year)


def _units(ctx, ok, meeting_ids, horizon):
    if ok and horizon:
        return [ra.window(ctx.today, horizon)]
    return [ra.meeting(m) for m in meeting_ids]


def _text(client, url, slug, latin1=False):
    if latin1:
        return client.get_text(url, _feed(), slug, headers=HTML, fallback_encoding="cp1252")
    return client.get_text(url, _feed(), slug, headers=HTML)


# --- Lazio ------------------------------------------------------------------------

LAZ = "https://www.consiglio.regione.lazio.it/"
LAZ_COMM = LAZ + "?vw=homeCommissioni&cid={0}"
_LAZ_DAY = re.compile(r"<h5>\s*\w+\S*\s+(\d{1,2})\s+([a-z]+)\s*</h5>(.*?)(?=<h5>|</div>\s*</div>|$)",
                      re.S | re.I)
_LAZ_ENTRY = re.compile(r'<a href="([^"]*)"[^>]*>\s*<strong>\s*Alle\s+(\d{1,2}[:.]\d\d)\s*</strong>'
                        r'\s*-\s*(.*?)</a>', re.S)


def parse_laz_home(page, today):
    """[{date, time, body, cid}] from the home page's agenda box."""
    i = (page or "").find('id="box_agenda"')
    if i < 0:
        return []
    box = page[i:i + 20000]
    out = []
    for day, mon, block in _LAZ_DAY.findall(box):
        date = _year_for(day, mon, today)
        for href, time, body in _LAZ_ENTRY.findall(block):
            cid = re.search(r"cid=(\d+)", href)
            out.append({"date": date, "time": time.replace(".", ":"),
                        "body": ra.one_line(ra.clean(body)).rstrip(" ."),
                        "cid": cid.group(1) if cid else None,
                        "href": href})
    return out


_LAZ_SEDUTA = re.compile(r'<div class="post-title"><h4>(.*?)</h4></div>\s*<div class="post-meta">'
                         r'<span>(?:<i[^>]*></i>)?(.*?)</span></div>\s*'
                         r'<div class="post-description">(.*?)</div>', re.S)


def parse_laz_committee(page, body, today, cid):
    """{(date, time): [items]} of the sittings a committee's page prints."""
    out = {}
    for title, meta, desc in _LAZ_SEDUTA.findall(page or ""):
        m = re.search(r"(\d{1,2})\s+([a-zA-Z]+)(?:\s+(\d{4}))?\s*-\s*ore\s*(\d{1,2}[:.]\d\d)",
                      ra.one_line(_html.unescape(meta)))
        if not m:
            continue
        date = ra.iso(m.group(1), m.group(2), m.group(3)) if m.group(3) else \
            _year_for(m.group(1), m.group(2), today)
        time = m.group(4).replace(".", ":")
        num = re.search(r"(\d+)", ra.clean(title))
        mid = "laz-{0}-{1}-{2}".format(cid, date, num.group(1) if num else time.replace(":", ""))
        text = ra.one_line(ra.clean(desc))
        points = re.split(r"\s(?=\d{1,2}\)\s)", " " + text)
        items = []
        for p in points:
            p = ra.one_line(p)
            pm = re.match(r"^(\d{1,2})\)\s*(.+)$", p)
            if not pm:
                continue
            items.append(ra.item(date, pm.group(2).rstrip(";. "), body, time, int(pm.group(1)),
                                 mid, None, None, LAZ_COMM.format(cid)))
        out[(date, time)] = items or [ra.item(date, "", body, time, 1, mid,
                                              url=LAZ_COMM.format(cid))]
    return out


def read_laz(client, ctx):
    entries = [e for e in parse_laz_home(_text(client, LAZ, "laz-home", latin1=True), ctx.today)
               if ctx.in_window(e["date"])]
    pages, items, read, ok, gaps = {}, [], [], True, []
    for e in entries[:MAX_MEETINGS]:
        if not e["cid"]:
            mid = "laz-{0}-{1}".format(e["date"], ra.slug(e["body"], 30))
            items.append(ra.item(e["date"], "", e["body"], e["time"], 1, mid, url=LAZ))
            read.append(mid)
            continue
        if e["cid"] not in pages:
            try:
                pages[e["cid"]] = parse_laz_committee(
                    _text(client, LAZ_COMM.format(e["cid"]), "laz-comm-" + e["cid"], latin1=True),
                    e["body"], ctx.today, e["cid"])
            except FetchError as exc:
                ok = False
                pages[e["cid"]] = None
                gaps.append("Lazio committee {0} page not read: {1}".format(e["cid"], str(exc)[:120]))
        sittings = pages[e["cid"]]
        if sittings is None:
            continue
        got = sittings.get((e["date"], e["time"]))
        if got is None:
            mid = "laz-{0}-{1}-{2}".format(e["cid"], e["date"], e["time"].replace(":", ""))
            got = [ra.item(e["date"], "", e["body"], e["time"], 1, mid,
                           url=LAZ_COMM.format(e["cid"]))]
        if got[0]["meeting_id"] not in read:
            items += got
            read.append(got[0]["meeting_id"])
    horizon = max([e["date"] for e in entries], default=None)
    return ra.RegionRead(items, _units(ctx, ok, read, horizon) if entries else
                         [ra.window(ctx.today, ctx.until)],
                         source="consiglio.regione.lazio.it agenda + committee pages",
                         note="{0} meeting(s) on the agenda; Aula orders of the day not read "
                              "(robots.txt)".format(len(entries)), gaps=gaps)


# --- Campania ------------------------------------------------------------------------

CAM = "https://www.cr.campania.it"
CAM_ODG = CAM + "/atti-e-documenti/DG-attivita/ordine-del-giorno-prossime-sedute"


def parse_cam_list(page):
    """[{date, title, url, id}] of the convened sittings."""
    out = []
    for row in re.findall(r'<li class="views-row[^"]*">(.*?)</li>', page or "", re.S):
        title = re.search(r'views-field-value">\s*<span class="field-content">(.*?)</span>', row, re.S)
        link = re.search(r'href="([^"]+)"[^>]*id="(\d+)"', row) or \
            re.search(r'href="([^"]+prendiDocumento[^"]*)"()', row)
        if not title:
            continue
        t = ra.one_line(ra.clean(title.group(1)))
        date = ra.find_date(t)
        if not date:
            continue
        label = t.split(":", 1)[1].strip() if ":" in t else ""
        out.append({"date": date, "title": label, "url": _html.unescape(link.group(1)) if link else None,
                    "id": (link.group(2) if link and link.group(2) else date)})
    return out


def parse_cam_convocation(text, sitting):
    """The points after 'con il seguente ordine del giorno:' ('a) ...',
    '1) ...', '1. ...')."""
    t = text or ""
    i = t.lower().rfind("seguente ordine del giorno")
    if i < 0:
        return []
    body = t[i:].split(":", 1)[1] if ":" in t[i:i + 80] else t[i:]
    tm = re.search(r"ore\s+(\d{1,2})[.:](\d\d)", t[max(0, i - 400):i])
    time = "{0}:{1}".format(tm.group(1), tm.group(2)) if tm else None
    parts = re.split(r"\n\s*(?=(?:\d{1,2}|[a-z])[\)\.]\s)", "\n" + body)
    items = []
    for p in parts:
        p = ra.one_line(p)
        m = re.match(r"^(?:\d{1,2}|[a-z])[\)\.]\s+(.+)$", p)
        if not m:
            continue
        what = re.split(r"\s+(?:Il Presidente|Massimiliano Manfredi)\b", m.group(1))[0]
        what = what.strip(" ;.")
        if len(what) > 8:
            items.append(ra.item(sitting["date"], what, "Consiglio regionale", time,
                                 len(items) + 1, "cam-" + sitting["id"], sitting["title"] or None,
                                 None, sitting["url"]))
    if not items:
        lead = ra.one_line(body)[:600].strip(" ;.")
        if len(lead) > 8:
            items.append(ra.item(sitting["date"], lead, "Consiglio regionale", time, 1,
                                 "cam-" + sitting["id"], sitting["title"] or None, None,
                                 sitting["url"]))
    return items


def read_cam(client, ctx):
    sittings = [s for s in parse_cam_list(_text(client, CAM_ODG, "cam-odg"))
                if ctx.in_window(s["date"])]
    items, read, ok, gaps, nopdf = [], [], True, [], False
    for s in sittings[:MAX_MEETINGS]:
        got = []
        if s["url"] and not ctx.out_of_time():
            try:
                text = pdf_text(client.get_bytes(s["url"], _feed(), "cam-conv-" + s["id"]))
            except FetchError as e:
                ok = False
                gaps.append("Campania convocation {0} not read: {1}".format(s["date"], str(e)[:120]))
                continue
            if text is None:
                nopdf = True
            else:
                got = parse_cam_convocation(text, s)
        if not got:
            got = [ra.item(s["date"], s["title"] if s["title"] and
                           not re.match(r"^seduta( ordinaria)?$", s["title"], re.I) else "",
                           "Consiglio regionale", None, 1, "cam-" + s["id"], url=s["url"])]
        items += got
        read.append("cam-" + s["id"])
    note = "{0} sitting(s) convened".format(len(sittings))
    if nopdf:
        note += "; pypdf not installed, convocations not read"
    return ra.RegionRead(items, [ra.window(ctx.today, ctx.until)] if ok else
                         [ra.meeting(m) for m in read],
                         source="cr.campania.it ordine del giorno prossime sedute",
                         note=note, gaps=gaps)


# --- Sicilia (ARS) ---------------------------------------------------------------------

ARS = "https://www.ars.sicilia.it"
ARS_PAGES = {"aula": ARS + "/agenda/lavori-aula", "commissione": ARS + "/agenda/sedute-commissioni"}
ARS_DAY = ARS + "/agenda/{0}/{1}"


def parse_ars_dates(page):
    """ISO dates with events, from the agenda page's Drupal settings."""
    m = re.search(r'drupal-settings-json">(.*?)</script>', page or "", re.S)
    if not m:
        return []
    try:
        ev = json.loads(json.loads(m.group(1))["agenda"]["eventi"])
    except (ValueError, KeyError, TypeError):
        return []
    out = []
    for e in ev:
        p = str(e.get("Date") or "").split(",")
        if len(p) == 3:
            d = ra.iso(p[2], p[1], p[0])
            if d:
                out.append(d)
    return sorted(set(out))


def parse_ars_day(fragment, date, kind):
    """The meetings of one day (the JSON's HTML fragment); cancelled ones
    ('disdetta', 'annullata', 'rinviata') are dropped."""
    out = []
    for li in re.findall(r'<li class="([a-z]+)">(.*?)</li>', fragment or "", re.S):
        cls, block = li
        stit = re.search(r'elenco_lavori_stit">(.*?)</span>', block, re.S)
        tit = re.search(r'elenco_lavori_tit">(.*?)</span>', block, re.S)
        ora = re.search(r'elenco_lavori_ora">\s*(?:ore\s*)?(\d{1,2}[:.]\d\d)?', block)
        label = re.search(r'elenco_lavori_label[^"]*">(.*?)</span>', block, re.S)
        link = re.search(r'href="([^"]+)"', block)
        state = ra.clean(label.group(1)).lower() if label else ""
        if re.search(r"disdett|annullat|rinviat|sconvocat", state):
            continue
        name = ra.one_line(ra.clean(tit.group(1))) if tit else ""
        if kind == "aula" or cls == "assemblea":
            body = "Assemblea (Aula)"
        else:
            body = name or (ra.clean(stit.group(1)) if stit else "Commissione")
        mid = "sic-" + (link.group(1).rstrip("/").rsplit("/", 1)[-1] if link else
                        "{0}-{1}".format(date, ra.slug(body, 30)))
        out.append(ra.item(date, "", body, ora.group(1).replace(".", ":") if ora and ora.group(1)
                           else None, 1, mid, detail=name if kind == "aula" else None,
                           url=link.group(1) if link else ARS_PAGES[kind]))
    return out


def read_sic(client, ctx):
    items, ok, gaps, days = [], True, [], 0
    for kind, url in ARS_PAGES.items():
        dates = [d for d in parse_ars_dates(_text(client, url, "sic-" + kind))
                 if ctx.in_window(d)]
        for d in dates[:20]:
            if ctx.out_of_time():
                ok = False
                break
            try:
                data = client.get_json(ARS_DAY.format(kind, d.replace("-", "")), _feed(),
                                       "sic-{0}-{1}".format(kind, d))
            except FetchError as e:
                ok = False
                gaps.append("ARS {0} {1} not read: {2}".format(kind, d, str(e)[:120]))
                continue
            days += 1
            items += parse_ars_day((data or {}).get("html") if isinstance(data, dict) else "",
                                   d, kind)
    return ra.RegionRead(items, [ra.window(ctx.today, ctx.until)] if ok else
                         [ra.meeting(i["meeting_id"]) for i in items],
                         source="ars.sicilia.it agenda calendar (per-day listings)",
                         note="{0} day(s) with meetings; orders of the day (PDF) not read".format(days),
                         gaps=gaps)


# --- Emilia-Romagna -----------------------------------------------------------------------

EMR_ICS = "https://www.assemblea.emr.it/agenda/ics_view"


def parse_ics(text):
    """[{summary, start, end, url, uid, description}] from an iCalendar
    file (folded lines unfolded)."""
    unfolded = re.sub(r"\r?\n[ \t]", "", text or "")
    out, cur = [], None
    for line in unfolded.splitlines():
        if line == "BEGIN:VEVENT":
            cur = {}
        elif line == "END:VEVENT":
            if cur is not None:
                out.append(cur)
            cur = None
        elif cur is not None and ":" in line:
            k, v = line.split(":", 1)
            k = k.split(";", 1)[0].upper()
            v = v.replace("\\,", ",").replace("\\;", ";").replace("\\n", "\n").replace("\\N", "\n")
            cur[{"SUMMARY": "summary", "DTSTART": "start", "DTEND": "end", "URL": "url",
                 "UID": "uid", "DESCRIPTION": "description"}.get(k, k.lower())] = v
    return out


_EMR_COMM = re.compile(r"\b((?:Commission[ei]|Commissioni congiunte|congiunta)[^,:;.]*?)"
                       r"(?:\s+in\s+|\s*[:,;.]|$)", re.I)


def emr_body(summary):
    """'Aula' for the Assembly's sittings, else the committee the summary
    names ('in Commissione Salute' -> 'Commissione Salute')."""
    s = summary or ""
    if re.search(r"\b(Aula|in Assemblea|seduta assembleare|Assemblea legislativa)\b", s, re.I) and \
            not re.search(r"\bCommission", s, re.I):
        return "Aula"
    m = re.search(r"\bCommission[ei]\s+(?:congiunt[ae]\s+)?([A-Za-zÀ-ÿ']{3,})", s)
    if m and m.group(1).lower() not in ("per", "della", "del", "di", "in"):
        return "Commissione " + m.group(1)[0].upper() + m.group(1)[1:]
    if re.search(r"commission", s, re.I):
        return "Commissione"
    return "Assemblea legislativa"


def read_emr(client, ctx):
    events = parse_ics(client.get_text(EMR_ICS, _feed(), "emr-ics", headers={"Accept": "text/calendar"}))
    items = []
    for e in events:
        start = e.get("start") or ""
        if len(start) < 8:
            continue
        date = ra.iso(start[6:8], start[4:6], start[:4])
        if not ctx.in_window(date):
            continue
        time = "{0}:{1}".format(start[9:11], start[11:13]) if len(start) >= 13 else None
        summary = ra.one_line(e.get("summary"))
        uid = (e.get("uid") or "").split("@")[0] or ra.slug(summary, 40)
        items.append(ra.item(date, summary, emr_body(summary), time, 1, "emr-" + uid,
                             ra.one_line(e.get("description")) or None, None, e.get("url")))
    return ra.RegionRead(items, [ra.window(ctx.today, ctx.until)],
                         source="assemblea.emr.it agenda (iCalendar)",
                         note="one item per agenda event; the summary names its business")


# --- Toscana --------------------------------------------------------------------------------

TOS = "https://www.consiglio.regione.toscana.it"
TOS_PROX = TOS + "/aula/prox-sedute.aspx"
TOS_ODG = TOS + "/default.aspx?nome=odg_seduta"


def parse_tos_calendar(page):
    """[(date, label)] of the programmed sittings."""
    out = []
    for line in ra.clean(page or "").splitlines():
        m = re.match(r"^(\d{1,2})\s+([a-zà-ù]+)\s+(\d{4})\s+(seduta\b.*)$", line.strip(), re.I)
        if m:
            d = ra.iso(m.group(1), m.group(2), m.group(3))
            if d:
                out.append((d, m.group(4)))
    return out


_TOS_KIND = re.compile(r"(?:^|\s)(Pd[a-z]|Prs|Mozione|Ris|Odg|Res)$")


def parse_tos_odg(page):
    """(date, time, [items]) of the next sitting's order of the day: one
    item per table row, the section heading (the committee that reports
    it, or 'Interrogazione a risposta immediata') as its detail."""
    p = page or ""
    head = re.search(r"<strong>\s*(\d{1,2}\s+[a-zà-ù]+\s+\d{4})\s*</strong>([^<]{0,120})", p, re.I)
    if not head:
        return None, None, []
    date = ra.find_date(head.group(1))
    tm = re.search(r"ore\s+(\d{1,2})[:.](\d\d)", head.group(2))
    time = "{0}:{1}".format(tm.group(1), tm.group(2)) if tm else None
    items = []
    for table in re.findall(r"<table[^>]*border=\"1\"[^>]*>(.*?)</table>", p[head.end():], re.S):
        rows = re.findall(r"<tr[^>]*>(.*?)</tr>", table, re.S)
        section, cols = None, None
        for r in rows:
            cells = [ra.one_line(ra.clean(c)) for c in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)]
            if not cells:
                continue
            if len(cells) == 1 or 'colspan' in r and not cols:
                section = cells[0]
                continue
            low = [c.lower() for c in cells]
            if "titolo" in low or "oggetto" in low:
                cols = low
                continue
            if not cols:
                continue
            # rows carry an extra leading cell (the date of the committee
            # vote) the header does not: read the cells by what they hold
            kind = next((_TOS_KIND.search(c).group(1) for c in cells if _TOS_KIND.search(c)), "")
            numi = next((i for i, c in enumerate(cells) if re.match(r"^\d{1,4}$", c)), None)
            num = cells[numi] if numi is not None else ""
            title = cells[numi + 1] if numi is not None and numi + 1 < len(cells) else ""
            if len(title) < 12:
                long_ = [c for c in cells if len(c) >= 12 and not _TOS_KIND.search(c)]
                title = long_[0] if long_ else ""
            if len(title) < 12:
                continue
            ref = " ".join(x for x in (kind, num) if x) or None
            business = title
            if section and re.match(r"^INTERROGAZION|^INTERPELLANZ|^MOZION|^RISOLUZION", section):
                business = "{0} n. {1}: {2}".format(section.split()[0].capitalize(), num, title) \
                    if num else title
            elif kind:
                business = "{0}: {1}".format(" ".join(x for x in (kind, num) if x), title)
            items.append(ra.item(date, business, "Consiglio regionale", time, len(items) + 1,
                                 "tos-" + (date or ""), section, ref, TOS_ODG))
    return date, time, items


def read_tos(client, ctx):
    cal = [c for c in parse_tos_calendar(_text(client, TOS_PROX, "tos-prox")) if ctx.in_window(c[0])]
    gaps = []
    try:
        odg_date, odg_time, odg = parse_tos_odg(_text(client, TOS_ODG, "tos-odg"))
    except FetchError as e:
        odg_date, odg = None, []
        gaps.append("Toscana order of the day not read: {0}".format(str(e)[:120]))
    items, seen = [], set()
    if odg_date and ctx.in_window(odg_date) and odg:
        items += odg
        seen.add(odg_date)
    for d, label in cal:
        if d in seen:
            continue
        seen.add(d)
        items.append(ra.item(d, "", "Consiglio regionale", None, 1, "tos-" + d, label, None, TOS_PROX))
    units = [ra.window(ctx.today, ctx.until)] if not gaps else [ra.meeting(i["meeting_id"])
                                                               for i in items if i["business"] == ""]
    return ra.RegionRead(items, units, source="consiglio.regione.toscana.it prossime sedute + odg",
                         note="{0} sitting(s) programmed".format(len(cal)), gaps=gaps)


# --- Marche ---------------------------------------------------------------------------------

MAR = "https://www.consiglio.marche.it/attivita/assemblea/sedute/"
MAR_INDEX = MAR + "index.php"
MAR_ODG = MAR + "odg.php?convocazione={0}"


def parse_mar_index(page):
    """[(convocazione id, date)] of the sittings on the index page."""
    out = []
    # the index prints 'NN del DD/MM/YYYY ... odg.php?convocazione=N' per sitting
    for m in re.finditer(r"(\d{1,2}/\d{1,2}/\d{4})(.{0,1500}?)odg\.php\?convocazione=(\d+)",
                         page or "", re.S):
        d = ra.find_date(m.group(1))
        if d and m.group(3) not in [c for c, _ in out] and d not in [x for _, x in out]:
            out.append((m.group(3), d))
    return out


_MAR_ACT = re.compile(r"^(?:n\.\s*\d|Propost|Mozion|Interrogazion|Interpellanz|Risoluzion|"
                      r"Relazion|Elezion|Nomin|Deliberazion|Comunicazion|Petizion|Parere|Atto|"
                      r"Question|Programma|Piano|Rendiconto|Bilancio|Assestamento|Ordine)", re.I)


def parse_mar_odg(page, cid):
    """Items of a convened sitting: one per act ('n. 472 a iniziativa del
    Consigliere ... «title»'), its section ('Interrogazioni', 'Proposte di
    legge') as detail."""
    text = ra.clean(re.sub(r"<script.*?</script>", "", page or "", flags=re.S))
    i = text.find("con il seguente ordine del giorno")
    if i < 0:
        return None, None, []
    lead = text[max(0, i - 400):i]
    date = ra.find_date(lead) or ra.find_date(text)
    tm = re.search(r"ore\s+(\d{1,2})[:.](\d\d)", lead)
    time = "{0}:{1}".format(tm.group(1), tm.group(2)) if tm else None
    body = text[i:].split(":", 1)[1] if ":" in text[i:i + 60] else text[i:]
    stop = re.search(r"\n(?:IL PRESIDENTE|Assemblea legislativa delle Marche\s*\n|Piazza Cavour|"
                     r"Via Tiziano 44)", body)
    if stop:
        body = body[:stop.start()]
    items, section = [], None
    for line in body.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.endswith(":") and not re.match(r"^n\.\s*\d", line) and len(line) < 120:
            section = line.rstrip(":").strip()
            continue
        for seg in re.split(r";\s*(?=n\.\s*\d)", line):
            seg = ra.one_line(seg).strip(" ;")
            if len(seg) < 12 or not re.match(_MAR_ACT, seg):
                continue
            ref = re.match(r"^((?:[A-Z][a-z]+\s+)?n\.\s*\d+)", seg)
            items.append(ra.item(date, seg, "Assemblea legislativa", time, len(items) + 1,
                                 "mar-" + cid, section, ref.group(1) if ref else None,
                                 MAR_ODG.format(cid)))
    return date, time, items


def read_mar(client, ctx):
    index = parse_mar_index(_text(client, MAR_INDEX, "mar-index", latin1=True))
    future = [(c, d) for c, d in index if ctx.in_window(d)]
    items, read, ok, gaps = [], [], True, []
    for cid, d in future[:6]:
        try:
            _, _, got = parse_mar_odg(_text(client, MAR_ODG.format(cid), "mar-odg-" + cid,
                                            latin1=True), cid)
        except FetchError as e:
            ok = False
            gaps.append("Marche order of the day {0} not read: {1}".format(cid, str(e)[:120]))
            continue
        items += [dict(i, dated=d) for i in got] or [
            ra.item(d, "", "Assemblea legislativa", None, 1, "mar-" + cid, url=MAR_ODG.format(cid))]
        read.append("mar-" + cid)
    return ra.RegionRead(items, [ra.window(ctx.today, ctx.until)] if ok else
                         [ra.meeting(m) for m in read],
                         source="consiglio.marche.it sedute (odg.php)",
                         note="{0} sitting(s) convened".format(len(future)), gaps=gaps)


# --- Provincia autonoma di Trento ------------------------------------------------------------

TN = "https://www.consiglio.provincia.tn.it"
TN_CONV = TN + "/attivita/convocazioni/Pages/Convocazioni-per-data.aspx"
_TN_ITEM = re.compile(r"<a href='(/_layouts/15/dispatcher/doc_dispatcher\.aspx\?app=conv&(?:amp;)?"
                      r"at_id=(\d+))' class='item convocazione-item[^']*'>(.*?)</a>", re.S)


def parse_tn(page):
    """[{date, time, body, at_id, url}] of the convocations listed."""
    out, seen = [], set()
    for path, at_id, block in _TN_ITEM.findall(page or ""):
        date = re.search(r"<span class='data'>(\d{1,2}/\d{1,2}/\d{4})</span>", block)
        body = re.search(r"<div class='h3'>(.*?)</div>", block, re.S)
        when = re.search(r"ore\s+(\d{1,2}[:.]\d\d)", block)
        if not date or not body:
            continue
        d = ra.find_date(date.group(1))
        t = when.group(1).replace(".", ":") if when else None
        b = re.sub(r"^XVII\s+", "", ra.one_line(ra.clean(body.group(1))))
        k = (d, t, b)
        if k in seen:
            continue
        seen.add(k)
        out.append({"date": d, "time": t, "body": b, "at_id": at_id,
                    "url": TN + _html.unescape(path)})
    return out


def read_tn(client, ctx):
    convs = [c for c in parse_tn(_text(client, TN_CONV, "tn-conv")) if ctx.in_window(c["date"])]
    items = [ra.item(c["date"], "", c["body"], c["time"], 1,
                     "tn-{0}-{1}".format(c["at_id"], (c["time"] or "").replace(":", "")),
                     url=c["url"]) for c in convs]
    return ra.RegionRead(items, [ra.window(ctx.today, ctx.until)],
                         source="consiglio.provincia.tn.it convocazioni per data",
                         note="{0} convocation(s); orders of the day loaded by script, "
                              "kept as booked slots".format(len(convs)))


# --- Calabria ----------------------------------------------------------------------------------

CAL = "https://www.consiglioregionale.calabria.it"
CAL_HOME = CAL + "/"


def parse_cal_home(page):
    """[url] of the committees' next sittings (VisualizzaOdG)."""
    out = []
    for href in re.findall(r'href="(/portale/Istituzione/[^"]*VisualizzaOdG\?[^"]+)"', page or ""):
        u = CAL + _html.unescape(href)
        if u not in out:
            out.append(u)
    return out


def parse_cal_odg(page, url):
    """Items of one sitting: '1) Proposta di Legge n.81/13^ ... recante:
    "..."'."""
    q = dict(re.findall(r"[?&]([A-Za-z]+)=([^&]*)", url))
    date = ra.find_date(q.get("DataSeduta", ""))
    time = q.get("OraSeduta") or None
    text = ra.clean(re.sub(r"<script.*?</script>", "", page or "", flags=re.S))
    head = re.search(r"(?:^|\n)([^\n]*(?:Commissione|Consiglio)[^\n]*)\nSeduta\s+del", text)
    body = head.group(1).strip() if head else ("Commissione " + q.get("Comm", "")).strip()
    body = body.split(" - ")[0] if " - " in body and len(body) > 80 else body
    i = text.find("Ordine del giorno")
    rest = text[i:] if i >= 0 else ""
    mid = "cal-{0}-{1}-{2}".format(ra.slug(q.get("Comm", "x"), 20), date, (time or "").replace(":", ""))
    items = []
    for m in re.finditer(r"\n(\d{1,2})\)\s*(.+)", rest):
        what = ra.one_line(m.group(2))
        what = re.sub(r"\s*-\s*Relatore:.*$", "", what)
        ref = re.search(r"\b(Proposta di (?:Legge|Provvedimento amministrativo|Deliberazione)"
                        r"[^\d]{0,6}n\.?\s*[\d/^]+)", what, re.I)
        items.append(ra.item(date, what, body, time, int(m.group(1)), mid, None,
                             ref.group(1) if ref else None, url))
    if not items and date:
        items = [ra.item(date, "", body, time, 1, mid, url=url)]
    return items


def read_cal(client, ctx):
    urls = parse_cal_home(_text(client, CAL_HOME, "cal-home"))
    items, read, ok, gaps = [], [], True, []
    for u in urls[:MAX_MEETINGS]:
        q = dict(re.findall(r"[?&]([A-Za-z]+)=([^&]*)", u))
        if not ctx.in_window(ra.find_date(q.get("DataSeduta", "")) or ""):
            continue
        try:
            got = parse_cal_odg(_text(client, u, "cal-odg-{0}-{1}".format(
                q.get("Comm", "x"), (q.get("DataSeduta") or "").replace("/", ""))), u)
        except FetchError as e:
            ok = False
            gaps.append("Calabria sitting {0} not read: {1}".format(u, str(e)[:120]))
            continue
        if got and got[0]["meeting_id"] not in read:
            items += got
            read.append(got[0]["meeting_id"])
    return ra.RegionRead(items, [ra.meeting(m) for m in read] if not ok else
                         [ra.window(ctx.today, max([i["dated"] for i in items], default=ctx.today))],
                         source="consiglioregionale.calabria.it committees' next sittings",
                         note="{0} sitting(s) linked; the Council's own sittings are not "
                              "listed there".format(len(read)), gaps=gaps)


# --- Abruzzo ---------------------------------------------------------------------------------

ABR = "https://www.consiglio.regione.abruzzo.it"
ABR_AGENDA = ABR + "/agenda-sedute-consiliari"


def parse_abr_list(page):
    """[{date, time, url, id}] of the convened sittings ('Calendario sedute')."""
    out = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", page or "", re.S):
        when = re.search(r'content="(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2})', row)
        if not when:
            continue
        pdf = re.search(r'href="([^"]+\.pdf)"[^>]*>\s*Ordine del giorno', row, re.I) or \
            re.search(r'href="([^"]+\.pdf)"', row, re.I)
        url = _html.unescape(pdf.group(1)) if pdf else None
        if url and url.startswith("/"):
            url = ABR + url
        out.append({"date": when.group(1), "time": when.group(2), "url": url,
                    "id": when.group(1).replace("-", "")})
    return out


def parse_abr_convocation(text, sitting):
    """The numbered points after 'con il seguente ordine del giorno:', then
    the resolutions listed under their own heading ('- Risoluzione n. ...')."""
    t = text or ""
    i = t.lower().find("seguente ordine del giorno")
    if i < 0:
        return []
    body = t[i:].split(":", 1)[1] if ":" in t[i:i + 80] else t[i:]
    body = re.split(r"\n\s*Cordiali saluti", body)[0]
    mid = "abr-" + sitting["id"]
    items, section = [], None
    for p in re.split(r"\n\s*(?=\d{1,2}\)\s|-\s|Risoluzioni iscritte)", "\n" + body):
        p = ra.one_line(p)
        if p.startswith("Risoluzioni iscritte"):
            section = p.rstrip(" :")
            continue
        m = re.match(r"^(?:\d{1,2}\)|-)\s+(.+)$", p)
        if not m:
            continue
        what = re.sub(r"\bn\s+\.\s*", "n. ", m.group(1)).strip(" ;.")
        ref = re.match(r"^((?:Progetto di legge|Provvedimento amministrativo|Risoluzione)"
                       r"\s+n\.\s*[\w/]+)", what, re.I)
        if len(what) > 8:
            items.append(ra.item(sitting["date"], what, "Consiglio regionale", sitting["time"],
                                 len(items) + 1, mid, section, ref.group(1) if ref else None,
                                 sitting["url"]))
    return items


def read_abr(client, ctx):
    sittings = [s for s in parse_abr_list(_text(client, ABR_AGENDA, "abr-agenda"))
                if ctx.in_window(s["date"])]
    items, read, ok, gaps, nopdf = [], [], True, [], False
    for s in sittings[:MAX_MEETINGS]:
        got = []
        if s["url"] and not ctx.out_of_time():
            try:
                text = pdf_text(client.get_bytes(s["url"], _feed(), "abr-conv-" + s["id"]))
            except FetchError as e:
                ok = False
                gaps.append("Abruzzo convocation {0} not read: {1}".format(s["date"], str(e)[:120]))
                continue
            if text is None:
                nopdf = True
            else:
                got = parse_abr_convocation(text, s)
        items += got or [ra.item(s["date"], "", "Consiglio regionale", s["time"], 1,
                                 "abr-" + s["id"], url=s["url"])]
        read.append("abr-" + s["id"])
    note = "{0} sitting(s) convened; read through the Italian in-country route".format(len(sittings))
    if nopdf:
        note += "; pypdf not installed, convocations not read"
    return ra.RegionRead(items, [ra.window(ctx.today, ctx.until)] if ok else
                         [ra.meeting(m) for m in read],
                         source="consiglio.regione.abruzzo.it calendario sedute + ordine del giorno",
                         note=note, gaps=gaps)


# --- Sardegna ----------------------------------------------------------------------------------

SAR = "https://www.consregsardegna.it"
SAR_AULA = SAR + "/xvii-legislatura/lavori/assemblea/convocazioni/"
SAR_COMM = SAR + "/xvii-legislatura/lavori/commissioni/convocazioni/"
SAR_MAX_WEEKS = 4
_SAR_WHEN = re.compile(r"(?:luned|marted|mercoled|gioved|venerd|sabato|domenica)\S*\s+"
                       r"(\d{1,2})\s*°?\s+([a-z]+)(?:\s+(\d{4}))?", re.I)
_SAR_TIME = re.compile(r"\bore\s+(\d{1,2})(?:[:.,](\d\d))?", re.I)
_SAR_MOVED = re.compile(r"\b(?:rinviat|posticipat|anticipat|differit|spostat)", re.I)
_SAR_OFF = re.compile(r"data da destinarsi|\b(?:annullat|sconvocat|revocat)", re.I)
_SAR_MORE = re.compile(r"\b(?:integra|modifica)", re.I)
_SAR_REF = re.compile(r"^((?:mozione|interpellanza|interrogazione|risoluzione|disegno di legge|"
                      r"proposta di legge(?: nazionale)?|testo unificato|documento|doc\.?|"
                      r"p\.?l\.?(?: ?stat\.?| ?/?naz\.?)?|pp\.ll\.|d\.?l\.?|p(?=/))"
                      r"\s*(?:n\.)?\s*/?\s*\d+[\w/-]*)", re.I)


def _sar_panels(page):
    """[(title, html)] of the page's accordion panels (SiteOrigin widgets)."""
    t = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", page or "", flags=re.S)
    out = []
    for block in re.split(r'class="sow-accordion-panel\s', t)[1:]:
        title = re.search(r'class="sow-accordion-title\b[^>]*>(.*?)</div>', block, re.S)
        if title:
            out.append((ra.one_line(ra.clean(title.group(1))), "\n".join(re.findall(
                r'class="siteorigin-widget-tinymce textwidget">(.*?)</div>', block, re.S))))
    return out


def _sar_whens(text, year):
    """[(date, time)] a notice names by weekday ('giovedì 17 dicembre 2026
    alle ore 15:30'); a protocol's date carries no weekday, so it is not
    one. A time with no date of its own ('nel pomeriggio, alle ore 15:30')
    gives (None, time)."""
    marks = [(m.start(), "d", ra.iso(m.group(1), m.group(2), m.group(3) or year))
             for m in _SAR_WHEN.finditer(text)]
    marks += [(m.start(), "t", "{0:02d}:{1}".format(int(m.group(1)), m.group(2) or "00"))
              for m in _SAR_TIME.finditer(text)]
    out = []
    for _, kind, value in sorted(marks):
        if kind == "d" and value:
            out.append([value, None])
        elif kind == "t" and out and out[-1][1] is None:
            out[-1][1] = value
        elif kind == "t":
            out.append([None, value])
    return [tuple(x) for x in out]


def _sar_tokens(fragment):
    """[('p' or 'li', text, href)] of a notice, in order."""
    out = []
    for tag, inner in re.findall(r"<(p|li)\b[^>]*>(.*?)(?=<(?:p|li|ol|ul)\b|</(?:p|li)>)",
                                 fragment or "", re.S):
        text = ra.one_line(ra.clean(inner))
        href = re.search(r'href="(https://www\.consregsardegna\.it/[^"]+)"', inner)
        if text and not text.startswith("Stampa questa convocazione"):
            out.append((tag, text, _html.unescape(href.group(1)) if href else None))
    return out


def _sar_drop(sittings, when):
    """Remove the sitting a notice cancels or moves; its points."""
    date, time = when
    hits = [k for k in sittings if k[0] == date and (time is None or k[1] == time)] or \
        [k for k in sittings if k[0] == date]
    points = [p for k in hits for p in sittings[k]]
    for k in hits:
        del sittings[k]
    return points


def sar_sittings(notices, year):
    """{(date, time): [(text, href)]} from notices, OLDEST first, each a
    token list: what stands once every later notice is applied."""
    out = {}
    for tokens in notices:
        cur, fresh, stop = None, True, False
        for tag, text, href in tokens:
            if tag == "p" and re.match(r"^\W*(?:\(|\.\.\.)", text):
                continue                                # '(Prot. n. ...)', the '...' rule
            whens = _sar_whens(text, year) if tag == "p" else []
            about = tag == "p" and re.search(
                r"convocat|prosegu|rinviat|posticipat|anticipat|annullat|sconvocat|revocat|"
                r"ordine del giorno|o\.d\.g", text, re.I)
            if not about:
                if cur is not None and not stop:
                    if fresh:
                        out[cur], fresh = [], False
                    out[cur].append((text, href))
                continue
            if _SAR_OFF.search(text):
                if whens:
                    _sar_drop(out, whens[0])
                else:                                   # a date misprinted: 'giovedì 265 novembre'
                    out.clear()
                cur, stop = None, True
                continue
            stop = False
            if _SAR_MOVED.search(text) and len(whens) > 1:
                old, new = whens[0], whens[-1]
                points = _sar_drop(out, old)
                cur, fresh = (new[0] or old[0], new[1]), True
                out[cur] = points
                continue
            if not whens:
                continue                                # 'al termine della seduta congiunta'
            dated = [w for w in whens if w[0]]
            # 'già convocata mercoledì 7 ottobre, proseguiranno mercoledì 14'
            date, time = dated[-1] if len(dated) > 1 and "prosegu" in text.lower() else whens[0]
            if date is None:
                if cur is None:
                    continue
                date = cur[0]
            cur, fresh = (date, time), True
            if _SAR_MORE.search(text):
                if cur not in out and re.search(r"già\s+convocat", text, re.I):
                    cur = next((k for k in out if k[0] == date), cur)
                # the Assembly reprints the whole order of business; a
                # committee's 'così integrato' lists only what is added
                fresh = "Consiglio regionale" in text or cur not in out
            out.setdefault(cur, [])
            if not out[cur] and "ordine del giorno" in text.lower():
                tail = re.search(r"con la (prosecuzione dell.ordine del giorno)", text, re.I)
                if tail:
                    out[cur] = [(tail.group(1).capitalize(), None)]
    return out


def _sar_items(sittings, body, url, ctx):
    items = []
    for (date, time), points in sorted(sittings.items(), key=lambda kv: (kv[0][0], kv[0][1] or "")):
        if not ctx.in_window(date):
            continue
        mid = "sar-{0}-{1}-{2}".format(ra.slug(body, 40), date, (time or "").replace(":", ""))
        if not points:
            items.append(ra.item(date, "", body, time, 1, mid, url=url))
        for n, (text, href) in enumerate(points, 1):
            ref = _SAR_REF.match(text)
            items.append(ra.item(date, text.rstrip(" ;."), body, time, n, mid, None,
                                 ref.group(1) if ref else None, href or url))
    return items


def parse_sar_aula(page, ctx):
    """Items of the Assembly's convened sittings."""
    notices, year = [], ctx.today[:4]
    for _, body in reversed(_sar_panels(page)):         # the page is newest first
        notices.append(_sar_tokens(body))
    return _sar_items(sar_sittings(notices, year), "Consiglio regionale", SAR_AULA, ctx)


def parse_sar_weeks(page, today):
    """[(url, last day)] of the committees' weekly pages not yet over."""
    out = []
    for href, label in re.findall(r'<a href="([^"]+/convocazione/[^"]+)"[^>]*>([^<]*settimanale[^<]*)</a>',
                                  page or ""):
        last = ra.find_date(re.split(r"[-–]", _html.unescape(label))[-1])
        url = _html.unescape(href)
        if last and last >= today and url.startswith(SAR) and url not in [u for u, _ in out]:
            out.append((url, last))
    return out


def parse_sar_week(page, url, ctx):
    """Items of one weekly page: a panel per committee, whose notices run
    newest first, divided by a '...' paragraph."""
    items = []
    year = re.findall(r"\d{4}", url)[-1]
    for title, body in _sar_panels(page):
        if "ommission" not in title and "iunta" not in title:
            continue
        notices, cur = [], []
        for token in _sar_tokens(body):
            if token[0] == "p" and token[1] == "...":
                notices.append(cur)
                cur = []
            else:
                cur.append(token)
        notices.append(cur)
        items += _sar_items(sar_sittings(reversed(notices), year), title, url, ctx)
    return items


def read_sar(client, ctx):
    items, gaps = [], []
    try:
        page = _text(client, SAR_AULA, "sar-aula")
        if not _sar_panels(page):
            gaps.append("Sardegna Assembly convocations: no panel on the page")
        items += parse_sar_aula(page, ctx)
    except FetchError as e:
        gaps.append("Sardegna Assembly convocations not read: {0}".format(str(e)[:120]))
    weeks = []
    try:
        page = _text(client, SAR_COMM, "sar-commissioni")
        weeks = parse_sar_weeks(page, ctx.today)[:SAR_MAX_WEEKS]
        if "settimanale" not in page:
            gaps.append("Sardegna committee convocations: no week listed on the page")
    except FetchError as e:
        if gaps:
            raise                                       # neither page: the region was not read
        gaps.append("Sardegna committee convocations not read: {0}".format(str(e)[:120]))
    for url, last in weeks:
        try:
            items += parse_sar_week(_text(client, url, "sar-settimana-" + last), url, ctx)
        except FetchError as e:
            gaps.append("Sardegna committees' week to {0} not read: {1}".format(last, str(e)[:120]))
    read = sorted({i["meeting_id"] for i in items})
    return ra.RegionRead(items, [ra.window(ctx.today, ctx.until)] if not gaps else
                         [ra.meeting(m) for m in read],
                         source="consregsardegna.it convocazioni (Assembly, committees' weekly)",
                         note="{0} sitting(s) convened".format(len(read)), gaps=gaps)


# --- Puglia -----------------------------------------------------------------------------------
# GIAC (11 December 2026): the convocations of the Assembly and of every
# committee, newest first, then a page per sitting with the acts down for it.
# A hearing's subject is only in the convocation's PDF: it is listed as a
# hearing. A postponed sitting ("Rinvio: Si") is left out.

PUG = "https://giac.consiglio.puglia.it/web/"
PUG_LISTS = (("odg", "Consiglio regionale"), ("comm/odg", None))
PUG_MAX_PAGES = 4


def parse_pug_list(page):
    """[(date, type, committee or None, sitting id, postponed)]."""
    out = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", page or "", re.S):
        link = re.search(r"/web/(?:comm/)?odg/view/(\d+)", row)
        cells = [ra.one_line(_html.unescape(re.sub(r"<[^>]+>", " ", c)))
                 for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        if not link or len(cells) < 5 or not ra.find_date(cells[0]):
            continue
        who = cells[2] if len(cells) > 5 else None
        out.append((ra.find_date(cells[0]), cells[1], who, link.group(1),
                    cells[-2].lower().startswith("s")))
    return out


def parse_pug_sitting(page):
    """(time, the committee's full name or None, [(act, kind, subject, url)])."""
    def field(name):
        m = re.search(r"<th[^>]*>\s*" + name + r"\s*</th>\s*<td[^>]*>(.*?)</td>", page or "", re.S)
        return ra.one_line(_html.unescape(re.sub(r"<[^>]+>", " ", m.group(1)))) if m else ""
    tm = re.search(r"(\d{1,2})[:.](\d\d)", field("Ora seduta"))
    acts = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", (page or "").partition("Atti iscritti")[2], re.S):
        act = re.search(r'href="([^"]*/web/timeline/\d+)"[^>]*>\s*(\d+)\s*<', row)
        cells = [ra.one_line(_html.unescape(re.sub(r"<[^>]+>", " ", c)))
                 for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)]
        if len(cells) < 4 or cells[0] == "#" or not cells[2]:
            continue
        acts.append((act.group(2) if act else None, cells[1], cells[2],
                     act.group(1) if act else None))
    return "{0}:{1}".format(*tm.groups()) if tm else None, field("Commissione") or None, acts


def read_pug(client, ctx):
    items, gaps, read = [], [], []
    for path, body in PUG_LISTS:
        rows = []
        for n in range(1, PUG_MAX_PAGES + 1):
            try:
                got = parse_pug_list(_text(client, PUG + path + ("?page={0}".format(n) if n > 1 else ""),
                                           "pug-{0}-p{1}".format(path.replace("/", "-"), n)))
            except FetchError as e:
                gaps.append("Puglia {0} list not read: {1}".format(path, str(e)[:120]))
                break
            if not got and n == 1:
                gaps.append("Puglia {0} list: no sitting on the page".format(path))
            rows += got
            if not got or got[-1][0] < ctx.today:
                break
        for date, what, who, sid, postponed in rows:
            if postponed or not ctx.in_window(date):
                continue
            where, mid = body or who, "pug-{0}-{1}".format(path.replace("/", "-"), sid)
            url = PUG + path + "/doc/" + sid
            try:
                time, full, acts = parse_pug_sitting(_text(client, url, mid))
            except FetchError as e:
                gaps.append("Puglia sitting {0} ({1}) not read: {2}".format(sid, date, str(e)[:120]))
                continue
            read.append(mid)
            where = full or where
            if not acts:
                items.append(ra.item(date, "", where, time, 1, mid, what, None, url))
            for n, (act, kind, subject, href) in enumerate(acts, 1):
                items.append(ra.item(date, subject, where, time, n, mid, None,
                                     "{0} n. {1}".format(kind, act) if act else None, href or url))
    return ra.RegionRead(items, [ra.window(ctx.today, ctx.until)] if not gaps else
                         [ra.meeting(m) for m in read],
                         source="giac.consiglio.puglia.it convocazioni (Assembly, committees)",
                         note="{0} sitting(s) convened".format(len(read)), gaps=gaps)


# --- Basilicata -------------------------------------------------------------------------------
# The Assembly's convocations in the council's acts database (11 December
# 2026). The list cuts each one short before the hour, so the sittings still
# to come are opened. The order of the day is an attached PDF behind another
# press of the form, and committees' convocations are not in the database:
# neither is read.

BAS_CONV = ("https://atticonsiglio.consiglio.basilicata.it/AD_Elenco_Atti_Segreteria_Commissioni"
            "?uff=segreteria&tipo=CON&leg=XII")


def parse_bas_list(page):
    """[(row, number, date, text)] of the convocations, newest first."""
    out = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", (page or "").partition("indice_elenco")[2], re.S):
        pick = re.search(r"Select\$(\d+)", row)
        cells = [ra.one_line(_html.unescape(re.sub(r"<[^>]+>", " ", c)))
                 for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        if pick and len(cells) >= 8:
            out.append((pick.group(1), cells[3], ra.find_date(cells[6].replace("°", "")), cells[6]))
    return out


def bas_form(page, pick):
    """The page's own form with one row's arrow pressed."""
    out = {}
    for tag in re.findall(r'<input type="hidden"[^>]*>', page or ""):
        name, value = re.search(r'name="([^"]*)"', tag), re.search(r'value="([^"]*)"', tag)
        if name:
            out[_html.unescape(name.group(1))] = _html.unescape(value.group(1)) if value else ""
    field = "ctl00$MainContent$"
    out.update({field + "DDLRisultati": "30", field + "DDLLegislatura": "2024 - 2029",
                field + "DDLStato": "", field + "TxtRicerca": "",
                "__EVENTTARGET": field + "GVElenco", "__EVENTARGUMENT": "Select$" + pick})
    return out


def parse_bas_detail(page):
    """(date, time, the notice's text) of an opened convocation."""
    m = re.search(r'id="MainContent_LblDettaglioOggetto"[^>]*>(.*?)</span>', page or "", re.S)
    text = ra.one_line(_html.unescape(re.sub(r"<[^>]+>", " ", m.group(1)))) if m else ""
    tm = re.search(r"\bore\s+(\d{1,2})[:.,](\d\d)", text)
    return (ra.find_date(text.replace("°", "")), "{0}:{1}".format(*tm.groups()) if tm else None, text)


def read_bas(client, ctx):
    items, gaps = [], []
    page = _text(client, BAS_CONV, "bas-convocazioni")
    rows = parse_bas_list(page)
    if not rows:
        gaps.append("Basilicata convocations: no row on the page")
    for pick, n, date, text in rows:
        if not date or not ctx.in_window(date):
            continue
        time = None
        try:
            d, time, full = parse_bas_detail(client.post_form(
                BAS_CONV, bas_form(page, pick), _feed(), "bas-convocazione-" + n))
            date, text = d or date, full or text
        except FetchError as e:
            gaps.append("Basilicata convocation {0} not opened: {1}".format(n, str(e)[:120]))
        items.append(ra.item(date, "", "Consiglio regionale", time, 1, "bas-" + n, text, None, BAS_CONV))
    return ra.RegionRead(items, [ra.window(ctx.today, ctx.until)] if not gaps else
                         [ra.meeting(i["meeting_id"]) for i in items],
                         source="atticonsiglio.consiglio.basilicata.it convocazioni (Assembly)",
                         note="{0} sitting(s) convened".format(len(items)), gaps=gaps)


# --- Valle d'Aosta -----------------------------------------------------------------------------
# The council's acts database (11 December 2026), on another host than its
# site, which answers nobody here. A month's calendar names each day's
# meeting; the meeting's page has the whole order of the day, once.

VDA = "https://wdd.consiglio.vda.it/consiglio/ilaweb20.nsf/"
VDA_MONTH = VDA + "Convocazioni.xsp/l:XVII/t:c/m:{0}"


def parse_vda_month(page, month):
    """[(date, time, meeting number, its address, what the calendar calls it)]."""
    out, day = [], None
    label = re.compile(r'<span style="display: inline-block; (?:width: (25|35)px; text-align: right|padding-left: 10px; )"'
                       r' class="xspTextLabel">([^<]*)</span>')
    for line in re.findall(r'<div style="width: 250px(.*?)</div>', page or "", re.S):
        spans = label.findall(line)
        if spans and spans[0][0] == "25":
            day = "{0}-{1}-{2:02d}".format(month[:4], month[4:], int(spans[0][1]))
        meeting = re.search(r'href="([^"]*/Convocazione\.xsp/([^"?]+)\?lang=it)"', line)
        if day and meeting:
            times = [t for w, t in spans if w == "35"]
            what = [t for w, t in spans if not w]
            out.append((day, times[0].lstrip("0") if times else None, meeting.group(2).replace("/", "-"),
                        meeting.group(1), _html.unescape(what[0]) if what else ""))
    return out


def parse_vda_odg(page):
    """[(business, reference or None)] of a meeting's order of the day."""
    out = []
    for row in re.findall(r"<tr>(.*?)</tr>", page or "", re.S):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
        if len(cells) != 3 or "descrizione-pto-odg" not in cells[1]:
            continue
        title, _, said = cells[1].partition('<div class="descrizione-pto-odg">')
        title, said = [ra.one_line(_html.unescape(re.sub(r"<[^>]+>", " ", x))) for x in (title, said)]
        if title:
            out.append((title, said.strip("()") or None))
    return out


def read_vda(client, ctx):
    items, gaps, seen = [], [], set()
    first, last = [int(d[:4]) * 12 + int(d[5:7]) - 1 for d in (ctx.today, ctx.until)]
    for month in ["{0}{1:02d}".format(m // 12, m % 12 + 1) for m in range(first, last + 1)]:
        page = _text(client, VDA_MONTH.format(month), "vda-calendario-" + month)
        if "xspTextLabel" not in (page or ""):
            gaps.append("Valle d'Aosta calendar {0}: no day on the page".format(month))
        for date, time, n, url, what in parse_vda_month(page, month):
            if not ctx.in_window(date):
                continue
            mid, rows = "vda-" + n, []
            if mid not in seen:
                try:
                    rows = parse_vda_odg(_text(client, url, "vda-convocazione-" + n))
                except FetchError as e:
                    gaps.append("Valle d'Aosta meeting {0} not opened: {1}".format(n, str(e)[:120]))
            else:                   # a later day of a sitting whose points are on its first
                mid += "-" + date
            seen.add("vda-" + n)
            for k, (business, ref) in enumerate(rows or [("", None)], 1):
                items.append(ra.item(date, business, "Consiglio regionale", time, k, mid, what, ref, url))
    meetings = sorted({i["meeting_id"] for i in items})
    return ra.RegionRead(items, [ra.window(ctx.today, ctx.until)] if not gaps else
                         [ra.meeting(m) for m in meetings],
                         source="wdd.consiglio.vda.it calendar of convocations (Assembly)",
                         note="{0} sitting day(s) convened".format(len(meetings)), gaps=gaps)


# --- Friuli Venezia Giulia ---------------------------------------------------------------------
# Two pages of convocations (11 December 2026), each row with its order of
# the day's PDF: the Assembly's, a form that answers a year at a time, and
# the committees', newest first. The form wants back the session cookie its
# page set, as any browser sends it.

FVG = "https://www.consiglio.regione.fvg.it/pagineinterne/Portale/Attivita/"
FVG_AULA = FVG + "AgendaConsiglio.aspx"
FVG_ORGANS = FVG + "CalendarioAltriOrgani.aspx"
FVG_FIELD = "ctl00$ContentPlaceHolder1$"


def fvg_year(page, year):
    """The form's fields that ask for the whole of a year; None when the
    page does not offer it (asking anyway answers an error)."""
    if 'value="{0}"'.format(year) not in (page or ""):
        return None
    out = {}
    for tag in re.findall(r"<input[^>]*>", page):
        name, value = re.search(r'name="([^"]*)"', tag), re.search(r'value="([^"]*)"', tag)
        if name and re.search(r'type="(?:hidden|text)"', tag):
            out[name.group(1)] = _html.unescape(value.group(1)) if value else ""
    leg = re.search(r'ddlLegislatura".*?<option[^>]*value="(\d+)"', page, re.S)
    out.update({"__EVENTTARGET": "", "__EVENTARGUMENT": "",
                FVG_FIELD + "ddlLegislatura": leg.group(1) if leg else "", FVG_FIELD + "ddlMese": "",
                FVG_FIELD + "ddlAnno": str(year), FVG_FIELD + "btnPetizioni": "ricerca"})
    return out


def parse_fvg_rows(page):
    """[(date, lines of the convocation, PDF address or None)]."""
    out = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", page or "", re.S):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
        day = re.match(r"\s*(\d\d)[.-](\d\d)[.-](\d{4})\s*$", cells[0]) if len(cells) > 2 else None
        if not day:
            continue
        lines = [ra.one_line(_html.unescape(re.sub(r"<[^>]+>", " ", p))) for p in re.split(r"<br\s*/?>", cells[1])]
        pdf = re.search(r"href='([^']+\.pdf)'", cells[2])
        out.append(("-".join(reversed(day.groups())), [x for x in lines if x],
                    pdf.group(1).replace("[", "%5B").replace("]", "%5D") if pdf else None))
    return out


def parse_fvg_odg(text):
    """[(business, reference or None)] of an order of the day: the Assembly's
    names each act between << >>, a committee's numbers its points."""
    t = (text or "").replace("\xa0", " ")
    start = re.search(r"ordine\s+del\s+giorno\s*:?", t, re.I)
    t = t[start.end():] if start else ""
    acts = re.findall(r"<<(.*?)>>(?:\s*\((\d[\w-]*)\))?", t, re.S)
    if acts:
        return [(ra.one_line(b), "n. " + n if n else None) for b, n in acts]
    t = re.split(r"IL SEGRETARIO|IL PRESIDENTE|Distinti saluti|Cordiali saluti", t)[0]
    return [(ra.one_line(p).rstrip(" ;."), None)
            for p in re.findall(r"(?ms)^\s*\d{1,2}\.\s+(.*?)(?=^\s*\d{1,2}\.\s|\Z)", t) if ra.one_line(p)]


def read_fvg(client, ctx):
    items, gaps, read, rows = [], [], [], []
    start = _text(client, FVG_AULA, "fvg-aula")
    cookies = "; ".join(c.split(";", 1)[0] for c in getattr(client, "last_set_cookies", None) or [])
    for year in range(int(ctx.today[:4]), int(ctx.until[:4]) + 1):
        form = fvg_year(start, year)
        if form:
            rows += parse_fvg_rows(client.post_form(FVG_AULA, form, _feed(), "fvg-aula-{0}".format(year),
                                                    archive=True, headers={"Cookie": cookies} if cookies else None))
    if not rows:                          # the page as it opens: this month's
        rows = parse_fvg_rows(start)
        gaps.append("Friuli Venezia Giulia Assembly: the year not given, this month's sittings only")
    try:
        organs = parse_fvg_rows(_text(client, FVG_ORGANS, "fvg-organi"))
        if not organs:
            gaps.append("Friuli Venezia Giulia committees: no sitting on the page")
        rows += organs
    except FetchError as e:
        gaps.append("Friuli Venezia Giulia committees not read: {0}".format(str(e)[:120]))
    for date, lines, pdf in rows:
        if not ctx.in_window(date) or len(lines) < 2 or \
                re.search(r"annullat|rinviat|sconvocat", " ".join(lines), re.I):
            continue
        tm = re.search(r"ore:?\s*(\d{1,2})[.:](\d\d)", lines[0], re.I)
        aula = lines[1] == "CONSIGLIO REGIONALE"
        body = "Consiglio regionale" if aula else re.sub(
            r"COMMISSIONE PERMANENTE( INTEGRATA)?", lambda m: "Commissione permanente" + (m.group(1) or "").lower(), lines[1])
        mid = "fvg-" + (re.search(r"([\d_]+)\.pdf$", pdf).group(1).strip("_") if pdf and re.search(r"\d\.pdf$", pdf)
                        else date + "-" + ra.slug(lines[1], 20))
        mid += "-" + date
        acts = []
        if pdf and ctx.out_of_time():
            gaps.append("Friuli Venezia Giulia {0} {1}: time budget spent".format(body, date))
            continue
        if pdf:
            try:
                acts = parse_fvg_odg(pdf_text(client.get_bytes(pdf, _feed(), mid)))
            except FetchError as e:
                gaps.append("Friuli Venezia Giulia order of the day {0} not read: {1}".format(date, str(e)[:120]))
        read.append(mid)
        url = pdf or (FVG_AULA if aula else FVG_ORGANS)
        time = "{0}:{1}".format(*tm.groups()) if tm else None
        detail = ra.one_line(" ".join([lines[0]] + lines[2:]))
        for n, (business, ref) in enumerate(acts or [("", None)], 1):
            items.append(ra.item(date, business, body, time, n, mid, detail, ref, url))
    return ra.RegionRead(items, [ra.window(ctx.today, ctx.until)] if not gaps else
                         [ra.meeting(m) for m in read],
                         source="consiglio.regione.fvg.it convocations (Assembly, committees) + PDFs",
                         note="{0} sitting(s) convened".format(len(read)), gaps=gaps)


# --- Lombardia --------------------------------------------------------------------------------
# The calendar of sittings (11 December 2026). The 'agenda' page asks the
# portal's own search for the meetings between two instants (agenda.js) and
# draws what comes back, as here: one JSON reply, the Assembly and every
# committee, each with its order of the day's PDF when out. The search's
# address is built from the page, never written down: the portal signs it.

LOM = "https://www.consiglio.regione.lombardia.it"
LOM_AGENDA = LOM + "/wps/portal/crl/home/attivita/lavori-dell-assemblea/agenda"
LOM_ACTS = (r"PDL|PLP|PDA|PAR|REL|RIS|MOZ|ITL|INP|PRE|COM|DOC|PET|RICO")


def lom_search(page, today, until):
    """The address of the calendar's search, or None."""
    base = re.search(r'<base href="([^"]+)"', page or "")
    call = re.search(r'id="ajax_crl_search_call">\s*([^<\s]+)\s*<', page or "")
    if not base or not call:
        return None

    def ms(day, extra=0):
        d = datetime.date.fromisoformat(day) + datetime.timedelta(days=extra)
        return int(datetime.datetime(d.year, d.month, d.day, tzinfo=ROME).timestamp() * 1000)
    return (_html.unescape(base.group(1)) + _html.unescape(call.group(1)) +
            "?tipo_ricerca=riunione&data_inizio={0}&data_fine={1}&calendar=true".format(
                ms(today), ms(until, 1) - 1))


def lom_meeting(r):
    """{date, time, body, what, id, url, pdfs} of one meeting found."""
    when = datetime.datetime.fromtimestamp(int(r["data"]) / 1000, ROME)
    committee = r.get("tipologiacommissione") or ""
    parts = (r.get("tipologiaorgano") or committee).split(";")
    label = parts[-1].split(":")[1] if parts[-1].count(":") >= 2 else ""
    label = re.sub(r"^\d+\s*-?\s*", "", label).strip()
    if committee and not r.get("tipologiaorgano"):
        body = "Commissione " + label
        url = LOM + r["link"].rpartition("/")[0] if r.get("link") else LOM_AGENDA
    else:
        body, url = ("Consiglio regionale" if label == "Assemblea" else label), LOM_AGENDA
    return {"date": when.date().isoformat(), "time": when.strftime("%H:%M"), "body": body, "url": url,
            "what": ra.one_line(_html.unescape(r.get("tipologiariunione") or "")), "id": r["id"][:8],
            "pdfs": [LOM + o["File"] for o in r.get("odgcorrelati") or [] if o.get("File")]}


def parse_lom_odg(text):
    """[(business, reference)] of an order of the day's text: the acts it
    names with their titles, else the subject of the hearing."""
    t = re.sub(r"[ \t\xa0]*\n[ \t\xa0]*", "\n", text or "")
    out, seen = [], set()
    for m in re.finditer(r"^(?:\d{1,2}\s+)?(?P<kind>" + LOM_ACTS + r") N\. ?(?P<n>\d+)(?P<rest>[^\n]*)\n"
                         r"\s*[\"“](?P<title>.*?)(?=\n(?:Atto di iniziativa|Assegnazione|REFERENTE|RELATORE|"
                         r"Abbinat|Data Scadenza)|\n\n|\Z)", t, re.S | re.M):
        ref = "{0} n. {1}".format(m.group("kind"), m.group("n"))
        if ref in seen:
            continue
        seen.add(ref)
        out.append((ra.one_line(m.group("title")).strip('"“” .'), ref))
    if out:
        return out
    m = re.search(r"^(Audizion[ei]\s+(?:in merito|relativ|su|con|di|del)\b.*?)(?=\n\s*\n|[➢•]|\Z)", t, re.S | re.M)
    return [(ra.one_line(m.group(1))[:600].rstrip(" :"), None)] if m else []


def read_lom(client, ctx):
    url = lom_search(_text(client, LOM_AGENDA, "lom-agenda"), ctx.today, ctx.until)
    if not url:
        raise ValueError("Lombardia: the agenda page names no search")
    reply = json.loads(_text(client, url, "lom-riunioni"))
    found = reply["risultati"]
    items, gaps, n_odg = [], [], 0
    if reply.get("availableResults") not in (None, len(found)):
        gaps.append("Lombardia calendar: {0} of {1} meetings given".format(
            len(found), reply["availableResults"]))
    for m in [lom_meeting(r) for r in found]:
        if not ctx.in_window(m["date"]):
            continue
        if m["pdfs"] and ctx.out_of_time():
            gaps.append("Lombardia {0} {1}: time budget spent before its order of the day".format(
                m["body"], m["date"]))
            continue
        acts = []
        for pdf in m["pdfs"]:
            for attempt in (1, 2):    # some answer 404 once, some always: the meeting stands
                try:
                    blob = client.get_bytes(pdf, _feed(), "lom-odg-" + m["id"])
                except FetchError:
                    continue
                m["url"] = pdf
                acts += [(b, ref, pdf) for b, ref in parse_lom_odg(pdf_text(blob))]
                break
        n_odg += bool(acts)
        mid = "lom-" + m["id"]
        if not acts:
            items.append(ra.item(m["date"], "", m["body"], m["time"], 1, mid, m["what"], None, m["url"]))
        for n, (business, ref, pdf) in enumerate(acts, 1):
            items.append(ra.item(m["date"], business, m["body"], m["time"], n, mid, m["what"], ref, pdf))
    return ra.RegionRead(items, [ra.window(ctx.today, ctx.until)] if not gaps else
                         [ra.meeting(i["meeting_id"]) for i in items],
                         source="consiglio.regione.lombardia.it calendar of sittings + order-of-the-day PDFs",
                         note="{0} meeting(s), {1} with an order of the day".format(
                             len({i["meeting_id"] for i in items}), n_odg), gaps=gaps)


REGIONS = {
    "lom": ra.region("Lombardia", reader=read_lom),
    "laz": ra.region("Lazio", reader=read_laz),
    "cam": ra.region("Campania", reader=read_cam),
    "sic": ra.region("Sicilia (ARS)", reader=read_sic),
    "ven": ra.region("Veneto", status="blocked",
                     note="consiglioveneto.it answers 403 (Akamai) to every request, "
                          "robots.txt included (16 October 2026); never bypassed"),
    "emr": ra.region("Emilia-Romagna", reader=read_emr),
    "pie": ra.region("Piemonte", status="no-route",
                     note="www.cr.piemonte.it/cms/prossime-sedute lists the sittings, but the "
                          "host leaves most connections unanswered (it served five requests on "
                          "10 December 2026, then almost none) and drops the Italian route's. "
                          "Its bills are read from arianna.cr.piemonte.it (tools/it_regions.py)"),
    "pug": ra.region("Puglia", reader=read_pug),
    "tos": ra.region("Toscana", reader=read_tos),
    "cal": ra.region("Calabria", reader=read_cal),
    "sar": ra.region("Sardegna", reader=read_sar),
    "lig": ra.region("Liguria", status="no-route",
                     note="consiglio.liguria.it did not answer (connection failed, 16 October "
                          "2026); the council's pages inside regione.liguria.it carry news, "
                          "no agenda list"),
    "mar": ra.region("Marche", reader=read_mar),
    "abr": ra.region("Abruzzo", reader=read_abr),
    "fvg": ra.region("Friuli Venezia Giulia", reader=read_fvg),
    "tn": ra.region("Provincia autonoma di Trento", reader=read_tn),
    # The data API probed 23 October 2026 (Chris, 'source the data where we
    # are short'): the shell's script (shp.js) reads the sitting calendar
    # ('appointment_item', category 'landtag') from the Kontent.ai delivery
    # API, deliver.kontent.ai/<project>/items, whose robots.txt disallows it;
    # its other API (api-idap.landtag-bz.org/ws.php, POST) searches acts, not
    # sittings.
    "bz": ra.region("Provincia autonoma di Bolzano (Südtiroler Landtag)", status="blocked",
                    note="consiglio-bz.org is a JavaScript shell whose sitting calendar comes from "
                         "deliver.kontent.ai (the CMS's delivery API), and that host's robots.txt "
                         "disallows it (23 October 2026)"),
    "taa": ra.region("Trentino-Alto Adige (Consiglio regionale)", status="no-route",
                     note="consiglio.regione.taa.it: few sittings, robots.txt disallows "
                          "/api/; no agenda page found"),
    "umb": ra.region("Umbria", status="no-route",
                     note="alumbria.it now answers (it timed out on 12 October); its "
                          "'odg-assemblea' and 'convocazioni-assemblea' are an Angular app "
                          "(acta.alumbria.it) with no server-rendered list; the home page "
                          "shows only the next four days' events"),
    "bas": ra.region("Basilicata", reader=read_bas),
    "mol": ra.region("Molise", status="no-route",
                     note="consiglio.regione.molise.it answers HTTP 500 (16 October 2026; a "
                          "self-signed certificate on 12 October)"),
    "vda": ra.region("Valle d'Aosta", reader=read_vda),
}
