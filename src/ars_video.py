"""The Assemblea Regionale Siciliana's sittings on its own site (8 December 2026, the coordinator's relay of
Chris's standing rule of 6 December: a chamber without captions has the sitting heard on the Mini on request,
and the speaker found by the chair's handover).

Each sitting has a page, "/agenda/sedute-aula/seduta-numero-285-del-25112026", that embeds one player page a
part ("/agenda/seduta/aula/video/3013346"), whose HLS is the part whole
("/stream/vodsed/__definst__/18/18.285.20261125.153911.mp4/playlist.m3u8", two hours). Pages link the one
before ("prev_link"), so a past day is walked back to from the latest on the home page. The Assembly's
"banca dati" lists each sitting's speakers with their groups ("Schillaci Roberta (Movimento 5 Stelle).").
"""
import datetime
import html
import re

BASE = "https://www.ars.sicilia.it"
HOME = BASE + "/"
SCHEDA = "https://dati.ars.sicilia.it/bd/resoconti/scheda/%d/%d"
LEGISLATURE = 18
HOUSES = {"it-sic": "Assemblea Regionale Siciliana"}
LANG = "it"
WALK = 40                     # sittings walked back at most (about a year of the Assembly's)

_SLUG = re.compile(r"/agenda/sedute-aula/seduta-numero-(\d+)-del-(\d{2})(\d{2})(\d{4})")


def _get(url, data=None):
    import urllib.request
    from src.es_video import user_agent
    req = urllib.request.Request(url, data=data, headers={"User-Agent": user_agent()})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def _abs(url):
    return url if url.startswith("http") else BASE + url


def sittings(page):
    """[(number, day, url)] of the sitting links on a page."""
    out = {}
    for m in _SLUG.finditer(page):
        n, d, mo, y = (int(x) for x in m.groups())
        out[n] = (n, datetime.date(y, mo, d), BASE + m.group(0))
    return sorted(out.values())


def previous(page):
    """The sitting the page links as the one before -> (number, day, url), or None."""
    m = re.search(r'class="prev_link">\s*<a href="([^"]+)"', page)
    if not m:
        return None
    got = sittings(m.group(1))
    return got[0] if got else None


def parts(page):
    """The sitting's player pages, in order."""
    seen = []
    for m in re.finditer(r'data-src="([^"]*/agenda/seduta/aula/video/\d+)"', page):
        u = re.sub(r"(?<!:)//+", "/", m.group(1))
        if u not in seen:
            seen.append(u)
    return seen


def hls(player):
    m = re.search(r'<source src="([^"]+\.m3u8)"', player)
    return html.unescape(m.group(1)) if m else None


def seconds(playlist, chunks):
    """The HLS's length from its chunk list's EXTINF lines."""
    return sum(float(x) for x in re.findall(r"#EXTINF:([\d.]+)", chunks)) or None


def find(day, get=_get):
    """The sitting held on `day` -> (number, url, page), or None when there was none."""
    page = get(HOME)
    listed = sittings(page)
    if not listed:
        return None
    on = [s for s in listed if s[1] == day]
    if on:
        return on[-1][0], on[-1][2], get(on[-1][2])
    n, d, url = listed[0]
    if d < day:
        return None
    for _ in range(WALK):
        page = get(url)
        if d == day:
            return n, url, page
        if d < day:
            return None
        prev = previous(page)
        if not prev:
            return None
        n, d, url = prev
    return None


def sitting(cc, day, get=_get):
    """The sitting's parts on `day` -> [(hls, seconds, title)] ([] when there was none)."""
    got = find(day, get)
    if not got:
        return []
    n, _url, page = got
    out = []
    for k, player in enumerate(parts(page)):
        url = hls(get(player))
        if not url:
            continue
        secs = None
        try:
            top = get(url)
            chunk = next((ln for ln in top.splitlines() if ln and not ln.startswith("#")), None)
            if chunk:
                secs = seconds(top, get(url.rsplit("/", 1)[0] + "/" + chunk))
        except (OSError, ValueError):
            secs = None
        if secs is not None and secs < 30:
            continue                 # a false start (284's first part: three seconds)
        out.append((url, secs, "Seduta n. %d (%d)" % (n, k + 1)))
    return out


def speakers(page):
    """The banca dati's speakers of a sitting -> [(name as "Roberta Schillaci", group)]."""
    m = re.search(r"<h3>Oratori</h3>(.*?)</div>", page, re.S)
    if not m:
        return []
    out = []
    for raw in re.findall(r"&bull;\s*([^<]+)", m.group(1)):
        raw = html.unescape(re.sub(r"\s+", " ", raw)).strip().rstrip(".").strip()
        mm = re.match(r"(.+?)\s*\((.+)\)$", raw)
        who, group = (mm.group(1), mm.group(2)) if mm else (raw, "")
        bits = who.split()
        # "Cognome Nome": the Assembly writes the surname first ("La Vardera Ismaele", "Di Paola Nunzio")
        out.append((" ".join(bits[-1:] + bits[:-1]) if len(bits) > 1 else who, group))
    return out


def thanked(words, name, lo, hi):
    """The turn's end at the chair's thanks to the member ("Grazie, onorevole Venezia."), when heard before
    `hi`: the Assessore's answer that follows a question is not the member's."""
    from src import es_video as ev
    surname = ev.fold(name).split()[-1]
    for k, (t, w) in enumerate(words):
        if t <= lo + 20 or t >= hi:
            continue
        if (ev.fold(w).strip(".,;:!?'") == "onorevole" and k + 1 < len(words)
                and ev.fold(words[k + 1][1]).strip(".,;:!?'") == surname
                and any(ev.fold(words[j][1]).strip(".,;:!?'") == "grazie" for j in range(max(0, k - 3), k))):
            return t
    return hi


def number_of(url):
    m = _SLUG.search(url or "")
    return int(m.group(1)) if m else None


def key(cc, day, n):
    return "%s-%s-%d" % (cc, day.isoformat(), n)
