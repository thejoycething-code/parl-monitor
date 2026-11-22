"""Cap the Comments cells of every brief's 5CA sheet already in briefs/ (src/fca_cells.py).

    python3 tools/compact_brief_5ca.py [--dry-run]

The builders cap new sheets as they write them; this brings the sheets already
written into line (19 November 2026). Only briefs/<slug>-5ca.csv, never the
EU grid (briefs/eu-5ca.csv, a different sheet with its own readers) or data/5ca.
"""

from __future__ import annotations

import glob
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import fca_cells  # noqa: E402


def sheets(directory=None):
    directory = directory or os.path.join(ROOT, "briefs")
    return sorted(p for p in glob.glob(os.path.join(directory, "*-5ca.csv"))
                  if os.path.basename(p) != "eu-5ca.csv")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    paths = sheets()
    if "--dry-run" in argv:
        import shutil
        import tempfile
        saved = 0
        with tempfile.TemporaryDirectory() as d:
            for p in paths:
                q = os.path.join(d, os.path.basename(p))
                shutil.copy(p, q)
                saved += fca_cells.compact_csv(q)
        print("compact-brief-5ca (dry run): {0} sheet(s), {1:.1f} MB would be saved".format(len(paths), saved / 1e6))
        return 0
    saved = changed = 0
    for p in paths:
        n = fca_cells.compact_csv(p)
        if n:
            changed += 1
            saved += n
    print("compact-brief-5ca: {0} of {1} sheet(s) capped, {2:.1f} MB saved".format(changed, len(paths), saved / 1e6))
    return 0


if __name__ == "__main__":
    sys.exit(main())
