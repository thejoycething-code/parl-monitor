"""Pick an ffmpeg that can burn captions (22 November 2026).

The cutters took the first ffmpeg on PATH. On the Mini that became Homebrew's
ffmpeg 9.0.2, built without libass, so it has no `ass` or `subtitles` filter:
the Immigration and Asylum Bill reel was cut and rendered, then failed at the
caption burn ("No option name near '...social-cut.ass:fontsdir=...'", exit 234).
The bundled imageio-ffmpeg (7.1) has libass. So: the first candidate (PATH, then
the bundle) whose filter list carries `ass` wins; if none does, the first that
exists, and the caller fails where it always did.
"""

import glob
import os
import shutil
import subprocess

# Builds with libass found on the Mini outside the running Python (3 December 2026:
# the runner's venv had no imageio-ffmpeg, so the clip lane fell back on Homebrew's
# ffmpeg and every Slack clip failed at the caption burn, "Error : Invalid argument").
ELSEWHERE = ("/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg",
             "/Library/Frameworks/Python.framework/Versions/*/lib/python*/site-packages/imageio_ffmpeg/binaries/ffmpeg-*",
             "~/Library/Python/*/lib/python/site-packages/imageio_ffmpeg/binaries/ffmpeg-*")


def _has_libass(ff):
    try:
        out = subprocess.run([ff, "-hide_banner", "-filters"], capture_output=True, text=True, timeout=20, stdin=subprocess.DEVNULL).stdout
    except (OSError, subprocess.SubprocessError):
        return False
    return any(line.split()[1:2] == ["ass"] for line in out.splitlines() if line.strip())


def candidates():
    found = []
    path = shutil.which("ffmpeg")
    if path:
        found.append(path)
    try:
        import imageio_ffmpeg
        bundled = imageio_ffmpeg.get_ffmpeg_exe()
        if bundled and bundled not in found:
            found.append(bundled)
    except Exception:                                       # noqa: BLE001
        pass
    for pattern in ELSEWHERE:
        for ff in sorted(glob.glob(os.path.expanduser(pattern)), reverse=True):
            if ff not in found and os.access(ff, os.X_OK) and not ff.endswith((".zip", ".txt")):
                found.append(ff)
    return found


def find_ffmpeg(check=_has_libass):
    """Path to an ffmpeg with libass, else the first ffmpeg found, else None."""
    found = candidates()
    for ff in found:
        if check(ff):
            return ff
    return found[0] if found else None
