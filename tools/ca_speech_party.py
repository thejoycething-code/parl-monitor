#!/usr/bin/env python3
"""Canada, federal: the party a member held on the day of each speech
(16 December 2026).

    python3 tools/ca_speech_party.py            # fill the speeches that carry none
    python3 tools/ca_speech_party.py --check    # measure the rule on the recorded votes; write nothing

ca_speeches.party came only from the printed label, and the House prints it
the first time a member speaks ("Gabriel Hardy (Montmorency, CPC)"), then the
bare name; the Senate never prints it. So 10,877 of 28,992 speeches had none,
10,446 of them by members whose party we hold at their recorded votes.

THE EVIDENCE is dated: the party at each recorded vote (ca_votes), the party
a label prints, and an MP's roster row at the day it was read as of. Evidence
of the same day decides alone. Otherwise the nearest on each side must agree,
or, with evidence on one side only, it must be of the same Parliament. A
member who changed party somewhere between the two stays blank and is counted:
today's roster is never carried back. A party already stored is never changed,
except one that is no party ("Nova Scotia", from "(Senator, Nova Scotia,
Lib.)"). Nothing is requested from any site.
"""

from __future__ import annotations

import argparse
import bisect
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db  # noqa: E402

# general elections: the 41st to 45th Parliaments
ELECTIONS = ("2011-05-02", "2015-10-19", "2019-10-21", "2021-09-20", "2025-04-28")


def parliament(date):
    return bisect.bisect_right(ELECTIONS, date[:10])


class DayParty:
    def __init__(self, conn):
        self.seen = {}
        votes = conn.execute("SELECT v.person_id, substr(d.date, 1, 10), v.party FROM ca_votes v "
                             "JOIN ca_divisions d USING (division_key) WHERE COALESCE(v.party, '')<>''").fetchall()
        self.parties = {p for _who, _date, p in votes}
        rows = list(votes)
        rows += conn.execute("SELECT person_id, substr(date, 1, 10), party FROM ca_speeches "
                             # a printed label only: a party this tool filled is never evidence
                             "WHERE person_id IS NOT NULL AND COALESCE(party, '')<>'' AND speaker LIKE '%(%,%)%'").fetchall()
        rows += conn.execute("SELECT person_id, substr(as_of, 1, 10), party FROM ca_members "
                             "WHERE as_of IS NOT NULL AND COALESCE(party, '')<>''").fetchall()
        for who, date, party in rows:
            if date and party in self.parties:
                self.seen.setdefault(str(who), {}).setdefault(date, set()).add(party)
        self.days = {who: sorted(d) for who, d in self.seen.items()}

    def of(self, who, date, skip_day=False):
        """(party or None, 'day', 'both', 'one', 'changed' or 'unknown')."""
        who, date = str(who), (date or "")[:10]
        days = self.days.get(who)
        if not days or not date:
            return None, "unknown"
        seen = self.seen[who]
        if date in seen and not skip_day:
            return (next(iter(seen[date])), "day") if len(seen[date]) == 1 else (None, "changed")
        before = days[bisect.bisect_left(days, date) - 1] if bisect.bisect_left(days, date) else None
        i = bisect.bisect_right(days, date)
        after = days[i] if i < len(days) else None
        if before and after:
            both = seen[before] | seen[after]
            return (next(iter(both)), "both") if len(both) == 1 else (None, "changed")
        near = before or after
        if not near or parliament(near) != parliament(date):
            return None, "unknown"
        return (next(iter(seen[near])), "one") if len(seen[near]) == 1 else (None, "changed")


def fill(conn, log=print):
    """Returns {filled, changed, unknown, unnamed}."""
    days = DayParty(conn)
    n = dict.fromkeys(("filled", "changed", "unknown", "unnamed"), 0)
    for speech, who, date, party in conn.execute(
            "SELECT speech_id, person_id, date, party FROM ca_speeches").fetchall():
        # With no vote in the store there is nothing to say what a party is.
        if party and (party in days.parties or not days.parties):
            continue
        if not who:
            n["unnamed"] += 1
            continue
        found, how = days.of(who, date)
        if found:
            conn.execute("UPDATE ca_speeches SET party=? WHERE speech_id=?", (found, speech))
            n["filled"] += 1
        else:
            n[how] += 1
    conn.commit()
    log("ca-speech-party: {filled} speech(es) given the party of their day; still without: {changed} by a member who changed "
        "party between the dates we hold, {unknown} with no dated evidence, {unnamed} with no member".format(**n))
    return n


def check(conn, log=print):
    """Each recorded vote's party, asked without that day's own evidence."""
    days = DayParty(conn)
    right = wrong = blank = 0
    for who, date, party in conn.execute(
            "SELECT DISTINCT v.person_id, d.date, v.party FROM ca_votes v JOIN ca_divisions d USING (division_key) "
            "WHERE COALESCE(v.party, '')<>''").fetchall():
        found, _how = days.of(who, date, skip_day=True)
        right, wrong, blank = right + (found == party), wrong + bool(found and found != party), blank + (not found)
    log("ca-speech-party check: {0} votes' parties told right from other days, {1} wrong, {2} left blank".format(
        right, wrong, blank))
    return right, wrong, blank


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    conn = db.connect(args.db)
    (check if args.check else fill)(conn)
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
