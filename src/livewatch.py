"""Clip a speech while the debate is still going (Chris, 28 November 2026).

"Can we make it so it's possible to live post parliamentary debates; for that
we'll need the ability to clip and post speeches as soon as they happen."

The debate pack (src/debatepack.py) waits for Hansard, which publishes a long
debate about three hours behind the chamber. This reads the LIVE stream
instead:

  1. LISTEN. Every minute, the last minute of the live stream is fetched at
     the lowest rendition (the live manifest honours start=...&end=...; measured
     7 September 2026, src/debatepack.window_is_honoured) and transcribed with
     Whisper on the Mini's CPU. The words go on a rolling transcript with wall
     clock times.
  2. WHO. The Chair names every speaker before they speak ("I call Jim
     Shannon"). `chair_calls` finds those calls and matches them to the
     members table, by name or by seat ("the Member for Strangford"). A turn
     runs from one call to the next. A turn the Chair did not name stays
     unnamed until a person names it; nothing guesses.
  3. WHAT. A turn on our ground (the taxonomy's patterns) gets a passage of
     whole sentences, 30 to 60 seconds of speech, by the reel's own rule
     (socialcut.reel_passage, with quotes.usable's guard against passages
     that misrepresent the member).
  4. CUT. Once the passage is over (the next call is heard, or the passage
     ended SETTLE_S ago), its window is fetched again at 1080p with a margin,
     transcribed, and cut on its first and last words (socialcut.cut_bounds),
     exactly as the evening tools cut.
  5. ON THE SITE. The clip (16:9 and 9:16, the .srt) and the text for X and
     for other platforms go to the staff site's Key debate today page with
     every speaker so far, their score on the issue and their last vote
     (Chris, 29 November 2026: not Slack, no API keys). Nothing is posted by
     the monitor: the person who downloads a clip and posts it is the
     approval.

THE TERMS (Chris, 28 November 2026, "Post within the terms now"; memory
uk-footage-licence). Parliament's terms allow the footage only "to make a fair
and accurate report of parliamentary proceedings", forbid fundraising and any
editing beyond selecting excerpts (cl. 2.1), and ask for nothing out of context.
So by default a UK live clip is TRIM-ONLY: one continuous span, the whole
picture (letterboxed for 9:16, never cropped), no logo, no name plate, nothing
burned in; captions travel as an .srt for the platform's own player, and the
member's name goes in the post text. `config/live-clip.yaml` can switch a
parliament to the house style (`edits: full`) only by a person's decision.
The draft post is checked by `post_problems`: no donation or fundraising ask,
the source link present, no em dashes.

Pure functions here are tested (tests/test_livewatch.py); the loop that
fetches, transcribes and posts is tools/live_clip.py.
"""

from __future__ import annotations

import datetime
import difflib
import hashlib
import json
import os
import re
import subprocess
import unicodedata

# Chris, 29 November 2026: "We need to tweet almost immediately after it
# happens." Shorter chunks and a shorter settle: from the member's last word to
# the clip on the site is about SETTLE_S + CHUNK_S + LAG_S + the cut (~30 s),
# about a minute and a half, and a closed turn (the next call heard) does not
# wait for the settle at all.
SETTLE_S = 10.0          # a passage this far behind the transcript's end is over
CHUNK_S = 30.0           # each listen fetches this much of the stream
LAG_S = 15.0             # and stays this far behind live, so the segments exist
CUT_MARGIN_S = 8.0       # window fetched either side of the passage to cut it
WIDE_MARGIN_S = 45.0     # the second try when the passage was not heard

UK_CREDIT = "Footage: UK Parliament (parliamentlive.tv)"

_WORD = re.compile(r"[a-z0-9']+")


def norm(word):
    """Lower case, accents folded ('Ó Ríordáin' -> 'o riordain'), words only."""
    text = unicodedata.normalize("NFKD", (word or "").lower().replace("’", "'"))
    m = _WORD.findall("".join(c for c in text if not unicodedata.combining(c)))
    return " ".join(m)


# -- listening ---------------------------------------------------------------

def next_chunk(last_end, now, chunk_s=CHUNK_S, lag_s=LAG_S):
    """(start, end) of the next span to fetch, or None if it is not yet ready.

    `last_end` is where the transcript stops (None at the first listen: start
    one chunk behind live). Spans never overlap and never run ahead of
    `now - lag_s`; a span shorter than a third of a chunk waits."""
    edge = now - datetime.timedelta(seconds=lag_s)
    start = last_end or (edge - datetime.timedelta(seconds=chunk_s))
    if (edge - start).total_seconds() < chunk_s / 3.0:
        return None
    end = min(edge, start + datetime.timedelta(seconds=chunk_s))
    return start, end


def absolute_words(words, chunk_start):
    """[(word, rel_start, rel_end)] from one chunk -> [(word, epoch_s, epoch_s)]."""
    base = chunk_start.timestamp()
    return [(w, base + a, base + b) for w, a, b in words]


def append_words(transcript, new):
    """Add a chunk's words, dropping any that start before the transcript ends
    (a chunk's first segment can begin a second or two early)."""
    edge = transcript[-1][1] if transcript else float("-inf")
    return transcript + [w for w in new if w[1] > edge + 0.05]


# -- who is speaking -----------------------------------------------------------

_CALL = re.compile(r"\bi call\b")
_LEADS = ("the", "right", "honourable", "hon", "and", "learned", "gallant", "lady", "gentleman",
          "member", "members", "friend", "my", "dr", "mr", "mrs", "ms", "miss", "sir", "dame", "lord",
          "baroness", "minister", "shadow",
          # the Dáil and Seanad (1 December 2026): "I call Deputy ...",
          # "I call the Minister of State, Deputy ...", "I call Senator ..."
          "deputy", "senator", "teachta", "of", "state")


def _member_keys(members):
    """[(tokens, member, kind)]: each member by name and, for MPs, by seat.
    A member who carries a `last` name (the Oireachtas's: the Ceann Comhairle
    calls "Deputy McDonald") is also keyed by it, but only when no other
    member shares it."""
    out = []
    lasts = {}
    for m in members:
        last = norm(m.get("last") or "")
        if last:
            lasts.setdefault(last, []).append(m)
    for last, ms in lasts.items():
        if len(ms) == 1:
            out.append((last.split(), ms[0], "last"))
    for m in members:
        name = norm(re.sub(r"\b(MP|KC|QC)\b", "", m.get("name") or ""))
        if name:
            out.append((name.split(), m, "name"))
        seat = norm(m.get("seat") or "")
        if seat:
            out.append((seat.split(), m, "seat"))
    return out


def match_member(heard, members, min_ratio=0.86):
    """The member a few heard words name, or None. `heard` is the words after
    "I call", leads ("the hon. Member for") dropped. Whisper misspells names
    now and then, so the match is fuzzy but strict, and a near tie is refused:
    a wrong name plate under a member is worse than none."""
    toks = [t for t in norm(" ".join(heard)).split()]
    seat_mode = False
    while toks and toks[0] in _LEADS + ("for",):
        if toks[0] == "for":
            seat_mode = True
        toks = toks[1:]
    if not toks:
        return None
    scored = []
    for key, m, kind in _member_keys(members):
        if seat_mode and kind != "seat":
            continue
        cand = " ".join(toks[:len(key)])
        r = difflib.SequenceMatcher(None, " ".join(key), cand).ratio()
        scored.append((r, m))
    scored.sort(key=lambda x: -x[0])
    if not scored or scored[0][0] < min_ratio:
        return None
    if len(scored) > 1 and scored[1][0] > scored[0][0] - 0.03 and scored[1][1] is not scored[0][1] \
            and scored[1][1].get("id") != scored[0][1].get("id"):
        return None
    return scored[0][1]


def chair_calls(words, members, look=7):
    """[(word_index, member_or_None)] for every "I call ..." in the transcript.
    The index is the first word of the call; the turn starts after it."""
    toks = [norm(w) for w, _a, _b in words]
    out = []
    for i in range(len(toks) - 1):
        if toks[i] == "i" and toks[i + 1] == "call":
            heard = [w for w, _a, _b in words[i + 2:i + 2 + look]]
            # stop at the end of the sentence the call is in
            cut = []
            for w in heard:
                cut.append(w)
                if w.rstrip().endswith((".", "!", "?")):
                    break
            out.append((i, match_member(cut, members)))
    return out


def turns(words, calls):
    """[{start_i, end_i, member}] splitting the transcript at the Chair's calls.
    end_i is exclusive; the last turn is still open (end_i = len(words))."""
    out, bounds = [], [(i, m) for i, m in calls]
    if not bounds or bounds[0][0] > 0:
        bounds = [(-1, None)] + bounds
    for n, (i, m) in enumerate(bounds):
        start = i + 2 if i >= 0 else 0           # past "I call"
        # past the called name: to the end of the call's sentence (at most 8 words)
        if i >= 0:
            for j in range(start, min(len(words), start + 8)):
                if words[j][0].rstrip().endswith((".", "!", "?")):
                    start = j + 1
                    break
        end = bounds[n + 1][0] if n + 1 < len(bounds) else len(words)
        if end > start:
            out.append({"start_i": start, "end_i": end, "member": m,
                        "closed": n + 1 < len(bounds)})
    return out


# -- what to clip ---------------------------------------------------------------

def text_of(words, a, b):
    return " ".join(w.strip() for w, _x, _y in words[a:b]).strip()


def candidate(words, turn, patterns, transcript_end, settle_s=SETTLE_S):
    """The turn's clip, or None: {passage, first_i, last_i, start, end, ready}.
    `ready` is True once the passage is over: the turn has closed, or the
    passage's last word is `settle_s` behind the transcript's end."""
    from src import socialcut as sc
    body = words[turn["start_i"]:turn["end_i"]]
    passage = sc.reel_passage(text_of(body, 0, len(body)), patterns)
    if not passage:
        return None
    span = sc.word_span(body, passage, min_ratio=0.6)
    if not span:
        return None
    first, last, _ratio = span
    start, end = body[first][1], body[last][2]
    ready = turn["closed"] or (transcript_end - end) >= settle_s
    return {"passage": passage, "first_i": turn["start_i"] + first, "last_i": turn["start_i"] + last,
            "start": start, "end": end, "ready": bool(ready)}


def full_speech(words, turn, patterns, min_tail=6):
    """The whole of a closed turn on the issue, as a clip: from the member's
    first word to the end of their last full sentence (the Chair's "Order."
    before the next call is left out). None while the turn is open or off the
    issue. Chris, 29 November 2026: "options for full speech vs a shorter
    segment"."""
    if not turn.get("closed"):
        return None
    body = words[turn["start_i"]:turn["end_i"]]
    if not body or not mentions(text_of(body, 0, len(body)), patterns):
        return None
    last = len(body) - 1
    # back off a short trailing sentence (the Chair between speeches)
    ends = [i for i, w in enumerate(body) if w[0].rstrip().endswith((".", "!", "?"))]
    if len(ends) >= 2 and ends[-1] - ends[-2] < min_tail:
        last = ends[-2]
    if last < 5:
        return None
    return {"passage": text_of(body, 0, last + 1), "first_i": turn["start_i"], "last_i": turn["start_i"] + last,
            "start": body[0][1], "end": body[last][2], "ready": True, "kind": "full"}


def clip_id(event, start, passage):
    """Stable across listens: the same passage of the same turn is one clip."""
    h = hashlib.sha1(("%s|%d|%s" % (event, int(start // 30), norm(passage)[:80])).encode()).hexdigest()
    return h[:10]


# -- the post ---------------------------------------------------------------------

FORBIDDEN = re.compile(r"\b(donat\w*|fundrais\w*|chip in|give now|support us financially|"
                       r"gift aid)\b|£\s*\d", re.I)


# How each side is introduced (Chris, 29 November 2026: "amend what they say
# to not give their views validity or credence, for example claims rather than
# states to cast doubt over what they say where appropriate"). The member's
# words are always quoted exactly; only the line that introduces them changes.
LEAD = {"opponent": "claims", "ally": "", "open": ""}


HOUSE_NAMES = {"Lords": "the House of Lords", "dail": "the Dáil", "seanad": "the Seanad"}


def post_text(member, house, debate, passage, link, limit=230, side="open", credit=""):
    """The longer draft post: who, where, the words as spoken, the source link.
    No footage credit for Westminster (Chris, 29 November 2026: "It doesn't
    need the footage parliament tv disclaimer"); the Oireachtas licence asks
    for one, so Irish posts pass `credit` and it ends the post."""
    who = who_of(member) or "A member"
    from src import oireachtas_tv as otv
    where = "the " + otv.committee_name(house) if otv.is_committee(house) else HOUSE_NAMES.get(house, "the House of Commons")
    quote = " ".join((passage or "").split())
    if len(quote) > limit:
        cut = quote[:limit].rsplit(" ", 1)[0].rstrip(",;:")
        quote = cut + "..."
    verb = "claimed" if side == "opponent" else ""
    head = "%s %s in %s today" % (who, verb, where) if verb else "%s in %s today" % (who, where)
    lines = ["%s, %s:" % (head, debate) if debate else head + ":",
             "", "“%s”" % quote, "", "Watch the debate: %s" % link] + (["", credit] if credit else [])
    return "\n".join(lines).replace("—", ",").replace("–", "-")


X_LIMIT = 280
URL_WEIGHT = 23          # X counts every link as 23 characters


def weighted_length(text):
    n = 0
    for part in re.split(r"(https?://\S+)", text or ""):
        n += URL_WEIGHT if part.startswith(("http://", "https://")) else len(part)
    return n


def x_text(who, passage, link, side="open", head=None):
    """The text for X, fitted to ONE post of 280 (Chris, 29 November 2026:
    "it should all fit within the X's character allowance in one post as we'll
    thread many videos after one another"): our framing line, the words as
    spoken (shortened on a word), the link to the moment in the recording.
    No hashtags (Chris, 29 November 2026: "they're actively punished now")."""
    who = who or "A member"
    if not head:
        lead = LEAD.get(side) or ""
        head = "%s %s:" % (who, lead) if lead else "%s:" % who
    tail = "\n\n%s" % link
    quote = re.sub(r"\s*[\u2014\u2013]\s*", ", ", " ".join((passage or "").split()))   # no dashes in our posts
    room = X_LIMIT - weighted_length(head + "\n\n\u201c\u201d" + tail)
    if len(quote) > room:
        quote = quote[:max(0, room - 3)].rsplit(" ", 1)[0].rstrip(",;:") + "..."
    return "%s\n\n\u201c%s\u201d%s" % (head, quote, tail)


def thread_opener(title, house, link):
    """The post the thread hangs from, before the first clip."""
    where = "peers" if house == "Lords" else "MPs"
    return "LIVE: %s are debating %s. We'll post the key moments here as they happen.\n\n%s" % (
        where, title or "assisted suicide", link)


# -- answering an opponent's claim --------------------------------------------------
#
# Chris, 29 November 2026: "when an opponent makes a claim we can add in
# responses that counter it either from UK evidence or jurisdictions around the
# world". No AI: config/rebuttals.yaml holds the answers, each a sourced fact
# with the words that call for it. Every figure there was read from its source
# and dated; add new ones the same way.

_REBUTTALS = None


def rebuttals(path=None):
    global _REBUTTALS
    if _REBUTTALS is None or path:
        import os
        import yaml
        path = path or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                    "config", "rebuttals.yaml")
        with open(path, encoding="utf-8") as fh:
            got = yaml.safe_load(fh) or {}
        _REBUTTALS = [dict(r, rx=re.compile("|".join(r["when"]), re.I)) for r in got.get("rebuttals") or []]
        _FRAMES["ally"] = [dict(r, rx=re.compile("|".join(r["when"]), re.I)) for r in got.get("allies") or []]
    return _REBUTTALS


_FRAMES = {}


def frame(member, passage, side, quote="", used=None):
    """Our line in front of the quote (Chris, 29 November 2026: "interpret what
    they say more and spin it for our side"). No AI: each answer in
    config/rebuttals.yaml carries the `frame` that casts doubt on the claim it
    answers, and `allies` holds frames for our side. The topic the quoted line
    raises wins over the rest of the passage. `used` (a set the sitting keeps)
    holds the frames already in the thread, so a frame repeats only when no
    other fits; the one chosen is added to it. "" when nothing fits: the post
    then opens "Who claims:" or "Who:"."""
    who = who_of(member)
    if not who or side not in ("opponent", "ally"):
        return ""
    pool = rebuttals() if side == "opponent" else (rebuttals() and _FRAMES.get("ally") or [])
    fits = [r for text in (quote, passage) for r in pool if text and r.get("frame") and r["rx"].search(text)]
    if not fits:
        return ""
    used = used if used is not None else set()
    pick = next((r for r in fits if r["id"] not in used), fits[0])
    used.add(pick["id"])
    return pick["frame"].strip().replace("{who}", who)


def counters(passage, side, limit=2, quote=""):
    """The sourced replies for an opponent's words: [{id, text, source, url}].
    Only opponents are answered; each answer fits one post. Answers to the
    quoted line come first, then to the rest of the passage."""
    if side != "opponent" or not (passage or quote):
        return []
    out = []
    ranked = sorted(rebuttals(), key=lambda r: 0 if quote and r["rx"].search(quote) else 1)
    for r in ranked:
        if r["rx"].search(quote or "") or r["rx"].search(passage or ""):
            out.append({"id": r["id"], "text": "%s\n\n%s" % (r["reply"].strip(), r["url"]),
                        "source": r["source"], "url": r["url"]})
        if len(out) >= limit:
            break
    return out


# How a member is named on X (Chris, 29 November 2026: "include the MPs X
# handle for where one exists. Where it doesn't we don't need to state their
# constituency. Go with something like Labour MP Dr Simon Opher").
PARTY_SHORT = {"Labour (Co-op)": "Labour", "Liberal Democrat": "Lib Dem", "Scottish National Party": "SNP",
               "Democratic Unionist Party": "DUP", "Social Democratic & Labour Party": "SDLP",
               "Ulster Unionist Party": "UUP", "Green Party": "Green", "Traditional Unionist Voice": "TUV",
               "Independent Labour": "Independent", "Conservative Independent": "Independent",
               "Social Democratic and Labour Party": "SDLP", "Alliance Party": "Alliance",
               "People Before Profit Alliance": "People Before Profit"}
# a chamber's members by the words of its name, where the house is a chamber's own channel name
# (src/es_youtube.CHANNELS): "Northern Ireland Assembly" -> MLA, "Georgia State Senate" -> Senator
HOUSE_ROLES = ((r"scottish parliament|holyrood", "MSP"), (r"\bsenedd\b|welsh parliament", "MS"), (r"european parliament", "MEP"), (r"northern ireland assembly", "MLA"), (r"london assembly", "AM"), (r"bundestag", "MdB"), (r"bundesrat", "member"),
               (r"senat\b|senado|senate|guam legislature", "Senator"), (r"house of delegates", "Delegate"),
               (r"house of representatives|c[aá]mara de representantes", "Representative"),
               (r"council of the district", "Councilmember"), (r"assembly of ontario", "MPP"),
               (r"legislative assembly of (alberta|manitoba)", "MLA"), (r"\bassembly\b", "Assemblymember"),
               (r"diputados|congreso de la rep", "deputy"), (r"legislatur", "legislator"))
NO_PARTY = ("", "Bishops", "Speaker", "Lord Speaker", "niez.")      # niez.: the Sejm's unaffiliated MPs


def x_handle(value):
    """'@jimshannonmp' from a twitter.com or x.com address (or a bare handle)."""
    v = (value or "").strip().rstrip("/")
    if "?" in v or "/intent/" in v or "/i/" in v:
        return ""
    h = v.rsplit("/", 1)[-1].lstrip("@") if v else ""
    return "@" + h if re.fullmatch(r"[A-Za-z0-9_]{1,15}", h) else ""


def who_of(member):
    """'Labour MP Dr Simon Opher', 'DUP MP Jim Shannon (@jimshannonmp)',
    'Crossbench peer Baroness Finlay of Llandaff'. No constituency."""
    if not member or not member.get("name"):
        return ""
    party = (member.get("party") or "").strip()
    # "House" and "Senate": the US Congress (src/file_clips.people), "Democratic Representative Steny H. Hoyer"
    role = {"Lords": "peer", "dail": "TD", "seanad": "Senator", "House": "Representative",
            "Senate": "Senator", "Cámara de Diputados": "deputy", "Eerste Kamer": "senator",
            "Congreso": "deputy", "Parlamento de Cantabria": "deputy"}.get(member.get("house"))
    if role is None:   # Spain's regional chambers (src/file_clips.REGIONS): diputados
        house = member.get("house") or ""
        role = "deputy" if house.startswith(
            ("Cortes de", "Parlamento de", "Parlamento Vasco", "Asamblea de", "Junta General", "Corts")) else \
            next((r for pattern, r in HOUSE_ROLES if re.search(pattern, house, re.I)), "MP")
    if member.get("title"):                 # an office, not a party (a UN ambassador, src/un_webtv.py)
        who = "%s, %s" % (member["name"], member["title"])
    elif party in NO_PARTY:
        who = member["name"]
    else:
        who = "%s %s %s" % (PARTY_SHORT.get(party, party), role, member["name"])
    h = x_handle(member.get("x"))
    return "%s (%s)" % (who, h) if h else who


def post_problems(text, link):
    """[] when the draft is fit to go to review, else what is wrong with it."""
    out = []
    if FORBIDDEN.search(text or ""):
        out.append("asks for money: the footage may not be used for financial gain (cl. 1.2)")
    if link and link not in (text or ""):
        out.append("no link to the source")
    if "—" in (text or ""):
        out.append("em dash")
    return out


def record_line(last_vote):
    """One line on the member's last scored vote on the area."""
    if not last_vote:
        return "No scored vote on this issue in the monitor."
    date, ref, stance = last_vote
    side = "with us" if (stance or 0) > 0 else "against us" if (stance or 0) < 0 else "neither way"
    return "Last vote on this issue: %s (%s)." % (side, date)


# -- what to post (Chris, 29 November 2026) -------------------------------------
#
# "In a live debate use context to suggest what should be posted along with a
# quote for X." No paid AI, so the context is what the monitor already knows:
# who is speaking and where the monitor places them on the issue, their last
# vote, how hard the speech is on the issue, and whether any line of it stands
# on its own. The quote is picked for readability only (quotes.quotability and
# the quotes.usable guard against lines that misrepresent the member), never by
# which side the words are on. The suggestion is for staff; nothing in it goes
# into the public text, which stays a plain report of what was said.

QUOTE_FLOOR = 50
QUOTE_ROOM = 190          # what is left of 280 after the name and the link
_ORDER = {"Post now": 3, "Worth posting": 2, "Optional": 1, "Hold": 0}
# Lines about the speech rather than the argument read badly on their own:
# "I want to talk about stigma in the brief time I have today", "I quote the
# story of one of my constituents".
_META = re.compile(r"^(?:as (?:a|an|someone)\b.*?,\s*)?i (?:want|wish|intend|am going|would like|will|shall)"
                   r" to (?:talk|speak|say|turn|raise|focus|make|start|begin|conclude|end)\b|^i quote\b|"
                   r"^i (?:thank|pay tribute|congratulate|welcome)\b|^(?:will|does|would|can|may) (?:the|my|he|she)\b",
                   re.I)


def best_quote(passage, patterns, room=QUOTE_ROOM, floor=QUOTE_FLOOR, side="open"):
    """The line of the passage that best stands alone in a post: one or two
    whole sentences, word for word, that fit X. "" when none does. For an
    opponent, the line making a claim we have an answer to (config/rebuttals.yaml)
    is preferred, so the reply under the post answers what the post quotes."""
    from src import quotes
    sents = quotes.sentences(quotes.strip_openers(passage or ""))
    best = None
    for i in range(len(sents)):
        for j in (i + 1, i + 2):
            if j > len(sents):
                break
            q = " ".join(sents[i:j])
            if not (floor <= len(q) <= room) or not quotes.usable(q) or quotes._DEPENDENT.match(q):
                continue
            if q.count("\u201d") != q.count("\u201c") or q.count('"') % 2:
                continue                    # cut inside someone else's words
            rank = (quotes.quotability(q) + 1.5 * quotes._matches(q, patterns) - abs(len(q) - 140) / 200.0
                    - (3.0 if _META.search(q) else 0.0)
                    + (2.5 if side == "opponent" and any(r["rx"].search(q) for r in rebuttals()) else 0.0), -i)
            if best is None or rank > best[0]:
                best = (rank, q)
    return best[1] if best else ""


def side_of(placement):
    p = (placement or "").strip()
    return "ally" if p in ("++", "+") else "opponent" if p in ("-", "--") else "open"


def suggest(member, score, passage, patterns, quote):
    """Should staff post this clip, and how? -> {verdict, why, rank}."""
    score = score or {}
    hits = mentions(passage, patterns)
    side = side_of(score.get("placement"))
    record = score.get("record") or ""
    placed = " The monitor places them at %s." % score["placement"] if score.get("placement") else ""
    if not member:
        verdict, why = "Hold", "The speaker isn't named yet. Check who it is in the recording before posting."
    elif not quote:
        verdict, why = "Hold", ("No line of this stands on its own without changing its meaning. "
                                "Post the clip with the full passage if at all.")
    elif side == "ally":
        verdict = "Post now" if hits else "Worth posting"
        why = ("One of ours, speaking on the issue." + placed + " Share it in support while the debate is on, "
               "and tag them.")
    elif side == "opponent":
        verdict = "Worth posting" if hits >= 2 else "Optional"
        why = ("Speaking against us on this issue." + placed + " The post casts their words as a claim, "
               "and the replies below answer it with the evidence. Thread one straight after.")
    else:
        verdict = "Worth posting" if hits >= 2 else "Optional"
        why = ("Not yet placed on this issue in the monitor. Read the line first: if it leans our way, "
               "share it with thanks; if not, a plain report.")
    if record and member:
        why += " " + record
    return {"verdict": verdict, "why": why, "rank": _ORDER[verdict] * 100 + min(hits, 99), "side": side}


def post_next(clips):
    """The clip to post next: the best suggestion among those on the site."""
    live = [c for c in clips if c.get("site") and c.get("suggest")]
    if not live:
        return None
    top = max(live, key=lambda c: (c["suggest"]["rank"], c["start"]))
    return top["id"] if top["suggest"]["verdict"] != "Hold" else None


# -- the live page (Chris, 29 November 2026) -----------------------------------
#
# "I'm not sure I want this to live in Slack nor do I want to setup API keys. I
# want a place where I can automatically grab or download the video and share
# from there ... in the debate packs section and have it somehow transcribe and
# score live as the debate is happening." So the state below goes to the staff
# site's Key debate today page (src/debate_packs.py, partner_site/api/live.js):
# who has spoken so far by the live transcript, each with the monitor's score
# on the issue and their last vote, what they said, and every clip ready to
# download with its post text. The person who downloads and posts a clip is
# the approval.

SAID_WORDS = 60

# Every clip in every shape the social platforms take (Chris, 29 November
# 2026: "easy downloads of clipped speeches in raw and all other social media
# formats"). (key, label on the button, where it goes, width, height, crf).
# The raw cut is the speech as broadcast at full quality; the others are
# letterboxed onto their frame for trim-only clips (nothing cut from the
# picture, src/country_clips.vertical_filter), so every one is the same span.
FORMATS = (
    ("raw", "Raw 1080p", "the original, to edit or archive", 1920, 1080, 18),
    ("landscape", "16:9", "X, YouTube, LinkedIn, Facebook", 1920, 1080, 23),
    ("vertical", "9:16", "Reels, TikTok, Shorts, Stories", 1080, 1920, 23),
    ("square", "1:1", "Instagram and Facebook feed", 1080, 1080, 23),
    ("portrait", "4:5", "Instagram feed", 1080, 1350, 23),
)
FORMAT_KEYS = tuple(f[0] for f in FORMATS)


# The house style on every social shape (Chris, 29 November 2026, card: "Full
# house style": captions, name plate and logo burned in). Each frame is filled
# by a centre crop of the 16:9 picture, as the evening reels are; the raw file
# stays as broadcast. (frame, crop width of the 1080-tall source or None for
# the whole picture, caption centre, caption size, chars and words a line,
# plate x and y, logo width.)
HOUSE = {
    "landscape": ((1920, 1080), None, (960, 985), 46, 44, 10, (80, 840), 240),
    "vertical": ((1080, 1920), 608, (540, 1600), 66, 30, 4, (60, 1290), 300),
    "square": ((1080, 1080), 1080, (540, 950), 58, 32, 5, (50, 740), 240),
    "portrait": ((1080, 1350), 864, (540, 1190), 62, 30, 4, (50, 960), 260),
}
LOGO_AT = (60, 70)
PANEL_LANDSCAPE_LOGO_AT = (1620, 120)   # Irish 16:9: top right under the credit, clear of their bug top left
X_VIDEO_MAX_S = 140        # X's longest video for an account without Premium (2m20s)
CUSTOM_MIN_S, CUSTOM_MAX_S = 5.0, 20 * 60.0


# Ireland's picture-plus-panel layout (Chris, 3 December 2026: "Can we do something about the Dail's
# burned on graphics? Ideally by not having them?"). Oireachtas TV has no clean feed: every source
# carries their logo bug (top left), an always-on business strap and, for about ten seconds a
# speech, the member's strap, all in the lower third. So the narrow shapes take only the picture
# above every strap (the top PANEL_ROWS of the 1080-tall source), keep the house crop width, and
# put a house-colour panel below it; the name plate and captions (HOUSE's positions already fall
# in it) and the credit go on the panel side. 16:9 and raw stay as broadcast, which keeps their
# watermark; there our captions move above their strap and the name plate is left out (theirs
# names the speaker).
PANEL_ROWS = 672                    # source rows 0-448 of 720: above the office-holder strap (449)
PANEL_COLOUR = "0x52575C"           # the house's dark grey (src/socialcut.py INK)
PANEL_LANDSCAPE_CAPTION = (960, 610)


def panel_height(key):
    """The picture's height in the frame, panel below it."""
    (w, _h), crop = HOUSE[key][0], HOUSE[key][1]
    return int(round(PANEL_ROWS * w / float(crop or 1920))) // 2 * 2


def _crop_x(anchor, crop):
    """crop's x: `anchor` a share of the width (a fixed centre) or src/speakercrop.py's plan, [(second,
    centre)] a shot, which keeps the speaker in the centre of each shot."""
    from src import speakercrop
    track = anchor if isinstance(anchor, (list, tuple)) else [(0.0, anchor)]
    return speakercrop.x_expr(track, crop)


def panel_filter(key, anchor=0.5):
    """ffmpeg filter for one narrow shape in Ireland's layout, from a 1920x1080 source."""
    (w, h), crop = HOUSE[key][0], HOUSE[key][1]
    crop = crop or 1920
    return ("crop=%d:%d:%s:0,scale=%d:%d:flags=lanczos,pad=%d:%d:0:0:color=%s,setsar=1"
            % (crop, PANEL_ROWS, _crop_x(anchor, crop), w, panel_height(key), w, h, PANEL_COLOUR))


# Ireland's blurred-graphics layout (Chris, 3 December 2026, on the panel: "The top third zoom
# isn't working so may need a rethink? Maybe add a blur to the burned on Dail menu?"). Every shape
# takes the full broadcast frame and is cropped as for Westminster; the places where Oireachtas TV
# burns in its graphics are blurred first, on the 1920x1080 frame, behind a feathered mask: their
# logo bug (top left, with the date), the always-on business strap and the member's strap above
# it (lower third), and the office-holder strap's wider block (right of the lower third). Measured
# on the 1280x720 source (x0, y0, x1, y1): bug (72,48)-(184,164), business (128,559)-(1152,664),
# member (167,517)-(1152,558), office-holder (675,449)-(1152,558); here x1.5, with a margin.
# Our name plate and captions sit over the blurred band, so it is their calm backdrop. The raw
# file stays as broadcast.
IE_GRAPHICS = ((90, 56, 204, 204),           # their logo bug and date
               (174, 758, 1572, 252),        # member strap + business strap, x 116-1164, y 505-673 of 720
               (996, 658, 750, 110))         # the office-holder strap's taller block
# a committee's straps sit lower and wider (measured on Foreign Affairs and Trade of 24 November 2026, 15 December
# 2026): "24 November 26 / Committee Room 2" under the bug; the member's strap over the business and the
# committee's name. A witness's taller block is left: it would blur a member's hands in every other shot.
IE_COMMITTEE_GRAPHICS = ((76, 56, 236, 204), (180, 764, 1566, 274))


def ie_graphics(house_name):
    return IE_COMMITTEE_GRAPHICS if "committee" in (house_name or "").lower() else IE_GRAPHICS


# down to a 48th and back up, then smoothed: their lettering is 40 to 90 px tall at 1080p, and a
# plain box blur left "DÁIL ÉIREANN" readable
GRAPHICS_BLUR = "scale=40:24:flags=area,scale=1920:1080:flags=bicubic,gblur=sigma=12"
GRAPHICS_FEATHER = 10


def graphics_blur(regions=IE_GRAPHICS):
    """ffmpeg filter chain (one input, one output, 1920x1080 yuv420p) blurring `regions`
    [(x, y, w, h)] behind a feathered mask; the rest of the picture untouched."""
    boxes = ",".join("drawbox=x=%d:y=%d:w=%d:h=%d:color=white:t=fill" % r for r in regions)
    return ("split=3[gb_a][gb_b][gb_m];[gb_b]%s[gb_blur];"
            "[gb_m]format=gray,drawbox=x=0:y=0:w=iw:h=ih:color=black:t=fill,%s,gblur=sigma=%d,"
            # drawbox paints video range (16-235): stretched to 0-255, or 8%% of their
            # lettering shows through the blur and 6%% of blur lies over everything else
            "lut=c0='clip((val-16)*255/219\\,0\\,255)'[gb_mask];"
            "[gb_blur][gb_mask]alphamerge[gb_top];[gb_a][gb_top]overlay=format=auto,format=yuv420p"
            % (GRAPHICS_BLUR, boxes, GRAPHICS_FEATHER))


def frame_filter(key, anchor=0.5):
    """ffmpeg filter for one house-style shape, from a 1920x1080 source; `anchor` as _crop_x takes it."""
    (w, h), crop = HOUSE[key][0], HOUSE[key][1]
    if not crop:
        return "scale=%d:%d:flags=lanczos,setsar=1" % (w, h)
    return "crop=%d:1080:%s:0,scale=%d:%d:flags=lanczos,setsar=1" % (crop, _crop_x(anchor, crop), w, h)


def encoder(has_videotoolbox, key):
    """Video encoder arguments: the Mac's hardware encoder when ffmpeg has it
    (several times faster than libx264 on the Mini's CPU), else libx264."""
    rate = "8M" if key == "raw" else "5M"
    if has_videotoolbox:
        return ["-c:v", "h264_videotoolbox", "-b:v", rate, "-maxrate", rate, "-profile:v", "high", "-a53cc", "0"]
    return ["-c:v", "libx264", "-crf", "18" if key == "raw" else "21", "-preset", "veryfast", "-maxrate", rate,
            "-bufsize", "10M"]


def concat_plan(chunks, start, end, slack=1.0):
    """The recorded chunks that cover [start, end]: ([(path, seconds to keep)],
    offset of `start` into the first), or None when any of it is missing.
    `chunks` are [start, end, path], wall-clock seconds."""
    have = sorted((c for c in chunks if c[1] > start - slack and c[0] < end + slack), key=lambda c: c[0])
    if not have or have[0][0] > start + 0.5 or have[-1][1] < end - 0.5:
        return None
    for a, b in zip(have, have[1:]):
        if b[0] - a[1] > 0.5:
            return None                     # a gap: that half minute was never fetched
    return [(c[2], c[1] - c[0]) for c in have], start - have[0][0]


def custom_problem(start, end, first_heard, heard_to):
    """Why a requested custom clip can't be cut, or "" when it can."""
    if not (start and end) or end <= start:
        return "Set a start before the end."
    if end - start < CUSTOM_MIN_S:
        return "A clip needs at least 5 seconds."
    if end - start > CUSTOM_MAX_S:
        return "A clip can be at most 20 minutes."
    if first_heard is None or start < first_heard - 1 or end > (heard_to or 0) + 1:
        return "That part of the sitting hasn't been recorded."
    return ""


# -- our own player (Chris, 29 November 2026: "The current embed isn't working")
#
# Parliament TV's embedded player can't be relied on, so the page plays our own
# low-resolution copy of the sitting: each half minute the Mini records is also
# made into a 360p HLS segment, put in the Blob store, and listed in the page's
# state; /api/live?hls= serves the playlist (src: partner_site/api/live.js), with
# each segment's wall-clock time, so the player can scrub back through the whole
# sitting and Set start / Set end land on real times.

PROXY_HEIGHT = 360


def proxy_name(n):
    return "p-%06d.ts" % n


def proxy_command(ff, chunk, out, offset_s, has_videotoolbox):
    """ffmpeg for one 360p segment of the page's player, timed to follow on
    from the last (`offset_s` from the first segment's start)."""
    enc = (["-c:v", "h264_videotoolbox", "-b:v", "600k", "-a53cc", "0"] if has_videotoolbox else
           ["-c:v", "libx264", "-preset", "veryfast", "-b:v", "600k", "-maxrate", "700k", "-bufsize", "1400k"])
    return ([ff, "-y", "-loglevel", "error", "-i", chunk, "-vf", "scale=-2:%d,format=yuv420p" % PROXY_HEIGHT]
            + enc + ["-g", "50", "-c:a", "aac", "-b:a", "64k", "-ac", "2", "-ar", "48000",
                     "-output_ts_offset", "%.3f" % offset_s, "-muxdelay", "0", "-f", "mpegts", out])


# -- clips from Parliament TV's archive -----------------------------------------
#
# Chris, 29 November 2026: "Make it so people can cut speeches and video from
# parliament tv after we've deleted local copies." Staff paste the Parliament
# TV link at the start (Share, link at the current time: ...?in=01:02:03) and
# give the end; the Mini fetches that span of the recording, byte for byte, and
# cuts it in every format.

_GUID = re.compile(r"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})", re.I)


def parse_in(text):
    """'01:02:03', '1:02:03', '62:03' or '3723' -> seconds; None if not a time."""
    t = (text or "").strip()
    if re.fullmatch(r"\d+", t):
        return int(t)
    m = re.fullmatch(r"(?:(\d{1,2}):)?(\d{1,3}):(\d{2})", t)
    if not m:
        return None
    return int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + int(m.group(3))


def parse_link(link):
    """A parliamentlive.tv link -> (event guid, seconds in or None), or (None, None)."""
    m = _GUID.search(link or "")
    if not m or "parliamentlive.tv" not in (link or "").lower():
        return None, None
    got = re.search(r"[?&]in=([0-9:]+)", link)
    return m.group(1).lower(), parse_in(got.group(1)) if got else None


def archive_problem(guid, start_in, end_in):
    if not guid:
        return "Paste a Parliament TV link (parliamentlive.tv/Event/Index/...)."
    if start_in is None or end_in is None:
        return "Give a start and an end time."
    if end_in <= start_in:
        return "Set a start before the end."
    if end_in - start_in < CUSTOM_MIN_S:
        return "A clip needs at least 5 seconds."
    if end_in - start_in > CUSTOM_MAX_S:
        return "A clip can be at most 20 minutes."
    return ""


def parse_cropdetect(stderr, share=0.6, slack=0.97, least=0.5):
    """ffmpeg cropdetect's report -> "crop=w:h:x:y" when the picture has black borders burned in
    (the same crop in at least `share` of the frames, smaller than the frame by more than 3%), else "".
    A dark scene can read as a small crop now and then; a crop under half the frame is never taken."""
    size = re.search(r"Video: .*?(\d{3,5})x(\d{3,5})", stderr or "")
    crops = re.findall(r"crop=(\d+):(\d+):(\d+):(\d+)", stderr or "")
    if not size or not crops:
        return ""
    W, H = int(size.group(1)), int(size.group(2))
    best = max(set(crops), key=crops.count)
    w, h, x, y = (int(v) for v in best)
    if crops.count(best) < share * len(crops) or w < least * W or h < least * H:
        return ""
    if w > slack * W and h > slack * H:
        return ""
    return "crop=%d:%d:%d:%d" % (w // 2 * 2, h // 2 * 2, x // 2 * 2, y // 2 * 2)


def borders(ff, path, offset=0.0, seconds=20.0, run=None):
    """Black borders burned into a source (letterboxed or pillarboxed footage) -> an ffmpeg crop
    filter that removes them, or "". Applied to every source before the house shapes, so a
    letterboxed broadcast fills the frame like any other (Chris, 4 December 2026)."""
    run = run or subprocess.run
    try:
        out = run([ff, "-hide_banner", "-ss", "%.2f" % max(0.0, offset), "-i", path, "-t", "%.1f" % seconds,
                   "-vf", "fps=2,cropdetect=24:2:0", "-an", "-f", "null", "-"],
                  capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=300).stderr
    except Exception:                                       # noqa: BLE001 - no crop rather than no clip
        return ""
    return parse_cropdetect(out)


def letterbox(width, height):
    """ffmpeg filter: the whole 16:9 picture on a width x height frame, centred on black."""
    return ("scale=%d:%d:force_original_aspect_ratio=decrease:flags=lanczos,"
            "pad=%d:%d:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p" % (width, height, width, height))


def site_path(day, sitting, cid, key):
    """Where a clip's file lives in the site's Blob store (partner_site/api/live.js FILE)."""
    return "live/%s/%s/%s%s" % (day, sitting, cid, ".srt" if key == "srt" else "-%s.mp4" % key)


def iso(epoch):
    return datetime.datetime.fromtimestamp(epoch, tz=datetime.timezone.utc).isoformat().replace("+00:00", "Z")


def mentions(text, patterns):
    return sum(len(p.findall(text or "")) for p in patterns)


def site_state(meta, words, turn_list, patterns, scores, clips, status, now):
    """The page's view of one sitting. `scores` maps a member id to
    {placement, record}; `clips` are the cut clips (with their site paths)."""
    speakers = []
    for t in turn_list:
        m = t.get("member")
        body = words[t["start_i"]:t["end_i"]]
        if not body or (m is None and len(body) < 25):
            continue                           # the Chair's own words between calls
        text = text_of(body, 0, len(body))
        sc = scores.get((m or {}).get("id")) or {}
        speakers.append({
            "name": (m or {}).get("name") or "Not yet named",
            "party": (m or {}).get("party") or "", "seat": (m or {}).get("seat") or "",
            "at": iso(body[0][1]), "until": iso(body[-1][2]), "speaking": not t.get("closed"),
            "placement": sc.get("placement") or "", "record": sc.get("record") or "",
            "mentions": mentions(text, patterns),
            "said": " ".join(text.split()[-SAID_WORDS:]),
        })
    out_clips = []
    for c in sorted(clips, key=lambda c: -c["start"]):
        if not c.get("site"):
            continue
        out_clips.append({"id": c["id"], "kind": c.get("kind") or "short",
                          "side": (c.get("suggest") or {}).get("side") or "",
                          "counters": c.get("counters") or [],
                          "x_video_ok": bool(c.get("seconds")) and c["seconds"] <= X_VIDEO_MAX_S,
                          "name": (c.get("member") or {}).get("name") or "Not yet named",
                          "party": (c.get("member") or {}).get("party") or "",
                          "at": iso(c["start"]), "seconds": c.get("seconds"),
                          "passage": c["passage"], "link": c.get("link") or "",
                          "x_text": c.get("x_text") or "", "post_text": c.get("post_text") or "",
                          "quote": c.get("quote") or "", "suggest": c.get("suggest") or None,
                          "files": c["site"]})
    return {"sitting": meta["sitting"], "title": meta.get("title") or "", "house": meta.get("house") or "",
            "venue": meta.get("venue") or "", "event": meta.get("event") or "", "area": meta.get("area"),
            "stream": meta.get("stream") or "", "status": status, "updated": now.isoformat().replace("+00:00", "Z"),
            "heard_to": iso(words[-1][2]) if words else None,
            "speakers": speakers[::-1], "clips": out_clips, "next": post_next(clips),
            "event_start": meta.get("event_start"), "first_heard": iso(words[0][1]) if words else None,
            "proxy": [[iso(a), round(b - a, 3), name] for a, b, name in (meta.get("proxy") or [])],
            "formats": [{"key": k, "label": l, "for": f} for k, l, f, _w, _h, _q in FORMATS],
            "opener": meta.get("opener") or "",
            # where the page's "Open on ..." link goes: Oireachtas TV's own
            # page for Irish sittings (an Irish event is no parliamentlive guid)
            "parliament": meta.get("parliament") or "uk", "watch_link": meta.get("watch_link") or ""}


# -- state ---------------------------------------------------------------------------

def load_state(path):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    return {"chunks": [], "clips": {}}


def save_state(path, state):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=1, sort_keys=True)
    os.replace(tmp, path)


# -- the clips catalogue (17 December 2026) ----------------------------------------
#
# Chris's Asana task, 17 December 2026: every clip James Bot or the page cuts gets a permanent link and is listed
# on the Monitor, never only on debate-packs/today.html, which rolls over at midnight. The Mini keeps
# live/clips.json in the site's Blob store: one entry per clip, newest first, read by the Clips page
# (debate-packs/clips.html, /api/live?clips=1). The Blob purge (tools/live_publish.mjs) deletes a day's player
# segments and its other shapes after site_days, but keeps the shapes below and the day's page files for good,
# so the catalogue's links never break: a 45-second clip's 4:5, 16:9 and captions are about 60 MB.

KEEP_SHAPES = ("portrait", "landscape", "srt")


def catalogue_entry(day, sitting, clip, title="", house="", venue=""):
    """One clip -> its catalogue entry, or None when nothing of it is on the site."""
    site = clip.get("site") or clip.get("files_site") or {}
    if isinstance(clip.get("files"), dict) and all(str(v).startswith("live/") for v in clip["files"].values()):
        site = site or clip["files"]                       # a page view's clip: its files are site paths
    if not site:
        return None
    who = clip.get("member") or clip.get("speaker") or {}
    if isinstance(who, str):
        who = {"name": who}
    start = clip.get("start")
    at = iso(start) if isinstance(start, (int, float)) else (clip.get("at") or "")
    return {"id": clip["id"], "date": day, "sitting": sitting, "title": title or "", "house": house or "",
            "venue": venue or "", "name": who.get("name") or clip.get("name") or "", "party": who.get("party") or clip.get("party") or "",
            "at": at, "seconds": clip.get("seconds"), "quote": clip.get("quote") or "",
            "passage": " ".join((clip.get("passage") or "").split()[:80]), "link": clip.get("link") or "",
            "files": {k: v for k, v in site.items() if k in KEEP_SHAPES},
            "page": "/debate-packs/clips.html?date=%s#%s" % (day, clip["id"])}


def catalogue_add(entries, entry):
    """The catalogue with `entry` in (replacing its old self), newest first."""
    if not entry:
        return entries
    out = [e for e in entries if e.get("id") != entry["id"]] + [entry]
    return sorted(out, key=lambda e: (e.get("date") or "", e.get("at") or ""), reverse=True)


def clip_page(base, day, cid=None):
    """The clip's permanent address on the staff site: the Clips page at its day."""
    return "%s/debate-packs/clips.html?date=%s%s" % ((base or "").rstrip("/"), day, "#" + cid if cid else "")
