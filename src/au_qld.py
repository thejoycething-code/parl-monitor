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
# The Northern Territory (9 December 2026): Wikipedia's list of the 2024 to 2028 Assembly, columns Name, Party,
# Electorate, Term in office; nt.gov.au's Assembly pages sit behind a firewall that refuses us.
NT_URL = "https://en.wikipedia.org/wiki/Members_of_the_Northern_Territory_Legislative_Assembly,_2024%E2%80%932028"
NT_RAW = os.path.join("data", "raw", "au-nt")
# Victoria (9 December 2026): the 2022 to 2026 Assembly, the same columns; its Question Time archive is that
# Parliament's (the next was elected on 28 November 2026).
VIC_URL = "https://en.wikipedia.org/wiki/Members_of_the_Victorian_Legislative_Assembly,_2022%E2%80%932026"
VIC_RAW = os.path.join("data", "raw", "au-vic")
# the 61st Parliament (elected 28 November 2026; its first Question Time 21 December), its own list's columns
VIC_NEW = datetime.date(2026, 11, 28)
VIC_URL_NEW = "https://en.wikipedia.org/wiki/Members_of_the_Victorian_Legislative_Assembly,_2026%E2%80%932030"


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


def parse_nt(page):
    """The Northern Territory list's first table (Name, Party, Electorate, Term) -> [(member, electorate, party)]
    of the sitting members."""
    table = re.search(r'<table class="wikitable.*?</table>', page, re.S)
    out = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", table.group(0) if table else "", re.S):
        cells = [_text(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)]
        cells = [c for c in cells if c]                     # a party colour cell is empty (or markup, Victoria's)
        if len(cells) >= 4 and re.search(r"present\s*$", cells[-1]):
            name = re.sub(r"\s*(\[.*|\.mw-parser-output.*)$", "", cells[0])
            out.append((re.sub(r"^Hon\.? ", "", name).strip(), cells[-2], cells[-3]))
    return out


def parse_vic(page):
    """The 2026 to 2030 Victorian list (Portrait, Member "(born 1975)", party colour, Party, Electorate, Years in
    office "2010–current", Ref) -> [(member, electorate, party)] of the sitting members."""
    table = re.search(r'<table class="wikitable.*?</table>', page, re.S)
    out = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", table.group(0) if table else "", re.S):
        cells = [_text(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)]
        cells = [re.split(r"\s*\{\{", c)[0].strip() for c in cells]      # a stray "{{cite web|..." after a cell
        k = next((k for k, c in enumerate(cells) if re.search(r"[–-]\s*(current|present)\s*$", c)), None)
        if k is None or k < 3:
            continue
        name = re.sub(r"\s*\((?:born|b\.)[^)]*\)\s*$", "", next((c for c in cells if c), ""))
        seat = re.split(r"\s*(?:\{\{|\[)", cells[k - 1])[0].strip()
        if name and seat:
            out.append((re.sub(r"^Hon\.? ", "", name).strip(), seat, cells[k - 2]))
    return out


def roster(get=_get, today=None, cc="au-qld", day=None):
    """[(member, electorate, party)], from today's archived copy when there is one. Victoria's for a sitting `day`
    on or after the 2026 election is the new Parliament's."""
    url, raw, read = {"au-nt": (NT_URL, NT_RAW, parse_nt), "au-vic": (VIC_URL, VIC_RAW, parse_nt)}.get(
        cc, (URL, RAW, parse))
    name = "wikipedia-members.html"
    if cc == "au-vic" and (day or today or datetime.date.today()) >= VIC_NEW:
        url, read, name = VIC_URL_NEW, parse_vic, "wikipedia-members-2026.html"
    today = today or datetime.date.today()
    folder = os.path.join(raw, today.isoformat())
    path = os.path.join(folder, name)
    if not os.path.exists(path):
        body = get(url)
        os.makedirs(folder, exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, encoding="utf-8", errors="replace") as fh:
        return read(fh.read())
