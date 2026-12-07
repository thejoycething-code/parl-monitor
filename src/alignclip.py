"""Cut a passage from footage by its WORDS, not by estimated position.

Christopher, 2026-09-07: "For Jonathan Hinder and others there's extra
text." A passage's place inside a speech had been estimated from word
counts at spoken pace, and Hansard's clocks sit a minute or two off the
recording, so every cut needed room and a trim. This transcribes the
recording once with word-level timestamps (faster-whisper, small English
model, on the CPU), aligns the passage's words to the transcript, and cuts
at the first and last word. Whisper mishears a word here and there, so the
match is a fuzzy sequence alignment and the cut is tested by its score.
"""

from __future__ import annotations

import difflib
import json
import os
import re
import subprocess

_TOKEN = re.compile(r"[a-z0-9']+")
CHROME = re.compile(r"Toggle showing location of\s*Column\s*\d+(?:WH)?", re.I)   # Hansard web furniture pasted with a quote


def tokens(text):
    return _TOKEN.findall(CHROME.sub(" ", text or "").lower().replace("’", "'"))


_MODELS = {}


def _model(model_size):
    """One loaded model per size per process. The live clipper transcribes a chunk
    every half minute, and loading small.en each time cost seconds of the delay."""
    if model_size not in _MODELS:
        from faster_whisper import WhisperModel
        _MODELS[model_size] = WhisperModel(model_size, device="cpu", compute_type="int8")
    return _MODELS[model_size]


HEARD = {}            # the last recording heard: {"language", "translated"} (for the reply's note)


def choose_language(probs, allowed):
    """Whisper's [(language, probability)] -> the likeliest of the chamber's languages (Whisper once heard
    an English speech in the European Parliament as Welsh: detection is never left open)."""
    allowed = [a for a in allowed if a]
    ranked = sorted(probs or [], key=lambda lp: -lp[1])
    return next((lang for lang, _p in ranked if lang in allowed), allowed[0])


def pinned(model, wav_path, language, captions=None):
    """-> (language, task) for Whisper. `language` is a code ("en"), the chamber's languages (["cy", "en"]:
    the likeliest of them is taken, never one outside them) or None (any: the old detection). `captions`
    "en" asks for English captions whatever is spoken: a speech in another language is translated."""
    langs = [language] if isinstance(language, str) else list(language or [])
    if len(langs) == 1 and not captions:
        return langs[0], "transcribe"
    if hasattr(model, "detect_language"):
        _l, _p, probs = model.detect_language(_audio(wav_path))
    else:
        _segments, info = model.transcribe(wav_path, language=None, beam_size=1)
        probs = getattr(info, "all_language_probs", None) or [(info.language, info.language_probability)]
    spoken = choose_language(probs, langs) if langs else max(probs, key=lambda lp: lp[1])[0]
    if captions and spoken != captions:
        return spoken, "translate" if captions == "en" else "transcribe"
    return spoken, "transcribe"


def _audio(wav_path):
    from faster_whisper.audio import decode_audio
    return decode_audio(wav_path)


def transcribe(media_path, wav_path, ffmpeg, model_size="small.en", words_json=None, log=print,
               language="en", captions=None):
    """-> [(word, start_s, end_s)] for the whole recording; cached as JSON.

    `language` (additive, 11 October 2026, for the new countries' speech clips,
    src/country_clips.py): a Whisper language code, or None to let the model
    detect it (Swiss and Belgian speeches come in more than one language). The
    UK callers keep "en" with the English-only small.en model; any other
    language needs a multilingual model ("small")."""
    if words_json and os.path.exists(words_json):
        return [tuple(w) for w in json.load(open(words_json))]
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", media_path, "-vn", "-ac", "1", "-ar", "16000", wav_path], check=True, stdin=subprocess.DEVNULL)
    model = _model(model_size)
    lang, task = pinned(model, wav_path, language, captions)
    HEARD.update({"language": lang, "translated": task == "translate"})
    segments, _info = model.transcribe(wav_path, word_timestamps=True, language=lang, beam_size=3, task=task)
    words = []
    for s in segments:
        for w in s.words or []:
            words.append((w.word.strip(), float(w.start), float(w.end)))
    if words_json:
        json.dump(words, open(words_json, "w"))
    log("transcribed {0} words".format(len(words)))
    return words


def align(words, passage, min_ratio=0.6):
    """Locate `passage` in the transcript. -> (start_s, end_s, ratio) or None.

    Slides a window of the passage's length (with slack) over the
    transcript tokens and keeps the best difflib ratio; anchors the cut on
    the first and last matched words inside that window."""
    want = tokens(passage)
    if not want:
        return None
    have = [tokens(w)[0] if tokens(w) else "" for w, _a, _b in words]
    n = len(want)
    best = (0.0, None)
    for lo in range(0, max(1, len(have) - n // 2)):
        for extra in (0, n // 8 + 1):
            hi = min(len(have), lo + n + extra)
            ratio = difflib.SequenceMatcher(None, want, have[lo:hi], autojunk=False).ratio()
            if ratio > best[0]:
                best = (ratio, (lo, hi))
    ratio, span = best
    if not span or ratio < min_ratio:
        return None
    lo, hi = span
    sm = difflib.SequenceMatcher(None, want, have[lo:hi], autojunk=False)
    blocks = [b for b in sm.get_matching_blocks() if b.size]
    if not blocks:
        return None
    # Anchor on the matched words, then reach back over a misheard head and
    # forward over a misheard tail by the number of passage words the match
    # did not cover: "It should concern us all that" heard as something else
    # lost the opening; "worth keeping" heard as "safe gorges" lost the close
    # (2026-09-07). Bounded by the transcript.
    first = lo + blocks[0].b - blocks[0].a
    last = lo + blocks[-1].b + blocks[-1].size - 1 + (len(want) - (blocks[-1].a + blocks[-1].size))
    first = max(0, min(first, len(words) - 1))
    last = max(first, min(last, len(words) - 1))
    return words[first][1], words[last][2], ratio


def cut(media_path, start_s, end_s, out_path, ffmpeg, pad_before=0.35, pad_after=0.5):
    from src import avsync          # from a frame start: mid-frame, the sound comes out up to 60 ms early
    ss = avsync.on_frame(ffmpeg, media_path, max(0.0, start_s - pad_before))
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-ss", "%.3f" % ss, "-i", media_path, "-t", "%.2f" % (end_s + pad_after - ss),
                    "-vf", "scale=1024:576,fps=25", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-ar", "48000", "-ac", "2",
                    out_path], check=True, stdin=subprocess.DEVNULL)
    return out_path


def parse_cuts(text):
    """'## Name' headings, each followed by the passage to cut."""
    out = []
    for block in re.split(r"^## ", text, flags=re.M)[1:]:
        name, _, body = block.partition("\n")
        passage = " ".join(body.split())
        if passage:
            out.append((name.strip(), passage))
    return out
