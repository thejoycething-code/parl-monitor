"""The Grands Conseils of Vaud, Fribourg and Neuchâtel on Sonomix's archive (16 December 2026), for the clip lane by
name and day.

www.sonomix.ch lists each chamber's sittings by month (/fr/chaines.html?chaine=4&date=2026-11), each at
/fr/seance/gcvd/gcvd_2026-11-24_14-00.html with the whole sitting as one public MP4 (byte ranges) and chapters by
agenda item, which name no speakers. So the sitting is heard on the Mini on first request (src/heard.py) and read for
the chair's "la parole est à ..." (file_clips.us_heard_floor), as Sicily's is.
"""

import html
import re

HOUSES = {"ch-vd": "Grand Conseil du canton de Vaud", "ch-fr": "Grand Conseil du canton de Fribourg",
          "ch-ne": "Grand Conseil de Neuchâtel"}
CHAINS = {"ch-vd": (4, "gcvd"), "ch-fr": (12, "gcfr"), "ch-ne": (3, "gcne")}
LANG = "fr"
BASE = "https://www.sonomix.ch"


def _get(url, data=None):
    from src.ars_video import _get as get
    return get(url, data)


def marker(_cc):
    from src import es_youtube as yt
    return yt.mark_parole


CHAPTERS = {}                       # a film's chapter starts, in seconds, as its page gives them
TITLES = {"monsieur", "madame", "m", "mme", "depute", "deputee", "collegue", "conseiller", "conseillere", "president", "presidente"}


def turns(words, name, url=""):
    """[(from, to, heard)]: the member's turns from the chair's "la parole à notre collègue Mathilde Marendaz" to the next
    handover or the archive's next chapter. Whisper spells a name by ear ("Maranda"), so a word near the surname counts
    when the first name or a title stands just before it."""
    from src import es_youtube as yt
    from src import latam_turns as lt
    names = lt.tokens(name)
    if not names:
        return []
    said, heard = list(words), {}
    joined = "".join(names[1:]) if len(names) > 2 else ""     # "Pythoud-Gaillard" heard as one word, "Pitougaillard"
    for i, (t, w) in enumerate(words):
        word = lt.tokens(str(w))
        if not word or word[-1] == names[-1] or lt.near(names[-1], word[-1]) < lt.NEAR and not (
                joined and lt.near(joined, word[-1]) >= lt.NEAR):
            continue
        before = [x for _t, b in words[max(0, i - 3):i] for x in lt.tokens(str(b))]
        if any(lt.near(names[0], b) >= lt.NEAR for b in before) or len(names) == 1 and TITLES & set(before):
            said[i], heard[t] = (t, names[-1]), re.sub(r"\W+$", "", str(w))
    out = []
    for lo, hi in yt.turns_en(said, names[-1], marker=yt.mark_parole):
        # a first name heard at the handover must be theirs: "Monsieur le député David Vogel" is no other Vogel
        near = [x for t, b in said if lo - 12 <= t <= lo for x in lt.tokens(str(b))]
        k = max((i for i, x in enumerate(near) if x == names[-1]), default=0)
        if len(names) > 1 and k and near[k - 1] not in TITLES and lt.near(names[0], near[k - 1]) < lt.NEAR:
            continue
        hi = min([c for c in CHAPTERS.get(url, ()) if c > lo + 20] + [hi])
        out.append((lo, hi, next((h for t, h in heard.items() if lo - 12 <= t <= lo), "")))
    return out


def pages(cc, day, listing):
    """The day's sittings' page paths, earliest first."""
    return sorted(set(re.findall(r'href="(/fr/seance/%s/%s_%s_\d\d-\d\d\.html)"' % (CHAINS[cc][1], CHAINS[cc][1], day.isoformat()),
                                 listing or "")))


def sitting(cc, day, get=_get):
    """The day's sittings [(mp4, None, title)] ([] when there was none)."""
    out = []
    for path in pages(cc, day, get("%s/fr/chaines.html?chaine=%d&date=%d-%d" % (BASE, CHAINS[cc][0], day.year, day.month))):
        page = get(BASE + path) or ""
        film = re.search(r'<source src="(https://play\.vod2\.infomaniak\.com/[^"]+)"', page)
        if film:
            CHAPTERS[html.unescape(film.group(1))] = sorted(int(x) for x in re.findall(r'data-time="?(\d+)', page))
            out.append((html.unescape(film.group(1)), None, path.rsplit("_", 1)[1][:5].replace("-", "h")))
    return out


def key(cc, day, n):
    return "%s-%s-%d" % (cc, day.isoformat(), n)
