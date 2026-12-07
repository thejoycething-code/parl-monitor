"""Queensland's Legislative Assembly for the clip lane: the roster its Speaker's calls are matched against.

Fair dealing (Chris, 5 December 2026, 11:42: "Clip all under fair dealing: The Australian states ... The
Australian states would still play as broadcast"): config/clip-sources.yaml `au-qld`. The Parliament's own
channel, "Queensland Parliament Live" on YouTube, streams every sitting whole ("Legislative Assembly Live -
Thursday 3rd December 2026 - Morning Sitting") with English captions, and the Speaker calls members by seat
("I call the member for Redlands. >>"): found by src/es_youtube.py's riding search, as Ontario's are.
www.parliament.qld.gov.au answers our user agent 403 (robots.txt included), so the seats come from Wikipedia's
list of members of the 2024 to 2028 Assembly (CC BY-SA), read at most once a day and archived.
"""

import datetime
import html
import os
import re

URL = "https://en.wikipedia.org/wiki/Members_of_the_Queensland_Legislative_Assembly,_2024%E2%80%932028"
RAW = os.path.join("data", "raw", "au-qld")


def _get(url):
    from src import es_video
    return es_video._get(url)


def _text(fragment):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment or "")).split())


def parse(page):
    """The list's first table -> [(member, electorate, party)] of the sitting members ("2015–present")."""
    table = re.search(r'<table class="wikitable.*?</table>', page, re.S)
    out, seat = [], ""
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", table.group(0) if table else "", re.S):
        cells = [_text(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        if len(cells) == 5:
            seat, party, _colour, name, term = cells
        elif len(cells) == 4:               # a second member of a seat the row above names (a by-election)
            party, _colour, name, term = cells
        else:
            continue
        if re.search(r"present\s*$", term) and seat and name:
            out.append((re.sub(r"\[.*?\]", "", name).strip(), seat, party))
    return out


def roster(get=_get, today=None):
    """[(member, electorate, party)], from today's archived copy when there is one."""
    today = today or datetime.date.today()
    folder = os.path.join(RAW, today.isoformat())
    path = os.path.join(folder, "wikipedia-members.html")
    if not os.path.exists(path):
        body = get(URL)
        os.makedirs(folder, exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, encoding="utf-8", errors="replace") as fh:
        return parse(fh.read())
