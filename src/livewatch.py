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
  5. REVIEW. The clip, the member's last vote on the area and a draft post go
     to Slack. A tick from an approver marks it ready to post; a cross drops
     it. Nothing is posted without a person's tick.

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
# the clip in Slack is about SETTLE_S + CHUNK_S + LAG_S + the cut (~30 s),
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
    """One line on the member's last scored vote on the area, for the reviewer."""
    if not last_vote:
        return "No scored vote on this issue in the monitor."
    date, ref, stance = last_vote
    side = "with us" if (stance or 0) > 0 else "against us" if (stance or 0) < 0 else "neither way"
    return "Last vote on this issue: %s (%s, %s)." % (side, date, ref)


def review_text(clip, member, record, post, problems, edits):
    who = (member or {}).get("name") or "UNNAMED (the Chair's call was not heard)"
    lines = ["*Live clip ready for review:* %s, %.0fs" % (who, clip["end"] - clip["start"]),
             record, "",
             "React :white_check_mark: to approve it for posting, or :x: to drop it.",
             ("Edits: trim only (one continuous span, whole picture, captions as .srt)."
              if edits == "trim-only" else "Edits: house style (crop, captions, name plate)."), "",
             "*Draft post*", "```", post, "```"]
    if not member:
        lines += ["", "Reply in this thread `name: <member>` before approving, or the post goes out without a name."]
    if problems:
        lines += ["", "*Fix before approving:* " + "; ".join(problems)]
    return "\n".join(lines)


def decision(reactions, approvers):
    """'approved', 'dropped' or None from a Slack reactions.get message. A cross
    from any approver beats a tick: one person's doubt is enough to stop it."""
    by = {}
    for r in reactions or []:
        by[r.get("name")] = set(r.get("users") or [])
    allowed = set(approvers or [])
    if by.get("x", set()) & allowed:
        return "dropped"
    for tick in ("white_check_mark", "heavy_check_mark", "ballot_box_with_check"):
        if by.get(tick, set()) & allowed:
            return "approved"
    return None


_NAME_REPLY = re.compile(r"^\s*name\s*:\s*(.+?)\s*$", re.I | re.M)


def named_in_replies(messages, approvers):
    """The member name an approver gave with `name: X` in the thread, latest wins."""
    got = None
    for m in messages or []:
        if m.get("user") in set(approvers or []):
            hit = _NAME_REPLY.search(m.get("text") or "")
            if hit:
                got = hit.group(1)
    return got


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
