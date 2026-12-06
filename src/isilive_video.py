"""New Brunswick's and Nunavut's sittings, for the clip lane: each Legislature's own video, heard on request.

Chris, 6 December 2026 (08:47): "Ignore robots for the New Brunswick and Nunavut video host". Both Assemblies
post each sitting day whole as an MP4 on video.isilive.ca, whose robots.txt disallows everything: read past it
for requested clips only (the video, never anything else there), under our own user agent, one file at a time.
The pages that list them obey their own robots.txt: legnb.ca's webcasts (Crawl-delay 10, honoured) give each
sitting's page ("61st Legislature | 3rd Session | Daily Sitting #20", "December 4, 2026"), whose player names
the file (video.isilive.ca/download/gnb/sessions/61-3/2026-12-04_flr.mp4); assembly.nu.ca/webcasts lists
Nunavut's files by day (video.isilive.ca/download/nunavut/2026/2026-11-05-eng.mp4, the English
interpretation; "-flo" is the floor sound). Neither has captions or a timed record, so a sitting is heard on
the Mini when first asked for (src/heard.py), and its Speaker's calls are read by riding ("I recognize the
member for Tantramar"), as Ontario's are.
"""

import datetime
import html
import re
import time

NB_LIST = "https://www.legnb.ca/en/webcasts"
NB_PAGE = "https://www.legnb.ca/en/webcasts/%s"
NU_LIST = "https://www.assembly.nu.ca/webcasts"
NB_DELAY = 10.0          # legnb.ca's robots.txt: Crawl-delay 10
HOUSES = {"ca-nb": "the Legislative Assembly of New Brunswick", "ca-nu": "the Legislative Assembly of Nunavut"}
_last = [0.0]


def _get(url):
    from src import es_video
    return es_video._get(url)


def _polite(url, get, sleep=time.sleep, clock=time.monotonic):
    wait = min(NB_DELAY, NB_DELAY - (clock() - _last[0]))   # never longer than the delay, whatever the clock did
    if wait > 0 and _last[0]:
        sleep(wait)
    try:
        return get(url).decode("utf-8", "replace")
    finally:
        _last[0] = clock()


def nb_sittings(page):
    """The webcasts list -> [(webcast id, day)] of the House's daily sittings (not committees)."""
    out = []
    for m in re.finditer(r'<a href="/en/webcasts/(\d+)">(.*?)</article>', page, re.S):
        text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", m.group(2))).split())
        if not re.search(r"Daily Sitting", text, re.I):
            continue
        d = re.search(r"([A-Z][a-z]+ \d{1,2}, \d{4})", text)
        if d:
            out.append((m.group(1), datetime.datetime.strptime(d.group(1), "%B %d, %Y").date()))
    return out


def nb_file(page):
    m = re.search(r"(?:https?:)?//video\.isilive\.ca/download/gnb/sessions/[^\"'<\s]+?_flr\.mp4", page)
    return ("https:" + m.group(0)) if m and m.group(0).startswith("//") else (m.group(0) if m else None)


def nu_files(page):
    """The webcasts page -> {day: English MP4} of the House's sittings (not "...Oath", "...LF" extras)."""
    out = {}
    for m in re.finditer(r"(?:https?:)?//video\.isilive\.ca/download/nunavut/\d{4}/(\d{4}-\d\d-\d\d)-eng\.mp4", page):
        url = m.group(0) if m.group(0).startswith("http") else "https:" + m.group(0)
        out[datetime.date.fromisoformat(m.group(1))] = url
    return out


def sitting(cc, day, get=_get):
    """The day's sitting MP4 on video.isilive.ca, or None when the House didn't sit (or hasn't posted it)."""
    if cc == "ca-nu":
        return nu_files(get(NU_LIST).decode("utf-8", "replace")).get(day)
    for wid, d in nb_sittings(_polite(NB_LIST, get)):
        if d == day:
            return nb_file(_polite(NB_PAGE % wid, get))
    return None


def key(cc, day):
    return "%s-%s" % (cc, day.isoformat())
