"""Committee speeches by name for the UK and Ireland (15 December 2026).

Chris's "Give all threads a bump" (15 December 2026), as relayed: add committees where only the floor is covered.

Ireland: the Oireachtas publishes a committee's record in the same form as the Dáil's (data.oireachtas.ie, with a
recordedTime on each speech) and its video on the same kind of page (video-on-demand/joint-committee-on-health/<date>).
api.oireachtas.ie lists the committees that met on a day.

The UK: a select or Lords committee's evidence session has a transcript a few days later (committees-api.parliament.uk),
which names who speaks but gives no times. Parliament TV's log of the recording gives the clock time the session opened
and each panel of witnesses sat down, so a question is placed by the words spoken since then, and the cut finds its own
words. A bill or delegated legislation committee is in Hansard, with times; only its recording has to be found.
"""

from __future__ import annotations

import base64
import datetime
import html
import json
import re
import urllib.parse

from src import clip_describe as cd

COMMITTEE = re.compile(r"\bcommittees?\b", re.I)
PLAIN = {"committee", "committees", "select", "joint", "standing", "the", "and", "on", "of", "in", "at", "for", "lords", "commons",
         "house", "bill", "public", "seanad", "dail", "dáil", "oireachtas", "ireland", "irish", "parliament", "uk", "with"}


def asked(text):
    """The words naming the committee in a message ("the Health committee", "committee on Foreign Affairs") -> a set,
    empty when it only says "committee", or None when it isn't about a committee."""
    t = re.sub(r"<?https?://\S+", " ", text or "")
    hits = list(COMMITTEE.finditer(t))
    if not hits:
        return None
    out = set()
    for m in hits:
        before = re.split(r"\b(?:at|in|to|from|before|during|clip|when)\b|[,.;:]", t[:m.start()])[-1]
        after = re.match(r"\s+(?:on|of|for)\s+((?:(?!\bon\b|\bat\b|\bin\b)[^,.;:\d])+)", t[m.end():], re.I)
        after = "" if not after or re.match(r"(mon|tues|wednes|thurs|fri|satur|sun)day|yesterday|today|last\b", after.group(1), re.I) else after.group(1)
        for part in (before, after):
            out |= {w for w in re.findall(r"[a-z]{3,}", cd.fold(part)) if w not in PLAIN}
    return out


def same(words, name):
    """How much of the asked committee's name this one's carries, 0 to 1 (1 when no name was asked for)."""
    if not words:
        return 1.0
    have = {w for w in re.findall(r"[a-z]{3,}", cd.fold(name))}
    return len(words & have) / float(len(words))


# -- Ireland ----------------------------------------------------------------------------

IE_LIST = "https://api.oireachtas.ie/v1/debates?chamber_type=committee&date_start={0}&date_end={1}&limit=200"


def ie_meetings(first, last, get_json):
    """[(date, record slug, name)] of the Oireachtas committees that met in those days, latest first."""
    out = []
    for r in (get_json(IE_LIST.format(first.isoformat(), last.isoformat())) or {}).get("results") or []:
        rec = r.get("debateRecord") or {}
        m = re.search(r"/debateRecord/([a-z_]+)/(\d{4}-\d{2}-\d{2})/", rec.get("uri") or "")
        if m and (m.group(2), m.group(1)) not in [(d, s) for d, s, _n in out]:
            out.append((m.group(2), m.group(1), (rec.get("chamber") or {}).get("showAs") or m.group(1).replace("_", " ").title()))
    return sorted(out, reverse=True)


# -- the UK: evidence transcripts ------------------------------------------------------------

UK_API = "https://committees-api.parliament.uk/api/OralEvidence"
SEARCH = "https://parliamentlive.tv/Search?Keywords={words}&Member=&MemberId=&House=&Business=&Start={date}&End={date}"
LOGS = "https://parliamentlive.tv/Event/Logs/{0}"
PUBLISHED_WITHIN = 21          # days after the meeting in which its transcript is looked for
PACE = 2.7                     # words a second in an evidence session
ROOM, MOST_ROOM = 45.0, 240.0
MOST_WORDS = 1000              # an exchange is never longer than about six minutes
NAME = re.compile(r"^[\s​﻿]*([A-Z][^:<>]{2,60}?)[\s​]*:[\s​]*$")


def uk_sessions(first, last, get_json):
    """[{id, start, day, committees}] of the evidence sessions with a published transcript."""
    # StartDate and EndDate are the transcript's publication, a day or so to three weeks after the meeting
    out, skip, until = [], 0, last + datetime.timedelta(days=PUBLISHED_WITHIN)
    while skip < 600:
        got = get_json("%s?StartDate=%s&EndDate=%s&Skip=%d&Take=30" % (
            UK_API, first.isoformat(), until.isoformat(), skip)) or {}
        items = got.get("items") or []
        for x in items:
            at = x.get("activityStartDate") or x.get("meetingDate") or ""
            if x.get("document") and first.isoformat() <= at[:10] <= last.isoformat():
                out.append({"id": x["id"], "start": at, "day": at[:10], "committees": [c.get("name") or "" for c in x.get("committees") or []]})
        skip += 30
        if len(items) < 30:
            break
    return out


def document(got):
    """The transcript's HTML out of the API's answer."""
    return base64.b64decode((got or {}).get("data") or "").decode("utf-8", "replace")


def _plain(s):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", s)).replace("​", "").split())


def transcript(page):
    """{"present": the members' names, "chair": name, "said": [(speaker, text, words before it)]}."""
    page = page[page.find("<body"):]
    present, chair, said = "", "", []
    for p in re.findall(r"<(?:p|li)\b[^>]*>(.*?)</(?:p|li)>", page, re.S):
        text = _plain(p)
        if not said and re.match(r"(Members present|Also present)\b", text, re.I):
            present += " " + text.split(":", 1)[-1]
            c = re.search(r"([^;:,]+?)\s*\((?:The )?Chair\)", text, re.I)
            chair = chair or (c.group(1).strip() if c else "")
            continue
        bold = re.match(r"^((?:\s|<(?!b>|strong>|span[^>]*bold)[^>]*>|&#?\w+;|​|[^<>]*aw-[^<>]*>)*)"
                        r"((?:<(?:b|strong|span[^>]*font-weight:\s*bold[^>]*)>.*?</(?:b|strong|span)>\s*)+)", p, re.S)
        who = NAME.match(_plain(bold.group(2))) if bold else None
        if not who and ":" in text[:60]:
            who = re.match(r"^((?:Q\d+\s+)?(?:Chair|Baroness|Lord|Lady|Sir|Dame|Mr|Mrs|Ms|Dr|Professor)?\s?(?:[A-Z][\w'’.-]+\s?){0,5}):\s", text) if bold else None
        if who:
            name = re.sub(r"^Q\d+\s+", "", who.group(1)).strip()
            rest = text.split(":", 1)[1].strip() if ":" in text else ""
            said.append([name, rest])
        elif said and text:
            said[-1][1] += " " + text
    out, n = [], 0
    for name, text in said:
        out.append((name, text.strip(), n))
        n += len(text.split())
    return {"present": present, "chair": chair, "said": out}


def is_member(label, member, chair=""):
    """Is this transcript label ("Danny Kruger", "Chair", "Baroness Chakrabarti") the member asked for?"""
    if re.match(r"(the )?chair(man|woman)?$", label, re.I):
        label = chair
    a, b = cd.fold(label).split(), cd.fold(member.get("name") or "").split()
    titles = {"sir", "dame", "dr", "mr", "mrs", "ms", "rt", "hon", "the", "mp", "kc"}
    a, b = [w for w in a if w not in titles], [w for w in b if w not in titles]
    return bool(a and b) and (a == b or len(b) > 1 and len(a) > 1 and a[-1] == b[-1] and a[0][:3] == b[0][:3]
                              and not {"lord", "baroness", "lady"} & {a[0], b[0]})


def exchanges(got, member):
    """The member's turns: a questioner's with the answers they draw, until another member speaks; a witness's answer
    alone -> [{"text", "own", "before", "asks"}]."""
    out, said, present = [], got["said"], cd.fold(got["present"])
    sits = lambda who: re.match(r"(the )?chair(man|woman)?$", who, re.I) or cd.fold(who) in present
    asks = any(is_member(w, member, got["chair"]) and sits(w) for w, _t, _n in said)
    k = 0
    while k < len(said):
        who, text, before = said[k]
        k += 1
        if not is_member(who, member, got["chair"]):
            continue
        own, whole = text, text
        while asks and k < len(said) and len(whole.split()) < MOST_WORDS:
            if is_member(said[k][0], member, got["chair"]):
                own += " " + said[k][1]
            elif sits(said[k][0]):
                break
            whole += " " + said[k][1]
            k += 1
        out.append({"text": " ".join(whole.split()[:MOST_WORDS]), "own": own, "before": before, "asks": asks})
    return [x for x in out if len(x["own"].split()) >= 15]


def log_times(page):
    """[(epoch, what)] from Parliament TV's log of a recording ("Subject: ...", "Witness(es): ...")."""
    out = []
    for block in re.split(r'<li class="logouter">', page or "")[1:]:
        m = re.search(r'data-time="([^"]+)"', block)
        if m:
            at = datetime.datetime.fromisoformat(m.group(1).replace("Z", "+00:00"))
            out.append(((at if at.tzinfo else at.replace(tzinfo=datetime.timezone.utc)).timestamp(), _plain(block.split("</span>", 1)[-1])))
    return out


def find_recording(name, day, at, get, search_html, subject=""):
    """The committee's recording that day nearest the session's start -> (guid, its log), or (None, [])."""
    words = {w for w in re.findall(r"[a-z]{3,}", cd.fold(name))} - PLAIN
    keyword = max(words, key=len) if words else ""
    found, seen = [], set()
    for key in (keyword, ""):
        page = get(SEARCH.format(words=urllib.parse.quote(key), date=day))
        for guid, label in search_html(page):
            if guid in seen or "BSL" in label or not re.search(r"\bcommittee\b|\bbill\b" if subject else r"\bcommittee\b", label, re.I):
                continue
            seen.add(guid)
            share = len(words & set(re.findall(r"[a-z]{3,}", cd.fold(label)))) / float(len(words) or 1)
            log = None
            if subject and share < 0.6:                        # "Eighth Delegated Legislation Committee": its log names the draft
                log = log_times(get(LOGS.format(guid)))
                title = {w for w in re.findall(r"[a-z]{4,}", cd.fold(subject))} - PLAIN
                said = cd.fold(" ".join(x[1] for x in log))
                share = sum(w in said for w in title) / float(len(title) or 1)
            if share >= 0.6:
                clock = re.search(r"(\d{1,2})[.:](\d{2})\s*([ap])m", label, re.I)
                mins = (int(clock.group(1)) % 12 + (12 if clock.group(3).lower() == "p" else 0)) * 60 + int(clock.group(2)) if clock else 0
                late = mins - at if at is not None else 0      # a sitting begun after the speech isn't the one
                found.append((late + 720 if subject and late > 5 else abs(late), guid, log))
        if found:
            break
    if not found:
        return None, []
    _d, guid, log = min(found, key=lambda f: f[0])
    return guid, log if log is not None else log_times(get(LOGS.format(guid)))


def place(turn, log, start, said=None):
    """(from, to) epoch seconds in which the exchange is heard: counted in words from the session's opening in the log.
    With the transcript's turns (`said`), each later "Witness(es)" line of the log is matched to the first words of
    the witness it names, and the exchange is counted from the last such line before it, at the pace the words
    between the lines were spoken (16 December 2026: a minister's panel an hour into a joint committee, counted from the
    opening at PACE, was placed six minutes early)."""
    marks = [(t, what) for t, what in log if re.match(r"(subject|witness)", what, re.I)]
    opened = (marks[0][0] if marks else None) or (log[0][0] if log else start)
    anchors = [(opened, 0)]
    for t, what in marks[1:] if said else []:
        if not re.match(r"witness", what, re.I):
            continue
        heard = cd.fold(what)
        at = next((n for who, _x, n in said if _surname(who) and re.search(r"\b%s\b" % re.escape(_surname(who)), heard)
                   and n > anchors[-1][1]), None)
        if at is not None and t > anchors[-1][0]:
            anchors.append((t, at))
    t0, w0 = [a for a in anchors if a[1] <= turn["before"]][-1]
    pace = PACE
    if len(anchors) > 1 and w0:                             # the pace of the words before this panel
        before = [a for a in anchors if a[1] <= w0]
        pace = min(max((w0 - before[0][1]) / max(t0 - before[0][0], 1.0), 1.5), 3.5)
    into = (turn["before"] - w0) / pace + (t0 - opened)
    length = len(turn["text"].split()) / 2.5
    room = min(ROOM + 0.12 * into, MOST_ROOM)
    return opened + into - room, opened + into + length + room + 0.05 * into


def recorded(sessions, log):
    """The sessions a recording holds: those whose committee its log's words name."""
    heard = set(re.findall(r"[a-z]{4,}", cd.fold(" ".join(what for _t, what in log))))
    named_by = lambda n: set(re.findall(r"[a-z]{4,}", cd.fold(n))) - PLAIN
    share = lambda x: max([len(named_by(n) & heard) / float(len(named_by(n)) or 1) for n in x["committees"]] or [0])
    return [x for x in sessions if share(x) >= 0.6]


# -- no one named: the sharpest exchange (Chris, 16 December 2026) ------------------------------------------------
#
# Chris, 16 December 2026, after a tag asking James Bot for "the strongest exchange" of a committee session got "I
# couldn't tell whose speech you mean": "so he can use judgment on requests like the one I have in the future". With no
# name, every question in the session's transcript and the answers it drew are read, and the sharpest is taken: the
# most of the asked topic's words, then a question that presses ("Do you accept that ..."), then an answer that says
# yes or no, then the fuller answer. The reply says who was picked, so a name can change it.

PRESS = re.compile(r"\b(do you accept|do you agree|do you admit|will you|would you accept|can you confirm|can you guarantee|"
                   r"will the government|is it not|isn't it|aren't you|yes or no|why not|how can|are you saying|"
                   r"concede|acknowledge|rule out|guarantee)\b", re.I)
DIRECT = re.compile(r"(?:^|[.,;:!?]\s+|\bbut,?\s+)(yes|no)\b", re.I)
JUDGE_WORDS = {"strongest", "strong", "best", "sharpest", "sharp", "toughest", "key", "main", "exchange", "exchanges",
               "moment", "moments", "session", "sessions", "evidence", "hearing", "committee", "committees", "joint",
               "select", "draft", "bill", "live", "demo", "captions", "caption", "subtitles", "logo", "branding", "clean",
               "please", "sitting", "recording", "link"}
FULLER = 300                   # words of answer past which a longer one is no better


def _surname(label):
    """A transcript label's surname, folded ("Bridget Phillipson" -> "phillipson"; "Chair" -> "")."""
    words = [w for w in cd.fold(re.sub(r"\(.*?\)", " ", label)).split() if w not in {"mp", "kc", "obe", "cbe", "mbe", "qc"}]
    return "" if not words or re.match(r"(the )?chair", cd.fold(label)) else words[-1]


def all_exchanges(got):
    """Every sitting member's question with the answers it draws, until a member speaks again ->
    [{"text", "own" (the answers), "question", "who" (the questioner), "answering" (the first to answer), "before", "asks"}]."""
    said, present = got["said"], cd.fold(got["present"])
    sits = lambda who: bool(re.match(r"(the )?chair(man|woman)?$", who, re.I)) or cd.fold(who) in present
    out, k = [], 0
    while k < len(said):
        who, text, before = said[k]
        k += 1
        if not sits(who):
            continue
        whole, answers, answering = text, [], ""
        while k < len(said) and not sits(said[k][0]) and len(whole.split()) < MOST_WORDS:
            answering = answering or said[k][0]
            answers.append(said[k][1])
            whole += " " + said[k][1]
            k += 1
        own = " ".join(answers)
        if len(own.split()) >= 15:
            out.append({"text": " ".join(whole.split()[:MOST_WORDS]), "own": own, "question": text, "who": who,
                        "answering": answering, "before": before, "asks": True})
    return out


def judge(turns, topics):
    """The sharpest of all_exchanges' turns (see above)."""
    def key(t):
        opening = " ".join(t["own"].split()[:80])
        return (cd.score_text(t["text"], topics), bool(PRESS.search(t["question"])), bool(DIRECT.search(opening)),
                min(len(t["own"].split()), FULLER))
    return max(turns, key=key)


def judged_topics(text, words=()):
    """The topic words of a request that names no one, less the words about the clip itself and the committee."""
    skip = JUDGE_WORDS | PLAIN | set(words or ())
    return [w for w in cd.topic_words(text) if cd.fold(w) not in skip]
