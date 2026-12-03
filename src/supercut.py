"""Supercuts of a debate on our issues, for James Bot clip requests.

Chris, 3 December 2026 (through the project's assistant): "Also make it so it
can do supercuts of debates on our issues". Rules only, no model:

* asked for with "supercut", "montage", "highlights", "round-up" or
  "compilation", by link or by naming the debate and the day;
* one passage per speaker, the best on our issues by the taxonomy's terms (the
  live watcher's own count, src/livewatch.mentions), each a whole sentence or
  more of about 15 to 30 seconds, in debate order, about 90 seconds in all
  (up to 3 minutes, or as asked);
* both sides by default where both spoke (the 5CA placement where the monitor
  has one, else the party), because the footage terms ask for it: Parliament's
  for fair and accurate excerpts, nothing out of context; the Oireachtas PSI
  licence for political balance. One side only when asked ("our side",
  "opponents"), and the reply says so.

The cutting itself is tools/live_clip.py `supercut_request`; this module picks.
"""

import re

from src import livewatch as lw

_ASK = re.compile(r"\b(super\s*-?\s*cut|montage|highlights?|round\s*-?\s*up|compilation|mash\s*-?\s*up|best bits)\b",
                  re.I)
_OURS = re.compile(r"\b(our side|our allies|allies|supporters|our (mps|members|speakers|friends)|just ours|"
                   r"only ours|pro-?life side|on our side)\b", re.I)
_THEIRS = re.compile(r"\b(opponents?|their side|the other side|against us|only theirs|just theirs)\b", re.I)
_LENGTH = re.compile(r"\b(\d{1,3})\s*(s|secs?|seconds?|m|mins?|minutes?)\b", re.I)

TARGET_S = 90.0                 # in all, unless asked
MAX_S = 180.0
MIN_S = 30.0
PASSAGE_MIN_S = 15.0            # each speaker's passage: whole sentences, about this long ...
PASSAGE_MAX_S = 30.0            # ... and no longer
PASSAGE_HARD_MAX_S = 40.0       # one long sentence may run on to this, never cut mid-sentence
MIN_WORDS = 40                  # a contribution shorter than this is an intervention, not a speech
EACH_S = 22.0                   # what a passage is reckoned at when choosing how many


def is_supercut(text):
    return bool(_ASK.search(text or ""))


def side_wanted(text):
    """'ally', 'opponent' or 'both' (the default)."""
    text = text or ""
    if _OURS.search(text) and not _THEIRS.search(text):
        return "ally"
    if _THEIRS.search(text) and not _OURS.search(text):
        return "opponent"
    return "both"


def target_seconds(text):
    """The length asked for ("2 minutes", "60 seconds"), else TARGET_S, kept within MIN_S..MAX_S."""
    for m in _LENGTH.finditer(text or ""):
        n, unit = int(m.group(1)), m.group(2).lower()
        secs = n * 60 if unit.startswith("m") else n
        if 10 <= secs <= 3600:
            return float(min(MAX_S, max(MIN_S, secs)))
    return TARGET_S


def group_of(speech):
    """What balance is kept across: the 5CA side where placed, else the party."""
    side = speech.get("side") or "open"
    return side if side in ("ally", "opponent") else "party:" + (speech.get("party") or "?")


def choose_speeches(speeches, patterns, target=TARGET_S, side="both"):
    """The speeches to take a passage from, in debate order.

    `speeches`: [{member_id, name, party, side, text, start, ...}] in debate
    order, one per contribution. A member's contributions are joined (one
    passage per speaker, from their best contribution). Chairs and short
    interventions are left out, and so is anyone who said nothing on our
    issues when others did. Picks round-robin across sides (or parties) by
    the issue terms each said, so a both-sides supercut is balanced; a
    one-sided one keeps only that side."""
    best = {}
    for i, s in enumerate(speeches):
        if s.get("chair") or len((s.get("text") or "").split()) < MIN_WORDS or not s.get("member_id"):
            continue
        hits = lw.mentions(s["text"], patterns)
        key = str(s["member_id"])
        if key not in best or (hits, len(s["text"])) > (best[key][0], len(best[key][2]["text"])):
            best[key] = (hits, i, s)
    pool = list(best.values())
    if any(h for h, _i, _s in pool):
        pool = [p for p in pool if p[0]]
    if side in ("ally", "opponent"):
        pool = [p for p in pool if (p[2].get("side") or "open") == side]
    want = max(1, int(round(target / EACH_S)))
    groups = {}
    for p in sorted(pool, key=lambda p: (-p[0], p[1])):
        groups.setdefault(group_of(p[2]), []).append(p)
    order = sorted(groups, key=lambda g: (-groups[g][0][0], groups[g][0][1]))
    picked = []
    while len(picked) < want and any(groups[g] for g in order):
        for g in order:
            if groups[g] and len(picked) < want:
                picked.append(groups[g].pop(0))
    return [s for _h, _i, s in sorted(picked, key=lambda p: p[1])]


def sentences(words):
    """[(first index, last index)] of the sentences in heard words [(word, start, end)]."""
    out, a = [], 0
    for i, (w, _x, _y) in enumerate(words):
        if re.search(r"[.?!]['\"’”)]*$", w):
            out.append((a, i))
            a = i + 1
    if a < len(words):
        out.append((a, len(words) - 1))
    return out


def passage(words, patterns, lo=PASSAGE_MIN_S, hi=PASSAGE_MAX_S):
    """(start, end) seconds of the best run of whole sentences in `words` (one
    speech, heard): between `lo` and `hi` seconds where it can be (one long
    sentence may run to PASSAGE_HARD_MAX_S), with the most issue terms, then
    the earliest. None when there are no words."""
    if not words:
        return None
    sents = sentences(words)
    best = None
    for i in range(len(sents)):
        for j in range(i, len(sents)):
            a, b = words[sents[i][0]][1], words[sents[j][1]][2]
            dur = b - a
            if dur > hi and j > i:
                break
            if dur > PASSAGE_HARD_MAX_S:
                break
            text = " ".join(w for w, _x, _y in words[sents[i][0]:sents[j][1] + 1])
            fits = dur >= lo or (i == 0 and j == len(sents) - 1)
            key = (fits, lw.mentions(text, patterns), -abs(dur - (lo + hi) / 2), -i)
            if best is None or key > best[0]:
                best = (key, a, b)
    if best is None:                                        # every sentence alone is over the hard limit
        a = words[sents[0][0]][1]
        return a, min(words[sents[0][1]][2], a + PASSAGE_HARD_MAX_S)
    return best[1], best[2]


def label(speech):
    side = speech.get("side") or "open"
    tag = {"ally": "on our side", "opponent": "against us"}.get(side, "not placed")
    party = speech.get("party") or ""
    return "%s%s, %s" % (speech.get("name") or "?", " (%s)" % party if party else "", tag)


def answer(title, venue, day, parts, seconds, shapes, side, link, clean=False, credit="", note=""):
    """The thread's answer for a supercut: what it is, who is in it and when, and the source."""
    from src import clip_describe as cd
    names = ", ".join(cd.SHAPE_NAMES[k] for k in shapes or [cd.DEFAULT_SHAPE])
    style = "clean: no logo, names or captions" if clean else "with names, captions and our logo"
    lines = ["Your supercut is ready: %s (%s, %s) (%s, %s, %s)." % (title, venue, day, cd.length(seconds), names,
                                                                     style)]
    if side == "ally":
        lines.append("Our side only, as asked: it is not a balanced picture of the debate.")
    elif side == "opponent":
        lines.append("Opponents only, as asked: it is not a balanced picture of the debate.")
    lines.append("In debate order, each a whole sentence or more, never spliced:")
    at = 0.0
    for p in parts:
        lines.append("%d. %s: %s in the supercut, said at %s%s" % (
            parts.index(p) + 1, label(p), cd.length(at), p.get("source_at") or "",
            (" " + p["source_link"]) if p.get("source_link") else ""))
        at += p.get("seconds") or 0
    if note:
        lines.append("(%s)" % note)
    if link:
        lines.append("Source: " + link)
    if credit:
        lines.append(credit)
    return "\n".join(lines)
