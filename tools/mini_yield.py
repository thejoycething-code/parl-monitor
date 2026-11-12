#!/usr/bin/env python3
"""Exit 0 when this backfill should yield the Mini's lock now, else 1.

    if python3 tools/mini_yield.py; then echo "[gap] yielded"; break; fi

For a job script's own loops, between steps (src/drain.py yield_now has
the rule: a job that is not a backfill waits in MINI_YIELD_QUEUE). Outside
a yielding backfill (no MINI_YIELD_QUEUE) it always exits 1.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from src import drain  # noqa: E402


def main():
    return 0 if drain.yield_now() else 1


if __name__ == "__main__":
    sys.exit(main())
