#!/usr/bin/env python3
"""Refresh the sitting calendar (src/sitting_days.collect) outside the Monday
run, so the live Home knows the coming sittings: Westminster's recesses and
non-sitting days, Holyrood's recesses and programmed Chamber days, the
Senedd's Plenary meetings, and the NI Assembly's recesses and plenaries.

    python3 tools/pull_sittings.py

A handful of requests to open, keyless services; a source that fails keeps
its last good rows (a [gap] line). Runs in the weekday deploy (26 October 2026).
"""

from __future__ import annotations

import datetime
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, sitting_days  # noqa: E402


def main():
    conn = db.connect(os.path.join(ROOT, "data", "parl-monitor.db"))
    client = sitting_days.make_client(os.path.join(ROOT, "data", "raw"))
    got = sitting_days.collect(client, conn, datetime.date.today())
    print("sittings: " + ", ".join("{0} {1}".format(k, "failed" if v is None else v) for k, v in got.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
