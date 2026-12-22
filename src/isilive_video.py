"""New Brunswick's, Nunavut's and Saskatchewan's sittings, for the clip lane: each Legislature's own video, heard on
request.

Chris, 6 December 2026 (08:47): "Ignore robots for the New Brunswick and Nunavut video host". Both Assemblies
post each sitting day whole as an MP4 on video.isilive.ca, whose robots.txt disallows everything: read past it
for requested clips only (the video, never anything else there), under our own user agent, one file at a time.
The pages that list them obey their own robots.txt: legnb.ca's webcasts (Crawl-delay 10, honoured) give each
sitting's page ("61st Legislature | 3rd Session | Daily Sitting #20", "December 4, 2026"), whose player names
the file (video.isilive.ca/download/gnb/sessions/61-3/2026-12-04_flr.mp4); assembly.nu.ca/webcasts lists
Nunavut's files by day (video.isilive.ca/download/nunavut/2026/2026-11-05-eng.mp4, the English
interpretation; "-flo" is the floor sound). Neither has captions or a timed record, so a sitting is heard on
the Mini when first asked for (src/heard.py), and its Speaker's calls are read by riding ("I recognize the
member for Tantramar"), as Ontario's are. Nunavut's Speaker calls without "I recognize" ("Member statements.
Member for Tununiq, Mr. Kunuk."), and Whisper mishears its ridings ("Ivy League" for Aivilik), so there the
call is read by riding or by the surname the Speaker adds (`turns_nu`).
"""

import datetime
import difflib
import html
import re
import time

NB_LIST = "https://www.legnb.ca/en/webcasts"
NB_PAGE = "https://www.legnb.ca/en/webcasts/%s"
NU_LIST = "https://www.assembly.nu.ca/webcasts"
NB_DELAY = 10.0          # legnb.ca's robots.txt: Crawl-delay 10
HOUSES = {"ca-nb": "the Legislative Assembly of New Brunswick", "ca-nu": "the Legislative Assembly of Nunavut",
          "ca-sk": "the Legislative Assembly of Saskatchewan", "ca-bc": "the Legislative Assembly of British Columbia"}
# Saskatchewan (8 December 2026): legassembly.sk.ca's "Watch Legislative Proceedings" is Sliq Harmony site 00298 on
# csg001; its keyless API names each day's chamber sitting ("20261202Debates", location "Chamber") and its HLS
SK_HARMONY = "https://csg001-harmony.sliq.net/00298/Harmony/en/api"
SK_DAY = SK_HARMONY + "/Data/GetContentEntityByYMD/%s/-1"
SK_STREAM = SK_HARMONY + "/PowerBrowserData/GetStreamData?id=%d"
# British Columbia (9 December 2026): YouTube carries only Question Period, and serves the Mini only its podcast
# copy; the Assembly's own archive (videoarchive.leg.bc.ca, Sliq Harmony, keyless, linked from each Hansard
# day) has every House sitting whole ("Meeting of the Legislative Assembly", location "House"), morning and
# afternoon apart.
# The archive moved (found 22 December 2026): videoarchive.leg.bc.ca now answers only a relocation notice, and the
# Hansard Video Archive (hansard.leg.bc.ca/VideoArchive, keyless) lists each meeting by category ("Hansard — House —
# Tuesday, May 5, 2026, a.m.") with its HLS named on its Watch page (Media/MeetingStream/<id>/<file>.m3u8). On that
# day it held October 2025 to 6 May 2026 for the House and Committees A and C (the Committee of Supply's two
# sections) to 26 May, and no select committee yet: what it doesn't hold is said so.
BC_ARCHIVE = "https://hansard.leg.bc.ca/VideoArchive"
BC_LIST = BC_ARCHIVE + "/Meetings?SortBy=Oldest&StartDate=%s&CategoryId=%d"
BC_WATCH = BC_ARCHIVE + "/Meetings/Watch/%d"
BC_HOUSE, BC_SUPPLY = (1,), (2, 3)      # the House; Committee A and Committee C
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


# New Brunswick's committees (22 December 2026) are on the same webcasts list ("Standing Committee on Public Accounts -
# December 10, 2026"), each page's player naming its file (data-file_name="committees/<committee>/2026-12-10_flr.mp4").
# A title's date can differ from the list's by a day ("... - November 19, 2026", listed November 18): either is taken.
NB_FILES = "https://video.isilive.ca/download/gnb/"


def nb_committees(page):
    """The webcasts list -> [(webcast id, committee, {days})] of New Brunswick's committee meetings."""
    out = []
    for m in re.finditer(r'<a href="/en/webcasts/(\d+)">(.*?)</article>', page, re.S):
        text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", m.group(2))).split())
        c = re.match(r"((?:Standing|Select|Special) Committee .+?) - ", text)
        if not c:
            continue
        days = {datetime.datetime.strptime(d, "%B %d, %Y").date()
                for d in re.findall(r"[A-Z][a-z]+ \d{1,2}, \d{4}", text[c.end() - 3:])}
        if days:
            out.append((m.group(1), c.group(1), days))
    return out


def nb_committee_file(page):
    """A committee webcast page -> its MP4, or None."""
    from urllib.parse import quote
    m = re.search(r'data-file_name="(committees/[^"]+\.mp4)"', page)
    return NB_FILES + quote(html.unescape(m.group(1))) if m else None


def nb_committee(day, text, get=_get):
    """(committee, key, MP4) of the New Brunswick committee the message names that day (the only one, if one met);
    ValueError with the day's own to choose from."""
    rows = [(wid, name) for wid, name, days in nb_committees(_polite(NB_LIST, get)) if day in days]
    if not rows:
        raise ValueError("New Brunswick's webcasts have no committee meeting on %s." % day.strftime("%-d %B"))
    plain = {"the", "and", "committee", "standing", "select", "special", "on", "of", "legislative", "assembly"}
    said = set(re.findall(r"[a-z]+", text.lower())) - plain
    score = {wid: len(said & set(re.findall(r"[a-z]+", name.lower())) - plain) for wid, name in rows}
    best = [r for r in rows if score[r[0]] == max(score.values()) and (score[r[0]] or len(rows) == 1)]
    if len(best) != 1:
        raise ValueError("Which committee? New Brunswick's met that day: %s." % "; ".join(n for _w, n in rows))
    wid, name = best[0]
    url = nb_committee_file(_polite(NB_PAGE % wid, get))
    if not url:
        raise ValueError("New Brunswick's webcast page gives no recording of the %s's meeting." % name)
    return name, "ca-nb-com-%s" % wid, url


NB_COM_LONGEST = 1000.0      # the chair moves round the room "in 15-minute chunks" (Public Accounts, 10 December 2026)
NB_TITLES = {"mr", "mrs", "ms", "mx", "miss", "dr"}


def turns_nb_com(words, name, roster):
    """[(from, to, as heard)] of a member's turns in a New Brunswick committee (Public Accounts, 10 December 2026,
    heard on the Mini). The chair calls each by title and surname, a sentence of its own ("Mr. Kuhn.", "So Mr.
    Weir? Oh, Mr. Lee.", "If we could move to Ms. Mitten please."). One thanked ("Thank you, Mr. Weir.") is not
    called, nor one named just before another is ("Mr. Weir? Oh, Mr. Lee."). A surname two sitting members share is
    never read. The turn runs to the next call, held to NB_COM_LONGEST."""
    import difflib
    from src import es_video as ev
    last = lambda n: re.sub(r"[^a-z]", "", ev.fold(n.split()[-1])) if n.split() else ""
    lasts = [last(r) for r in roster]
    mine = last(name)
    if not mine or lasts.count(mine) != 1:
        return []
    said = [re.sub(r"[^a-z]", "", ev.fold(w)) for _t, w in words]
    ends = lambda k: words[k][1].rstrip()[-1:] in ".?!" if 0 <= k < len(words) else True

    def known(w):                       # Whisper's spelling of a surname: near one, nearer than the rest
        if w in lasts:
            return w
        near = sorted(((difflib.SequenceMatcher(None, w, f).ratio(), f) for f in set(lasts)), reverse=True)
        return near[0][1] if near and near[0][0] >= 0.8 and (len(near) < 2 or near[0][0] - near[1][0] > 0.1) else None
    calls = []
    for i in range(1, len(words) - 1):
        if said[i - 1] not in NB_TITLES or not said[i]:
            continue
        stop = i if ends(i) else i + 1 if said[i + 1] == "please" and ends(i + 1) else None
        back = []
        for k in range(i - 2, max(-1, i - 6), -1):
            if ends(k):
                break
            back.append(said[k])
        if stop is None or {"thank", "thanks"} & set(back):
            continue                    # "Thank you very much, Mr. Johnston." (not "Thank you. Mr. Kuhn.")
        if any(said[k] in NB_TITLES for k in range(stop + 1, min(stop + 4, len(words)))):
            continue                    # "Mr. Weir? Oh, Mr. Lee.": the later one is called
        who = known(said[i])
        ahead = [w for w in said[stop + 1:stop + 9] if w][:6]
        thanked = "chair" in ahead and {"thank", "thanks"} & set(ahead[:ahead.index("chair")])
        if who or thanked:      # a call by a name not on the roster ("Mr. Kuhn.", a substitute) or shared ("Mr.
            calls.append((words[min(stop + 1, len(words) - 1)][0], who, words[i][1].strip(".?,")))   # LeBlanc.")
            #                     ends the turn before it only when its member thanks the chair: "Good morning, Mr.
            #                     Martin." greets a witness
    out = []
    for n, (t0, who, heard) in enumerate(calls):
        if who != mine:
            continue
        t1 = calls[n + 1][0] if n + 1 < len(calls) else words[-1][0] + 1
        out.append((t0, min(t1, t0 + NB_COM_LONGEST), heard))
    return out


def nu_files(page):
    """The webcasts page -> {day: English MP4} of the House's sittings (not "...Oath", "...LF" extras)."""
    out = {}
    for m in re.finditer(r"(?:https?:)?//video\.isilive\.ca/download/nunavut/\d{4}/(\d{4}-\d\d-\d\d)-eng\.mp4", page):
        url = m.group(0) if m.group(0).startswith("http") else "https:" + m.group(0)
        out[datetime.date.fromisoformat(m.group(1))] = url
    return out


def _text(b):
    return b.decode("utf-8", "replace") if isinstance(b, bytes) else b


def sk_sitting(day, get):
    """The HLS of Saskatchewan's chamber sitting on `day`, or None."""
    import json
    from src import us_floor_video as uv
    rows = [(e.get("ActualStart") or e.get("ScheduledStart") or "", e["Id"])
            for e in (json.loads(_text(get(SK_DAY % day.strftime("%Y%m%d")))) or {}).get("ContentEntityDatas") or []
            if (e.get("Location") or "") == "Chamber" and re.match(r"^\d{8}Debates$", e.get("Title") or "")]
    for _start, eid in sorted(rows):
        got = uv.hls(json.loads(_text(get(SK_STREAM % eid))))
        if got:
            return got[0]
    return None


# Saskatchewan's committees (15 December 2026) are on the same site, titled "20261202Debates-IAJ", in Room 8 or the Chamber
SK_ROOMS = {"IAJ": "Intergovernmental Affairs and Justice", "ECO": "the Economy", "HUS": "Human Services",
            "CCA": "Crown and Central Agencies", "PAC": "Public Accounts", "HOS": "House Services", "PRB": "Private Bills"}
SK_LONGEST = 240.0


def sk_committee(day, text, get=_get):
    """(name, key, HLS) of the committee the message names that day; ValueError with the day's own to choose from."""
    import json
    from src import us_floor_video as uv
    rows = {}
    for e in (json.loads(_text(get(SK_DAY % day.strftime("%Y%m%d")))) or {}).get("ContentEntityDatas") or []:
        m = re.match(r"^\d{8}Debates-([A-Z]{3})$", (e.get("Title") or "").strip())
        if m:
            rows.setdefault(m.group(1), e["Id"])
    if not rows:
        raise ValueError("Saskatchewan's Assembly has no committee meeting on %s in its archive." % day.strftime("%-d %B"))
    plain = {"the", "and", "committee", "standing", "on", "of"}
    said = set(re.findall(r"[a-z]+", text.lower())) - plain
    score = {c: len(said & (set(re.findall(r"[a-z]+", SK_ROOMS.get(c, c).lower())) | {c.lower()}) - plain) for c in rows}
    best = [c for c in rows if score[c] == max(score.values()) and score[c]]
    if len(best) != 1:
        raise ValueError("Which committee? Saskatchewan's met that day: %s." % "; ".join(SK_ROOMS.get(c, c) for c in rows))
    urls = uv.hls(json.loads(_text(get(SK_STREAM % rows[best[0]]))))
    if not urls:
        raise ValueError("Saskatchewan's archive gives no recording of that committee's meeting.")
    return "Standing Committee on " + SK_ROOMS.get(best[0], best[0]), "ca-sk-%s-%s-0" % (best[0].lower(), day.isoformat()), urls[0]


def _ratio(a, b):
    import difflib
    return difflib.SequenceMatcher(None, re.sub(r"[^a-z]", "", _fold(a)), re.sub(r"[^a-z]", "", _fold(b))).ratio()


def turns_sk(words, name, roster):
    """([(from, to, name as heard)], [everyone introduced]) of a member's turns in a Saskatchewan committee. The chair
    introduces who is there ("MLA Jordan McPhail") and then calls "MLA McPhail", which the transcriber also hears as
    "Emily McVeigh": a call is read against those present and not the chair, and the reply says what was heard."""
    said = [re.sub(r"[^\w'-]", "", w) for _t, w in words]
    there, chair = [], None
    for i in range(min(len(said) - 1, 500)):
        near = [(max(_ratio(" ".join(said[i:i + n]), r) for n in (2, 3)), r) for r in roster if said[i][:1].isupper()]
        top = max(near or [(0, None)])
        if top[0] >= 0.72:
            if [w.lower() for w in said[max(0, i - 3):i]] == ["my", "name", "is"]:
                chair = top[1]
            elif top[1] not in there and "for" not in said[max(0, i - 1):i]:        # "sitting in for Leroy Laliberte"
                there.append(top[1])
    there = [r for r in there if r != chair]
    # Manitoba's chair introduces nobody: two names from the election of the chair ("I nominate MLA Stone") are no list
    listed = len(there) > 2 or len(there) > 1 and len(roster) < 10
    pool = there if listed else [r for r in roster if r != chair]
    floor = 0.4 if listed else 0.65
    calls = []
    for i, w in enumerate(said[:-1]):
        title = w.lower() in ("mr", "mrs", "ms", "mx")      # Manitoba's chair: "Mr. Schuler.", "Ms. Robbins."
        if not (title or w.lower() in ("mla", "emily", "emila")) or not said[i + 1][:1].isupper():  # NS: "Emila Wazny"
            continue
        end = words[i + 1][1][-1:] in ".?,!"
        full = " ".join(said[i + 1:i + 3])
        near = sorted(((max(_ratio(said[i + 1], r.split()[-1]), 0 if end else _ratio(full, r)), r) for r in pool), reverse=True)
        at = i + (2 if end else 3)
        if near[0][0] >= (max(floor, 0.8) if title else floor) and at < len(words):
            calls.append((words[at][0], near[0][1], said[i + 1] if end else full, words[i][0]))
    out = []
    for n, (t0, who, heard, _t) in enumerate(calls):
        if who != name or n and calls[n][3] - calls[n - 1][3] < 12 or n + 1 < len(calls) and calls[n + 1][3] - t0 < 12:
            continue                        # the introductions, one after another
        t1 = calls[n + 1][3] if n + 1 < len(calls) else words[-1][0] + 1
        out.append((t0, min(t1, t0 + SK_LONGEST), heard))
    return out, there


def bc_meetings(page, day):
    """[(id, title)] of the meetings on `day` in one Meeting Index page."""
    import html
    page = html.unescape(_text(page))
    out = []
    for m in re.finditer(r'Details/(\d+)">\s*<h6[^>]*>Hansard\s*\W\s*([^<]+)</h6>', page):
        title = re.sub(r"\s+", " ", m.group(2)).strip()
        when = re.search(r"(\w+ \d{1,2}, \d{4})", title)
        try:
            on = datetime.datetime.strptime(when.group(1), "%B %d, %Y").date() if when else None
        except ValueError:
            on = None
        if on == day:
            out.append((int(m.group(1)), title))
    return out


def bc_sittings(day, get, categories=BC_HOUSE):
    """The HLS of each of British Columbia's meetings on `day` in `categories` (the House by default; Committees A
    and C for the Committee of Supply), morning first: [(meeting id, url)]."""
    rows = []
    for cat in categories:
        rows += bc_meetings(get(BC_LIST % (day.isoformat(), cat)), day)
    out = []
    for mid, _title in sorted(rows, key=lambda r: (" p.m." in r[1], r[0])):
        m = re.search(r'["\'](https://[^"\']+/Media/MeetingStream/%d/[^"\']+\.m3u8)' % mid, _text(get(BC_WATCH % mid)))
        if m:
            out.append((mid, m.group(1)))
    return out


def hear_url(url):
    """The file a sitting is heard from: BC's HLS master names its lowest rendition's single fragmented MP4
    ("..._0033.m3u8" -> "..._0033-240p.mp4"), which the hearer fetches whole (heard.WHOLE_FIRST); others as given."""
    if "/VideoArchive/Media/MeetingStream/" in url and url.endswith(".m3u8"):
        return url[:-len(".m3u8")] + "-240p.mp4"
    return url


def sittings(cc, day, get=_get):
    """[(key, url)]: each sitting that day (British Columbia sits mornings and afternoons apart)."""
    if cc in ("ca-bc", "ca-bc-supply"):
        cats = BC_SUPPLY if cc == "ca-bc-supply" else BC_HOUSE
        return [("ca-bc-va-%s-%d" % (day.isoformat(), mid), url) for mid, url in bc_sittings(day, get, cats)]
    one = sitting(cc, day, get)
    return [(key(cc, day), one)] if one else []


def sitting(cc, day, get=_get):
    """The day's sitting MP4 on video.isilive.ca (Saskatchewan's HLS on Sliq), or None when the House didn't sit
    (or hasn't posted it)."""
    if cc == "ca-sk":
        return sk_sitting(day, get)
    if cc == "ca-nu":
        return nu_files(get(NU_LIST).decode("utf-8", "replace")).get(day)
    for wid, d in nb_sittings(_polite(NB_LIST, get)):
        if d == day:
            return nb_file(_polite(NB_PAGE % wid, get))
    return None


def key(cc, day):
    return "%s-%s" % (cc, day.isoformat())


NU_TITLES = ("mr", "ms", "mrs", "miss", "dr")
NU_LONGEST = 1200.0       # a member's statement or question is minutes, not the hour
NU_OPEN = 300.0


def _fold(w):
    from src import es_youtube as yt
    return yt._w([(0, w)], 0)


def _sound(w):
    """An Inuktitut name as heard, spelt plainly: Whisper writes "Kunuk" for Koonoo and "Tonunuk" for Tununiq."""
    w = re.sub(r"[^a-z]", "", w or "")
    for a, b in (("oo", "u"), ("ee", "i"), ("o", "u"), ("e", "i"), ("q", "k"), ("y", "i")):
        w = w.replace(a, b)
    return re.sub(r"(.)\1+", r"\1", w)


def _near(a, b):
    """Whisper's spelling of an Inuktitut name is the roster's ("Anguteluk", Angutialuk; "Kunuk", Koonoo)."""
    a, b = _sound(a), _sound(b)
    return a == b or (min(len(a), len(b)) >= 4 and difflib.SequenceMatcher(None, a, b).ratio() >= 0.75)


def _riding_near(heard, riding):
    """How much of the riding was heard, its words matched by sound (two heard words run together count)."""
    from src import es_youtube as yt
    want = yt.riding_words(riding)
    near = list(heard) + [heard[k] + heard[k + 1] for k in range(len(heard) - 1)]
    if not want:
        return 0.0
    return sum(max([difflib.SequenceMatcher(None, _sound(w), _sound(h)).ratio() for h in near] or [0.0])
               for w in want) / len(want)


def nu_calls(words):
    """[(index of "for", (riding words heard), surname heard or "", index where the speech starts)]: each of the
    Speaker's calls, "Member for Cambridge Bay, Mr. Peterson." at a sentence's start ("Member statements.
    Member for ...", "member statement member for Baker Lake, Mr. Simailuk"), never a member's "... to Ms.
    Angutialuk, member for Aivilik" in a speech."""
    out = []
    for i in range(2, len(words)):
        if _fold(words[i][1]) != "for" or _fold(words[i - 1][1]) != "member":
            continue
        before = words[i - 2][1]
        if not (before.endswith(".") or _fold(before) in ("statement", "statements", "question", "questions")):
            continue
        k = i + 1
        riding = []
        while k < len(words) and k < i + 6 and _fold(words[k][1]) not in NU_TITLES:
            riding.append(_fold(words[k][1]))
            if words[k][1].endswith((",", ".")):
                k += 1
                break
            k += 1
        surname = ""
        if k < len(words) and _fold(words[k][1]) in NU_TITLES and k + 1 < len(words):
            surname = _fold(words[k + 1][1])
            k += 2
        out.append((i, tuple(w for w in riding if w), surname, k))
    out += nu_minister_calls(words)
    return sorted(out)


def nu_minister_calls(words):
    """The Speaker's calls of a minister (22 December 2026), by title and surname at a sentence's start: "Minister
    of Justice, Mr. Hicks.", "Minister of Health, Minister Brewster.", "Minister Hicks.", and the chair's "Mr.
    Mike?" in the Committee of the Whole -> as nu_calls, with no riding heard."""
    out = []
    for i in range(1, len(words)):
        if not words[i - 1][1].endswith((".", "?", "!")):
            continue
        if (_fold(words[i][1]) in NU_TITLES and i + 1 < len(words) and words[i + 1][1].endswith((".", "?"))
                and _fold(words[i + 1][1]) not in NU_TITLES + ("speaker", "chair", "chairman", "chairperson")):     # the Committee of the Whole's chair: "Mr. Mike?"
            out.append((i, (), _fold(words[i + 1][1]), i + 2))
            continue
        if _fold(words[i][1]) not in ("minister", "premier"):
            continue
        k = i
        while k < len(words) and k < i + 12 and (not words[k][1].endswith((".", "?", "!"))
                                                 or _fold(words[k][1]) in NU_TITLES):     # "Mr." doesn't end it
            k += 1
        if k >= len(words) or not words[k][1].endswith((".", "?", "!")):
            continue
        said = [_fold(w[1]) for w in words[i:k + 1]]
        at = next((p for p in range(1, len(said) - 1) if said[p] in NU_TITLES + ("minister", "premier")), None)
        surname = said[at + 1] if at is not None and at + 2 == len(said) else (
            said[1] if len(said) == 2 and said[0] == "minister" else "")
        if surname:
            out.append((i, (), surname, k + 1))
    return out


def _before_clauses(words, k, start, end):
    """`end`, or earlier where the Committee of the Whole turns to a bill's clauses ("Please go to Bill 11 in your
    legislation binder ... Clause 1, agreed. Agreed."): the chair's business is no one's turn (22 December 2026)."""
    while k + 2 < len(words) and words[k][0] < end:
        if words[k][0] > start + 20 and (
                [_fold(w[1]) for w in words[k:k + 3]] == ["please", "go", "to"]
                or (_fold(words[k][1]) == "agreed" and words[k][1].endswith(".")
                    and words[k - 1][1].endswith((".", ",")))):
            return words[k][0]
        k += 1
    return end


def turns_nu(words, name, riding, ridings=()):
    """The member's turns [(from, to)]: from the Speaker's call, by their riding (best among the roster's) or the
    surname the Speaker adds, to the next call."""
    from src import es_youtube as yt
    want = (name or "").split()
    surname = _fold(want[-1]) if want else ""
    calls = nu_calls(words)
    found = []
    for n, (i, heard, said, k) in enumerate(calls):
        mine = _riding_near(heard, riding)
        other = max([_riding_near(heard, r) for r in ridings if r != riding] or [0.0])
        if other >= 0.8 and other > mine:
            continue        # the riding heard is plainly another member's, whatever the surname sounded like
        if not ((mine >= 0.75 and mine > other) or (said and _near(said, surname))):
            continue
        start = words[min(k, len(words) - 1)][0] + 0.3
        end = words[calls[n + 1][0] - 1][0] if n + 1 < len(calls) else start + NU_OPEN
        end = _before_clauses(words, k, start, min(end, start + NU_LONGEST))
        end = yt.closing(words, start, end)
        if end - start > 5:
            found.append((start, end))
    return found
