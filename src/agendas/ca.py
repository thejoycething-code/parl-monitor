"""Canada (federal): the week ahead in the House of Commons and the Senate
(16 October 2026).

Five reads, each one request, every host's robots.txt asked at run time
(tools/country_agenda.py wraps the client in src/robots_guard.guard;
measured 16 October 2026: ourcommons.ca disallows only /Embed/, /Search/,
/PublicationSearch/, /ParlDataWidgets/ and /ErrorPage/; sencanada.ca's
robots.txt is empty; none of the paths below is refused). Neither House
publishes its committee schedule or order of business as an open-data
export (the ourcommons open-data page lists members, votes, petitions and
LEGISinfo only), so these are the parliaments' own published pages, read as
tools/ca_committees.py and tools/ca_senate_committees.py already read them.

  1. House committee meetings: ourcommons.ca/Committees/en/Meetings?
     meetingDate=<today>, every committee's notices from that day on (the
     House publishes them about a week ahead). One point per meeting: the
     committee, its studies and activities (bills named in them become
     refs, '45-1/C-31'), in camera or cancelled as the page marks it.
     Joint committees are listed here, so they are left out of the
     Senate's list.
  2. The House's Projected Order of Business (DocumentViewer/en/house/
     latest/projected-business): the next sitting's business, bilingual.
     One point per bill or motion on it, from the English half only: the
     number, the sponsor, the title and the stage, as printed, and the
     rubric (Government Orders, Private Members' Business, Deferred
     Recorded Divisions). It covers ONE sitting; the Coverage line says so.
  3. The House sitting calendar (en/sitting-calendar): the sitting days
     (since 19 October 2026 each is also a plenary point, 'Sitting day',
     for the countdown's sitting-days line) and the next sitting.
  4. Senate committee meetings: the schedule's own table
     (umbraco/surface/CommitteesAjax/GetTablePartialView?tableName=
     Meetings, the call the schedule page makes), upcoming, 100 a page.
     One point per meeting: the committee, each study or bill and the
     activity printed under it, in camera as marked; witnesses are counted,
     never named here.
  5. The Senate's Order Paper and Notice Paper for its next sitting (the
     latest issue linked from en/in-the-chamber/order-papers-notice-papers/).
     One point per BILL item of the Orders of the Day, as printed. These are
     items that MAY be called that day, not a schedule: each says so.

WHILE THE HOUSE REFUSES US (22 October 2026: Chris, more of the House from
openparliament.ca while the House refuses us). When the House's committee
notices (1) refuse us (401/403/429, or the host closed for the run),
fill_from_store adds the House committee meetings ahead that
tools/ca_openparliament.py stored from openparliament.ca's API this week
(ca_openparl_meetings): one point per meeting, the committee and its number,
in camera as listed, linked to the House's own notice. openparliament.ca
gives no study titles, so such a point is never on our ground by its own
words (its title is "Meeting <n>", never the committee's name); it fills the
week's committee calendar and the Coverage line, which credits
openparliament.ca. The refusal stays a gap. (22 October 2026: Chris asked
for each meeting's subject; openparliament.ca's API serialises no studies
or activities for a meeting or a committee, only its HTML pages show them,
so no title is attached and none is guessed: tools/ca_openparliament.py.)

STUDY TITLES, THE BUSINESS OF THE HOUSE, SITTING DAYS (22 October 2026:
Chris, 'Build all 4'). Three more fillers, each only while the House's own
page refuses us:
  * the meetings above carry their studies, read from each meeting's page on
    openparliament.ca's main site (tools/ca_openparliament.py part 9,
    ca_openparl_meeting_studies): the point's title is the studies, as the
    House's notices would give them, its text what is classified (so a
    meeting on our ground shows as such), and a bill named in a study is a
    ref. A meeting whose page was not read keeps "Meeting <n>".
  * the Projected Order of Business refused: the Government House Leader's
    answer in the latest Thursday "Business of the House" exchange
    (tools/ca_openparliament.py part 10, ca_house_business), parsed by
    business_points(): each bill it names for a day ("tomorrow", "Monday",
    "Thursday, October 22"), for "next week" or for when the House returns,
    each allotted (opposition) day it names, each Ways and Means motion. A
    bill linked to an earlier Parliament's record is left out (the
    Opposition House Leader's question names old bills; only the answer is
    read anyway). A day not given is the Monday after the statement (a week
    later when the answer says the House rises for a constituency week), and
    the point says the day was not given. Statements of what already
    happened ("has now passed second reading") are not business ahead.
  * the sitting calendar refused: sitting days are the days the latest
    statement names and the sittings already held (the Hansard,
    ca_sittings, via openparliament.ca's /debates/); the Coverage line says
    the calendar was not read. ParlInfo's calendar (lop.parl.ca) answers a
    Cloudflare bot check (22 October 2026): never worked around.
All three are credited to openparliament.ca (the Hansard for the second) on
the Coverage line.

Classification is the edition adapter's (src/editions/ca.py): the English
taxonomy unchanged, on each point's own words (studies, the bill line, the
Order Paper item; never the committee's name), plus the stored areas of the
bills it names (ca_bills, by key). A watched bill key is watched.

Titles are kept verbatim. The em dashes the House prints BETWEEN fields
(number, sponsor, title, stage) are separators and are not kept; a dash
inside a title is the title's own. tools/ca_monitor.py renders every point
through its oneline(), so the edition carries no em dash.
"""

from __future__ import annotations

import datetime
import html as htmlmod
import re

from src import agenda
from src.http import FetchError, refusal_status

CC = "ca"
SOURCE = ("the House's committee notices, Projected Order of Business and sitting calendar; "
          "the Senate's committee schedule and Order Paper")
BILLS = ("ca_bills", "bill_key", "COALESCE(short_title, long_title)")
FEED = "ca-agenda"
SESSION = "45-1"            # the fallback when a page names none (tools/ca_rollcalls.CURRENT_SESSION)

HOC = "https://www.ourcommons.ca"
SEN = "https://sencanada.ca"
HOUSE_MEETINGS = HOC + "/Committees/en/Meetings?meetingDate={0}"
PROJECTED = HOC + "/DocumentViewer/en/house/latest/projected-business"
CALENDAR = HOC + "/en/sitting-calendar"
SENATE_MEETINGS = (SEN + "/umbraco/surface/CommitteesAjax/GetTablePartialView?tableName=Meetings"
                   "&committeeId=0&Lang=en&TabSelected=UPCOMING&session={0}&PageSize=100"
                   "&SortOrder=DATEASC")
SENATE_OP_INDEX = SEN + "/en/in-the-chamber/order-papers-notice-papers/"

BILL = re.compile(r"\b(?:Bill\s+)?([CS]-\d{1,4}[A-Z]?)\b")
BILL_NAMED = re.compile(r"\bBill\s+([CS]-\d{1,4}[A-Z]?)\b")
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December")
SHORT_MONTHS = tuple(m[:3] for m in MONTHS)


def clean(text):
    return " ".join(htmlmod.unescape(text or "").replace("\xa0", " ").split())


def flat(page):
    """A page's visible words as one line (scripts and styles dropped)."""
    body = re.sub(r"(?is)<script.*?</script>|<style.*?</style>", " ", page or "")
    return clean(re.sub(r"<[^>]+>", " ", body))


def bill_ref(number, session=SESSION):
    return "{0}/{1}".format(session, number.upper())


def _hm(text):
    """'11:00 a.m.' or '04:00 p.m.' -> '11:00' / '16:00'; None otherwise."""
    m = re.search(r"(\d{1,2}):(\d{2})\s*([ap])\.?\s*m\.?", text or "", re.I)
    if not m:
        return None
    h = int(m.group(1)) % 12 + (12 if m.group(3).lower() == "p" else 0)
    return "{0:02d}:{1}".format(h, m.group(2))


# --- 1. House committee meetings -------------------------------------------------

BLOCK = re.compile(r'<div class="accordion-item meeting-item-(\d{4}-\d{2}-\d{2})\s*"\s+'
                   r'id="meeting-item-(\d+)"')
STUDY = re.compile(r'class="studies-activities-item">([^<]*)<')
ACRONYM = re.compile(r'class="meeting-acronym">\s*([^<]*?)\s*<')
TIME = re.compile(r'<time datetime="\d{4}-\d{2}-\d{2}T(\d{2}:\d{2})')
NAME = re.compile(r'meeting-card-committee-details-name">\s*<a href="[^"]*">\s*([^<]*?)\s*</a>')
NOTICE = re.compile(r'href="((?:https?:)?//www\.(?:ourcommons|parl)\.ca/DocumentViewer/en/'
                    r'(\d{1,2}-\d)/([A-Z]{4})/meeting-(\d+)/notice)"')


def parse_house_meetings(page, today):
    """[point] for the House's meeting list, meetings dated today or later."""
    legend = page.find("meeting-icons-legend")
    text = page[:legend] if legend > 0 else page
    starts = list(BLOCK.finditer(text))
    out = []
    for i, m in enumerate(starts):
        date, site_id = m.group(1), m.group(2)
        if date < today:
            continue        # the page can carry an old notice (TRAN, 20 April 2026)
        chunk = text[m.start(): starts[i + 1].start() if i + 1 < len(starts) else len(text)]
        studies = []
        for s in STUDY.findall(chunk):
            s = clean(s)
            if s and s not in studies:
                studies.append(s)
        acr = ACRONYM.search(chunk)
        name = NAME.search(chunk)
        notice = NOTICE.search(chunk)
        session = notice.group(2) if notice else SESSION
        committee = clean(name.group(1)) if name else (clean(acr.group(1)) if acr else "")
        status = []
        if "icon-cancel" in chunk:
            status.append("Cancelled")
        if 'title="In Camera"' in chunk:
            status.append("In camera")
        url = None
        if notice:
            url = notice.group(1)
            url = "https:" + url if url.startswith("//") else url
        refs = [bill_ref(b, session) for b in BILL_NAMED.findall(" ".join(studies))]
        tm = TIME.search(chunk)
        out.append(agenda.point(
            "hoc-mtg-" + site_id, date, "; ".join(studies) or committee,
            body="House committee: {0}".format(committee or "committee"), kind="committee",
            time=tm.group(1) if tm else None, detail=committee, refs=refs, url=url,
            status=", ".join(status) or None, text=" ".join(studies) or None))
    return out


# --- 2. the House's Projected Order of Business ----------------------------------------

LONG_DATE = re.compile(r"\b(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday), "
                       r"(" + "|".join(MONTHS) + r") (\d{1,2}), (\d{4})\b")
SITTING = re.compile(r"SITTING\s+No\.\s*(\d+)")
PAGE_SESSION = re.compile(r"/(\d{2})-(\d)/house/|/Content/House/(\d{2})(\d)/")
RUBRICS = ("PRIVATE MEMBERS' BUSINESS", "GOVERNMENT ORDERS", "DEFERRED RECORDED DIVISIONS",
           "ROUTINE PROCEEDINGS", "STATEMENTS BY MEMBERS", "ORAL QUESTIONS",
           "ADJOURNMENT PROCEEDINGS", "EMERGENCY DEBATE", "TAKE-NOTE DEBATE")
ITEM_START = re.compile(r"(?:(?<=\s)|^)([CSM]-\d{1,4}[A-Z]?|Opposition motion)\s+—\s+")
ITEM_END = re.compile(r"\s(?:[CSM]-\d{1,4}[A-Z]?\s+—|Opposition motion\s+—|Motion de l|"
                      r"Length of|Durée|——|Debate —|Voting —|Recorded division|"
                      r"\d{1,2}:\d{2}\s*[ap]\.m\.|\d{1,2} h(?:eures| \d)|"
                      + "|".join(re.escape(r) for r in RUBRICS) + r")")
ENGLISH_STAGE = re.compile(r"\b(reading|stage|consideration|amendments?|concurrence|message|"
                           r"debate|motion)\b", re.I)
FRENCH = re.compile(r"\b(lecture|étape|débat|amendements|député|ministre|Loi)\b")


def _iso_long(m):
    return "{0}-{1:02d}-{2:02d}".format(int(m.group(3)), MONTHS.index(m.group(1)) + 1,
                                        int(m.group(2)))


def parse_projected(page, url=PROJECTED):
    """(date, sitting, [point]) from the Projected Order of Business."""
    text = flat(page)
    dm = LONG_DATE.search(text)
    if not dm:
        return None, None, []
    date = _iso_long(dm)
    sm = SITTING.search(text)
    sitting = sm.group(1) if sm else date
    ps = PAGE_SESSION.search(page or "")
    session = ("{0}-{1}".format(ps.group(1), ps.group(2)) if ps and ps.group(1) else
               "{0}-{1}".format(ps.group(3), ps.group(4)) if ps else SESSION)
    body_from = dm.end()
    out, seen = [], set()
    for m in ITEM_START.finditer(text, body_from):
        end = ITEM_END.search(text, m.end())
        seg = text[m.end(): end.start() if end else len(text)].strip()
        fields = [f.strip() for f in re.split(r"\s+—\s+", seg) if f.strip()]
        label = m.group(1)
        if label == "Opposition motion":
            if len(fields) < 2 or FRENCH.search(" ".join(fields)):
                continue
            mover, subject = fields[0], " — ".join(fields[1:])
            title, stage, number = subject, "Opposition motion", None
        else:
            if len(fields) < 3:
                continue
            mover, stage = fields[0], fields[-1]
            title = " — ".join(fields[1:-1])
            if not ENGLISH_STAGE.search(stage) or re.search(r"\blecture\b|\bétape\b", stage):
                continue        # the French half of the bilingual page
            number = label
        key = (label, title)
        if key in seen:
            continue
        seen.add(key)
        before = text[body_from: m.start()]
        rubric = max(((before.rfind(r), r) for r in RUBRICS), default=(-1, None))
        times = re.findall(r"(\d{1,2}:\d{2}\s*[ap]\.m\.)", before)
        head = "{0}, {1}".format(number, title) if number else title
        refs = [bill_ref(number, session)] if number and number[0] in "CS" else []
        detail = "; ".join(x for x in (
            rubric[1].title().replace("'S", "'s") if rubric[0] >= 0 else None,
            "{0}: {1}".format("moved by" if not number else "sponsor", mover)) if x)
        out.append(agenda.point(
            "hoc-pob-{0}-{1}".format(sitting, re.sub(r"[^A-Za-z0-9]+", "-", number or
                                                    "opp-" + title[:40]).strip("-")),
            date, "{0}: {1}".format(head, stage), body="House of Commons", kind="plenary",
            time=_hm(times[-1]) if times else None, detail=detail, refs=refs, url=url,
            status="Projected Order of Business (subject to change)",
            text="{0} {1}".format(title, stage)))
    return date, sitting, out


# --- 3. the House sitting calendar -----------------------------------------------------

SITTING_DAY = re.compile(r'class="(\d{4}-\d{2}-\d{2}) chamber-meeting"')


def parse_calendar(page):
    """Every sitting day the calendar marks, sorted."""
    return sorted(set(SITTING_DAY.findall(page or "")))


# --- 4. Senate committee meetings ---------------------------------------------------------

ROW = re.compile(r"(?s)<tr[^>]*>(.*?)</tr>")
CELL = re.compile(r"(?s)<td[^>]*>(.*?)</td>")
SEN_NOTICE = re.compile(r'href="(/en/committees/([A-Za-z]{4})/noticeofmeeting/(\d+)/(\d{2}-\d))"')
SEN_DATE = re.compile(r"\b(" + "|".join(SHORT_MONTHS) + r")[a-z]*\.? (\d{1,2}), (\d{4})")


def parse_senate_meetings(page, today):
    """[point] for the Senate's upcoming committee meetings (joint committees
    left out: the House's list carries them)."""
    out = []
    for row in ROW.findall(page or ""):
        cells = CELL.findall(row)
        if len(cells) < 3:
            continue
        nm = SEN_NOTICE.search(cells[0])
        dm = SEN_DATE.search(clean(re.sub(r"<[^>]+>", " ", cells[0])))
        if not nm or not dm:
            continue
        date = "{0}-{1:02d}-{2:02d}".format(int(dm.group(3)), SHORT_MONTHS.index(dm.group(1)) + 1,
                                            int(dm.group(2)))
        if date < today:
            continue
        committee = clean(re.sub(r"<[^>]+>", " ", cells[1]))
        if "(Joint)" in committee:
            continue
        study_cell = cells[2]
        witnesses = len(re.findall(r"<li>", study_cell.split("Witnesses", 1)[1])) \
            if "Witnesses" in study_cell else 0
        study_part = study_cell.split("<div>Witnesses", 1)[0]
        studies = [clean(re.sub(r"<[^>]+>", " ", s))
                   for s in re.findall(r"(?s)<strong>(.*?)</strong>", study_part)]
        studies = [s for s in studies if s]
        activities = [clean(re.sub(r"<[^>]+>", " ", s))
                      for s in re.findall(r"(?s)<em>(.*?)</em>", study_part)]
        session = nm.group(4)
        refs = [bill_ref(b, session) for b in BILL_NAMED.findall(" ".join(studies))]
        status = []
        links = cells[4] if len(cells) > 4 else ""
        if 'alt="In Camera"' in links:
            status.append("In camera")
        elif 'alt="Partial In Camera"' in links:
            status.append("Partly in camera")
        detail_bits = [committee] + ([", ".join(a for a in activities if a)] if activities else [])
        if witnesses:
            detail_bits.append("{0} witness(es) listed".format(witnesses))
        out.append(agenda.point(
            "sen-mtg-" + nm.group(3), date, "; ".join(studies) or committee,
            body="Senate committee: {0}".format(committee), kind="committee",
            time=_hm(clean(re.sub(r"<[^>]+>", " ", cells[0]))), detail="; ".join(detail_bits),
            refs=refs, url=SEN + nm.group(1), status=", ".join(status) or None,
            text=" ".join(studies + activities) or None))
    return out


# --- 5. the Senate's Order Paper ---------------------------------------------------------

OP_LINK = re.compile(r'href="(/en/content/sen/chamber/(\d{2})(\d)/orderpaper/(\d+)op_'
                     r'(\d{4}-\d{2}-\d{2})-e)"')
DASH = "[–—-]"
BUSINESS = re.compile(r"\b(Government Business|Other Business)\b")
OP_HEADS = re.compile(
    r"(Bills " + DASH + r" Messages from the House of Commons|"
    r"(?:Senate Public |Commons Public |Private )?Bills " + DASH +
    r" (?:Third Reading|Reports of Committees|Second Reading)|"
    r"Reports of Committees " + DASH + r" Other|Motions|Inquiries|Other)"
    r"(?= (?:Nil|No\. \d|Rule 4-14))")
OP_ITEM = re.compile(r"No\. (\d+)\.\s+(?:\((\w+(?:-\w+)?)\)\s+)?")


def latest_order_paper(index_page):
    """(url, session '45-1', issue, date) of the newest Order Paper linked, or None."""
    got = [(m.group(5), int(m.group(4)), m) for m in OP_LINK.finditer(index_page or "")]
    if not got:
        return None
    date, issue, m = max(got)
    return SEN + m.group(1), "{0}-{1}".format(m.group(2), m.group(3)), issue, date


def parse_order_paper(page, date, session=SESSION, url=None, issue=None):
    """[point] for each BILL item of the Orders of the Day, as printed."""
    text = flat(page)
    start = text.find("Orders Of The Day Government Business")
    if start < 0:
        return []
    end = re.compile(r"\bNotice Paper (?=Motions|Inquiries|Notices)").search(text, start)
    body = text[start: end.start() if end else len(text)]
    heads = [(m.start(), m.group(1)) for m in OP_HEADS.finditer(body)]
    kinds = [(m.start(), m.group(1)) for m in BUSINESS.finditer(body)]
    items = list(OP_ITEM.finditer(body))
    out = []
    for i, m in enumerate(items):
        stop = min([p for p, _h in heads if p > m.start()] +
                   ([items[i + 1].start()] if i + 1 < len(items) else []) + [len(body)])
        words = body[m.end(): stop].strip()
        bills = BILL_NAMED.findall(words)
        if not bills:
            continue
        section = next((h for p, h in reversed(heads) if p < m.start()), None)
        business = next((h for p, h in reversed(kinds) if p < m.start()), None)
        words = re.sub(r"^[A-Z][a-z]+ \d{1,2}, \d{4}\s*—\s*", "", words)   # the date it was set down
        refs = [bill_ref(b, session) for b in dict.fromkeys(bills)]
        out.append(agenda.point(
            "sen-op-{0}-{1}-{2}".format(issue or date, re.sub(r"[^A-Za-z]+", "-", section or
                                                           "item").strip("-").lower(),
                                        m.group(1)),
            date, words[:400], body="Senate (Order Paper)", kind="plenary",
            detail="; ".join(x for x in (business, section) if x), refs=refs, url=url,
            status="On the Order Paper for the sitting; may be called, not scheduled",
            text=words))
    return out


# --- openparliament.ca's meetings while the House refuses us ------------------------------

HOUSE_MEETINGS_GAP = "House committee meetings unreadable"
REFUSAL = re.compile(r"HTTP(?: Error)? (?:401|403|429)\b|not asked|closed for this run|refused", re.I)
NOTICE_URL = HOC + "/DocumentViewer/en/{0}/{1}/meeting-{2}/notice"
OPENPARL_FRESH_DAYS = 7     # meetings read from openparliament.ca within the week


PROJECTED_GAP = "the House's Projected Order of Business unreadable"
CALENDAR_GAP = "the House sitting calendar unreadable"
OPENPARL_SITE = "https://openparliament.ca"


def _refused(fetched, label):
    return any(g.startswith(label) and REFUSAL.search(g) for g in fetched.gaps)


def _studies(conn, urls):
    """{meeting url: [study titles in the page's order]}."""
    out = {}
    try:
        for url, title in conn.execute(
                "SELECT meeting_url, title FROM ca_openparl_meeting_studies WHERE meeting_url IN "
                "({0}) ORDER BY meeting_url, seq".format(",".join("?" * len(urls))), list(urls)):
            out.setdefault(url, []).append(title)
    except Exception:                                   # noqa: BLE001 - an older store
        return {}
    return out


def committee_points(conn, today, end):
    """(points, titled) for the House committee meetings ahead that
    openparliament.ca listed this week, titled by their studies where the
    meeting's page was read."""
    fresh = (datetime.date.fromisoformat(today) - datetime.timedelta(days=OPENPARL_FRESH_DAYS)).isoformat()
    try:
        rows = conn.execute(
            "SELECT m.url, m.acronym, m.session, m.number, m.date, m.in_camera, m.meeting_key, c.name "
            "FROM ca_openparl_meetings m LEFT JOIN ca_openparl_committees c ON c.slug=m.committee "
            "WHERE m.date >= ? AND m.date <= ? AND m.read_at >= ? ORDER BY m.date, m.url",
            (today, end, fresh)).fetchall()
    except Exception:                                   # noqa: BLE001 - a store without the tables
        return [], 0
    try:
        times = dict(conn.execute("SELECT url, time FROM ca_openparl_meetings WHERE date >= ?",
                                  (today,)).fetchall())
    except Exception:                                   # noqa: BLE001 - an older store
        times = {}
    studies = _studies(conn, [r[0] for r in rows]) if rows else {}
    points, titled = [], 0
    for url, acr, session, number, date, camera, key, name in rows:
        committee = name or (acr or "committee")
        got = studies.get(url) or []
        titled += 1 if got else 0
        refs = [bill_ref(b, session or SESSION) for b in BILL_NAMED.findall(" ".join(got))]
        points.append(agenda.point(
            "oparl-mtg-" + (key or url.strip("/").replace("/", "-")), date,
            "; ".join(got) or "Meeting {0}".format(number),
            body="House committee: {0}".format(committee), kind="committee",
            time=times.get(url), detail="{0}, meeting {1}".format(committee, number) if got else None,
            refs=refs, url=NOTICE_URL.format(session, acr, number) if acr else None,
            status="In camera" if camera else None, text=" ".join(got) or None))
    return points, titled


# --- the Business of the House (the Hansard, via openparliament.ca) --------------------

WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
EXPLICIT = re.compile(r"\b(?:(" + "|".join(WEEKDAYS) + r"),?\s+)?(" + "|".join(MONTHS) +
                      r")\s+(\d{1,2})(?:st|nd|rd|th)?\b(?:,?\s+(\d{4}))?")
WEEKDAY = re.compile(r"(?:\b(?:next|on|this|until|by)\s+|^)(" + "|".join(WEEKDAYS[:5]) + r")\b(?!'s)",
                     re.I)
TODAY_WORDS = re.compile(r"\b(?:today|this afternoon|this evening|tonight|this morning)\b", re.I)
TOMORROW = re.compile(r"\btomorrow\b", re.I)
NEXT_WEEK = re.compile(r"\b(?:next week|the following week|the week of)\b", re.I)
RETURN = re.compile(r"\b(?:when we return|when the House returns|upon (?:our|the House's) return|"
                    r"return from|after the break|when we come back|we get back)\b", re.I)
FUTURE = re.compile(r"\b(?:will|shall|priority|continue|resume|proceed|intend|plan|scheduled)\b",
                    re.I)
PAST = re.compile(r"\b(?:has|have) (?:now |just |already )?(?:passed|been|received|completed)\b",
                  re.I)
ALLOTTED = re.compile(r"\b(?:allotted|opposition) days?\b", re.I)
WAYS_MEANS = re.compile(r"\bWays and Means motion No\.\s*(\d+)", re.I)
STAGE = re.compile(r"\b(second reading|third reading|report stage|committee of the whole|"
                   r"Senate amendments|consideration of (?:the )?Senate amendments|"
                   r"concurrence|final stages?)\b", re.I)
BILL_NUM = re.compile(r"\b([CS]-\d{1,4}[A-Z]?)\b")
SHORT_TITLE = r"\b{0},\s+(the\s+[^,;.]*?\bact)\b"
SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z(])")
BUSINESS_FRESH_DAYS = 10    # the latest statement used for the week ahead is at most this old


def _year_for(month, stated):
    """The year of a month named in a statement made on `stated`."""
    y = stated.year
    return y + 1 if month < stated.month - 6 else y


def _next_weekday(stated, name):
    want = WEEKDAYS.index(name)
    ahead = (want - stated.weekday()) % 7 or 7
    return stated + datetime.timedelta(days=ahead)


def _context(sentence, stated, break_week):
    """(dates, label) a sentence gives its business: explicit dates, today,
    tomorrow, a weekday; ([], 'next week'|'when the House returns') for a
    week without a day; None when it gives none."""
    dates = []
    for m in EXPLICIT.finditer(sentence):
        month = MONTHS.index(m.group(2)) + 1
        year = int(m.group(4)) if m.group(4) else _year_for(month, stated)
        try:
            dates.append(datetime.date(year, month, int(m.group(3))))
        except ValueError:
            continue
    if dates:
        return dates, None
    if TODAY_WORDS.search(sentence):
        return [stated], None
    if TOMORROW.search(sentence):
        return [stated + datetime.timedelta(days=1)], None
    if RETURN.search(sentence):
        return [], "when the House returns"
    if NEXT_WEEK.search(sentence):
        return [], "next week"
    days = [_next_weekday(stated, m.group(1).title()) for m in WEEKDAY.finditer(sentence)]
    if days:
        # A weekday alone after a statement that announces a constituency
        # week is the weekday of the week the House returns.
        week = datetime.timedelta(days=7 if break_week else 0)
        return [d + week for d in days], None
    return None


def business_points(rows, stated_iso, session=SESSION, url=None):
    """[point] from one Business of the House statement: `rows` are the
    Government House Leader's answer statements [(text, bills JSON)], made on
    `stated_iso`. Each bill named for a day, a week or the House's return;
    each allotted day named with its date; each Ways and Means motion."""
    import json
    stated = datetime.date.fromisoformat(stated_iso)
    # The Hansard's bill links leave a space before the comma ('Bill C-37 , the').
    text = re.sub(r"[ \t]+([,.;:])", r"\1", "\n".join(r[0] or "" for r in rows))
    linked = {}
    for _t, bills in rows:
        for pair in json.loads(bills or "[]"):
            if len(pair) == 2:
                linked.setdefault(pair[1], set()).add(pair[0])
    break_week = bool(re.search(r"constituency week|break week", text, re.I))
    monday = stated + datetime.timedelta(days=(7 - stated.weekday()) % 7 or 7)
    undated_day = {"next week": monday,
                   "when the House returns": monday + datetime.timedelta(days=7 if break_week else 0)}
    out, seen = [], set()
    for para in text.split("\n"):
        ctx = None
        for sentence in SENTENCE.split(para):
            sentence = sentence.strip()
            if not sentence:
                continue
            own = _context(sentence, stated, break_week)
            if own is not None:
                ctx = own
            elif not (ctx is not None and FUTURE.search(sentence)):
                continue
            if PAST.search(sentence) and own is None:
                continue
            dates, label = ctx
            when = [d.isoformat() for d in dates] or [undated_day[label].isoformat()]
            status = "Named in the Business of the House statement of {0}{1}; subject to change".format(
                _long(stated), "" if dates else ", for {0} (the day is not given)".format(label))
            items = []
            for num in dict.fromkeys(BILL_NUM.findall(sentence)):
                if linked.get(num) and session not in linked[num]:
                    continue            # a bill of another Parliament
                st = STAGE.search(sentence)
                title = re.search(SHORT_TITLE.format(re.escape(num)), sentence)
                head = "Bill {0}{1}".format(num, ", " + title.group(1) if title else "")
                one = len(set(BILL_NUM.findall(sentence))) == 1
                items.append((num, "{0}{1}".format(head, ": " + st.group(1).lower() if st and one
                                                     else ""), [bill_ref(num, session)]))
            if ALLOTTED.search(sentence) and dates:
                items.append(("allotted", "Allotted day (opposition day)", []))
            for m in WAYS_MEANS.finditer(sentence):
                items.append(("wm-" + m.group(1), "Ways and Means motion No. {0}".format(m.group(1)),
                              []))
            for key, title, refs in items:
                for d in when[:1] if key != "allotted" else when:
                    k = (key, d)
                    if k in seen:
                        continue
                    seen.add(k)
                    out.append(agenda.point(
                        "hoc-bus-{0}-{1}-{2}".format(stated_iso, key, d), d, title,
                        body="House of Commons", kind="plenary",
                        detail="Business of the House (the Government House Leader, {0})".format(
                            _long(stated)),
                        refs=refs, url=url, status=status, text=sentence))
    return out


def named_days(rows, stated_iso):
    """Every day the statement names explicitly, or as today or tomorrow:
    the days the House says it sits."""
    stated = datetime.date.fromisoformat(stated_iso)
    out = set()
    for text, _b in rows:
        for sentence in SENTENCE.split(text or ""):
            if EXPLICIT.search(sentence) or TOMORROW.search(sentence):
                got = _context(sentence, stated, False)
                if got and got[0]:
                    out.update(d.isoformat() for d in got[0] if d.weekday() < 5)
    return sorted(out)


def _long(d):
    return "{0} {1} {2} {3}".format(WEEKDAYS[d.weekday()], d.day, MONTHS[d.month - 1], d.year)


def latest_business(conn, today):
    """(statement date, [(text, bills)], sitting url) of the latest Business
    of the House answer at most BUSINESS_FRESH_DAYS old, or None."""
    since = (datetime.date.fromisoformat(today) - datetime.timedelta(days=BUSINESS_FRESH_DAYS)).isoformat()
    try:
        row = conn.execute("SELECT MAX(sitting_date) FROM ca_house_business WHERE answer=1 AND "
                           "sitting_date >= ? AND sitting_date <= ?", (since, today)).fetchone()
    except Exception:                                   # noqa: BLE001 - an older store
        return None
    if not row or not row[0]:
        return None
    rows = conn.execute("SELECT text, bills, url FROM ca_house_business WHERE answer=1 AND "
                        "sitting_date=? ORDER BY seq", (row[0],)).fetchall()
    return row[0], [(r[0], r[1]) for r in rows], (rows[0][2] if rows else None)


def held_sittings(conn, start, end):
    try:
        return [r[0] for r in conn.execute(
            "SELECT DISTINCT date FROM ca_sittings WHERE date >= ? AND date <= ? ORDER BY date",
            (start, end))]
    except Exception:                                   # noqa: BLE001
        return []


def fill_from_store(conn, today, days, fetched, log=print):
    """`fetched` plus what the store holds for the House's pages that refused
    us: the committee meetings ahead from openparliament.ca (with their study
    titles), the Business of the House for the Projected Order of Business,
    and sitting days for the calendar."""
    from src import ca_store
    end = (datetime.date.fromisoformat(today) + datetime.timedelta(days=days)).isoformat()
    points, notes = list(fetched.points), []
    next_sitting = fetched.next_sitting
    if _refused(fetched, HOUSE_MEETINGS_GAP):
        got, titled = committee_points(conn, today, end)
        points += got
        notes.append("House committees: {0} meeting(s) ahead, {1} with study titles, from {2}".format(
            len(got), titled, ca_store.OPENPARLIAMENT_CREDIT))
    stmt = None
    if _refused(fetched, PROJECTED_GAP) or _refused(fetched, CALENDAR_GAP):
        stmt = latest_business(conn, today)
    if _refused(fetched, PROJECTED_GAP):
        if stmt:
            date, rows, url = stmt
            got = [p for p in business_points(rows, date, url=OPENPARL_SITE + url if url else None)
                   if today <= p["date"] <= end]
            points += got
            notes.append("the House's business ahead: {0} item(s) from the Business of the House "
                         "statement of {1}, the Hansard via {2}".format(
                             len(got), date, ca_store.OPENPARLIAMENT_CREDIT))
        else:
            notes.append("the House's business ahead: no Business of the House statement in the "
                         "last {0} days".format(BUSINESS_FRESH_DAYS))
    if _refused(fetched, CALENDAR_GAP):
        named = [d for d in (named_days(stmt[1], stmt[0]) if stmt else []) if today <= d <= end]
        held = held_sittings(conn, today, end)
        seen = {p["item_id"] for p in points}
        for d in sorted(set(named) | set(held)):
            if "house-sitting-" + d in seen:
                continue
            points.append(agenda.point(
                "house-sitting-" + d, d, "Sitting day ({0})".format(
                    "held: the Hansard, via openparliament.ca" if d in held
                    else "named in the Business of the House statement"),
                body="House of Commons", kind="plenary", status="sitting"))
        ahead = sorted(set(named) | set(held))
        next_sitting = next_sitting or (ahead[0] if ahead else None)
        notes.append("the House sitting calendar was not read: {0} sitting day(s) to {1} from the "
                     "Business of the House and the Hansard, via {2}".format(
                         len(ahead), end, ca_store.OPENPARLIAMENT_CREDIT))
    if not notes:
        return fetched
    for n in notes:
        log("ca-agenda: " + n)
    joined = "; ".join(x for x in [fetched.note] + notes if x)
    return agenda.fetched(points, next_sitting=next_sitting,
                          note=joined[:1].upper() + joined[1:], gaps=fetched.gaps)


# --- the fetch ---------------------------------------------------------------------------

def fetch(client, today, days, log=print):
    end = (datetime.date.fromisoformat(today) + datetime.timedelta(days=days)).isoformat()
    points, gaps, notes = [], [], []
    next_sitting = None

    def read(url, slug, what):
        try:
            return client.get_text(url, FEED, slug)
        except FetchError as exc:
            # A refusal says so up front: the message's own status can fall
            # past the clip, and fill_from_store reads it (22 October 2026).
            refused = refusal_status(exc) or getattr(exc, "host_skipped", False)
            gaps.append("{0} unreadable: {1}{2}".format(what, "refused; " if refused else "",
                                                        str(exc)[:100]))
            return None

    page = read(HOUSE_MEETINGS.format(today), "house-meetings-" + today, "House committee meetings")
    if page is not None:
        got = [p for p in parse_house_meetings(page, today) if p["date"] <= end]
        points += got
        last = max((p["date"] for p in got), default=None)
        notes.append("House committees: {0} meeting(s) noticed{1}".format(
            len(got), " to " + last if last else ""))
    page = read(PROJECTED, "house-projected-" + today, "the House's Projected Order of Business")
    if page is not None:
        date, sitting, got = parse_projected(page)
        if date and date >= today:
            points += got
            notes.append("the House's Projected Order of Business covers sitting {0} ({1}) "
                         "only".format(sitting, date))
        elif date:
            notes.append("the House's latest Projected Order of Business is for {0}, past".format(
                date))
    page = read(CALENDAR, "house-calendar-" + today, "the House sitting calendar")
    if page is not None:
        days_ = parse_calendar(page)
        ahead = [d for d in days_ if d >= today]
        next_sitting = ahead[0] if ahead else None
        within = [d for d in ahead if d <= end]
        notes.append("the House sits on {0} day(s) to {1}".format(len(within), end))
        # The sitting days themselves, as plenary points (19 October 2026), so
        # the countdown's sitting-days line names the House's days this week
        # even when its Order of Business for them is not yet published. A
        # sitting day carries no business and is never on our ground by itself.
        seen = {p["item_id"] for p in points}
        for d in within:
            if "house-sitting-" + d not in seen:
                points.append(agenda.point("house-sitting-" + d, d, "Sitting day (the House sitting "
                                           "calendar)", body="House of Commons", kind="plenary",
                                           url=CALENDAR, status="sitting"))
    page = read(SENATE_MEETINGS.format(SESSION), "senate-meetings-" + today,
                "Senate committee meetings")
    if page is not None:
        got = [p for p in parse_senate_meetings(page, today) if p["date"] <= end]
        points += got
        notes.append("Senate committees: {0} meeting(s) scheduled".format(len(got)))
    index = read(SENATE_OP_INDEX, "senate-op-index-" + today, "the Senate's Order Paper list")
    op = latest_order_paper(index) if index else None
    if op:
        url, session, issue, date = op
        if date >= today:
            page = read(url, "senate-op-{0}".format(date), "the Senate's Order Paper")
            if page is not None:
                got = parse_order_paper(page, date, session, url, issue)
                points += got
                notes.append("the Senate's Order Paper for {0}: {1} bill item(s) that may be "
                             "called".format(date, len(got)))
        else:
            notes.append("the Senate's latest Order Paper is for {0}, past".format(date))
    elif index is not None:
        gaps.append("the Senate's Order Paper list links no issue")
    log("ca-agenda: " + "; ".join(notes))
    return agenda.fetched(points, next_sitting=next_sitting,
                          note=("; ".join(notes)[:1].upper() + "; ".join(notes)[1:]) or None,
                          gaps=gaps)
