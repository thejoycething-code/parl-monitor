#!/usr/bin/env python3
"""Who spoke, on speeches already stored: the party (Bolivia, Colombia, the
Dominican Republic, Ecuador, Guatemala, Honduras, Panama, Uruguay) and Peru's
member and France's group of the day, from the lists in config/ and the store's own rosters. Offline, no
request; each collector does the same for its own country when it runs, and a
finished backfill runs none, so jobs/history-backfill.sh calls this before it
saves. Only blanks are filled, but for
Bolivia's two sittings printed under the wrong year (15 December 2026) and the
French speeches of earlier legislatures stored with today's group; Austria's
speakers stored as 'Name (S)' get the name, the club and the role."""
import argparse
import datetime
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, former_members  # noqa: E402


def run(conn):
    """{country: speeches filled}"""
    import at_chamber
    import be_chamber
    import bo_chamber
    import cl_chamber
    import co_chamber
    import fr_chamber
    import pa_chamber
    import pe_chamber
    import pl_chamber
    import pt_chamber
    import sk_chamber
    lately = (datetime.date.today() - datetime.timedelta(days=2)).isoformat()     # the weekly asks about all
    steps = [("bo dates", lambda: bo_chamber.redate(conn)),         # before the parties, which go by the date
             ("cl members", lambda: cl_chamber.join_stored(conn, cl_chamber.Roll(conn), lately))]
    steps += [(cc, lambda cc=cc: former_members.fill(conn, cc)) for cc in former_members.countries() if cc != "pe"]
    steps += [("co", lambda: co_chamber.fill_parties(conn, co_chamber.former_members())),
              ("pa", lambda: pa_chamber.fill_parties(conn, pa_chamber.former_deputies())),
              ("pe", lambda: pe_chamber.link_stored(conn, pe_chamber.rosters(conn))),
              ("pe groups", lambda: pe_chamber.fill_groups(conn)),  # the group of the day, before the list they won on
              ("pe elected", lambda: former_members.fill(conn, "pe")),
              ("at", lambda: at_chamber.relabel(conn)),
              ("pt", lambda: pt_chamber.relabel(conn)),
              ("sk clubs", lambda: sk_chamber.fill_clubs(conn)),
              ("be", lambda: be_chamber.fill_rapporteurs(conn)),
              ("pl clubs", lambda: pl_chamber.fill_clubs(conn)),
              ("fr groups", lambda: fr_chamber.fill_groups(conn))]
    out = {}
    for name, step in steps:
        began = time.monotonic()
        try:
            out[name] = out.get(name, 0) + step()
            conn.commit()
        except Exception as exc:                    # noqa: BLE001 - one country's fault costs the others nothing
            conn.rollback()
            print("speech parties: {0} failed: {1}: {2}".format(name, type(exc).__name__, str(exc)[:200]), flush=True)
        if time.monotonic() - began > 20:
            print("speech parties: {0} took {1:.0f}s".format(name, time.monotonic() - began), flush=True)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    print("speech parties: " + (", ".join("{0} {1}".format(cc, n) for cc, n in sorted(run(conn).items()) if n)
                                or "nothing to fill"))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
