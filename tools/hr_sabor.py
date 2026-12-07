"""Hears the Croatian Sabor's new sittings overnight for the clip lane (src/hr_sabor.py).

    python3 tools/hr_sabor.py nightly [--budget-seconds N]

Exit 3 when sittings were left for the next night or one could not be heard ([gap] lines say which); the
transcripts written are kept either way.
"""

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import hr_sabor  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    night = sub.add_parser("nightly", help="hear the last week's sittings not yet heard")
    night.add_argument("--budget-seconds", type=float, default=None,
                       help="begin no new sitting after this many seconds")
    args = ap.parse_args(argv)
    gaps = []
    heard, left = hr_sabor.nightly(budget=args.budget_seconds,
                                   log=lambda line: (gaps.append(line) if "[gap]" in line else None, print(line)))
    print("hr-sabor: %d sitting(s) heard, %d left; transcripts in %s" % (heard, left, hr_sabor.FOLDER))
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
