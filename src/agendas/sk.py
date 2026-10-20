"""Slovakia: the Národná rada's sitting programmes (program schôdze) from
its open data.

`General/Meetings?termNr=9` lists the term's sittings (schôdze) with their
first day and, once closed, their last; a sitting appears there once the
Speaker has convened it, about a week before it opens. Its programme,
`General/MeetingProgram?termNr=9&meetingNr=<n>`, is the order of business
point by point, each with the print it takes (`billNr`, the tlač) and the
Speaker's notes ('druhé čítanie', who presents it). Measured 11 October
2026: the 61st sitting (15 September to 9 October) had 120-odd points; no
later sitting was convened yet. The year's schedule (harmonogram schôdzí)
is a document on the web site and is not read.

The programme does not say which day a point is taken: a point is dated to
its sitting's first day, or, for a sitting already open, to the day the
agenda is read (the point is still to be taken or under way), and the body
names the sitting. Points 9999 are the standing items (question time,
interpellations).

Refs are print keys ('9/1324'), the keys of sk_bills and
config/watchlist-sk.yaml. robots.txt: none (404), 11 October 2026.

AN OPEN SITTING'S endDate IS ITS LATEST DAY SO FAR (fixed 20 October 2026).
The agenda stored nothing on its three runs (12, 13 and 20 October) while
the 61st sitting was still sitting. Measured in the archived replies: on 12
October `Meetings` gave the 61st an endDate of 9 October, on 13 October of
12 October, on 20 October of 16 October. The open data moves endDate on as
the sitting sits, so an open sitting always looks closed yesterday, and the
first version (open = endDate on or after today) dropped it every time. An
endDate of null is no better a sign: the one-day 62nd and 63rd sittings (16
September) and the 2nd (November 2023) still carry null.

So a sitting counts as possibly open when it sat within OPEN_DAYS of the
read (its endDate, or its first day when endDate is null). Nothing in the
open data says whether it has closed, so its points are listed only while
not yet voted (any vote of that sitting in `Voting/Votings` on the point's
print takes the point off), each with a status that says the sitting may
have closed, and the Coverage note names the day it last sat. A sitting
convened ahead is read as before.

robots.txt and the bot check (20 October 2026): www.nrsr.sk now answers
the laptop with a BunkerWeb "Bot Detection" page, the open data included,
and its new robots.txt disallows everything. The open data is a documented
API (robots_guard.DOCUMENTED_APIS) and the Mini's runs still got JSON on 20
October; a bot-check page is never worked around: it reads as unreadable
JSON, a gap, and the last good read stands.
"""

from __future__ import annotations

import datetime

from src import agenda
from src.http import FetchError

CC = "sk"
SOURCE = "the Národná rada's open data, Meetings and MeetingProgram"
BILLS = ("sk_bills", "bill_key", "title")
FEED = "sk-agenda"
TERM = 9
OPENDATA = "https://www.nrsr.sk/opendata/1/sk/"
MEETINGS = OPENDATA + "General/Meetings?termNr={0}".format(TERM)
PROGRAM = OPENDATA + "General/MeetingProgram?termNr={0}&meetingNr={1}"
WEB_PROGRAM = "https://www.nrsr.sk/web/Default.aspx?sid=schodze/program&CisSchodze={0}"
VOTINGS = OPENDATA + "Voting/Votings?termNr={0}".format(TERM)
# A sitting that sat this many days before the read may still be open (see
# the module note): the Národná rada sits in blocks with gaps of up to a week.
OPEN_DAYS = 7


def last_day(m):
    """The latest day a sitting is known to have sat: endDate, else its first day."""
    return (m.get("endDate") or m.get("beginDate") or "")[:10]


def upcoming(meetings, today):
    """Sittings that open on or after `today`, or that sat within OPEN_DAYS
    of it and so may still be open."""
    since = (datetime.date.fromisoformat(today) - datetime.timedelta(days=OPEN_DAYS)).isoformat()
    out = []
    for m in meetings or []:
        begin = (m.get("beginDate") or "")[:10]
        if not begin:
            continue
        if begin >= today or last_day(m) >= since:
            out.append(m)
    return sorted(out, key=lambda m: m.get("beginDate") or "")


def voted_prints(votings, meeting_nr):
    """{print number} with a recorded vote in the sitting (the open data's
    billNr, '1319')."""
    out = set()
    for v in votings or []:
        if v.get("meetingNr") == meeting_nr and str(v.get("billNr") or "").strip():
            out.update(b.strip() for b in str(v.get("billNr")).replace(";", ",").split(",")
                       if b.strip())
    return out


def parse_program(rows, meeting, today, voted=None):
    """Points from one sitting's programme. For a sitting already under way
    (it opened before `today`), `voted` is the set of prints the sitting has
    voted on: those points are taken and left out."""
    begin = (meeting.get("beginDate") or "")[:10]
    date = begin if begin >= today else today
    number = meeting.get("meetingNr")
    body = "Plenary, {0}".format(meeting.get("description") or "{0}. schôdza".format(number))
    status = None
    if begin < today:
        body += " (open since {0})".format(begin)
        sat = last_day(meeting)
        if sat and sat < today:
            status = "Not yet voted; the sitting last sat on {0} and may have closed".format(sat)
    out = []
    for r in rows or []:
        title = r.get("description") or ""
        if not title.strip():
            continue
        point_nr = r.get("pointNr")
        notes = " ".join(x for x in (r.get("description2"), r.get("description3")) if x) or None
        bill = str(r.get("billNr") or "").strip()
        prints = [b.strip() for b in bill.replace(";", ",").split(",") if b.strip().isdigit()]
        if voted and prints and any(p in voted for p in prints):
            continue
        refs = ["{0}/{1}".format(TERM, b) for b in prints]
        out.append(agenda.point("{0}-{1}".format(number, r.get("id")), date, title, body,
                                "plenary", detail=notes, refs=refs,
                                url=WEB_PROGRAM.format(number),
                                status="Standing item" if point_nr == 9999 else status))
    return out


def fetch(client, today, days, log=print):
    end = (datetime.date.fromisoformat(today) + datetime.timedelta(days=days)).isoformat()
    try:
        meetings = client.get_json(MEETINGS, FEED, "meetings-term{0}".format(TERM))
    except (FetchError, ValueError) as exc:
        return agenda.fetched([], gaps=["Meetings unreadable: {0}".format(str(exc)[:120])])
    ahead = [m for m in upcoming(meetings, today) if (m.get("beginDate") or "")[:10] <= end]
    points, gaps, votings, notes = [], [], None, []
    for m in ahead:
        try:
            rows = client.get_json(PROGRAM.format(TERM, m.get("meetingNr")), FEED,
                                   "program-{0}".format(m.get("meetingNr")))
        except (FetchError, ValueError) as exc:
            gaps.append("programme of sitting {0} unreadable: {1}".format(
                m.get("meetingNr"), str(exc)[:80]))
            continue
        voted = None
        if (m.get("beginDate") or "")[:10] < today:
            if votings is None:
                try:
                    votings = client.get_json(VOTINGS, FEED, "votings-term{0}".format(TERM),
                                              timeout=120)
                except (FetchError, ValueError) as exc:
                    votings = []
                    gaps.append("Votings unreadable, so points already voted cannot be told "
                                "apart: {0}".format(str(exc)[:80]))
            if not votings:
                # Without the votes a stale programme would read as business
                # ahead: an open sitting is skipped rather than guessed.
                continue
            voted = voted_prints(votings, m.get("meetingNr"))
            if last_day(m) < today:
                notes.append("the {0} last sat on {1}; the open data does not say whether it "
                             "has closed, so only its points not yet voted are listed".format(
                                 m.get("description") or "sitting {0}".format(m.get("meetingNr")),
                                 last_day(m)))
        points += parse_program(rows, m, today, voted)
    starts = [max((m.get("beginDate") or "")[:10], today) for m in ahead
              if (m.get("beginDate") or "")[:10] >= today or last_day(m) >= today]
    if notes:
        note = "; ".join(notes)
        note = note[:1].upper() + note[1:]
    elif not ahead:
        note = "No sitting is convened yet; the next appears about a week before it opens"
    else:
        note = None
    return agenda.fetched(points, next_sitting=min(starts) if starts else None, note=note,
                          gaps=gaps)
