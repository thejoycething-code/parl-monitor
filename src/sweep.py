"""Daily sweeps of every parliament (16 December 2026, Chris: "Build these
now"). The country weeklies run once a week as before, with their full
windows. Between them, the regional sweeps (jobs/sweep-*.sh,
tools/sweep_region.sh) run the same jobs every day with SWEEP_MODE=daily:

  * a collector reads back only to its pipeline's last good run, less a
    small overlap (days()), instead of its fixed window: a weekly's six-week
    re-read becomes two or three days. The weekly keeps the full window, so
    late corrections (positions published a week after a vote, a record
    that comes late) are still caught within the week;
  * the steps whose sources move slowly or which speak to people (member
    profiles, ministers, seat results, courts, petitions, briefs, editions;
    config/sweep-weekly-only.txt) are skipped (tools/sweep_env.sh), so a
    daily run sends no DM and reads no roster.

Nothing here changes a run without SWEEP_MODE=daily.
"""

import datetime
import fnmatch
import os
import sqlite3

MODE_ENV = "SWEEP_MODE"
OVERLAP_DAYS = 2        # re-read this far behind the last good run
MIN_DAYS = 3            # never less than this (a weekend between two runs)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEEKLY_ONLY_FILE = os.path.join(ROOT, "config", "sweep-weekly-only.txt")
STORE = os.path.join(ROOT, "data", "parl-monitor.db")


def daily(env=None):
    return ((os.environ if env is None else env).get(MODE_ENV) or "").strip() == "daily"


def last_run(conn=None, pipeline=None, env=None):
    """The ISO date of `pipeline`'s last published run (source_runs, stamped
    by tools/db_state.py at every publish, a daily sweep's included), or None."""
    env = os.environ if env is None else env
    pipeline = pipeline or env.get("GITHUB_WORKFLOW")
    if not pipeline:
        return None
    own = conn is None
    try:
        if own:
            if not os.path.exists(STORE):
                return None
            conn = sqlite3.connect("file:{0}?mode=ro".format(STORE), uri=True)
        row = conn.execute("SELECT last_run FROM source_runs WHERE source=?",
                           (pipeline,)).fetchone()
        return row[0] if row else None
    except sqlite3.Error:
        return None
    finally:
        if own and conn is not None:
            conn.close()


def days(full, conn=None, today=None, env=None, pipeline=None):
    """How many days back a collector reads: `full` (its own window) unless
    this is a daily sweep, then back to the last good run plus OVERLAP_DAYS,
    at least MIN_DAYS and never more than `full`. With no known last run the
    full window, as the weekly."""
    if not daily(env):
        return full
    last = last_run(conn, pipeline=pipeline, env=env)
    if not last:
        return full
    today = today or datetime.date.today()
    if isinstance(today, str):
        today = datetime.date.fromisoformat(today[:10])
    try:
        gone = (today - datetime.date.fromisoformat(last[:10])).days
    except ValueError:
        return full
    return max(1, min(full, max(MIN_DAYS, gone + OVERLAP_DAYS)))


def weekly_only_patterns(path=WEEKLY_ONLY_FILE):
    out = []
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.split("#", 1)[0].strip()
                if line:
                    out.append(line)
    except OSError:
        pass
    return out


def weekly_only(tool, patterns=None):
    """True when `tool` (a path like tools/member_intel.py) runs in the
    weekly only (config/sweep-weekly-only.txt)."""
    name = os.path.basename(tool)
    if name.endswith(".py"):
        name = name[:-3]
    for pat in (weekly_only_patterns() if patterns is None else patterns):
        if fnmatch.fnmatchcase(name, pat):
            return True
    return False
