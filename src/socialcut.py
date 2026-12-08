"""The social cut: a short vertical video of MPs speaking, built from a debate pack.

What this encodes (learnt on the surrogacy debate, 7-8 September 2026):

* the sequence is a file the campaigner writes (`sequence.md` in the pack): who, in
  what order, which spoken words; the tool never chooses the order or the passage;
* footage is pulled fresh from the parliamentlive.tv archive at 1080p, one short
  window per excerpt, and each window is transcribed and the passage found by its
  words, because the archive's clock is not the live stream's;
* cuts are word-exact: hard in on the first word, a short tail after the last;
* the vertical is a full-height 9:16 crop placed per speaker (the picture, not a
  blurred letterbox), so each speaker fills the frame;
* captions are the SPOKEN words, one or two lines, centred on one fixed point so the
  text never moves between cards; Hansard wording belongs in the article, not on the
  picture, because a caption that differs from the audio reads as a misquote;
* the name plate is CitizenGO principal blue over a Dark Gray strip, shown for the first
  five seconds of each excerpt; the white logo sits top-left; no intro or end card
  (Christopher, 7 Oct 2026: parliament videos carry no CitizenGO intro or outro);
* captions are clean white Roboto with a thin black outline (no box, no shadow), at most
  four words a line on the vertical (Christopher, 7 Oct 2026; word counts from the
  Multimedia handbook's Subtitling Style Guide: 3-4 vertical, 8-10 horizontal);
* a contact sheet (one frame per speaker) is written so the crop can be checked by eye.

Pure functions here are tested; the pipeline (`build`) needs yt-dlp, ffmpeg and
faster-whisper and is exercised by hand.
"""

import datetime
import json
import math
import os
import re
import shutil
import subprocess

from src import alignclip, avsync

# CitizenGO brand tokens, Brand Guidelines (Updated Q3 2026): Brand Blue, Dark Gray, Light Gray.
BLUE = "#4285F4"
INK = "#52575C"                  # Dark Gray; was #202124 before 7 Oct 2026
# Clip brands (config/clip-sources.yaml `brand`). CitizenGO: our logo top left, the blue and grey name
# plate. HazteOir (Chris, 4 December 2026: "For Spanish clips we likely want to default to the HazteOir
# branding"), as its own videos run: no mark on the picture, the name plate in its orange over the grey,
# and a closing card, its white mark on orange (docs/logos/README.md).
BRANDS = {
    "citizengo": {"logo": os.path.join("docs", "logos", "citizengo-white.png"), "plate": (BLUE, INK),
                  "end_card": None, "label": "our logo"},
    "hazteoir": {"logo": None, "plate": ("#ED8D22", INK),
                 "end_card": {"logo": os.path.join("docs", "logos", "hazteoir-white.png"), "colour": "#ED8D22",
                              "seconds": 2.0, "width": 0.7},
                 "label": "HazteOir's style: its orange name plate and end card"},
}
MUTED = "#C4C4C4"                # Light Gray
FONTS_DIR = os.path.join("docs", "fonts")
# Roboto is the brand face. Put Roboto-*.ttf in docs/fonts/ to use it; until then libass
# falls back to Helvetica Neue from the system fonts copied in at render time.
FONT = "Roboto" if os.path.exists(os.path.join(FONTS_DIR, "Roboto-Bold.ttf")) else "Helvetica Neue"
SYSTEM_FONTS = ("/System/Library/Fonts/HelveticaNeue.ttc", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
                "/System/Library/Fonts/Supplemental/Arial.ttf")
FRAME_W, FRAME_H = 1080, 1920
CROP_W, CROP_H = 608, 1080       # 9:16 of a 1080-tall frame (even width for yuv420p)
CAPTION_POS = (540, 1600)        # every caption card is centred here
CAPTION_SIZE = 66
CAPTION_MAX_CHARS = 30
CAPTION_MAX_LINES = 2
CAPTION_MAX_WORDS = 4           # words per line on the vertical (brand: 3-4)
PLATE_SECONDS = 5.2
PLATE_Y = 1290
LOGO_W = 300
LOGO = os.path.join("docs", "logos", "citizengo-white.png")
CROP_ANCHORS = {"left": 0.40, "centre": 0.50, "center": 0.50, "right": 0.60}
TAIL = 0.55


def ass_colour(hex_rgb, alpha=0):
    """'#RRGGBB' -> ASS style colour '&HAABBGGRR&'."""
    h = hex_rgb.lstrip("#")
    return "&H%02X%s%s%s&" % (alpha, h[4:6], h[2:4], h[0:2])


def override_colour(hex_rgb):
    """'#RRGGBB' -> the '&HBBGGRR&' form used by \\1c overrides."""
    h = hex_rgb.lstrip("#")
    return "&H%s%s%s&" % (h[4:6], h[2:4], h[0:2])


# ---------------------------------------------------------------- the sequence file

def parse_sequence(text):
    """`sequence.md`:

        ## Shivani Raja MP
        party: Conservative · Leicester East
        crop: centre            (left | centre | right | a pixel x in the 1920 frame; default centre)
        > A child cannot consent to a surrogacy arrangement. They cannot understand
        > the promises adults have made.

    The blockquote is the passage as SPOKEN (Hansard wording is fine to start with;
    the report shows what was heard so it can be corrected). Order in the file is
    the order in the cut.
    """
    entries = []
    cur = None
    for raw in (text or "").splitlines():
        line = raw.rstrip()
        if line.startswith("## "):
            cur = {"name": line[3:].strip(), "party": "", "crop": "centre", "passage": ""}
            entries.append(cur)
        elif cur is None or not line.strip() or line.startswith("#"):
            continue
        elif line.startswith(">"):
            cur["passage"] = (cur["passage"] + " " + line.lstrip("> ").strip()).strip()
        else:
            m = re.match(r"^(party|crop)\s*:\s*(.+)$", line.strip(), re.I)
            if m:
                cur[m.group(1).lower()] = m.group(2).strip()
    return [e for e in entries if e["passage"]]


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def copy_fonts(fontsdir):
    """Brand Roboto from docs/fonts when present, then the system fallbacks, into the libass fonts dir."""
    os.makedirs(fontsdir, exist_ok=True)
    extra = [os.path.join(FONTS_DIR, f) for f in sorted(os.listdir(FONTS_DIR))] if os.path.isdir(FONTS_DIR) else []
    for f in extra + list(SYSTEM_FONTS):
        if os.path.exists(f) and not os.path.exists(os.path.join(fontsdir, os.path.basename(f))):
            shutil.copy(f, fontsdir)


# ---------------------------------------------------------------- captions

_SENTENCE_END = re.compile(r"(?<=[.!?;])\s+")


def _wrap(words, max_chars, max_words=None):
    lines, cur = [], ""
    for w in words:
        if cur and (len(cur) + 1 + len(w) > max_chars or (max_words and cur.count(" ") + 1 >= max_words)):
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        lines.append(cur)
    return lines


def _balanced(words, n_lines, max_chars, max_words=None):
    """Split words into n_lines lines of roughly equal length."""
    if n_lines <= 1:
        return [" ".join(words)]
    total = sum(len(w) + 1 for w in words)
    target = total / float(n_lines)
    lines, cur, used = [], [], 0
    for w in words:
        goal = target * (len(lines) + 1)
        # break before this word if that lands the line nearer its target than taking it would
        if cur and len(lines) < n_lines - 1 and abs(used - goal) <= abs(used + len(w) + 1 - goal):
            lines.append(" ".join(cur))
            cur = []
        cur.append(w)
        used += len(w) + 1
    if cur:
        lines.append(" ".join(cur))
    # a balanced line may still overrun on one long word: fall back to greedy wrapping
    if any(len(l) > max_chars or (max_words and len(l.split()) > max_words) for l in lines):
        return _wrap(words, max_chars, max_words)
    return lines


_CLAUSE_END = re.compile(r"(?<=[,;:])\s+")


def _fits(words, max_chars, max_lines, max_words=None):
    return len(_wrap(words, max_chars, max_words)) <= max_lines


def _card(words, max_chars, max_lines, max_words=None):
    """Balance a group of words that is known to fit; keep the greedy wrap if balancing overruns."""
    n = len(_wrap(words, max_chars, max_words))
    lines = _balanced(words, n, max_chars, max_words)
    return lines if len(lines) <= max_lines else _wrap(words, max_chars, max_words)


def chunk_caption(text, max_chars=CAPTION_MAX_CHARS, max_lines=CAPTION_MAX_LINES, max_words=CAPTION_MAX_WORDS):
    """Cards of at most `max_lines` lines of at most `max_chars` characters and `max_words` words.

    A card never crosses a sentence boundary. A sentence that needs more than one
    card is split at its clauses (commas, semicolons, colons) so a card ends where a
    breath would; a clause that is itself too long is split into pairs of lines."""
    cards = []
    for sentence in _SENTENCE_END.split((text or "").strip()):
        if not sentence.split():
            continue
        clauses = [c.split() for c in _CLAUSE_END.split(sentence) if c.split()]
        cur = []
        for clause in clauses:
            if cur and _fits(cur + clause, max_chars, max_lines, max_words):
                cur = cur + clause
                continue
            if cur:
                cards.append(_card(cur, max_chars, max_lines, max_words))
                cur = []
            if _fits(clause, max_chars, max_lines, max_words):
                cur = clause
                continue
            # a clause too long for one card: spread its words evenly over as few cards as fit,
            # so no card is left holding two orphaned words
            groups = _even_groups(clause, max_chars, max_lines, max_words)
            for g in groups[:-1]:
                cards.append(_card(g, max_chars, max_lines, max_words))
            cur = groups[-1]             # the clause's tail may still join the next clause
        if cur:
            cards.append(_card(cur, max_chars, max_lines, max_words))
    return cards


def _even_groups(words, max_chars, max_lines, max_words=None):
    """Split words into the fewest groups that each fit a card; among those, the split
    whose longest group is shortest (so the cards are of a size)."""
    n = len(words)
    best = [None] * (n + 1)          # best[j] = (cards, longest_card_chars, cut) for words[:j]
    best[0] = (0, 0, None)
    for j in range(1, n + 1):
        for i in range(j - 1, -1, -1):
            group = words[i:j]
            if not _fits(group, max_chars, max_lines, max_words):
                if len(group) > 1:
                    break
                continue
            if best[i] is None:
                continue
            cand = (best[i][0] + 1, max(best[i][1], len(" ".join(group))), i)
            if best[j] is None or cand[:2] < best[j][:2]:
                best[j] = cand
        if best[j] is None:          # a single word longer than a line: let it stand alone
            best[j] = (best[j - 1][0] + 1, max(best[j - 1][1], len(words[j - 1])), j - 1)
    groups, j = [], n
    while j > 0:
        i = best[j][2]
        groups.append(words[i:j])
        j = i
    return groups[::-1]


def card_times(words, cards, passage):
    """When each caption card should appear, from the transcript's word timings.

    THE EXACT CASE FIRST. When the transcript's word count equals the cards' token
    count -- true for all six speakers of the surrogacy cut, because the passage is
    already the words as heard -- each card simply owns the next N words. No
    alignment, no interpolation, nothing to be approximately wrong about.

    That is worth stating plainly because two cleverer attempts were worse. Spreading
    cards across the window by token FRACTION assumes an even speaking pace and put
    two cards 0.77s and 0.99s off. Aligning each card independently then mistimed
    short fragments: on Steve Yemm it put one card 0.61s early and the next 0.61s
    late, a boundary in the wrong place rather than a drift.

    The alignment path remains for the case the exact one cannot serve: a transcript
    that heard a different number of words from the passage. There, cards that align
    confidently anchor the rest, and a card nobody can place is interpolated between
    its neighbours rather than dragging them off their words.
    """
    counts = [len(alignclip.tokens(" ".join(c))) for c in cards]
    if words and sum(counts) == len(words):
        out, i = [], 0
        for k in counts:
            out.append((words[i][1], words[i + k - 1][2]))
            i += k
        return out
    return _card_times_monotone(words, cards, passage, counts)


def _card_times_monotone(words, cards, passage, counts):
    """Fallback for a transcript whose word count differs from the passage: ONE
    alignment of all the cards' tokens to all the heard words, in order.

    The previous fallback aligned each card on its own and then forced the result
    monotone, so a six-word card that happened to match an earlier phrase dragged
    every card before it back to that point: Ashley Dalton's 464-second speech
    shipped with no caption from 125s to 400s, and five of seventeen clips on
    11 September 2026 had blackouts of 38-308 seconds. Matching blocks from a
    sequence match cannot cross, unmatched tokens are placed between their
    matched neighbours, and a card is simply the heard words its tokens map to.
    """
    import difflib
    n = len(words)
    if not cards:
        return []
    if not n:
        return [(0.0, 0.0) for _c in cards]
    ptoks = [tok for c in cards for tok in alignclip.tokens(" ".join(c))]
    htoks, owner = [], []
    for i, w in enumerate(words):
        for tok in alignclip.tokens(w[0]):
            htoks.append(tok)
            owner.append(i)
    pos = [None] * len(ptoks)
    matched = 0
    if ptoks and htoks:
        sm = difflib.SequenceMatcher(None, ptoks, htoks, autojunk=False)
        for a, b, size in sm.get_matching_blocks():
            for k in range(size):
                pos[a + k] = float(owner[b + k])
            matched += size
    if not ptoks or matched < max(3, len(ptoks) // 10):
        # nothing to hold on to: spread the cards by token share, as before
        total = len(alignclip.tokens(passage)) or 1
        out, at = [], 0
        for k in counts:
            i0 = min(n - 1, int(round(at / float(total) * n)))
            i1 = min(n - 1, max(i0, int(round((at + k) / float(total) * n)) - 1))
            out.append((words[i0][1], words[i1][2]))
            at += k
        return out
    known = [i for i, v in enumerate(pos) if v is not None]
    for i in range(len(pos)):
        if pos[i] is not None:
            continue
        prev = max((j for j in known if j < i), default=None)
        nxt = min((j for j in known if j > i), default=None)
        p0, w0 = (prev, pos[prev]) if prev is not None else (-1, 0.0)
        p1, w1 = (nxt, pos[nxt]) if nxt is not None else (len(pos), float(n - 1))
        pos[i] = w0 + (w1 - w0) * (i - p0) / float(p1 - p0) if p1 > p0 else w0
    out, at = [], 0
    for k in counts:
        a, b = at, max(at, at + k - 1)
        a, b = min(a, len(pos) - 1), min(b, len(pos) - 1)
        s_idx = max(0, min(n - 1, int(math.floor(pos[a]))))
        e_idx = max(s_idx, min(n - 1, int(math.ceil(pos[b]))))
        out.append((words[s_idx][1], words[e_idx][2]))
        at += k
    for i in range(1, len(out)):
        if out[i][0] < out[i - 1][0]:
            out[i] = (out[i - 1][0], max(out[i][1], out[i - 1][0]))
    return out


# ---------------------------------------------------------------- geometry

def crop_x(spec, frame_w=1920, crop_w=CROP_W):
    """Left edge of the 9:16 crop for a speaker position: a named anchor or a pixel x
    (the speaker's horizontal centre in the source frame)."""
    s = (spec or "centre").strip().lower()
    if s in CROP_ANCHORS:
        centre = CROP_ANCHORS[s] * frame_w
    else:
        try:
            centre = float(s)
        except ValueError:
            centre = 0.5 * frame_w
    return int(max(0, min(frame_w - crop_w, round(centre - crop_w / 2.0))))


def cut_bounds(words, first_i, last_i, tail=TAIL):
    """Hard in on the first word: if the previous word ends within 0.15s, cut in the
    gap; otherwise a hair before. Out after a short tail."""
    start = words[first_i][1]
    if first_i > 0 and start - words[first_i - 1][2] < 0.15:
        start = (start + words[first_i - 1][2]) / 2.0
    else:
        start = max(0.0, start - 0.05)
    return start, words[last_i][2] + tail


def word_span(words, passage, min_ratio=0.6):
    """Indices of the first and last transcript word of the passage, or None."""
    res = alignclip.align(words, passage, min_ratio=min_ratio)
    if not res:
        return None
    a, b, _r = res
    first = next(i for i, w in enumerate(words) if w[1] >= a - 1e-6)
    last = max(i for i, w in enumerate(words) if w[2] <= b + 1e-6)
    return first, max(first, last), _r


# ---------------------------------------------------------------- the ASS track

def _ts(t):
    return "%d:%02d:%05.2f" % (int(t // 3600), int(t % 3600 // 60), t % 60)


def ass_track(items, font=FONT):
    """items: [{name, party, duration, cards: [(lines, start, end)]}] in cut order,
    times relative to each item's own start. The vertical (9:16) track."""
    return ass_document(items, font, (FRAME_W, FRAME_H), CAPTION_POS, CAPTION_SIZE, PLATE_Y, 60)


def ass_document(items, font, play, caption_pos, caption_size, plate_y, plate_x, plate=True, plate_colours=None):
    """The one ASS builder behind both the vertical reel and the 16:9 full speech:
    same plate, same caption style, different canvas and positions."""
    play_w, play_h = play
    top, bottom = plate_colours or (BLUE, INK)
    head = "\n".join([
        "[Script Info]", "ScriptType: v4.00+", "PlayResX: %d" % play_w, "PlayResY: %d" % play_h,
        "WrapStyle: 2", "ScaledBorderAndShadow: yes", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        # Captions: clean white Roboto with a thin black outline, no box and no shadow (Christopher,
        # 7 Oct 2026, chosen from eight mock-ups; the handbook's general style). Highlights live elsewhere.
        "Style: Caption,%s,%d,&H00FFFFFF,&H00FFFFFF,%s,%s,-1,0,0,0,100,100,0,0,1,%.1f,0,5,80,80,0,1" % (font, caption_size, ass_colour("#000000"), ass_colour("#000000"), max(2.0, round(caption_size * 0.045, 1))),
        "Style: Name,%s,56,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1" % font,
        "Style: Party,%s,40,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1" % font,
        "Style: Shape,%s,20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1" % font,
        "", "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text", ""])
    ev, off = [], 0.0
    for it in items:
        dur = it["duration"]
        a, b = off + 0.1, off + min(dur, PLATE_SECONDS)
        w = max(int(len(it["name"]) * 31 + 90), int(len(it.get("party", "")) * 21 + 90))
        if plate and (it.get("name") or "").strip():       # else the broadcaster's own strap names them, or
            # no one is named: a clip whose speaker couldn't be made sure of (tools/live_clip.py) has no plate
            ev.append("Dialogue: 0,%s,%s,Shape,,0,0,0,,{\\an7\\pos(%d,%d)\\1c%s\\bord0\\shad0\\fad(120,120)\\p1}m 0 0 l %d 0 l %d 78 l 0 78{\\p0}"
                      % (_ts(a), _ts(b), plate_x, plate_y, override_colour(top), w, w))
            if it.get("party"):                         # no party known (a YouTube sitting): no empty bar
                ev.append("Dialogue: 0,%s,%s,Shape,,0,0,0,,{\\an7\\pos(%d,%d)\\1c%s\\bord0\\shad0\\fad(120,120)\\p1}m 0 0 l %d 0 l %d 60 l 0 60{\\p0}"
                          % (_ts(a), _ts(b), plate_x, plate_y + 78, override_colour(bottom), w, w))
            ev.append("Dialogue: 1,%s,%s,Name,,0,0,0,,{\\pos(%d,%d)\\fad(120,120)}%s" % (_ts(a), _ts(b), plate_x + 28, plate_y + 8, it["name"]))
            if it.get("party"):
                ev.append("Dialogue: 1,%s,%s,Party,,0,0,0,,{\\pos(%d,%d)\\fad(120,120)}%s" % (_ts(a), _ts(b), plate_x + 28, plate_y + 86, it["party"]))
        cards = it["cards"]
        for i, (lines, s, e) in enumerate(cards):
            start = max(0.0, s - 0.1)                       # the deliberate lead-in
            nxt = cards[i + 1][1] - 0.1 if i + 1 < len(cards) else dur - 0.05
            end = max(e, min(nxt, e + 1.2))
            if i + 1 < len(cards):
                # Never under the next card. Aligned word timings can overlap by half a
                # second, and two cards drawn together read as garbage: "a:is:that:neithëry"
                # on Zubir Ahmed's frame of the 11 September 2026 contact sheet.
                end = min(end, nxt)
            end = max(end, start + 0.3)
            ev.append("Dialogue: 2,%s,%s,Caption,,0,0,0,,{\\pos(%d,%d)}%s"
                      % (_ts(off + start), _ts(off + end), caption_pos[0], caption_pos[1], "\\N".join(lines)))
        off += dur
    return head + "\n".join(ev) + "\n"


# ---------------------------------------------------------------- the pipeline

def _dur(ff, path):
    info = subprocess.run([ff, "-i", path], capture_output=True, text=True, stdin=subprocess.DEVNULL).stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0


def _run(cmd):
    subprocess.run(cmd, check=True, capture_output=True, stdin=subprocess.DEVNULL)


JOIN_VIDEO = ["-c:v", "libx264", "-crf", "18", "-preset", "medium"]


def video_end(ff, path):
    """Seconds at which a file's picture ends (its last frame's time plus its
    length), read from the packets without decoding; None when unreadable."""
    try:
        out = subprocess.run([ff, "-v", "error", "-i", path, "-map", "0:v:0", "-c", "copy", "-f", "framemd5", "-"],
                             capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    tb = re.search(r"#tb 0: (\d+)/(\d+)", out)
    if not tb:
        return None
    best = None
    for line in out.splitlines():
        if line.startswith("#"):
            continue
        f = [x.strip() for x in line.split(",")]
        if len(f) >= 4 and f[2].lstrip("-").isdigit() and f[3].isdigit():
            e = int(f[2]) + int(f[3])
            best = e if best is None or e > best else best
    return best * int(tb.group(1)) / float(tb.group(2)) if best is not None else None


def join_command(ff, paths, out, video_args=None, ends=None):
    """ffmpeg joining clips end to end, sound kept on picture: the concat FILTER,
    re-encoded once.

    Not the concat demuxer with -c copy (3 December 2026, Chris: "lips and voice
    aren't synced too well"): each part's sound runs a few hundredths of a second
    longer than its picture (whole AAC frames), the demuxer starts the next part
    after the longer of the two, and the picture fell further behind the sound at
    every join (measured on a supercut: 61 ms by the third speaker, 85 ms by the
    fourth). The filter ends every part on both streams together.

    `ends`, when given, are the seconds to keep of each part (the live listener's
    chunks, each kept to its own wall-clock length); otherwise each part ends
    with its picture."""
    cmd = [ff, "-y", "-loglevel", "error"]
    for path in paths:
        cmd += ["-i", path]
    ends = list(ends) if ends is not None else [video_end(ff, p) for p in paths]
    graph, pads = [], ""
    for i, end in enumerate(ends):
        if end:
            # every part's sound cut (or padded with silence) to end with its picture
            graph.append("[%d:v]trim=end=%.6f[v%d];[%d:a]atrim=end=%.6f,apad=whole_dur=%.6f[a%d]"
                         % (i, end, i, i, end, end, i))
            pads += "[v%d][a%d]" % (i, i)
        else:
            pads += "[%d:v][%d:a]" % (i, i)
    graph.append("%sconcat=n=%d:v=1:a=1[v][a]" % (pads, len(paths)))
    return cmd + ["-filter_complex", ";".join(graph), "-map", "[v]",
                  "-map", "[a]"] + list(video_args or JOIN_VIDEO) + [
        "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", out]


def whole_debate_offset(state, media_name):
    """Seconds from the start of the sitting's recording to the start of the
    whole-debate file. Word times in whole-debate.words.json count from the file;
    the 1080p windows are fetched by offset into the recording, so the two differ
    whenever --download-debate started after the sitting did (Rejoining the EU,
    12 Oct 2026: the file began at 16:50, the recording at 16:29:38, and every
    window landed twenty minutes early). pack.json records the offset since then;
    older packs fall back to the HHMM in the file name."""
    rec = state.get("whole_debate") or {}
    if rec.get("file") == media_name and rec.get("offset") is not None:
        return float(rec["offset"])
    m = re.match(r"00-whole-debate-(\d{2})(\d{2})-\d{4}\.mp4$", media_name or "")
    if not (m and state.get("event_start") and state.get("date")):
        return 0.0
    from src import debatepack as dp
    d = datetime.date.fromisoformat(state["date"])
    start = datetime.datetime(d.year, d.month, d.day, int(m.group(1)), int(m.group(2)), tzinfo=dp.LONDON)
    began = datetime.datetime.fromisoformat(state["event_start"])
    return max(0.0, (start - datetime.timedelta(seconds=dp.PAD_BEFORE) - began).total_seconds())


def build(pack_dir, ff, yt, render_only=False, log=print, whisper_model="small.en"):
    """Read sequence.md, pull 1080p windows, cut, crop, caption, render, report."""
    from src import debatepack as dp
    seq_path = os.path.join(pack_dir, "sequence.md")
    if not os.path.exists(seq_path):
        raise SystemExit("no sequence.md in the pack: write one (see docs/debate-pack-social.md)")
    entries = parse_sequence(open(seq_path, encoding="utf-8").read())
    if not entries:
        raise SystemExit("sequence.md has no entries with a passage")
    state = json.load(open(os.path.join(pack_dir, "pack.json")))
    clips = os.path.join(pack_dir, "clips")
    hd, final = os.path.join(clips, "hd"), os.path.join(clips, "final")
    for d in (hd, final):
        os.makedirs(d, exist_ok=True)
    whole = [tuple(x) for x in json.load(open(os.path.join(clips, "whole-debate.words.json")))] \
        if os.path.exists(os.path.join(clips, "whole-debate.words.json")) else None
    if whole:
        media = sorted(f for f in os.listdir(clips) if f.startswith("00-whole-debate") and f.endswith(".mp4"))
        shift = whole_debate_offset(state, media[-1] if media else None)
        if shift:
            whole = [(w, a + shift, b + shift) for w, a, b in whole]
    if not render_only:
        from src import alignment
        alignment.check(pack_dir, ff, whisper_model=whisper_model, log=log)
    manifest = event_start = None
    items, report, skipped = [], [], []
    for n, e in enumerate(entries, 1):
        # numbered, so a speaker who appears twice gets a window per passage
        s = "%02d-%s" % (n, slug(e["name"]))
        window = os.path.join(hd, s + "-window.mp4")
        words_json = os.path.join(hd, s + "-window.words.json")
        if not render_only and not os.path.exists(window):
            if manifest is None:
                # pack.json already holds it; yt-dlp is only needed for a pack that
                # never resolved one, and never for the fetching itself.
                manifest = state.get("manifest")
                if not manifest:
                    manifest, _es = dp.manifest_for(state["event"], yt)
            found = locate_passage(pack_dir, state, e, ff, manifest, whole=whole,
                                   whisper_model=whisper_model, log=log)
            if not found:
                # One unplaceable passage must not sink the other seven: the pipeline
                # runs unattended on the evening of a debate (Julie Minns, 2026-09-11,
                # whose provisional passage was not heard in either of her spans --
                # Hansard's text and the words spoken can differ that much). Skip,
                # say so in social-cut.md, and let the campaigner fix the words.
                log("  %s: passage not placed; SKIPPED (check sequence.md against what was said)" % e["name"])
                skipped.append((e, "passage not heard inside their Hansard spans"))
                continue
            a, b = found
            # Only the passage is fetched at 1080p, by HLS segment: about 7 MB and two
            # seconds, against a 515 MB download of the sitting and an hour of
            # transcription. That is what takes the Mac out of the loop.
            from src import hlsfetch
            for attempt, margin in ((1, 8.0), (2, 45.0)):
                file_start, raw = hlsfetch.fetch_window(manifest, a, b, window, ff,
                                                        height=1080, margin=margin, log=None)
                log("  %s: fetched %.1f MB from %.0fs" % (e["name"], raw / 1e6, file_start))
                ws = alignclip.transcribe(window, os.path.join(hd, s + ".wav"), ff,
                                          model_size=whisper_model, words_json=words_json,
                                          log=lambda *_a: None)
                if alignclip.align(ws, e["passage"], min_ratio=0.55):
                    break
                if attempt == 1:
                    log("  %s: passage not in the first window, widening" % e["name"])
                    os.remove(window)
                    if os.path.exists(words_json):
                        os.remove(words_json)
        if not os.path.exists(words_json):
            alignclip.transcribe(window, os.path.join(hd, s + ".wav"), ff, model_size=whisper_model, words_json=words_json, log=lambda *_a: None)
        words = [tuple(x) for x in json.load(open(words_json))]
        span = word_span(words, e["passage"], min_ratio=0.5)
        if not span:
            log("  %s: passage not in its window; SKIPPED (check sequence.md against the words heard)" % e["name"])
            skipped.append((e, "passage not found in the fetched window"))
            continue
        first, last, ratio = span
        start, end = cut_bounds(words, first, last)
        start = avsync.on_frame(ff, window, start)      # a mid-frame start puts the sound up to 60 ms early
        part, vpart = os.path.join(hd, s + ".mp4"), os.path.join(hd, s + "-v.mp4")
        _run([ff, "-y", "-loglevel", "error", "-ss", "%.3f" % start, "-i", window, "-t", "%.3f" % (end - start),
              "-vf", "fps=25,format=yuv420p", "-c:v", "libx264", "-crf", "18", "-preset", "medium",
              "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2", part])
        # the speaker in the centre, shot by shot, unless the sequence names a position (src/speakercrop.py)
        from src import speakercrop

        def vertical(geometry):
            _run([ff, "-y", "-loglevel", "error", "-i", part, "-vf", geometry + ",format=yuv420p",
                  "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-c:a", "copy", vpart])
        x = speakercrop.crop_x_for(ff, part, e.get("crop"), CROP_W, log=log)
        vertical("crop=%d:%d:%s:0,scale=%d:%d:flags=lanczos" % (CROP_W, CROP_H, x, FRAME_W, FRAME_H))
        speakercrop.recheck(ff, vpart, lambda: vertical(speakercrop.wide_fill(FRAME_W, FRAME_H)), log=log)
        dur = _dur(ff, vpart)
        # Caption times come from the PART's OWN transcript, not from the window's
        # rebased by the cut start. Two transcriptions of the same audio place words
        # differently -- measured 0.51s and 0.71s apart on Steve Yemm's cards
        # (2026-09-10) -- and the part is what a viewer watches, so the part is the
        # authority. This is why three earlier attempts at card timing all failed:
        # each was timing against the wrong audio. One short transcription per part.
        heard = alignclip.transcribe(part, os.path.join(hd, s + "-part.wav"), ff,
                                     model_size=whisper_model,
                                     words_json=os.path.join(hd, s + "-part.words.json"),
                                     log=lambda *_a: None)
        cards = chunk_caption(e["passage"])
        times = card_times(heard, cards, e["passage"])
        items.append({"name": e["name"], "party": e["party"], "duration": dur, "cards": [(c, t[0], t[1]) for c, t in zip(cards, times)],
                      "part": part, "vpart": vpart})
        report.append((e, s, start, end, dur, x, ratio, " ".join(w for w, _a, _b in heard)))
        log("  %-28s %5.1fs  crop x=%d  match %.2f" % (e["name"], dur, x, ratio))
    # masters
    for key, out in (("part", "social-cut-1080.mp4"), ("vpart", "social-cut-vertical-1080.mp4")):
        _run(join_command(ff, [os.path.abspath(it[key]) for it in items], os.path.join(final, out)))
    ass = ass_track(items)
    open(os.path.join(pack_dir, "social-cut.ass"), "w", encoding="utf-8").write(ass)
    fontsdir = os.path.join(hd, "fonts")
    os.makedirs(fontsdir, exist_ok=True)
    copy_fonts(fontsdir)
    logo = LOGO if os.path.exists(LOGO) else None
    filt = ("[1:v]scale=%d:-1[lg];[0:v][lg]overlay=60:70[v1];[v1]" % LOGO_W if logo else "[0:v]") + \
           "ass=%s:fontsdir=%s[v]" % (os.path.join(pack_dir, "social-cut.ass"), fontsdir)
    cmd = [ff, "-y", "-loglevel", "error", "-i", os.path.join(final, "social-cut-vertical-1080.mp4")] + (["-i", logo] if logo else []) + \
          ["-filter_complex", filt, "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-c:a", "copy",
           "-movflags", "+faststart", os.path.join(final, "social-cut-vertical-1080-captioned.mp4")]
    _run(cmd)
    # contact sheet: one frame per speaker, mid-excerpt, from the captioned render
    frames, off = [], 0.0
    for i, it in enumerate(items):
        fr = os.path.join(hd, "frame-%d.jpg" % i)
        _run([ff, "-y", "-loglevel", "error", "-ss", "%.2f" % (off + it["duration"] / 2.0), "-i", os.path.join(final, "social-cut-vertical-1080-captioned.mp4"),
              "-frames:v", "1", "-vf", "scale=300:-1", fr])
        frames.append(fr)
        off += it["duration"]
    if len(frames) > 1:
        _run([ff, "-y", "-loglevel", "error"] + sum([["-i", f] for f in frames], []) +
             ["-filter_complex", "".join("[%d]" % i for i in range(len(frames))) + "hstack=inputs=%d" % len(frames), os.path.join(final, "social-cut-contact-sheet.jpg")])
    else:
        shutil.copy(frames[0], os.path.join(final, "social-cut-contact-sheet.jpg"))
    if not items:
        raise SystemExit("no passage could be placed; nothing rendered. Check sequence.md against what was said.")
    write_report(pack_dir, report, off, skipped=skipped)
    return items


# Reel length, in seconds of speech (Christopher, 2026-09-09): "above 30 seconds
# ideally and below 60. With very good speeches, going above 60 is fine."
# The edition's text quotes are sized in CHARACTERS (quotes.FLOOR/TARGET/CAP, about
# 28s of speech) because 380 characters is what a reader will take; a reel is watched,
# not read, so it is sized in seconds instead and runs two to three times longer.
REEL_FLOOR_S = 30.0
REEL_TARGET_S = 45.0
REEL_CAP_S = 60.0
REEL_HARD_CAP_S = 95.0     # the ceiling even for a very good speech
REEL_STRONG_HITS = 3       # on-topic sentences that earn the licence to run past the cap


def spoken_seconds(text):
    """Estimated spoken length at the Commons' pace (debatepack.WORDS_PER_SECOND)."""
    from src import debatepack
    return len((text or "").split()) / float(debatepack.WORDS_PER_SECOND)


def reel_passage(text, patterns, floor_s=REEL_FLOOR_S, target_s=REEL_TARGET_S,
                 cap_s=REEL_CAP_S, hard_cap_s=REEL_HARD_CAP_S):
    """The best whole-sentence passage of one speech to cut as a reel, or None.

    Same seed-and-grow shape as quotes.shareable, and the same `usable` guard
    against passages that misrepresent the member (a concession, someone else's
    point, an opening question). The difference is the measure: sentences are
    added until the window reaches `target_s` seconds of speech, it must clear
    `floor_s`, and it stops at `cap_s` -- unless the window is carrying
    REEL_STRONG_HITS or more on-topic sentences, which is what "a very good
    speech" looks like from here, and then it may run to `hard_cap_s`.
    """
    from src import quotes
    body = quotes.strip_openers(text or "")
    sents = quotes.sentences(body) if body else []
    if not sents:
        return None
    scored = [(i, quotes._matches(s, patterns)) for i, s in enumerate(sents)]
    hits = [i for i, n in scored if n and spoken_seconds(sents[i]) <= hard_cap_s]
    if not hits:
        return None
    for seed in sorted(hits, key=lambda i: (scored[i][1], -i), reverse=True):
        for back in (True, False):
            got = _grow_seconds(sents, scored, seed, floor_s, target_s, cap_s, hard_cap_s, back)
            if got and quotes.usable(got):
                return got
    return None


def _grow_seconds(sents, scored, seed, floor_s, target_s, cap_s, hard_cap_s, back=True):
    """Grow a whole-sentence window around `seed` toward `target_s`, or None."""
    from src import quotes
    start = end = seed
    if back and quotes._DEPENDENT.match(sents[seed]) and seed > 0:
        if spoken_seconds(" ".join(sents[seed - 1:end + 1])) <= hard_cap_s:
            start = seed - 1

    def span():
        return " ".join(sents[start:end + 1])

    def ceiling():
        # a window thick with on-topic sentences has earned the longer run
        strong = sum(1 for i in range(start, end + 1) if scored[i][1])
        return hard_cap_s if strong >= REEL_STRONG_HITS else cap_s

    while spoken_seconds(span()) < target_s:
        grew = False
        if end + 1 < len(sents) and spoken_seconds(" ".join(sents[start:end + 2])) <= ceiling():
            end += 1
            grew = True
        elif start > 0 and spoken_seconds(" ".join(sents[start - 1:end + 1])) <= ceiling():
            start -= 1
            grew = True
        if not grew:
            break
    out = span()
    return out if spoken_seconds(out) >= floor_s else None


PARTY = {"Con": "Conservative", "Lab": "Labour", "Lab/Co-op": "Labour", "LD": "Liberal Democrat", "DUP": "DUP", "SNP": "SNP",
         "Green": "Green", "Ind": "Independent", "PC": "Plaid Cymru", "Ref": "Reform UK", "UUP": "UUP", "SDLP": "SDLP", "Alliance": "Alliance", "TUV": "TUV"}
_QUOTE_HEAD = re.compile(r"^## (.+?)\s*\((.+?),\s*(.+?)\)\s*$")


def draft_sequence(quotes_md, title, date, limit=8):
    """A first sequence.md from quotes.md: the confirmed-onside speakers in speaking
    order, each with their first quote. A starting point to reorder and trim, never
    the finished thing; the campaigner chooses the order and the words."""
    entries, cur = [], None
    for raw in (quotes_md or "").splitlines():
        m = _QUOTE_HEAD.match(raw.strip())
        if m:
            cur = {"name": m.group(1).strip(), "party": PARTY.get(m.group(2).strip(), m.group(2).strip()), "seat": m.group(3).strip(), "quote": ""}
            entries.append(cur)
        elif cur is not None and raw.startswith(">") and not cur["quote"]:
            cur["quote"] = raw.lstrip("> ").strip()
    entries = [e for e in entries if e["quote"]][:limit]
    out = ["# Sequence: %s, %s" % (title, date), "",
           "DRAFT written by tools/social_cut.py --draft from quotes.md: speakers confirmed onside in checklist.md, in speaking order, first quote each.",
           "Reorder, cut to about six, trim each quote to one or two sentences (twenty seconds at most), and change the words to what was SPOKEN once the report shows them.",
           "Add `crop: left|centre|right|<x>` where the contact sheet shows a speaker off-centre. Delete these notes when done.", ""]
    for e in entries:
        name = e["name"] if e["name"].endswith(" MP") or e["name"].startswith(("Lord", "Baroness", "The")) else e["name"] + " MP"
        out += ["## %s" % name, "party: %s · %s" % (e["party"], e["seat"]), "> %s" % e["quote"], ""]
    if not entries:
        out += ["(quotes.md has no confirmed speakers yet: fill ONSIDE: yes/no in checklist.md, run tools/debate_pack.py --pack F --apply, then --draft again.)", ""]
    return "\n".join(out)


# A speaker heading is "## Name (Party, Seat)" -- EXCEPT a minister's, which
# debatepack writes as bare "## Dame Diana Johnson". Requiring the parenthesis
# made her section leak into the speaker above it, and her "Neutral" pass read
# then overwrote his confirmed "yes" (Shastri-Hurst, 2026-09-09), dropping a
# confirmed onside speaker from every reel without a word.
_SPEECH_HEAD = re.compile(r"^## (.+?)(?:\s*\((.+?),\s*(.+?)\))?\s*$")
# The "· **confirmed: yes**" suffix is written only once the checklist is applied. A
# blank checklist writes none, and a regex that required it read NO pass read for any
# speaker before confirmation -- so nothing could be drafted the evening of a debate.
_PASS_READ = re.compile(r"^\*\*Pass read:\*\*\s*(.+?)\s*(?:—|--)\s*(.*?)\s*(?:·\s*\*\*confirmed:\s*(\w+)\*\*)?\s*$", re.I)
_CONTRIB = re.compile(r"^\*(\d{2}:\d{2}:\d{2}),\s*([\d,]+) words(?:.*?\[Hansard\]\((\S+?)\))?")


def parse_speeches(text):
    """speeches.md -> [{name, party, seat, pass_read, confirmed, contributions}].

    Each contribution keeps its own text, because a reel must be cut from ONE
    contribution: joining a speech to a later intervention would produce a
    passage that reads well and cannot be cut, the two halves being minutes apart.
    """
    out, cur, con = [], None, None
    for raw in (text or "").splitlines():
        line = raw.rstrip()
        m = _SPEECH_HEAD.match(line)
        if m:
            cur = {"name": m.group(1).strip(), "party": (m.group(2) or "").strip(),
                   "seat": (m.group(3) or "").strip(),
                   "pass_read": "", "confirmed": "", "contributions": []}
            out.append(cur)
            con = None
            continue
        if cur is None:
            continue
        m = _PASS_READ.match(line)
        if m:
            if not cur["pass_read"]:      # the FIRST reading in the section is this speaker's
                cur["pass_read"], cur["confirmed"] = m.group(1).strip(), (m.group(3) or "").strip().lower()
            continue
        m = _CONTRIB.match(line)
        if m:
            con = {"at": m.group(1), "words": int(m.group(2).replace(",", "")),
                   "url": (m.group(3) or "").rstrip(")"), "text": "",
                   "anchored": "· clock" in line,       # Hansard timed it; not placed by interpolation
                   # which of Hansard's clocks: "timecode", "printed", or "" on a pack
                   # written before 22 Nov 2026 (anchored, source not recorded)
                   "clock": (re.search(r"· clock \((\w+)\)", line).group(1) if re.search(r"· clock \((\w+)\)", line)
                             else ("" if "· clock" in line else None))}
            cur["contributions"].append(con)
            continue
        if con is not None and line.strip() and not line.startswith("*"):
            con["text"] = (con["text"] + " " + line.strip()).strip()
    return out


PROVISIONAL_LINE = ("PROVISIONAL: speakers taken from the stance pass, not the checklist. Confirm "
                    "ONSIDE in checklist.md and edit this file before the cut is used.")


def draft_reel_sequence(speeches_md, title, date, patterns, limit=8, onside_only=True):
    """A sequence.md whose passages are REEL length, cut from the full speeches.

    Unlike draft_sequence (which lifts quotes.md's short reading quotes), this
    runs reel_passage over each speaker's longest single contribution, so the
    proposed passage is already 30-60 seconds of speech. Speakers with no usable
    reel-length passage are listed at the foot rather than dropped in silence:
    a speech that cannot be cut is a fact the campaigner should see.
    """
    speakers = parse_speeches(speeches_md)
    picked, skipped = [], []
    for s in speakers:
        onside = s["confirmed"] == "yes" or (not onside_only and s["confirmed"] != "no") \
            or (s["confirmed"] not in ("yes", "no") and s["pass_read"].lower().startswith("with us"))
        if onside_only and s["confirmed"] == "no":
            skipped.append((s, "checklist says not onside"))
            continue
        if not onside:
            skipped.append((s, "not confirmed onside"))
            continue
        best = max(s["contributions"], key=lambda c: c["words"], default=None)
        passage = reel_passage(best["text"], patterns) if best else None
        if not passage:
            skipped.append((s, "no usable passage of 30s or more"))
            continue
        picked.append((s, passage))
    picked.sort(key=lambda p: spoken_seconds(p[1]), reverse=True)
    out = ["# Sequence: %s, %s" % (title, date), "",
           "DRAFT by tools/social_cut.py --draft: passages are %.0f-%.0f seconds of speech, taken from each"
           % (REEL_FLOOR_S, REEL_CAP_S),
           "speaker's longest contribution and ordered longest first. Reorder, trim to about six, and correct",
           "the words to what was SPOKEN once social-cut.md reports what the transcriber heard.", ""]
    if any(s["confirmed"] != "yes" for s, _p in picked[:limit]):
        # the pass read stood in for a blank checklist: say so where the campaigner will read it
        out += [PROVISIONAL_LINE, ""]
    for s, passage in picked[:limit]:
        name = s["name"] if s["name"].endswith(" MP") else s["name"] + " MP"
        out += ["## %s" % name,
                "party: %s · %s" % (PARTY.get(s["party"], s["party"]), s["seat"]),
                "> %s" % passage, ""]
    beyond = picked[limit:]
    if beyond or skipped:
        # Beyond the draft's limit is not the same as unusable: on 11 September 2026 the
        # draft's eight longest passages hid fourteen other cuttable speakers, among them
        # the debate's strongest speech. Their passage is here to lift into the sequence.
        out += ["<!-- not proposed:"]
        out += ["     %-34s reel passage available, beyond the draft's first %d; lift it into the sequence if wanted:"
                % (s["name"], limit) + "\n         %s" % passage for s, passage in beyond]
        out += ["     %-34s %s" % (s["name"], why) for s, why in skipped] + ["-->", ""]
    if not picked:
        out += ["(No speaker has a usable passage of %.0f seconds or more. Confirm ONSIDE lines in checklist.md,"
                % REEL_FLOOR_S, "run tools/debate_pack.py --pack F --apply, then --draft again.)", ""]
    return "\n".join(out)


def speaker_spans(state, name):
    """The speaker's Hansard spans in sitting seconds, longest first.

    ALL of them, not just the longest: Jonathan Hinder spoke twice on 7 Sept and the
    passage wanted was in his second, shorter contribution, so a longest-span-only
    search reported "not heard inside their own span" for words he plainly said
    (found 2026-09-10). The union of first-to-last is not used either -- a member who
    intervenes early and speaks late would span an hour and a half.
    """
    want = re.sub(r"\s+MP$", "", (name or "")).strip().lower()
    try:
        event_start = datetime.datetime.fromisoformat(state["event_start"])
    except (KeyError, ValueError):
        return []
    out = []
    for sp in state.get("speakers") or []:
        if (sp.get("name") or "").strip().lower() != want:
            continue
        for pair in sp.get("spans") or []:
            try:
                a = (datetime.datetime.fromisoformat(pair[0]) - event_start).total_seconds()
                b = (datetime.datetime.fromisoformat(pair[1]) - event_start).total_seconds()
            except (ValueError, IndexError, TypeError):
                continue
            out.append((max(0.0, a), b))
    return sorted(out, key=lambda p: p[1] - p[0], reverse=True)


def speaker_span(state, name):
    """The longest span, kept for callers that want one. Prefer speaker_spans."""
    got = speaker_spans(state, name)
    return got[0] if got else None


PROBE_HEIGHT = 180      # enough to transcribe; a speaker's whole span costs a few MB


PROBE_SLACK_S = 30.0    # a segment boundary can put file_start a few seconds before the window


def probe_is_stale(meta_path, lo):
    """True when the cached probe's window does not start at `lo` (within a segment or so)."""
    try:
        file_start = float(json.load(open(meta_path))["file_start"])
    except (OSError, ValueError, KeyError, TypeError):
        return True
    return abs(file_start - lo) > PROBE_SLACK_S


PROBE_LEAD_S = 20.0     # seconds either side of a (shifted) Hansard span that a probe also fetches


def measured_offset(state):
    """The footage clock's offset from Hansard, from a passing clock check in
    pack.json (the mean of its anchors' offsets), else 0."""
    rec = state.get("alignment") or {}
    offs = [a.get("offset_s") for a in rec.get("anchors") or [] if a.get("offset_s") is not None]
    return sum(offs) / len(offs) if rec.get("ok") and offs else 0.0


def locate_passage(pack_dir, state, entry, ff, manifest, whole=None,
                   whisper_model="small.en", log=print):
    """(start, end) of the entry's passage in sitting seconds, or None.

    Two routes, cheapest first. If the whole debate has already been transcribed the
    answer is free. Otherwise Hansard's span for that speaker is fetched at 180p --
    a few MB -- transcribed, and the passage aligned inside it. Either way the 1080p
    fetch that follows is only the passage itself.
    """
    if whole:
        got = alignclip.align(whole, entry["passage"], min_ratio=0.5)
        if got:
            return got[0], got[1]
        log("  %s: not found in the whole-debate transcript, probing their span" % entry["name"])
    spans = speaker_spans(state, entry["name"])
    if not spans:
        log("  %s: no Hansard span for that name in pack.json" % entry["name"])
        return None
    from src import hlsfetch
    hd = os.path.join(pack_dir, "clips", "hd")
    # Shift Hansard's spans by the offset the clock check measured, and lead by
    # PROBE_LEAD_S. 22 Nov 2026, Immigration and Asylum Bill: the check heard this
    # sitting's timecodes 25-32 s AHEAD of the footage, and Anna Turley's passage was
    # spoken 23078-23114 s, 31 s before her span's Hansard start; the probe began 5 s
    # before that start, heard only its second half, and the passage was skipped.
    shift = measured_offset(state)
    for i, span in enumerate(spans):
        probe = os.path.join(hd, "%s-probe%d.mp4" % (slug(entry["name"]), i))
        words_json = probe.replace(".mp4", ".words.json")
        lo, hi = max(0.0, span[0] + shift - PROBE_LEAD_S), span[1] + shift + PROBE_LEAD_S
        if os.path.exists(words_json) and probe_is_stale(probe + ".meta.json", lo):
            # A probe is named for the speaker and the span's ordinal, not for the
            # window it holds. On 11 September 2026 the spans moved fifteen minutes
            # when the clock interpolation was fixed, and a re-run trusted the old
            # probes: Fenton-Glynn's "probes" held Jess Phillips and Layla Moran, and
            # five of six passages were reported "not heard". A cached window that does
            # not start where this span starts is fetched again.
            log("  %s: probe %d on disk is for another window; refetching" % (entry["name"], i))
            for f in (probe, words_json, probe.replace(".mp4", ".wav"), probe + ".meta.json"):
                if os.path.exists(f):
                    os.remove(f)
        if not os.path.exists(words_json):
            file_start, raw = hlsfetch.fetch_window(manifest, lo, hi, probe, ff,
                                                    height=PROBE_HEIGHT, margin=0, log=None)
            log("  %s: probed %.0f-%.0fs at %dp (%.1f MB)"
                % (entry["name"], lo, hi, PROBE_HEIGHT, raw / 1e6))
            json.dump({"file_start": file_start}, open(probe + ".meta.json", "w"))
        meta = json.load(open(probe + ".meta.json"))
        words = alignclip.transcribe(probe, probe.replace(".mp4", ".wav"), ff,
                                     model_size=whisper_model, words_json=words_json,
                                     log=lambda *_a: None)
        got = alignclip.align(words, entry["passage"], min_ratio=0.5)
        if got:
            return got[0] + meta["file_start"], got[1] + meta["file_start"]
    log("  %s: passage not heard in any of their %d span(s)" % (entry["name"], len(spans)))
    return None


def transcribe_whole(pack_dir, ff, whisper_model="small.en", log=print):
    """Word timings for the whole-debate recording (clips/00-whole-debate-*.mp4),
    cached as clips/whole-debate.words.json, so passages can be found in time."""
    clips = os.path.join(pack_dir, "clips")
    media = sorted(f for f in os.listdir(clips) if f.startswith("00-whole-debate") and f.endswith(".mp4")) if os.path.isdir(clips) else []
    if not media:
        raise SystemExit("no clips/00-whole-debate-*.mp4: run tools/debate_pack.py --pack F --download-debate --from HH:MM --to HH:MM first")
    return alignclip.transcribe(os.path.join(clips, media[-1]), os.path.join(clips, "whole-debate.wav"), ff, model_size=whisper_model,
                                words_json=os.path.join(clips, "whole-debate.words.json"), log=log)


def write_report(pack_dir, report, total, skipped=()):
    lines = ["# Social cut", "",
             "*Built by tools/social_cut.py from sequence.md. Captions are the words as spoken; correct the passage in sequence.md if what was heard differs, then re-run with `--render`.*", "",
             "Files: `clips/final/social-cut-vertical-1080-captioned.mp4` (post this), `clips/final/social-cut-vertical-1080.mp4` (clean vertical), `clips/final/social-cut-1080.mp4` (landscape master), `clips/final/social-cut-contact-sheet.jpg` (check the crops), `social-cut.ass` (caption track).", "",
             "Total %.1fs." % total, ""]
    off = 0.0
    for i, (e, s, start, end, dur, x, ratio, heard) in enumerate(report, 1):
        lines += ["## %d. %s — at %s in the cut, %.1fs, crop x=%d, match %.2f" % (i, e["name"], _ts(off)[2:], dur, x, ratio), "",
                  "> %s" % e["passage"], "", "Heard: *%s*" % heard, ""]
        off += dur
    if skipped:
        lines += ["## Not cut", "", "*These passages could not be placed in the footage. Check the words in sequence.md against what was said, then re-run.*", ""]
        for e, why in skipped:
            lines += ["* **%s** — %s" % (e["name"], why), "  > %s" % e["passage"], ""]
    open(os.path.join(pack_dir, "social-cut.md"), "w", encoding="utf-8").write("\n".join(lines))
