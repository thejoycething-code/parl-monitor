"""History backfill to 1 January 2010 (23 October 2026: Chris, "backfill
everyone back to 2010" ... "I mean votes and everything we record").

ONE resumable, paced, by-hand framework for every country and every kind of
record we keep. It does not collect anything itself: each country's
EXISTING collector already knows its source, its parser and the rule for
what it stores (only items on our ground where the weekly applies that rule;
full division metadata and rosters where the weekly keeps them). This module
runs those collectors as subprocesses, ONE PERIOD AT A TIME (a term, a
legislature, a session, a year), newest first, and remembers what finished:

    history_backfill_progress   one row per (cc, kind, period): pending |
                                partial | failed | done | superseded (no plan names
                                the period any more), with the runs, the
                                last exit code and the last line of note

A period is DONE only when its collector exited 0 and did not say it stopped
early (UNFINISHED: "time budget ... reached", "the rest drains on later
runs", "next run" ...), or exited 3 having read its period whole with
PERMANENT gaps only (PERMANENT_MARK below: done with its gaps on record). A rerun skips done periods and carries on with the
rest; the run prints what is left. Exit 0: nothing went wrong (periods may
be left for the next run); 3: a period ended with gaps, a refusal or a
failure (the job still publishes what was stored); 1: nothing could run.

PACING (src/http.Pacing): every request any collector sends under this
framework goes through the shared HttpClient, which reads the pace from the
environment this module sets for the subprocess:

    PM_PACE_FLOOR         PACE_FLOOR_S (2 s) between requests to one host
    PM_PACE_HOSTS         SLOW_HOSTS (5 s or more): hosts that refused us
                          before (the Bundestag, 24 September; the Italian
                          Senate, 21 October) or whose permission names a
                          rate; a plan may add its own
    PM_BLOCKED_HOSTS      BLOCKED_HOSTS, never requested (aph.gov.au); a
                          plan may add its own
    PM_HOST_CAP           at most this many requests to one host in a run
    PM_HOST_COUNTS        the count, shared by every period of the run
    PM_REFUSALS_TO_CLOSE  the breaker closes a host at its FIRST refusal for
                          a host that refused us before, else at the second

Requests are sequential (one subprocess at a time, and the collectors are
sequential); a 429's Retry-After is honoured and retried once; a host the
breaker closes (src/http, PM_HOST_BREAKER shared across the job's steps)
ends the run: the next run tries again another day.

The plans, country by country and kind by kind, are src/history_plans.py.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field

try:
    from src import drain
except ImportError:                                          # pragma: no cover
    import drain  # type: ignore

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

KINDS = ("votes", "members", "questions", "speeches", "bills", "committees",
         "secondary", "petitions", "registers", "states")

# A plan's status. Only "ready" plans run.
STATUSES = {
    "ready": "wired to an existing collector; runs",
    "with-votes": "collected by another of the country's plans, usually its votes plan (the "
                  "roster of each term, its bills; Wales's speeches); the note says which",
    "needs-code": "the collector cannot yet reach that far back (the note says what to change)",
    "blocked": "the only source refuses us; never requested",
    "excluded": "a standing rule keeps it out of a by-hand backfill",
    "na": "the source has no history to backfill, or the country has no such record",
}

SINCE_DEFAULT = "2010-01-01"
MINUTES_DEFAULT = 240
PACE_FLOOR_S = 2.0
HOST_CAP_DEFAULT = 6000          # requests to ONE host in a run (240 min at 2 s is 7,200)
MIN_PERIOD_S = 300               # a period is not started with less time left than this
SHUTDOWN_GRACE_S = 120           # past the collector's own budget before it is stopped

# Never requested by the backfill, whatever a collector asks (23 October
# 2026). '.' = the domain and every host under it.
BLOCKED_HOSTS = (
    "aph.gov.au", "www.aph.gov.au", "parlinfo.aph.gov.au",  # Australia's WAF (handbookapi is not refused)
)

# Hosts paced slower than PACE_FLOOR_S, and closed at their first refusal.
SLOW_HOSTS = {
    ".bundestag.de": 5.0,              # the Bundestag blocked our address on 24 September 2026
    # The Canadian House refused us 21-27 October 2026; it answers again, and
    # Chris let the backfill use it again on 17 November 2026.
    ".ourcommons.ca": 5.0,
    ".noscommunes.ca": 5.0,
    ".parl.ca": 5.0,
    "dati.senato.it": 5.0,             # the Italian Senate's rate burst, 21 October 2026
    "www.senato.it": 5.0,
    "www.abgeordnetenwatch.de": 3.0,   # its permission: 1 request a second at most (fair use)
    "api.openparliament.ca": 3.0,      # Canada's only House source now; never lose it
    "www.lachambre.be": 5.0,           # robots.txt Crawl-delay 5
    "data.lachambre.be": 5.0,          # the Chamber's open data: no robots.txt; its firewall, 13 Nov 2026
    "debates.parlamento.pt": 20.0,     # robots.txt Crawl-delay 20
    "www.impo.com.uy": 10.0,           # robots.txt Crawl-delay 10
    ".nrsr.sk": 5.0,                   # BunkerWeb bans an address after about 25 4xx answers
    "www.congreso.gob.gt": 5.0,        # behind an Incapsula challenge
}

# A collector's line that says it stopped before finishing its period.
UNFINISHED = re.compile(
    r"time budget \(|the rest drains|rest next run|; next run|next run again|"
    # "0 left for later" (tools/pq_answers.py's summary of a finished run, 23
    # December 2026: Slovakia's answers stayed partial for ever) is not unfinished.
    r"(?<![\w,])(?<!\b0 )left for later|"
    r"wait(?:s)? for next|did not finish|stopped by the time budget|stopped by the budget|"
    r"budget (?:spent|reached|exhausted)", re.I)
# PERMANENT GAPS (27 October 2026: Chris approved the Slovak/Austrian
# follow-up to #486/#487). A period that exits 3 used to stay 'partial' and
# re-run every night, even when its gaps are the source's own and a rerun
# reads the same files and records the same gaps: SVKCorp's term 7 has two
# speaker ids that no NR SR roster holds; the Zenodo voting dataset has
# votes the open data never listed, or whose positions disagree with its
# totals. So a collector that read its period WHOLE and whose every gap this
# run is permanent prints permanent_line() (PERMANENT_MARK) as its last line;
# outcome() then marks the period done (exit 3 still, so the run reports the
# gaps; they stay in the gaps table and the progress note). A transient gap
# (a fetch failure, a refusal, a roster not read, the budget) never carries
# the mark, so its period stays partial and is retried. The collector, not
# this module, decides which gaps are permanent: only it knows why.
PERMANENT_MARK = "[gaps permanent]"
PERMANENT = re.compile(re.escape(PERMANENT_MARK))


def permanent_line(gaps, what):
    """The line a collector prints last when all `gaps` it recorded this run
    are permanent (`what`: the source's, in a few words)."""
    return ("{0} all {1} gap(s) of this read are the source's own ({2}); rereading the same "
            "files would record them again, so the period is done with them on record".format(
                PERMANENT_MARK, gaps, what))


# SETTLED WITH GAPS (25 November 2026: the US Senate years 2019 to 2023 stayed
# 'partial' after ten reruns that each added 0 new votes and left the same few
# gaps; the drain works newest first, so it reran them every night and the
# older years never got a turn). A partial period that exited 3 last time,
# whose rerun exits 3 again adding nothing new and recording no more gaps than
# last time, is marked done with SETTLED_MARK at the head of its note: a third
# read would find the same. Its gaps stay in the gaps table and the note for a
# repair (tools/us_senate_record.py --repair-cut and the like) to take up.
SETTLED_MARK = "[settled with gaps]"
_GAPS_N = re.compile(r"(\d+) gaps?\b|(\d+) gap\(s\)")
_NEW_N = re.compile(r"\b(\d+) new\b")


def _count(rx, line):
    m = rx.search(line or "")
    return None if not m else int(next(g for g in m.groups() if g is not None))


def settled(prev, status, rc, out):
    """True when this partial rerun repeats the last one: nothing new, no more
    gaps. Never when a clock, a cap or a refusal cut either run short."""
    if status != "partial" or rc != EXIT_GAPS or not prev:
        return False
    if prev.get("status") != "partial" or prev.get("exit_code") != EXIT_GAPS:
        return False
    text = out or ""
    if PAST_TIME in text or HOST_CLOSED.search(text) or UNFINISHED.search(text):
        return False
    line, before = last_line(text), prev.get("note") or ""
    if UNFINISHED.search(before) or HOST_CLOSED.search(before):
        return False
    gaps_now, gaps_before = _count(_GAPS_N, line), _count(_GAPS_N, before)
    if gaps_now is None or gaps_before is None:
        return line[:400] == before
    new = _count(_NEW_N, line)
    nothing_new = new == 0 if new is not None else line[:400] == before
    return nothing_new and gaps_now <= gaps_before


# The breaker's line: a host refused us. The run stops there.
HOST_CLOSED = re.compile(r"\[breaker\]|closed for this run|request cap \d+ reached")
CAP_SPENT = re.compile(r"request cap \d+ reached")
REFUSED = re.compile(r"\[breaker\]|closed for this run")

# The collector's own word that its source is down (maintenance, a CAPTCHA
# shown to everyone; src/chamber_store.SOURCE_DOWN). Such a run says nothing
# about the period, so it is not counted towards `stuck` (13 December 2026:
# Italy's questions of 2022 were left out for good after three runs against
# an endpoint closed for maintenance).
SOURCE_DOWN = re.compile(r"\[source down\]")
DOWN_NOTE = "source down: "

EXIT_OK, EXIT_NOTHING, EXIT_GAPS = 0, 1, 3


@dataclass
class Period:
    """One unit of work: a term, a legislature, a session or a year."""
    label: str                    # the progress table's key: 'term-9', '2014', '45-1'
    start: str                    # ISO date the period opens
    end: str                      # ISO date it closes ('' = still open)
    argv: tuple                   # the collector's command, from the repo root;
                                  # '{budget}' becomes the seconds this period may take
    est_requests: int = 0         # the plan's estimate for this period
    env: dict = None              # extra environment for this period's collector
    hosts: tuple = ()             # the host(s) THIS period reads, when the plan's differ by
                                  # period: a period whose host is spent is not started


@dataclass
class Plan:
    cc: str
    kind: str
    status: str
    source: str                   # what is read, in a few words
    history_from: str = ""        # the earliest the source offers ('2009-10-27', '2016', '')
    note: str = ""
    periods: tuple = ()
    hosts: tuple = ()             # the hosts it asks (for the estimate and the report)
    slow_hosts: dict = field(default_factory=dict)
    blocked: tuple = ()           # more never-requested hosts, for this plan only
    refusals_to_close: int = 2
    est_requests: int = 0         # for a plan with no periods (needs-code ...): the estimate
    quiet_hours: tuple = ()       # (start_hour, end_hour) London: only run inside them
    after: tuple = ()             # a command run after the periods (e.g. the answers)
    # DRAIN (30 October 2026: Chris, "build all three as a PR"). 0: a period
    # that stops short with exit 0 ends the run, its budget being taken as
    # spent. N: the collector stops at its own per-run cap (Belgium's 100
    # dossier pages, kept low because lachambre.be reset our connections
    # after about 520 requests in 46 minutes on 9 October), so the run goes
    # on to the next period while time is left, and N is the most requests
    # to one host the whole run may send (the lower of N and --host-cap).
    drain_cap: int = 0
    # False: the nightly drain (HB_PLANS=auto) leaves the plan to its own job
    # (us:states, jobs/us-states-history.sh, 25 November 2026).
    auto: bool = True
    # True: the nightly drain takes this plan before every other one it owes
    # (20 December 2026): a long, paced, resumable read that must go on night
    # after night (Peru's 17,795 bill pages at the register's pace) never got
    # one of the drain's twelve places, which votes, speeches and questions
    # plans owing something every night always filled first.
    auto_first: bool = False

    def total_requests(self):
        return sum(p.est_requests for p in self.periods) or self.est_requests

    def interval(self):
        """The slowest pace among the plan's hosts: what bounds its clock."""
        paces = [PACE_FLOOR_S]
        for h in self.hosts:
            for name, v in list(SLOW_HOSTS.items()) + list(self.slow_hosts.items()):
                if h == name or (name.startswith(".") and (h.endswith(name) or h == name[1:])):
                    paces.append(v)
        return max(paces)


# --- the progress table ---------------------------------------------------------------

SCHEMA = """
CREATE TABLE IF NOT EXISTS history_backfill_progress (
  cc TEXT NOT NULL,
  kind TEXT NOT NULL,
  period TEXT NOT NULL,           -- Period.label
  period_from TEXT,               -- ISO
  period_to TEXT,                 -- ISO ('' while the period is open)
  status TEXT NOT NULL,           -- pending | partial | failed | done | superseded
  runs INTEGER NOT NULL DEFAULT 0,
  exit_code INTEGER,
  seconds REAL,                   -- spent on it, all runs together
  first_run TEXT, last_run TEXT,  -- ISO timestamps (UTC)
  note TEXT,                      -- the collector's last line, or why it stopped
  PRIMARY KEY (cc, kind, period)
) WITHOUT ROWID;
"""


RECORD_ATTEMPTS = 5          # progress writes: tries on "database is locked"
RECORD_BACKOFF_S = 5.0       # first wait; doubles (5, 10, 20, 40 s) on top of the busy wait


def ensure_schema(conn):
    from src import db
    db.write_retry(conn, lambda: conn.executescript(SCHEMA), log=print)


def progress(conn, cc=None, kind=None):
    """{(cc, kind, period): row dict}."""
    ensure_schema(conn)
    sql, args = "SELECT * FROM history_backfill_progress WHERE 1=1", []
    if cc:
        sql, args = sql + " AND cc=?", args + [cc]
    if kind:
        sql, args = sql + " AND kind=?", args + [kind]
    cur = conn.execute(sql, args)
    cols = [c[0] for c in cur.description]
    return {(r[0], r[1], r[2]): dict(zip(cols, r)) for r in cur.fetchall()}


SUPERSEDED = "superseded"


def retire_orphans(conn, plans, log=print):
    """Mark the unfinished rows whose (cc, kind, period) no plan names any more
    'superseded' (15 December 2026). A period renamed or replaced ('since-2010'
    by 'since-2010-ae2', a dead host's period by a new source) left its old
    row 'partial' or 'failed' for ever, and the gaps page read it as a gap.
    Nothing is deleted: the row keeps its runs and note, prefixed with what it
    was. `plans` is history_plans.all_plans(). Returns how many were retired."""
    ensure_schema(conn)
    live = {(cc, kind, per.label) for (cc, kind), plan in plans.items() for per in plan.periods}
    rows = conn.execute(
        "SELECT cc, kind, period, status, note FROM history_backfill_progress "
        "WHERE status NOT IN ('done', ?)", (SUPERSEDED,)).fetchall()
    gone = [r for r in rows if (r[0], r[1], r[2]) not in live]
    if not gone:
        return 0
    from src import db

    def write():
        for cc, kind, period, status, note in gone:
            conn.execute(
                "UPDATE history_backfill_progress SET status=?, note=? "
                "WHERE cc=? AND kind=? AND period=?",
                (SUPERSEDED, "no longer in the plan (was {0}): {1}".format(status, note or ""),
                 cc, kind, period))
        conn.commit()
    db.write_retry(conn, write, log=log)
    log("  superseded: {0} period(s) no plan names any more: {1}".format(
        len(gone), ", ".join("{0}:{1}:{2}".format(*r[:3]) for r in gone)))
    return len(gone)


# The line src/drain.yield_now prints when a backfill gives up the lock.
YIELDED = "yielding the lock:"


def record(conn, plan, period, status, exit_code, seconds, note, now=None, counts=True):
    """One period's outcome, committed at once. Retried with backoff on
    "database is locked" (24 October 2026: Chris, "fix the Ecuador lock issue
    now"): on 23 October another plan's collector held the store's write lock
    and this progress row, the last write of ec:votes, failed with it.

    counts=False (a run that yielded the Mini's lock to a waiting job, 14
    November 2026) records the outcome without adding to `runs`: the nightly
    drain leaves out a plan after AUTO_MAX_RUNS runs, and a yield is not a
    refusal or a reader to fix."""
    from src import db
    now = now or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    inc = 1 if counts else 0
    sql = ("INSERT INTO history_backfill_progress (cc, kind, period, period_from, period_to, "
           "status, runs, exit_code, seconds, first_run, last_run, note) "
           "VALUES (?,?,?,?,?,?,{0},?,?,?,?,?) ON CONFLICT(cc, kind, period) DO UPDATE SET "
           "status=excluded.status, runs=history_backfill_progress.runs+{0}, "
           "exit_code=excluded.exit_code, "
           "seconds=COALESCE(history_backfill_progress.seconds, 0)+excluded.seconds, "
           "last_run=excluded.last_run, note=excluded.note").format(inc)
    db.write_retry(conn, lambda: conn.execute(
        sql,
        (plan.cc, plan.kind, period.label, period.start, period.end or "", status, exit_code,
         round(seconds, 1), now, now, (note or "")[:400])), attempts=RECORD_ATTEMPTS,
        base_s=RECORD_BACKOFF_S, log=print)


SKIP_STUCK_ENV = "HB_SKIP_STUCK"


def stuck(row, max_runs):
    """A period the nightly drain stops asking: its last run failed or a host
    refused it, and it has run max_runs times already."""
    if not row or (row.get("runs") or 0) < max_runs:
        return False
    if (row.get("note") or "").startswith(DOWN_NOTE):
        return False
    return row.get("status") == "failed" or bool(REFUSED.search(row.get("note") or ""))


def without_stuck(periods, plan, rows, env=None):
    """HB_SKIP_STUCK=<n> (set by HB_PLANS=auto, 11 December 2026): leave out
    the periods stuck after n runs, so a refused period no longer closes the
    host before the plan's other periods are reached (Belgium's questions
    leg-55-od2 waited from 14 November behind leg-55, refused each night)."""
    n = (os.environ if env is None else env).get(SKIP_STUCK_ENV, "").strip()
    if not n.isdigit():
        return periods
    return [p for p in periods if not stuck(rows.get((plan.cc, plan.kind, p.label)), int(n))]


def due(plan, since, done_rows):
    """The plan's periods still to do: those reaching back to `since` or later
    and not done, in the plan's order (newest first)."""
    out = []
    for p in plan.periods:
        if p.end and p.end < since:
            continue
        row = done_rows.get((plan.cc, plan.kind, p.label))
        if row and row["status"] == "done":
            continue
        out.append(p)
    return out


PERIODS_ENV = "HB_PERIODS"


def only_periods(periods, env=None):
    """Only the periods HB_PERIODS names ("2024,2023,..."; unset: all). Lets a
    second machine take some of a plan's periods and leave the rest to the Mini
    (19 November 2026, Chris: "run concurrent collectors on my Air"): the two
    never read the same period."""
    want = (os.environ if env is None else env).get(PERIODS_ENV, "").strip()
    if not want:
        return periods
    names = {w.strip() for w in want.split(",") if w.strip()}
    return [p for p in periods if p.label in names]


REDO_ENV = "HB_REDO"


def redo_periods(plan, since, env=None):
    """With HB_REDO=1 and HB_PERIODS, the named periods even when done: a
    collector that learned to read more (25 November 2026: Brazil's Senate
    speeches of 2015 and 2016, one senator at a time) reads them again.
    Without both, None, and only what is due runs."""
    env = os.environ if env is None else env
    if env.get(REDO_ENV) != "1" or not env.get(PERIODS_ENV, "").strip():
        return None
    return [p for p in plan.periods if not (p.end and p.end < since)]


# --- the run ---------------------------------------------------------------------------

def pacing_env(plan, counts_file, cap=HOST_CAP_DEFAULT, base=None):
    """The environment a collector runs in under the backfill (src/http.Pacing)."""
    env = dict(os.environ if base is None else base)
    slow = dict(SLOW_HOSTS)
    slow.update(plan.slow_hosts)
    env["PM_PACE_FLOOR"] = str(PACE_FLOOR_S)
    env["PM_PACE_HOSTS"] = ",".join("{0}={1}".format(h, v) for h, v in sorted(slow.items()))
    env["PM_BLOCKED_HOSTS"] = ",".join(sorted(set(BLOCKED_HOSTS) | set(plan.blocked)))
    env["PM_HOST_CAP"] = str(int(cap))
    env["PM_HOST_COUNTS"] = counts_file
    env["PM_REFUSALS_TO_CLOSE"] = str(plan.refusals_to_close)
    env["PYTHONUNBUFFERED"] = "1"
    # The collectors leave the weekly's step heartbeat alone (src/db.step_heartbeat).
    env["PM_BACKFILL"] = "1"
    # Commit before every request (src/db.COMMIT_BEFORE_FETCH_ENV; 24 October
    # 2026: Chris, "fix the Ecuador lock issue now"): a collector never holds
    # the store's write lock across a paced fetch while other plans wait.
    env["PM_COMMIT_BEFORE_FETCH"] = "1"
    return env


def fill(argv, budget_s):
    """'{budget}' becomes the period's seconds, '{minutes}' its minutes."""
    return [a.replace("{budget}", str(int(budget_s))).replace("{minutes}", str(int(budget_s // 60)))
            for a in argv]


# What the runner adds when it stops a collector at the job's clock: the
# period is unfinished, not failed (14 November 2026: Brazil's speeches ran
# out of clock with 17 periods left and every such run alerted as a failure).
PAST_TIME = "stopped by the history backfill: past its time"


def subprocess_runner(argv, env, timeout, log=print):
    """Run one collector from the repo root, echoing its output as it goes.
    Returns (exit code, output)."""
    cmd = [sys.executable] + list(argv) if argv and argv[0].endswith(".py") else list(argv)
    lines = []
    try:
        proc = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, bufsize=1)
    except OSError as exc:
        return 1, "could not start: {0}".format(exc)
    deadline = time.monotonic() + timeout
    for line in proc.stdout:
        lines.append(line)
        log("    | " + line.rstrip("\n"))
        if time.monotonic() > deadline:
            proc.terminate()
            lines.append(PAST_TIME + "\n")
            break
    try:
        rc = proc.wait(timeout=60)
    except subprocess.TimeoutExpired:
        proc.kill()
        rc = proc.wait()
    return rc, "".join(lines)


def last_line(out):
    for line in reversed((out or "").splitlines()):
        if line.strip():
            return line.strip()
    return ""


def outcome(rc, out):
    """(status, stop_run) for one period from its collector's exit and words."""
    closed = bool(HOST_CLOSED.search(out or ""))
    unfinished = bool(UNFINISHED.search(out or ""))
    if PAST_TIME in (out or "") and not closed:
        return "partial", False                        # our clock, not the collector's fault
    if rc == 0 and not unfinished and not closed:
        return "done", False
    if rc == 0:
        return "partial", closed
    if rc == 3:
        if PERMANENT.search(out or "") and not unfinished and not closed:
            return "done", False                       # done with permanent gaps on record
        return "partial", True if closed else False
    if CAP_SPENT.search(out or "") and not REFUSED.search(out or ""):
        # 25 November 2026: US speeches 2017 reached the job's 6,000 requests
        # to www.govinfo.gov part-way, us_record exits 1 on any gap, and the
        # period was marked failed. Our own cap is not the collector failing:
        # the period stays partial, and the run stops there.
        return "partial", True
    return "failed", True


def in_quiet_hours(plan, now=None):
    if not plan.quiet_hours:
        return True
    try:
        from zoneinfo import ZoneInfo
        hour = (now or datetime.datetime.now(ZoneInfo("Europe/London"))).hour
    except Exception:                                   # noqa: BLE001
        hour = (now or datetime.datetime.utcnow()).hour
    start, end = plan.quiet_hours
    return hour >= start or hour < end if start > end else start <= hour < end


def run(conn, plan, since=SINCE_DEFAULT, minutes=MINUTES_DEFAULT, runner=None, clock=None,
        log=print, cap=HOST_CAP_DEFAULT, dry_run=False, force_hours=False):
    """Work through the plan's due periods within `minutes`. Returns the exit
    code (EXIT_OK, EXIT_GAPS, EXIT_NOTHING)."""
    ensure_schema(conn)
    runner = runner or subprocess_runner
    clock = clock or time.monotonic
    if plan.status != "ready":
        log("{0} {1}: {2} -- {3}. Nothing to run.".format(
            plan.cc, plan.kind, plan.status, plan.note or STATUSES.get(plan.status, "")))
        return EXIT_OK
    if not force_hours and not in_quiet_hours(plan):
        log("{0} {1}: runs only between {2:02d}:00 and {3:02d}:00 London ({4}); not started. "
            "HB_FORCE_HOURS=1 overrides.".format(plan.cc, plan.kind, plan.quiet_hours[0],
                                                 plan.quiet_hours[1], plan.note))
        return EXIT_OK
    before = progress(conn, plan.cc, plan.kind)
    todo = only_periods(redo_periods(plan, since) or without_stuck(due(plan, since, before), plan, before))
    log("{0} {1}: {2} period(s) due back to {3} ({4}); {5} min, {6:.1f} s between requests "
        "to a host at least".format(plan.cc, plan.kind, len(todo), since, plan.source, minutes,
                                    plan.interval()))
    if dry_run:
        for p in todo:
            log("  would run {0} ({1} to {2}): {3}".format(
                p.label, p.start, p.end or "now", " ".join(fill(p.argv, minutes * 60))))
        return EXIT_OK
    if plan.drain_cap:
        cap = min(cap, plan.drain_cap)
    start = clock()
    deadline = start + minutes * 60
    rc_run = EXIT_OK
    ran = 0
    # One count per host for the WHOLE job when plans run side by side
    # (src/backfill_pool.py sets HB_SHARED_COUNTS; 23 October 2026: Chris,
    # "expedite ... running concurrently on the Mini"): the pool owns it.
    shared = os.environ.get("HB_SHARED_COUNTS") or ""
    if shared:
        counts = shared
    else:
        fd, counts = tempfile.mkstemp(prefix="hb-counts-", suffix=".json")
        os.close(fd)
        with open(counts, "w") as fh:
            json.dump({}, fh)
    # BETWEEN PERIODS TOO (14 November 2026): Brazil's 2019 speeches period
    # ended and the run went straight on to 2015 while the edition publish and
    # the vote briefs had waited since 06:30. A collector checks only inside
    # its own loop; the run now asks before starting each period (the first
    # too: a pool starts a plan's process after another plan ended), so a
    # waiting scheduled job gets the lock the moment a period ends. Never in
    # the job's first ten minutes (src/drain.py MINI_YIELD_AFTER).
    if os.environ.get("PUBLISH_GUARD") and not os.environ.get("MINI_YIELD_QUEUE"):
        log("  yielding is OFF for this run (MINI_YIELD=0, or no queue): it holds the Mini's "
            "lock to its end")
    try:
        for n_done, p in enumerate(todo):
            if drain.yield_now():
                log("  stopped before {0}: yielded the lock to a waiting job; the rest next "
                    "turn".format(p.label))
                break
            left = deadline - clock()
            if left < MIN_PERIOD_S:
                log("  time is up: {0} period(s) left for the next run".format(
                    len(todo) - ran))
                break
            spent = spent_host(p.hosts, counts, cap)
            if spent:
                # 20 November 2026: US speeches 2017 and 2025 began after the
                # Senate years had sent the job's 6,000 requests to
                # www.govinfo.gov; every day was a gap and the period was
                # marked failed. A period whose host has nothing left this
                # run is not started: it is left for the next run, unmarked.
                log("  stopped before {0}: the {1} requests to {2} this run are spent; the "
                    "rest next run".format(p.label, cap, spent))
                break
            budget = max(60, left - SHUTDOWN_GRACE_S)
            argv = fill(p.argv, budget)
            log("  {0} {1} {2} ({3} to {4}): {5}".format(
                plan.cc, plan.kind, p.label, p.start, p.end or "now", " ".join(argv)))
            t0 = clock()
            env = pacing_env(plan, counts, cap)
            env.update(p.env or {})
            rc, out = runner(argv, env, left, log)
            status, stop = outcome(rc, out)
            yielded = YIELDED in (out or "")
            note = last_line(out)
            if not yielded and settled(before.get((plan.cc, plan.kind, p.label)), status, rc, out):
                status, note = "done", SETTLED_MARK + " " + note
                log("  {0} {1}: the rerun added nothing and no new gaps; settled, its gaps on "
                    "record for a repair".format(plan.cc, p.label))
            down = status != "done" and bool(SOURCE_DOWN.search(out or ""))
            if down:
                note = DOWN_NOTE + note
            record(conn, plan, p, status, rc, clock() - t0, note, counts=not (yielded or down))
            ran += 1
            log("  -> {0} {1}: {2} (exit {3})".format(plan.cc, p.label, status, rc))
            if yielded:
                # The collector gave the Mini's lock to a waiting job: so
                # would the next period's, so this plan stops here and the
                # job queues again (src/drain.py). Not counted as a run.
                log("  stopped: yielded the lock to a waiting job; the rest next turn")
                break
            # The drain's own ceiling, not a refusal: the run's share is sent.
            cap_spent = (stop and plan.drain_cap and CAP_SPENT.search(out or "")
                         and not REFUSED.search(out or ""))
            # MORE TO DO IS NOT A GAP (14 November 2026): a period stopped by
            # a clock (its own budget, or ours) is redone next run; only a
            # failure, recorded gaps or a refusal make the run exit 3, so the
            # failure alert means something.
            more_to_do = status == "partial" and not stop and (
                PAST_TIME in (out or "") or bool(UNFINISHED.search(out or "")))
            if status == "failed" or (rc == 3 and not more_to_do) or (stop and not cap_spent):
                rc_run = EXIT_GAPS
            if cap_spent:
                log("  stopped: {0} requests to one host this run, the drain's cap; the rest "
                    "next run".format(cap))
                break
            if stop:
                log("  stopped: a host refused us or the collector failed; the rest another day")
                rc_run = EXIT_GAPS
                break
            if status == "partial" and rc == 0 and not plan.drain_cap:
                # Stopped by its own budget: the clock is spent.
                break
        if plan.after and not dry_run and deadline - clock() >= MIN_PERIOD_S:
            argv = fill(plan.after, max(60, deadline - clock() - SHUTDOWN_GRACE_S))
            log("  then: " + " ".join(argv))
            rc, _ = runner(argv, pacing_env(plan, counts, cap), deadline - clock(), log)
            if rc not in (0,):
                rc_run = EXIT_GAPS
    finally:
        try:
            with open(counts) as fh:
                used = json.load(fh)
        except (OSError, ValueError):
            used = {}
        if not shared:
            os.unlink(counts)
    if used:
        log(("  requests this job so far: " if shared else "  requests this run: ") + ", ".join("{0} {1}".format(h, n)
                                                for h, n in sorted(used.items())))
    left = due(plan, since, progress(conn, plan.cc, plan.kind))
    log(left_line(plan, left))
    return rc_run


def spent_host(hosts, counts_file, cap):
    """The first of a period's hosts this run has already sent `cap` requests
    to (the counts file the collectors keep), or None. A period naming no
    host is never held back here."""
    try:
        with open(counts_file) as fh:
            used = json.load(fh) or {}
    except (OSError, ValueError, TypeError):
        return None
    for host in hosts or ():
        if int(used.get(host) or 0) >= int(cap):
            return host
    return None


def left_line(plan, left):
    if not left:
        return "{0} {1}: done back to its earliest period ({2}).".format(
            plan.cc, plan.kind, plan.periods[-1].start if plan.periods else "-")
    return "{0} {1}: {2} period(s) left: {3}".format(
        plan.cc, plan.kind, len(left), ", ".join(p.label for p in left))


# --- the estimate ---------------------------------------------------------------------

def estimate(plan, minutes=MINUTES_DEFAULT, runs_per_day=1):
    """(requests, hours at the plan's pace, Mini runs of `minutes`, calendar
    days at `runs_per_day`). Requests are the plan's own estimate (an order
    of magnitude, from the source's counts in the scope docs); the clock is
    the pace alone, so it is a floor: parsing and big downloads add to it."""
    reqs = plan.total_requests()
    hours = reqs * plan.interval() / 3600.0
    runs = max(1, -(-int(hours * 60) // minutes)) if reqs else 0
    days = -(-runs // runs_per_day) if runs else 0
    return reqs, hours, runs, days
