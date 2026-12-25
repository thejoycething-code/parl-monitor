#!/usr/bin/env python3
"""Which country jobs a regional daily sweep runs today (tools/sweep_region.sh;
16 December 2026).

    python3 tools/sweep_plan.py europe [--weekday 1-7]

Prints one job per line. A country is left out on its own weekly's day (its
plist in ops/launchd fires that weekday, London time): the weekly reads the
full window then, so a daily run the same day would only repeat it.
"""

import argparse
import datetime
import os
import plistlib
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Members: country weeklies whose collection runs on this machine. Left out:
# us-weekly, mx-weekly and gt-weekly, whose collection is (partly) a GitHub
# dispatch (GitHub Actions minutes; the US's daily is us-division-watch in the
# evening chain), eu-weekly (eu-day-sweep runs daily already) and the UK's
# Westminster (day-sweep). Slowest first, so the longest start first.
REGIONS = {
    "europe": ["it-weekly", "pl-weekly", "de-weekly", "nl-weekly", "hu-weekly", "ch-weekly",
               "es-weekly", "be-weekly", "fr-weekly", "pt-weekly", "ie-weekly", "at-weekly",
               "hr-weekly", "sk-weekly", "sp-weekly", "sd-weekly", "ni-weekly"],
    "americas": ["ca-weekly", "br-weekly", "ar-weekly", "prov-weekly", "cl-weekly", "do-weekly",
                 "pe-weekly", "pa-weekly", "co-weekly", "uy-weekly", "sv-weekly", "bo-weekly",
                 "hn-weekly", "ec-weekly"],
    "asia-pacific": ["au-weekly"],
}


def weekly_days(job, root=ROOT):
    """London weekdays (1 Monday .. 7 Sunday) the job's own plist fires."""
    path = os.path.join(root, "ops", "launchd", "net.citizengo.parlmonitor.{0}.plist".format(job))
    try:
        with open(path, "rb") as fh:
            slots = plistlib.load(fh).get("StartCalendarInterval") or []
    except (OSError, ValueError):
        return set()
    slots = [slots] if isinstance(slots, dict) else slots
    out = set()
    for s in slots:
        wd = s.get("Weekday")
        if wd is None:
            return set(range(1, 8))
        out.add(7 if wd in (0, 7) else wd)      # launchd: 0 and 7 are Sunday
    return out


# PAUSED (25 December 2026): a member whose source is closed for a known
# spell, left out of the daily sweep until the date (London, ISO), so the
# sweep does not fail and alert every day. The member's own weekly still runs
# and records the gap. ws.parlament.ch and www.parlament.ch answer every
# request with a 403 "We'll be available again in 2027" page (the Federal
# Assembly's year-end closure), seen 25 December.
PAUSED = {
    "ch-weekly": ("2027-01-01", "parlament.ch is closed until 2027 (its own notice, 25 December 2026)"),
}


def paused(job, today, table=None):
    """The reason `job` is paused on `today` (ISO date), else None."""
    until, why = (PAUSED if table is None else table).get(job, (None, None))
    return why if until and today and today < until else None


def plan(region, weekday, root=ROOT, today=None):
    """The region's members for that weekday. With `today`, a paused member is left out."""
    return [j for j in REGIONS[region] if weekday not in weekly_days(j, root)
            and not paused(j, today)]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("region", choices=sorted(REGIONS))
    ap.add_argument("--weekday", type=int, help="1 Monday .. 7 Sunday (default: today, London)")
    args = ap.parse_args(argv)
    from zoneinfo import ZoneInfo
    wd = args.weekday
    if wd is None:
        wd = datetime.datetime.now(ZoneInfo("Europe/London")).isoweekday()
    today = datetime.datetime.now(ZoneInfo("Europe/London")).date().isoformat()
    for job in plan(args.region, wd, today=today):
        print(job)
    return 0


if __name__ == "__main__":
    sys.exit(main())
