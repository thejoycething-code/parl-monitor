"""Cut points on the picture's own frame grid, so a cut never starts mid-frame.

Measured on flash-and-beep footage (3 December 2026, after Chris's "lips and
voice aren't synced too well"): a cut whose start falls between two frames
comes out with the sound up to 60 ms early when made with an input `-ss`, or up
to 40 ms late when made with a trim filter, because the picture's first frame
is rounded one way and the sound is not. On a frame start both methods are in
sync to within the measure (under 20 ms). Every cut that seeks into a file
moves its start onto that file's frames with `on_frame` first.
"""

import subprocess

DEFAULT_FRAME = 0.04          # 25 fps: Parliament TV, Oireachtas TV, our renders


def _first_packets(ff, path, stream, n):
    """[(pts seconds, duration seconds)] of a stream's first packets, no decoding."""
    try:
        out = subprocess.run([ff, "-v", "error", "-i", path, "-map", "0:%s:0" % stream, "-c", "copy",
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


def file_start(ff, path):
    """The file's start as ffmpeg reports it ("start: x"), the zero `-ss` and
    trim count from. Not the first audio packet: an MP4's AAC priming sits at
    a negative time that ffmpeg drops and does not count."""
    import re
    try:
        err = subprocess.run([ff, "-hide_banner", "-i", path], capture_output=True, text=True,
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
