#!/usr/bin/env python3
"""Build the vote-day sheets (D2; src/vote_kits.py) into partner_site/vote-day/.

    python3 tools/make_vote_day.py [partner_site] [--db PATH] [--no-announce]

Read-only on the store. Gathers the members' records only when a live board
bill sits at a votable stage in the next few days, so most deploys spend no
time here.
"""

from __future__ import annotations

import datetime
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, mp_brief, politicians as pol, vote_kits  # noqa: E402


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    site = next((a for a in argv if not a.startswith("--")), "partner_site")
    db_path = argv[argv.index("--db") + 1] if "--db" in argv else os.path.join(ROOT, "data", "parl-monitor.db")
    conn = db.connect(db_path)                   # as make_politicians: gather may create its own tables
    today = datetime.date.today()
    coming = vote_kits.upcoming(conn, today)
    if not coming:
        print("vote-day sheets: no votable sitting on a live board bill in the next {0} days".format(vote_kits.DAYS_AHEAD))
        return 0
    chambers = [ch for ch in pol.gather(conn, today, site) if ch["slug"] in ("mps", "peers")]
    mp_brief.attach(conn, chambers)
    paths = vote_kits.build(site, conn, chambers, today, announce="--no-announce" not in argv)
    for p in paths:
        print("vote-day sheet -> " + p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
