"""Keep the speaker in the centre of every cropped shape (Chris, 5 December 2026: "We should always ensure the
speaker is centre"; on the UN Security Council clip, "The latest UK clip needs a better crop").

A fixed centre crop of a wide shot can land on empty seats with the speaker cut off at the edge. So, before a
clip is rendered, its picture is sampled a few times a second and the faces in each frame are found (Apple's
Vision framework, through tools/faces.swift, compiled once on the Mac). The picture is split into shots where
it changes at a cut; in each shot the faces are followed across frames, and the speaker is the face whose lips
move most (inner-lip opening, how much it varies and how wide it is on average), weighed by how often it is
seen and its size. Each shot gets one crop centre, the speaker's median position: it changes only at a cut, so
it never drifts or jitters. A shot too short to judge keeps its neighbour's centre. When no one face stands
out, the crop centres the faces it can hold, else the largest face; with no face at all, the centre.

After the render every cropped file is checked (Chris, 16 December 2026: "Work that face check into all video
editing across all projects"): in each shot, frames at its start, middle and end must show the speaker's own
face near the centre. A shot that fails is looked at again more finely and re-cropped; one that still fails, and
a wide shot with no clear speaker, shows the whole picture over a blurred copy of itself (wide_fill), and the
clip's reply or report says "Framing unchecked" with the times: never silently. Cuts already start and end on
the words asked for, so a faceless shot is not trimmed off: that would lose what is said over it.

Off the Mac (no swiftc), or when anything here fails, the crop is the centre, and the note says the check
couldn't run. Every cutter comes through here: tools/live_clip.py (live, James Bot, files, supercuts, the content
engine), src/socialcut.py, src/speechcut.py, src/country_clips.py; tools/face_check.py checks any finished video.
"""

from __future__ import annotations

import glob
import hashlib
import json
import os
import shutil
import statistics
import subprocess
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SWIFT = os.path.join(HERE, "tools", "faces.swift")
CACHE = os.path.join(HERE, "data", "cache")
SAMPLE_FPS = 4
SAMPLE_W, SAMPLE_H = 640, 360
CUT_DIFF = 28.0          # mean grey-level change (0-255, 64x36 thumbnails) that marks a cut
SAME_FACE = 0.06         # the same face moves less than this share of the width between samples
MIN_SHOT_S = 1.0         # shorter shots keep the neighbouring shot's centre
CLEAR_LEAD = 1.4         # the speaker's score must beat the next face's by this much to be sure
MIN_SEEN = 0.3           # a face seen in under this share of a shot's frames is a passer-by
CLOSE_W = 0.1            # a shot whose widest face is this share of the width is a close one ...
MIDDLE, ASIDE = 0.15, 0.25   # ... where the operator has put the speaker within MIDDLE of the centre, others past ASIDE
CENTRED = 0.2            # check: a face within this share of the frame's width from its centre
ROOM_W = 0.05            # no clear speaker and no face this wide: a shot of the room, not of a speaker
TINY_W = 0.02            # a face under this share of the width is never the subject of the shot
CHECK_FPS = 5
CHECK_REACH = 0.6        # seconds either side of a checked moment in which the face may be found (heads go down)
CHECK_MIN_S = 0.5        # shots shorter than this are not checked
PIECE_S = 2.0            # the second look: long shots judged in pieces this long (a pan, or a soft cut missed)


# ---------------------------------------------------------------- finding faces

def helper(log=print):
    """Path to the compiled face finder, compiling tools/faces.swift on first use; None off the Mac."""
    if os.environ.get("SPEAKERCROP") == "off":
        return None
    swiftc = shutil.which("swiftc")
    if not swiftc or not os.path.exists(SWIFT):
        return None
    digest = hashlib.sha1(open(SWIFT, "rb").read()).hexdigest()[:12]
    exe = os.path.join(CACHE, "faces-%s" % digest)
    if os.path.exists(exe):
        return exe
    os.makedirs(CACHE, exist_ok=True)
    tmp = exe + ".%d.tmp" % os.getpid()
    try:
        subprocess.run([swiftc, "-O", SWIFT, "-o", tmp], check=True, capture_output=True, timeout=300,
                       stdin=subprocess.DEVNULL)
        os.replace(tmp, exe)
    except (OSError, subprocess.SubprocessError) as e:
        log("  speaker crop: couldn't build the face finder (%s); centre crop" % e)
        return None
    return exe


def detect(folder, exe):
    """{frame file: [face]} for the frames in `folder` (faces as tools/faces.swift reports them)."""
    out = subprocess.run([exe, folder], capture_output=True, text=True, timeout=600, stdin=subprocess.DEVNULL,
                         check=True).stdout
    return json.loads(out or "{}")


THUMB_W, THUMB_H = 64, 36
THUMBS = "thumbs.gray"


def sample(ff, inputs, folder, prefilter="", fps=SAMPLE_FPS, size=(SAMPLE_W, SAMPLE_H)):
    """Frames of the picture as it reaches the crop: `inputs` are ffmpeg's input arguments (with -ss/-t),
    `prefilter` the chain that makes the 1920x1080 frame. Writes the frames (JPEG, for the face finder) and,
    alongside, a 64x36 grey thumbnail of each (raw bytes, for finding the cuts with no imaging library).
    Returns the frame files in order."""
    chain = (prefilter + "," if prefilter else "") + "fps=%g" % fps
    graph = ("[0:v]%s,split[sp_a][sp_b];[sp_a]scale=%d:%d[sp_jpg];[sp_b]scale=%d:%d:flags=area,format=gray[sp_th]"
             % (chain, size[0], size[1], THUMB_W, THUMB_H))
    subprocess.run([ff, "-y", "-loglevel", "error"] + inputs
                   + ["-filter_complex", graph, "-map", "[sp_jpg]", "-an", "-q:v", "4",
                      os.path.join(folder, "%05d.jpg"), "-map", "[sp_th]", "-an", "-f", "rawvideo",
                      os.path.join(folder, THUMBS)],
                   check=True, capture_output=True, timeout=900, stdin=subprocess.DEVNULL)
    return sorted(glob.glob(os.path.join(folder, "*.jpg")))


def cut_points(paths, threshold=CUT_DIFF):
    """Indices of the frames that open a new shot (always 0): where the mean grey-level change between
    one thumbnail and the next passes `threshold` (thumbs.gray beside the frames)."""
    if not paths:
        return [0]
    raw = open(os.path.join(os.path.dirname(paths[0]), THUMBS), "rb").read()
    size = THUMB_W * THUMB_H
    starts = [0]
    for i in range(1, min(len(paths), len(raw) // size)):
        a, b = raw[(i - 1) * size:i * size], raw[i * size:(i + 1) * size]
        if sum(abs(x - y) for x, y in zip(a, b)) / float(size) > threshold:
            starts.append(i)
    return starts


OUT_FPS = 25             # the rendered clip's frames


def exact_cuts(raw, times, fps=OUT_FPS, reach=0.4):
    """Each of `times` (a cut, known to the nearest sample) moved to the frame that opens the new shot: the largest
    change within `reach` seconds, in `raw`, a 64x36 grey thumbnail of every frame. Four samples a second left the
    crop up to a quarter of a second behind the cut, a flash of the new shot in the old one's framing (16 December 2026)."""
    size, out = THUMB_W * THUMB_H, []
    n = len(raw) // size
    for t in times:
        lo, hi = max(1, int((t - reach) * fps)), min(n, int((t + reach) * fps) + 1)
        steps = [(sum(abs(x - y) for x, y in zip(raw[(i - 1) * size:i * size], raw[i * size:(i + 1) * size])) / float(size), i)
                 for i in range(lo, hi)]
        best = max(steps, default=(0.0, 0))
        # half a frame early, so the switch is never a frame late by rounding
        out.append(round((best[1] - 0.5) / fps, 3) if t > 0 and best[0] > CUT_DIFF / 2 else t)
    return out


def every_frame(ff, inputs, prefilter=""):
    """The thumbnails exact_cuts reads, one for each frame of the clip."""
    chain = (prefilter + "," if prefilter else "") + "fps=%d,scale=%d:%d:flags=area,format=gray" % (OUT_FPS, THUMB_W, THUMB_H)
    return subprocess.run([ff, "-loglevel", "error"] + inputs + ["-vf", chain, "-an", "-f", "rawvideo", "-"], check=True,
                          capture_output=True, timeout=900, stdin=subprocess.DEVNULL).stdout


# ---------------------------------------------------------------- choosing the speaker

def tracks(frames):
    """Faces followed across one shot's frames ([[face]]) -> [{"x": [..], "w": [..], "mouth": [..]}]."""
    out = []
    for faces in frames:
        taken = set()
        for f in sorted(faces, key=lambda f: -f.get("w", 0)):
            near = [(abs(t["x"][-1] - f["x"]), n) for n, t in enumerate(out)
                    if n not in taken and abs(t["x"][-1] - f["x"]) < SAME_FACE]
            if near:
                n = min(near)[1]
            else:
                out.append({"x": [], "w": [], "mouth": []})
                n = len(out) - 1
            taken.add(n)
            out[n]["x"].append(f["x"])
            out[n]["w"].append(f.get("w", 0.0))
            if f.get("mouth", -1) >= 0:
                out[n]["mouth"].append(f["mouth"])
    return out


def score(track, frames_n, widest):
    """How likely this face is the one speaking: lips that move, seen often, near the camera."""
    seen = len(track["x"]) / float(max(1, frames_n))
    m = track["mouth"]
    moving = (statistics.pstdev(m) + 0.3 * statistics.mean(m)) if len(m) >= 2 else 0.0
    size = (statistics.mean(track["w"]) / widest) ** 0.5 if widest else 1.0
    return seen * moving * size, seen


def speaker(frames, crop_share):
    """Who to centre in one shot's frames -> {"x": centre (share of the width) or None, "w": their face's width,
    "sure": one face is clearly the speaker, "room": a shot of the room with no clear speaker}."""
    ts = tracks(frames)
    if not ts:
        return {"x": None, "w": 0.0, "sure": False, "room": True}
    width, centre = (lambda t: statistics.mean(t["w"])), (lambda t: statistics.median(t["x"]))
    widest = max(width(t) for t in ts) or 1.0
    scored = sorted(((score(t, len(frames), widest), t) for t in ts), key=lambda st: -st[0][0])
    often = [(s, t) for s, t in scored if s[1] >= MIN_SEEN]
    steady = often or scored

    def found(t):
        small = width(t) < TINY_W
        return {"x": centre(t), "w": width(t), "sure": bool(often) and not small, "room": not often or small}
    # A close shot is framed on whoever is speaking. A neighbour at its edge can out-score them: a hand over the
    # mouth reads as lips moving (Baroness Prentis's question, the conversion practices committee, 16 December 2026).
    if widest >= CLOSE_W and len(steady) > 1:
        near = [t for _s, t in steady if width(t) >= 0.7 * widest]
        middle = [t for t in near if abs(centre(t) - 0.5) <= MIDDLE]
        if len(middle) == 1 and all(abs(centre(t) - 0.5) > ASIDE for t in near if t is not middle[0]):
            return found(middle[0])
    (best, _seen), t = steady[0]
    if len(steady) == 1 or (best > 0 and best >= CLEAR_LEAD * steady[1][0][0]):
        return found(t)
    # no one face stands out: the faces the crop can hold, centred; else the largest face
    xs = [centre(t) for _s, t in steady]
    x = ((max(xs) + min(xs)) / 2.0 if max(xs) - min(xs) <= crop_share * 0.9
         else centre(max((t for _s, t in steady), key=width)))
    return {"x": x, "w": widest, "sure": False, "room": not often or widest < ROOM_W}


def speaker_x(frames, crop_share):
    """The crop centre (share of the width) for one shot's frames, or None when the shot shows no face."""
    return speaker(frames, crop_share)["x"]


def shots_of(faces_by_frame, starts, crop_share, fps=SAMPLE_FPS, pieces=None):
    """One entry a shot, in order: {"start", "end" (seconds), "x", "w", "sure", "room"}. A shot too short to judge
    takes its neighbour's centre. `pieces`: judge long shots in stretches of this many seconds, joined again
    where the speaker hasn't moved."""
    n = len(faces_by_frame)
    out = []
    for a, b in zip(starts, list(starts[1:]) + [n]):
        if b <= a:
            continue
        step = int(pieces * fps) if pieces else 0
        edges = list(range(a, b - step + 1, step)) if step and b - a >= 2 * step else [a]
        own = []
        for i, j in zip(edges, edges[1:] + [b]):
            got = speaker(faces_by_frame[i:j], crop_share)
            if (j - i) / float(fps) < MIN_SHOT_S and not (j - i >= 2 and got["sure"]):
                got = {"x": None, "w": 0.0, "sure": False, "room": False, "short": True}
            got.update(start=round(i / float(fps), 2), end=round(j / float(fps), 2))
            last = own[-1] if own else None
            if last and last["room"] == got["room"] and last["sure"] == got["sure"] and (
                    got["room"] or abs(last["x"] - got["x"]) < 0.08):
                last["end"] = got["end"]
            else:
                own.append(got)
        out += own
    return out


def segments(shots):
    """[(start second, centre share)], the crop for `shots`: merged where the centre doesn't move; a shot with no
    answer takes the one before it (or after it, at the start); none at all: the centre."""
    known = [s["x"] for s in shots if s["x"] is not None and not s["room"]] or [
        s["x"] for s in shots if s["x"] is not None]
    if not known:
        return [(0.0, 0.5)]
    last, out = known[0], []
    for s in shots:
        x = last if s["x"] is None or s["room"] else s["x"]
        last = x
        if not out or abs(out[-1][1] - x) >= 0.05:
            out.append((s["start"], round(x, 4)))
    out[0] = (0.0, out[0][1])
    return out


def plan(faces_by_frame, starts, crop_share, fps=SAMPLE_FPS):
    """The crop for a clip's faces: segments() of its shots."""
    return segments(shots_of(faces_by_frame, starts, crop_share, fps))


# ---------------------------------------------------------------- the crop

def left_edge(centre, crop_w, frame_w=1920):
    return int(max(0, min(frame_w - crop_w, round(frame_w * centre - crop_w / 2.0))) // 2 * 2)


def x_expr(segments, crop_w, frame_w=1920):
    """ffmpeg crop's x for the plan: a number for one shot, else a quoted step function of t."""
    edges = [(t, left_edge(x, crop_w, frame_w)) for t, x in segments]
    if len(edges) == 1:
        return "%d" % edges[0][1]
    expr = "%d" % edges[-1][1]
    for (t_next, _x), (_t, x) in reversed(list(zip(edges[1:], edges[:-1]))):
        expr = "if(lt(t,%.2f),%d,%s)" % (t_next, x, expr)
    return "'%s'" % expr


def look(ff, inputs, prefilter="", crop_share=0.45, log=print, closer=False, size=(SAMPLE_W, SAMPLE_H)):
    """The clip's shots and who to centre in each (shots_of), each starting on the cut's own frame; None when the
    faces can't be looked for. `closer`: the second look, for a crop that failed its check: softer cuts count, and
    long shots are judged in pieces."""
    exe = helper(log)
    if not exe:
        return None
    folder = tempfile.mkdtemp(prefix="speakercrop-")
    try:
        paths = sample(ff, inputs, folder, prefilter, size=size)
        if not paths:
            return None
        faces = detect(folder, exe)
        frames = [faces.get(os.path.basename(p), []) for p in paths]
        shots = shots_of(frames, cut_points(paths, CUT_DIFF / 2 if closer else CUT_DIFF), crop_share,
                         pieces=PIECE_S if closer else None)
        if len(shots) > 1:
            for s, t in zip(shots, exact_cuts(every_frame(ff, inputs, prefilter), [s["start"] for s in shots])):
                s["start"] = t
            for s, after in zip(shots, shots[1:]):
                s["end"] = after["start"]
        log("  speaker crop: %d shot%s, centres %s" % (len(shots), "" if len(shots) == 1 else "s", ", ".join(
            "room" if s["room"] else "-" if s["x"] is None else "%.2f%s" % (s["x"], "" if s["sure"] else "?")
            for s in shots[:8])))
        return shots
    except Exception as e:                                      # noqa: BLE001 - a centre crop, not no clip
        log("  speaker crop: %s; centre crop" % e)
        return None
    finally:
        shutil.rmtree(folder, ignore_errors=True)


# ---------------------------------------------------------------- the check after the render

def moments(shot):
    """The start, middle and end of a shot, in seconds, clear of the cuts."""
    a = shot["start"] + 0.2
    b = max(a, shot["end"] - 0.3)
    return (a, (a + b) / 2.0, b)


def shot_centred(shot, frames, crop_share, fps=CHECK_FPS):
    """Does the cropped picture keep this shot's speaker near its centre? `frames`: the faces in each frame of the
    rendered file, `fps` a second. At the start, middle and end, a face the speaker's size must be near the
    centre; a moment when their face isn't found (head down) is passed over, unless that is all three."""
    want = shot["w"] / crop_share
    seen = 0
    for t in moments(shot):
        lo, hi = max(t - CHECK_REACH, shot["start"] + 0.1), min(t + CHECK_REACH, shot["end"] - 0.1)
        theirs = [f for i in range(max(0, int(round(lo * fps))), min(len(frames), int(round(hi * fps)) + 1))
                  for f in frames[i] if 0.5 * want <= f.get("w", 0) <= 1.8 * want]
        if not theirs:
            continue
        seen += 1
        if not any(abs(f["x"] - 0.5) <= CENTRED for f in theirs):
            return False
    return seen > 0


def check(ff, path, shots, crop_share, skip=(), log=print):
    """The shots (their places in `shots`) whose speaker isn't centred in the cropped file `path`; None when the
    file couldn't be checked. Only shots with a clear speaker are judged; `skip`: those shown whole."""
    todo = [i for i, s in enumerate(shots) if s["sure"] and not s["room"] and i not in skip
            and s["end"] - s["start"] >= CHECK_MIN_S]
    if not todo:
        return set()
    exe = helper(log)
    if not exe:
        return None
    folder = tempfile.mkdtemp(prefix="speakercheck-")
    try:
        subprocess.run([ff, "-y", "-loglevel", "error", "-i", path, "-vf", "fps=%g,scale=480:-2" % CHECK_FPS, "-an",
                        "-q:v", "4", os.path.join(folder, "%05d.jpg")], check=True, capture_output=True,
                       timeout=600, stdin=subprocess.DEVNULL)
        faces = detect(folder, exe)
        frames = [faces[k] for k in sorted(faces)]
        return {i for i in todo if not shot_centred(shots[i], frames, crop_share)}
    except Exception as e:                                      # noqa: BLE001
        log("  speaker check: %s; not checked" % e)
        return None
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def _spans(shots):
    """"0:00 to 0:05 and 0:12 to 0:20" for these shots, touching ones joined."""
    joined = []
    for s in shots:
        if joined and s["start"] - joined[-1][1] < 0.1:
            joined[-1][1] = s["end"]
        else:
            joined.append([s["start"], s["end"]])
    clock = lambda t: "%d:%02d" % divmod(int(t), 60)                                        # noqa: E731
    said = ["%s to %s" % (clock(a), clock(max(b + 0.5, a + 1))) for a, b in joined]
    if len(said) > 4:
        said = said[:3] + ["%d more places" % (len(said) - 3)]
    return said[0] if len(said) == 1 else ", ".join(said[:-1]) + " and " + said[-1]


def note(shots, failed=(), fixed=True):
    """What the clip's reply or report must say, "" when every speaker is centred. `failed`: the shots whose crop
    couldn't be put right; `fixed`: those show the whole picture instead."""
    if shots is None:
        return "Framing unchecked: the face check couldn't run on this clip"
    seen = [(i, s) for i, s in enumerate(shots) if s["end"] - s["start"] >= CHECK_MIN_S]
    whole = ", so it shows the whole picture" if fixed else ""
    parts = []
    for group, why in (([s for i, s in seen if s["room"]], "no clear speaker in shot" + whole),
                       ([s for i, s in seen if i in failed and not s["room"]],
                        "the speaker's face wouldn't stay in the centre" + whole),
                       ([s for i, s in seen if not s["room"] and not s["sure"] and not s.get("short")
                         and i not in failed], "several faces, and I couldn't tell who was speaking")):
        if group:
            parts.append("%s (%s)" % (_spans(group), why))
    return "Framing unchecked: " + "; ".join(parts) if parts else ""


def wide_fill(width, height, tag="w"):
    """ffmpeg chain: the whole picture across the frame's width over a blurred, filled copy of itself: it
    fills the frame and cuts no one off (the fallback when the crop can't centre the speaker)."""
    return ("split[%s_a][%s_b];[%s_a]scale=%d:%d:force_original_aspect_ratio=increase:flags=bilinear,"
            "crop=%d:%d,gblur=sigma=40,eq=brightness=-0.08[%s_bg];[%s_b]scale=%d:-2:flags=lanczos[%s_fg];"
            "[%s_bg][%s_fg]overlay=(W-w)/2:(H-h)/2,setsar=1"
            % (tag, tag, tag, width, height, width, height, tag, tag, width, tag, tag, tag))


def windows(shots, failed=()):
    """[(from, to)] seconds to show whole: shots of the room, and those whose crop failed its check."""
    out = []
    for i, s in enumerate(shots or []):
        if s["room"] or i in failed:
            if out and s["start"] - out[-1][1] < 0.1:
                out[-1] = (out[-1][0], s["end"])
            else:
                out.append((s["start"], s["end"]))
    return out


def with_whole(shape, width, height, spans, tag):
    """The crop chain `shape`, with the whole picture (wide_fill) in its place during `spans`."""
    if not spans:
        return shape
    when = "+".join("between(t,%.2f,%.2f)" % (a, b - 0.01) for a, b in spans)
    return ("split[%s_w][%s_c];[%s_w]%s[%s_wide];[%s_c]%s[%s_crop];[%s_crop][%s_wide]overlay=enable='%s',setsar=1"
            % (tag, tag, tag, wide_fill(width, height, tag + "o"), tag, tag, shape, tag, tag, tag, when))


# ---------------------------------------------------------------- single-shape cuts (socialcut, speechcut, country_clips)

AUTO = ("", "none", "centre", "center", "auto")


def framed(ff, part, out, render, crop_w, size, spec=None, frame_w=1920, log=print):
    """Cut `part` (a 1920x1080 file) to one cropped shape, checked: `render(geometry)` writes `out` through that
    ffmpeg chain. The speaker's centre shot by shot, unless an editor named a position (`spec` "left", "right" or
    a pixel x, socialcut.crop_x), which stands and is only checked. -> (the geometry used, the note, "" if fine)."""
    width, height = size
    share = crop_w / float(frame_w)

    def geometry(shots, failed=()):
        chain = "crop=%d:1080:%s:0,scale=%d:%d:flags=lanczos,setsar=1" % (
            crop_w, x_expr(segments(shots or []), crop_w, frame_w), width, height)
        return with_whole(chain, width, height, windows(shots, failed), "fr")
    shots = look(ff, ["-i", part], crop_share=share, log=log)
    if str(spec or "").strip().lower() not in AUTO:
        from src import socialcut as sc
        geo = "crop=%d:1080:%d:0,scale=%d:%d:flags=lanczos,setsar=1" % (
            crop_w, sc.crop_x(spec, frame_w=frame_w, crop_w=crop_w), width, height)
        render(geo)
        bad = check(ff, out, shots, share, log=log) if shots else None
        return geo, note(shots if bad is not None else None, bad or (), fixed=False)
    geo = geometry(shots)
    render(geo)
    bad = check(ff, out, shots, share, log=log) if shots else None
    if bad:
        log("  speaker check: the speaker is off centre in %s; looking closer and cutting it again"
            % os.path.basename(out))
        closer = look(ff, ["-i", part], crop_share=share, log=log, closer=True)
        if closer:
            shots, geo = closer, geometry(closer)
            render(geo)
            bad = check(ff, out, shots, share, log=log)
        if bad:
            geo = geometry(shots, bad)
            render(geo)
    said = note(shots if bad is not None else None, bad or ())
    if said:
        log("  " + said)
    return geo, said


# ---------------------------------------------------------------- any finished video

def verify(ff, path, width, height, log=print):
    """The note for a video already cut, however it was cut ("" when every speaker is centred): its own shots,
    and where the speaker sits in each (tools/face_check.py, tools/broadcast_reframe.py)."""
    scale = 640.0 / max(width, height)
    shots = look(ff, ["-i", path], crop_share=1.0, log=log,
                 size=(int(width * scale) // 2 * 2, int(height * scale) // 2 * 2))
    if not shots:
        return note(None)
    return note(shots, {i for i, s in enumerate(shots) if s["sure"] and abs(s["x"] - 0.5) > CENTRED}, fixed=False)
