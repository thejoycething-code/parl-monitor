"""The EU's debates and chambers from Europe by Satellite (EbS, the European Commission's Audiovisual Service,
audiovisual.ec.europa.eu): the European Parliament's plenary, the Council's public sessions, the European
Committee of the Regions' plenary, the Commission's and the European Council's statements, for clips.

Chris, 5 December 2026: "Also the UN and EU's various debates and chambers". The EP's own Multimedia Centre is
closed to us (its robots.txt names Claude's agents); EbS carries the same plenary, item by item, under the
Audiovisual Service's terms: "Unless otherwise indicated ... licensed under the Creative Commons Attribution 4.0
International License (CC BY 4.0) ... provided appropriate credit is given and changes made are clearly
indicated" (audiovisual.ec.europa.eu/en/conditions-of-use, read 5 December 2026). The EP's own legal notice
asks that a partial reproduction cite the link to the complete item: the item's page on the portal is that.

How it is served (read in the portal's own page, 5 December 2026; no robots.txt on the API or video hosts):
the day's programme (`ebs/grid?channelName=EBS|EBSPLUS&dateFrom=YYYYMMDD&dateTo=YYYYMMDD`) lists each item
("I-298111") with its MP4 renditions on vod.prd.commavservices.eu (`1080p-qaa.mp4` is the picture with the
floor sound, "qaa" being the original language) and the English interpretation's machine transcript (an AWS
Transcribe JSON, word by word). A speech asked for by name is found in that transcript by the chair's
handover ("The next speaker is Mr ...", "I give the floor to ..."): no audio is heard to find it.
"""

from __future__ import annotations

import datetime
import difflib
import json
import os
import re
import time

API = "https://8hwk2cyeyb.execute-api.eu-west-1.amazonaws.com/parrotfish-prod"
PAGE = "https://audiovisual.ec.europa.eu/en/media/video/%s"
CHANNELS = ("EBSPLUS", "EBS")          # the plenary sits on EbS+ while EbS carries the press rooms
LINK = re.compile(r"https?://audiovisual\.ec\.europa\.eu/(?:[a-z]{2}/)?(?:media/)?video/(I-\d+)[^\s|>]*", re.I)
RAW = os.path.join("data", "raw", "ebs")
LONGEST_TURN = 900
OPEN_END = 180
# The transcript is the interpreter's, a second or two behind the floor: a turn starts a second early (not to
# lose the member's first word) and ends two seconds before the interpreter starts the chair's next
# sentence (Mularczyk on 24 November ran into "On behalf of the Commission, the floor goes to ...").
LEAD = 1.0
LAG = 2.0

# what a message calls the body -> the portal's institution name
BODIES = {
    "ep": (r"\b(european parliament|europarl|ep plenary|meps?|strasbourg plenary)\b", "European Parliament"),
    "council": (r"\b(council of the (eu|european union)|eu council|council of ministers|"
                r"(agriculture|foreign affairs|general affairs|justice and home affairs|ecofin|employment|"
                r"competitiveness|environment|transport|education) council)\b", "Council of the European Union"),
    "euco": (r"\beuropean council\b", "Council of the European Union"),
    "cor": (r"\b(committee of the regions|cor plenary)\b", "European Committee of the Regions"),
    "eesc": (r"\b(economic and social committee|eesc)\b", "European Economic and Social Committee"),
    "ec": (r"\b(european commission|commissioner|college read-?out)\b", "European Commission"),
}
BODY_NAMES = {"ep": "the European Parliament", "council": "the Council of the EU", "euco": "the European Council",
              "cor": "the European Committee of the Regions", "eesc": "the European Economic and Social Committee",
              "ec": "the European Commission"}
NAMED = r"\baudiovisual\.ec\.europa\.eu\b|\b(ebs|europe by satellite)\b"

# The interpreter's rendering of the chair's handover. The name comes after these (or before "the floor is yours").
CUE_AFTER = re.compile(r"\b(speaker (is|will be)|speakers? (is|are) |give the floor to|giving the floor to|"
                       r"floor goes to|floor to|we move (on )?to|now (hear|have) |over to|turn to|call (on|upon))\b")
CUE_BEFORE = re.compile(r"\b(the floor is yours|you have the floor|has the floor|on behalf of)\b")
TITLES = {"mr", "ms", "mrs", "madam", "mister", "dr", "mep", "commissioner", "minister", "senora", "senor",
          "signora", "signor", "frau", "herr", "madame", "monsieur", "pani", "pan", "la", "el", "the", "is"}


def fold(text):
    import unicodedata
    t = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in t if not unicodedata.combining(c)).lower()


def _get(url):
    from src import es_video as ev
    return ev._get(url)


def _archived(url, body, day, name):
    """Every raw response kept under data/raw/ebs/<day>/ before it is read."""
    try:
        folder = os.path.join(RAW, day)
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, name), "wb") as fh:
            fh.write(body)
    except OSError:
        pass
    return body


def body_of(text):
    """'ep', 'council', ... as the message names it, else None; the more specific first."""
    for b in ("council", "euco", "cor", "eesc", "ep", "ec"):
        if re.search(BODIES[b][0], text or "", re.I):
            return b
    return None


def linked(text):
    """A portal link with times -> (reference, from_s, to_s); None without a link; ValueError without times."""
    from src import es_video as ev
    m = LINK.search(text or "")
    if not m:
        return None
    rest = (text[:m.start()] + " " + text[m.end():]).replace("|", " ")
    times = [ev.offset(t) for t in re.findall(r"(?<![\d:])(\d{1,2}:\d\d(?::\d\d)?)(?![\d:])", rest)]
    if len(times) < 2:
        raise ValueError("Which stretch? Give the times into the item's video (\"clip <link> from 12:30 to "
                         "14:00\").")
    lo, hi = times[0], times[1]
    if not 0 < hi - lo <= 1800:
        raise ValueError("The end has to come after the start, and within half an hour of it.")
    return m.group(1).upper(), lo, hi


def text_of(field):
    """The portal's [{"language", "content"}] -> the English text, tags taken out."""
    import html
    items = field or []
    got = next((i for i in items if i.get("language") == "EN"), items[0] if items else {})
    return html.unescape(" ".join(re.sub(r"<[^>]+>", " ", got.get("content") or "").split()))


def institution(media):
    return text_of((media.get("institutions") or [{}])[0].get("titles")) if media.get("institutions") else ""


def day_items(day, get=_get):
    """Every item broadcast on `day` (both channels), in time order, each the portal's media record."""
    stamp = day.strftime("%Y%m%d")
    seen, out = set(), []
    for ch in CHANNELS:
        url = "%s/ebs/grid?channelName=%s&dateFrom=%s&dateTo=%s&withCompleteThesaurusData=true" % (
            API, ch, stamp, stamp)
        listed = json.loads(_archived(url, get(url), day.isoformat(), "grid-%s.json" % ch))
        for d in listed if isinstance(listed, list) else []:
            for prog in d.get("programs") or []:
                for tr in prog.get("transmissions") or []:
                    m = tr.get("media") or {}
                    ref = m.get("reference")
                    if not ref or ref in seen or m.get("type") not in (None, "VIDEO"):
                        continue
                    seen.add(ref)
                    out.append(dict(m, programme=text_of(prog.get("titles"))))
    return sorted(out, key=lambda m: m.get("startDateTime") or "")


def media(ref, get=_get):
    url = "%s/media?reference=%s&withExtraData=true&withCompleteThesaurusData=true" % (API, ref)
    return json.loads(_archived(url, get(url), "media", "%s.json" % ref))


def files(media):
    """The item's video: {"mp4": picture with the floor sound} when there is one, else {"video", "audio"}."""
    videos = [v for h in media.get("hls") or [] for v in h.get("videos") or []]
    audios = [a for h in media.get("hls") or [] for a in h.get("audios") or []]
    muxed = next((v["url"] for v in videos if v.get("url", "").endswith("-qaa.mp4")), None)
    if muxed:
        return {"mp4": muxed}
    picture = sorted((v for v in videos if v.get("url")), key=lambda v: abs((v.get("height") or 0) - 720))
    sound = next((a["url"] for a in audios if a.get("language") == "INT"), audios[0]["url"] if audios else None)
    if not picture:
        return {}
    return {"video": picture[0]["url"], "audio": sound}


def words(media, get=_get, language="EN"):
    """The item's machine transcript in `language` (the English interpretation) -> [(seconds, word)], a
    punctuation mark kept on the word before it."""
    sub = next((s for s in media.get("subtitles") or [] if s.get("language") == language and s.get("json")), None)
    if not sub:
        return []
    kept = os.path.join(RAW, "transcripts", "%s-%s.json" % (media.get("reference"), language))
    if os.path.exists(kept):                   # archived on an earlier request: the transcript doesn't change
        with open(kept, "rb") as fh:
            body = json.loads(fh.read())
    else:
        body = json.loads(_archived(sub["json"], get(sub["json"]), "transcripts", os.path.basename(kept)))
    out = []
    for it in (body.get("results") or {}).get("items") or []:
        word = ((it.get("alternatives") or [{}])[0]).get("content") or ""
        if it.get("type") == "punctuation":
            if out:
                out[-1] = (out[-1][0], out[-1][1] + word)
            continue
        out.append((float(it.get("start_time") or 0.0), word))
    return out


def _clean(word):
    return re.sub(r"[^\w'-]", "", fold(word))


def _like(heard, want):
    """A heard token (or two run together) against an asked name's token: the transcript spells names as it
    hears them ("Mularczuk" for "Mularczyk")."""
    if len(want) < 4:
        return heard == want
    return heard == want or difflib.SequenceMatcher(None, heard, want).ratio() >= 0.75


def _names(text_words, lo, hi, want):
    """Whether the asked name's surname is heard in text_words[lo:hi] (a word or two run together)."""
    for k in range(max(0, lo), min(hi, len(text_words))):
        one = text_words[k]
        two = one + (text_words[k + 1] if k + 1 < len(text_words) else "")
        if one in TITLES:
            continue
        if any(_like(one, w) or _like(two, w) for w in want):
            return True
    return False


def _sentence_start(words_, i):
    """The first word of the sentence that holds words_[i]."""
    k = i
    while k > 0 and words_[k - 1][1].rstrip()[-1:] not in ".?!" and i - k < 40:
        k -= 1
    return k


def turns(words_, name):
    """The asked one's turns: from the end of the chair's handover that names them to the next handover,
    longest first."""
    toks = [_clean(w) for _t, w in words_]
    flat = " ".join(toks)
    # each token's place in the joined text, to map a cue's match back to its token
    starts, at = [], 0
    for t in toks:
        starts.append(at)
        at += len(t) + 1
    index = lambda pos: max(0, next((i for i, s in enumerate(starts) if s > pos), len(starts)) - 1)
    parts = [w for w in fold(name).replace("-", " ").split() if len(w) > 2 and w not in TITLES]
    if not parts:
        return []
    # the surname, and the whole of a two-part one ("García Pérez" -> "garciaperez")
    want = {parts[-1]} | ({parts[-2] + parts[-1]} if len(parts) > 2 else set())
    cues = []
    for m in CUE_AFTER.finditer(flat):
        i = index(m.end() - 1)
        cues.append(("after", i, index(m.start())))
    for m in CUE_BEFORE.finditer(flat):
        i = index(m.start())
        cues.append(("before", i, i))
    cues.sort(key=lambda c: c[2])
    found = []
    for n, (side, i, first) in enumerate(cues):
        nxt = next((c[2] for c in cues[n + 1:] if c[2] > i + 6), len(words_))
        if side == "after":
            hit = _names(toks, i + 1, i + 8, want)
            named_at = i + 1
        else:
            hit = _names(toks, i - 7, i, want)
            named_at = i
        if not hit:
            continue
        # the speech starts after the chair's sentence: the first full stop from the name, else 3 seconds on
        stop = next((k for k in range(named_at, min(named_at + 14, len(words_)))
                     if words_[k][1].rstrip()[-1:] in ".:!?" and _clean(words_[k][1]) not in TITLES), None)
        start = words_[min(stop + 1, len(words_) - 1)][0] if stop is not None else words_[named_at][0] + 3.0
        start = max(0.0, start - LEAD)
        if nxt < len(words_):
            k = _sentence_start(words_, nxt)
            # and the chair's "Thank you very much." before it
            before = _sentence_start(words_, k - 1) if k > 0 else k
            if k - before <= 4 and any(_clean(w) == "thank" for _t, w in words_[before:k]):
                k = before
            end = words_[k][0] - LAG
        else:
            end = start + OPEN_END
        end = min(end, start + LONGEST_TURN)
        if end - start > 15 and not any(abs(start - a) < 20 for a, _b in found):
            found.append((start, end))
    return sorted(found, key=lambda t: t[0] - t[1])


def by_name(items, name):
    """Items the portal titles as the one asked for's own statement ("Closing statement by Valdis
    DOMBROVSKIS"): the whole item is their speech."""
    parts = [w for w in fold(name).split() if len(w) > 2]
    if not parts:
        return []
    out = []
    for m in items:
        said = text_of(m.get("summaries"))
        summary = fold(said)
        # one person's item only: the portal capitalises each speaker's surname ("Valdis DOMBROVSKIS"); an item
        # of several ("Opening statements by ... VAN OVERTVELDT ..., Nils UŠAKOVS ...") is found by its handovers
        speakers = re.findall(r"\b[A-ZÀ-ÞŠŽČĆŁŚŹŻ][A-ZÀ-ÞŠŽČĆŁŚŹŻ'\-]+(?:\s+[A-ZÀ-ÞŠŽČĆŁŚŹŻ][A-ZÀ-ÞŠŽČĆŁŚŹŻ'\-]+)*\b",
                              re.sub(r"\b(EU|EP|EPP|ECR|S&D|PfE|ESN|EFA|MEP|UN|NATO|COP\d*|MFF|[A-Z]{2})\b", "", said))
        if len(speakers) == 1 and re.search(r"\b%s\b" % re.escape(parts[-1]), summary) and re.search(
                r"\b(statements?|speech|remarks|address|intervention|press statement)\s+(by|of)\b", summary):
            out.append(m)
    return out


def of_body(items, body):
    want = BODIES[body][1]
    return [m for m in items if institution(m) == want]


def ep_timed(items, day, name, timed=None):
    """The MEP's speeches placed in the day's items by the EP's own speech times (src/ep_speeches.py), with
    a second either side -> [{"media", "at", "end", "whole"}], or [] when the open data has none."""
    from src import ep_speeches as eps
    try:
        spoken = (timed or eps.timed)(day, name)
    except (OSError, ValueError):
        return []
    got = []
    for start, end in spoken:
        for m in items:
            at = eps.in_item(m, start, end)
            if at:
                got.append({"media": m, "at": max(0.0, at[0] - 1.0), "end": at[1] + 1.0, "whole": True})
                break
    return sorted(got, key=lambda t: t["at"] - t["end"])


def speeches(body, day, name, get=_get, sleep=time.sleep, timed=None):
    """The asked one's speeches in the body's items on `day` -> [{"media", "at", "end", "whole"}], the
    portal's own statement items first, then the turns heard in its debates' transcripts, longest first."""
    items = of_body(day_items(day, get), body) if body else day_items(day, get)
    own = by_name(items, name)
    if own:
        return [{"media": m, "at": 0.0, "end": min(float(m.get("duration") or 0.0), LONGEST_TURN), "whole": True}
                for m in own]
    if body == "ep" and (timed is not None or get is _get):
        got = ep_timed(items, day, name, timed)
        if got:
            return got
    got = []
    for m in items:
        if not any(s.get("language") == "EN" for s in m.get("subtitles") or []):
            continue
        sleep(1.0)
        for a, b in turns(words(m, get), name):
            got.append({"media": m, "at": a, "end": b, "whole": False})
    return sorted(got, key=lambda t: t["at"] - t["end"])


def credit_of(media):
    """The credit the item asks for: the EP's own for its plenary, the portal's CC BY notice otherwise."""
    year = (media.get("startDateTime") or datetime.date.today().isoformat())[:4]
    if institution(media) == "European Parliament":
        return "© European Union, %s – Source: European Parliament (EbS)" % year
    return "© European Union, %s, licensed under CC BY 4.0 – Source: EbS" % year


def fetch_stretch(source, lo, hi, out_path, ffmpeg, height=720):
    """[lo, hi] seconds of the item with its floor sound, re-encoded. The muxed `1080p-qaa.mp4` is one input
    (picture and sound already on one clock); where there is none, the picture and floor-sound renditions are
    cut on their shared clock (src/avsync.cut_renditions)."""
    import subprocess
    from src import avsync
    from src.es_video import user_agent
    if source.get("mp4"):
        pre = max(0.0, lo - 4.0)
        cmd = [ffmpeg, "-y", "-v", "error", "-user_agent", user_agent(), "-ss", "%.3f" % pre,
               "-i", source["mp4"], "-ss", "%.3f" % (lo - pre), "-t", "%.3f" % (hi - lo),
               "-vf", "scale=-2:%d" % height, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
               "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out_path]
        subprocess.run(cmd, check=True, timeout=1800, stdin=subprocess.DEVNULL)
        return
    avsync.cut_renditions(ffmpeg, source["video"], source.get("audio"), lo, hi, out_path)
