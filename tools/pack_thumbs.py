#!/usr/bin/env python3
"""A thumbnail for each debate pack: one frame of Parliament's own footage,
taken at the first onside speaker's first contribution (else the first
speech), saved as data/packs/<pack>/thumb.jpg (Christopher, 24 October 2026:
the packs library as cards, "ensure there's a thumbnail in the image
placeholder"). The library and the pack page use it; a pack without one
keeps a plain tile.

    python3 tools/pack_thumbs.py            # packs with no thumb.jpg yet
    python3 tools/pack_thumbs.py --force    # redo every pack

Needs ffmpeg: on PATH, or the imageio-ffmpeg wheel's own binary. Reads the
footage manifest pack.json already holds (parliamentlive.tv's stream), so one
request of a few seconds' video per pack. Without ffmpeg it says so and does
nothing; the site build never needs it.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import debate_packs as dp  # noqa: E402


def ffmpeg():
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:                                       # noqa: BLE001
        return None


def moment(folder):
    """Seconds into the footage for the frame."""
    shots = [s for s in dp.shotlist(folder) if s["at"] is not None]
    on = [s for s in shots if s["onside"] == "yes"]
    pick = (on or shots or [None])[0]
    return (pick["at"] + min(20, max(3, pick["seconds"] // 3))) if pick else 120


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)
    exe = ffmpeg()
    if not exe:
        print("pack thumbs: no ffmpeg here; nothing made")
        return 0
    made = 0
    for folder in sorted(glob.glob(os.path.join(dp.PACKS, "*", ""))):
        out = os.path.join(folder, "thumb.jpg")
        if os.path.exists(out) and not args.force:
            continue
        try:
            meta = json.load(open(os.path.join(folder, "pack.json"), encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not meta.get("manifest"):
            continue
        at = moment(folder)
        # -nostdin and a closed stdin: ffmpeg otherwise reads the keyboard, and
        # a run started from a terminal (where the job is a background process
        # group under tools/timelimit.pl) is stopped by the terminal on that
        # read, so even the 120s timeout never fires (23 November 2026).
        cmd = [exe, "-nostdin", "-loglevel", "error", "-y", "-ss", str(at), "-i", meta["manifest"], "-frames:v", "1",
               "-vf", "scale=640:-2", "-q:v", "4", out]
        try:
            subprocess.run(cmd, check=True, timeout=120, stdin=subprocess.DEVNULL)
            made += 1
            print("  {0}: frame at {1}s".format(os.path.basename(folder.rstrip(os.sep)), at))
        except Exception as exc:                            # noqa: BLE001
            print("  [gap] {0}: {1}".format(os.path.basename(folder.rstrip(os.sep)), exc))
    print("pack thumbs: {0} made".format(made))
    return 0


if __name__ == "__main__":
    sys.exit(main())
