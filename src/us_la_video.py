"""Louisiana's House and Senate floor sessions, for the clip lane: each chamber's own MP4, heard on request.

Both chambers list each month's video on a page of their own (house.louisiana.gov/H_Video/2026/May2026.aspx;
senate.la.gov/s_video/2026/may.aspx), a row per meeting ("May 5, 1:00 PM, HCHAM" is the House floor, the
Senate's is "Chamber"), whose player names the file under /VOD/ (house/2026/May/0505_26_26RS ->
/VOD/house/2026/may/0505_26_26rs.mp4; a long day comes in parts: 0528_26_26RS, 0528_26_26RS2). The files are
public MP4s with byte ranges, and neither site's robots.txt disallows them. There are no captions or timed
records, so a floor session is heard on the Mini when first asked for (src/heard.py), and the chair's
recognition read by name ("the chair recognizes Representative Smith"), as the YouTube chambers' are.
Checked 7 December 2026.
"""

import datetime
import html
import re

HOUSES = {
    "us-la-house": ("Louisiana House", "https://house.louisiana.gov", "HCHAM"),
    "us-la-sen": ("Louisiana Senate", "https://senate.la.gov", "Chamber"),
}


def _get(url):
    from src import es_video
    return es_video._get(url)


def month_page(cc, day):
    _name, base, _room = HOUSES[cc]
    if cc == "us-la-house":
        return "%s/H_Video/%d/%s%d.aspx" % (base, day.year, day.strftime("%b"), day.year)
    return "%s/s_video/%d/%s.aspx" % (base, day.year, day.strftime("%B").lower())


def floor(cc, page, day):
    """The month's page -> the floor session's parts on `day`, as player paths ("house/2026/May/0505_26_26RS"),
    in the page's order; [] when the chamber did not sit."""
    _name, _base, room = HOUSES[cc]
    want = "%s %d," % (day.strftime("%B"), day.day)
    labels = list(re.finditer(r'<span id="[^"]*dtlLabel[^"]*">(.*?)</span>', page, re.S))
    out = []
    for n, m in enumerate(labels):
        text = " ".join(html.unescape(m.group(1)).split())
        if not text.startswith(want) or not text.rstrip().endswith(", " + room):
            continue
        stop = labels[n + 1].start() if n + 1 < len(labels) else len(page)
        for v in re.findall(r"VideoArchivePlayer\.aspx\?v=([A-Za-z0-9_/]+)", page[m.end():stop]):
            if v not in out:
                out.append(v)
    return out


def mp4(cc, part):
    return "%s/VOD/%s.mp4" % (HOUSES[cc][1], part.lower())


def sitting(cc, day, get=None):
    """The floor session's MP4s on `day`, in order ([] when the chamber did not sit)."""
    page = (get or _get)(month_page(cc, day)).decode("utf-8", "replace")
    return [mp4(cc, p) for p in floor(cc, page, day)]


def key(cc, day, n=0):
    return "%s-%s%s" % (cc, day.isoformat(), "-%d" % (n + 1) if n else "")
