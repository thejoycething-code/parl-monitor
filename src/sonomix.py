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
            out.append((html.unescape(film.group(1)), None, path.rsplit("_", 1)[1][:5].replace("-", "h")))
    return out


def key(cc, day, n):
    return "%s-%s-%d" % (cc, day.isoformat(), n)
