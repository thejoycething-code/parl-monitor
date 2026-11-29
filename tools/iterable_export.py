#!/usr/bin/env python3
"""The monthly pressure map from Iterable exports Chris drops on the Mac Mini.

    python3 tools/iterable_export.py            # the daily look (jobs/pressure-map.sh)
    python3 tools/iterable_export.py --force    # accept a move bigger than the guard, once

Chris, 29 November 2026: "let's make it monthly and just do a monthly
snapshot", from a monthly Asana task. The browser route (22 November 2026: the
job drove Iterable's export in its own Chrome profile) is gone: Iterable's
sign-in never completed in a browser under automation (22 and 29 November),
it signs out every week, and there is no API key.

EACH MONTH Chris exports the two saved lists from Iterable on the Mini, into
~/Downloads (DROP; ITERABLE_DROP overrides it), as Iterable names them,
"list -- MM-DD-YY.csv":

  - 444090 "[INTERNAL] UK supporters, pressure map" (geolocations.country is
    GB or one of its spellings, or eligible for message type EN_GB): Save as,
    CSV file, only email and geolocations ticked, Export;
  - 444095 "[INTERNAL] UK marketable, pressure map" (EN_GB eligible, in Master
    AA, and in neither "Master No Marketable General" nor "Cluster 3
    Restrictions": the audience a UK send reaches): emails only. It marks who
    is marketable on the map.

THE DAILY LOOK: a file named "list -- ...csv" is one of these by its columns
(email and geolocations; email without geolocations, since Iterable may add a
column the dialog will not untick); any other file is left alone. With both there,
the newest of each is counted by tools/pressure_map.py (only the postcode, and
the email as an in-memory keyed hash), and both are deleted in a finally
block whatever happens. With neither, nothing happens. With one only, nothing
happens, and on the second day Chris gets a DM naming the missing one. The
exports are never archived: data/raw is for Parliament's open data, not
supporters' personal data.

THE GUARD: the new total must be within GUARD (20%) of the last file's and at
least FLOOR supporters, or nothing is written and Chris gets a DM (the
exports are deleted all the same; --force on fresh ones accepts the move).

Writes data/seat-supporters.csv (committed by tools/mini_run.sh's
`git add -A data`); the Monday tracker deploy picks it up.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import pressure_map as pm  # noqa: E402

DROP = os.path.expanduser(os.environ.get("ITERABLE_DROP", "~/Downloads"))
PATTERN = re.compile(r"^list -- .*\.csv$")            # Iterable's own name for a list export
FIELDS = ("email", "geolocations")       # the UK list's export
MARK_FIELDS = ("email",)                  # the marketable list's: emails only
GUARD = 0.20
FLOOR = 100000
NUDGE_DAYS = 2                            # one export alone this long: DM for the other
SOURCE = "Iterable UK supporters (monthly, Mac Mini)"


def header(path):
    """A CSV's column names, lower case; [] when it cannot be read."""
    try:
        with open(path, newline="", encoding="utf-8-sig") as fh:
            return [h.strip().lower() for h in next(csv.reader(fh), [])]
    except (OSError, UnicodeDecodeError, csv.Error):
        return []


def kind(path):
    """"uk" (email and geolocations), "marketable" (email, no geolocations), or None.
    Iterable may add a column it will not let the dialog untick, so only these two count."""
    head = header(path)
    if all(f in head for f in FIELDS):
        return "uk"
    if "email" in head and "geolocations" not in head:
        return "marketable"
    return None


def find_drop(folder=None):
    """{"uk": path, "marketable": path}: the newest export of each list in the drop folder."""
    folder = folder or DROP
    try:
        names = os.listdir(folder)
    except OSError:
        return {}
    got = {}
    for n in names:
        path = os.path.join(folder, n)
        if not PATTERN.match(n) or not os.path.isfile(path):
            continue
        k = kind(path)
        if k and (k not in got or os.path.getmtime(path) > os.path.getmtime(got[k])):
            got[k] = path
    return got


def check_header(path):
    """The export's columns, refused unless email and geolocations are there."""
    head = header(path)
    missing = [f for f in FIELDS if f not in head]
    if missing:
        raise ValueError("the export has no {0} column (it has: {1})".format(", ".join(missing), ", ".join(head)))
    return head


def guard(new_total, old_total, force=False):
    """None when the new map may replace the old, else the reason it may not."""
    if new_total < FLOOR:
        return "only {0:,} supporters placed (under {1:,}): the export looks incomplete".format(new_total, FLOOR)
    if force or not old_total:
        return None
    move = (new_total - old_total) / float(old_total)
    if abs(move) > GUARD:
        return "the total moved {0:+.0%} since the last snapshot ({1:,} to {2:,}); drop fresh exports and run with --force if that is real".format(
            move, old_total, new_total)
    return None


def dm(text, send=None):
    if send is None:
        from src import publish
        return publish.slack_dm(publish.load_secrets(), text)
    return send(text)


def run(today=None, force=False, send=None, counter=None, out=pm.PATH, log=print, folder=None, now=None):
    """0 written or nothing to do, 1 refused or failed. Nothing is written unless all is well."""
    today = today or datetime.date.today().isoformat()
    got = find_drop(folder)
    if not got:
        log("  no Iterable export dropped: nothing to do")
        return 0
    if len(got) == 1:
        (k, path), = got.items()
        days = int(((now or time.time()) - os.path.getmtime(path)) // 86400)
        want = "UK marketable (emails only)" if k == "uk" else "UK supporters (email and geolocations)"
        log("  only the {0} export is there: waiting for the {1} one".format(k, want))
        if days == NUDGE_DAYS:
            dm("Pressure map: the {0} export has been on the Mini for {1} days, but not the {2} one. "
               "Export that list into ~/Downloads and the map refreshes the next morning.".format(k, days, want), send)
        return 0
    try:
        check_header(got["uk"])
        res = (counter or pm.count_seats)([got["uk"]], None, log, mark_paths=[got["marketable"]])
        per_seat, missed, marketable, people = (tuple(res) + (None, None))[:4]
    finally:
        for path in got.values():                            # the exports never outlive the run
            try:
                os.remove(path)
            except OSError:
                pass
    total = sum(per_seat.values())
    old = sum(pm.supporters(out).values())
    why = guard(total, old, force)
    if why:
        log("  refused: " + why)
        dm("Pressure map not refreshed: {0}. The last snapshot stays; the exports are deleted.".format(why), send)
        return 1
    pm.store(per_seat, SOURCE, today, out, marketable, people)
    line = "Pressure map refreshed from Iterable: {0:,} supporters in {1} seats ({2:+,} on last time){3}{4}.".format(
        total, len(per_seat), total - old,
        ", {0:,} of them marketable".format(sum(marketable.values())) if marketable else "",
        ", {0:,} not placed".format(missed) if missed else "")
    if people and people.get("all"):
        line += " Projected with those who have no usable postcode shared out in proportion: {0:,} in all{1}.".format(
            people["all"], ", {0:,} marketable".format(people["marketable"]) if people.get("marketable") is not None else "")
    log(line)
    dm(line + " Both exports are deleted.", send)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    ap.add_argument("--force", action="store_true", help="accept a move bigger than the guard, once")
    args = ap.parse_args(argv)
    return run(force=args.force)


if __name__ == "__main__":
    sys.exit(main())
