#!/usr/bin/env python3
"""Is the speaker centred in a finished video? (src/speakercrop.py; Chris, 16 December 2026: "Work that face check
into all video editing across all projects".) For a cut made by hand or by another project: the cutters here
run the same check themselves.

    python3 tools/face_check.py CUT.mp4 [MORE.mp4 ...]

A line a file. Exit 0 when every speaker is centred, 1 when any file's framing is off or couldn't be checked.
Needs the Mac (Apple's face finder); no AI, nothing leaves the machine."""

import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src import speakercrop                                                                 # noqa: E402


def size_of(ff, path):
    """(width, height) from ffmpeg's own report, or None."""
    out = subprocess.run([ff, "-i", path], capture_output=True, text=True, stdin=subprocess.DEVNULL).stderr
    m = re.search(r"Video:.*?\b(\d{2,5})x(\d{2,5})\b", out or "")
    return (int(m.group(1)), int(m.group(2))) if m else None


def note_for(ff, path, log=print):
    size = size_of(ff, path)
    return speakercrop.verify(ff, path, size[0], size[1], log=log) if size else speakercrop.note(None)


def main(argv):
    if not argv or argv[0].startswith("-"):
        sys.exit(__doc__)
    from tools.broadcast_reframe import ffmpeg
    ff, off = ffmpeg(), 0
    for path in argv:
        said = note_for(ff, path, log=lambda *_a: None)
        off += bool(said)
        print("%s: %s" % (path, said or "every speaker centred"))
    return 1 if off else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
