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

After the render, check_centred() samples each cropped file and confirms a face sits near its horizontal
centre; a shape that fails is rendered again as the whole picture over a blurred copy of itself (wide_fill),
which still fills the frame and cuts no one off, and the fallback is logged.

Off the Mac (no swiftc), or when anything here fails, the crop is the centre, as before.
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
CENTRED_SHARE = 0.6      # ... in at least this share of the sampled frames that show a face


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


def sample(ff, inputs, folder, prefilter="", fps=SAMPLE_FPS):
    """Frames of the picture as it reaches the crop: `inputs` are ffmpeg's input arguments (with -ss/-t),
    `prefilter` the chain that makes the 1920x1080 frame. Writes the frames (JPEG, for the face finder) and,
    alongside, a 64x36 grey thumbnail of each (raw bytes, for finding the cuts with no imaging library).
    Returns the frame files in order."""
    chain = (prefilter + "," if prefilter else "") + "fps=%g" % fps
    graph = ("[0:v]%s,split[sp_a][sp_b];[sp_a]scale=%d:%d[sp_jpg];[sp_b]scale=%d:%d:flags=area,format=gray[sp_th]"
             % (chain, SAMPLE_W, SAMPLE_H, THUMB_W, THUMB_H))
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


def speaker_x(frames, crop_share):
    """The crop centre (share of the width) for one shot's frames, or None when the shot shows no face."""
    ts = tracks(frames)
    if not ts:
        return None
    widest = max(statistics.mean(t["w"]) for t in ts) or 1.0
    scored = sorted(((score(t, len(frames), widest), t) for t in ts), key=lambda st: -st[0][0])
    steady = [(s, t) for s, t in scored if s[1] >= MIN_SEEN] or scored
    # A close shot is framed on whoever is speaking. A neighbour at its edge can out-score them: a hand over the
    # mouth reads as lips moving (Baroness Prentis's question, the conversion practices committee, 16 December 2026).
    if widest >= CLOSE_W and len(steady) > 1:
        off = lambda st: abs(statistics.median(st[1]["x"]) - 0.5)
        middle = [st for st in steady if off(st) <= MIDDLE and statistics.mean(st[1]["w"]) >= 0.7 * widest]
        if len(middle) == 1 and all(off(st) > ASIDE or statistics.mean(st[1]["w"]) < 0.7 * widest
                                    for st in steady if st is not middle[0]):
            return statistics.median(middle[0][1]["x"])
    (best, _seen), t = steady[0]
    runner = steady[1][0][0] if len(steady) > 1 else 0.0
    if best > 0 and best >= CLEAR_LEAD * runner:
        return statistics.median(t["x"])
    # no one face stands out: the faces the crop can hold, centred; else the largest face
    xs = [statistics.median(t["x"]) for _s, t in steady]
    if max(xs) - min(xs) <= crop_share * 0.9:
        return (max(xs) + min(xs)) / 2.0
    return statistics.median(max(steady, key=lambda st: statistics.mean(st[1]["w"]))[1]["x"])


def opening(faces_by_frame, starts, fps=SAMPLE_FPS):
    """Seconds of the clip's opening shots in which no face is found (a wide shot of the whole room), 0.0 when it
    opens on a face or never shows one. There is no one to centre, and a crop showed the backs of chairs (16
    December 2026), so the narrow shapes show the whole picture over a blurred copy of itself until the first face."""
    n = len(faces_by_frame)
    for a, b in zip(starts, list(starts[1:]) + [n]):
        if sum(1 for f in faces_by_frame[a:b] if f) >= MIN_SEEN * max(1, b - a):
            return round(a / float(fps), 2) if a / float(fps) >= MIN_SHOT_S else 0.0
    return 0.0


def open_wide(shape, width, height, seconds, tag):
    """The crop chain `shape`, with the whole picture (wide_fill) in its place for the first `seconds`."""
    if not seconds:
        return shape
    return ("split[%s_w][%s_c];[%s_w]%s[%s_wide];[%s_c]%s[%s_crop];[%s_crop][%s_wide]overlay=enable='lt(t,%.2f)',setsar=1"
            % (tag, tag, tag, wide_fill(width, height, tag + "o"), tag, tag, shape, tag, tag, tag, seconds))


def plan(faces_by_frame, starts, crop_share, fps=SAMPLE_FPS):
    """[(start second, centre share)] a shot, merged where the centre doesn't move and short shots folded
    into their neighbour."""
    n = len(faces_by_frame)
    bounds = list(starts) + [n]
    shots = []
    for a, b in zip(bounds, bounds[1:]):
        if b <= a:
            continue
        x = speaker_x(faces_by_frame[a:b], crop_share) if (b - a) / float(fps) >= MIN_SHOT_S else None
        shots.append([a / float(fps), x])
    # a shot with no answer takes the one before it (or after it, at the start); all None: centre
    known = [x for _t, x in shots if x is not None]
    if not known:
        return [(0.0, 0.5)]
    last = known[0]
    for s in shots:
        if s[1] is None:
            s[1] = last
        last = s[1]
    out = []
    for t, x in shots:
        if out and abs(out[-1][1] - x) < 0.05:
            continue
        out.append((round(t, 2), round(x, 4)))
    out[0] = (0.0, out[0][1])
    return out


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


def find(ff, inputs, prefilter="", crop_share=0.45, log=print, keep=None, opens=None):
    """The crop plan for a clip: [(start second, centre share)], [(0, 0.5)] when faces can't be found. `opens`: a
    list that is given the seconds before the first face (see opening)."""
    exe = helper(log)
    if not exe:
        return [(0.0, 0.5)]
    folder = keep or tempfile.mkdtemp(prefix="speakercrop-")
    try:
        paths = sample(ff, inputs, folder, prefilter)
        if not paths:
            return [(0.0, 0.5)]
        faces = detect(folder, exe)
        frames = [faces.get(os.path.basename(p), []) for p in paths]
        starts = cut_points(paths)
        segments = plan(frames, starts, crop_share)
        first = opening(frames, starts) if opens is not None else 0.0
        if first or len(segments) > 1:
            times = exact_cuts(every_frame(ff, inputs, prefilter), [first] + [t for t, _x in segments])
            first, segments = times[0], [(t, x) for t, (_t, x) in zip(times[1:], segments)]
        if opens is not None:
            opens.append(first)
        log("  speaker crop: %d shot%s, centres %s" % (len(segments), "" if len(segments) == 1 else "s",
                                                       ", ".join("%.2f" % x for _t, x in segments[:8])))
        return segments
    except Exception as e:                                      # noqa: BLE001 - a centre crop, not no clip
        log("  speaker crop: %s; centre crop" % e)
        return [(0.0, 0.5)]
    finally:
        if not keep:
            shutil.rmtree(folder, ignore_errors=True)


# ---------------------------------------------------------------- the check after the render

def centred_share(frames, band=CENTRED):
    """Of the frames that show a face, the share with a face centred within `band` of the width; None when
    no frame shows a face."""
    with_face = [fs for fs in frames if fs]
    if not with_face:
        return None
    return sum(1 for fs in with_face if any(abs(f["x"] - 0.5) <= band for f in fs)) / float(len(with_face))


def check_centred(ff, path, log=print, fps=1):
    """True when a rendered shape keeps a face near its centre (or shows no face to judge by, or faces can't
    be found here); False when faces are seen but none centred."""
    exe = helper(log)
    if not exe:
        return True
    folder = tempfile.mkdtemp(prefix="speakercheck-")
    try:
        subprocess.run([ff, "-y", "-loglevel", "error", "-i", path, "-vf", "fps=%g,scale=360:-2" % fps, "-an",
                        "-q:v", "4", os.path.join(folder, "%05d.jpg")], check=True, capture_output=True,
                       timeout=600, stdin=subprocess.DEVNULL)
        faces = detect(folder, exe)
        share = centred_share([faces[k] for k in sorted(faces)])
        return share is None or share >= CENTRED_SHARE
    except Exception as e:                                      # noqa: BLE001
        log("  speaker check: %s; not checked" % e)
        return True
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def wide_fill(width, height, tag="w"):
    """ffmpeg chain: the whole picture across the frame's width over a blurred, filled copy of itself: it
    fills the frame and cuts no one off (the fallback when the crop can't centre the speaker)."""
    return ("split[%s_a][%s_b];[%s_a]scale=%d:%d:force_original_aspect_ratio=increase:flags=bilinear,"
            "crop=%d:%d,gblur=sigma=40,eq=brightness=-0.08[%s_bg];[%s_b]scale=%d:-2:flags=lanczos[%s_fg];"
            "[%s_bg][%s_fg]overlay=(W-w)/2:(H-h)/2,setsar=1"
            % (tag, tag, tag, width, height, width, height, tag, tag, width, tag, tag, tag))


# ---------------------------------------------------------------- the content engine's single-shape cuts

AUTO = ("", "none", "centre", "center", "auto")


def crop_x_for(ff, path, spec=None, crop_w=608, frame_w=1920, log=print):
    """crop's x for a cut of `path` (a 1920x1080 part): the speaker's centre shot by shot, unless an editor
    named a position (`spec` "left", "right" or a pixel x, socialcut.crop_x), which stands."""
    if str(spec or "").strip().lower() not in AUTO:
        from src import socialcut as sc
        return "%d" % sc.crop_x(spec, frame_w=frame_w, crop_w=crop_w)
    return x_expr(find(ff, ["-i", path], crop_share=crop_w / float(frame_w), log=log), crop_w, frame_w)


def recheck(ff, out, wider, log=print):
    """After a cropped cut: when no face sits near its centre, `wider()` cuts it again with wide_fill, and it
    is logged. True when it did."""
    if check_centred(ff, out, log=log):
        return False
    log("  speaker check: no face near the centre of %s; cutting it again as the whole picture over a blur"
        % os.path.basename(out))
    wider()
    return True
