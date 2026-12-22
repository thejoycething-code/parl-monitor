"""The Senedd's plenary by name: the Record's exact second on Senedd.tv, 5 December 2026.

Chris, 5 December 2026: "Keep going on all legislatures in all countries we
operate. That includes Holyrood and the Senedd."

record.senedd.wales (robots.txt allows all) exports each plenary sitting's
transcript as XML (src/ingest/senedd.py: XMLExport, committee 908 = the
Seventh Senedd). Every contribution carries ContributionTime and a Senedd.tv
link with its own second into the sitting's video
("senedd.tv/en/16473?startPos=547"), so a speech is placed exactly.

The video itself is not fetched: Senedd.tv's player (player.senedd.tv) sends a
direct request to its error page and serves its streams only inside its own
embed, and getting round that would be getting round an access check. So a
request by name is answered with the speech's own Senedd.tv link and its start
and end, for the site's own "Clip, share and download"; a video attached to the
message is still cut under the Senedd's rules (the attached-file route).
"""

import html as _html
import re
import urllib.request

INDEX = "https://record.senedd.wales/XMLExport/?committee=908&page={0}"
TRANSCRIPT = "https://record.senedd.wales/XMLExport/Download?meetingID={0}&xmlDownloadType=EnglishTranscript"
TV = "https://www.senedd.tv/en/{0}?startPos={1}"

# The Senedd's own YouTube channel (13 December 2026, the UK gaps thread): every
# plenary is streamed there twice, "Plenary | Senedd" (English, with the
# interpretation) and "Cyfarfod Llawn | Senedd" (Welsh). Titles carry no date,
# so the stream's own date places it. The stream starts some minutes before
# Senedd.tv's recording (about 700 seconds on 9 December 2026), so the Record's
# second is moved by an offset measured each sitting: the same five words in
# the Record and in YouTube's captions, the median over the sitting.
YT_CHANNEL = "UCfFbE37IX0a-XAKE9yw-CPQ"
YT_SITTING = r"^\s*plenary\s*\|\s*senedd\b"
YT_LOOKS = 12           # the newest streams looked at for the day
MIN_MATCHES = 3


def user_agent():
    from src import http
    return http.USER_AGENT_TEMPLATE.format(contact=http.DEFAULT_CONTACT)


def _get(url, timeout=120):
    req = urllib.request.Request(url, headers={"User-Agent": user_agent()})
    with urllib.request.urlopen(req, timeout=timeout) as fh:
        return fh.read()


def sittings(day, get=_get, pages=3):
    """The plenary meeting ids held on `day` (the export's index, newest first)."""
    from src.ingest import senedd
    want = day.isoformat()
    out = []
    for page in range(1, pages + 1):
        rows = senedd.parse_vote_index(get(INDEX.format(page), 60).decode("utf-8", "replace"))
        out += [s.meeting_id for s in rows if s.dated == want]
        if not rows or min(s.dated for s in rows) < want:
            break
    return out


# Committees (22 December 2026): the same export lists every meeting, committee and plenary alike, under
# committee=0 ("All"), each row naming its committee ("Health and Social Care Committee"); a committee's transcript
# carries the same Senedd.tv second for each contribution.
ALL = "https://record.senedd.wales/XMLExport/?committee=0&page={0}"
COMMON = {"committee", "and", "the", "of", "on", "for", "senedd", "welsh", "parliament", "s", "llywydd"}


def meetings(day, get=_get, pages=12):
    """[(meeting id, committee name)] held on `day`, from the export's "All" index (newest first, 16 a page)."""
    want = day.isoformat()
    out = []
    for page in range(1, pages + 1):
        raw = get(ALL.format(page), 60).decode("utf-8", "replace")
        dates = []
        for row in re.findall(r"<tr>(.*?)</tr>", raw, re.S):
            mid = re.search(r"meetingID=(\d+)", row)
            when = re.search(r"(\d\d)/(\d\d)/(\d\d\d\d) \d\d:\d\d", row)
            if not (mid and when):
                continue
            dated = "%s-%s-%s" % (when.group(3), when.group(2), when.group(1))
            dates.append(dated)
            cells = [" ".join(_html.unescape(re.sub(r"<[^>]+>", " ", c)).split())
                     for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
            name = next((c for c in cells if c and not re.match(r"^\d\d/", c)), "")
            if dated == want:
                out.append((int(mid.group(1)), name))
        if not dates or min(dates) < want:
            break
    return out


def _words(text):
    return set(re.findall(r"[a-z]+", text.lower().replace("\u2019", "'"))) - COMMON


def committee_named(text, names):
    """The committee among `names` that `text` names: the most of its own words said (at least one), or None."""
    said = _words(text)
    best = sorted(((len(_words(n) & said), n) for n in set(names) if n and n.lower() != "plenary"), reverse=True)
    return best[0][1] if best and best[0][0] and (len(best) == 1 or best[0][0] > best[1][0]) else None


def _field(block, name):
    m = re.search(r"<%s>(.*?)</%s>" % (name, name), block, re.S)
    return _html.unescape(m.group(1)).strip() if m else ""


def contributions(xml):
    """A sitting's contributions in order: {"name", "member_id", "at", "lang", "text", "item"}."""
    out = []
    for _tag, block in re.findall(r"<(XML_[^>\s]*_English)>(.*?)</\1>", xml, re.S):
        link = _field(block, "contribution_spoken_seneddTv") or _field(block, "contribution_translated_seneddTv")
        m = re.search(r"startPos=(\d+)", link)
        body = " ".join(re.sub(r"<[^>]+>", " ", _field(block, "Contribution_English")).split())
        out.append({"name": _field(block, "Member_name_English"), "member_id": _field(block, "Member_Id"),
                    "at": int(m.group(1)) if m else None, "lang": _field(block, "contribution_language"),
                    "text": body, "item": _field(block, "Agenda_item_english"),
                    "order": int(_field(block, "Contribution_Order_ID") or 0)})
    return sorted(out, key=lambda c: c["order"])


def speech(rows, name):
    """The member's longest contribution -> it with "end" (the next contribution's second), or None."""
    timed = [c for c in rows if c["at"] is not None]
    mine = [c for c in timed if c["name"] == name and c["text"]]
    if not mine:
        return None
    best = max(mine, key=lambda c: len(c["text"]))
    later = [c["at"] for c in timed if c["at"] > best["at"]]
    return dict(best, end=min(later) if later else None, turns=len(mine))


def clock(s):
    s = int(s)
    return "%d:%02d:%02d" % (s // 3600, s % 3600 // 60, s % 60) if s >= 3600 else "%d:%02d" % (s // 60, s % 60)


def _fold(w):
    return re.sub(r"[^a-z0-9']", "", w.lower().replace("\u2019", "'"))


def offset(rows, words, span=5, step=12):
    """Seconds to add to the Record's second to land in the YouTube stream: the median of
    (caption time - Record second) over English phrases found in the captions; None when fewer than
    MIN_MATCHES agree (a stream that is not this sitting, or no captions)."""
    seq = [_fold(w) for _t, w in words]
    at = {}
    for i in range(len(seq) - span + 1):
        at.setdefault(tuple(seq[i:i + span]), words[i][0])
    got = []
    for c in rows:
        if c.get("at") is None or not str(c.get("lang", "")).lower().startswith("en"):
            continue
        ws = [_fold(w) for w in c["text"].split()]
        for k in range(10, min(len(ws) - span, 200), step):
            key = tuple(ws[k:k + span])
            if "" in key or key not in at:
                continue
            got.append(at[key] - c["at"])
            break
    if len(got) < MIN_MATCHES:
        return None
    got.sort()
    mid = got[len(got) // 2]
    near = [g for g in got if abs(g - mid) <= 60]     # a phrase said twice is an outlier, not a vote
    if len(near) < MIN_MATCHES:
        return None
    near.sort()
    return near[len(near) // 2]


def yt_stream(day, list_fn=None, facts_fn=None):
    """The day's English plenary stream on the Senedd's channel -> (video, title), or None."""
    from src import es_youtube as yt
    listed = (list_fn or yt.listing)(YT_CHANNEL)
    looks = [(i, t) for i, t in listed if re.search(YT_SITTING, t, re.I)][:YT_LOOKS]
    for video, title in looks:
        try:
            when = (facts_fn or yt.video_facts)(video)[0]
        except OSError:
            continue
        if when == day:
            return video, title
    return None
