"""Italy: the Camera's calendar of the Assembly's work.

Neither SPARQL endpoint carries the forward agenda (docs/italy-scope.md).
The Camera publishes its monthly calendar, set by the conference of group
leaders and updated through the month ('Calendario n. 43 ottobre',
'Aggiornamento del Calendario n. 42'), as HTML: the agenda page lists the
calendars, newest first, and each one is served whole by
`/leg19/proxy19/calendari_assemblea?file=<id>`. Measured 10 October 2026:
the October calendar, 106 KB, every day from 5 to 30 October, each item
linking the Atto Camera it takes ('n. 2830' -> '19/C.2830').

camera.it answers "format json not implemented yet" to the default
Accept header, so these requests send Accept: text/html.

The Senate's calendar is not read: senato.it refuses us
(docs/italy-scope.md).

COMMITTEE CONVOCATIONS (20 October 2026, branch parity-committees, UK-parity
package 5). The agenda page's weekly tab (`/leg19/76?active_tab_3806=3811`,
`&date=DD-MM-YYYY` for another week) is a grid of the permanent committees
(and the giunte and bicameral bodies the Camera hosts) by day, each cell
linking that day's convocation, `/leg19/1099?submit1=invia&slAnnoMese=
YYYYMM&slGiorno=DD&shadow_organo_parlamentare=<organ>`. A convocation is a
table: the day ("Mercoledì 21 ottobre 2026"), then per slot its time ("Ore
9.15", "Al termine") and its sede ("SEDE REFERENTE", "SEDE CONSULTIVA",
"AUDIZIONI INFORMALI", "COMITATO DEI NOVE") and under it one row per
business, linking the Atto Camera it examines (the same links as the
calendar: '19/C.2576'). One point per business row, dated and timed, the
sede as its status. Measured 20 October 2026: this week's grid linked 50
convocations; the next week's fills from its Friday. This week and the next
are read (2 grid pages and one page per convocation from today on, at most
MAX_CONVOCATIONS); a convocation that cannot be read is a gap.
"""

from __future__ import annotations

import datetime
import html
import re

from src import agenda
from src.http import FetchError

CC = "it"
SOURCE = "the Camera's calendar of the Assembly's work"
BILLS = ("it_bills", "bill_key", "title")
FEED = "it-agenda"
LEG = 19
HOST = "https://www.camera.it"
INDEX = HOST + "/leg{0}/76?active_tab_3806=4184".format(LEG)
CALENDAR = HOST + "/leg{0}/proxy19/calendari_assemblea?file={{0}}".format(LEG)
ACCEPT = {"Accept": "text/html,application/xhtml+xml"}
WEEK = HOST + "/leg{0}/76?active_tab_3806=3811".format(LEG)
CONVOCATION = HOST + "/leg{0}/".format(LEG)
MAX_CONVOCATIONS = 120
MONTHS = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto",
          "settembre", "ottobre", "novembre", "dicembre")

OPTION = re.compile(r'<option[^>]*value="([^"]+)"[^>]*>([^<]*)</option>')
ROW = re.compile(r'(?s)<td class="ventiX100">(.*?)</td>\s*<td class="ottantaX100">(.*?)</td>')
PARA = re.compile(r"(?s)<p[^>]*>(.*?)</p>")
ATTO = re.compile(r"tipoDoc=pdl&(?:amp;)?idDocumento=([0-9]+(?:-[A-Z]+)?)")
DAY = re.compile(r"\b(\d{1,2})\b")
YEAR = re.compile(r"\((?:\w+)\s+(\d{4})\)")


def text_of(fragment):
    t = re.sub(r"<[^>]+>", " ", fragment or "")
    return " ".join(html.unescape(t).replace("​", "").replace(" ", " ").split())


def calendars(index_html):
    """[(file id, label)] from the agenda page, as listed (newest first)."""
    return [(v, " ".join(html.unescape(t).split())) for v, t in OPTION.findall(index_html or "")
            if v.startswith(("comunicazioni.", "lavori."))]


CONV_LINK = re.compile(r'href="(1099\?submit1=invia&(?:amp;)?slAnnoMese=(\d{4})(\d{2})&(?:amp;)?'
                       r'slGiorno=(\d{2})&(?:amp;)?shadow_organo_parlamentare=(\d+))"')
ORGAN = re.compile(r'href="99\?shadow_organo_parlamentare=(\d+)">([^<]+)</a>')
TR = re.compile(r"(?s)<tr>(.*?)</tr>")
TD = re.compile(r'(?s)<td([^>]*)>(.*?)</td>')
CONV_HEAD = re.compile(r"(?s)Convocazione d\w*\s+(.*?)</strong>(?:[^<]*</t[hd]>\s*<br>\s*<em>(.*?)</em>)?")
DAY_TEXT = re.compile(r"(\d{1,2})\s+(" + "|".join(MONTHS) + r")\s+(\d{4})", re.I)


def week_links(page, today):
    """[(url, date, organ id)] for the convocations a week's grid links, from
    `today` on, in the grid's order."""
    out, seen = [], set()
    for path, y, m, d, organ in CONV_LINK.findall(page or ""):
        date = "{0}-{1}-{2}".format(y, m, d)
        url = CONVOCATION + html.unescape(path)
        if date >= today and url not in seen:
            seen.add(url)
            out.append((url, date, organ))
    return out


def organ_names(page):
    """{organ id: 'XII Affari sociali'} from a week's grid."""
    return {k: " ".join(html.unescape(v).split()) for k, v in ORGAN.findall(page or "")
            if v.strip()}


def parse_convocation(page, url, organ=None, name=None):
    """Points from one committee's convocation for one day."""
    m = re.search(r'(?s)<table class="tabellaXHTML".*?</table>', page or "")
    if not m:
        return []
    table = m.group(0)
    head = CONV_HEAD.search(table)
    body = name or "Commissione"
    if head:
        sub = text_of(head.group(2) or "").strip("() ")
        body = text_of(head.group(1)) + (" ({0})".format(sub.title()) if sub else "")
    date = None
    day = re.search(r'(?s)class="dataconvocazione"[^>]*>(.*?)</td>', table)
    if day:
        got = DAY_TEXT.search(text_of(day.group(1)))
        if got:
            date = datetime.date(int(got.group(3)), MONTHS.index(got.group(2).lower()) + 1,
                                 int(got.group(1))).isoformat()
    out, slot_time, sede, n = [], None, None, 0
    for row in TR.findall(table):
        cells = TD.findall(row)
        if len(cells) == 2 and 'cellsx' in cells[0][0] and 'cellsx' in cells[1][0]:
            when = text_of(cells[0][1])
            if when:
                t = re.match(r"(?i)ore\s+(\d{1,2})(?:[.,:](\d{2}))?", when)
                slot_time = "{0:02d}:{1}".format(int(t.group(1)), t.group(2) or "00") if t else None
            sede = text_of(cells[1][1]) or sede
            continue
        if len(cells) == 2 and 'celldx' in cells[1][0]:
            title = text_of(cells[1][1]).lstrip("- ").strip()
            if not title:
                continue
            n += 1
            refs = ["{0}/C.{1}".format(LEG, a) for a in ATTO.findall(cells[1][1])]
            out.append(agenda.point("comm-{0}-{1}-{2}".format(organ or "x", date, n), date,
                                    title, "Camera, " + body, "committee", slot_time,
                                    refs=refs, url=url,
                                    status=sede.capitalize() if sede else None))
    return out


def committee_points(client, today, end, log=print):
    """(points, gaps) from this week's and next week's convocations."""
    points, gaps, links, names = [], [], [], {}
    start = datetime.date.fromisoformat(today)
    for i, week in enumerate((start, start + datetime.timedelta(days=7))):
        url = WEEK if i == 0 else WEEK + "&date={0}".format(week.strftime("%d-%m-%Y"))
        try:
            page = client.get_text(url, FEED, "settimana-{0}".format(week.isoformat()),
                                   headers=ACCEPT)
        except FetchError as exc:
            gaps.append("committee week of {0} unreadable: {1}".format(week, str(exc)[:100]))
            continue
        names.update(organ_names(page))
        links += [l for l in week_links(page, today) if l[1] <= end and l not in links]
    for url, date, organ in links[:MAX_CONVOCATIONS]:
        try:
            page = client.get_text(url, FEED, "convocazione-{0}-{1}".format(organ, date),
                                   headers=ACCEPT)
        except FetchError as exc:
            gaps.append("convocation {0} {1} unreadable: {2}".format(organ, date,
                                                                     str(exc)[:80]))
            continue
        points += [p for p in parse_convocation(page, url, organ, names.get(organ))
                   if p["date"]]
    if len(links) > MAX_CONVOCATIONS:
        gaps.append("{0} convocations linked, {1} read".format(len(links), MAX_CONVOCATIONS))
    return points, gaps


def heading_date(text, year):
    """'Martedì 13 (ore 9-13,30 ...) e mercoledì 14 ottobre' -> the first day,
    with the month named in the heading."""
    low = text.lower()
    month = next((i + 1 for i, m in enumerate(MONTHS) if m in low), None)
    day = DAY.search(low)
    if not month or not day:
        return None
    try:
        return datetime.date(year, month, int(day.group(1))).isoformat()
    except ValueError:
        return None


def parse(page, cal_id, year=None):
    """Points from one calendar."""
    if year is None:
        m = YEAR.search(text_of(page[:3000]))
        year = int(m.group(1)) if m else datetime.date.today().year
    out = []
    for i, (head, cell) in enumerate(ROW.findall(page or ""), 1):
        head_text = text_of(head)
        date = heading_date(head_text, year)
        when = re.search(r"\((?:ore\s*)?([^)]*)\)", head_text)
        for j, para in enumerate(PARA.findall(cell), 1):
            title = text_of(para)
            if not title:
                continue
            refs = ["{0}/C.{1}".format(LEG, n) for n in ATTO.findall(para)]
            out.append(agenda.point("{0}-{1}-{2}".format(cal_id.split(".")[-1], i, j), date,
                                    title,
                                    "Camera, Assembly", "plenary",
                                    detail=head_text if when else None, refs=refs,
                                    url=CALENDAR.format(cal_id)))
    return out


def assembly_points(client, today, end):
    """(points, label, gaps) from the newest Assembly calendar."""
    try:
        index = client.get_text(INDEX, FEED, "calendari-{0}".format(today), headers=ACCEPT)
    except FetchError as exc:
        return [], None, ["calendar list unreadable: {0}".format(str(exc)[:120])]
    cals = calendars(index)
    if not cals:
        return [], None, ["the agenda page lists no calendar"]
    cal_id, label = cals[0]
    try:
        page = client.get_text(CALENDAR.format(cal_id), FEED, "calendario-" + cal_id,
                               headers=ACCEPT)
    except FetchError as exc:
        return [], label, ["calendar {0} unreadable: {1}".format(cal_id, str(exc)[:100])]
    return ([p for p in parse(page, cal_id) if p["date"] and today <= p["date"] <= end],
            label, [])


def fetch(client, today, days, log=print):
    end = (datetime.date.fromisoformat(today) + datetime.timedelta(days=days)).isoformat()
    points, label, gaps = assembly_points(client, today, end)
    cmte, cgaps = committee_points(client, today, end, log)
    dates = sorted(p["date"] for p in points)
    note = "From {0}".format(label) if label else "The Assembly calendar was not read"
    if label and not points:
        note += "; nothing in it from today on (the next month's calendar is set at its start)"
    note += "; {0} committee business item(s) convened".format(len(cmte))
    return agenda.fetched(points + cmte, next_sitting=dates[0] if dates else None, note=note,
                          gaps=gaps + cgaps)
