#!/usr/bin/env python3
"""A collector's staging folder: collect OUTSIDE the Mini's lock, save inside it.

14 November 2026 (Chris: "Can we start running jobs simultaneously now. Go
through existing jobs and start doing just that"; "let's focus on the longer
term one"). Every job that writes the store held the Mini's one lock from its
first request to its publish, so a four-hour Brazil speeches step kept the
Monday edition, the vote briefs and two weeklies waiting. A job marked
"# mini_run: collect-outside-lock" now runs in two phases (tools/mini_run.sh
step 0c), as the judges do since 14 November (tools/judge_stage.py):

  1. COLLECT (COLLECT_PHASE=collect), in a collect lane (~/runner/lane-collect-N,
     its own clone and lock; MINI_COLLECT_LANES of them run side by side):
     the published store is pulled there, `collect_stage.py begin` turns on
     change capture (src/store_delta.py), and the job runs exactly as ever,
     except that its store and raw-archive publishes are deferred
     (db_state.py / raw_state.py see COLLECT_PHASE=collect). Then
     `collect_stage.py stage` keeps what the job did in
     ~/runner/collect-stage/<job>/<id>.*:
        <id>.db     the store's net change (src/store_delta.export)
        <id>.raw/   raw-archive files the job wrote (APFS clones, no extra disk)
        <id>.files/ files in the repo the job wrote (data/, its commit folders)
        <id>.json   what the stage holds, written LAST: a stage without it was
                    never finished and is never applied
  2. SAVE (COLLECT_PHASE=save), in the writers' clone under the writers' lock:
     `collect_stage.py save` merges every finished stage into the store just
     pulled (src/store_delta.apply, all or nothing per stage), copies its raw
     files and repo files in, and the save script publishes as the job always
     did (tools/collect_save.sh). Minutes under the lock instead of hours.
     `collect_stage.py done` then retires the stages the published store holds.

A save that does not happen (lock wait, power cut) loses nothing: the stage
waits for the next save, and applying it twice changes nothing (the store
records each stage it merged). A stage the merge refuses (src/store_delta
Conflict: the latest store numbered a row differently meanwhile) moves to
conflict/ (the other stages are still saved and published), the save leaves
a .conflict flag and exits 5 once published, and the wrapper queues the job
again the old way, under the lock (MINI_COLLECT=0).

    collect_stage.py begin                    # collect phase, before the job
    collect_stage.py stage --job J [--rc N]   # collect phase, after the job
    collect_stage.py save                     # save phase, under the lock
    collect_stage.py done                     # save phase, after the publish
    collect_stage.py count                    # finished stages waiting

The folder is $COLLECT_STAGE (--stage overrides). Exit codes: 0 done, 1 a
failure, 2 usage, 4 nothing to stage / nothing staged, 5 a conflict.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time
import uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import store_delta  # noqa: E402

DB = os.path.join(ROOT, "data", "parl-monitor.db")
SIDECAR = DB + ".json"
RAW = os.path.join(ROOT, "data", "raw")
MARK = os.path.join(ROOT, "data", ".collect-began")
KEEP_DONE_DAYS = 14
# Never staged as repo files: the publishes' own sidecars (the save phase's
# publishes write them) and the store's and archive's working files.
NOT_FILES = ("data/parl-monitor.db.json", "data/raw.json")
NOT_PREFIXES = ("data/raw/", "data/parl-monitor.db")
EXIT_NOTHING, EXIT_CONFLICT = 4, 5


def now():
    return datetime.datetime.now(datetime.timezone.utc)


def stage_dir(arg=None):
    path = arg or os.environ.get("COLLECT_STAGE")
    if not path:
        print("no staging folder: set COLLECT_STAGE or pass --stage", file=sys.stderr)
        sys.exit(2)
    os.makedirs(path, exist_ok=True)
    return path


def git(*args, cwd=None):
    return subprocess.run(["git"] + list(args), cwd=cwd or ROOT, capture_output=True, text=True)


def clone_copy(src, dest):
    """A copy that costs no disk on APFS (cp -c), a plain copy elsewhere."""
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if sys.platform == "darwin":
        if subprocess.run(["cp", "-c", src, dest], capture_output=True).returncode == 0:
            return
    shutil.copy2(src, dest)


def same_file(a, b):
    """The same size and, to the nanosecond, the same time of writing: a clone
    (cp -c) keeps both, so `b` is the copy of `a` an earlier save made."""
    try:
        x, y = os.stat(a), os.stat(b)
    except OSError:
        return False
    return x.st_size == y.st_size and x.st_mtime_ns == y.st_mtime_ns


# --- collect phase -------------------------------------------------------------

def begin(db=None, mark=None, log=print):
    db, mark = db or DB, mark or MARK
    side = {}
    try:
        with open(SIDECAR, encoding="utf-8") as handle:
            side = json.load(handle) or {}
    except (OSError, ValueError):
        pass
    head = git("rev-parse", "HEAD").stdout.strip()
    with open(mark, "w", encoding="utf-8") as handle:
        json.dump({"began": time.time(), "head": head,
                   "base": side.get("store_id") or side.get("sha256") or ""}, handle)
    if not os.path.exists(db):
        log("  collect: no store here (a no-store job); only files are staged")
        return 0
    with open(mark, "r+", encoding="utf-8") as handle:
        rec = json.load(handle)
        rec["captured"] = True
        handle.seek(0)
        json.dump(rec, handle)
        handle.truncate()
    conn = sqlite3.connect(db)
    try:
        store_delta.begin(conn, base=side.get("store_id") or side.get("sha256"))
    finally:
        conn.close()
    log("  collect: change capture on in this copy of the store; nothing here is published")
    return 0


def _commit_dirs(job):
    path = os.path.join(ROOT, "jobs", job + ".sh")
    out = []
    try:
        with open(path, encoding="utf-8") as handle:
            lines = handle.readlines()
        for line in lines:
            if line.startswith("# mini_run: commit "):
                # Several folders on one line, split on whitespace as
                # tools/mini_run.sh does (`for extra in $(sed ...)`). Read
                # whole, "editions profiles briefs reviews" named no folder,
                # so from 14 to 22 November no lane job's editions, profiles,
                # briefs or reviews were saved (br "editions behind").
                for extra in line[len("# mini_run: commit "):].split():
                    if not extra.startswith(("data", "/")) and ".." not in extra:
                        out.append(extra)
    except OSError:
        pass
    return out


def job_workflow(job):
    """The pipeline name the job stamps (its `GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-X}"`
    line): the job sets it inside its own process, which the stage step is not."""
    import re
    try:
        with open(os.path.join(ROOT, "jobs", job + ".sh"), encoding="utf-8") as handle:
            text = handle.read()
    except OSError:
        return ""
    m = re.search(r'GITHUB_WORKFLOW="\$\{GITHUB_WORKFLOW:-([^}"]+)\}"', text)
    return m.group(1) if m else ""


def changed_files(job, since):
    """Repo files the job wrote: changed or new under data/ and the job's
    commit folders, written since the collect began, minus the sidecars and
    the store's and archive's working files. Deleted ones separately."""
    paths = ["data"] + _commit_dirs(job)
    out = git("status", "--porcelain", "-z", "--untracked-files=all", "--", *paths)
    written, deleted = [], []
    entries = out.stdout.split("\0")
    i = 0
    while i < len(entries):
        entry = entries[i]
        i += 1
        if len(entry) < 4:
            continue
        code, path = entry[:2], entry[3:]
        if code[0] == "R":                      # a rename: the next entry is the old path
            i += 1
        if path in NOT_FILES or path.startswith(NOT_PREFIXES):
            continue
        full = os.path.join(ROOT, path)
        if "D" in code or not os.path.exists(full):
            deleted.append(path)
            continue
        if os.path.isfile(full) and os.path.getmtime(full) >= since - 1:
            written.append(path)
    return sorted(written), sorted(deleted)


def raw_written(since):
    out = []
    if not os.path.isdir(RAW):
        return out
    for base, _dirs, files in os.walk(RAW):
        for name in files:
            full = os.path.join(base, name)
            try:
                if os.path.getmtime(full) >= since - 1:
                    out.append(os.path.relpath(full, RAW))
            except OSError:
                continue
    return sorted(out)


def stage(job, rc=0, folder=None, db=None, mark=None, log=print):
    db, mark = db or DB, mark or MARK
    folder = stage_dir(folder)
    try:
        with open(mark, encoding="utf-8") as handle:
            began = json.load(handle)
    except (OSError, ValueError):
        log("  collect: no begin mark here; nothing staged")
        return 1
    since = float(began.get("began") or 0)
    sid = "{0}-{1}".format(now().strftime("%Y%m%dT%H%M%SZ"), uuid.uuid4().hex[:8])
    record = {"id": sid, "job": job, "rc": rc, "base_commit": began.get("head", ""),
              "base_store": began.get("base", ""), "began": since,
              "workflow": os.environ.get("GITHUB_WORKFLOW") or job_workflow(job),
              "staged": now().strftime("%Y-%m-%dT%H:%M:%SZ")}
    summary = {"tables": 0, "rows": 0, "deletes": 0}
    if os.path.exists(db):
        conn = sqlite3.connect(db)
        try:
            capture = conn.execute("SELECT 1 FROM sqlite_master WHERE name='_delta_meta'").fetchone()
            if not capture:
                # The job replaced the store (pulled it again, or a no-store job
                # fetched one): what it wrote cannot be told from what it read.
                log("  collect: the store was replaced during the job (no change capture "
                    "in it); nothing of it can be staged. Run this job with MINI_COLLECT=0.")
                return 1
            if capture:
                summary = store_delta.export(conn, os.path.join(folder, sid + ".db"), job=job)
                if not summary["tables"]:
                    os.remove(os.path.join(folder, sid + ".db"))
                else:
                    record["db"] = sid + ".db"
        finally:
            conn.close()
    record["store"] = summary
    raws = raw_written(since)
    for rel in raws:
        clone_copy(os.path.join(RAW, rel), os.path.join(folder, sid + ".raw", rel))
    record["raw"] = raws
    written, deleted = changed_files(job, since)
    for rel in written:
        clone_copy(os.path.join(ROOT, rel), os.path.join(folder, sid + ".files", rel))
    record["files"], record["deleted"] = written, deleted
    if not (record.get("db") or raws or written or deleted):
        log("  collect: the job changed nothing; nothing staged")
        os.remove(mark)
        return EXIT_NOTHING
    tmp = os.path.join(folder, sid + ".json.part")
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(record, handle, indent=1)
    os.replace(tmp, os.path.join(folder, sid + ".json"))
    os.remove(mark)
    log("  collect: staged {0}: store {1} table(s), {2} row(s), {3} delete(s); {4} raw file(s); "
        "{5} repo file(s), {6} removed".format(sid, summary["tables"], summary["rows"],
                                               summary["deletes"], len(raws), len(written),
                                               len(deleted)))
    return 0


# --- save phase ----------------------------------------------------------------

def pending(folder):
    out = []
    for name in sorted(os.listdir(folder)):
        if name.endswith(".json") and not name.endswith(".part"):
            try:
                with open(os.path.join(folder, name), encoding="utf-8") as handle:
                    out.append(json.load(handle))
            except (OSError, ValueError):
                continue
    return out


def _changed_here_since(base, rel):
    """True when the writers' clone has a commit since `base` that touched
    `rel` (another job's write the stage is about to replace)."""
    if not base or git("cat-file", "-e", base + "^{commit}").returncode:
        return False
    return bool(git("log", "--format=%h", base + "..HEAD", "--", rel).stdout.strip())


# A stage that changed only bookkeeping (16 December 2026, Chris: "no
# publish when a sweep finds nothing new"): the run's heartbeat, gap notes,
# the delta ledger and the "*_runs"/"*_tries" logs. Such a stage is not
# merged and nothing is published, so the writers' store stays the published
# one (no re-download), as long as its job's heartbeat was published today or
# yesterday (the coverage watch must still see it run). SAVE_SKIP_NOOP=0 off.
BOOKKEEPING = {"source_runs", "gaps", store_delta.APPLIED}
BOOKKEEPING_SUFFIXES = ("_runs", "_tries")


def news(names):
    """The names (store_delta.touched) that are more than bookkeeping."""
    out = []
    for n in names:
        table = n.split("#", 1)[0]
        if table in BOOKKEEPING or table.endswith(BOOKKEEPING_SUFFIXES):
            continue
        out.append(n)
    return sorted(out)


def heartbeat_fresh(conn, workflow, today=None):
    """True when `workflow`'s heartbeat in the store is today's or yesterday's."""
    if not workflow or conn is None:
        return False
    try:
        row = conn.execute("SELECT last_run FROM source_runs WHERE source=?", (workflow,)).fetchone()
    except sqlite3.Error:
        return False
    if not row or not row[0]:
        return False
    today = today or datetime.date.today()
    try:
        return (today - datetime.date.fromisoformat(row[0][:10])).days <= 1
    except ValueError:
        return False


def nothing_new(rec, folder, conn, env=None, today=None):
    """True when the stage `rec` can be left unmerged (see BOOKKEEPING)."""
    env = os.environ if env is None else env
    if env.get("SAVE_SKIP_NOOP", "1") == "0" or not rec.get("db") or conn is None:
        return False
    try:
        names = store_delta.touched(os.path.join(folder, rec["db"]), conn)
    except sqlite3.Error:
        return False
    return not news(names) and heartbeat_fresh(conn, rec.get("workflow"), today)


def save(folder=None, db=None, log=print):
    db = db or DB
    folder = stage_dir(folder)
    stages = pending(folder)
    if not stages:
        log("  save: nothing staged")
        return EXIT_NOTHING
    conn = sqlite3.connect(db) if os.path.exists(db) else None
    applied, conflicts, names = [], [], set()
    quiet = []
    try:
        for rec in stages:
            sid = rec["id"]
            if nothing_new(rec, folder, conn):
                log("  save: {0}: nothing new since the last publish (bookkeeping only); "
                    "not merged".format(sid))
                quiet.append(sid)
            elif rec.get("db"):
                if conn is None:
                    log("  save: {0} holds store changes and there is no store here".format(sid))
                    return 1
                try:
                    out = store_delta.apply(conn, os.path.join(folder, rec["db"]), log=log)
                    names.update(out.get("names") or ())
                except (store_delta.Conflict, sqlite3.Error) as exc:
                    # Its store change waits in conflict/ and the job runs again
                    # the old way; its raw and repo files still go in below (a
                    # brief it SENT is recorded as sent, never sent twice).
                    log("  save: {0} REFUSED by the merge (none of its store change applied; "
                        "kept in conflict/): {1}".format(sid, exc))
                    conflicts.append(sid)
                    out = {"skipped": True}
                if not out.get("skipped"):
                    log("  save: {0}: merged {1} table(s), {2} row(s), {3} delete(s)".format(
                        sid, out["tables"], out["rows"], out["deletes"]))
            for rel in rec.get("raw", []):
                src = os.path.join(folder, sid + ".raw", rel)
                if os.path.exists(src):
                    dest = os.path.join(RAW, rel)
                    if same_file(src, dest):
                        continue        # a save cut short put it there already
                    if os.path.exists(dest):
                        os.remove(dest)
                    clone_copy(src, dest)
            for rel in rec.get("files", []):
                src = os.path.join(folder, sid + ".files", rel)
                if not os.path.exists(src):
                    continue
                if _changed_here_since(rec.get("base_commit"), rel):
                    log("  save: {0}: {1} was also committed by another job since this one "
                        "began; the job's copy wins".format(sid, rel))
                dest = os.path.join(ROOT, rel)
                if os.path.exists(dest):
                    os.remove(dest)
                clone_copy(src, dest)
            for rel in rec.get("deleted", []):
                dest = os.path.join(ROOT, rel)
                if os.path.isfile(dest):
                    os.remove(dest)
            if sid in conflicts:
                _move(folder, sid, "conflict")
            else:
                applied.append(sid)
            log("  save: {0}: {1} raw file(s), {2} repo file(s) in place".format(
                sid, len(rec.get("raw", [])), len(rec.get("files", []))))
    finally:
        if conn is not None:
            conn.close()
    with open(os.path.join(folder, ".saved"), "w", encoding="utf-8") as handle:
        json.dump(applied, handle)
    # What the merge wrote, for the publish (tools/db_state.py SAVE_TABLES):
    # only the shards holding these are exported. A stage applied before
    # (skipped) wrote nothing now.
    with open(os.path.join(folder, ".tables"), "w", encoding="utf-8") as handle:
        json.dump(sorted(names), handle)
    # The raw folders these stages wrote into: all the publish need look at.
    raw = {rel.split("/")[0] for r in stages for rel in r.get("raw", []) if "/" in rel}
    with open(os.path.join(folder, ".raw-folders"), "w", encoding="utf-8") as handle:
        handle.write(",".join(sorted(raw)))
    # Every stage quiet: nothing to publish (tools/collect_save.sh).
    noop_path = os.path.join(folder, ".noop")
    if quiet and len(quiet) == len(applied) and not conflicts:
        with open(noop_path, "w", encoding="utf-8") as handle:
            handle.write("\n".join(quiet) + "\n")
    elif os.path.exists(noop_path):
        os.remove(noop_path)
    workflows = [r.get("workflow") for r in stages if r["id"] in applied and r.get("workflow")]
    with open(os.path.join(folder, ".workflow"), "w", encoding="utf-8") as handle:
        handle.write((workflows[-1] if workflows else "") + "\n")
    if conflicts:
        with open(os.path.join(folder, ".conflict"), "w", encoding="utf-8") as handle:
            handle.write("\n".join(conflicts) + "\n")
    return EXIT_CONFLICT if conflicts else 0


def _move(folder, sid, where):
    dest = os.path.join(folder, where, now().strftime("%Y-%m-%d"))
    os.makedirs(dest, exist_ok=True)
    for name in os.listdir(folder):
        if name.startswith(sid + "."):
            shutil.move(os.path.join(folder, name), os.path.join(dest, name))


def done(folder=None, log=print):
    """After the publish: the stages saved are retired (their record kept a
    while in done/, their data removed: the published store holds it)."""
    folder = stage_dir(folder)
    try:
        with open(os.path.join(folder, ".saved"), encoding="utf-8") as handle:
            saved = json.load(handle)
    except (OSError, ValueError):
        saved = []
    dest = os.path.join(folder, "done", now().strftime("%Y-%m-%d"))
    for sid in saved:
        os.makedirs(dest, exist_ok=True)
        for name in os.listdir(folder):
            if not name.startswith(sid + "."):
                continue
            path = os.path.join(folder, name)
            if name.endswith(".json"):
                shutil.move(path, os.path.join(dest, name))
            elif os.path.isdir(path):
                shutil.rmtree(path, ignore_errors=True)
            else:
                os.remove(path)
    for flag in (".saved", ".workflow"):
        try:
            os.remove(os.path.join(folder, flag))
        except OSError:
            pass
    cutoff = now().date() - datetime.timedelta(days=KEEP_DONE_DAYS)
    for sub in ("done", "conflict"):
        base = os.path.join(folder, sub)
        for day in os.listdir(base) if os.path.isdir(base) else []:
            try:
                if datetime.date.fromisoformat(day) < cutoff:
                    shutil.rmtree(os.path.join(base, day), ignore_errors=True)
            except ValueError:
                continue
    log("  save: {0} stage(s) retired".format(len(saved)))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=["begin", "stage", "save", "done", "count",
                                            "wants-store"])
    ap.add_argument("--job", default=os.environ.get("MINI_JOB", ""))
    ap.add_argument("--rc", type=int, default=0)
    ap.add_argument("--stage", default=None)
    args = ap.parse_args(argv)
    if args.command == "begin":
        return begin()
    if args.command == "stage":
        if not args.job:
            ap.error("--job is required")
        return stage(args.job, args.rc, args.stage)
    if args.command == "save":
        return save(args.stage)
    if args.command == "done":
        return done(args.stage)
    if args.command == "wants-store":
        # A no-store job whose stage carries store changes all the same (a
        # GitHub half staged with stage_only: jobs/mx-history-backfill.sh,
        # 15 November 2026) needs the store for its save: 0 when one does.
        return 0 if any(r.get("db") for r in pending(stage_dir(args.stage))) else EXIT_NOTHING
    n = len(pending(stage_dir(args.stage)))
    print(n)
    return 0 if n else EXIT_NOTHING


if __name__ == "__main__":
    sys.exit(main())
