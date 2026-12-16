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
import os
import sys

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
    redated = bo_chamber.redate(conn)         # before the parties, which go by the date
    joined = cl_chamber.join_stored(conn, cl_chamber.Roll(conn))
    out = {cc: former_members.fill(conn, cc) for cc in former_members.countries() if cc != "pe"}
    out["co"] = co_chamber.fill_parties(conn, co_chamber.former_members())
    out["pa"] = pa_chamber.fill_parties(conn, pa_chamber.former_deputies())
    out["pe"] = pe_chamber.link_stored(conn, pe_chamber.rosters(conn))
    out["pe groups"] = pe_chamber.fill_groups(conn)          # the group of the day, before the list they won on
    out["pe elected"] = former_members.fill(conn, "pe")
    out["at"] = at_chamber.relabel(conn)
    out["pt"] = pt_chamber.relabel(conn)
    out["sk clubs"] = sk_chamber.fill_clubs(conn)
    out["be"] = be_chamber.fill_rapporteurs(conn)
    out["pl clubs"] = pl_chamber.fill_clubs(conn)
    out["fr groups"] = fr_chamber.fill_groups(conn)
    out["bo dates"], out["cl members"] = redated, joined
    conn.commit()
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
