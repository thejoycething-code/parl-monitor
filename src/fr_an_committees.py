"""The Assemblée nationale's committee video by name and day (videos.assemblee-nationale.fr, 20 December 2026).

The portal lists committee meetings newest first, nine to a page (/commissions, /commissions.p2, ...), each titled
with its day ("... 17-decembre-2026"). A video's own data (Datas/an/<uid>/content/data.nvs) lists its chapters,
one per speaker ("M. Pouria Amirshahi, rapporteur", type "Intervention"), and its player file (finalplayer.nvs)
gives each chapter's timecode in milliseconds. The meeting's MP4 is the page's og:video (anorigin.vodalys.com,
fetched over https). A turn runs from its chapter to the next one, held to fifteen minutes.
"""

import html
import os
import re
import time
import unicodedata
import xml.etree.ElementTree as ET

PORTAL = "https://videos.assemblee-nationale.fr/"
RAW = os.path.join("data", "raw", "fr-an-committees")
LONGEST = 900
PAUSE = 1.0
PAGES = 12
MONTHS = ("janvier", "fevrier", "mars", "avril", "mai", "juin", "juillet", "aout", "septembre", "octobre",
          "novembre", "decembre")
CIVIL = re.compile(r"^(m\.|mme|mlle|monsieur|madame)\s+", re.I)


def _get(url):
    from src import es_video
    return es_video._get(url)


def fold(text):
    t = unicodedata.normalize("NFKD", html.unescape(text or ""))
    return " ".join("".join(c for c in t if not unicodedata.combining(c)).lower().replace("-", " ").split())


def _keep(body, day, name):
    folder = os.path.join(RAW, day.isoformat())
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, name), "wb") as fh:
        fh.write(body if isinstance(body, bytes) else body.encode("utf-8"))
    return body.decode("utf-8", "replace") if isinstance(body, bytes) else body


def slug_day(day):
    return "%d-%s-%d" % (day.day, MONTHS[day.month - 1], day.year)


def meetings(day, get=_get, sleep=time.sleep, pages=PAGES):
    """[(uid, slug)] of the committee videos of that day, from the portal's list (newest first)."""
    want, out = slug_day(day), []
    for n in range(1, pages + 1):
        if n > 1:
            sleep(PAUSE)
        page = _keep(get(PORTAL + ("commissions" if n == 1 else "commissions.p%d" % n)), day, "list-%d.html" % n)
        links = list(dict.fromkeys(re.findall(r'href="video\.(\d+_[0-9a-f]+)\.([^"]+)"', page)))
        out += [(u, s) for u, s in links if s.endswith("-" + want)]
        days = [_day_of(s) for _u, s in links]
        if not links or any(d and d < day for d in days):
            break                                       # newest first: this page reaches past the day
    return list(dict.fromkeys(out))


def _day_of(slug):
    import datetime
    m = re.search(r"(\d{1,2})-([a-z]+)-(\d{4})$", slug)
    if not m or m.group(2) not in MONTHS:
        return None
    return datetime.date(int(m.group(3)), MONTHS.index(m.group(2)) + 1, int(m.group(1)))


def chapters(data_nvs, player_nvs):
    """[(seconds, label, type)] of a video's chapters in time order, and the video's length in seconds."""
    times = {s.get("id"): int(s.get("timecode")) / 1000.0 for s in ET.fromstring(player_nvs).iter("synchro")}
    end = ET.fromstring(player_nvs).get("endtime")
    out = []
    for c in ET.fromstring(data_nvs).iter("chapter"):
        if c.get("id") in times:
            kind = c.find("type")
            out.append((times[c.get("id")], html.unescape(c.get("label") or "").strip(),
                        kind.get("value") if kind is not None else ""))
    return sorted(out), (int(end) / 1000.0 if end else None)


def who(label):
    """'M. Pouria Amirshahi, rapporteur' -> ('Pouria Amirshahi', 'rapporteur')."""
    name, _, role = label.partition(",")
    return CIVIL.sub("", name.strip()).strip(), role.strip()


def is_them(label, name):
    got, want = fold(who(label)[0]).split(), fold(name).split()
    return bool(got and want) and (got == want or (len(want) == 1 and got[-1] == want[0]))


def turns(chaps, length, name):
    """[(start, end, label)] seconds of each turn of `name`: its chapter to the next chapter's start."""
    out = []
    for i, (t, label, kind) in enumerate(chaps):
        if kind != "Intervention" or not is_them(label, name):
            continue
        nxt = next((u for u, _l, _k in chaps[i + 1:] if u > t), None) or length or t + LONGEST
        out.append((t, min(nxt, t + LONGEST), label))
    return out


def find(day, name, get=_get, sleep=time.sleep):
    """[{uid, slug, title, mp4, turns}] for each committee video that day where `name` spoke."""
    out = []
    for uid, slug in meetings(day, get, sleep):
        sleep(PAUSE)
        base = PORTAL + "Datas/an/%s/content/" % uid
        data = _keep(get(base + "data.nvs"), day, "%s-data.nvs" % uid)
        player = _keep(get(base + "finalplayer.nvs"), day, "%s-player.nvs" % uid)
        chaps, length = chapters(data, player)
        ts = turns(chaps, length, name)
        if not ts:
            continue
        page = _keep(get(PORTAL + "video.%s.%s" % (uid, slug)), day, "%s.html" % uid)
        mp4 = re.search(r'<meta property="og:video" content="([^"]+\.mp4)"', page)
        title = re.search(r'mediatitle="([^"]*)"', data)
        out.append({"uid": uid, "slug": slug, "turns": ts,
                    "title": " ".join(html.unescape(title.group(1)).split()) if title else slug,
                    "mp4": re.sub(r"^http://", "https://", mp4.group(1)) if mp4 else None})
    return out
