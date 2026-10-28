"""Germany: the Bundestag's plenary agenda for the coming sitting week and
its committees' Tagesordnungen, in the shared agenda table (src/agenda.py).

Added 16 October 2026 (branch de-ca-gaps) so the daily sweep
(src/country_day_sweep.py) can read the Bundestag's agenda the way it reads
the other countries'. The German edition's own committee table (de_agenda,
tools/de_agenda.py) is left as it is; this module writes only
country_agenda rows with cc 'de'.

TWO SOURCES, both on www.bundestag.de and both allowed by its robots.txt
(checked 16 October 2026: /xml/, /includes/, /apps/ and one blob are
disallowed; /resource/blob/ and /static/appdata/includes/rss/ are not), asked
at run time through the robots guard:

  * PLENARY: "Tagesordnung komplett kommende Woche", a PDF at a fixed address
    (/resource/blob/473450/Tagesordnung-komplett-kommende-Woche.pdf, 550 KB,
    21 pages for the sitting week of 14 to 16 October 2026). Its header names
    each sitting and its day ("101. Sitzung des Deutschen Bundestages am
    Mittwoch, dem 14. Oktober 2026"); each point carries a day marker in the
    left column ("Mi.", "Do.", "Fr."), its number ("4.", "11. a)", "ZP 3"),
    its words and the Drucksachen it takes ("Drucksache 21/8412"). Points
    marked "wird abgesetzt" keep that word as their status. The PDF is real
    text (pypdf); the parser is a pure function over that text.
  * THE FOLLOWING WEEK: the Tagesordnungen RSS lists the next sitting week's
    full plenary agenda too ("Parlament: Tagesordnung komplett (104. - 106.
    Sitzung)"), a PDF of the same shape, read the same way.
  * COMMITTEES: the Tagesordnungen RSS (the feed tools/de_agenda.py reads),
    one point per committee sitting, dated by the SITTING DATE printed in its
    title ("31. Sitzung am Mittwoch, den 14. Oktober 2026, 9.30 Uhr"), not
    the feed's publication stamp; classified on the agenda PDF's text, read
    for the sittings inside the window only (at most MAX_PDFS).

  * THE SITTING WEEKS (19 October 2026): the Bundestag's Sitzungskalender
    for the year (www.bundestag.de/parlament/plenum/sitzungskalender, which
    links each year's page, e.g. /bt2026-1084980: "Oktober 05.10. -
    09.10.2026 12.10. - 16.10.2026 November 02.11. - 06.11.2026 ..."), two
    requests. In a week that is not a sitting week the "kommende Woche" PDF
    answers HTTP 400 (measured 19 October 2026, between the sitting weeks of
    12-16 October and 2-6 November); the calendar says so, so that is a note
    ("not a sitting week; the next is 2 to 6 November"), not a gap. A 400 in
    a week the calendar lists as sitting stays a gap.

THE BUNDESRAT (20 October 2026, branch gaps-europe). Its plenary calendar and
each sitting's Tagesordnung, from www.bundesrat.de (robots.txt disallows
/SiteGlobals/ except the RSS feeds, /DE/Service/ and /EN/Service/; the paths
read here are allowed; Crawl-delay 30, which the guard honours, so the step
costs about a minute: two or three requests):

  * CALENDAR: /DE/plenum/to-plenum/to-plenum-node.html lists every sitting
    of this year and next (date, 09:30, its number once held) and links the
    "Tagesordnung aktuelle Plenarsitzung";
  * TAGESORDNUNG: /SharedDocs/TO/<n>/tagesordnung-<n>.html?currentView=
    numerisch, one <li id="top-N"> per point ("TOP 5", "560/26 Erstes
    Gesetz zur Änderung ..."): every TOP (the chronological view drops the
    lettered ones). The draft appears about two and a half weeks before the
    sitting, the final one ten days before, and Nachträge follow, so it is
    re-read each run. A sitting's number is the calendar's, else the last
    held plus one (a guess, checked against the date the page prints; a
    mismatch or a 404 is "not yet published");
  * a sitting inside the window whose Tagesordnung is not out is one
    calendar point ("Plenarsitzung des Bundesrates; Tagesordnung not yet
    published"), so the countdown shows the date.

DIP holds no future Bundesrat sitting and no Tagesordnung (vorgangsposition
and aktivitaet with f.zuordnung=BR and a future date: numFound 0, 20 October
2026); its Bundesrat records come after the sitting. Bundesrat points carry
body 'Bundesrat' (src/country_countdown.py's WHERE rule) and refs
'BR 560/26', namespaced so a BR-Drucksache (number/year) is never read as a
BT-Drucksache (Wahlperiode/number). The Rechtsverordnungen before the
Bundesrat already come from DIP (src/secondary_leg_sources/de.py).

Refs are BT-Drucksache numbers ('21/8412'). No store table is keyed by them
(de_vorgaenge is keyed by DIP's Vorgang id), so BILLS is None and a point is
on our ground by its own words; config/watchlist-de.yaml is keyed by
Vorgang id and poll id, never by Drucksache, so it does not reach points.
"""

from __future__ import annotations

import datetime
import io
import re

from src import agenda
from src.http import FetchError

CC = "de"
SOURCE = "the Bundestag's plenary Tagesordnung and its committees' Tagesordnungen"
BILLS = None
FEED = "de-agenda"
PLENARY = "https://www.bundestag.de/resource/blob/473450/Tagesordnung-komplett-kommende-Woche.pdf"
RSS = "https://www.bundestag.de/static/appdata/includes/rss/tagesordnungen.rss"
MAX_PDFS = 20
CALENDAR_INDEX = "https://www.bundestag.de/parlament/plenum/sitzungskalender"
_CAL_LINK = re.compile(r'href="(/parlament/plenum/sitzungskalender/bt(\d{4})-\d+)"')
_CAL_WEEK = re.compile(r"(\d{2})\.(\d{2})\.\s*-\s*(\d{2})\.(\d{2})\.(\d{4})")

MONTHS = {"januar": 1, "februar": 2, "märz": 3, "maerz": 3, "april": 4, "mai": 5, "juni": 6,
          "juli": 7, "august": 8, "september": 9, "oktober": 10, "november": 11,
          "dezember": 12}
DAYS = {"montag": "Mo", "dienstag": "Di", "mittwoch": "Mi", "donnerstag": "Do",
        "freitag": "Fr", "samstag": "Sa", "sonntag": "So"}

SITTING = re.compile(r"(\d{1,3})\.\s*Sitzung des Deutschen Bundestages\s+am\s+(\w+),\s+de[nm]\s+"
                     r"(\d{1,2})\.\s*(\w+)\s+(\d{4})(?:,\s*(\d{1,2})(?:[.:](\d{2}))?\s*Uhr)?")
TERM = re.compile(r"(\d{1,2})\.\s*Wahlperiode")
DAY_MARK = re.compile(r"^(Mo|Di|Mi|Do|Fr|Sa)\.(?:\s+(.*))?$")
POINT = re.compile(r"^(ZP\s*\d{1,3}|\d{1,3}\.)\s+(?:([a-z])\)\s+)?(\S.*)$")
SUB = re.compile(r"^([a-z])\)\s+(\S.*)$")
DRUCKSACHE = re.compile(r"\b(\d{1,2}/\d{1,6})\b")
NOISE_LINE = re.compile(r"Sitzung des Deutschen Bundestages|Wahlperiode|^Seite \d+ von \d+|"
                        r"^Stand:|^Tagesordnung\s*$")
STOP = re.compile(r"^(Überweisungsvorschlag|mitberatend|Federführung)")
COMMITTEE_DATE = re.compile(r"am\s+\w+,\s+de[nm]\s+(\d{1,2})\.\s*(\w+)\s+(\d{4})"
                            r"(?:,\s*(\d{1,2})(?:[.:](\d{2}))?)?")


def _date(day, month, year):
    m = MONTHS.get((month or "").lower())
    if not m:
        return None
    try:
        return datetime.date(int(year), m, int(day)).isoformat()
    except ValueError:
        return None


def sittings(text):
    """{day abbreviation: (date, sitting number, 'HH:MM' or None)} from the
    PDF's header, and the term ('21')."""
    out = {}
    for m in SITTING.finditer(text or ""):
        abbr = DAYS.get(m.group(2).lower())
        date = _date(m.group(3), m.group(4), m.group(5))
        if abbr and date and abbr not in out:
            hhmm = "{0:02d}:{1}".format(int(m.group(6)), m.group(7) or "00") if m.group(6) else None
            out[abbr] = (date, m.group(1), hhmm)
    t = TERM.search(text or "")
    return out, (t.group(1) if t else None)


def _backwards(num, parent):
    """True when a numbered line inside an open point counts backwards from it
    (a TOP 26 whose words say "16. Bericht der Bundesregierung"): words, not
    a new point. Additional points (ZP) are numbered on their own."""
    if not parent or num.startswith("ZP") or parent.startswith("ZP"):
        return False
    try:
        return int(num.rstrip(".")) < int(parent.rstrip("."))
    except ValueError:
        return False


def _label(num, sub):
    num = num.strip()
    if num.startswith("ZP"):
        base = "ZP " + num[2:].strip()
    else:
        base = "TOP " + num.rstrip(".")
    return base + (" " + sub if sub else "")


def parse_plenary(text, url=PLENARY):
    """agenda.point()s for every point of the plenary Tagesordnung. A point's
    title is its own words up to the Drucksache line; `detail` keeps the
    first words after it when the title is only who moved it."""
    days, term = sittings(text)
    if not days:
        return []
    points, cur, day, status, parent, seen = [], None, None, None, None, set()

    def close():
        if cur and cur["title"]:
            d = days.get(cur["day"]) or (None, None, None)
            label = cur["label"]
            pid = "plenary:{0}/{1}:{2}".format(term or "?", d[1] or "?", label)
            n = 2
            while pid in seen:
                pid = "plenary:{0}/{1}:{2}#{3}".format(term or "?", d[1] or "?", label, n)
                n += 1
            seen.add(pid)
            title = " ".join(cur["title"])
            points.append(agenda.point(
                pid, d[0], "{0}: {1}".format(label, title), body="Plenum", kind="plenary",
                time=None, refs=cur["refs"], url=url, status=cur["status"], text=title))

    for raw in (text or "").splitlines():
        line = " ".join(raw.replace(" ", " ").split())
        if not line or NOISE_LINE.search(line):
            continue
        m = DAY_MARK.match(line)
        if m:
            day = m.group(1)
            if cur is not None:
                cur["open"] = False        # the left column: timings, never words
            line = (m.group(2) or "").strip()
            if not line:
                continue
        if "abgesetzt" in line.lower() and not POINT.match(line):
            status = "abgesetzt"
            continue
        pm = POINT.match(line)
        if pm and cur is not None and cur["open"] and _backwards(pm.group(1), parent):
            pm = None                      # "16. Bericht der Bundesregierung": words, not a point
        sm = SUB.match(line) if not pm else None
        if pm:
            close()
            num, sub, rest = pm.group(1), pm.group(2), pm.group(3)
            parent = num
            cur = {"label": _label(num, sub), "day": day, "title": [rest], "refs": [],
                   "status": status, "open": True}
            status = None
            continue
        if sm and parent:
            close()
            cur = {"label": _label(parent, sm.group(1)), "day": day, "title": [sm.group(2)],
                   "refs": [], "status": status, "open": True}
            status = None
            continue
        if cur is None:
            continue
        if line.startswith("Drucksache"):
            cur["refs"] += [r for r in DRUCKSACHE.findall(line) if r not in cur["refs"]]
            cur["open"] = False
            continue
        if STOP.match(line):
            cur["open"] = False
            continue
        if cur["open"] and not re.match(r"^\(?\d+ Min\.\)?|^Beratung$|^verbundene$|^\(ohne$|"
                                        r"^Debatte\)$|^TOP \d", line):
            cur["title"].append(line)
    close()
    # A point with sub-points keeps only its heading ("12. Wahlen zu Gremien"):
    # the sub-points carry the words, so the heading alone is dropped when
    # it names no Drucksache.
    subs = {p["item_id"].rsplit(" ", 1)[0] for p in points if re.search(r" [a-z]$", p["item_id"])}
    return [p for p in points if p["item_id"] not in subs or p["refs"]]


def is_plenary(committee, title):
    """The feed's plenary entries ('Parlament: ...'): the plenary is never a
    committee sitting. Only a full agenda ('Tagesordnung komplett') is read;
    a day's agenda and the planned running order repeat the week's."""
    return (committee or "").strip().lower() == "parlament"


def full_plenary(title):
    return "tagesordnung komplett" in (title or "").lower()


def committee_date(title):
    """(date, 'HH:MM') of a committee sitting, from the feed title's own words."""
    m = COMMITTEE_DATE.search(title or "")
    if not m:
        return None, None
    hhmm = "{0:02d}:{1}".format(int(m.group(4)), m.group(5) or "00") if m.group(4) else None
    return _date(m.group(1), m.group(2), m.group(3)), hhmm


def parse_committees(xml_text):
    """[(guid, committee, title, sitting date, time, openness, pdf url)] from
    the Tagesordnungen RSS (tools/de_agenda.parse_feed), each dated by the
    sitting date in its title; the feed's own stamp only when the title
    prints none."""
    import de_agenda
    out = []
    for guid, cttee, title, date, time, open_, url in de_agenda.parse_feed(xml_text):
        sat, hhmm = committee_date(title)
        out.append((guid, cttee, title, sat or date, hhmm or (None if sat else time), open_, url))
    return out


# --- the Bundesrat -----------------------------------------------------------------

BR_BASE = "https://www.bundesrat.de"
BR_CALENDAR = BR_BASE + "/DE/plenum/to-plenum/to-plenum-node.html"
BR_TO = BR_BASE + "/SharedDocs/TO/{n}/tagesordnung-{n}.html"
BR_BODY = "Bundesrat"
BR_SITTINGS = 2              # Tagesordnungen read a run, at most (Crawl-delay 30)
BR_DS = re.compile(r"\b(?:zu\s+)?(\d{1,4}/\d{2})(?:\(B\))?\b")
_BR_ROW = re.compile(
    r'<tr>\s*<td class="(?:odd|even)"><a href="([^"]+/termine/DE/plenum/\d{4}/[\d-]+\.html)">'
    r'([^<]*)</a></td>.*?<span class="date right">(\d{2}\.\d{2}\.\d{4})</span>'
    r'(?:.*?<span class="label right">(\d{1,2}):(\d{2}) Uhr</span>)?.*?</tr>', re.S)
_BR_CURRENT = re.compile(r'<h2>Tagesordnung aktuelle Plenarsitzung:</h2>.*?<a [^>]*href="([^"]+/TO/(\d+)/'
                         r'tagesordnung-\d+\.html)"', re.S)
_BR_HEAD = re.compile(r"(\d{3,5})\.\s*Sitzung des Bundesrates\s+(\d{2}\.\d{2}\.\d{4}),\s*Beginn:\s*"
                      r"(\d{1,2}):(\d{2})")
_BR_STAND = re.compile(r"Stand:\s*(\d{2}\.\d{2}\.\d{4}(?:\s+\d{1,2}:\d{2})?)")
_BR_TOP = re.compile(r'<li id="top-([0-9a-z]+)" class="top-item[^"]*">(.*?)(?=<li id="top-|</ul>\s*</div>\s*'
                     r'</div>\s*</div>|\Z)', re.S)
_BR_TOP_TITLE = re.compile(r'<div class="top-header-content-box">\s*<h2><a [^>]*>(.*?)</a></h2>', re.S)
_BR_LEAD = re.compile(r"^((?:(?:zu\s+)?\d{1,4}/\d{2}(?:\(\w+\))?\s*(?:,|und)?\s*)+)\s+(\S.*)$")
_BR_LINKED = re.compile(r'<div class="related-tops-link">.*?</ul>', re.S)


def _html_text(fragment):
    import html as htmlmod
    return " ".join(htmlmod.unescape(re.sub(r"<[^>]+>", " ", fragment or "")).replace("\xa0", " ").split())


def _dmy(s):
    d, m, y = s.split(".")
    return datetime.date(int(y), int(m), int(d)).isoformat()


def br_calendar(page):
    """[{date, time, number or None, label}] of the Bundesrat's sittings, with
    the 'aktuelle Plenarsitzung' number given to the first unnumbered sitting
    ahead when no held sitting carries it."""
    out = []
    for m in _BR_ROW.finditer(page or ""):
        label = _html_text(m.group(2))
        num = re.match(r"(\d{3,5})\.", label)
        out.append({"date": _dmy(m.group(3)),
                    "time": "{0:02d}:{1}".format(int(m.group(4)), m.group(5)) if m.group(4) else None,
                    "number": num.group(1) if num else None, "label": label})
    cur = _BR_CURRENT.search(page or "")
    if cur and not any(s["number"] == cur.group(2) for s in out):
        for s in sorted(out, key=lambda s: s["date"]):
            if s["number"] is None:
                s["number"] = cur.group(2)
                break
    return out


def br_ahead(sittings, today):
    """Sittings from today on, each with `number` (the calendar's, else the
    last held plus one in date order: a guess, marked `guessed`)."""
    last = max((int(s["number"]) for s in sittings if s["number"]), default=None)
    out = []
    for s in sorted(sittings, key=lambda s: s["date"]):
        if s["date"] < today:
            continue
        s = dict(s, guessed=False)
        if not s["number"] and last is not None:
            last += 1
            s["number"], s["guessed"] = str(last), True
        elif s["number"]:
            last = max(last or 0, int(s["number"]))
        out.append(s)
    return out


def br_points(page, url=None):
    """(number, date, points) of a Bundesrat Tagesordnung page (numeric view):
    one point per TOP, title its words, refs its BR-Drucksachen ('BR 560/26'),
    detail the TOPs it is taken with."""
    flat = _html_text(page)
    h = _BR_HEAD.search(flat)
    if not h:
        return None, None, []
    number, date = h.group(1), _dmy(h.group(2))
    hhmm = "{0:02d}:{1}".format(int(h.group(3)), h.group(4))
    st = _BR_STAND.search(flat)
    url = (url or BR_TO.format(n=number)).split("?")[0]
    out = []
    for m in _BR_TOP.finditer(page or ""):
        nr, body = m.group(1), m.group(2)
        t = _BR_TOP_TITLE.search(body)
        if not t:
            continue
        words = _html_text(t.group(1))
        refs, title = [], words
        lead = _BR_LEAD.match(words)
        if lead:
            refs = ["BR " + r for r in BR_DS.findall(lead.group(1))]
            title = lead.group(2)
        linked = _BR_LINKED.search(body)
        with_ = re.findall(r">(TOP [0-9a-z]+)<", linked.group(0)) if linked else []
        label = "TOP " + nr
        out.append(agenda.point("br:{0}:{1}".format(number, label), date, "{0}: {1}".format(label, title),
                                body=BR_BODY, kind="plenary", time=hhmm,
                                detail=("verbunden mit " + ", ".join(with_)) if with_ else None,
                                refs=refs, url="{0}#top-{1}".format(url, nr),
                                status=("Stand " + st.group(1)) if st else None, text=title))
    return number, date, out


def bundesrat(client, today, until, log=print):
    """(points, gaps, notes) for the Bundesrat's sittings in [today, until]."""
    points, gaps, notes = [], [], []
    try:
        sittings = br_calendar(client.get_text(BR_CALENDAR, FEED, "bundesrat-plenum"))
    except Exception as exc:                       # noqa: BLE001 - FetchError, RobotsRefused
        return [], ["Bundesrat calendar: {0}".format(str(exc)[:120])], []
    if not sittings:
        return [], ["Bundesrat calendar: no sitting found on the page (layout changed?)"], []
    ahead = [s for s in br_ahead(sittings, today) if s["date"] <= until]
    for i, s in enumerate(ahead):
        got = []
        if i < BR_SITTINGS and s["number"]:
            url = BR_TO.format(n=s["number"]) + "?currentView=numerisch"
            try:
                number, date, got = br_points(client.get_text(url, FEED, "bundesrat-to-" + s["number"]), url)
                if date != s["date"]:
                    got = []
            except Exception as exc:               # noqa: BLE001
                if "404" not in str(exc):
                    gaps.append("Bundesrat Tagesordnung {0}: {1}".format(s["number"], str(exc)[:100]))
                got = []
        if got:
            points += got
            continue
        points.append(agenda.point("br:{0}:sitting".format(s["date"]), s["date"],
                                   "Plenarsitzung des Bundesrates" + (
                                       " ({0}. Sitzung)".format(s["number"]) if s["number"] and not s["guessed"] else ""),
                                   body=BR_BODY, kind="plenary", time=s["time"],
                                   detail="Tagesordnung not yet published", url=BR_CALENDAR,
                                   status="calendar"))
        notes.append("Bundesrat {0}: Tagesordnung not yet published".format(s["date"]))
    log("de-agenda: Bundesrat {0} sitting(s) in the window, {1} TOP(s)".format(
        len(ahead), sum(1 for p in points if not p["item_id"].endswith(":sitting"))))
    return points, gaps, notes


def calendar_links(page):
    """{year: path} of the yearly Sitzungskalender pages the index links."""
    return {int(y): path for path, y in _CAL_LINK.findall(page or "")}


def sitting_weeks(page):
    """[(first, last)] ISO dates of every sitting week a yearly page lists."""
    out = []
    for d1, m1, d2, m2, y in _CAL_WEEK.findall(page or ""):
        y2 = int(y)
        y1 = y2 - 1 if int(m1) > int(m2) else y2
        try:
            out.append((datetime.date(y1, int(m1), int(d1)).isoformat(),
                        datetime.date(y2, int(m2), int(d2)).isoformat()))
        except ValueError:
            continue
    return sorted(set(out))


def read_calendar(client, today):
    """The sitting weeks of this year and next, as far as published; [] when
    the calendar cannot be read (a gap the caller records)."""
    index = client.get_text(CALENDAR_INDEX, FEED, "sitzungskalender")
    year = int(today[:4])
    weeks = []
    for y, path in sorted(calendar_links(index).items()):
        if y in (year, year + 1):
            weeks += sitting_weeks(client.get_text("https://www.bundestag.de" + path, FEED,
                                                   "sitzungskalender-{0}".format(y)))
    return sorted(set(weeks))


def week_state(weeks, today):
    """(sitting this week or the coming one: bool, the next sitting week
    (first, last) on or after today or None)."""
    t = datetime.date.fromisoformat(today)
    monday = t - datetime.timedelta(days=t.weekday())
    coming = monday + datetime.timedelta(days=7)
    spans = [(datetime.date.fromisoformat(a), datetime.date.fromisoformat(b)) for a, b in weeks]

    def overlaps(start):
        return any(a <= start + datetime.timedelta(days=4) and b >= start for a, b in spans)
    sitting = overlaps(monday) or overlaps(coming)
    nxt = next(((a.isoformat(), b.isoformat()) for a, b in spans if b >= t), None)
    return sitting, nxt


def _span(first, last):
    """'2 to 6 November' (the edition's English), '30 November to 4 December'."""
    a, b = datetime.date.fromisoformat(first), datetime.date.fromisoformat(last)
    return ("{0} to {1} {2}".format(a.day, b.day, b.strftime("%B")) if a.month == b.month else
            "{0} {1} to {2} {3}".format(a.day, a.strftime("%B"), b.day, b.strftime("%B")))


def pdf_text(client, url, slug):
    import pypdf
    blob = client.get_bytes(url, FEED, slug)
    reader = pypdf.PdfReader(io.BytesIO(blob))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def fetch(client, today, days, log=print):
    import sys
    import os
    tools = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__)))), "tools")
    if tools not in sys.path:
        sys.path.insert(0, tools)
    until = (datetime.date.fromisoformat(today) + datetime.timedelta(days=days)).isoformat()
    points, gaps, notes = [], [], []
    try:
        weeks = read_calendar(client, today)
    except Exception as exc:                       # noqa: BLE001 - FetchError or a changed page
        weeks = []
        gaps.append("Sitzungskalender: {0}".format(str(exc)[:120]))
    sitting, nxt_week = week_state(weeks, today) if weeks else (None, None)
    try:
        text = pdf_text(client, PLENARY, "plenary-kommende-woche")
        got = [p for p in parse_plenary(text) if p["date"] and today <= p["date"] <= until]
        points += got
        if not got:
            notes.append("the plenary Tagesordnung names no sitting ahead (a week without "
                         "plenary sittings)")
    except (FetchError, ValueError) as exc:
        if sitting is False and ("400" in str(exc) or "404" in str(exc)):
            # Between sitting weeks the fixed address answers 400 (19 October 2026).
            notes.append("not a sitting week (the Sitzungskalender's next is {0}), so no "
                         "plenary Tagesordnung for the coming week is published".format(
                             _span(*nxt_week)) if nxt_week else
                         "not a sitting week, so no plenary Tagesordnung for the coming week")
        else:
            gaps.append("plenary Tagesordnung: {0}".format(str(exc)[:120]))
    except Exception as exc:                       # noqa: BLE001 - pypdf's own errors
        gaps.append("plenary Tagesordnung unreadable: {0}".format(str(exc)[:120]))
    try:
        feed = parse_committees(client.get_text(RSS, FEED, "tagesordnungen-rss"))
    except Exception as exc:                       # noqa: BLE001 - FetchError or bad XML
        feed = []
        gaps.append("committee Tagesordnungen feed: {0}".format(str(exc)[:120]))
    read = 0
    seen = {p["item_id"] for p in points}
    for guid, cttee, title, date, hhmm, open_, url in feed:
        if is_plenary(cttee, title):
            if not full_plenary(title):
                continue
            # The plenary agenda of a later sitting week, listed in the same
            # feed ("Parlament: Tagesordnung komplett (104. - 106. Sitzung)"):
            # read as the plenary PDF is, its points dated by its own header.
            try:
                got = parse_plenary(pdf_text(client, url, "plenary-" + url.rsplit("/", 1)[-1][:50]),
                                    url=url)
            except Exception as exc:               # noqa: BLE001
                gaps.append("{0}: plenary agenda unreadable ({1})".format(title[:60],
                                                                          str(exc)[:80]))
                continue
            for p in got:
                if p["item_id"] not in seen and p["date"] and today <= p["date"] <= until:
                    seen.add(p["item_id"])
                    points.append(p)
            continue
        if not date or not (today <= date <= until):
            continue
        text = None
        if read < MAX_PDFS:
            read += 1
            try:
                text = pdf_text(client, url, "to-" + url.rsplit("/", 1)[-1][:60])
            except Exception as exc:               # noqa: BLE001
                gaps.append("{0}: agenda unreadable ({1})".format(cttee, str(exc)[:80]))
        refs = sorted(set(DRUCKSACHE.findall(text or ""))) if text else []
        kind = "hearing" if "anhörung" in (title or "").lower() else "committee"
        points.append(agenda.point(guid, date, title, body=cttee, kind=kind, time=hhmm,
                                   refs=refs, url=url, status=open_,
                                   text=" ".join((text or "").split())[:20000] or title))
    br, br_gaps, br_notes = bundesrat(client, today, until, log=log)
    gaps += br_gaps
    notes += br_notes
    plenary = sorted(p["date"] for p in points if p["kind"] == "plenary")
    points += br
    next_sitting = plenary[0] if plenary else (nxt_week[0] if nxt_week and nxt_week[0] >= today
                                               else None)
    log("de-agenda: {0} plenary point(s), {1} committee sitting(s), {2} Bundesrat point(s) in the window".format(
        sum(1 for p in points if p["kind"] == "plenary" and p["body"] != BR_BODY),
        sum(1 for p in points if p["kind"] != "plenary"), len(br)))
    return agenda.fetched(points, next_sitting=next_sitting, note="; ".join(notes) or None,
                          gaps=gaps)
