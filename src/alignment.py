"""Prove the footage clock before cutting anything (12 September 2026).

The stream's clock and Hansard's are two different instruments. On 11 September
the estimator that fills Hansard's sparse timestamps ran ten minutes past the next
one, and nineteen clips were cut from the wrong minutes before anyone measured
it. The measurement is cheap -- two 180p probes and two short transcriptions --
so every footage run does it first and writes the offsets into pack.json, and the
DM quotes them. Anchors: the debate's first contribution (the opener is called by
name and begins at a printed timestamp) and its last (the closing words, or the
Question put).

Two bounds (revised 12 Sept 2026, when the check's first live run stopped a cut
on the Second Reading pack it had been written after). Hansard's clock is itself
noisy: a contribution's printed time is the reporter's, and on 11 Sept the opener
was heard 27.7 s after hers while the closer was 10.5 s after his. Those are the
same stream clock read against two rough Hansard times, and the windows absorb
them (25 s fetched ahead, widened forward until the last words are heard). So:
the anchors must agree with EACH OTHER within DRIFT_S (a drifting or wrongly
started stream shows there), and no anchor may sit further than TOLERANCE_S
from Hansard (a wrong event_start shows there). Either failure stops the run:
cutting on wrong clocks makes confident rubbish.
"""

import datetime
import json
import re
import os

from src import socialcut as sc

TOLERANCE_S = 45.0   # any anchor further from Hansard's clock than this: event_start is wrong
DRIFT_S = 20.0       # the anchors' offsets must agree within this: the stream clock runs true
PROBE_S = 90.0
FRESH_HOURS = 12


CANDIDATES = 3       # per end: the first that is heard anchors the check
_CHAIR = re.compile(r"^(The |Madam |Mr |Mrs )?(Deputy )?(Chair|Chairman|Speaker)\b|in the Chair", re.I)


def anchor_candidates(state, speeches, per_end=CANDIDATES):
    """{"opener": [(label, sitting_seconds, first_25_words), ...], "closer": [...]}.

    17 September 2026, Immigration and Asylum Bill committee: the opener was the
    Chair, whose procedural words Hansard tidies past recognition ("We are now
    sitting in public" for a spoken "Before we start hearing from this
    afternoon's witnesses"), and the closer was a question placed by
    interpolation between clocks 50 minutes apart, 90s from where it was heard.
    Both failed and nothing was cut, though Matt Vickers at 14:02:26 was heard
    within seconds. So: the Chair is skipped, contributions Hansard timed itself
    (marked "· clock" in speeches.md) come first, and up to `per_end` candidates
    are offered at each end for measure() to try in turn."""
    from src import speechcut
    rows = [(speechcut._clock_seconds(state, c.get("at")), s["name"], c.get("text") or "", bool(c.get("anchored")))
            for s in speeches if not _CHAIR.search(s["name"] or "")
            for c in (s.get("contributions") or []) if (c.get("words") or 0) >= 60]
    rows = [r for r in rows if r[0] is not None]
    rows.sort(key=lambda r: r[0])
    if not rows:
        return {"opener": [], "closer": []}

    def pick(pool, end):
        # Hansard-timed first, then by nearness to the end; never more than per_end.
        pool = sorted(pool, key=lambda r: (not r[3], r[0] if end == "opener" else -r[0]))[:per_end]
        return [("%s %s at %s" % (end, r[1], _hms(r[0])), r[0], " ".join(r[2].split()[:25])) for r in pool]
    openers = pick(rows[:per_end + 1], "opener")
    closers = pick([r for r in rows[-(per_end + 1):] if r not in rows[:1]], "closer") if len(rows) > 1 else []
    return {"opener": openers, "closer": closers}


CLOCKS = ("timecode", "printed")


def anchor_groups(state, speeches, per_end=CANDIDATES):
    """[(clock, {"opener": [...], "closer": [...]})]: anchors that share one of
    Hansard's clocks first, then the mixed candidates of anchor_candidates().

    22 November 2026, Immigration and Asylum Bill (Report, 17 Nov): Hansard's two
    clocks disagreed by about 50 s in one sitting -- the contributions' own
    Timecodes ran 4-27 s ahead of the footage, the printed quarter-hour
    Timestamps 35-42 s behind. An opener read on one and a closer on the other
    drifted 73 s apart on a stream that kept perfect time, and the check stopped
    the cut. Each clock is consistent with itself, so a pair is taken from one
    clock where the pack records which (" · clock (timecode)" / "(printed)");
    the DRIFT_S bound then measures the stream, not Hansard."""
    from src import speechcut
    groups = []
    for clock in CLOCKS:
        rows = sorted(((speechcut._clock_seconds(state, c.get("at")), s["name"], c.get("text") or "")
                       for s in speeches if not _CHAIR.search(s["name"] or "")
                       for c in (s.get("contributions") or [])
                       if c.get("clock") == clock and (c.get("words") or 0) >= 60), key=lambda r: (r[0] is None, r[0] or 0))
        rows = [r for r in rows if r[0] is not None]
        if len(rows) < 2:
            continue
        head = rows[:per_end]
        tail = [r for r in reversed(rows[-per_end:]) if r not in head] or [rows[-1]]
        cand = lambda end, pool: [("%s %s at %s" % (end, r[1], _hms(r[0])), r[0], " ".join(r[2].split()[:25])) for r in pool]
        groups.append((clock, {"opener": cand("opener", head), "closer": cand("closer", tail)}))
    groups.append(("mixed", anchor_candidates(state, speeches, per_end)))
    return groups


def anchors(state, speeches):
    """[(label, sitting_seconds, first_25_words)]: the preferred opener and closer."""
    c = anchor_candidates(state, speeches)
    return c["opener"][:1] + c["closer"][:1]


def _hms(s):
    return "%d:%02d:%02d" % (int(s // 3600), int(s % 3600 // 60), int(s % 60))


def measure(pack_dir, ff, whisper_model="small.en", probe=None, log=print):
    """Probe each anchor and return [(label, expected_s, heard_s or None, offset_s or None, clock)].

    `probe(manifest, start_s, end_s, out_path) -> [(word, start, end)]` with times in
    sitting seconds; the default fetches 180p by HLS segment and transcribes.
    """
    from src import alignclip, hlsfetch
    state = json.load(open(os.path.join(pack_dir, "pack.json")))
    speeches = sc.parse_speeches(open(os.path.join(pack_dir, "speeches.md"), encoding="utf-8").read())
    hd = os.path.join(pack_dir, "clips", "align")
    os.makedirs(hd, exist_ok=True)

    def default_probe(manifest, a, b, out):
        file_start, _raw = hlsfetch.fetch_window(manifest, a, b, out, ff, height=180, margin=0, log=None)
        words = alignclip.transcribe(out, out + ".wav", ff, model_size=whisper_model, words_json=out + ".words.json", log=lambda *_a: None)
        return [(w, s + file_start, e + file_start) for w, s, e in words]
    probe = probe or default_probe
    heard_at = {}

    def hear(label, at, head):
        """(heard_s or None); each position is probed once however many groups offer it."""
        if at not in heard_at:
            out = os.path.join(hd, "probe-%d.mp4" % int(at))
            try:
                heard_at[at] = probe(state.get("manifest"), max(0.0, at - 30.0), at + PROBE_S, out) or []
            except Exception as exc:                                    # noqa: BLE001
                log("  [align] %s: probe failed: %s" % (label, exc)); heard_at[at] = []
        words = heard_at[at]
        span = sc.word_span(words, head, min_ratio=0.5) if words else None
        got = (words[span[0]][1], span[2]) if span else None
        if got:
            log("  [align] %s: heard %+.1fs from Hansard's clock (match %.2f)" % (label, got[0] - at, got[1]))
        else:
            log("  [align] %s: first words not heard within the probe" % label)
        return got[0] if got else None

    def first_heard(cands):
        for label, at, head in cands:
            heard = hear(label, at, head)
            if heard is not None:
                return (label, at, heard, heard - at)
        return None

    groups = anchor_groups(state, speeches)
    for clock, cands in groups:
        if clock == "mixed":
            break
        log("  [align] anchors on Hansard's %s clock" % clock)
        pair = [first_heard(cands["opener"]), first_heard(cands["closer"])]
        if all(pair):
            return [r + (clock,) for r in pair]
        log("  [align] no %s pair heard at both ends; trying the next" % clock)
    log("  [align] anchors on either clock (mixed)")
    results = []
    for end, cands in groups[-1][1].items():
        found = first_heard(cands)
        if found:
            results.append(found + ("mixed",))
        elif cands:
            results.append((cands[0][0], cands[0][1], None, None, "mixed"))
    return results


def check(pack_dir, ff, whisper_model="small.en", probe=None, log=print, tolerance=TOLERANCE_S, force=False):
    """Measure unless a fresh measurement is on record; raise SystemExit when the
    clocks disagree by more than `tolerance`. Returns the record."""
    path = os.path.join(pack_dir, "pack.json")
    state = json.load(open(path))
    rec = state.get("alignment")
    if rec and not force:
        try:
            age = datetime.datetime.now() - datetime.datetime.fromisoformat(rec["measured_at"])
            if age < datetime.timedelta(hours=FRESH_HOURS) and rec.get("ok"):
                log("  [align] on record: %s" % rec["summary"]); return rec
        except (KeyError, ValueError):
            pass
    results = measure(pack_dir, ff, whisper_model, probe=probe, log=log)
    offsets = [r[3] for r in results if r[3] is not None]
    drift = (max(offsets) - min(offsets)) if len(offsets) > 1 else 0.0
    ok = bool(offsets) and all(abs(o) <= tolerance for o in offsets) and drift <= DRIFT_S
    summary = "; ".join("%s: %s" % (r[0], ("%+.1fs" % r[3]) if r[3] is not None else "not heard") for r in results) or "no anchors"
    if len(offsets) > 1:
        summary += "; drift %.1fs" % drift
    rec = {"measured_at": datetime.datetime.now().isoformat(timespec="seconds"), "ok": ok, "tolerance_s": tolerance, "drift_s": drift,
           "anchors": [{"label": r[0], "expected_s": r[1], "heard_s": r[2], "offset_s": r[3],
                        "clock": r[4] if len(r) > 4 else None} for r in results], "summary": summary}
    state["alignment"] = rec
    json.dump(state, open(path, "w"), indent=1)
    if not ok:
        raise SystemExit("footage clock check FAILED (%s). An anchor is more than %.0fs from Hansard's clock, or the two "
                         "anchors drift apart by more than %.0fs; nothing was cut. Rebuild the pack (tools/debate_pack.py) "
                         "or check event_start in pack.json." % (summary, tolerance, DRIFT_S))
    return rec
