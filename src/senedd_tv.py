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
