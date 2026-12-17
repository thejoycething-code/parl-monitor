"""Who speaks in a clip cut by its times, and their key line (16 December 2026).

A tag with a link and times ("Live demo here: @James Bot <link> 1:55:02 to 1:56:07") came back as "Your clip is ready:
Live", over a line that wasn't the answer. A name is now taken from a message only when it is a member's or a
witness's (src/slack_clips.py `speaker_named`, `witness_named` here). With none, or for the quote, the words heard in
the clip are found in the committee's published transcript, which names each speaker: whoever speaks most of the clip is
its speaker, and only their own sentences are quoted. An answer to a question is quoted by its yes or no where it
gives one. Pure: fetching the transcript is tools/live_clip.py `session_transcripts`.
"""

from __future__ import annotations

import difflib
import re

from src import clip_describe as cd
from src import committee_clips as comm

ANCHOR_WORDS = 6               # this many words in a row place the clip in the transcript ...
LEAST_HEARD = 0.5              # ... where at least this share of what was heard must be
WHOLE_SENTENCE = 0.7           # a sentence is in the clip when this share of its words was heard
ALONE = 0.9                    # one speaker for this share of the clip: their name plate fits all of it
TITLES = {"sir", "dame", "dr", "mr", "mrs", "ms", "miss", "rt", "hon", "the", "mp", "kc", "professor", "prof"}
YES_NO = re.compile(r"^(?:(?:but|well|so|and|oh|firstly|first),?\s+)*(?:yes|no)\s*[,.;:!]", re.I)


def _tokens(text):
    return re.findall(r"[a-z0-9]+", cd.fold(text).replace("'", ""))


def heard_turns(passage, got):
    """The transcript's turns (`got`: committee_clips.transcript) heard in the clip's `passage`, in order ->
    [{"who", "k" (the turn), "words" (how many were heard), "sentences" (its whole sentences in the clip)}], or []."""
    from src import quotes
    heard = _tokens(passage)
    said = []                                               # (word, turn, sentence)
    sents = []
    for k, (_who, text, _n) in enumerate(got.get("said") or []):
        sents.append(quotes.sentences(text))
        for s, sentence in enumerate(sents[-1]):
            said += [(w, k, s) for w in _tokens(sentence)]
    if len(heard) < ANCHOR_WORDS or not said:
        return []
    words = [w for w, _k, _s in said]
    at = difflib.SequenceMatcher(None, heard, words, autojunk=False).find_longest_match(0, len(heard), 0, len(words))
    if at.size < ANCHOR_WORDS:
        return []
    room = 20 + len(heard) // 4                             # the transcript tidies what was said
    lo = max(0, at.b - at.a - room)
    hi = min(len(words), at.b + len(heard) - at.a + room)
    hits = [lo + b + i for _a, b, n in difflib.SequenceMatcher(None, heard, words[lo:hi], autojunk=False)
            .get_matching_blocks() for i in range(n)]
    if len(hits) < LEAST_HEARD * len(heard):
        return []
    count, per = {}, {}
    for i in hits:
        _w, k, s = said[i]
        count[k] = count.get(k, 0) + 1
        per[(k, s)] = per.get((k, s), 0) + 1
    return [{"who": got["said"][k][0], "k": k, "words": count[k],
             "sentences": [x for s, x in enumerate(sents[k]) if per.get((k, s), 0) >= WHOLE_SENTENCE * len(_tokens(x)) > 0]}
            for k in sorted(count)]


def _label(who, got):
    """A transcript label as a name: the Chair's own, without "(Chair)"."""
    who = (got.get("chair") or "") if re.match(r"(the )?chair(man|woman)?$", who, re.I) else who
    return re.sub(r"\s*\(.*?\)", "", who).strip()


def _bare(name):
    return [w for w in _tokens(name) if w not in TITLES]


def speaker(passage, got, named=""):
    """The clip's speaker by the transcript -> {"name", "alone", "answering", "sentences"}, or None.

    The one heard most; with `named` (the member or witness the message names), them, when they are heard."""
    turns = heard_turns(passage, got)
    by = {}
    for t in turns:
        name = _label(t["who"], got)
        if name:
            by.setdefault(name, []).append(t)
    if not by:
        return None
    heard = {n: sum(t["words"] for t in ts) for n, ts in by.items()}
    name = max(heard, key=heard.get)
    if named:
        name = next((n for n in by if _bare(n) == _bare(named) or comm.is_member(n, {"name": named})), None)
        if not name:
            return None
    mine = by[name]
    present = cd.fold(got.get("present") or "")
    k = mine[0]["k"]
    asked = k > 0 and "?" in got["said"][k - 1][1] and cd.fold(name) not in present
    return {"name": name, "alone": heard[name] >= ALONE * sum(heard.values()), "answering": asked,
            "sentences": [s for t in mine for s in t["sentences"]]}


def witness_named(words, got):
    """The speaker in the transcript a message's capitalised words name, by full name, or by a surname only one has."""
    have = " %s " % " ".join(_tokens(words))
    names = {_label(who, got) for who, _t, _n in got.get("said") or []} - {""}
    full = [n for n in names if len(_bare(n)) > 1 and " %s " % " ".join(_bare(n)) in have]
    if not full:
        full = [n for n in names if _bare(n) and len(_bare(n)[-1]) > 3 and " %s " % _bare(n)[-1] in have]
    return full[0] if len(full) == 1 else ""


def as_member(name, people):
    """The one member in the store a transcript's label is, or just the name (a witness). A surname alone is not
    enough: a witness may share a peer's."""
    hits = [p for p in people or [] if comm.is_member(name, p)]
    if len(hits) == 1:
        return hits[0]
    return {"id": None, "name": name, "party": "", "seat": ""}


def key_line(who, patterns=(), side="open", room=None):
    """The line to quote from `speaker`'s sentences: an answer's yes or no, else the one that best stands alone."""
    from src import livewatch as lw
    room = room or lw.QUOTE_ROOM
    said = who.get("sentences") or []
    if who.get("answering"):
        for i, s in enumerate(said):
            if YES_NO.match(s):
                line = s if len(s.split()) > 3 or i + 1 == len(said) else "%s %s" % (s, said[i + 1])
                if len(line) <= room:
                    return line
                cut = line[:room - 3].rsplit(" ", 1)[0]     # x_text's way: shortened on a word, and shown to be
                return cut.rstrip(",;:") + "..."
    return lw.best_quote(" ".join(said), list(patterns), side=side)
