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
the source link and credit present, no em dashes.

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
    m = _WORD.findall((word or "").lower().replace("’", "'"))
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
          "baroness", "minister", "shadow")


def _member_keys(members):
    """[(tokens, member, kind)]: each member by name and, for MPs, by seat."""
    out = []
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


def clip_id(event, start, passage):
    """Stable across listens: the same passage of the same turn is one clip."""
    h = hashlib.sha1(("%s|%d|%s" % (event, int(start // 30), norm(passage)[:80])).encode()).hexdigest()
    return h[:10]


# -- the post ---------------------------------------------------------------------

FORBIDDEN = re.compile(r"\b(donat\w*|fundrais\w*|chip in|give now|support us financially|"
                       r"gift aid)\b|£\s*\d", re.I)


def post_text(member, house, debate, passage, link, credit=UK_CREDIT, limit=230):
    """The draft post: who, where, the words as spoken, the source. A factual
    report of proceedings and nothing else (the footage terms, cl. 1.1)."""
    who = (member or {}).get("name") or "A member"
    bits = [x for x in ((member or {}).get("party"), (member or {}).get("seat")) if x]
    who = "%s (%s)" % (who, ", ".join(bits)) if bits else who
    where = {"Lords": "the House of Lords"}.get(house, "the House of Commons")
    quote = " ".join((passage or "").split())
    if len(quote) > limit:
        cut = quote[:limit].rsplit(" ", 1)[0].rstrip(",;:")
        quote = cut + "..."
    lines = ["%s in %s today, %s:" % (who, where, debate) if debate else "%s in %s today:" % (who, where),
             "", "“%s”" % quote, "", "Watch the debate: %s" % link, credit]
    return "\n".join(lines).replace("—", ",").replace("–", "-")


X_LIMIT = 280
URL_WEIGHT = 23          # X counts every link as 23 characters


def weighted_length(text):
    n = 0
    for part in re.split(r"(https?://\S+)", text or ""):
        n += URL_WEIGHT if part.startswith(("http://", "https://")) else len(part)
    return n


def x_text(who, passage, link, credit="Footage: UK Parliament", tag=""):
    """The text for X, fitted to 280: who, the words as spoken (shortened on a
    word), the link to the moment in the recording, the credit."""
    head = "%s in Parliament today:" % who if who else "In Parliament today:"
    tail = "\n\n%s\n%s%s" % (link, credit, " " + tag if tag else "")
    quote = " ".join((passage or "").split())
    room = X_LIMIT - weighted_length(head + "\n\n\u201c\u201d" + tail)
    if len(quote) > room:
        quote = quote[:max(0, room - 3)].rsplit(" ", 1)[0].rstrip(",;:") + "..."
    return "%s\n\n\u201c%s\u201d%s" % (head, quote, tail)


def who_of(member):
    if not member:
        return ""
    bits = [x for x in (member.get("party"), member.get("seat")) if x]
    return "%s (%s)" % (member["name"], ", ".join(bits)) if bits else member.get("name") or ""


def post_problems(text, link):
    """[] when the draft is fit to go to review, else what is wrong with it."""
    out = []
    if FORBIDDEN.search(text or ""):
        out.append("asks for money: the footage may not be used for financial gain (cl. 1.2)")
    if link and link not in (text or ""):
        out.append("no link to the source")
    if "parliamentlive.tv" not in (text or "") and "Parliament" not in (text or ""):
        out.append("no credit to Parliament")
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
QUOTE_ROOM = 190          # what is left of 280 after the name, link and credit
_ORDER = {"Post now": 3, "Worth posting": 2, "Optional": 1, "Hold": 0}


def best_quote(passage, patterns, room=QUOTE_ROOM, floor=QUOTE_FLOOR):
    """The line of the passage that best stands alone in a post: one or two
    whole sentences, word for word, that fit X. "" when none does."""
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
            rank = (quotes.quotability(q) + 1.5 * quotes._matches(q, patterns) - abs(len(q) - 140) / 200.0, -i)
            if best is None or rank > best[0]:
                best = (rank, q)
    return best[1] if best else ""


def hashtag(title):
    """#AssistedDying from a short debate title; "" for anything longer."""
    words = re.findall(r"[A-Za-z0-9]+", title or "")
    if not words or len(words) > 3 or not re.match(r"[A-Za-z]", words[0]):
        return ""
    return "#" + "".join(w[:1].upper() + w[1:] for w in words)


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
        why = ("Speaking against us on this issue." + placed + " Post it only as a plain report of what "
               "they said, so supporters can see it and write to them. No comment on them in the post.")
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
            "at": iso(body[0][1]), "speaking": not t.get("closed"),
            "placement": sc.get("placement") or "", "record": sc.get("record") or "",
            "mentions": mentions(text, patterns),
            "said": " ".join(text.split()[-SAID_WORDS:]),
        })
    out_clips = []
    for c in sorted(clips, key=lambda c: -c["start"]):
        if not c.get("site"):
            continue
        out_clips.append({"id": c["id"], "name": (c.get("member") or {}).get("name") or "Not yet named",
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
            "formats": [{"key": k, "label": l, "for": f} for k, l, f, _w, _h, _q in FORMATS],
            "terms": "Footage: UK Parliament. A fair and accurate report only: no fundraising, "
                     "no edits beyond trimming, link to the source."}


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
