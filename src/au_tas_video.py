"""The Parliament of Tasmania's sitting video, for the clip lane: each House's own MP4s, heard on request.

Liz Clark (House of Assembly, 17 December 2026): each sitting day's broadcast is on its Chamber Proceedings page
(back to 2018) and "can be downloaded". Those pages answer programs only with a Cloudflare challenge, which we
never pass, but the player names the files on a separate media host that answers plainly, with byte ranges
(read 20 December 2026):

    https://media.parliament.tas.gov.au/havod/2026/26112026/26-11-2026-HA-P1.mp4   House of Assembly, part 1
    https://media.parliament.tas.gov.au/lcvod/2026/26112026/26-11-2026-LC-P1.mp4   Legislative Council

so a sitting day is found by asking for its parts in turn (P1, P2, ...) until one is missing (404): no page is
read. There are no captions, so a sitting is heard on the Mini when first asked for (src/heard.py), and the
chair's call read by name ("I call the member for Clark, Ms Haddad", "the honourable member for Bass").

Terms (Liz Clark, 17 December 2026): footage must not be altered or used in any way that misrepresents
proceedings (a breach of the privilege of the House): played as broadcast (config/clip-sources.yaml au-tas).
"""

import urllib.error
import urllib.request

MEDIA = "https://media.parliament.tas.gov.au"
HOUSES = {
    "ha": ("House of Assembly", "havod", "HA"),
    "lc": ("Legislative Council", "lcvod", "LC"),
}
MAX_PARTS = 9
ELECTORATES = {"bass", "braddon", "clark", "franklin", "lyons"}


def mp4(house, day, part):
    """The House's MP4 for `day`, part `part` (from 1)."""
    _name, folder, code = HOUSES[house]
    return "%s/%s/%d/%s/%s-%s-P%d.mp4" % (MEDIA, folder, day.year, day.strftime("%d%m%Y"),
                                         day.strftime("%d-%m-%Y"), code, part)


def _exists(url, timeout=30):
    """True when the media host has the file (a HEAD answered 200), False on 404; other errors raise."""
    from src.es_video import user_agent
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": user_agent()})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as fh:
            return fh.status == 200
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return False
        raise


def sitting(house, day, exists=None):
    """The House's MP4s on `day`, in order ([] when it did not sit or the video isn't up yet)."""
    exists = exists or _exists
    out = []
    for n in range(1, MAX_PARTS + 1):
        url = mp4(house, day, n)
        if not exists(url):
            break
        out.append(url)
    return out


def key(house, day, n=0):
    return "au-tas-%s-%s%s" % (house, day.isoformat(), "-%d" % (n + 1) if n else "")


def mark_called(words, i):
    """A Tasmanian chair's call: "I call the member for Clark, Ms Haddad" or "the honourable member for Bass,
    Mrs Archer" (the name after the electorate); "I call Ms O'Connor" (after the call)."""
    from src.es_youtube import _w
    if _w(words, i) == "call" and _w(words, i - 1) == "i":
        return (0, 10)
    if _w(words, i) == "for" and _w(words, i - 1) == "member" and _w(words, i + 1).strip(".,") in ELECTORATES:
        return (0, 6)
    return None
