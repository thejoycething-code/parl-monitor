"""Build Politician Profiles (src/politicians.py): every sitting MP, peer, MSP,
Senedd member and MLA, and the index with a tab for each chamber; then
every country edition's members on the same design (src/country_politicians.py).

    python3 tools/make_politicians.py [partner_site]

Runs in every deploy (jobs/deploy-tracker.sh) after the vote pages, the 5CA
and the tracker are built, and before the pages are wrapped.
"""

from __future__ import annotations

import datetime
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_politicians, db, politicians  # noqa: E402


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    site = argv[0] if argv else os.path.join(ROOT, "partner_site")
    conn = db.connect(os.path.join(ROOT, "data", "parl-monitor.db"))
    done = politicians.write(site, conn, datetime.date.today())
    print("politicians: " + ", ".join("{0} {1}".format(n, k) for k, n in done.items()))
    # A country edition's profiles on the same design (src/country_politicians.py,
    # 8 November 2026: every country with a shared vote page). Never fatal: an
    # edition without them keeps linking its older Member profiles.
    try:
        moved = {}
        done = country_politicians.write(site, conn, datetime.date.today(), moved=moved)
        print("country politicians: " + ", ".join("{0} {1}".format(n, k) for k, n in done.items()))
        # The old Member profile pages of those countries go, and every link to
        # them is pointed here (19 November 2026, Chris: "remove old pages
        # entirely and fix all links"; src/country_pages.retire_member_pages,
        # tools/wrap_site.fix_member_links). A country whose profiles failed
        # keeps its old pages.
        # Canada's provincial and territorial legislators on the same design
        # (src/prov_politicians.py, 19 November 2026); their old pages go too.
        also = ()
        try:
            from src import prov_politicians
            provs = prov_politicians.write(site, conn, datetime.date.today(), moved=moved)
            print("provincial politicians: " + ", ".join("{0} {1}".format(n, k) for k, n in provs.items()))
            also = tuple("/ca/members/{0}/".format(p) for p in provs) + (("/ca/members/provinces.html",) if provs else ())
        except Exception as exc:                            # noqa: BLE001
            print("[gap] provincial politicians not built ({0}); their old pages stay".format(exc))
        from src import country_pages
        removed, mapped = country_pages.retire_member_pages(site, moved, {k.split("/")[0] for k in done}, also=also)
        print("old member pages: {0} removed, {1} pointed at a Politician Profile".format(removed, mapped))
    except Exception as exc:                                # noqa: BLE001
        print("[gap] country politicians not built ({0}); the editions keep their Member profiles".format(exc))
    # The fifty state legislatures, a page per state (src/us_state_legislators.py,
    # 19 November 2026). Never fatal.
    try:
        from src import us_state_legislators
        done = us_state_legislators.write(site, conn, datetime.date.today())
        print("us state legislators: {0} state page(s), {1} legislators".format(len(done), sum(done.values())))
    except Exception as exc:                                # noqa: BLE001
        print("[gap] us state legislators not built ({0})".format(exc))
    # UN member states, their envoys and delegations (src/un_profiles.py,
    # 18 December 2026). Never fatal.
    try:
        from src import un_profiles
        done = un_profiles.write(site, conn, datetime.date.today())
        print("un profiles: {0} state(s), {1} people".format(done.get("states", 0), done.get("people", 0)))
    except Exception as exc:                                # noqa: BLE001
        print("[gap] un profiles not built ({0})".format(exc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
