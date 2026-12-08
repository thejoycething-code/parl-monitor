"""United Nations meetings from UN Web TV (webtv.un.org): the General Assembly, the Security Council, the Human
Rights Council and the UN's other public meetings, for clips.

Chris, 5 December 2026: "Find alternatives for reusing the UN. We have fair use laws here allowing democratic
clipping". The UN's terms of use allow only personal, non-commercial use; the clips rest instead on UK fair
dealing (CDPA s.30: criticism or review, and reporting current events, with sufficient acknowledgement): short,
in context, credited "UN Web TV" with the link to the whole meeting, and no logo of the UN's.

UN Web TV's pages (robots.txt allows them) carry each meeting's Kaltura entry; the video is Kaltura's HLS (yt-dlp's
Kaltura extractor), with the floor sound ("Original") and the six interpretations as separate audio tracks. The
captions and transcripts sit behind a terms click-through, which is not clicked: a speech asked for by name is
found by hearing the English track (faster-whisper) for the chair's handover ("I now give the floor to the
representative of the United Kingdom", "I give the floor to Ms. Woodward").
"""

from __future__ import annotations

import html
import json
import os
import re

from src import es_youtube as yt

PARTNER = 2503451
SITE = "https://webtv.un.org"
ASSET = re.compile(r"https?://webtv\.un\.org/(?:[a-z]{2}/)?asset/(k\w{2})/(k\w+)[^\s|>]*")
BODIES = {                       # what a message calls the body -> how UN Web TV titles its meetings
    "sc": (r"\bsecurity council\b", r"security council"),
    # not a US state's "General Assembly": the UN's is named as such
    "ga": (r"\b(un|u\.n\.|united nations)\b.{0,30}\bgeneral assembly\b|\bunga\b|general assembly of the united nations",
           r"general assembly"),
    "hrc": (r"\bhuman rights council\b|\bhrc\b", r"human rights council|\bhrc\b"),
}
BODY_NAMES = {"sc": "the Security Council", "ga": "the General Assembly", "hrc": "the Human Rights Council"}
NAMED = r"\b(united nations|un web ?tv|webtv\.un\.org|security council|unga|human rights council)\b"
LONGEST_TURN = 900
TITLES = {"mr", "ms", "mrs", "dr", "st", "h.e", "he"}
FLOOR = r"\b(give|giving|gave)\s+the\s+floor\s+to\b|\bfloor\s+is\s+(now\s+)?(given|yours)\b|\bi\s+(now\s+)?call\s+(on|upon)\b"


def asked(text):
    """Who the message asks for: "clip the United Kingdom at the Security Council on 3 December" -> "the United
    Kingdom"; "clip Barbara Woodward, Security Council, 3 December" -> "Barbara Woodward"."""
    m = re.search(r"\bclip\s+(.+?)(?:\s+(?:at|in|to|before|from)\s+the\b|\s+on\s+\d|,|\s+at\s+(?:un|unga)\b|$)",
                  re.sub(r"<@\w+>", "", text or ""), re.I)
    got = m.group(1).strip() if m else ""
    return "" if re.search(NAMED, got, re.I) else got


def body_of(text):
    """'sc', 'ga', 'hrc' as the message names it, else None."""
    return next((b for b, (asked, _t) in BODIES.items() if re.search(asked, text or "", re.I)), None)


def linked(text):
    """A UN Web TV link with times -> (asset url, from_s, to_s), None without a link; ValueError without times."""
    m = ASSET.search(text or "")
    if not m:
        return None
    rest = (text[:m.start()] + " " + text[m.end():]).replace("|", " ")
    times = [yt.ev.offset(t) for t in re.findall(r"(?<![\d:])(\d{1,2}:\d\d(?::\d\d)?)(?![\d:])", rest)]
    if len(times) < 2:
        raise ValueError("Which stretch? Give the times into the meeting's video (\"clip <link> from 1:15:30 to "
                         "1:18:00\").")
    lo, hi = times[0], times[1]
    if not 0 < hi - lo <= 1800:
        raise ValueError("The end has to come after the start, and within half an hour of it.")
    return "%s/en/asset/%s/%s" % (SITE, m.group(1), m.group(2)), lo, hi


def page_facts(page):
    """An asset page -> {"entry", "title", "day"} (the Kaltura entry its player plays)."""
    entry = re.search(r"const kentryID = '([01]_\w+)'", page)
    title = re.search(r"<title>(.*?)</title>", page, re.S)
    day = re.search(r"Production Date.{0,200}?<time datetime=\"(\d{4}-\d\d-\d\d)", page, re.S)
    return {"entry": entry.group(1) if entry else None,
            "title": html.unescape(re.sub(r"\s*\|\s*UN Web TV\s*$", "", " ".join(title.group(1).split())))
            if title else "", "day": day.group(1) if day else ""}


def schedule(page):
    """A day's schedule page -> [(asset url, title)], in its order."""
    out, seen = [], set()
    for m in re.finditer(r'href="(/en/asset/k\w{2}/k\w+)"[^>]*>(.*?)</a>', page, re.S):
        text = html.unescape(" ".join(re.sub(r"<[^>]+>", " ", m.group(2)).split()))
        if not text or re.fullmatch(r"[\d:]+", text) or m.group(1) in seen:
            continue
        seen.add(m.group(1))
        out.append((SITE + m.group(1), text))
    return out


def meetings(listed, body):
    """The day's meetings of the body (its formal meetings, not press conferences or side events)."""
    want = BODIES[body][1]
    return [(u, t) for u, t in listed if re.search(want, t, re.I)
            and not re.search(r"press (conference|briefing)|stakeout|side event", t, re.I)]


def _get(url):
    from src import es_video as ev
    return ev._get(url).decode("utf-8", "replace")


def speeches(body, day, name, folder, ffmpeg, get=_get, words_fn=None, log=print, record=None):
    """The one asked for's turns in the body's meetings on `day` -> [{"asset", "entry", "title", "at", "end",
    "country"}], longest first; the first meeting that has them answers. A person the chair gives the floor
    to only as "the representative of China" is found through the meeting's verbatim record (src/un_pv.py):
    "country" is then the country they spoke for, else None."""
    from src import un_pv
    if record is None and get is _get:
        record = un_pv.text
    listed = meetings(schedule(get("%s/en/schedule/%s" % (SITE, day.isoformat()))), body)
    for asset, title in listed:
        facts = page_facts(get(asset))
        if not facts["entry"]:
            continue
        words = (words_fn or english_words)(facts["entry"], folder, ffmpeg, log=log)
        got, country = turns(words, name), None
        sym = un_pv.symbol(body, facts["title"] or title, day) if not got and record is not None else None
        if sym:
            try:
                country = un_pv.country_of(record(sym), name)
            except Exception as e:                              # noqa: BLE001 - the name alone, as before
                log("  UN speaker: the verbatim record %s didn't answer (%s)" % (sym, e))
            if country:
                got = turns(words, country)
        if got:
            return [{"asset": asset, "entry": facts["entry"], "title": facts["title"] or title, "at": a, "end": b,
                     "country": country} for a, b in got]
    return []


def kaltura(entry):
    return "kaltura:%d:%s" % (PARTNER, entry)


def fetch_stretch(entry, lo, hi, out_path, ffmpeg, height=720):
    """[lo, hi] seconds of the meeting: the picture and the floor sound ("Original"), re-encoded, the two
    renditions cut on their shared clock (src/avsync.cut_renditions: the picture starts 67 ms after the
    sound, and seeking each apart put the sound early; Chris, 5 December 2026)."""
    from src import avsync
    urls = yt._run(["-g", "-f", "bv*[height<=%d]+ba[language=ia]/bv*[height<=%d]+ba/b" % (height, height),
                    kaltura(entry)]).split()
    avsync.cut_renditions(ffmpeg, urls[0], urls[1] if len(urls) > 1 else None, lo, hi, out_path)


def english_words(entry, folder, ffmpeg, log=print):
    """The meeting's English track heard -> [(seconds, word)], cached in `folder` by entry."""
    from src import alignclip
    os.makedirs(folder, exist_ok=True)
    cache = os.path.join(folder, "%s.words.json" % entry)
    if os.path.exists(cache):
        return [tuple(w) for w in json.load(open(cache))]
    url = yt._run(["-g", "-f", "ba[language=en]/ba", kaltura(entry)]).split()[0]
    wav = os.path.join(folder, "%s.wav" % entry)
    heard = alignclip.transcribe(url, wav, ffmpeg, model_size="base.en", log=log)
    words = [(a, w) for w, a, _b in heard]
    json.dump(words, open(cache, "w"))
    os.remove(wav)
    return words


# ---------------------------------------------------------------- who spoke for a country

# The chair gives the floor to "the representative of the United Kingdom"; the plate wants the person
# (Chris, 5 December 2026: "the caption just says the United Kingdom and doesn't have her speaker name").
# The UN's own records don't serve us: the verbatim record (S/PV) sits on documents.un.org, whose
# robots.txt disallows /doc and /api, and lags by days; press.un.org's meeting coverage answers with a
# JavaScript challenge, which we don't defeat; UN Web TV's page lists no speakers. So the name comes from
# the country's own published statement, where a country publishes one: for the UK, GOV.UK's speech page
# ("UK statement at the UN Security Council"), whose speaker, role and delivery date are in its content API.
GOVUK = "https://www.gov.uk"
UK = r"^(the\s+)?(united\s+kingdom|uk|u\.k\.|great\s+britain|britain)$"
POST_NOMINALS = r"(\s+(?:[A-Z]{2,6}|MP|QC|KC))+$"
BODY_PHRASES = {"sc": "UN Security Council", "ga": "UN General Assembly", "hrc": "Human Rights Council"}


def _words(text):
    return {w for w in re.findall(r"[a-z]{4,}", (text or "").lower())} - {
        "statement", "security", "council", "meeting", "united", "nations", "general", "assembly", "kingdom"}


def uk_speaker(body, day, meeting_title="", get=None):
    """The UK's speaker at the body's meeting on `day`, from GOV.UK -> {"name", "title", "link"} or None."""
    import datetime as _dt
    import json as _json
    import urllib.parse
    get = get or _get
    q = {"q": BODY_PHRASES.get(body, "United Nations"), "filter_content_store_document_type": "speech",
         "filter_public_timestamp": "from:%s,to:%s" % (day.isoformat(), (day + _dt.timedelta(days=3)).isoformat()),
         "count": "20", "fields[]": ["title", "link", "description"]}
    found = _json.loads(get(GOVUK + "/api/search.json?" + urllib.parse.urlencode(q, doseq=True)))
    phrase = BODY_PHRASES.get(body, "")
    want = _words(meeting_title)
    best = None
    for r in found.get("results") or []:
        said = "%s %s" % (r.get("title") or "", r.get("description") or "")
        if phrase and phrase.lower() not in said.lower():
            continue
        page = _json.loads(get(GOVUK + "/api/content" + r["link"]))
        details, links = page.get("details") or {}, page.get("links") or {}
        if (details.get("delivered_on") or "")[:10] != day.isoformat() or not links.get("speaker"):
            continue
        overlap = len(want & _words(said + " " + (page.get("description") or "")))
        if best is None or overlap > best[0]:
            best = (overlap, page, r["link"])
    if not best:
        return None
    _o, page, link = best
    name = re.sub(POST_NOMINALS, "", page["links"]["speaker"][0]["title"].strip())
    # "Statement by Ambassador Sarah MacIntosh, UK Permanent Representative to the UN, at the UN Security ..."
    m = re.search(r"\bby\s+[^,]+,\s+(.+?),\s+(?:at|to|in)\s+the\b", page.get("description") or "")
    title = m.group(1) if m else " ".join(((page["links"].get("roles") or [{}])[0].get("title") or "").split())
    return {"name": name, "title": title, "link": GOVUK + link}


def speaker_for(country, body, day, meeting_title="", get=None, log=print, record=None):
    """The person who spoke for `country` (as the request names it): the UK's from GOV.UK, which gives their
    full name and post; any country's from the meeting's verbatim record (src/un_pv.py), by surname and
    country; None otherwise, and the plate keeps the country."""
    if re.match(UK, (country or "").strip(), re.I):
        try:
            got = uk_speaker(body, day, meeting_title, get=get)
        except Exception as e:                                  # noqa: BLE001 - the country, not no clip
            log("  UN speaker: GOV.UK didn't answer (%s); the plate keeps the country" % e)
            got = None
        if got:
            return got
    if record is None and get is not None:
        return None                       # a test's GOV.UK only: the record is asked for live
    from src import un_pv
    sym = un_pv.symbol(body, meeting_title, day)
    if not sym:
        return None
    try:
        rec = (record or un_pv.text)(sym)
    except Exception as e:                                      # noqa: BLE001 - the country, not no clip
        log("  UN speaker: the verbatim record %s didn't answer (%s); the plate keeps the country" % (sym, e))
        return None
    got = un_pv.person_for(rec, country)
    if got:
        got["link"] = un_pv.DOC.format(sym)
    return got


def turns(words, name):
    """The turns of the one asked for ("Barbara Woodward" or "the United Kingdom"): from the chair's handover
    that names them within a dozen words to the next handover."""
    text = [yt._w(words, k) for k in range(len(words))]
    marks = []
    for i in range(len(words)):
        window = " ".join(text[i:i + 5])
        if re.match(FLOOR, window):
            marks.append(i)
    want = [w for w in yt.ev.fold(name).replace("-", " ").split() if len(w) > 2 and w not in ("the", "and", "of")]
    if not want:
        return []
    key = set(want[-1:]) if len(want) > 1 and not re.search(r"\b(united|republic|kingdom|states)\b", name, re.I) \
        else set(want)
    found = []
    for n, i in enumerate(marks):
        stop = marks[n + 1] if n + 1 < len(marks) else len(words)
        # the chair's sentence only ("... to the representative of China."), not the speech's first words
        # ("China commends Liberia ..."); "Mr." and "Ms." end no sentence
        said_to = next((k + 1 for k in range(i + 3, min(i + 16, stop))
                        if words[k][1].rstrip()[-1:] in ".:" and text[k] not in TITLES), min(i + 16, stop))
        near = set(text[i:said_to])
        if not (key <= near):
            continue
        # the speech starts after the handover's sentence: the first full stop after the name, else 4 seconds on
        named = max(k for k in range(i, said_to) if text[k] in key)
        end_of = next((k for k in range(named, min(named + 12, stop)) if words[k][1].rstrip()[-1:] in ".:"), named)
        start = words[min(end_of + 1, len(words) - 1)][0]
        end = min(words[stop][0] if stop < len(words) else start + yt.OPEN_END, start + LONGEST_TURN)
        if end - start > 10:
            found.append((start, end))
    return sorted(found, key=lambda t: t[0] - t[1])
