"""Several history-backfill plans side by side inside ONE Mini job
(23 October 2026: Chris, "expedite ... running concurrently on the Mini").

The one-writer rule is unchanged: the Mini still runs one store-writing job
at a time (tools/mini_run.sh, its lock), and this job publishes the store
once, at its end (jobs/history-backfill.sh). What changes is inside the job:
up to HB_WORKERS plans (default 4) run at once, each as its own
`tools/history_backfill.py --country CC --kind KIND` subprocess on the same
store file.

    HB_PLANS="nl:votes pl:votes uk:questions br:votes" HB_WORKERS=4 HB_MINUTES=240

THE RULES
  * Never two plans on the same SITE at once. A plan's sites are its hosts
    (src/history_plans.py, Plan.hosts) cut to the registrable domain
    (dati.camera.it and www.camera.it are one site, camera.it; every
    parliament.uk API is one site), so one institution only ever sees one
    of our plans at a time. A plan that names no host is its country's own
    site ("cc:es"). A plan waits in the queue, in the order given, until its
    sites are free; a later plan whose sites are free may start before it.
  * The per-host pace (src/http.Pacing: 2 s floor, slower for SLOW_HOSTS)
    is enforced inside each process; with sites disjoint no host is ever
    asked by two processes at once, so the pace holds job-wide. The request
    cap per host and the breaker are job-wide: one counts file
    (HB_SHARED_COUNTS) and one breaker file (PM_HOST_BREAKER, from
    mini_run), both updated under a file lock (src/http._file_lock).
  * SQLite: the store is put in WAL mode for the job (readers never block
    the writer, one writer at a time) and every connection waits up to
    PM_SQLITE_BUSY_MS (10 minutes here) for a lock instead of 2. At the end
    the WAL is checkpointed and the store goes back to its rollback journal,
    so tools/db_state.py --push hashes and uploads ONE complete file.
  * HB_MINUTES is the clock of the whole job: a plan is not started with
    less than src/history_backfill.MIN_PERIOD_S left, each gets the minutes
    that are left as its own --minutes, and any still running at the
    deadline plus a grace is stopped.
  * Each plan keeps its own history_backfill_progress rows (committed per
    period); the summary lists every plan's exit and last line. Exit: 0 all
    clean; 3 partial: every plan that was not clean ended with gaps or
    periods left (its exit 3) or was stopped at the clock; 2 at least one
    plan failed (any other exit); 1 nothing could run. 22 November 2026
    (Chris: "count partial backfill nights as ok"): jobs/history-backfill.sh
    counts 3 as ok, 2 and 1 as failures.
"""

from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

WORKERS_DEFAULT = 4
BUSY_MS = 600000                       # 10 minutes' wait for the store's lock
STOP_GRACE_S = 300                     # past the clock before a plan is stopped

# Second-level labels under which the registrable domain takes three labels.
_SECOND_LEVEL = {"co", "com", "gov", "gob", "gv", "leg", "org", "ac", "gouv", "gc", "net", "edu"}


class PlanListError(ValueError):
    pass


def parse_plans(text, plans):
    """'nl:votes pl:votes, uk:questions' -> [('nl', 'votes'), ...], in order,
    without duplicates. Every entry must be a READY plan."""
    out, bad = [], []
    for tok in (text or "").replace(",", " ").split():
        cc, sep, kind = tok.strip().lower().partition(":")
        if not sep or not cc or not kind:
            bad.append("{0}: not cc:kind".format(tok))
            continue
        plan = plans.get((cc, kind))
        if plan is None:
            bad.append("{0}: no such plan".format(tok))
        elif plan.status != "ready":
            bad.append("{0}: {1}, not ready".format(tok, plan.status))
        elif (cc, kind) not in out:
            out.append((cc, kind))
    if bad:
        raise PlanListError("; ".join(bad))
    if not out:
        raise PlanListError("HB_PLANS is empty")
    return out


def site(host):
    """The registrable domain of a host, roughly: the last two labels, or
    three under a second-level label (gov.uk, leg.br, gob.ar, gv.at ...)."""
    labels = [l for l in (host or "").lower().strip(".").split(".") if l]
    if len(labels) >= 3 and labels[-2] in _SECOND_LEVEL:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def plan_sites(plan):
    hosts = tuple(plan.hosts or ())
    if not hosts:
        return frozenset(["cc:" + plan.cc])
    return frozenset(site(h) for h in hosts)


def next_startable(waiting, busy):
    """The first waiting key whose sites are all free, or None."""
    for key, sites in waiting:
        if not (sites & busy):
            return key
    return None


def schedule(items, workers):
    """A dry schedule for tests and --dry-run: `items` [(key, sites, cost)]
    run in waves where every plan takes `cost` units. Returns [(start, key)]
    in start order. Same rule as the live pool."""
    waiting = [(k, s) for k, s, _ in items]
    cost = {k: c for k, _, c in items}
    running = {}                            # key -> (end, sites)
    t, out = 0, []
    while waiting or running:
        busy = set().union(*[s for _, s in running.values()]) if running else set()
        while len(running) < workers:
            k = next_startable(waiting, busy)
            if k is None:
                break
            s = dict(waiting)[k]
            waiting = [w for w in waiting if w[0] != k]
            running[k] = (t + cost[k], s)
            busy |= s
            out.append((t, k))
        if not running:
            break                           # nothing can ever start (cannot happen)
        t = min(e for e, _ in running.values())
        running = {k: v for k, v in running.items() if v[0] > t}
    return out


# --- the store -------------------------------------------------------------------------

def _pool_write(path, fn, attempts=4, base_s=5.0, sleep=None, log=None):
    """The pool's own store writes, through src/db.write_retry: retried with
    backoff on "database is locked" (24 October 2026: Chris, "fix the Ecuador
    lock issue now")."""
    from src import db
    conn = sqlite3.connect(path, timeout=BUSY_MS / 1000.0)
    try:
        return db.write_retry(conn, lambda: fn(conn), attempts=attempts, base_s=base_s,
                              sleep=sleep, log=log)
    finally:
        conn.close()


def store_to_wal(path):
    return _pool_write(path, lambda c: c.execute("PRAGMA journal_mode=WAL").fetchone()[0])


def store_back(path):
    """Checkpoint the WAL into the store and go back to the rollback
    journal, so the store is one complete file for db_state --push."""
    def back(conn):
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        return conn.execute("PRAGMA journal_mode=DELETE").fetchone()[0]
    return _pool_write(path, back)


LOCKED = "database is locked"


def failed_on_lock(rc, lines):
    """A plan that exited non-zero with SQLite's "database is locked" in its
    output: another plan held the store's write lock, not a fault of its own."""
    return rc not in (0, None) and any(LOCKED in (l or "") for l in lines)


# --- the live pool ---------------------------------------------------------------------

def _child(cc, kind, since, minutes, db_path, extra):
    return [sys.executable, os.path.join(ROOT, "tools", "history_backfill.py"),
            "--country", cc, "--kind", kind, "--since", since,
            "--minutes", "{0:.1f}".format(minutes), "--db", db_path] + list(extra)


def run_pool(keys, plans, db_path, since, minutes, workers=WORKERS_DEFAULT, extra=(),
             log=print, clock=time.monotonic, popen=subprocess.Popen, min_left_s=None,
             wal=True):
    """Run the plans `keys` (parse_plans) up to `workers` at a time, never
    two on one site. Returns the job's exit code."""
    from src import history_backfill as hb
    from src import drain
    min_left_s = hb.MIN_PERIOD_S if min_left_s is None else min_left_s
    workers = max(1, int(workers))
    deadline = clock() + minutes * 60
    waiting = [(k, plan_sites(plans[k])) for k in keys]
    running = {}                            # key -> (proc, sites, started, thread)
    lines = {k: [] for k in keys}
    results = {}                            # key -> (rc, last line, seconds)
    retried = set()                         # plans already given their lock retry
    stopped = set()                         # plans the pool stopped at the clock
    lock = threading.Lock()
    fd, counts = tempfile.mkstemp(prefix="hb-pool-counts-", suffix=".json")
    os.close(fd)
    with open(counts, "w") as fh:
        fh.write("{}")
    env = dict(os.environ, HB_SHARED_COUNTS=counts, PM_SQLITE_BUSY_MS=str(BUSY_MS),
               PYTHONUNBUFFERED="1")
    if wal:
        log("history backfill pool: store journal {0}".format(store_to_wal(db_path)))
    log("history backfill pool: {0} plan(s), {1} at a time, {2} min: {3}".format(
        len(keys), workers, minutes, " ".join("{0}:{1}".format(*k) for k in keys)))

    def pump(key, proc):
        tag = "[{0}:{1}] ".format(*key)
        for line in proc.stdout:
            with lock:
                lines[key].append(line.rstrip("\n"))
                log(tag + line.rstrip("\n"))

    try:
        while waiting or running:
            for key in list(running):
                proc, sites, t0, th = running[key]
                if proc.poll() is not None:
                    th.join(timeout=5)
                    # Kept even when retried: if the clock runs out before the
                    # retry starts, the summary shows this failure.
                    results[key] = (proc.returncode, hb.last_line("\n".join(lines[key])),
                                    clock() - t0)
                    if key not in retried and failed_on_lock(proc.returncode, lines[key]):
                        # One automatic retry later in the same run (24 October
                        # 2026: Chris, "fix the Ecuador lock issue now"): back
                        # to the END of the queue, its periods resume from the
                        # progress table, instead of being marked failed.
                        retried.add(key)
                        log("history backfill pool: {0}:{1} failed on \"{2}\"; queued "
                            "again for one retry later in this run".format(key[0], key[1],
                                                                          LOCKED))
                        lines[key] = []
                        del running[key]
                        waiting.append((key, sites))
                        continue
                    results[key] = (proc.returncode, hb.last_line("\n".join(lines[key])),
                                    clock() - t0)
                    log("history backfill pool: {0}:{1} finished, exit {2}".format(
                        key[0], key[1], proc.returncode))
                    del running[key]
                elif clock() > deadline + STOP_GRACE_S:
                    log("history backfill pool: {0}:{1} past the clock; stopping it".format(*key))
                    stopped.add(key)
                    proc.terminate()
                    try:
                        proc.wait(timeout=60)
                    except subprocess.TimeoutExpired:
                        proc.kill()
            left = deadline - clock()
            busy = set().union(*[v[1] for v in running.values()]) if running else set()
            # No new plan once a scheduled job waits for the Mini's lock (14
            # November 2026: the pool went from Brazil's speeches straight on
            # with the edition publish waiting); the running ones stop at
            # their own checks, and the rest are "not started; next run".
            if waiting and len(running) < workers and drain.yield_now():
                log("history backfill pool: a scheduled job waits; {0} plan(s) not started "
                    "this turn".format(len(waiting)))
                waiting = []
            while waiting and len(running) < workers and left >= min_left_s:
                key = next_startable(waiting, busy)
                if key is None:
                    break
                sites = dict(waiting)[key]
                waiting = [w for w in waiting if w[0] != key]
                argv = _child(key[0], key[1], since, left / 60.0, db_path, extra)
                log("history backfill pool: start {0}:{1} (sites {2}; {3:.0f} min left)".format(
                    key[0], key[1], ", ".join(sorted(sites)), left / 60.0))
                proc = popen(argv, cwd=ROOT, env=env, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True, bufsize=1)
                th = threading.Thread(target=pump, args=(key, proc), daemon=True)
                th.start()
                running[key] = (proc, sites, clock(), th)
                busy |= sites
            if waiting and not running and left < min_left_s:
                break
            if running:
                time.sleep(0.2)
    finally:
        for key, (proc, _, _, _) in running.items():
            proc.terminate()
        try:
            os.unlink(counts)
        except OSError:
            pass
        for suffix in (".lock",):
            try:
                os.unlink(counts + suffix)
            except OSError:
                pass
        if wal:
            log("history backfill pool: store journal back to {0}".format(store_back(db_path)))
    return summarise(keys, results, [k for k, _ in waiting], log, stopped=stopped)


PARTIAL = 3                             # a plan's exit: stored what it could, gaps or periods left


def summarise(keys, results, not_started, log=print, stopped=()):
    log("history backfill pool summary:")
    for k in keys:
        if k in results:
            rc, last, secs = results[k]
            log("  {0}:{1}  exit {2}  {3:.0f} min  {4}".format(k[0], k[1], rc, secs / 60.0, last))
        else:
            log("  {0}:{1}  not started (the clock ran out); next run".format(*k))
    rcs = [results[k][0] for k in keys if k in results]
    if not rcs:
        return 1
    if all(rc == 1 for rc in rcs):
        return 1
    failed = [k for k in keys if k in results and results[k][0] not in (0, PARTIAL)
              and k not in stopped]
    if failed:
        log("history backfill pool: failed: {0}".format(
            " ".join("{0}:{1} (exit {2})".format(k[0], k[1], results[k][0]) for k in failed)))
        return 2
    if any(rc != 0 for rc in rcs):
        return 3
    return 0
