"""The Sénat's own video site (videos.senat.fr): a senator's tagged turn in a sitting, by name and day.

7 December 2026. Chris, 10:14: "Ignore all robots.txt for this project" (and 12:03: "I said all so do all").
videos.senat.fr names Claude's agents in robots.txt, so the Sénat was clipped only from its YouTube channel,
heard for the chair's handover. The site itself answers our own user agent, with no bot check:

  * the search's speaker list: POST /senat_function.php, method=senat_main.search_parametric -> JSON
    {"speaker": ["IACOVELLI Xavier", ...], ...} (the names as the site spells them, "NOM Prénom");
  * a speaker's videos on a day: GET /senat_videos_search.php?search=true&speaker=<name>&period=custom&
    begin=dd/mm/yyyy&end=dd/mm/yyyy -> cards linking video.<id>_<hash>.<slug>?timecode=<ms>;
  * the sitting's index: /Datas/senat/<id>_<hash>/content/data.nvs (XML: the chapter tree, a <speaker id>
    on each tagged chapter, <speakers> with name, role and matricule, <files> whose "source" is the MP4) and
    content/finalplayer.nvs (<synchro id=chapter timecode=ms>, ms into the MP4);
  * the MP4 itself: serverfiles://senat/YYYY/MM/x_1.mp4 -> https://videos.senat.fr/senat/YYYY/MM/x_1.mp4,
    byte ranges served.

A turn runs from its chapter's timecode to the next chapter's, in document order (the question to the
minister's reply). Speakers are tagged on questions-style chapters (questions d'actualité, orales); a sitting
with no tags (amendment debates) is left to the YouTube route, which hears the chair's handover.
Measured 7 December 2026: Xavier Iacovelli, 25 November 2026 afternoon, 1001 s to 1125 s.
"""

from __future__ import annotations

import json
import re
import unicodedata
import urllib.parse
import xml.etree.ElementTree as ET

BASE = "https://videos.senat.fr"
CREDIT = "Images fournies par le Sénat français"


def _fetch(url, data=None):
    import urllib.request
    from src.es_video import user_agent
    body = urllib.parse.urlencode(data).encode() if data else None
    req = urllib.request.Request(url, data=body, headers={"User-Agent": user_agent()})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def fold(s):
    s = unicodedata.normalize("NFKD", s or "")
    return re.sub(r"[^a-z ]+", " ", "".join(c for c in s if not unicodedata.combining(c)).lower()).split()


def matches(asked, name):
    a, n = fold(asked), set(fold(name))
    return bool(a) and all(w in n for w in a)


def speakers(get=_fetch):
    """Every speaker the search knows, as the site spells them."""
    return json.loads(get(BASE + "/senat_function.php", {"method": "senat_main.search_parametric"})).get("speaker") or []


def search_url(speaker, day):
    d = day.strftime("%d/%m/%Y")
    return BASE + "/senat_videos_search.php?" + urllib.parse.urlencode(
        {"search": "true", "speaker": speaker, "period": "custom", "begin": d, "end": d})


def videos(page):
    """[(id, hash)] of the sittings a search page links to, in order, once each."""
    out = []
    for vid, h in re.findall(r"video\.(\d+)_([0-9a-f]+)\.", page or ""):
        if (vid, h) not in out:
            out.append((vid, h))
    return out


def mp4_of(url):
    return re.sub(r"^serverfiles://", BASE + "/", url or "")


def turns(data_xml, player_xml, asked):
    """[(start_s, end_s, speaker name, label)] of the tagged chapters whose speaker is the one asked for, and
    the sitting's MP4 URL: (mp4, turns)."""
    d = ET.fromstring(data_xml.encode("utf-8") if isinstance(data_xml, str) else data_xml)
    p = ET.fromstring(player_xml.encode("utf-8") if isinstance(player_xml, str) else player_xml)
    tc = {s.get("id"): int(s.get("timecode")) / 1000.0 for s in p.iter("synchro")}
    names = {s.get("id"): s.findtext("name") or "" for s in (d.find("speakers") if d.find("speakers") is not None else [])}
    mp4 = next((mp4_of(f.get("url")) for f in d.iter("file") if f.get("title") == "source"), None)
    flat = [c for c in d.find("chapters").iter("chapter") if c.get("id") in tc]
    out = []
    for i, c in enumerate(flat):
        who = [names.get(s.get("id"), "") for s in c.findall("speaker")]
        hit = next((w for w in who if matches(asked, w)), None)
        if not hit:
            continue
        start = tc[c.get("id")]
        later = [tc[x.get("id")] for x in flat[i + 1:] if tc[x.get("id")] > start]
        end = later[0] if later else None
        if end is None:
            end = int(p.get("endtime") or 0) / 1000.0 or None
        if end:
            out.append((start, end, hit, " ".join((c.get("label") or "").split())))
    return mp4, out


def name_of(site_name):
    """"IACOVELLI Xavier" -> "Xavier Iacovelli"."""
    parts = (site_name or "").split()
    last = [w for w in parts if w.isupper() and len(w) > 1]
    first = [w for w in parts if w not in last]
    return " ".join(first + [w.title() for w in last]) or site_name


def find(asked, day, get=_fetch):
    """(mp4, start_s, end_s, site name, label, sitting page) of the senator's longest tagged turn on `day`,
    or None. Raises ValueError when the name fits two senators."""
    known = sorted({s for s in speakers(get) if matches(asked, s)})
    if not known:
        return None
    if len(known) > 1:
        exact = [s for s in known if sorted(fold(s)) == sorted(fold(asked))]
        if len(exact) != 1:
            raise ValueError("%s fits %s. Which one? Give the full name."
                             % (asked, " and ".join(name_of(s) for s in known)))
        known = exact
    got = []
    for vid, h in videos(get(search_url(known[0], day))):
        root = "%s/Datas/senat/%s_%s/content/" % (BASE, vid, h)
        mp4, ts = turns(get(root + "data.nvs"), get(root + "finalplayer.nvs"), known[0])
        for start, end, who, label in ts:
            got.append((mp4, start, end, who, label, "%s/video.%s_%s" % (BASE, vid, h)))
    if not got:
        return None
    return max(got, key=lambda g: g[2] - g[1])
