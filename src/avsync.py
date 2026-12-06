"""Cut points on the picture's own frame grid, so a cut never starts mid-frame.

Measured on flash-and-beep footage (3 December 2026, after Chris's "lips and
voice aren't synced too well"): a cut whose start falls between two frames
comes out with the sound up to 60 ms early when made with an input `-ss`, or up
to 40 ms late when made with a trim filter, because the picture's first frame
is rounded one way and the sound is not. On a frame start both methods are in
sync to within the measure (under 20 ms). Every cut that seeks into a file
moves its start onto that file's frames with `on_frame` first.
"""

import os
import subprocess

DEFAULT_FRAME = 0.04          # 25 fps: Parliament TV, Oireachtas TV, our renders


def _input(path, user_agent=None):
    """ffmpeg's input arguments for a file or URL; a site whose fetches carry our own user agent gets it."""
    return (["-user_agent", user_agent] if user_agent and "://" in path else []) + ["-i", path]


def system_ffmpeg(ff):
    """The system's ffmpeg (Homebrew's on the Mini) when there is one, else `ff`.

    5 December 2026: the lane's bundled ffmpeg 7.1 cut an empty file from the Council of the EU's HLS (its
    playlists are byte ranges into one fragmented MP4): with -copyts its seek and the trim on the source's
    timestamps never met, after reading for four minutes. Homebrew's ffmpeg 9 cut the same stretch in 15 s."""
    import shutil
    for p in ("/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg", shutil.which("ffmpeg")):
        if p and os.path.exists(p):
            return p
    return ff


def _first_packets(ff, path, stream, n, user_agent=None):
    """[(pts seconds, duration seconds)] of a stream's first packets, no decoding."""
    try:
        out = subprocess.run([ff, "-v", "error"] + _input(path, user_agent) + ["-map", "0:%s:0" % stream, "-c", "copy",
                              "-frames:%s" % stream, str(n), "-f", "framemd5", "-"],
                             capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    tb, rows = None, []
    for line in out.splitlines():
        if line.startswith("#tb 0:"):
            num, den = line.split(":", 1)[1].strip().split("/")
            tb = int(num) / float(den)
        elif not line.startswith("#"):
            f = [x.strip() for x in line.split(",")]
            if tb and len(f) >= 4 and f[2].lstrip("-").isdigit() and f[3].isdigit():
                rows.append((int(f[2]) * tb, int(f[3]) * tb))
    return rows


def frame_grid(ff, path, probe_packets=12):
    """(where the picture's first frame falls, seconds from the file's start;
    one frame's length), read from the first packets without decoding.
    (0.0, DEFAULT_FRAME) when unreadable.

    The file's start is ffmpeg's own (`file_start`): on Parliament TV's
    archive the sound begins 40 ms before the picture."""
    video = _first_packets(ff, path, "v", probe_packets)
    if not video:
        return 0.0, DEFAULT_FRAME
    first_v = min(p for p, _d in video)
    begin = file_start(ff, path)
    begin = first_v if begin is None else begin
    step = min((d for _p, d in video if d > 0), default=0)
    step = step if 0.005 < step < 0.2 else DEFAULT_FRAME
    return (first_v - begin) % step, step


def file_start(ff, path, user_agent=None):
    """The file's start as ffmpeg reports it ("start: x"), the zero `-ss` and
    trim count from. Not the first audio packet: an MP4's AAC priming sits at
    a negative time that ffmpeg drops and does not count."""
    import re
    try:
        err = subprocess.run([ff, "-hide_banner"] + _input(path, user_agent), capture_output=True, text=True,
                             timeout=60, stdin=subprocess.DEVNULL).stderr
    except (OSError, subprocess.SubprocessError):
        return None
    m = re.search(r"start: (-?[\d.]+)", err)
    return float(m.group(1)) if m else None


def on_frame(ff, path, t, grid=None):
    """`t` seconds into `path` (the clock `-ss` and trim use) moved to the
    nearest frame start of its picture."""
    offset, step = grid or frame_grid(ff, path)
    return max(0.0, offset + round((max(0.0, t) - offset) / step) * step)


def cut_renditions(ff, video, audio, lo, hi, out_path, video_args=None, margin=4.0, timeout=1800, log=None,
                   user_agent=None):
    """[lo, hi] seconds (on the player's clock) of a recording whose picture and sound are separate
    renditions (UN Web TV's Kaltura HLS, YouTube's DASH formats), sound on picture, re-encoded.

    5 December 2026 (Chris: "Dame Sarah MacIntosh voice and mouth are also off"). UN Web TV's picture
    rendition starts 66.7 ms after its sound rendition (start_time 0.1677 against 0.101); seeking each input
    to the same second on its own clock, as the UN and YouTube fetchers did, put the sound 67 ms early.
    Here both inputs keep their own timestamps (-copyts), which share one clock, and both streams are
    trimmed at the same instants on that clock, the start moved onto a frame of the picture: aligned by
    PTS, trimmed once, as src/hlsfetch.py does for Parliament TV."""
    import re
    pre = max(0.0, lo - margin)
    ua = user_agent
    starts = [s for s in (file_start(ff, video, ua), file_start(ff, audio, ua) if audio else None) if s is not None]
    zero = min(starts) if starts else 0.0                   # the player's 0: the earliest stream's start
    packets = _first_packets(ff, video, "v", 12, ua)
    first_v = min((p for p, _d in packets), default=zero)
    step = min((d for _p, d in packets if 0.005 < d < 0.2), default=DEFAULT_FRAME)
    a = first_v + round((zero + max(0.0, lo) - first_v) / step) * step
    b = a + (hi - max(0.0, lo))
    cmd = [ff, "-y", "-loglevel", "error", "-copyts", "-ss", "%.3f" % pre] + _input(video, ua)
    if audio and audio != video:
        cmd += ["-ss", "%.3f" % pre] + _input(audio, ua)
    sound = "1:a:0" if audio and audio != video else "0:a:0"
    graph = ("[0:v:0]trim=start={a:.4f}:end={b:.4f},setpts=PTS-{a:.4f}/TB[v];"
             "[{s}]atrim=start={a:.4f}:end={b:.4f},asetpts=PTS-{a:.4f}/TB[a]").format(a=a, b=b, s=sound)
    video_args = video_args or ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18"]
    subprocess.run(cmd + ["-filter_complex", graph, "-map", "[v]", "-map", "[a]", "-fps_mode", "passthrough"]
                   + video_args + ["-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
                                   out_path],
                   check=True, capture_output=True, stdin=subprocess.DEVNULL, timeout=timeout)
    if os.path.exists(out_path) and os.path.getsize(out_path) < 4096:
        raise ValueError("the cut came out empty (%s read nothing between %.1f and %.1f s)" % (ff, lo, hi))
    if log:
        log("  cut on one clock: picture from %.3f s, sound from %.3f s on the source's timestamps" % (a, a))
    return out_path


def stream_offset(ff, path):
    """Where the sound starts against the picture in a file, seconds (positive: the sound starts later),
    from the first packets; 0.0 when unreadable. The AAC encoder's priming packet, stamped before zero and
    dropped by every player, is not the sound's start (counting it read 61 ms for a one-frame start)."""
    v = _first_packets(ff, path, "v", 4)
    a = _first_packets(ff, path, "a", 4)
    if not v or not a:
        return 0.0
    heard = [p for p, _d in a if p >= 0] or [p for p, _d in a]
    return min(heard) - min(p for p, _d in v)


def even_starts(ff, path, log=None, limit=0.025):
    """The check after a render: sound and picture made to start together (within one AAC frame, 21 ms), their
    relation kept, so a player or a platform that ignores the file's start times can't play them apart.
    A sound that starts late gets silence before it. A sound that starts first loses its head, the stretch
    before the picture's first frame, both streams moved back by the same amount (5 December 2026: the
    renders' picture started a frame after their sound; padding the picture in front instead was measured
    to move it, so it isn't done). Returns the offset found."""
    off = stream_offset(ff, path)
    if abs(off) <= limit:
        return off
    name = os.path.basename(path)
    if off < 0:
        if log:
            log("  A/V check: %s's sound starts %d ms before its picture; its head trimmed so both start "
                "together" % (name, int(round(-off * 1000))))
        tmp = path + ".even.mp4"
        first = min(p for p, _d in _first_packets(ff, path, "v", 4))
        try:
            # on the file's own clock (-copyts): the sound from the picture's first frame, then both moved
            # back by that much, the picture copied untouched
            subprocess.run([ff, "-y", "-loglevel", "error", "-copyts", "-i", path, "-map", "0:v:0", "-map", "0:a:0",
                            "-c:v", "copy", "-af", "atrim=start=%.6f" % first, "-c:a", "aac", "-b:a", "160k",
                            "-output_ts_offset", "%.6f" % -first, "-muxpreload", "0", "-muxdelay", "0",
                            "-movflags", "+faststart", tmp],
                           check=True, capture_output=True, stdin=subprocess.DEVNULL, timeout=1800)
            if abs(stream_offset(ff, tmp)) <= abs(off):
                os.replace(tmp, path)
                return off
        except (OSError, subprocess.SubprocessError):
            pass
        if os.path.exists(tmp):
            os.remove(tmp)
        if log:
            log("  A/V check: %s couldn't be evened; kept as rendered" % name)
        return off
    if log:
        log("  A/V check: %s's sound starts %d ms after its picture; silence put before it" % (
            name, int(round(off * 1000))))
    tmp = path + ".even.mp4"
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", path, "-af", "aresample=async=1:first_pts=0",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", tmp],
                   check=True, capture_output=True, stdin=subprocess.DEVNULL, timeout=1800)
    os.replace(tmp, path)
    return off
