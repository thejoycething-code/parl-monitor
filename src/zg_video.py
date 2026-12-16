"""The Kantonsrat of Zug's own archive (16 December 2026), for the clip lane by name and day.

zg.ch's livestream page lists every half-day's player ("30. April 2026 - Nachmittag", ?live=<id>); the player's public
/live/<id>/data.json names the archive film, whose /videos/<id>/data.json gives MP4s and German subtitles. The chair calls
each speaker with a title ("Ich gebe das Wort dem Motionär, Herr Kantonsrat Alexander Haslimann", "Kantonsrätin Barbara
Gysel hat das Wort", "Für die GLP spricht Kantonsrat Reto Vogel"), so nothing needs hearing on the Mini.
"""

import datetime
import json
import re

HOUSES = {"ch-zg": "Kantonsrat des Kantons Zug"}
LANG = "de"
PAGE = "https://zg.ch/de/kantonsrat/livestream-kantonsratssitzung"
BASE = "https://kantonzug.euvideocdn.com"
MONTHS = ("januar", "februar", "märz", "april", "mai", "juni", "juli", "august", "september", "oktober", "november", "dezember")
TITLES = {"kantonsrat", "kantonsratin", "regierungsrat", "regierungsratin", "landammann", "landamann", "frau", "herr", "stimmenzahler",
          "stimmenzahlerin", "statthalter", "statthalterin"}
BACK, AHEAD = 12, 14                # words either side of "das Wort" in which the chair names them
LONGEST, OPEN_END = 900.0, 600.0


def _get(url, data=None):
    from src.ars_video import _get as get
    return get(url, data)


def players(page):
    """{day: [(player id, "Vormittag")]} of the livestream page, in its own order."""
    out = {}
    for d, month, year, half, live in re.findall(
            r'\\*"text\\*":\\*"(\d{1,2})\.\s*([A-Za-zä]+)\s+(\d{4})\s*([^"\\]*)\\*",\\*"href\\*":\\*"%s/player/index\.html\?live=(\w+)'
            % re.escape(BASE), page or ""):
        if month.lower() in MONTHS:
            out.setdefault(datetime.date(int(year), MONTHS.index(month.lower()) + 1, int(d)), []).append((live, half.strip(" -–")))
    return {d: sorted(set(v), key=lambda x: (x[1] != "Vormittag", x[1])) for d, v in out.items()}


def sitting(cc, day, get=_get):
    """The day's films [(mp4, seconds, "Vormittag")]; their subtitles go where file_clips looks for words."""
    from src import us_committees as uc
    from src.us_houselive import cues
    out = []
    for live, half in players(get(PAGE)).get(day, ()):
        film = (json.loads(get("%s/live/%s/data.json" % (BASE, live))) or {}).get("archiveVideo")
        if not film:
            continue                                    # not sat yet, or not kept
        d = json.loads(get("%s/videos/%s/data.json" % (BASE, film)))
        mp4 = {x["name"]: x["url"] for x in (d.get("src") or {}).get("mp4") or []}
        url = mp4.get("720p") or next(iter(mp4.values()), None)
        if not url:
            continue
        track = next((t["url"] for t in d.get("texttracks") or [] if t.get("language", "").startswith("de")), None)
        if track:
            words = []
            for a, b, text in cues(get(track)):
                bits = text.split()
                words += [(a + (b - a) * n / len(bits), w) for n, w in enumerate(bits)]
            uc.CAPTIONED[url] = words
        out.append((url, d.get("duration"), half))
    return out


def key(cc, day, n):
    return "%s-%s-%d" % (cc, day.isoformat(), n)


def turns(words, name, url=""):
    """[(from, to, heard)]: the member's turns, from the chair's handover that names them to the next handover. The subtitles
    spell names by ear ("Barbara Giesel" for Gysel): a near surname counts after the first name."""
    from src import es_video as ev
    from src import latam_turns as lt
    said = [re.sub(r"^\W+|\W+$", "", ev.fold(str(w))) for _t, w in words]
    marks = [i for i, w in enumerate(said) if (w == "wort" and i and said[i - 1] == "das" and said[max(0, i - 2)] not in ("fur", "genau", "ist", "das"))
             or (w == "spricht" and i + 1 < len(said) and TITLES & set(said[i + 1:i + 3]))]
    names = lt.tokens(name)
    if not names:
        return []
    out, done = [], -1
    for n, i in enumerate(marks):
        if i <= done:
            continue
        lo = max(marks[n - 1] + 1 if n else 0, i - BACK)
        hit, named = None, False
        for k in range(lo, min(len(words), i + AHEAD)):
            if k > i and named and str(words[k - 1][1])[-1:] in ".?!":
                break                                   # somebody has been called by now, and is speaking
            named = named or said[k] in TITLES
            exact, close = said[k] == names[-1], lt.near(names[-1], said[k]) >= lt.NEAR
            before = said[max(0, k - 3):k]
            first = len(names) > 1 and any(lt.near(names[0], b) >= lt.NEAR for b in before)
            if close and first or exact and before and before[-1] in TITLES:
                hit = k
        if hit is None:
            continue
        if any(said[k] == "verzichtet" for k in range(max(hit, i), min(len(words), max(hit, i) + 10))):
            continue                                    # "Er verzichtet."
        at = max(hit, i)
        while n + 1 < len(marks) and marks[n + 1] <= at + 6:        # "Herr Kantonsrat X. Sie haben das Wort."
            n += 1
            at = max(at, marks[n])
        done = at
        for k in range(at, min(len(words) - 1, at + 9)):            # "... das Wort für die ALG-Fraktion."
            if str(words[k][1])[-1:] in ".,!?" and k >= at:
                at = k
                break
        start = words[min(at + 1, len(words) - 1)][0]
        stop = words[marks[n + 1]][0] if n + 1 < len(marks) else start + OPEN_END
        stop = min(stop, start + LONGEST, words[-1][0])
        if stop - start > 5:
            heard = re.sub(r"\W+$", "", str(words[hit][1]))
            out.append((start, stop, "" if said[hit] == names[-1] else heard))
    return out
